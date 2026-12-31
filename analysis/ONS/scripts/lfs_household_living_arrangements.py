"""Coupling, living with parents and having children by age, sex and education in the UK, from the April-June
Labour Force Survey household files. For a person to run: the UK Data Service licence bars AI tools, so an agent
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
FAMILY_TYPES = range(1, 20)
# Highest qualification, renamed as the questions changed: 1 is degree or equivalent, 7 is don't know.
QUALIFICATION = ["HIQUL22D", "HIQUL15D", "HIQUL11D", "HIQUAL8D", "HIQUAL5D", "HIQUAL4D", "HIQUALD"]
EDUCATION_FROM = 25  # younger people may still be studying

ARRANGEMENTS = ["partner", "parents", "alone", "other"]
CHILD_MEASURES = ["dependent_child", "child_under_1"]
MEASURES = [*ARRANGEMENTS, "married", "cohabiting", *CHILD_MEASURES]
ADDITIVE = [set(ARRANGEMENTS), {"partner", "married", "cohabiting"}]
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
    """The newest household weight. Older files may call it HHWT, which on its own also counts people."""
    for prefix in ("PHHWT", "HHWT"):
        years = {int(m[1]): n for u, n in names.items() if (m := re.fullmatch(prefix + r"(\d\d)", u))}
        if years:
            return years[max(years, key=lambda y: y + 100 * (y < 90))]
    raise Problem("no PHHWT or HHWT household weight; is this a household dataset?")


def survey_year(ref):
    """Four-digit year most interviews were in: older files give two digits."""
    year = int(ref[ref >= 0].mode().iloc[0])
    return year if year > 1000 else year + (1900 if year > 90 else 2000)


def load(path):
    """(year, one row per person aged 16-49, the variables used)."""
    with pd.io.stata.StataReader(path) as reader:
        names = {n.upper(): n for n in reader.variable_labels()}
    used = {
        "ref_year": pick(names, "REFWKY"),
        "month": pick(names, "REFWKM"),
        "sex": pick(names, "SEX"),
        "age": pick(names, "AGE", "AGEEUL"),
        "family": pick(names, "FUTYPE6", "FUTYPE"),
        "relation": pick(names, "RELHFU"),
        "youngest": pick(names, "AYFL19"),
        "household": pick(names, "HSERIALP", "HSERIAL", "TOTNUM"),
        "weight": weight_name(names),
    }
    try:
        used["qualification"] = pick(names, *QUALIFICATION)
    except Problem:
        pass  # the file still gives everything but the education breakdown
    if "HALLRES" in names:  # 1 is living in a hall of residence; they are listed at their parents' address
        used["halls"] = names["HALLRES"]
    df = pd.read_stata(path, columns=list(used.values()), convert_categoricals=False, convert_dates=False)
    df = df.rename(columns={v: k for k, v in used.items()})
    df["weight"] = df.weight.astype(float)  # some files store it as 16-bit integers, which overflow when squared
    months = set(df.month[df.month > 0].unique())
    if not months & {4, 5, 6} or len(months & set(range(8, 13))) > 0:
        raise Problem("not an April-June file")
    year = survey_year(df.ref_year)
    # A single-person household has one row, so count rows before leaving anyone out.
    size = df.household if used["household"].upper() == "TOTNUM" else df.groupby("household").household.transform("size")
    single = used["age"].upper() == "AGE"
    age = df.age.where(df.age.isin(AGES)) if single else df.age.map(AGEEUL)
    keep = age.notna() & df.sex.isin([1, 2]) & (df.weight > 0)
    d = pd.DataFrame({"age": age, "size": size}).join(df[["sex", "family", "relation", "youngest", "weight"]])
    d["qualification"] = df.qualification if "qualification" in df else np.nan
    d["halls"] = df.halls == 1 if "halls" in df else False
    d = d[keep]
    unknown = ~(d.family.isin(FAMILY_TYPES) & d.relation.isin([1, 2, 3]))
    if unknown.mean() > 0.02:
        raise Problem(f"family type or relationship missing for {100 * unknown.mean():.0f}% of people aged 16-49")
    d = d[~unknown]
    d["age"] = d.age.astype(int).astype(str) if single else d.age
    return year, d, used


def halls_found(d, used):
    """Whether students in halls could be told apart, for the line printed per file."""
    if "halls" in used and (d.halls & (d.relation == 3)).any():
        return "HALLRES"
    return ("HALLRES MARKS NOBODY" if "halls" in used else "NO HALLRES") + ", so students in halls count as with parents"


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
    """The breakdowns: education from 25, and whether in a couple (for the measures of children only)."""
    q = d.qualification
    old_enough = d.age.str[:2].astype(int) >= EDUCATION_FROM
    d["education"] = (q == 1).map({True: "Degree", False: "No degree"}).where(q.between(1, 6) & old_enough)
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
    d = add_groups(measure(d))
    d["band"] = d.age.map(band)
    rows = []
    for sex, s in d.groupby("sex"):
        sex = {1: "Men", 2: "Women"}[sex]
        singles = s[~s.age.str.contains("-")]
        for ages in (singles.groupby("age"), s.groupby("band")):
            for age, a in ages:
                rows += rows_for(a, MEASURES, dict(year=year, sex=sex, age=age, breakdown="all", group="All"))
        for b, measures in (("education", MEASURES), ("union", CHILD_MEASURES)):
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
              f"{halls_found(d, used)}")
    if not tables:
        sys.exit("No file could be used.")
    raw = pd.concat([tables[y] for y in sorted(tables)], ignore_index=True)
    table = suppress(raw, ADDITIVE, KEYS)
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
