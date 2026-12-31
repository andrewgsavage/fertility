"""Time 15-year-olds spend online outside school (PISA 2018) and life satisfaction (PISA 2018 and 2022), by country and
sex, for docs/detail/young-peoples-internet-use.md. Uses the same student files as pisa_friends.py.

`--extract` reads them and writes wellbeing_extract.csv.gz beside them. It needs pyreadstat, which isn't in the pixi
environment; the other step doesn't. Answers on time online are bands, counted at their lower end (31 minutes for 31-60),
as the OECD does in table III.13.9 of PISA 2015 volume III, so the averages are minimums.

Output: intermediate/pisa_online_microdata.csv.
"""

import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from pisa_friends import FILES, SRC, WEIGHTS, estimate

from common.paths import intermediate_dir

ITEMS = {"life_satisfaction": "ST016Q01NA", "weekday_minutes": "IC006Q01TA", "weekend_minutes": "IC007Q01TA"}
MINUTES = {1: 0, 2: 1, 3: 31, 4: 61, 5: 121, 6: 241, 7: 361}


def extract_year(year):
    import pyreadstat

    with zipfile.ZipFile(FILES[year]) as z, tempfile.TemporaryDirectory() as tmp:
        name = next(n for n in z.namelist() if n.lower().endswith(".sav") and "qqq" in n.lower())
        items = list(ITEMS.values())[: 3 if year == 2018 else 1]
        d, _ = pyreadstat.read_sav(z.extract(name, tmp), usecols=["CNT", "ST004D01T", *items, *WEIGHTS])
    return d.assign(year=year)


def extract():
    with ProcessPoolExecutor(2) as pool:
        out = pd.concat(pool.map(extract_year, FILES))
    out.to_csv(SRC / "wellbeing_extract.csv.gz", index=False, compression={"method": "gzip", "compresslevel": 1})


def main():
    d = pd.read_csv(SRC / "wellbeing_extract.csv.gz")
    for c in (ITEMS["weekday_minutes"], ITEMS["weekend_minutes"]):
        d[c] = d[c].map(MINUTES)
    d["who"] = d.ST004D01T.map({1: "Girls", 2: "Boys"})
    rows = []
    for (cnt, year), g in d.groupby(["CNT", "year"]):
        for who, s in [("All", g), *g.groupby("who")]:
            for name, item in ITEMS.items():
                k = s[item].notna()
                if k.sum() < 100:
                    continue
                value, se = estimate(s.loc[k, item].to_numpy(), s.loc[k, WEIGHTS].to_numpy())
                rows.append(dict(cnt=cnt, year=year, who=who, measure=name, value=round(value, 3), se=round(se, 3), n=int(k.sum())))
    pd.DataFrame(rows).to_csv(intermediate_dir("time_use") / "pisa_online_microdata.csv", index=False)


if __name__ == "__main__":
    extract() if "--extract" in sys.argv else main()
