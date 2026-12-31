"""Coupling and children by age, own earnings, degree and housing in the UK, from Households Below Average Income (study
5828). For a person to run: the UK Data Service licence bars AI tools, so an agent must not open the files or run
this on them. research/hbai-run.md has the steps. Written from DWP's published methodology report and public code
that uses the dataset, without the data or the Service's guides.

    pixi run python analysis/DWP/scripts/hbai_coupling_by_earnings.py C:/Users/<you>/restricted/ukds/5828

The folder must be outside the repo and hold the unzipped Stata downloads. Writes checked/hbai_coupling.csv into it:
weighted percentages with small cells blanked. It prints the years found, which of the variables below are missing or
empty, and gaps from the Labour Force Survey table in the repo, without file names, so the output can be shared.
"""

import argparse
import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from common.paths import intermediate_dir
from common.restricted import check_folder, codes_labelled, suppress, write_checked

BANDS = [(20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49)]  # some at 16-19 count as children
FIRST_YEAR = 1994  # YEAR 1 is the financial year 1994/95
# Every row is a person. HD and SP variables describe the head of their family (benefit unit) and the head's partner,
# and are the same on every row of the family, so one row per family gives all its adults. The person numbers aren't
# used to find them, because some are empty in early years.
REQUIRED = {
    "year": ["YEAR"],
    "household": ["SERNUM"],
    "family": ["BENUNIT"],  # 1 holds the household reference person
    "age_hd": ["AGEHD"],
    "age_sp": ["AGESP"],
    "sex_hd": ["SEXHD"],
    "sex_sp": ["SEXSP"],  # not 1 or 2 if there is no partner
    "children": ["DEPCHLDB"],
}
WEIGHTS = ["GS_INDAD", "GS_INDPP", "GS_INDBU", "GS_NEWBU"]  # per adult, person or family; the first one filled in is used
OPTIONAL = {  # the table leaves out what needs a variable the file lacks
    "spouse": ["PERSONSP"],  # only to check SEXSP against
    "under_2": ["KID0_1"],
    "tenure": ["PTENTYP2"],
    "job_hd": ["ESGJOBHD"],
    "job_sp": ["ESGJOBSP"],
    "self_hd": ["ESGRSEHD"],
    "self_sp": ["ESGRSESP"],
    # On each adult's own row, unlike the rest. DWP corrected EDATTAIN from 2022 (the year ending 2022, so 2021/22), and says
    # earlier years have errors.
    "person": ["PERSON"],
    "person_hd": ["PERSONHD"],
    "attainment": ["EDATTAIN"],
}
EDUCATION = ["person", "person_hd", "attainment"]
DEGREE_KNOWN = 0.8  # least share of people whose education must be recorded for a year to be used
# No public guide gives the codes, so the degree one is found by the words in its label.
DEGREE, NOT_DEGREE = r"degree", r"below|no degree|not degree|non-degree|less than|other than|without|under degree"
EDUCATION_FROM = 25  # younger people may still be studying
EARNINGS = ["job_hd", "job_sp", "self_hd", "self_sp"]
TENURE = {1: "Social rent", 2: "Social rent", 3: "Private rent", 4: "Private rent", 5: "Owned", 6: "Owned"}
OTHER_HOME = "Someone else's home"  # not in the householder's family: with parents, or a housemate
HOUSING = {"owned": "Owned", "private_rent": "Private rent", "social_rent": "Social rent", "others_home": OTHER_HOME}
FAMILY = ["partner", "dependent_child", "child_under_2"]
EARNING_SHARE = (0.5, 0.95)  # believable share of people aged 20-49 with earnings; outside it they were misread
THIRDS = ["Lowest third", "Middle third", "Highest third"]
KEYS = ["year", "sex", "age", "breakdown", "group"]
CHUNK = 100_000  # rows; the files have hundreds of variables, too many to hold in memory at once


class Problem(Exception):
    """Something the person needs to know about a file; its message never quotes data."""


def choose(path):
    """The file's own spelling of each variable needed, by the names used here."""
    with pd.io.stata.StataReader(path) as reader:
        names = {n.upper(): n for n in reader.variable_labels()}
    used = {}
    for wanted in (REQUIRED, OPTIONAL):
        for key, options in wanted.items():
            found = next((names[o] for o in options if o in names), None)
            if found:
                used[key] = found
            elif wanted is REQUIRED:
                raise Problem(f"no {' or '.join(options)}, so not the file with a row per person")
    used.update({w: names[w] for w in WEIGHTS if w in names})
    if not any(w in used for w in WEIGHTS):
        raise Problem(f"no {' or '.join(WEIGHTS)}, so not the file with a row per person")
    return used


