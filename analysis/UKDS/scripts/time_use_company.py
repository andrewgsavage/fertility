"""Time alone and with people from outside the household by age in the UK, 2000-01 and 2014-15, from the Time Use
Surveys (studies 4504 and 8128).

Also time with a partner, for people whose only household member aged 15 or over is their partner. The 2000 diary has no
column for a partner, only one for other household members of that age, so for these couples it means the partner.

Run by a person through run_ukds.py. Variable names and codes are from the Centre for Time Use Research's readme for the
2000 survey and public code that uses the data, including Emily Fu's thesis (github.com/emilyfu1/thesis). In 2000 people weren't asked who they were with while asleep, at work
or studying, so those activities are left out of both years.
"""

import re

import numpy as np
import pandas as pd

import restricted_tables as rt

OUTPUT = "time_use_company.csv"
OLD, NEW = "4504", "8128"
REL = re.compile(r"^rel(\d\d)_(\d\d)$")
WIDE = {"20-24": "20-29", "25-29": "20-29", "30-34": "30-39", "35-39": "30-39"}
SLOTS = [f"{i:03d}" for i in range(1, 145)]  # ten minutes each
COMPANY = ["alone", "known_others", "household_adults"]
OLD_PARTNER, NEW_PARTNER = [1, 2], [1, 2, 3]  # relationship codes: spouse, cohabiting partner, civil partner
ALONE_TOGETHER = "Partner, no other adults"
MAX_MISSING = 90  # minutes with no activity recorded; the 2000 survey gave such diaries no weight


def asked(activity):
    """Whether the activity is one people were asked about in both years: not sleep, paid work or study."""
    return ~((activity >= 100) & (activity < 200) | (activity >= 1000) & (activity < 3000))


def missing(activity):
    return (activity < 0) | (activity >= 9960)


def summary(d):
    """Percentages of diary days with any such time, from minutes per day."""
    for m in COMPANY:
        d[f"any_{m}"] = (d[m] > 0).astype(float)
    return d


def unions(people, partnered, home, number):
    """Adds to one row per household member: whether they live with a partner, and whether nobody else there is 15 or over.

    partnered: rows of home and number for people with a partner in the household."""
    people = people.drop_duplicates([*home, number]).copy()
    pairs = partnered.drop_duplicates([*home, number]).assign(has_partner=1.0)
    people = people.merge(pairs, on=[*home, number], how="left")
    people["has_partner"] = people.has_partner.fillna(0.0)
    grown = (~people.age.between(0, 14)).groupby([people[h] for h in home]).transform("sum")
    people["union"] = np.where(people.has_partner == 0, "No partner", np.where(grown == 2, ALONE_TOGETHER, "Partner and other adults"))
    return people


def old(folder):
    ids = {"a": ["sn1"], "b": ["sn2"], "c": ["sn3"]}
    diary = people = grid = None
    for path in rt.stata_files(folder):
        names = rt.variables(path)
        if {"act1_001", "wit0_001"} <= set(names):
            wanted = {**ids, "weight": ["wtdry_ug"], **{f"{v}_{s}": [f"{v}_{s}"] for v in ("act1", "wit0", "wit3", "wit4") for s in SLOTS}}
            diary = rt.read(path, wanted, wanted)
        elif {"iage", "isex", "sn3"} <= set(names):
            people = rt.read(path, {**ids, "age": ["iage"], "sex": ["isex"]}, [*ids, "age", "sex"])
        elif {"sn1", "sn2"} <= set(names) and any(REL.match(n) for n in names):
            # rel02_01 is person 2's relationship to person 1.
            rel = {n: [n] for n in names if REL.match(n)}
            grid = rt.read(path, {"a": ["sn1"], "b": ["sn2"], **rel}, ["a", "b"])
    if diary is None or people is None:
        raise rt.Problem("2000 survey: no diary or no individual file with the expected variables")
    act = diary[[f"act1_{s}" for s in SLOTS]].to_numpy()
    use = asked(act) & ~missing(act)
    out = diary[["a", "b", "c", "weight"]].copy()
    for m, v in zip(COMPANY, ("wit0", "wit4", "wit3")):
        out[m] = 10.0 * ((diary[[f"{v}_{s}" for s in SLOTS]].to_numpy() == 1) & use).sum(axis=1)
    out = out[10 * missing(act).sum(axis=1) <= MAX_MISSING]
    if grid is None:
        print("  NOTE 2000 survey: no household file with REL01_02, so nothing on partners")
        people = people.drop_duplicates(["a", "b", "c"])
    else:
        long = grid.melt(["a", "b"])
        long = long[long.value.isin(OLD_PARTNER)]
        # Either of the two may be the one whose relationship was asked.
        parts = long.variable.str.extract(REL)
        both = pd.concat([long[["a", "b"]].assign(c=parts[i].astype(int)) for i in (0, 1)], ignore_index=True)
        people = unions(people, both, ["a", "b"], "c")
    out = out.merge(people, on=["a", "b", "c"])
    out["partner"] = out.household_adults
    return out.assign(period="2000-2001", person=out[["a", "b", "c"]].astype(str).agg("/".join, axis=1))


