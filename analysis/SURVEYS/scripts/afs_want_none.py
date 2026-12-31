"""US: childless women who don't hope or want to have a child someday, by age, American Family Survey 2018-2025.

A web survey throughout, so it shows whether the National Survey of Family Growth's jump after its 2022 move online appears in
a survey whose mode didn't change. "Do you personally hope or desire to have a child someday?" is asked of childless people
under 50. No, it depends and don't know stay in the base. From 2024 yes and no are split into definitely and probably.
Weighted; two years pooled. Age is survey year minus birth year. Standard errors use the effective sample size.

Inputs: data_dir("SURVEYS")/afs/afs<year>.dta, from https://americanfamilysurvey.byu.edu/american-family-survey-<year> .
Output: research/data/survey_afs_want_none.csv
"""

import pandas as pd

from common.paths import REPO, data_dir


def load(year):
    f = data_dir("SURVEYS") / "afs" / f"afs{year}.dta"
    with pd.read_stata(f, iterator=True, convert_categoricals=False) as r:
        q = next(k for k in r.variable_labels() if k.lower().endswith("chd002"))
    d = pd.read_stata(f, columns=[q, "gender4" if year in (2022, 2025) else "gender", "birthyr", "weight"])
    d = d.set_axis(["q", "sex", "born", "w"], axis=1)
    d = d[d.sex.astype(str).isin(["Female", "Woman"]) & d.q.notna() & (d.q.astype(str) != "not asked")]
    return pd.DataFrame({"year": year, "age": year - pd.to_numeric(d.born.astype(str)), "w": d.w.astype(float),
                         "none": d.q.astype(str).str.startswith("No")})


def main():
    d = pd.concat([load(y) for y in range(2018, 2026)])
    d["start"] = d.year // 2 * 2
    rows = []
    for lo, hi in ((18, 24), (25, 29), (30, 34), (18, 29)):
        for y, g in d[d.age.between(lo, hi)].groupby("start"):
            p, n = (g.w * g.none).sum() / g.w.sum(), g.w.sum() ** 2 / (g.w**2).sum()
            rows.append(dict(survey="American Family Survey", country="USA", year=f"{y}-{y + 1}", sex="female", age_low=lo,
                             age_high=hi, measure="doesn't want a child", denominator="childless", value=round(100 * p, 1),
                             unit="percent", n=len(g), weighted="yes",
                             source_url="https://americanfamilysurvey.byu.edu/surveys", locator="microdata, CHD002",
                             se=round(100 * (p * (1 - p) / n) ** 0.5, 2)))
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_afs_want_none.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(t[["year", "age_low", "age_high", "n", "value", "se"]].to_string(index=False))


if __name__ == "__main__":
    main()
