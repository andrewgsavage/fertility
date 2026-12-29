"""Russia: average desired and expected number of children by age, Rosstat's reproductive plans survey (RPN) 2012-2022.

2012 is from Gudkova 2019, tables 1 and 2; 2017 and 2022 are Rosstat's table 34, read from the Wayback Machine because
rosstat.gov.ru fails its certificate check. Raw files: data_dir("SURVEYS")/census-wanting-children, more/ru_demreview.pdf,
gaps/rus17_tab34.pdf and gaps/rus_tab34.pdf; 2022 questionnaire gaps/rus22_individual.pdf (questions 24 and 25).

Women's expected number in 2012 is left out: Gudkova's 2012 column equals Rosstat's published 2017 figures at every age,
and her 2017 column doesn't, so the two look swapped.

Outputs: research/data/survey_russia_desired_children.csv, analysis/SURVEYS/outputs/rus_desired_mean.html
"""

import pandas as pd
from census_wanting_children import lines, row

from common.paths import REPO, outputs_dir
from common.plotting import write_html

U12 = "https://demreview.hse.ru/article/download/10428/11755"
U17 = "https://web.archive.org/web/2019id_/http://www.gks.ru/free_doc/new_site/RPN17/PublishData/Reports/Files/tab-34.pdf"
U22 = "https://web.archive.org/web/2024id_/https://rosstat.gov.ru/free_doc/new_site/RPN22/PublishData/Reports/Files/tab-34.pdf"
BANDS = [(18, 24), (25, 29), (30, 34), (35, 39), (40, 44)]  # men's last band is 40-60
# (year, sex): desired, expected
D = {(2012, "female"): ([2.21, 2.30, 2.34, 2.33, 2.25], []),
     (2017, "female"): ([2.03, 2.17, 2.29, 2.22, 2.03], [1.93, 2.03, 2.07, 1.88, 1.58]),
     (2022, "female"): ([1.89, 2.03, 2.15, 2.14, 1.98], [1.80, 1.95, 1.99, 1.91, 1.64]),
     (2012, "male"): ([2.14, 2.30, 2.38, 2.38, 2.31], [1.93, 2.02, 2.08, 1.99, 1.82]),
     (2017, "male"): ([1.94, 2.13, 2.25, 2.25, 2.15], [1.85, 1.99, 2.05, 2.00, 1.78]),
     (2022, "male"): ([1.84, 1.92, 2.07, 2.11, 2.08], [1.80, 1.84, 1.99, 1.95, 1.77])}


def main():
    src = {2012: (U12, "table {}"), 2017: (U17, "table 34"), 2022: (U22, "table 34")}
    rows = []
    for (y, sex), pair in D.items():
        for m, vals in zip(("desired number of children", "expected number of children"), pair):
            for b, v in zip(BANDS, vals):
                b = (40, 60) if sex == "male" and b[0] == 40 else b
                rows.append(row("Rosstat RPN", "RUS", y, sex, b, m, "all", v, "children", src[y][0],
                                src[y][1].format(1 if sex == "female" else 2)))
    t = pd.DataFrame(rows)
    t["weighted"] = "not stated"
    t.to_csv(REPO / "research" / "data" / "survey_russia_desired_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    w = t[(t.sex == "female") & (t.measure == "desired number of children")]
    fig = lines(w, "Russia: women's average desired number of children, by age", "Children", [2012, 2017, 2022], zero=False)
    write_html(fig, outputs_dir("SURVEYS") / "rus_desired_mean.html")


if __name__ == "__main__":
    main()
