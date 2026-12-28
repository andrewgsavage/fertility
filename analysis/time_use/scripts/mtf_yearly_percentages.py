"""Weighted yearly percentages by grade from Monitoring the Future public-use files, for a person to
run: ICPSR bars giving its data to AI tools that keep it, so an agent must not open the files or run
this on them. research/mtf-icpsr-run.md has the steps. Written from published codebooks, without the data.

    pixi run python analysis/time_use/scripts/mtf_yearly_percentages.py C:/Users/<you>/mtf

The folder must be outside the repo and hold unzipped Stata downloads (ICPSR_NNNNN/DS0001/NNNNN-0001-Data.dta
and the ICPSR_NNNNN/NNNNN-manifest.txt beside them). Writes mtf_yearly_percentages.csv into that folder, with
one row per measure, grade and year: weighted percent, students with a valid answer (n), all students given
the question (asked) and the questionnaire forms. mtf_yearly_breakdowns.csv has the same by region, metropolitan
area, sex, race and parents' education. Nothing else about the data is written or printed.
"""

import argparse
import re
import struct
import sys
from pathlib import Path

import pandas as pd

from common.paths import DATA_ROOT, REPO, intermediate_dir

# measure: (variable label without its changing prefix, valid codes, codes that count, 12th-grade forms).
# Some years cut labels short, so the patterns stop early. Codes are the same in every codebook read (Forms 2 and 6
# 2000-2023, the rest 2017-2023),
# except that friends and parties had codes 1-5 before 2018, when 6 "Every day" was added above 5 "Almost every day".
KIDS = r"CHLDN WANT"  # number of children you would choose to have: 1 none ... 7 six or more, 8 don't know
MEASURES = {
    "friends": (r"DA?I?LY VIST? (?:W/ ?)?FRD", range(1, 7), {5, 6}, "2+6"),  # together informally: almost every day
    "parties": (r"DA?I?LY GO TO PARTY", range(1, 7), {3, 4, 5, 6}, "2+6"),  # or other social affairs: monthly
    "going_out": (r"#X/AV WK GO OUT|#X OUT W/O PRNT", range(1, 7), {3, 4, 5, 6}, None),  # two or more evenings a week
    "dating": (r"#X DATE 3\+/WK", range(1, 7), {2, 3, 4, 5, 6}, None),  # go out with a date: anything but never
    # Most likely in the long run: 1 not marrying, 2 no idea, 3 marrying. 8, already married, is left out.
    "expect_to_marry": (r"THINK WILL MARR", range(1, 4), {3}, "2"),
    "expect_not_to_marry": (r"THINK WILL MARR", range(1, 4), {1}, "2"),
    # Want children if married: 1 very unlikely ... 5 very likely. 8, already a parent, is left out.
    "likely_want_children": (r"LIKLY HAVE KID", range(1, 6), {4, 5}, "2"),
    "very_likely_want_children": (r"LIKLY HAVE KID", range(1, 6), {5}, "2"),
    "want_0_children": (KIDS, range(1, 9), {1}, "3"),
    "want_1_child": (KIDS, range(1, 9), {2}, "3"),
    "want_2_children": (KIDS, range(1, 9), {3}, "3"),
    "want_3_children": (KIDS, range(1, 9), {4}, "3"),
    "want_4_or_more_children": (KIDS, range(1, 9), {5, 6, 7}, "3"),
    "want_children_dont_know": (KIDS, range(1, 9), {8}, "3"),
    "often_lonely": (r"OFTN FEEL LONE", range(1, 6), {4, 5}, "5"),  # mostly agree or agree
    "social_media_3h_a_day": (r"HRS/DAY SOCIAL", range(1, 8), {4, 5, 6, 7}, "3"),  # per week before 2018; reworded 2024
}
CORE_MEASURES = ("friends", "parties", "going_out", "dating")  # expected in every grade
NOT_ASKED = -8  # the half of a form that was randomly not given the question, from 2021
# Labels to list when an item isn't found, so its wording in that year can be added above.
NEARBY = r"FRD|FRIEND|PARTY|GO OUT|W/O PRNT|DATE|WILL MARR|KIDS|CHLDN|LONE|HRS?/.*SOC"
NOT_NEARBY = r"ALL FRD|FRD DAP|FRD NCG|VAPE|@PARTY|#X USE|FROM FR|BY FR|N-SMKR|COVID|WHN|\bUPDATE"  # drugs and the like
# breakdown: (variable label, group for each code). Groups with other codes are left out. Race had other
# codes before RACE_FROM. Metropolitan area isn't in the 8th and 10th grade files, or in any for 2024.
RACE_FROM = 2005
BREAKDOWNS = {
    "region": (r"SCHOOL REGION|SCHL? (?:REG|RGN)", {1: "Northeast", 2: "Midwest", 3: "South", 4: "West"}),
    "area": (r"SMSA(?: ?= ?1)? ?/ ?NON", {0: "Not metropolitan", 1: "Metropolitan"}),
    "sex": (r"\bR'?S SEX(?: F[\d!]+)? ?$", {1: "Male", 2: "Female"}),
    "race": (r"\bR'?S RACE(?: ?B/W/H)? ?$|RACE--B/W/H", {1: "Black", 2: "White", 3: "Hispanic"}),
}
# The better educated parent, from those whose education is known: 5 completed college, 6 graduate school, 7 don't know.
PARENTS = r"(?:FATHR|MOTHR) EDUC LEV"
GROUP_COLUMNS = [*BREAKDOWNS, "parents_education"]
NEARBY_GROUPS = r"REGION|RGN|SMSA|SEX|RACE|EDUC LEV"
MIN_GROUP_N = 100  # don't report a percentage of fewer students in a group
MIN_N = 50  # don't report a percentage of fewer students

