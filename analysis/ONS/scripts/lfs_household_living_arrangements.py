"""Coupling, living with parents and having children by age, sex and education in the UK, from the April-June
Labour Force Survey household files (March-May in 1990 and 1992-1995). For a person to run: the UK Data Service licence bars AI tools, so an agent
must not open the files or run this on them. research/lfs-household-run.md has the steps. Written from the user
guides on the ONS website, without the data.

    pixi run python analysis/ONS/scripts/lfs_household_living_arrangements.py C:/Users/<you>/restricted/ukds/lfs-household

The folder must be outside the repo and hold the unzipped Stata downloads, one April-June file per year. Writes
checked/lfs_living_arrangements.csv into it: weighted percentages with small cells blanked. It prints years, which
of the guide's variables each file has, and gaps from ONS's published figures. Nothing else is written or printed.
"""

import argparse
import re
import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from common.paths import outputs_dir
from common.restricted import check_folder, suppress, write_checked

AGES = range(16, 50)
BANDS = [(16, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49)]
# AGEEUL replaces AGE in some files: single years 16-24 are codes 5-13, then five-year bands.
AGEEUL = {**{code: str(code + 11) for code in range(5, 14)},
          14: "25-29", 15: "30-34", 16: "35-39", 17: "40-44", 18: "45-49"}
# Type of family unit: FUTYPE to spring 2006 (codes 1-13), then FUTYPE6, which added 14-19.
MARRIED = {4, 5, 6, 17, 18, 19}  # includes civil partners
COHABITING = {3, 7, 8, 9, 14, 15, 16}  # 3 is any same-sex couple, before they were split up
ONE_PERSON = {1, 2}
# Before 1996 the type of family unit didn't separate marriage from cohabiting, and its codes changed. TFUADJ is 1992-1995, after
# ONS allowed for household members who were left out of the file. For 1990 a couple is a family unit with a head and a partner.
EARLY_COUPLE = 2  # TFUADJ: male head of a married or cohabiting family
EARLY_ONE_PERSON = 1  # THHADJ, or TYPEHH in 1990: one-person household
NOT_EARLY = ["married", "cohabiting"]
FAMILY_TYPES = range(1, 20)
# Highest qualification, renamed as the questions changed. The guides for 1992-2002, 2021, 2022, 2023 and 2026 give the same codes for
# HIQUALD, HIQUL11D, HIQUL15D and HIQUL22D: 1 degree or equivalent, 2 higher education, 3 A level, 4 GCSE A*-C, 5 other, 6 none, 7 don't know.
QUALIFICATION = ["HIQUL22D", "HIQUL15D", "HIQUL11D", "HIQUAL8D", "HIQUAL5D", "HIQUAL4D", "HIQUALD"]
# Other is kept apart from none because much of it is foreign qualifications (Berrington, Stone and Falkingham 2009, note 22).
LEVELS = {2: "Higher education or A level", 3: "Higher education or A level", 4: "GCSE A*-C", 5: "Other qualification",
          6: "No qualification"}
LEVEL_SHARES = {"share_degree": "Degree", "share_a_level": LEVELS[3], "share_gcse": LEVELS[4], "share_other": LEVELS[5], "share_none": LEVELS[6]}
# Country of birth, and its codes for the UK. CRY to 2000, CRY01 to 2011, CRY12 since. CRY01 moved to CRY12's codes in 2007.
NEW_UK = [921, 922, 923, 924, 926]
BIRTHPLACE = {"CRY12": NEW_UK, "CRY01": [1, 2, 3, 4, 5, *NEW_UK], "CRY": [1]}
UK_BORN_SHARE = (0.65, 0.97)  # believable share of people aged 16-49 born in the UK; outside it the codes were misread
EDUCATION_FROM = 25  # younger people may still be studying
# From 20 the breakdowns by education leave out full-time students. These codes of current education received, CURED to 2007 and CURED8
# since, are ONS's definition of one (volume 3 of the guides for 2002, 2007, 2010, 2013, 2017, 2022 and 2026).
EDUCATION_FROM_NOT_STUDENTS = 20
STUDENT = {1, 2, 3}  # at school, on a sandwich course, full time at university or college

ARRANGEMENTS = ["partner", "parents", "alone", "other"]
CHILD_MEASURES = ["dependent_child", "child_under_1"]
MEASURES = [*ARRANGEMENTS, "married", "cohabiting", *CHILD_MEASURES]
ADDITIVE = [set(ARRANGEMENTS), {"partner", "married", "cohabiting"}, set(LEVEL_SHARES)]
# Groups that add up to another published group, as (breakdown, group): one hidden part could be worked out from the rest.
PARTS = [
    [("level", g) for g in dict.fromkeys(LEVELS.values())],
    [("born", "UK"), ("born", "Elsewhere")],
    [("student", "Full-time student"), ("student", "Not a full-time student")],
    *[[("education_uk_born", g), ("education_born_elsewhere", g)] for g in ("Degree", "No degree")],
]
BREAKDOWNS = ["education", "level", "born", "education_uk_born", "education_born_elsewhere", "student"]
KEYS = ["year", "sex", "age", "breakdown", "group"]


