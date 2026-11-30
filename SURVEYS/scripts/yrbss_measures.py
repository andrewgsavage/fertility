"""YRBSS national file 1991-2025: ever had sex and current activity, US high-school students.

Input: https://www.cdc.gov/yrbs/files/sadc_2025/sadc_2025_national.dat in data_dir("SURVEYS")/yrbss,
columns from 2025-SADC-SAS-Input-Program.sas. Output: research/data/survey_yrbss_sexual_activity.csv
"""

import numpy as np
import pandas as pd

from common.paths import REPO, data_dir

OUT = REPO / "research" / "data" / "survey_yrbss_sexual_activity.csv"
URL = "https://www.cdc.gov/yrbs/files/sadc_2025/sadc_2025_national.dat"
COLS = dict(year=(113, 121), weight=(124, 134), age=(158, 161), sex=(161, 164),
            q54=(293, 294), q55=(294, 295), q56=(295, 296), q57=(296, 297))
d = pd.read_fwf(data_dir("SURVEYS") / "yrbss" / "sadc_2025_national.dat", colspecs=list(COLS.values()),
                names=list(COLS), header=None, na_values=".")
d["sexname"] = d.sex.map({1: "female", 2: "male"})


def flag(cond, base):
    return cond.astype(float).where(base.notna())


MEAS = [("never had sexual intercourse", lambda b: flag(b.q54 == 2, b.q54), "q54"),
        ("first sexual intercourse before age 13", lambda b: flag(b.q55.isin([2, 3]), b.q55), "q55"),
        ("4 or more lifetime sexual partners", lambda b: flag(b.q56 >= 5, b.q56), "q56"),
        ("sexual intercourse in past 3 months", lambda b: flag(b.q57 >= 3, b.q57), "q57")]
# age code 3 = 14, 4 = 15, 5 = 16, 6 = 17, 7 = 18 or older; blank ages = all students
GROUPS = [(14, 14, [3]), (15, 15, [4]), (16, 16, [5]), (17, 17, [6]), (18, "", [7]), ("", "", None)]
rows = []
for year, g in d.groupby("year"):
    for sex, h in [("female", g[g.sexname == "female"]), ("male", g[g.sexname == "male"]), ("all", g)]:
        for lo, hi, codes in GROUPS:
            b = h[h.age.isin(codes)] if codes else h
            for name, fn, var in MEAS:
                v = fn(b)
                ok = v.notna()
                if ok.any():
                    rows.append(dict(survey="YRBSS", country="USA", year=int(year), sex=sex, age_low=lo, age_high=hi,
                                     measure=name, denominator="grade 9-12 students answering",
                                     value=round(100 * np.average(v[ok], weights=b.weight[ok]), 2), unit="percent",
                                     n=int(ok.sum()), weighted="yes", source_url=URL, locator=var))
r = pd.DataFrame(rows)
r.to_csv(OUT, index=False, encoding="utf-8", lineterminator="\n")
print(len(r))
x = r[(r.age_low == "") & (r.sex == "all")]
for m in x.measure.unique():
    print(m, x[x.measure == m].set_index("year").value.round(1).to_dict())
