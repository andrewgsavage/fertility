"""As coupling_by_state_us.py, also split by ethnicity and by where the woman was born, for the years that
coupling_vs_births_by_state_us.py compares (2010-2012, 2017-2019 and 2022-2024), women 20-34.

Origin: Hispanic (HISP over 1), then white, Black and Asian or Pacific Islander among other women (RAC1P 1, 2,
and 6-7), and the rest, which includes two or more races. Born: in the state she lives in, elsewhere in the US
(or abroad to American parents, or in a US territory), or foreign-born (NATIVITY 2).

Output: analysis/ACS/outputs/coupling_by_state_origin_us.csv
"""

import sys

import coupling_by_state_us as base
import numpy as np

from common.paths import outputs_dir

YEARS = [2010, 2011, 2012, 2017, 2018, 2019, 2022, 2023, 2024]
KEYS = ["state", "band", "origin", "born", "degree", "half"]
OUT = outputs_dir("ACS") / "coupling_by_state_origin_us.csv"
base.COLS |= {"HISP", "RAC1P", "NATIVITY", "POBP"}


def tabulate(p, year):
    w = base.women(p)
    w = w[w.AGEP.between(20, 34)].copy()
    w["origin"] = np.select([w.HISP > 1, w.RAC1P == 1, w.RAC1P == 2, w.RAC1P.isin([6, 7])],
                            ["Hispanic", "White", "Black", "Asian"], "Other")
    w["born"] = np.select([w.NATIVITY == 2, w.POBP == w.state], ["abroad", "this state"], "elsewhere in the US")
    w["degree"] = (w.education == "Bachelor's or more").astype(int)
    out = w.groupby(KEYS)[base.SUMS].sum().astype(int).reset_index()
    out.insert(0, "year", year)
    return out


if __name__ == "__main__":
    base.count_years([int(a) for a in sys.argv[1:]] or YEARS, OUT, KEYS, tabulate)
