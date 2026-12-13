"""US married couples' educational sorting net of the education distribution, GSS 1972-2024.

Married respondents aged 25-44 (either sex), own and spouse's years of school. Two codings: four
levels (under 12 years, 12, 13-15, 16+) and degree or not (16+ years against fewer). Each period is
compared with what its own education mix would give with 1972-78 matching; see
common/assortative.py. 95% ranges are from a multinomial bootstrap at the weighted effective sample
size (the GSS cluster design is ignored, so they are a little too narrow).

Input (not tracked in git): data/GSS/GSS_stata/gss7224_r3a.dta
Outputs: analysis/GSS/outputs/education_sorting_us_gss.csv, _cells.csv, _ratio.html, _shares.html
"""

import warnings

import numpy as np
import pandas as pd

from common.assortative import BLUE, ORANGE, expected, ratio_lines, share_lines, summary, table
from common.paths import data_dir, outputs_dir
from common.plotting import write_html

warnings.simplefilter("ignore")
DATA = data_dir("GSS") / "GSS_stata" / "gss7224_r3a.dta"
OUT = outputs_dir("GSS")
PERIODS = [(1972, 1978), (1980, 1989), (1990, 1998), (2000, 2008), (2010, 2018), (2021, 2024)]
LEVELS = {"Four levels": (4, lambda s: np.select([s < 12, s == 12, s < 16], [0, 1, 2], 3)),
          "Degree or not": (2, lambda s: (s >= 16).astype(int))}
NAMES = ["Under 12 years", "12 years", "13–15 years", "16+ years"]


def main():
    d = pd.read_stata(DATA, convert_categoricals=False,
                      columns=["year", "age", "sex", "marital", "educ", "speduc", "wtssall", "wtssps"])
    d["wt"] = d.wtssps.fillna(d.wtssall)
    d = d[(d.marital == 1) & d.age.between(25, 44)].dropna(subset=["educ", "speduc", "wt", "sex"])
    woman = d.sex == 2
    d["w"], d["m"] = np.where(woman, d.educ, d.speduc), np.where(woman, d.speduc, d.educ)
    rows, cells = [], []
    for name, (k, lev) in LEVELS.items():
        base = None
        for lo, hi in PERIODS:
            g = d[d.year.between(lo, hi)]
            t = table(lev(g.w), lev(g.m), g.wt, k)
            base = base or t
            rows.append(dict(period=f"{lo}–{hi}", series=name, n=len(g), **summary(base, t)))
            if k == 4 and base is not t:
                r = t[0] / expected(base[0], t[0])
                cells += [dict(period=f"{lo}–{hi}", woman=NAMES[i], man=NAMES[j],
                               share=100 * t[0][i, j] / t[0].sum(), ratio=r[i, j])
                          for i in range(4) for j in range(4)]
    r = pd.DataFrame(rows)
    r.round(3).to_csv(OUT / "education_sorting_us_gss.csv", index=False)
    cells = pd.DataFrame(cells)
    cells.round(3).to_csv(OUT / "education_sorting_us_gss_cells.csv", index=False)
    write_html(ratio_lines(r, "period", "series", [BLUE, ORANGE],
                           "US married couples 25–44: mixed couples against 1972–78 matching"),
               OUT / "education_sorting_us_gss_ratio.html")
    write_html(share_lines(r, "period", "US married couples 25–44 at the same education level"),
               OUT / "education_sorting_us_gss_shares.html")
    print(r.round(2).to_string())
    print(cells[cells.period == "2021–2024"].pivot(index="woman", columns="man", values="ratio").round(2))


if __name__ == "__main__":
    main()
