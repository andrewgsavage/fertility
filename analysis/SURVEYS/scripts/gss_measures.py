"""GSS 1988-2024: no sex in the past year, frequency, partners and partnership by age and sex (US).

Weighted with wtssps. Interviews were in person or by phone to 2018, mostly on the web in 2021 and
mixed since 2022. In 2012 people with no partner in the past year were
not asked sexfreq, so they are counted as "not at all" that year, and 2012 rows say so.
"pooled" rows join two or three survey years to raise the cell sizes.

Input: data_dir("GSS")/GSS_stata/gss7224_r3a.dta (see young_adults_no_sex_us.py in analysis/GSS/scripts).
Outputs: research/data/survey_gss_*.csv
"""

import sys
import warnings

import numpy as np
import pandas as pd

from common.paths import REPO, data_dir

warnings.simplefilter("ignore")
DATA = data_dir("GSS") / "GSS_stata" / "gss7224_r3a.dta"
OUT = REPO / "research" / "data"
URL = "https://gss.norc.org/content/dam/gss/get-the-data/documents/stata/GSS_stata.zip"
BANDS = [(18, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49), (18, 24), (18, 29), (25, 34), (18, 49)]
POOLS = [(1989, 1991), (1993, 1996), (1998, 2000), (2002, 2004), (2006, 2008), (2010, 2014), (2016, 2018), (2021, 2022)]


def load():
    cols = ["year", "age", "sex", "sexfreq", "partners", "marital", "posslq", "posslqy", "marcohab", "mode", "wtssps"]
    d = pd.read_stata(DATA, convert_categoricals=False, columns=cols)
    d["sexname"] = d.sex.map({1: "male", 2: "female"})
    d["sf"] = d.sexfreq.mask((d.year == 2012) & (d.partners == 0) & d.sexfreq.isna(), 0)
    return d[d.sexname.notna() & d.age.between(18, 49)]


def flag(cond, base):
    return cond.astype(float).where(base.notna())


def rows_for(d, denom, cols, locator, pooled=False, bands=BANDS, first=0):
    rows = []
    d = d[d.year >= first]
    if pooled:
        groups = [(f"{a}-{b}" if a != b else str(a), d[d.year.between(a, b)]) for a, b in POOLS]
    else:
        groups = [(str(int(y)), g) for y, g in d.groupby("year")]
    for year, g0 in groups:
        for sex in ("female", "male"):
            g = g0[g0.sexname == sex]
            for lo, hi in bands:
                b = g[g.age.between(lo, hi)]
                for name, fn in cols.items():
                    v = fn(b)
                    ok = v.notna() & b.wtssps.notna()
                    if ok.sum() == 0:
                        continue
                    note = "; 2012: partners=0 not asked sexfreq, counted as not at all" if "sexfreq" in locator and year in ("2012", "2010-2014") else ""
                    rows.append(dict(survey="GSS", country="USA", year=year, sex=sex, age_low=lo, age_high=hi,
                                     measure=name, denominator=denom,
                                     value=round(100 * np.average(v[ok], weights=b.wtssps[ok]), 2), unit="percent",
                                     n=int(ok.sum()), weighted="yes", source_url=URL, locator=locator + note))
    return rows


def save(rows, measure):
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"survey_gss_{measure}.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(measure, len(df), "cells with n<50:", int((df.n < 50).sum()))


