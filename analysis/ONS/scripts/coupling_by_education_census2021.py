"""England and Wales, Census 2021: share living in a couple by age, sex and degree (Level 4 or above).

Usual residents in households; "does not apply" (communal establishments, under 16s) is dropped. In a couple is
living arrangements codes 1-5. Level 4+ is a degree, HNC/HND, NVQ 4-5 or a professional qualification.

Input (not tracked in git): data/ONS/census2021/qualification_living_arrangements_age_sex_ew.csv, from the ONS
create-a-custom-dataset tool (https://www.ons.gov.uk/datasets/create): all usual residents, highest level of
qualification (7) x living arrangements (11) x age (18) x sex (2), England and Wales.
Output: analysis/ONS/outputs/coupling_by_education_census2021.csv
"""

import pandas as pd

from common.paths import data_dir, outputs_dir

AGES = ["Aged 25 to 29 years", "Aged 30 to 34 years", "Aged 35 to 39 years"]


def main():
    d = pd.read_csv(data_dir("ONS") / "census2021" / "qualification_living_arrangements_age_sex_ew.csv")
    d.columns = ["code", "area", "q", "q_name", "la", "la_name", "age_code", "age", "sex_code", "sex", "n"]
    d = d[(d.q >= 0) & (d.la > 0) & d.age.isin(AGES)]
    d["couple"] = d.n.where(d.la.between(1, 5), 0)
    d["education"] = d.q.eq(4).map({True: "Level 4 or above", False: "Below level 4"})
    g = d.groupby(["age", "sex", "education"])[["couple", "n"]].sum()
    g["pct"] = (100 * g.couple / g.n).round(1)
    g.reset_index().to_csv(outputs_dir("ONS") / "coupling_by_education_census2021.csv", index=False)
    print(g.pct.unstack().to_string())


if __name__ == "__main__":
    main()
