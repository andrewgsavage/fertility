"""US birth rates by race and ethnicity, birthplace, size of metropolitan area and rent, from births_<year>.csv.gz
(us_people.py) and the areas and rents of us_areas.py.

A birth is a woman reporting one in the past 12 months, so it is placed at her age at the survey. Births per woman is five
times the sum of the rates in the six five-year bands from 15-19 to 40-44. Metropolitan areas are classed by population in 2012-2013, as in us_splits.py.

Writes analysis/NSO/outputs/births_us_{origin,birthplace,metro_size,metros}.csv
"""

import numpy as np
import pandas as pd
from us_splits import EARLY, IN, LATE, SIZES, areas

from common.paths import outputs_dir

OUT = outputs_dir("NSO")
BANDS = [f"{a}-{a + 4}" for a in range(15, 45, 5)]


def load():
    parts = []
    for f in sorted(IN.glob("births_*.csv.gz")):
        d = pd.read_csv(f, usecols=["state", "puma", "age", "edu", "origin", "abroad", "cat", "birth", "w"]).assign(year=int(f.name[7:11]))
        d["band"] = d.age // 5
        for c in ("edu", "origin", "cat"):
            d[c] = d[c].astype("category")
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    d["b"], d["w2"], d["partner"] = d.w * d.birth, d.w**2.0, d.w * (d["cat"] == "partner")
    return d


def rates(d, keys):
    """Births per 1,000 women in each band, with the variance, and births per woman over all bands."""
    g = d.groupby([*keys, "band"], observed=True).agg(n=("w", "size"), births=("birth", "sum"), w=("w", "sum"), w2=("w2", "sum"), b=("b", "sum"), partner=("partner", "sum")).reset_index()
    p = g.b / g.w
    g["rate"], g["var"], g["partner"] = 1000 * p, 1e6 * p * (1 - p) * g.w2 / g.w**2, 100 * g.partner / g.w
    t = g.groupby(keys, observed=True).agg(n=("n", "sum"), births=("births", "sum"), w=("w", "sum"), rate=("rate", "sum"), var=("var", "sum"), bands=("band", "size")).reset_index()
    t["rate"], t["var"] = t.rate * 5 / 1000, t["var"] * 25 / 1e6
    t.loc[t.bands < len(BANDS), "rate"] = np.nan
    g["band"] = g.band.map(lambda b: f"{5 * b}-{5 * b + 4}")
    return pd.concat([g.drop(columns=["w2", "b"]), t.drop(columns="bands").assign(band="per woman")])


if __name__ == "__main__":
    d = load()
    print(sorted(d.year.unique()), len(d))
    for keys, name in ((["year", "origin"], "origin"), (["year", "origin", "abroad"], "birthplace")):
        rates(d, keys).round(5).to_csv(OUT / f"births_us_{name}.csv", index=False)
    a = areas(d)
    a["size"] = pd.Categorical(a["size"], SIZES)
    rates(a, ["year", "size"]).round(5).to_csv(OUT / "births_us_metro_size.csv", index=False)
    a = a[(a.metro != "") & a.year.isin(EARLY + LATE)].assign(late=lambda t: t.year >= 2022)
    rates(a, ["metro", "late"]).round(5).to_csv(OUT / "births_us_metros.csv", index=False)
    cell = a.groupby(["late", "band", "edu", "origin", "abroad"], observed=True)[["b", "w"]].sum()
    a = a.merge((cell.b / cell.w).rename("e").reset_index(), on=["late", "band", "edu", "origin", "abroad"], how="left")
    a["b"] = a.w * a.e  # births expected from the area's mix of age, education, origin and birthplace
    e = rates(a, ["metro", "late"])
    e[e.band == "per woman"][["metro", "late", "rate"]].round(5).to_csv(OUT / "births_us_metros_expected.csv", index=False)
