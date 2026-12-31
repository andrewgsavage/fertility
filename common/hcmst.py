"""Couples in How Couples Meet and Stay Together (HCMST) 2017-2022, one row per couple, with how and when they met.

2017 wave: respondents with a partner, by year they first met. 2020 and 2022 waves: only partners who are new since the
wave before, kept if they met in 2018 or later. Someone who reported a different new partner in each wave is two couples.
The 2017 wave missed couples that had split by then; the later waves miss new couples that split between waves.
"""

import numpy as np
import pandas as pd

from common.paths import data_dir

DATA = data_dir("HCMST") / "hcmst_2017_2022.dta"
WAVES = [("w1", "w1_q21a_year", "w1_weight_combo"), ("w2", "w2_q21a_year", "w2_combo_weight"),
         ("w3", "w3_Q21A_year", "w3_combo_weight")]
FIRST_NEW = 2018
ANSWERS = ["met_online", "internet_dating", "met_through_friend", "met_through_family", "met_as_through_cowork",
           "bar_restaurant", "school", "college", "church"]


def couples():
    """Columns: wave, met (year), weight (mean 1 in each wave) and a 0/1 column per answer."""
    d = pd.read_stata(DATA, convert_categoricals=False)
    parts = []
    for wave, year, weight in WAVES:
        x = d[[f"{wave}_q24_{a}" for a in ANSWERS]].set_axis(ANSWERS, axis=1)
        x = x.assign(wave=wave, met=d[year], weight=d[weight])
        x = x[x.met.notna() & x.weight.notna() & x.met_online.notna()]
        parts.append(x if wave == "w1" else x[x.met >= FIRST_NEW])
    out = pd.concat(parts, ignore_index=True)
    out[ANSWERS] = out[ANSWERS].fillna(0)
    return out


def share(yes, weight):
    """Weighted % and the half-width of its 95% interval, allowing for the weights (Kish effective sample size)."""
    p = (yes * weight).sum() / weight.sum()
    n_eff = weight.sum() ** 2 / (weight ** 2).sum()
    return 100 * p, 196 * np.sqrt(p * (1 - p) / n_eff)