class Problem(Exception):
    """Something the person needs to know about a file; its message never quotes data."""


def pick(names, *wanted):
    """The first wanted variable the file has, as spelt in the file."""
    for w in wanted:
        if w in names:
            return names[w]
    raise Problem(f"no {' or '.join(wanted)}")


def weight_name(names):
    """The newest household weight. Older files may call it HHWT, which on its own also counts people. The first releases had
    HHWT2, revised in 2000, or NEWHHWT before that."""
    for prefix in ("PHHWT", "HHWT"):
        years = {int(m[1]): n for u, n in names.items() if (m := re.fullmatch(prefix + r"(\d\d)", u))}
        if years:
            return years[max(years, key=lambda y: y + 100 * (y < 90))]
    for name in ("HHWT2", "NEWHHWT"):
        if name in names:
            return names[name]
    raise Problem("no PHHWT, HHWT or NEWHHWT household weight; is this a household dataset?")


def survey_year(ref):
    """Four-digit year most interviews were in: older files give two digits."""
    year = int(ref[ref >= 0].mode().iloc[0])
    return year if year > 1000 else year + (1900 if year > 90 else 2000)


def load(path):
    """(year, one row per person aged 16-49, the variables used)."""
    with pd.io.stata.StataReader(path) as reader:
        names = {n.upper(): n for n in reader.variable_labels()}
    early = "FUTYPE6" not in names and "FUTYPE" not in names
    spring_1990 = early and "RELTOHOH" in names  # only that file has it; the rest of its date variables aren't documented
    used = {
        **({} if spring_1990 else {"ref_year": pick(names, "REFWKY"), "month": pick(names, "REFWKM")}),
        "sex": pick(names, "SEX"),
        "age": pick(names, "AGE", "AGEEUL"),
        "relation": pick(names, "RELHFU", "RELHOF"),
        "youngest": pick(names, "AYFL19"),
        "household": pick(names, "HSERIALP", "HSERIAL", *(["SERNO"] if spring_1990 else ["TOTNUM"])),
        "weight": weight_name(names),
    }
    if early:
        used["unit"] = pick(names, "FAMUNIT")
        used["home_type"] = pick(names, "THHADJ", "TYPEHH")
        if not spring_1990:
            used["family"] = pick(names, "TFUADJ")
    else:
        used["family"] = pick(names, "FUTYPE6", "FUTYPE")
    try:
        used["qualification"] = pick(names, *QUALIFICATION)
    except Problem:
        pass  # the file still gives everything but the education breakdown
    birthplace = next((v for v in BIRTHPLACE if v in names), None)
    if birthplace:
        used["birthplace"] = names[birthplace]
    student = next((v for v in ("CURED8", "CURED") if v in names), None)
    if student:
        used["student"] = names[student]
    if "HALLRES" in names:  # 1 is living in a hall of residence; they are listed at their parents' address
        used["halls"] = names["HALLRES"]
    df = pd.read_stata(path, columns=list(used.values()), convert_categoricals=False, convert_dates=False)
    df = df.rename(columns={v: k for k, v in used.items()})
    df["weight"] = df.weight.astype(float)  # some files store it as 16-bit integers, which overflow when squared
    if spring_1990:
        year = 1990
    else:
        months = set(df.month[df.month > 0].unique())
        if not months & {4, 5, 6} or len(months & set(range(8, 13))) > 0:
            raise Problem("not an April-June or March-May file")
        year = survey_year(df.ref_year)
    if early:
        df["family"] = early_family(df)
    # A single-person household has one row, so count rows before leaving anyone out.
    size = df.household if used["household"].upper() == "TOTNUM" else df.groupby("household").household.transform("size")
    single = used["age"].upper() == "AGE"
    age = df.age.where(df.age.isin(AGES)) if single else df.age.map(AGEEUL)
    keep = age.notna() & df.sex.isin([1, 2]) & (df.weight > 0)
    d = pd.DataFrame({"age": age, "size": size}).join(df[["sex", "family", "relation", "youngest", "weight"]])
    d["qualification"] = df.qualification if "qualification" in df else np.nan
    d["uk_born"] = df.birthplace.isin(BIRTHPLACE[birthplace]).where(df.birthplace > 0) if birthplace else np.nan
    d["student"] = df.student.isin(STUDENT) if "student" in df else np.nan  # not stated counts as not a student, as in ONS's HNOTSTUD
    d["halls"] = df.halls == 1 if "halls" in df else False
    d = d[keep]
    d.attrs["early"] = early
    unknown = ~(d.family.isin(FAMILY_TYPES) & d.relation.isin([1, 2, 3]))
    if unknown.mean() > 0.02:
        raise Problem(f"family type or relationship missing for {100 * unknown.mean():.0f}% of people aged 16-49")
    d = d[~unknown]
    d["age"] = d.age.astype(int).astype(str) if single else d.age
    return year, d, used


