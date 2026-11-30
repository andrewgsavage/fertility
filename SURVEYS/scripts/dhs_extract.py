"""DHS STATcompiler API indicators of sexual activity, first sex, partners and union status by age.

Inputs: SURVEYS/data/dhs/<indicator>.json, downloaded from
  https://api.dhsprogram.com/rest/dhs/data?indicatorIds=<indicator>&breakdown=all&characteristicCategory=...
  and surveys.json (https://api.dhsprogram.com/rest/dhs/surveys). No key.
Outputs: research/data/survey_dhs_{recent_sex,first_sex,partners,union_status}.csv
Derived rows (measure no_sex_past_year = never had sex + last sex one or more years ago) have
"derived" in the locator.
"""
import json
import pathlib
import re

import pandas as pd
from common.paths import data_dir

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = data_dir("SURVEYS") / "dhs"
URL = "https://api.dhsprogram.com/rest/dhs/data?indicatorIds={}&breakdown=all"
AGE = re.compile(r"^(\d+)-(\d+)$")

sv = pd.DataFrame(json.loads((DATA / "surveys.json").read_text("utf-8"))["Data"]).set_index("SurveyId")


def read(ind):
    d = pd.DataFrame(json.loads((DATA / f"{ind}.json").read_text("utf-8"))["Data"])
    d = d[(d.IsPreferred == 1) & (d.ByVariableLabel.fillna("") == "")]
    return d.assign(ind=ind)


def rows(ind, measure, sex, denom, unit="percent", ages=None, model_all=False):
    """denom: text with {who}; model_all = estimates for all women even in ever-married samples."""
    d = read(ind)
    out = []
    for r in d.itertuples():
        if ages:
            if r.CharacteristicCategory != "Total":
                continue
            lo, hi = ages
        else:
            m = AGE.match(r.CharacteristicLabel)
            if r.CharacteristicCategory != "Age (5-year groups)" or not m:
                continue
            lo, hi = int(m[1]), int(m[2])
        u = sv.loc[r.SurveyId, "UniverseOfWomen" if sex == "female" else "UniverseOfMen"] or "universe not stated"
        who = "women" if sex == "female" else "men"
        if u.startswith("All"):
            base = f"all {who}"
        elif model_all and u.startswith("Ever Married W"):
            base = "all women (ever-married sample, all-women factors)"
        else:
            base = u.lower()
        out.append(dict(survey=f"DHS ({r.SurveyType})", country=r.CountryName, year=r.SurveyYear, sex=sex, age_low=lo,
                        age_high=hi, measure=measure, denominator=denom.format(who=base), value=r.Value, unit=unit,
                        n=r.DenominatorUnweighted if r.DenominatorUnweighted not in (None, "") else "",
                        weighted="yes", source_url=URL.format(ind), locator=f"{r.SurveyId} {ind}"))
    return out


def save(name, rs):
    df = pd.DataFrame(rs).sort_values(["country", "year", "measure", "sex", "age_low", "age_high"])
    df.to_csv(ROOT / f"research/data/survey_dhs_{name}.csv", index=False, encoding="utf-8")
    print(name, len(df), "rows", df.country.nunique(), "countries", df.locator.str.split().str[0].nunique(), "surveys",
          df.year.min(), df.year.max())
    print(df.groupby(["measure", "sex"]).size().to_string())


S = (("W", "female"), ("M", "male"))

r = []
for s, sex in S:
    for k, m in (("4WK", "sex_past_4_weeks"), ("1YR", "last_sex_1_to_12_months_ago"),
                 ("1PY", "last_sex_1_year_or_more_ago"), ("MIS", "last_sex_timing_missing"), ("NSX", "never_had_sex")):
        r += rows(f"SX_LSEX_{s}_{k}", m, sex, "{who} interviewed")
d = pd.DataFrame(r)
key = ["survey", "country", "year", "sex", "age_low", "age_high", "denominator"]
d["sid"] = d.locator.str.split().str[0]
p = d[d.measure.isin(["never_had_sex", "last_sex_1_year_or_more_ago"])].pivot_table(
    index=key + ["sid"], columns="measure", values="value").dropna().reset_index()
n = d[d.measure == "never_had_sex"].set_index(key + ["sid"]).n
for x in p.itertuples():
    s = "W" if x.sex == "female" else "M"
    r.append(dict(zip(key, [getattr(x, k) for k in key]), measure="no_sex_past_year",
                  value=round(x.never_had_sex + x.last_sex_1_year_or_more_ago, 1), unit="percent",
                  n=n.loc[tuple(getattr(x, k) for k in key) + (x.sid,)], weighted="yes",
                  source_url=URL.format(f"SX_LSEX_{s}_NSX"), locator=f"{x.sid} derived SX_LSEX_{s}_NSX + SX_LSEX_{s}_1PY"))
save("recent_sex", r)

r = []
for s, sex in S:
    for k in ("B15", "B18", "B20", "B22", "B25"):
        r += rows(f"SX_SBAG_{s}_{k}", f"first_sex_by_exact_age_{k[1:]}", sex, "{who}", model_all=True)
    r += rows(f"SX_SBAG_{s}_NSX", "never_had_sex", sex, "{who}", model_all=True)
    for a, lo, hi in (("20", 20, 24), ("25", 25, 29), ("30", 30, 34), ("35", 35, 39), ("40", 40, 44), ("45", 45, 49),
                      ("2B", 25, 49)):
        r += rows(f"SX_AAFS_{s}_M{a}", "median_age_first_sex", sex, "{who}", unit="years", ages=(lo, hi), model_all=True)
save("first_sex", r)

r = []
for s, sex in S:
    r += rows(f"HA_MSXP_{s}_2PP", "partners_past_year_2_or_more", sex, "{who} interviewed")
    r += rows(f"HA_MSXP_{s}_NCP", "sex_past_year_with_non_marital_non_cohabiting_partner", sex, "{who} interviewed")
    r += rows(f"HA_MSXP_{s}_MNP", "mean_lifetime_partners", sex, "{who} who ever had sex", unit="partners")
save("partners", r)

r = []
for s, sex in S:
    for k, m in (("NMA", "never_married"), ("MAR", "married"), ("LTG", "cohabiting"), ("DIV", "divorced"),
                 ("SEP", "separated"), ("WID", "widowed")):
        r += rows(f"MA_MSTA_{s}_{k}", m, sex, "{who} interviewed")
save("union_status", r)
