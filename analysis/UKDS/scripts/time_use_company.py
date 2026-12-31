"""Time alone and with people from outside the household by age in the UK, 2000-01 and 2014-15, from the Time Use
Surveys (studies 4504 and 8128).

Run by a person through run_ukds.py. Variable names and codes are from the Centre for Time Use Research's readme for the
2000 survey and public code that uses the data. In 2000 people weren't asked who they were with while asleep, at work
or studying, so those activities are left out of both years.
"""

import numpy as np
import pandas as pd

import restricted_tables as rt

OUTPUT = "time_use_company.csv"
OLD, NEW = "4504", "8128"
SLOTS = [f"{i:03d}" for i in range(1, 145)]  # ten minutes each
COMPANY = ["alone", "known_others", "household_adults"]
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


def old(folder):
    ids = {"a": ["sn1"], "b": ["sn2"], "c": ["sn3"]}
    diary = people = None
    for path in rt.stata_files(folder):
        names = rt.variables(path)
        if {"act1_001", "wit0_001"} <= set(names):
            wanted = {**ids, "weight": ["wtdry_ug"], **{f"{v}_{s}": [f"{v}_{s}"] for v in ("act1", "wit0", "wit3", "wit4") for s in SLOTS}}
            diary = rt.read(path, wanted, wanted)
        elif {"iage", "isex", "sn3"} <= set(names):
            people = rt.read(path, {**ids, "age": ["iage"], "sex": ["isex"]}, [*ids, "age", "sex"])
    if diary is None or people is None:
        raise rt.Problem("2000 survey: no diary or no individual file with the expected variables")
    act = diary[[f"act1_{s}" for s in SLOTS]].to_numpy()
    use = asked(act) & ~missing(act)
    out = diary[["a", "b", "c", "weight"]].copy()
    for m, v in zip(COMPANY, ("wit0", "wit4", "wit3")):
        out[m] = 10.0 * ((diary[[f"{v}_{s}" for s in SLOTS]].to_numpy() == 1) & use).sum(axis=1)
    out = out[10 * missing(act).sum(axis=1) <= MAX_MISSING]
    out = out.merge(people.drop_duplicates(["a", "b", "c"]), on=["a", "b", "c"])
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
            people = rt.read(path, {"home": ["serial"], "number": ["pnum"], "age": ["dvage"], "sex": ["dmsex"]})
    if d is None or people is None:
        raise rt.Problem(f"2014-15 survey: no {'diary file with a row per activity' if d is None else 'file with DMSEX and DVAGE'}")
    d["household_adults"] = d[[c for c in ("spouse", "other", "mother", "father") if c in d]].eq(1).any(axis=1)
    use = asked(d.activity) & ~missing(d.activity)
    for m in COMPANY:
        d[m] = d.minutes.where((d[m] == 1) & use, 0).astype(float)
    d["gap"] = d.minutes.where(missing(d.activity), 0)
    key = ["home", "number", "day"]
    out = d.groupby(key, as_index=False).agg({**{m: "sum" for m in COMPANY}, "gap": "sum", "minutes": "sum",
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
        if len(d) and not 30 < np.average(d.alone, weights=d.weight) < 600:
            print("  CHECK: time alone looks misread. Tell the agent")
    if not table:
        raise rt.Problem("neither survey could be used")
    return rt.finish(table)