# Used when there's no manifest. 12th grade from the published codebooks, 2024 and 8th/10th from public code.
YEAR_12 = {3184: 2000, 3425: 2001, 3753: 2002, 4019: 2003, 4264: 2004, 4536: 2005, 20022: 2006, 22480: 2007,
           25382: 2008, 28401: 2009, 30985: 2010, 34409: 2011, 34861: 2012, 35218: 2013, 36263: 2014, 36408: 2015,
           36798: 2016, 37182: 2017, 37416: 2018, 37841: 2019, 38156: 2020, 38503: 2021, 38882: 2022, 39172: 2023,
           39444: 2024}
YEAR_8_10 = {2521: 1991, 2522: 1992, 2523: 1993, 2475: 1994, 2390: 1995, 2350: 1996, 2476: 1997, 2752: 1998,
             2940: 1999, 3183: 2000, 3426: 2001, 3752: 2002, 4018: 2003, 4263: 2004, 4537: 2005, 20180: 2006,
             22500: 2007, 25422: 2008, 28402: 2009, 30984: 2010, 33902: 2011, 34574: 2012, 35166: 2013, 36149: 2014,
             36407: 2015, 36799: 2016, 37183: 2017, 37415: 2018, 37842: 2019, 38189: 2020, 38502: 2021, 38883: 2022,
             39171: 2023, 39445: 2024}


class Problem(Exception):
    """Something the person needs to know about a file; its message never quotes data."""


def study_year(study, manifest):
    title = re.search(r"Monitoring\s+the\s+Future.*?,\s+(\d{4})\.\s", manifest, re.S)
    listed = YEAR_12.get(study) or YEAR_8_10.get(study)
    if title and listed and int(title[1]) != listed:
        raise Problem(f"manifest says {title[1]} but study {study} is listed as {listed}")
    if not (title or listed):
        raise Problem("year unknown: no manifest, and the study number isn't listed in the script")
    return int(title[1]) if title else listed


def dataset_grade(study, dataset, manifest):
    """The one grade a dataset covers, or None if it holds 8th and 10th together or doesn't say."""
    heading = re.search(rf"^DS{dataset:04d}\b.*(?:\n(?!\s*\n).*)*", manifest, re.M)
    named = set(re.findall(r"\b(8|10|12)th\b", heading[0])) if heading else set()
    if len(named) == 1:
        return int(named.pop())
    if not named and (study in YEAR_12 or (study not in YEAR_8_10 and not re.search(r"\b(?:8|10)th\b", manifest))):
        return 12
    return None


def read(path, columns=None):
    df = pd.read_stata(path, columns=columns, convert_categoricals=False, convert_dates=False)
    return df.rename(columns=str.upper)


