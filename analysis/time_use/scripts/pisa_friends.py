"""Days a week 15-year-olds spend time with friends right after school, from PISA's optional well-being questionnaire
(WB158Q01HA, 2018 and 2022), by country and sex, for docs/detail/teenagers-going-out-and-dating.md.

Inputs, from https://webfs.oecd.org/pisa2022/index.html (no login), in data_dir("PISA"):
2018/SPSS_STU_QQQ.zip and 2022/STU_QQQ_SPSS.zip.

`--extract` reads them and writes friends_extract.csv.gz beside them. It needs pyreadstat, which isn't in the pixi
environment; the other step doesn't. The item is coded 1 for 0 days up
to 7 for 6 days, so days are the code minus 1; the Irish report on PISA 2022 (Nelis et al. 2025, table A4.18) prints the mean
code, one too high. Standard errors use the 80 balanced repeated replicate weights (Fay factor 0.5).

Output: intermediate/pisa_friends.csv.
"""

import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from common.paths import data_dir, intermediate_dir

SRC = data_dir("PISA")
FILES = {2018: SRC / "2018" / "SPSS_STU_QQQ.zip", 2022: SRC / "2022" / "STU_QQQ_SPSS.zip"}
ITEM = "WB158Q01HA"
WEIGHTS = ["W_FSTUWT"] + [f"W_FSTURWT{i}" for i in range(1, 81)]


def extract_year(year):
    import pyreadstat

    with zipfile.ZipFile(FILES[year]) as z, tempfile.TemporaryDirectory() as tmp:
        name = next(n for n in z.namelist() if n.lower().endswith(".sav") and "qqq" in n.lower())
        sav = z.extract(name, tmp)
        _, meta = pyreadstat.read_sav(sav, metadataonly=True)
        print(year, name, meta.column_names_to_labels.get(ITEM), meta.variable_value_labels.get(ITEM), flush=True)
        d, _ = pyreadstat.read_sav(sav, usecols=["CNT", "ST004D01T", ITEM, *WEIGHTS])
    asked = d.groupby("CNT")[ITEM].transform("count") > 0
    return d[asked].assign(year=year)


def extract():
    with ProcessPoolExecutor(2) as pool:
        pd.concat(pool.map(extract_year, FILES)).to_csv(SRC / "friends_extract.csv.gz", index=False)


def estimate(x, w):
    """Weighted mean of x and its standard error."""
    m = (x[:, None] * w).sum(0) / w.sum(0)
    return m[0], np.sqrt(((m[1:] - m[0]) ** 2).sum() / (80 * 0.5**2))


def main():
    d = pd.read_csv(SRC / "friends_extract.csv.gz")
    d["who"] = d.ST004D01T.map({1: "Girls", 2: "Boys"})
    rows = []
    for (cnt, year), g in d.groupby(["CNT", "year"]):
        for who, s in [("All", g), *g.groupby("who")]:
            k = s[ITEM].notna()
            x, w = s.loc[k, ITEM].to_numpy() - 1, s.loc[k, WEIGHTS].to_numpy()
            r = dict(cnt=cnt, year=year, who=who, n=int(k.sum()), missing=round(100 * (1 - s.loc[k, "W_FSTUWT"].sum() / s.W_FSTUWT.sum()), 1))
            for stat, v in (("days", x), ("none", 100.0 * (x == 0)), ("four_plus", 100.0 * (x >= 4))):
                r[stat], r[stat + "_se"] = estimate(v, w)
            rows.append(r)
    out = pd.DataFrame(rows).round(3)
    out.to_csv(intermediate_dir("time_use") / "pisa_friends.csv", index=False)
    both = out.pivot(index=["cnt", "who"], columns="year").dropna()
    for stat in ("days", "none", "four_plus"):
        change, se = both[stat][2022] - both[stat][2018], np.hypot(both[stat + "_se"][2018], both[stat + "_se"][2022])
        print(stat, pd.DataFrame({2018: both[stat][2018], 2022: both[stat][2022], "change": change, "z": change / se}).round(2), sep="\n")


if __name__ == "__main__":
    extract() if "--extract" in sys.argv else main()