def new(folder):
    d = people = None
    for path in rt.stata_files(folder):
        names = rt.variables(path)
        if {"eptime", "withalone", "whatdoing"} <= set(names):
            wanted = {"home": ["serial"], "number": ["pnum"], "day": ["daynum"],
                      "weight": ["dia_wt_a"], "minutes": ["eptime"], "activity": ["whatdoing"], "alone": ["withalone"],
                      "known_others": ["withotheryk"], "spouse": ["withspouse"], "other": ["withother"],
                      "mother": ["withmother"], "father": ["withfather"]}
            d = rt.read(path, wanted, [k for k in wanted if k not in ("mother", "father")])
        elif {"serial", "pnum", "dmsex", "dvage"} <= set(names):
            relate = {f"relate{i}": [f"relate{i}"] for i in range(1, 11)}
            people = rt.read(path, {"home": ["serial"], "number": ["pnum"], "age": ["dvage"], "sex": ["dmsex"], **relate})
    if d is None or people is None:
        raise rt.Problem(f"2014-15 survey: no {'diary file with a row per activity' if d is None else 'file with DMSEX and DVAGE'}")
    relate = [c for c in people if c.startswith("relate")]
    if relate:
        partnered = people[people[relate].isin(NEW_PARTNER).any(axis=1)][["home", "number"]]
        people = unions(people.drop(columns=relate), partnered, ["home"], "number")
    else:
        print("  NOTE 2014-15 survey: no RELATE1, so nothing on partners")
    d["partner"] = d.spouse
    d["household_adults"] = d[[c for c in ("spouse", "other", "mother", "father") if c in d]].eq(1).any(axis=1)
    use = asked(d.activity) & ~missing(d.activity)
    for m in [*COMPANY, "partner"]:
        d[m] = d.minutes.where((d[m] == 1) & use, 0).astype(float)
    d["gap"] = d.minutes.where(missing(d.activity), 0)
    key = ["home", "number", "day"]
    out = d.groupby(key, as_index=False).agg({**{m: "sum" for m in [*COMPANY, "partner"]}, "gap": "sum", "minutes": "sum",
                                              "weight": "first"})
    if out.minutes.median() != 1440:
        print("  CHECK: diary days in 2014-15 don't add up to 24 hours. Tell the agent")
    out = out[out.gap <= MAX_MISSING].merge(people.drop_duplicates(["home", "number"]), on=["home", "number"])
    return out.assign(period="2014-2015", person=out.home.astype(str) + "/" + out.number.astype(str))


def run(root):
    table = []
    for study, load in ((OLD, old), (NEW, new)):
        try:
            d = summary(load(root / study))
        except rt.Problem as e:
            print(f"  SKIPPED: {e}")
            continue
        d["sex"], d["band"] = d.sex.map(rt.SEXES), rt.band(d.age)
        d = d[(d.weight > 0) & d.sex.notna() & d.band.notna()].reset_index(drop=True)
        both = pd.concat([d, d.assign(sex="Both")], ignore_index=True)
        print(f"  {d.period.iloc[0]}: read" if len(d) else f"  {study}: NOBODY FOUND")
        table += rt.rows(both, COMPANY, "all", unit="minutes a day")
        table += rt.rows(both, [f"any_{m}" for m in COMPANY], "all")
        if "union" in both:
            table += rt.rows(both, ["has_partner"], "all")
            # Ten-year bands as well, because some of these groups are small in five-year ones.
            wide = both.assign(band=both.band.map(WIDE))
            for d2 in (both, wide):
                table += rt.rows(d2, COMPANY, "union", unit="minutes a day")
                table += rt.rows(d2[d2.union == ALONE_TOGETHER], ["partner"], "union", unit="minutes a day")
            if not 0.2 < np.average(d.has_partner, weights=d.weight) < 0.8:
                print("  CHECK: the share with a partner looks misread. Tell the agent")
        if len(d) and not 30 < np.average(d.alone, weights=d.weight) < 600:
            print("  CHECK: time alone looks misread. Tell the agent")
    if not table:
        raise rt.Problem("neither survey could be used")
    return rt.finish(table)