def find_groups(labels, year):
    """({breakdown: variables}, messages) for the breakdowns whose variable is unambiguous."""
    found, messages = {}, []
    for b, (pattern, _) in BREAKDOWNS.items():
        found[b] = [n for n, label in labels.items() if re.search(pattern, label)]
    found["parents_education"] = [n for n, label in labels.items() if re.search(PARENTS, label)]
    if year < RACE_FROM:
        found["race"] = []
    for b, names in list(found.items()):
        if b == "area" and not names:
            del found[b]
            continue
        if len(names) != (2 if b == "parents_education" else 1):
            near = [f"{n} [{label}]" for n, label in labels.items() if re.search(NEARBY_GROUPS, label)]
            messages.append(f"CHECK no {b} breakdown, {len(names)} variables match; similar: {'; '.join(near[:12]) or 'none'}")
            del found[b]
    return found, messages


def add_groups(df, found):
    """The group each student is in, one column per breakdown."""
    groups = pd.DataFrame(index=df.index, columns=GROUP_COLUMNS, dtype=object)
    for b, names in found.items():
        if b == "parents_education":
            level = df[[n.upper() for n in names]]
            level = level.where(level.isin(range(1, 7))).max(axis=1)
            groups[b] = (level >= 5).map({True: "Degree", False: "No degree"}).where(level.notna())
        else:
            groups[b] = df[names[0].upper()].map(BREAKDOWNS[b][1])
    return groups


def load(path):
    """(year, [(grade, measure, core?, answers)], messages) for one dataset. answers has form, code, weight and groups."""
    study, dataset = map(int, re.fullmatch(r"(\d+)-(\d+)-Data", path.stem, re.I).groups())
    manifests = [m for d in (path.parent, path.parent.parent) for m in d.glob(f"{study:05d}-manifest.txt")]
    manifest = manifests[0].read_text(encoding="utf-8", errors="replace") if manifests else ""
    year, grade = study_year(study, manifest), dataset_grade(study, dataset, manifest)
    with pd.io.stata.StataReader(path) as reader:
        labels = {name: re.sub(r"\s+", " ", label.upper()) for name, label in reader.variable_labels().items()}
    names = {name.upper(): name for name in labels}
    items = {m: [n for n, label in labels.items() if re.search(pattern, label)] for m, (pattern, *_) in MEASURES.items()}
    # Every label like an item that wasn't found, in case its wording changed: a form missed silently would bias the year.
    used = {n for found in items.values() for n in found}
    near = [f"{n} [{label}]" for n, label in labels.items() 
            if n not in used and re.search(NEARBY, label) and not re.search(NOT_NEARBY, label)]
    by_name = {}
    for m, found in items.items():
        if found:
            by_name.setdefault("+".join(found), []).append(m)
    messages = [f"{', '.join(ms)} {name}" for name, ms in by_name.items()]
    if near:
        messages.append("not used, but similar: " + "; ".join(near[:15]))
    if not used:
        return year, [], ["none of the questions", *messages]
    weight = next((w for w in ("ARCHIVE_WT", "V5") if w in names), None)
    if weight is None:
        raise Problem("no weight variable (ARCHIVE_WT or V5)")
    if grade is None and "V501" not in names:
        raise Problem("can't tell the grade: no V501, and the manifest doesn't give one grade for this dataset")
    design = [c for c in (weight, "V3", "V501") if c in names]
    by, group_messages = find_groups(labels, year)
    df = read(path, sorted({*(names[c] for c in design), *used, *(n for ns in by.values() for n in ns)}))
    if "V501" in df and grade is None:
        df = df[df.V501.isin([8, 10])]
        grades = df.V501.astype(int)
        if df.empty:
            raise Problem("V501 has no 8s or 10s")
    else:
        grades = pd.Series(grade, index=df.index)
    form = df.V3 if "V3" in df else pd.Series(float("nan"), index=df.index)
    # The 12th-grade core file and the 8th/10th file from 2012 hold every form together.
    # A few stray form codes don't make a form file a core file.
    core = form.nunique() > 1 and form.value_counts(normalize=True).iloc[0] < 0.9
    groups = add_groups(df, by)
    parts = []
    for measure, found in items.items():
        if not found:
            continue
        codes = df[[n.upper() for n in found]]
        not_asked = (codes == NOT_ASKED).any(axis=1)
        codes = codes.where(codes.isin(MEASURES[measure][1]))
        if (codes.notna().sum(axis=1) > 1).any():
            raise Problem(f"{measure}: {', '.join(found)} are both answered by the same students")
        answers = pd.DataFrame({"form": form, "code": codes.bfill(axis=1).iloc[:, 0], "weight": df[weight]})
        answers = answers.join(groups)[~not_asked]
        parts += [(int(g), measure, core, a) for g, a in answers.groupby(grades[answers.index])]
    by_text = ", ".join("+".join(ns) for ns in by.values())
    return year, parts, [*messages, f"weight {weight}", f"broken down by {by_text or 'nothing'}", *group_messages]


