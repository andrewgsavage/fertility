"""US: share of never-married, non-cohabiting adults who think they will marry, NSFG 2011-13 to 2017-19.

MARRCHANCE: 1 definitely yes, 2 probably yes, 3 probably no, 4 definitely no; other codes (don't know, refused) are
left out. 2006-10 used a five-point chance scale and 2022-23 dropped the item. Marital status is RMARITAL = 6
(never married, and not cohabiting). Weighted with each period's final weight.

Inputs: data_dir("SURVEYS")/nsfg (see nsfg_measures.py for URLs).
Output: research/data/survey_nsfg_expect_marry.csv
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from nsfg_measures import FTP, OUT, WAVES, read

PERIODS = ["2011-2013", "2013-2015", "2015-2017", "2017-2019"]
BANDS = [(15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44)]


def one(job):
    period, sex = job
    fd, fs, md, ms, w = WAVES[period]
    dat, dct = (fd, fs) if sex == "female" else (md, ms)
    d = read(dat, dct, ["ager", "rmarital", "marrchance", w]).rename(columns={w: "w"})
    d = d[(d.rmarital == 6) & d.marrchance.between(1, 4)]
    rows = []
    for lo, hi in BANDS:
        g = d[d.ager.between(lo, hi)]
        for measure, top in [("thinks will marry, definitely or probably", 2), ("thinks will marry, definitely", 1)]:
            rows.append(dict(survey="NSFG", country="USA", year=period, sex=sex, age_low=lo, age_high=hi,
                             measure=measure, denominator="never married, not cohabiting",
                             value=round(100 * np.average(g.marrchance <= top, weights=g.w), 1), unit="percent",
                             n=len(g), weighted="yes", source_url=FTP + "Datasets/NSFG/" + dat,
                             locator="MARRCHANCE among codes 1-4"))
    return rows


def main():
    with ProcessPoolExecutor(4) as pool:
        rows = [r for rs in pool.map(one, [(p, s) for s in ("female", "male") for p in PERIODS]) for r in rs]
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "survey_nsfg_expect_marry.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(t.pivot_table(index=["measure", "sex", "age_low"], columns="year", values="value").to_string())
    print(t.groupby("age_low").n.agg(["min", "max"]))


if __name__ == "__main__":
    main()
