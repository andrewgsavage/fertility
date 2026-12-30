"""Bolivia and Chile: average number of children wanted, by age.

Bolivia: ideal number, all women 15-49, ENDSA 2008 and EDSA 2016 and 2023 (INE, 2023 fertility report, chart 19 on p. 25;
2008 and 2016 also in table 54 of INE's 2008/2016 study). Ideal none by number of children only: 2008/2016 study,
tables 52 and 53, and 2023 report, chart 18.
Chile: number wanted, both sexes, Encuesta Nacional Bicentenario UC 2024, slides 71 (2009 and 2024) and 72 (none, 2024).
Raw files: data_dir("SURVEYS")/census-wanting-children/round3/lat.

Outputs: research/data/survey_bolivia_chile_wanted_children.csv, analysis/SURVEYS/outputs/bol_ideal_mean.html, chl_wanted_mean.html
"""

import pandas as pd
from census_wanting_children import lines, row

from common.paths import REPO, outputs_dir
from common.plotting import write_html

B23 = "https://bolivia.unfpa.org/sites/default/files/pub-pdf/2025-04/EDSA2023_FecundidadMaternidad_0.pdf"
B16 = "https://anda.ine.gob.bo/index.php/catalog/28/download/252"
C24 = "https://encuestabicentenario.uc.cl/content/uploads/2024/12/Encuesta-Bicentenario-2024_Familia_Natalidad-1.pdf"
BOL = {2008: [2.0, 2.1, 2.2, 2.5, 2.5, 2.9, 2.9], 2016: [1.6, 1.8, 2.0, 2.2, 2.3, 2.5, 2.8],
       2023: [1.3, 1.5, 1.8, 1.9, 2.2, 2.4, 2.4]}
BOL_NONE = {2008: (9.0, B16, "table 52"), 2016: (21.1, B16, "table 53"), 2023: (31.1, B23, "chart 18")}  # no living children
CHL_AGES = [(18, 24), (25, 34), (35, 44), (45, 54), (55, 99)]
CHL = {2009: [2.21, 2.47, 2.76, 3.20, 3.84], 2024: [1.43, 1.74, 2.27, 2.78, 3.21]}
CHL_NONE = [22, 19, 10, 6, 3]


def main():
    rows = []
    for y, vals in BOL.items():
        for lo, v in zip(range(15, 50, 5), vals):
            rows.append(row("INE ENDSA/EDSA", "BOL", y, "female", (lo, lo + 4), "ideal number of children", "all", v,
                            "children", B23, "chart 19"))
        n, u, loc = BOL_NONE[y]
        rows.append(row("INE ENDSA/EDSA", "BOL", y, "female", (15, 49), "ideal is no children", "no living children", n,
                        "percent", u, loc))
    for y, vals in CHL.items():
        for a, v in zip(CHL_AGES, vals):
            rows.append(row("Bicentenario UC", "CHL", y, "both", a, "number wanted", "all", v, "children", C24, "slide 71"))
    for a, v in zip(CHL_AGES, CHL_NONE):
        rows.append(row("Bicentenario UC", "CHL", 2024, "both", a, "wants no children", "all", v, "percent", C24, "slide 72"))
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_bolivia_chile_wanted_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    for c, name, title, years in (
        ("BOL", "bol_ideal_mean", "Bolivia: women's average ideal number of children, by age", list(BOL)),
        ("CHL", "chl_wanted_mean", "Chile: average number of children wanted, by age", list(CHL))):
        s = t[(t.country == c) & (t.unit == "children") & (t.age_low < 45) & ((c == "CHL") | (t.age_low < 40))]
        write_html(lines(s, title, "Children", years, zero=False), outputs_dir("SURVEYS") / f"{name}.html")


if __name__ == "__main__":
    main()