def early_family(df):
    """The type of family unit before 1996, in FUTYPE's codes as far as they go: 1 for one person living alone, 4 for any couple,
    married or not, and 10 for anyone else, which measure() counts as other."""
    pair = df.relation.eq(2).groupby([df.household, df.unit]).transform("any")
    if "family" in df:
        couple, known = df.family == EARLY_COUPLE, df.family > 0
    else:
        couple, known = pair, df.relation > 0
    out = pd.Series(10, index=df.index).where(~couple, 4)
    out = out.where(couple | (df.home_type != EARLY_ONE_PERSON), 1)
    return out.where(known, -9)


def halls_found(d, used):
    """Whether students in halls could be told apart, for the line printed per file."""
    if "halls" in used and (d.halls & (d.relation == 3)).any():
        return "HALLRES"
    return ("HALLRES MARKS NOBODY" if "halls" in used else "NO HALLRES") + ", so students in halls count as with parents"


def birthplace_check(d):
    """A warning for the line printed per file if the codes for the UK don't look right."""
    share = d.uk_born.dropna().astype(float).mean()  # not a number if the file has no country of birth
    low, high = UK_BORN_SHARE
    return f"; CHECK {100 * share:.0f}% BORN IN THE UK" if share < low or share > high else ""


def measure(d):
    """Add a 0/1 column per measure. A family unit's type is on every member, so only its head and their
    partner (RELHFU 1 and 2) are in the couple; RELHFU 3 is a never-married child without a child of their own.
    Students in halls are counted as other, as ONS counts them as not living with their parents."""
    adult = d.relation.isin([1, 2])
    out = pd.DataFrame(index=d.index)
    out["married"] = adult & d.family.isin(MARRIED)
    out["cohabiting"] = adult & d.family.isin(COHABITING)
    out["partner"] = out.married | out.cohabiting
    out["parents"] = (d.relation == 3) & ~d.halls
    out["alone"] = adult & d.family.isin(ONE_PERSON) & (d["size"] == 1)
    out["other"] = ~(out.partner | out.parents | out.alone)
    out["dependent_child"] = adult & d.youngest.between(0, 18)
    out["child_under_1"] = adult & (d.youngest == 0)
    return d.join(out)


def add_groups(d):
    """The breakdowns: education from 25, or from 20 for people who aren't full-time students, whether a student at 16-24, country of birth, and whether in a couple (for the measures of children only)."""
    q = d.qualification
    age = d.age.str[:2].astype(int)
    old_enough = (age >= EDUCATION_FROM) | ((age >= EDUCATION_FROM_NOT_STUDENTS) & d.student.eq(False))
    d["education"] = (q == 1).map({True: "Degree", False: "No degree"}).where(q.between(1, 6) & old_enough)
    d["level"] = q.map(LEVELS).where(old_enough)
    for m, name in LEVEL_SHARES.items():
        d[m] = d.education == name if name == "Degree" else d.level == name
    d["student"] = d.student.map({True: "Full-time student", False: "Not a full-time student"}).where(age < EDUCATION_FROM)
    d["born"] = d.uk_born.map({True: "UK", False: "Elsewhere"})
    d["education_uk_born"] = d.education.where(d.born == "UK")
    d["education_born_elsewhere"] = d.education.where(d.born == "Elsewhere")
    d["union"] = d.partner.map({True: "In a couple", False: "Not in a couple"})
    return d


def band(age):
    if "-" in age:
        return age
    return next(f"{a}-{b}" for a, b in BANDS if a <= int(age) <= b)


def rows_for(d, measures, keys):
    """Weighted percentage, standard error and unweighted counts for each measure.

    The standard error allows for unequal weights but not for people in one household being alike."""
    w = d.weight
    neff = w.sum() ** 2 / (w**2).sum()
    for m in measures:
        p = float((w * d[m]).sum() / w.sum())
        yield {**keys, "measure": m, "percent": round(100 * p, 1), "se": round(100 * np.sqrt(p * (1 - p) / neff), 1),
               "count": int(d[m].sum()), "n": len(d)}


