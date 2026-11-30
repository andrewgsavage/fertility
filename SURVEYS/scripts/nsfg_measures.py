"""NSFG 2002 to 2022-23 public-use files: sex and partnership by age, sex and survey period (US).

Weighted with the period's final weight. All sexual measures are vaginal intercourse with an
opposite-sex partner; marriage and cohabitation are with an opposite-sex spouse or partner.

Inputs, in data_dir("SURVEYS")/nsfg (not tracked in git):
  https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/NSFG/ (.dat) and its stata/ (.dct)
  https://ftp.cdc.gov/pub/Health_Statistics/NCHS/NSFG/ (2022-2023 .sas7bdat)
Outputs: research/data/survey_nsfg_*.csv
"""

import re
import sys

import numpy as np
import pandas as pd

from common.paths import REPO, data_dir

DIR = data_dir("SURVEYS") / "nsfg"
OUT = REPO / "research" / "data"
FTP = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/"
# period: (female data, female dictionary, male data, male dictionary, weight)
WAVES = {
    "2002": ("2002FemResp.dat", "2002FemResp.dct", "2002Male.dat", "2002Male.dct", "finalwgt"),
    "2006-2010": ("2006_2010_FemResp.dat", "2006_2010_FemRespSetup.dct",
                  "2006_2010_Male.dat", "2006_2010_MaleSetup.dct", "wgtq1q16"),
    **{f"{a}-{b}": (f"{a}_{b}_FemRespData.dat", f"{a}_{b}_FemRespSetup.dct",
                    f"{a}_{b}_MaleData.dat", f"{a}_{b}_MaleSetup.dct", f"wgt{a}_{b}")
       for a, b in [(2011, 2013), (2013, 2015), (2015, 2017), (2017, 2019)]},
    "2022-2023": ("NSFG-2022-2023-FemRespPUFData.sas7bdat", None,
                  "NSFG-2022-2023-MaleRespPUFData.sas7bdat", None, "wgt2022_2023"),
}
COLS = ["ager", "rmarital", "hadsex", "sexonce", "vry1stag", "parts1yr"]
BANDS = [(15, 17), (18, 19), (15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49)]


def read(dat, dct, cols):
    if dct is None:
        d = pd.read_sas(DIR / dat, encoding="latin1")
        d.columns = d.columns.str.lower()
        return d[cols].copy()
    spec = {}
    for m in re.finditer(r"_column\((\d+)\)\s+\S+\s+(\S+)\s+%(\d+)", (DIR / dct).read_text("latin1")):
        spec[m[2].lower()] = (int(m[1]) - 1, int(m[1]) - 1 + int(m[3]))
    d = pd.read_fwf(DIR / dat, colspecs=[spec[c] for c in cols], names=cols, header=None, dtype=str,
                    encoding="latin1")
    return d.apply(pd.to_numeric, errors="coerce")


def load():
    out = []
    for period, (fd, fs, md, ms, w) in WAVES.items():
        for sex, dat, dct, freq in [("female", fd, fs, "pst4wksx"), ("male", md, ms, "sexfreq")]:
            d = read(dat, dct, COLS + [freq, w]).rename(columns={w: "w", freq: "freq"})
            d["year"], d["sex"] = period, sex
            d["url"] = FTP + ("Datasets/NSFG/" if dct else "NSFG/") + dat
            d["var"] = freq.upper()
            out.append(d)
    d = pd.concat(out, ignore_index=True)
    d["never"] = d.hadsex.map({1: 0.0, 2: 1.0})
    # the recode covers those who ever had sex; the never-had-sex count as zero partners
    d["parts"] = d.parts1yr.where(d.parts1yr < 90)
    d.loc[d.never == 1, "parts"] = 0
    f = d.freq.where(d.freq < 990)  # 995 coded top value, 998/999 refused/don't know
    d["f4"] = f.mask(f.isna() & (d.parts == 0), 0)  # no partner in 12 months: none in 4 weeks
    d["age1"] = d.vry1stag.where(d.vry1stag < 90)
    return d


def rows_for(d, denom, cols, locator, bands, sub=None):
    rows = []
    for (year, sex), g in d.groupby(["year", "sex"], sort=False):
        for lo, hi in bands:
            if lo == 45 and year < "2015":  # sampled to 44 before September 2015
                continue
            b = g[g.ager.between(lo, hi)]
            if sub is not None:
                b = b[sub(b)]
            for name, fn in cols.items():
                v = fn(b)
                ok = v.notna()
                if not ok.any():
                    continue
                mean = np.average(v[ok].astype(float), weights=b.w[ok])
                unit = "years" if name.startswith("mean age") else "times" if name.startswith("mean") else "percent"
                rows.append(dict(survey="NSFG", country="USA", year=year, sex=sex, age_low=lo, age_high=hi,
                                 measure=name, denominator=denom,
                                 value=round(mean if unit != "percent" else 100 * mean, 2),
                                 unit=unit, n=int(ok.sum()), weighted="yes", source_url=b.url.iloc[0],
                                 locator=locator.replace("FREQ", b["var"].iloc[0])))
    return rows