def percentage(measure, answers, min_n=MIN_N):
    answers = answers[answers.weight > 0]
    asked = answers[answers.form.isin(answers.form[answers.code.notna()])] if answers.form.notna().all() else answers
    valid = answers[answers.code.notna()]
    if len(valid) < min_n:
        return None
    share = valid.weight[valid.code.isin(MEASURES[measure][2])].sum() / valid.weight.sum()
    forms = "+".join(str(int(f)) for f in sorted(valid.form.dropna().unique()))
    return {"percent": round(100 * float(share), 1), "n": len(valid), "asked": len(asked), "forms": forms}


def files_to_use(parts):
    """Form files repeat the students in a core file, so pool them only when no core file has the item."""
    core = sorted((p for p in parts if p[1]), key=lambda p: p[2].code.notna().sum(), reverse=True)
    return core[:1] or parts


def break_down(loaded):
    """One row per measure, grade, year and group."""
    rows = []
    for (measure, grade, year), parts in sorted(loaded.items()):
        answers = pd.concat([p[2] for p in files_to_use(parts)])
        for b in GROUP_COLUMNS:
            for group, members in answers.groupby(b):
                row = percentage(measure, members, MIN_GROUP_N)
                if row:
                    rows.append({"measure": measure, "grade": grade, "year": year, "breakdown": b, "group": group, **row})
    return pd.DataFrame(rows, columns=["measure", "grade", "year", "breakdown", "group", "percent", "n", "asked", "forms"])


def summarise(result, breakdowns):
    """Print, for each breakdown, how many rows it has and the share of valid answers its groups cover."""
    print("\nBreakdowns: rows, and % of valid answers in a reported group (lowest and highest year)")
    for (b, grade), d in breakdowns.groupby(["breakdown", "grade"]):
        cover = d.groupby(["measure", "grade", "year"]).n.sum() / result.set_index(["measure", "grade", "year"]).n
        cover = 100 * cover.dropna()
        print(f"  {b}, grade {grade}: {len(d)} rows, {cover.min():.0f}-{cover.max():.0f}%")


def combine(loaded):
    """One row per measure, grade and year. loaded: {(measure, grade, year): [(file, core?, answers)]}."""
    rows, notes = [], []
    for (measure, grade, year), parts in sorted(loaded.items()):
        core = [p for p in parts if p[1]]
        if len(core) > 1:
            notes.append(f"{measure}, grade {grade}, {year}: {len(core)} files hold every form; used {files_to_use(parts)[0][0]} only. "
                         f"Valid answers: {', '.join(f'{p[0]} {p[2].code.notna().sum()}' for p in core)}")
        row = percentage(measure, pd.concat([p[2] for p in files_to_use(parts)]))
        if row is None:
            notes.append(f"{measure}, grade {grade}, {year}: under {MIN_N} valid answers, left out")
        else:
            expected = MEASURES[measure][3]
            if grade == 12 and year >= 1990 and expected and row["forms"] != expected:
                notes.append(f"CHECK {measure}, grade 12, {year}: from form {row['forms'] or 'unknown'}, not {expected}; "
                             "a file is missing or its label changed")
            rows.append({"measure": measure, "grade": grade, "year": year, **row})
    return pd.DataFrame(rows, columns=["measure", "grade", "year", "percent", "n", "asked", "forms"]), notes