def main():
    d = load()
    ans = "adults answering"
    nosex = {"no sex in past 12 months": lambda b: flag(b.sf == 0, b.sf)}
    save(rows_for(d, ans, nosex, "sexfreq=0", first=1989) + rows_for(d, ans, nosex, "sexfreq=0", pooled=True, first=1989),
         "no_sex_past_year")
    fr = {"sex not at all in past 12 months": lambda b: flag(b.sf == 0, b.sf),
          "sex once or twice in past 12 months": lambda b: flag(b.sf == 1, b.sf),
          "sex 1 to 3 times a month": lambda b: flag(b.sf.isin([2, 3]), b.sf),
          "sex weekly or more": lambda b: flag(b.sf >= 4, b.sf)}
    save(rows_for(d, ans, fr, "sexfreq", first=1989) + rows_for(d, ans, fr, "sexfreq", pooled=True, first=1989), "frequency")
    pa = {"0 partners in past 12 months": lambda b: flag(b.partners == 0, b.partners),
          "1 partner in past 12 months": lambda b: flag(b.partners == 1, b.partners),
          "2 partners in past 12 months": lambda b: flag(b.partners == 2, b.partners),
          "3 or more partners in past 12 months (incl. unspecified number)": lambda b: flag(b.partners >= 3, b.partners)}
    save(rows_for(d, ans, pa, "partners", first=1988) + rows_for(d, ans, pa, "partners", pooled=True, first=1988), "partners_past_year")
    ma = {"married": lambda b: flag(b.marital == 1, b.marital),
          "never married": lambda b: flag(b.marital == 5, b.marital),
          "separated, divorced or widowed": lambda b: flag(b.marital.isin([2, 3, 4]), b.marital)}
    coh = {"cohabiting, not married (marcohab)": lambda b: flag(b.marcohab == 2, b.marcohab.where(b.marcohab != 4))}
    lat = {"married, same household": lambda b: flag(b.posslqy == 1, b.posslqy),
           "steady partner, same household": lambda b: flag(b.posslqy == 2, b.posslqy),
           "spouse or steady partner, different household": lambda b: flag(b.posslqy == 3, b.posslqy),
           "no steady partner": lambda b: flag(b.posslqy == 4, b.posslqy)}
    # posslq (older wording: "living as married") and posslqy ran on different ballots from 2012
    latq = {k + " (posslq wording)": (lambda b, c=c: flag(b.posslq == c, b.posslq)) for k, c in
            [("married, same household", 1), ("partner, living as married", 2),
             ("spouse or steady partner, different household", 3), ("no steady partner", 4)]}
    save(rows_for(d, ans, ma, "marital", first=1988) + rows_for(d, ans, ma, "marital", pooled=True, first=1988)
         + rows_for(d, ans, coh, "marcohab", first=2012) + rows_for(d, ans, coh, "marcohab", pooled=True, first=2012)
         + rows_for(d, "adults asked posslqy (half sample)", lat, "posslqy", first=2012)
         + rows_for(d, "adults asked posslqy (half sample)", lat, "posslqy", pooled=True, first=2012)
         + rows_for(d, "adults asked posslq", latq, "posslq", first=1986), "partnership")

    print("\nCheck against Ueda et al. 2020 (JAMA Netw Open), sexually inactive and weekly or more")
    x = d[d.age <= 44]
    for lab, sex, lo, hi, pub in [("2000-2002", "male", 18, 44, 9.5), ("2016-2018", "male", 18, 44, 16.5),
                                  ("2000-2002", "male", 18, 24, 18.9), ("2016-2018", "male", 18, 24, 30.9),
                                  ("2000-2002", "male", 25, 34, 7.0), ("2016-2018", "male", 25, 34, 14.1),
                                  ("2000-2002", "female", 25, 34, 7.0), ("2016-2018", "female", 25, 34, 12.6)]:
        a, b = map(int, lab.split("-"))
        g = x[x.year.between(a, b) & (x.sexname == sex) & x.age.between(lo, hi) & x.sf.notna()]
        print(lab, sex, lo, hi, "computed %.1f published %.1f n=%d" % (100 * np.average(g.sf == 0, weights=g.wtssps), pub, len(g)))
    g = d[(d.year == 2012) & d.age.between(18, 29)]
    for sex, z in g.groupby("sexname"):
        r = z[z.sexfreq.notna()]
        c = z[z.sf.notna()]
        print("2012, 18-29", sex, "no sex: as coded %.1f (n=%d), corrected %.1f (n=%d)" % (
            100 * np.average(r.sexfreq == 0, weights=r.wtssps), len(r), 100 * np.average(c.sf == 0, weights=c.wtssps), len(c)))
    w = d[d.year.between(2009, 2012) & d.age.between(18, 29)]
    for sex, z in w.groupby("sexname"):
        r = z[z.sexfreq.notna()]
        c = z[z.sf.notna()]
        print("2009-2012 window, 18-29", sex, "as coded %.1f, corrected %.1f" % (
            100 * np.average(r.sexfreq == 0, weights=r.wtssps), 100 * np.average(c.sf == 0, weights=c.wtssps)))
    g = d[(d.year >= 2021) & d.sf.notna() & d.age.between(18, 34)]
    print("no sex by interview mode (1 in person, 2 phone, 3 multimode, 4 web), ages 18-34")
    print(g.groupby(["year", "mode"]).apply(lambda z: pd.Series({"n": len(z), "no_sex": 100 * np.average(z.sf == 0, weights=z.wtssps)})).round(1))
    g = d[(d.year >= 2016) & d.age.between(18, 49)]
    print("item response to sexfreq", g.groupby("year").apply(lambda z: round(z.sexfreq.notna().mean(), 3)).to_dict())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
