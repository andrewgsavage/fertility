"""NSFG 1982, 1988 and 1995 women: never had sex, partnership and first sex by age (US, ages 15-44).

1982 and 1988 count intercourse since the first menstrual period; 1995 counts any. Column positions
are from the SAS setup files on the same CDC FTP site. Men were not interviewed before 2002.
Inputs in data_dir("SURVEYS")/nsfg. Output: research/data/survey_nsfg_early_women.csv
"""

import numpy as np
import pandas as pd

from common.paths import REPO, data_dir

DIR = data_dir("SURVEYS") / "nsfg"
OUT = REPO / "research" / "data" / "survey_nsfg_early_women.csv"
URL = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/NSFG/"
# file, record length if there are no line ends, {column: (first, last)}, ever-sex variable, union variable
SPEC = {
    "1982": ("1982NSFGData.dat", None, dict(age=(1001, 1002), union=(1006, 1006), ever=(1051, 1051), w=(976, 982)), "SEXEVER", "MARITAL"),
    "1988": ("1988FemRespData.dat", 3553, dict(age=(2161, 2162), union=(2160, 2160), ever=(2256, 2256), w=(2568, 2574)), "SEXEVER", "RMARITAL"),
    "1995": ("1995FemRespData.dat", None, dict(age=(10880, 10881), union=(11757, 11757), ever=(11834, 11834), w=(12350, 12359),
                                               first=(11837, 11838)), "HADSEX", "RMARITAL"),
}
BANDS = [(15, 17), (18, 19), (15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44)]


def read(name, reclen, cols):
    raw = (DIR / name).read_bytes()
    lines = [raw[i:i + reclen] for i in range(0, len(raw), reclen)] if reclen else raw.split(b"\n")
    d = pd.DataFrame({c: [x[a - 1:b].decode("latin1") for x in lines] for c, (a, b) in cols.items()})
    d = d.apply(pd.to_numeric, errors="coerce")
    return d[d.age.notna() & d.w.notna()]  # drops the 1982 pregnancy records


rows = []
for year, (name, reclen, cols, ev, un) in SPEC.items():
    d = read(name, reclen, cols)
    print(year, "n", len(d), "weighted %.2fm" % (d.w.sum() / 1e6),
          "15-44 married %.1f cohab %.1f never sex %.1f" % tuple(100 * np.average(x, weights=d.w) for x in (d.union == 1, d.union == 2, d.ever == 2)),
          "15-19 ever sex %.1f" % (100 * np.average(d[d.age < 20].ever == 1, weights=d[d.age < 20].w)))
    m = [("never had vaginal intercourse" + ("" if year == "1995" else " since first menstrual period"), d.ever == 2, ev),
         ("married", d.union == 1, un), ("cohabiting", d.union == 2, un),
         ("never married and not cohabiting", d.union == 6, un),
         ("formerly married and not cohabiting", d.union.isin([3, 4, 5]), un)]
    if "first" in d:
        m += [(f"first vaginal intercourse before age {k}", d["first"] < k, "VRY1STAG") for k in (15, 16, 18, 20)]
    for label, flag, var in m:
        for lo, hi in BANDS + [(a, a) for a in range(15, 25)]:
            if label.startswith("first") and lo < 20:
                continue
            b = d.age.between(lo, hi)
            rows.append(dict(survey="NSFG", country="USA", year=year, sex="female", age_low=lo, age_high=hi, measure=label,
                             denominator="all respondents", value=round(100 * np.average(flag[b], weights=d.w[b]), 2),
                             unit="percent", n=int(b.sum()), weighted="yes", source_url=URL + name, locator=var))
pd.DataFrame(rows).to_csv(OUT, index=False, encoding="utf-8", lineterminator="\n")
print(len(rows))
