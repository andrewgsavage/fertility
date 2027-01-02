"""US women: when they first lived with a partner and when that couple separated, NSFG 2006-10 to 2024-25.

One row per woman. A partner is a husband or a cohabiting male partner. The public files from 2015-17 on give years
without months, so every round is cut to calendar years, and year of birth is estimated from the interview month and
age in the same way in every round (right to within a year).

The end of a first couple follows COHOUT, the outcome of the first cohabitation: still cohabiting or married to him,
married him and it ended (MARDIS01), or separated without marrying (the stop year of the first former partner, the only
former partner dated in the 2022-23 and 2024-25 files). Women who married without cohabiting first use MARDIS01.

Inputs: data_dir("SURVEYS")/nsfg (see nsfg_measures.py for URLs). Used by nsfg_partner_starts_ends.py.
"""

import numpy as np
import pandas as pd

from nsfg_measures import WAVES, read
from nsfg_measures import DIR

ROUNDS = {k: (v[0], v[1], v[4]) for k, v in WAVES.items() if k >= "2006"}
ROUNDS["2024-2025"] = ("NSFG_2024_2025_FemRespPUFData.sas7bdat", None, "wgt2024_2025")
MONTHS = {"2006-2010", "2011-2013", "2013-2015"}  # dates are century months
NO_COUPLE, INTACT, ENDED, UNKNOWN = range(4)


def names(period):
    new = period >= "2022"
    return dict(start="strtoth1_y" if new else "strtothx_y", stop="stptogc1_y" if new else "stptogcx_y",
                stratum="vest" if new else "sest", cluster="vecl" if new else "secu")


def year(s, months):
    """Century month or calendar year to calendar year; refused, don't know and impossible dates to missing."""
    y = 1900 + (s - 1) // 12 if months else s
    return y.where(y.between(1950, 2026) & (s < 9990))


def women(period):
    dat, dct, w = ROUNDS[period]
    v = names(period)
    base = ["ager", "rmarital", "cmintvw", "parity", "evrcohab", "fmarno", "cohab1", "cohout", "mardat01", "mardis01"]
    d = read(dat, dct, base + list(v.values()) + [w]).rename(columns={w: "w", **{b: a for a, b in v.items()}})
    d["round"] = period
    d["interview"] = year(d.cmintvw, True)
    d["born"] = np.floor(1900 + (d.cmintvw - 0.5) / 12 - d.ager - 0.5)
    m = period in MONTHS
    cohab, married, divorced = (year(d[c], m) for c in ("cohab1", "mardat01", "mardis01"))
    start, stop = year(d.start, False), year(d.stop, False)
    d["first"] = np.fmin(cohab, married)
    d["state"] = UNKNOWN
    never = (d.evrcohab != 1) & (d.fmarno.fillna(0) == 0)
    d.loc[never, "state"] = NO_COUPLE
    direct = (d.evrcohab != 1) & (d.fmarno > 0) | (married < cohab)
    d["last"] = np.nan
    for who, ended, end in [(direct, d.mardis01.notna(), divorced),
                            (~direct & d.cohout.isin([1, 2]), False, np.nan),
                            (~direct & (d.cohout == 3), True, divorced),
                            (~direct & (d.cohout == 4), True, stop.where((start - cohab).abs() <= 1))]:
        who = who & ~never & d["first"].notna()
        d.loc[who, "state"] = np.where(pd.Series(ended, d.index)[who], ENDED, INTACT)
        d.loc[who, "last"] = pd.Series(end, d.index)[who]
    bad = (d.state == ENDED) & (d["last"].isna() | (d["last"] < d["first"]))
    d["bad_end"] = bad
    return d[["round", "interview", "born", "ager", "rmarital", "parity", "w", "stratum", "cluster", "state", "first",
              "last", "bad_end", "cohout"]]


def load():
    return pd.concat([women(p) for p in ROUNDS], ignore_index=True)


if __name__ == "__main__":
    d = load()
    print(d.groupby("round").agg(n=("w", "size"), millions=("w", lambda w: w.sum() / 1e6), strata=("stratum", "nunique"),
                                 bad_end=("bad_end", "sum"), born=("born", "min"), age=("ager", "max")))
    print(d.groupby(["round", "state"]).size().unstack())
    now = d.rmarital.isin([1, 2])
    print("recorded as still with first partner but not in a couple:",
          int(((d.state == INTACT) & ~now).sum()), "| never, but in a couple:", int(((d.state == NO_COUPLE) & now).sum()))