def save(rows, measure):
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"survey_nsfg_{measure}.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(measure, len(df))


def wshare(b, v):
    ok = v.notna()
    return 100 * np.average(v[ok], weights=b.w[ok])


def flag(cond, base):
    return cond.astype(float).where(base.notna())


def main():
    d = load()
    singles = [(a, a) for a in range(15, 25)]
    everyone = "all respondents"
    save(rows_for(d, everyone, {"never had vaginal intercourse": lambda b: b.never}, "HADSEX", BANDS + singles),
         "never_had_sex")
    save(rows_for(d, everyone, {"no opposite-sex partner in past 12 months (incl. never had sex)":
                                lambda b: flag(b.parts == 0, b.parts)},
                  "PARTS1YR, HADSEX=2 counted as 0", BANDS + singles)
         + rows_for(d, "ever had vaginal intercourse",
                    {"no opposite-sex partner in past 12 months": lambda b: flag(b.parts == 0, b.parts)},
                    "PARTS1YR", BANDS, sub=lambda b: b.never == 0), "no_sex_past_year")
    parts = {f"{k} opposite-sex partner(s) in past 12 months": (lambda b, k=k: flag(b.parts == k, b.parts))
             for k in (0, 1, 2)}
    parts["3 or more opposite-sex partners in past 12 months"] = lambda b: flag(b.parts >= 3, b.parts)
    save(rows_for(d, everyone, parts, "PARTS1YR, HADSEX=2 counted as 0", BANDS), "partners_past_year")
    fr = {"no vaginal intercourse in past 4 weeks (incl. never had sex)": lambda b: flag(b.f4 == 0, b.f4),
          "vaginal intercourse 1-3 times in past 4 weeks": lambda b: flag(b.f4.between(1, 3), b.f4),
          "vaginal intercourse 4-11 times in past 4 weeks": lambda b: flag(b.f4.between(4, 11), b.f4),
          "vaginal intercourse 12 or more times in past 4 weeks": lambda b: flag(b.f4 >= 12, b.f4),
          "mean times vaginal intercourse in past 4 weeks (capped at 60)": lambda b: b.f4.clip(upper=60)}
    loc = "FREQ; not asked of those with no partner in 12 months, counted as 0"
    save(rows_for(d, everyone, fr, loc, BANDS)
         + rows_for(d, "married or cohabiting", fr, loc, BANDS[2:], sub=lambda b: b.rmarital.isin([1, 2]))
         + rows_for(d, "neither married nor cohabiting", fr, loc, BANDS[2:], sub=lambda b: b.rmarital > 2),
         "frequency_4_weeks")

    def before(k):
        return lambda b: (b.age1 < k).astype(float).where((b.never == 1) | b.age1.notna())

    old = [x for x in BANDS if x[0] >= 20]
    save(rows_for(d, everyone, {f"first vaginal intercourse before age {k}": before(k) for k in (15, 16, 18, 20)},
                  "VRY1STAG", old)
         + rows_for(d, "ever had vaginal intercourse", {"mean age at first vaginal intercourse": lambda b: b.age1},
                    "VRY1STAG", old + [(15, 49)], sub=lambda b: b.never == 0), "age_first_sex")
    st = {"married": lambda b: flag(b.rmarital == 1, b.rmarital),
          "cohabiting": lambda b: flag(b.rmarital == 2, b.rmarital),
          "never married and not cohabiting": lambda b: flag(b.rmarital == 6, b.rmarital),
          "formerly married and not cohabiting": lambda b: flag(b.rmarital.isin([3, 4, 5]), b.rmarital)}
    save(rows_for(d, everyone, st, "RMARITAL", BANDS + [(a, a) for a in range(18, 35)]), "partnership")

    print("\nChecks, whole file")
    for (y, s), b in d.groupby(["year", "sex"], sort=False):
        teen = b[b.ager.between(15, 19) & b.rmarital.isin([2, 6])]
        e = b[b.age1.notna() & (b.never == 0)]
        miss = {c: round(100 * b[c].isna().mean(), 1) for c in ("never", "parts", "f4", "rmarital")}
        print(y, s, "n", len(b), "ages", int(b.ager.min()), int(b.ager.max()), "wt(m) %.1f" % (b.w.sum() / 1e6),
              "married %.1f cohab %.1f" % (wshare(b, (b.rmarital == 1) * 1.0), wshare(b, (b.rmarital == 2) * 1.0)),
              "never-married teens ever sex %.1f" % (100 - wshare(teen, teen.never)),
              "mean age1 %.2f" % np.average(e.age1, weights=e.w), "missing%", miss,
              "never-sex n", int((b.never == 1).sum()), "parts1yr=0 n", int((b.parts1yr == 0).sum()))
    return d


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