def tabulate(year, d):
    """One row per measure, sex, age and breakdown for a year. Breakdowns are by age band only."""
    everything = [m for m in MEASURES if not (d.attrs.get("early") and m in NOT_EARLY)]
    d = add_groups(measure(d))
    d["band"] = d.age.map(band)
    rows = []
    for sex, s in d.groupby("sex"):
        sex = {1: "Men", 2: "Women"}[sex]
        singles = s[~s.age.str.contains("-")]
        for ages in (singles.groupby("age"), s.groupby("band")):
            for age, a in ages:
                rows += rows_for(a, everything, dict(year=year, sex=sex, age=age, breakdown="all", group="All"))
        for age, a in s.dropna(subset=["education"]).groupby("band"):
            rows += rows_for(a, LEVEL_SHARES, dict(year=year, sex=sex, age=age, breakdown="level_share", group="All"))
        for b, measures in (*((b, everything) for b in BREAKDOWNS), ("union", CHILD_MEASURES)):
            for (age, g), a in s.groupby(["band", b]):
                rows += rows_for(a, measures, dict(year=year, sex=sex, age=age, breakdown=b, group=g))
    return pd.DataFrame(rows)


def compare(table, published):
    """Print how far the share living with parents is from ONS's own figures from this survey."""
    ours = table[(table.measure == "parents") & (table.breakdown == "all")]
    known = published[(published.country == "United Kingdom") & published.source.str.contains("living with their parents")]
    known = known.assign(age=known.age.astype(str))[["sex", "age", "year", "parents"]]
    both = ours.merge(known, on=["sex", "age", "year"]).dropna(subset=["percent", "parents"])
    if both.empty:
        print("\nNo years in common with ONS's published figures.")
        return
    gap = both.percent - both.parents
    print(f"\nLiving with parents against ONS's published figures, {len(both)} values: average gap {gap.mean():+.1f} "
          f"points, largest {gap.abs().max():.1f}, {(gap.abs() > 2).sum()} over 2 points")
    by_year = gap.groupby(both.year).mean()
    by_age = gap.groupby(both.age).mean()
    print("Average gap by age: " + ", ".join(f"{a} {g:+.1f}" for a, g in by_age.items()))
    print("Average gap by year: " + ", ".join(f"{y} {g:+.1f}" for y, g in by_year.items()))


def main():
    ap = argparse.ArgumentParser(description="Living arrangements by age from the LFS household files.")
    ap.add_argument("folder", type=Path, help="folder outside the repo with the unzipped Stata downloads")
    folder = check_folder(ap.parse_args().folder)
    paths = sorted(p for p in folder.rglob("*") if p.suffix.lower() == ".dta")
    if not paths:
        sys.exit(f"No .dta files under {folder}. Download the Stata version and unzip it.")
    tables, failed = {}, 0
    for path in paths:
        try:
            year, d, used = load(path)
            if year in tables:
                raise Problem(f"a second file for {year}; keep one April-June file a year")
            tables[year] = tabulate(year, d)
        except Problem as e:
            failed += 1
            print(f"{path.name}: SKIPPED, {e}")
            continue
        except (ValueError, KeyError, OSError, EOFError, struct.error) as e:
            failed += 1
            print(f"{path.name}: SKIPPED, can't be read ({type(e).__name__}); download it again")
            continue
        picked = [used[k].upper() for k in ("age", "family", "household", "weight")]
        print(f"{path.name}: {year}; used {', '.join(picked)}, {used.get('qualification', 'NO QUALIFICATION').upper()}, "
              f"{used.get('birthplace', 'NO COUNTRY OF BIRTH').upper()}, "
              f"{used.get('student', 'NO CURRENT EDUCATION, so no education at 20-24').upper()}, "
              f"{halls_found(d, used)}{birthplace_check(d)}")
    if not tables:
        sys.exit("No file could be used.")
    raw = pd.concat([tables[y] for y in sorted(tables)], ignore_index=True)
    table = suppress(raw, ADDITIVE, KEYS, parts=PARTS)
    missing = sorted(set(range(min(tables), max(tables) + 1)) - set(tables))
    if missing:
        print(f"NOTE no file for {', '.join(map(str, missing))}")
    print(f"\n{len(table)} figures, {int(table.suppressed.sum())} blanked because they rest on too few people")
    published = outputs_dir("NSO") / "living_arrangements_anglo.csv"
    if published.exists():
        compare(table, pd.read_csv(published))
    out = write_checked(table, folder, "lfs_living_arrangements.csv")
    print(f"\nWrote {out}" + (f"; {failed} file(s) skipped, listed above" if failed else ""))


if __name__ == "__main__":
    main()
