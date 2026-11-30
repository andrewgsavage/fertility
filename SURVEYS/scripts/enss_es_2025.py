"""Spain, Encuesta Nacional de Salud Sexual 2025 (CIS study 3515): sex and partnership by age and sex.

Reads the Ministry of Health's open microdata (3515_num.csv) and writes
research/data/survey_enss_*.csv. Weighted with PESO, as the published tables by sex are (PESOHOM and
PESOMUJ, which the file also has, don't reproduce them for women). Don't know / no answer is excluded.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from common.paths import data_dir  # noqa: E402

SRC = data_dir("SURVEYS") / "enss" / "Microdatos_3515" / "csv" / "3515_num.csv"
OUT = REPO / "research" / "data"
URL = "https://www.sanidad.gob.es/areas/DCVIHT/saludSexual/docs/encSalSexu/Microdatos/Microdatos.zip"
BANDS = [(16, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49),
         (16, 24), (25, 34), (35, 44), (45, 54), (55, 64), (65, 74), (75, 120), (16, 49), (16, 120)]

df = pd.read_csv(SRC, sep=";", encoding="latin-1", decimal=",", low_memory=False)
df.columns = [c.replace("ï»¿", "").split(":")[0].strip() for c in df.columns]
df.loc[df["R2"] == 9, "R2"] = np.nan
never_partner = df["R2"].isin([1, 2])
never_op = df["R2"].isin([1, 2, 3])
known = df["R2"].notna()

# value -> Series of 0/1 with NaN outside the denominator
def flag(cond, denom):
    return cond.astype(float).where(denom)

d1_all = df["D1"].isin(range(1, 9)) | never_partner  # valid answer, or never had a partner
d1_exp = df["D1"].isin(range(1, 9))
e1_all = df["E1"].isin([1, 2, 3, 4]) | never_op
e1_exp = df["E1"].isin([1, 2, 3, 4])
d2 = df["D2"].where(df["D2"] < 99996)
d2_zero = d2.where(d2.notna(), np.where((df["D1"] == 8) | never_partner, 0, np.nan))
s3 = df["S3"].isin([1, 2, 3])

ALL = "all adults"
EXP = "ever had a sexual experience with another person"
EXPOP = "ever had oral, vaginal or anal sex"
M = {
    "never_sex": {
        "never_sexual_experience_with_another_person": (flag(never_partner, known), ALL, "R2 in 1,2"),
        "never_oral_or_penetrative_sex": (flag(never_op, known), ALL, "R2 in 1,2,3"),
        "never_penis_in_vagina_sex": (flag(df["B1_8"] == 2, known), ALL, "B1_8"),
    },
    "no_sex_recent": {
        "no_sexual_experience_with_another_person_past_12_months": (flag(never_partner | (df["D1"] == 8), d1_all), ALL, "R2, D1"),
        "no_sexual_experience_past_12_months_among_experienced": (flag(df["D1"] == 8, d1_exp), EXP, "D1"),
        "no_oral_vaginal_anal_sex_past_month": (flag(never_op | df["E1"].isin([2, 3, 4]), e1_all), ALL, "R2, E1"),
        "no_oral_vaginal_anal_sex_past_year": (flag(never_op | df["E1"].isin([3, 4]), e1_all), ALL, "R2, E1"),
        "no_oral_vaginal_anal_sex_past_month_among_experienced": (flag(df["E1"].isin([2, 3, 4]), e1_exp), EXPOP, "E1"),
    },
    "frequency": {
        f"frequency_past_12_months_{lab}": (flag(df["D1"] == k, d1_exp), EXP, f"D1={k}")
        for k, lab in {1: "daily", 2: "every_2_3_days", 3: "weekly", 4: "every_2_3_weeks", 5: "monthly",
                       6: "less_than_monthly", 8: "none"}.items()
    },
    "partners_12m": {
        "no_partner_past_12_months": (flag(d2_zero == 0, d2_zero.notna()), ALL, "D2, D1, R2"),
        "one_partner_past_12_months": (flag(d2_zero == 1, d2_zero.notna()), ALL, "D2, D1, R2"),
        "two_plus_partners_past_12_months": (flag(d2_zero >= 2, d2_zero.notna()), ALL, "D2, D1, R2"),
    },
    "partnership": {
        "no_partner": (flag(df["S3"].isin([2, 3]), s3), ALL, "S3"),
        "partner_not_living_together": (flag((df["S3"] == 1) & (df["S3A"] == 2), s3), ALL, "S3, S3A"),
        "living_with_partner": (flag((df["S3"] == 1) & (df["S3A"] == 1), s3), ALL, "S3, S3A"),
        "living_with_partner_married": (flag((df["S3A"] == 1) & df["S3B"].isin([1, 2]), s3), ALL, "S3A, S3B"),
        "living_with_partner_unmarried": (flag((df["S3A"] == 1) & df["S3B"].isin([3, 4, 6]), s3), ALL, "S3A, S3B"),
    },
}
c1 = df["C1"].where(df["C1"].between(1, 97))  # 0 = not applicable, 998/999 = don't know / no answer

def wmedian(v, w):
    o = np.argsort(v.values)
    c = np.cumsum(w.values[o])
    return float(v.values[o][np.searchsorted(c, c[-1] / 2)])

SEXES = [("men", df["SEXO"] == 1, "PESO"), ("women", df["SEXO"] == 2, "PESO"), ("both", df["SEXO"] > 0, "PESO")]

def base(sex, lo, hi):
    return {"survey": "ENSS (CIS 3515)", "country": "ESP", "year": 2025, "sex": sex, "age_low": lo,
            "age_high": "" if hi == 120 else hi}

for name, ms in M.items():
    rows = []
    for m, (s, denom, var) in ms.items():
        for sex, mask, w in SEXES:
            for lo, hi in BANDS:
                k = mask & df["EDAD"].between(lo, hi) & s.notna()
                rows.append({**base(sex, lo, hi), "measure": m, "denominator": denom,
                             "value": round(100 * np.average(s[k], weights=df.loc[k, w]), 1), "unit": "%",
                             "n": int(k.sum()), "weighted": "yes", "source_url": URL, "locator": f"{var}; weight {w}"})
    pd.DataFrame(rows).to_csv(OUT / f"survey_enss_{name}.csv", index=False, encoding="utf-8")
    print(name, len(rows))

rows = []
for sex, mask, w in SEXES:
    for lo, hi in BANDS:
        k = mask & df["EDAD"].between(lo, hi) & c1.notna()
        for m, v in (("mean_age_first_sexual_experience_with_another_person", np.average(c1[k], weights=df.loc[k, w])),
                     ("median_age_first_sexual_experience_with_another_person", wmedian(c1[k], df.loc[k, w]))):
            rows.append({**base(sex, lo, hi), "measure": m, "denominator": EXP, "value": round(float(v), 2), "unit": "years",
                         "n": int(k.sum()), "weighted": "yes", "source_url": URL, "locator": f"C1; weight {w}"})
pd.DataFrame(rows).to_csv(OUT / "survey_enss_age_first_sex.csv", index=False, encoding="utf-8")
print("age_first_sex", len(rows))