def families(df):
    """One row per family, with its weight."""
    if not df.year.between(1, 60).all():
        raise Problem("YEAR isn't numbered from 1 for 1994/95")
    df = df.assign(year=df.year.astype(int) + FIRST_YEAR - 1)
    weights = [w for w in WEIGHTS if w in df]
    # Children's rows may have no adult weight, so take the largest in the family.
    f = df.groupby(["year", "household", "family"], as_index=False).agg(
        {c: "max" if c in weights else "first" for c in df.columns if c not in ("year", "household", "family")})
    f["weight"] = np.nan
    f["weight_used"] = ""
    for year, y in f.groupby("year"):
        w = next((w for w in weights if (y[w] > 0).mean() > 0.9), None)
        if w:
            f.loc[y.index, "weight"] = y[w].astype(float)
            f.loc[y.index, "weight_used"] = w
    return f


def degrees(df, codes):
    """Whether the head of each family and the head's partner have a degree, by family. Blank where it isn't known.

    Only adults have a level, and a family has at most two, so whoever else has one is the partner."""
    known = df[(df.attainment > 0) & (df.person_hd > 0)]
    known = known.assign(degree=known.attainment.isin(codes).astype(float)).sort_values("person", kind="stable")
    head = known.person == known.person_hd
    keys = ["year", "household", "family"]
    return pd.DataFrame({"degree_hd": known[head].groupby(keys).degree.first(), "degree_sp": known[~head].groupby(keys).degree.first()})


def adults(f):
    """One row per adult aged 20-49, from one row per family: its head, and the head's partner if there is one."""
    couple = f.sex_sp.isin([1, 2])
    parts = []
    for who, rows in (("hd", f), ("sp", f[couple])):
        d = rows[["year", "weight"]].copy()
        d["age"] = rows[f"age_{who}"]
        d["sex"] = rows[f"sex_{who}"].map({1: "Men", 2: "Women"})
        d["partner"] = couple[rows.index]
        d["dependent_child"] = rows.children > 0
        if "under_2" in rows:
            d["child_under_2"] = rows.under_2 > 0
        if all(k in rows for k in EARNINGS):
            # Blank where someone has no income of that kind. A loss from self-employment is negative.
            d["earnings"] = rows[f"job_{who}"].fillna(0).clip(lower=0) + rows[f"self_{who}"].fillna(0)
        if "degree_hd" in rows:
            d["degree"] = rows[f"degree_{who}"].where(d.age >= EDUCATION_FROM)
        if "tenure" in rows:
            known = rows.tenure.isin(TENURE)
            d["housing"] = rows.tenure.map(TENURE).where(rows.family == 1, OTHER_HOME).where(known)
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    return d[d.age.between(BANDS[0][0], BANDS[-1][1]) & d.sex.notna() & (d.weight > 0)].reset_index(drop=True)


def load(path, degree_codes=()):
    """(adults aged 20-49 from every year in the file, the weight used each year, notes on empty variables)."""
    used = choose(path)
    parts = []
    with pd.read_stata(path, columns=list(used.values()), convert_categoricals=False, convert_dates=False,
                       chunksize=CHUNK) as reader:
        for chunk in reader:
            parts.append(chunk.rename(columns={v: k for k, v in used.items()}))
    df = pd.concat(parts, ignore_index=True)
    names = {k: o[0] for k, o in {**REQUIRED, **OPTIONAL}.items()} | {w: w for w in WEIGHTS}
    f = families(df)
    education = set(EDUCATION) <= set(used)
    codes = list(degree_codes) or codes_labelled(path, used["attainment"], DEGREE, NOT_DEGREE) if education else []
    if codes:
        years = df.assign(year=df.year.astype(int) + FIRST_YEAR - 1)
        f = f.join(degrees(years, codes), on=["year", "household", "family"])
    notes = {}
    for year, y in f.groupby("year"):
        empty = [names[k] for k in used if k in y and k not in ("year", *EDUCATION) and not (y[k] > 0).any()]
        notes[year] = [f"{', '.join(empty)} empty"] if empty else []
        if "spouse" in y and (y.spouse > 0).any():
            differ = ((y.spouse > 0) != y.sex_sp.isin([1, 2])).mean()
            if differ > 0.005:
                notes[year].append("PERSONSP and SEXSP disagree on who has a partner")
        if education and not codes:
            notes[year].append("NO DEGREE LABEL in EDATTAIN")
        elif education and y.degree_hd.isna().all():
            notes[year].append("EDATTAIN or PERSONHD empty")
        elif education and y.degree_hd.eq(1).sum() == 0:
            notes[year].append("NOBODY HAS A DEGREE")
        if len(set(y.age_hd[y.age_hd.between(20, 49)])) < 30:
            notes[year].append("AGEHD isn't in single years")
    d = adults(f)
    d["band"] = pd.cut(d.age, [a - 1 for a, _ in BANDS] + [BANDS[-1][1]], labels=[f"{a}-{b}" for a, b in BANDS])
    return d.assign(band=d.band.astype(str)), f.groupby("year").weight_used.first().to_dict(), notes, used


