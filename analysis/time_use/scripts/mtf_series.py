"""Monitoring the Future percentages by grade and year, joined from three sources (imported by the chart scripts).

The survey's own files where they were run (mtf_yearly_percentages.csv: 12th grade from 2010, 8th and 10th from
2015), before that values read off published charts (twenge_2019_figures.csv, mtf_dating_and_later.csv), and
12th-grade dating in 2025 from the last of these.
"""

import pandas as pd

from common.paths import intermediate_dir

FRIENDS_BREAK = 2018  # "Every day" was added above "Almost every day", which raised the share by 9 to 10 points


def mtf():
    """measure, grade, year, percent. Friends from FRIENDS_BREAK on is a measure of its own, friends_later."""
    d = pd.concat([pd.read_csv(intermediate_dir("time_use") / f"{f}.csv")[["measure", "grade", "year", "percent"]]
                   for f in ("mtf_yearly_percentages", "twenge_2019_figures", "mtf_dating_and_later")])
    d = d[d.measure.isin(["friends", "parties", "going_out", "dating"])]
    d = d.drop_duplicates(["measure", "grade", "year"])  # the survey's own files come first
    d.loc[(d.measure == "friends") & (d.year >= FRIENDS_BREAK), "measure"] = "friends_later"
    return d.sort_values(["measure", "grade", "year"], ignore_index=True)
