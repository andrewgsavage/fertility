"""NHANES 1999-2016 sexual behaviour questionnaire (SXQ): US adults, by age, sex and two-year cycle.

Self-interviewed at the examination centre, weight WTMEC2YR. 1999-2004 asks about sexual intercourse;
2005 on asks about vaginal, anal or oral sex, so the two are different measures. Public ages are 20-59
(18 up from 2009). "No vaginal or anal sex in the past 12 months" (2005 on) counts never had sex, answered
"never" to SXQ610, and those not asked SXQ610 who reported no opposite-sex partner in the past year.

Inputs: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/<year>/DataFiles/ in data_dir("SURVEYS")/nhanes.
Output: research/data/survey_nhanes_sexual_behaviour.csv
"""

import numpy as np
import pandas as pd

from common.paths import REPO, data_dir

DIR = data_dir("SURVEYS") / "nhanes"
OUT = REPO / "research" / "data" / "survey_nhanes_sexual_behaviour.csv"
BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/"
CYCLES = [(1999, ""), (2001, "_B"), (2003, "_C"), (2005, "_D"), (2007, "_E"), (2009, "_F"), (2011, "_G"),
          (2013, "_H"), (2015, "_I")]
BANDS = [(18, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49), (20, 29), (30, 39), (40, 49), (20, 59)]


def flag(cond, base):
    return cond.astype(float).where(base.notna())


def first_of(m, *names):
    cols = [n for n in names if n in m]
    return m[cols].round().bfill(axis=1).iloc[:, 0] if cols else pd.Series(np.nan, index=m.index)


frames = []
for y, s in CYCLES:
    demo = pd.read_sas(DIR / f"DEMO{s}.xpt")[["SEQN", "RIDAGEYR", "RIAGENDR", "WTMEC2YR"]]
    m = pd.read_sas(DIR / f"SXQ{s}.xpt").merge(demo, on="SEQN")
    o = pd.DataFrame(dict(age=m.RIDAGEYR, sex=m.RIAGENDR.map({1: "male", 2: "female"}), w=m.WTMEC2YR))
    o["year"], o["cycle"], o["url"] = f"{y}-{y + 1}", y, f"{BASE}{y}/DataFiles/SXQ{s}.xpt"
    o["ever"] = first_of(m, "SXQ020", "SXQ021", "SXD021").map({1: 1.0, 2: 0.0})
    a = first_of(m, "SXD030", "SXD031")
    o["age1"] = a.where(a < 70)
    o.loc[o.ever == 0, "age1"] = 999  # not yet
    if y < 2005:
        men, women = first_of(m, "SXQ150", "SXQ190"), first_of(m, "SXQ120", "SXQ220")
    else:
        men, women = first_of(m, "SXQ510", "SXD510"), first_of(m, "SXQ450", "SXD450")
    part = men.where(m.RIAGENDR == 1, women)
    part = part.where(part < 7000)
    o["part"] = part.mask(o.ever == 0, 0)
    f = first_of(m, "SXQ610")
    f = f.where(f < 50)
    o["freq"] = f.mask(f.isna() & ((o.ever == 0) | (o.part == 0)), 0) if y >= 2005 else np.nan
    frames.append(o)
d = pd.concat(frames, ignore_index=True)

rows = []
for (year, sex), g in d.groupby(["year", "sex"]):
    old = g.cycle.iloc[0] < 2005
    act = "sexual intercourse" if old else "vaginal, anal or oral sex"
    agev = "SXD030" if old else "SXD031"
    meas = [(f"never had {act}", lambda b: 1 - b.ever, "SXQ020" if old else "SXQ021 or SXD021")]
    for k in (16, 18):
        meas.append((f"first {act} before age {k}", lambda b, k=k: flag(b.age1 < k, b.age1), agev))
    if not old:
        meas += [("no vaginal or anal sex in past 12 months (incl. never)", lambda b: flag(b.freq == 0, b.freq), "SXQ610 and partner items"),
                 ("vaginal or anal sex 1 to 11 times in past 12 months", lambda b: flag(b.freq.isin([1, 2]), b.freq), "SXQ610"),
                 ("vaginal or anal sex 12 to 51 times in past 12 months", lambda b: flag(b.freq == 3, b.freq), "SXQ610"),
                 ("vaginal or anal sex 52 or more times in past 12 months", lambda b: flag(b.freq >= 4, b.freq), "SXQ610")]
    for lo, hi in BANDS:
        if g.cycle.iloc[0] < 2009 and lo < 20:
            continue
        b = g[g.age.between(lo, hi)]
        for name, fn, var in meas:
            v = fn(b)
            ok = v.notna() & (b.w > 0)
            if ok.any():
                rows.append(dict(survey="NHANES", country="USA", year=year, sex=sex, age_low=lo, age_high=hi, measure=name,
                                 denominator="adults answering", value=round(100 * np.average(v[ok], weights=b.w[ok]), 2),
                                 unit="percent", n=int(ok.sum()), weighted="yes", source_url=b.url.iloc[0], locator=var))
pd.DataFrame(rows).to_csv(OUT, index=False, encoding="utf-8", lineterminator="\n")
print(len(rows))
print("Check 1999-2002 against Advance Data 384, tables 5, 6, 8 and 10 (ages 20-59)")
x = d[d.cycle.isin([1999, 2001])]
for sex, ever, none, young in [("male", 95.5, 15.4, 90.9), ("female", 96.3, 17.8, 90.9)]:
    b = x[(x.sex == sex) & x.ever.notna()]
    p = x[(x.sex == sex) & x.part.notna()]
    t = b[b.age < 30]
    print(sex, "ever had sex %.1f (published %.1f); 20-29 %.1f (%.1f); no opposite-sex partner in year %.1f (%.1f)" % (
        100 * np.average(b.ever, weights=b.w), ever, 100 * np.average(t.ever, weights=t.w), young,
        100 * np.average(p.part == 0, weights=p.w), none))
z = d[d.age.between(20, 49)]
print("share with no answer on ever had sex, 20-49", z.ever.isna().groupby(z.year).mean().round(3).to_dict())
z = z[z.ever.notna()]
print("of those, no frequency answer", z.freq.isna().groupby(z.year).mean().round(3).to_dict())