def is_linked(path):
    """Whether the file's benefit incomes come from administrative records, which its name says."""
    return "admin" in path.name.lower()


def thirds(d):
    """Own earnings compared with people of the same age band, sex and year: none, or a weighted third of earners."""
    out = pd.Series("No earnings", index=d.index, dtype=object)
    for _, e in d[d.earnings > 0].groupby(["sex", "band"]):
        e = e.sort_values("earnings", kind="stable")
        # The share of earners below each amount, so that people on the same amount stay together.
        below = (e.weight.cumsum() - e.weight).groupby(e.earnings).transform("min") / e.weight.sum()
        out[e.index] = np.array(THIRDS, dtype=object)[(below * 3).astype(int).clip(0, 2)]
    return out


def rows_for(d, measures, keys):
    """Weighted percentage, standard error and unweighted counts for each measure.

    The standard error allows for unequal weights but not for the survey's clustering, so it is too small."""
    w = d.weight
    neff = w.sum() ** 2 / (w**2).sum()
    for m in measures:
        p = float((w * d[m]).sum() / w.sum())
        yield {**keys, "measure": m, "percent": round(100 * p, 1), "se": round(100 * np.sqrt(p * (1 - p) / neff), 1),
               "count": int(d[m].sum()), "n": len(d)}


def tabulate(year, d):
    """One row per measure, sex, age band and breakdown for a year."""
    d = d.copy()
    family = [m for m in FAMILY if m in d]
    has_housing = "housing" in d and d.housing.notna().mean() > 0.95
    if has_housing:
        for m, name in HOUSING.items():
            d[m] = d.housing == name
    has_earnings = "earnings" in d and EARNING_SHARE[0] < np.average(d.earnings > 0, weights=d.weight) < EARNING_SHARE[1]
    if has_earnings:
        d["any_earnings"] = d.earnings > 0
        d["third"] = thirds(d)
    old = d.age >= EDUCATION_FROM
    # Pensioners have no level, but nobody here is that old.
    has_degree = "degree" in d and d.degree[old].notna().mean() > DEGREE_KNOWN
    if has_degree:
        d["any_degree"] = d.degree
        d["education"] = d.degree.map({1: "Degree", 0: "No degree"})
    rows = []
    for (sex, age), a in d.groupby(["sex", "band"]):
        keys = dict(year=year, sex=sex, age=age)
        rows += rows_for(a, family + (["any_earnings"] if has_earnings else []), {**keys, "breakdown": "all", "group": "All"})
        if has_earnings:
            for g, e in a.groupby("third"):
                rows += rows_for(e, family, {**keys, "breakdown": "earnings", "group": g})
        if has_degree and a.education.notna().any():
            known = a.dropna(subset=["education"])
            rows += rows_for(known, ["any_degree"], {**keys, "breakdown": "all", "group": "All"})
            for g, e in known.groupby("education"):
                rows += rows_for(e, family, {**keys, "breakdown": "education", "group": g})
        if has_housing:
            known = a.dropna(subset=["housing"])
            rows += rows_for(known, HOUSING, {**keys, "breakdown": "all", "group": "All"})
            for g, e in known.groupby("housing"):
                rows += rows_for(e, family, {**keys, "breakdown": "housing", "group": g})
            couples = known[known.partner]
            for g, e in couples.groupby("housing"):
                rows += rows_for(e, [m for m in family if m != "partner"],
                                 {**keys, "breakdown": "couples_by_housing", "group": g})
    return pd.DataFrame(rows)


def hide_siblings(table):
    """If one group of a breakdown is blank, blank the smallest other one: it could be worked out from the total."""
    t = table.copy()
    split = t[t.breakdown != "all"]
    for _, g in split.groupby(["year", "sex", "age", "breakdown", "measure"]):
        if g.suppressed.sum() == 1 and len(g) > 1:
            i = g[~g.suppressed].n.idxmin()
            t.loc[i, ["percent", "se"]] = np.nan
            t.loc[i, "suppressed"] = True
    return t


def compare(table, lfs):
    """Print how far coupling and having children are from the Labour Force Survey, a separate survey."""
    ours = table[table.breakdown == "all"]
    theirs = lfs[lfs.breakdown == "all"]
    both = ours.merge(theirs, on=["year", "sex", "age", "measure"], suffixes=("", "_lfs"))
    both = both.dropna(subset=["percent", "percent_lfs"])
    if both.empty:
        print("\nNo years in common with the Labour Force Survey table.")
        return
    both["gap"] = both.percent - both.percent_lfs
    print("\nGap from the Labour Force Survey, in points (positive if higher here):")
    for m, g in both.groupby("measure"):
        print(f"  {m}: average {g.gap.mean():+.1f}, largest {g.gap.abs().max():.1f}, {len(g)} values")
        for by in ("sex", "age", "year"):
            print(f"    by {by}: " + ", ".join(f"{k} {v:+.1f}" for k, v in g.groupby(by).gap.mean().items()))