def compare(result, files):
    """Print how far the result is from values read off published charts for the same years."""
    columns = ["measure", "grade", "year", "percent"]
    known = []
    for f in files:
        d = pd.read_csv(f)
        if not set(columns) <= set(d.columns):
            print(f"\n{f.name}: not compared, it needs columns {', '.join(columns)}")
            continue
        d = d[columns].assign(grade=pd.to_numeric(d.grade, errors="coerce"))
        known.append(d.dropna().astype({"grade": int, "year": int}))
    if not known:
        return
    known = pd.concat(known)
    both = result.merge(known, on=["measure", "grade", "year"], suffixes=("", "_published"))
    if both.empty:
        print("\nNo years in common with the published values.")
        return
    both["gap"] = both.percent - both.percent_published
    summary = both.groupby(["measure", "grade"]).gap.agg(years="count", mean="mean", largest=lambda g: g.abs().max())
    print("\nGap from the published values (percentage points):\n" + summary.round(1).to_string())
    far = both[both.gap.abs() > 2]
    print("\nMore than 2 points apart:\n" + (far.round(1).to_string(index=False) if len(far) else "none"))


def main():
    ap = argparse.ArgumentParser(description="Weighted yearly percentages from Monitoring the Future public-use files.")
    ap.add_argument("folder", type=Path, help="folder outside the repo with the unzipped Stata downloads")
    ap.add_argument("--compare", type=Path, nargs="*", help="CSVs with measure, grade, year and percent to check against")
    args = ap.parse_args()
    folder = args.folder.resolve()
    if not folder.is_dir():
        sys.exit(f"{folder} is not a folder.")
    if any(folder.is_relative_to(root.resolve()) for root in (REPO, DATA_ROOT)):
        sys.exit("Keep the files outside the repo: they can't be redistributed, and agents read the repo.")
    paths = sorted(p for p in folder.rglob("*.dta") if re.fullmatch(r"\d+-\d+-Data", p.stem, re.I))
    if not paths:
        sys.exit(f"No NNNNN-NNNN-Data.dta files under {folder}. Download the Stata version and unzip it.")
    loaded, failed, seen = {}, 0, set()
    for path in paths:
        if path.name.lower() in seen:
            print(f"{path.name}: skipped, a second copy ({path.parent})")
            continue
        seen.add(path.name.lower())
        try:
            year, parts, messages = load(path)
        except Problem as e:
            failed += 1
            print(f"{path.name}: SKIPPED, {e}")
            continue
        except (ValueError, OSError, EOFError, struct.error) as e:  # truncated or not a Stata file
            failed += 1
            print(f"{path.name}: SKIPPED, can't be read ({type(e).__name__}); download it again")
            continue
        for grade, measure, core, answers in parts:
            loaded.setdefault((measure, grade, year), []).append((path.name, core, answers))
        print(f"{path.name}: {year}; {'; '.join(messages)}")
    result, notes = combine(loaded)
    print("\n" + result.to_string(index=False))
    for note in notes:
        print("NOTE " + note)
    years = result.groupby("grade").year.unique()
    for grade, ys in years.items():
        for year in ys:
            wanted = [m for m in MEASURES if m in CORE_MEASURES or (grade == 12 and (year >= 2018 or "social" not in m))]
            missing = set(wanted) - set(result.measure[(result.grade == grade) & (result.year == year)])
            if missing:
                print(f"NOTE grade {grade}, {year}: no {', '.join(sorted(missing))}")
    low = result[result.n < 0.8 * result.asked]
    for r in low.itertuples():
        print(f"NOTE {r.measure}, grade {r.grade}, {r.year}: only {r.n} of {r.asked} answered")
    files = args.compare if args.compare is not None else [
        f for f in (intermediate_dir("time_use") / n for n in ("twenge_2019_figures.csv", "mtf_dating_and_later.csv"))
        if f.exists()]
    if files:
        compare(result, files)
    else:
        print("\nNot checked against published values: pass them with --compare.")
    breakdowns = break_down(loaded)
    if len(breakdowns):
        summarise(result, breakdowns)
    out = folder / "mtf_yearly_percentages.csv"
    out_groups = folder / "mtf_yearly_breakdowns.csv"
    for table, file in ((result, out), (breakdowns, out_groups)):
        try:
            table.to_csv(file, index=False)
        except OSError as e:
            sys.exit(f"Couldn't write {file} ({type(e).__name__}). Close it if it's open, and run this again.")
    print(f"\nWrote {out}\nWrote {out_groups}" + (f"; {failed} file(s) skipped, listed above" if failed else ""))


if __name__ == "__main__":
    main()