def run(folder, degree_codes=()):
    """Make the table from every person-level file under the folder and write it."""
    paths = sorted(p for p in folder.rglob("*") if p.suffix.lower() == ".dta" and "checked" not in p.parts)
    if not paths:
        sys.exit(f"No .dta files under {folder}. Download the Stata version and unzip it.")
    tables, source, notes, skipped = {}, {}, {}, {}
    # Years with and without linked records come in separate files, and each may come in several years' prices.
    # Prices don't change the ranking, so the first file is used for each year, linked ones before others.
    for path in sorted(paths, key=lambda p: (not is_linked(p), p.name)):
        try:
            d, weights, empty, used = load(path, degree_codes)
        except Problem as e:
            skipped[str(e)] = skipped.get(str(e), 0) + 1
            continue
        except (ValueError, KeyError, OSError, EOFError, struct.error) as e:
            reason = f"CAN'T BE READ ({type(e).__name__}); unzip it again"
            skipped[reason] = skipped.get(reason, 0) + 1
            continue
        for year in sorted(set(weights) - set(tables)):
            y = d[d.year == year]
            notes[year] = empty[year] + [f"no {o[0]}" for k, o in OPTIONAL.items() if k not in used]
            if y.empty:
                notes[year].append("NO ADULTS FOUND")
                continue
            tables[year], source[year] = tabulate(year, y), is_linked(path)
            notes[year].insert(0, f"weight {weights[year]}")
            if "degree" in y and "education" not in set(tables[year].breakdown):
                known = 100 * y.degree[y.age >= EDUCATION_FROM].notna().mean()
                notes[year].append(f"DEGREE LEFT OUT: education recorded for {known:.0f}% of people")
            if "earnings" in y and "earnings" not in set(tables[year].breakdown):
                most = np.average(y.earnings > 0, weights=y.weight) > EARNING_SHARE[1]
                notes[year].append(f"EARNINGS LEFT OUT: {'nearly everyone has' if most else 'fewer than half have'} some")
    print(f"{len(paths)} files")
    for reason, count in skipped.items():
        print(f"  {count} skipped: {reason}")
    for year in sorted(notes):
        print(f"  {year}: {'; '.join(notes[year])}")
    if not tables:
        sys.exit("No file could be used. Tell the agent the reasons above.")
    raw = pd.concat([tables[y] for y in sorted(tables)], ignore_index=True)
    table = hide_siblings(suppress(raw, [set(HOUSING)], KEYS))
    table["linked"] = table.year.map(source)
    print(f"\nFinancial years from {min(tables)}/{(min(tables) + 1) % 100:02d} to {max(tables)}/{(max(tables) + 1) % 100:02d}")
    gaps = sorted(set(range(min(tables), max(tables) + 1)) - set(tables))
    if gaps:
        print(f"NOTE no data for {', '.join(map(str, gaps))}")
    for name, column in (("housing", "owned"), ("under-2s", "child_under_2")):
        without = [y for y in sorted(tables) if column not in set(tables[y].measure)]
        if without:
            print(f"NOTE no {name} for {', '.join(map(str, without))}")
    without = [y for y in sorted(tables) if "education" not in set(tables[y].breakdown)]
    if without:
        print(f"NOTE no degree for {', '.join(map(str, without))}")
    without = [y for y in sorted(tables) if "earnings" not in set(tables[y].breakdown)]
    if without:
        print(f"NOTE no earnings for {', '.join(map(str, without))}")
    print(f"{len(table)} figures, {int(table.suppressed.sum())} blanked because they rest on too few people")
    lfs = intermediate_dir("ONS") / "lfs_living_arrangements.csv"
    if lfs.exists():
        lfs = pd.read_csv(lfs)
        degree = lfs[(lfs.breakdown == "level_share") & (lfs.measure == "share_degree")]
        compare(table, pd.concat([lfs, degree.assign(breakdown="all", group="All", measure="any_degree")]))
    out = write_checked(table, folder, "hbai_coupling.csv")
    print(f"\nWrote {out}")
    return table


def main():
    ap = argparse.ArgumentParser(description="Coupling and children by age, own earnings, degree and housing from HBAI.")
    ap.add_argument("folder", type=Path, help="folder outside the repo with the unzipped Stata downloads")
    ap.add_argument("--degree-codes", type=int, nargs="+", default=[], metavar="CODE",
                    help="EDATTAIN codes for a degree or above, from the variables guide, if the script can't find the label")
    args = ap.parse_args()
    run(check_folder(args.folder), args.degree_codes)


if __name__ == "__main__":
    main()
