"""US people aged 25-34 by who they live with, split by race and ethnicity, birthplace, size of metropolitan area and rent.

Reads the one-row-a-person files of us_people.py and the areas and rents of us_areas.py. 2014 and 2020 are missing.
Metropolitan areas are classed once, by their population in 2012-2013 (summed over the PUMAs assigned to them), so that an
area never changes class. Metro figures start in 2012, when the 2010 PUMAs came in.

adjusted: change in a metro's share with parents that isn't explained by its mix, from the national change in each cell of
sex, age band, education, origin and birthplace (observed minus expected, in both periods).

Writes analysis/NSO/outputs/living_arrangements_us_{origin,birthplace,metro_size,metros,mix}.csv
"""

import by_education as be
import numpy as np
import pandas as pd

from common.paths import outputs_dir

IN, OUT = be.ROOT / "usa", outputs_dir("NSO")
YEARS = [y for y in range(2008, 2025) if y not in (2014, 2020)]  # 2014 is not extracted; 2020 is experimental
EARLY, LATE = [2012, 2013], [2022, 2023, 2024]
CATS = ["parents", "partner", "alone"]
SIZES = ["Outside metropolitan areas", "Under 1 million", "1 to 5 million", "5 million or more"]
CELL = ["sex", "band", "edu", "origin", "abroad"]


def load():
    parts = []
    for y in YEARS:
        d = pd.read_csv(IN / f"people_{y}.csv.gz")
        d = d[d.age <= 34].assign(year=y, band=lambda d: d.age >= 30)
        for c in ("edu", "origin", "cat"):
            d[c] = d[c].astype("category")
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    for c in CATS:
        d[c] = d.w * (d["cat"] == c)
    d["w2"] = d.w**2.0
    return d


def shares(d, keys):
    """Weighted shares by keys, n, the effective sample, and each row's share of its year and sex (and education, if a key)."""
    g = d.groupby(keys, observed=True).agg(n=("w", "size"), w=("w", "sum"), w2=("w2", "sum"), **{c: (c, "sum") for c in CATS})
    for c in CATS:
        g[c] = 100 * g[c] / g.w
    g["n_eff"] = g.w**2 / g.w2
    return g.drop(columns="w2").reset_index()


def areas(d):
    a = pd.read_csv(IN / "puma_metro.csv", dtype={"metro": str}).fillna({"metro": "", "metro_name": ""})
    pop = pd.concat([pd.read_csv(IN / f"pumas_{y}.csv") for y in EARLY]).groupby(["state", "puma"]).people.sum() / len(EARLY)
    p = a[a.vintage == 2010].merge(pop.reset_index(), on=["state", "puma"])
    size = p[p.metro != ""].groupby("metro").people.sum()
    d = d[d.year >= 2012].assign(vintage=lambda d: np.where(d.year < 2022, 2010, 2020)).merge(a, on=["vintage", "state", "puma"], how="left")
    print("people in unmatched PUMAs:", d.metro.isna().sum())
    d["pop"] = d.metro.map(size)
    d["size"] = np.select([d["pop"] >= 5e6, d["pop"] >= 1e6, d.metro.fillna("") != ""], SIZES[:0:-1], SIZES[0])
    return d


def metros(d):
    nat = d[d.year.isin(EARLY + LATE)].assign(late=lambda t: t.year >= 2022)
    nat = nat[nat.metro != ""]
    cell = nat.groupby(["late", *CELL], observed=True)[["parents", "partner", "w"]].sum()
    exp = (cell[["parents", "partner"]].div(cell.w, axis=0)).add_prefix("e_").reset_index()
    m = nat.merge(exp, on=["late", *CELL], how="left")
    m["e_parents"], m["e_partner"] = m.e_parents * m.w, m.e_partner * m.w
    m["graduate"], m["foreign"] = m.w * (m.edu == "high"), m.w * m.abroad
    g = m.groupby(["metro", "late"], observed=True).agg(n=("w", "size"), pop=("pop", "first"), name=("metro_name", "last"), **{
        k: (k, "sum") for k in ("w", "w2", "parents", "partner", "e_parents", "e_partner", "graduate", "foreign")})
    for c in ("parents", "partner", "e_parents", "e_partner", "graduate", "foreign"):
        g[c] = 100 * g[c] / g.w
    g["se"] = (g.parents * (100 - g.parents) * g.w2) ** 0.5 / g.w
    q = nat[["metro", "late", "income", "w"]].sort_values("income")
    cum = q.groupby(["metro", "late"]).w.cumsum() / q.groupby(["metro", "late"]).w.transform("sum")
    g["income"] = q[cum >= 0.5].groupby(["metro", "late"]).income.first()
    r = pd.read_csv(IN / "metro_rent.csv", dtype={"metro": str}).replace({"metro": {"31100": "31080"}})
    r = r[r.year.isin(EARLY + LATE)].assign(late=lambda r: r.year >= 2022).groupby(["metro", "late"]).rent.agg(["mean", "size"])
    g["rent"] = r["mean"]
    g["rent_share"] = 100 * 12 * g.rent / g.income
    return g.drop(columns=["w", "w2"]).reset_index()


def mix(d):
    """National change 2009-11 to 2022-24 if each group of origin, birthplace, education and age had kept its 2009-11 share."""
    rows = []
    for s, x in d.groupby("sex"):
        a, b = (x[x.year.isin(y)].groupby(["origin", "abroad", "edu", "band"], observed=True)[["w", *CATS]].sum() for y in ([2009, 2010, 2011], LATE))
        a, b = a.align(b, fill_value=0)
        for c in CATS:
            r = lambda t: t[c] / t.w
            total = lambda t: 100 * t[c].sum() / t.w.sum()
            rows.append(dict(sex=s, measure=c, base=total(a), latest=total(b), latest_at_base_mix=100 * (r(b) * a.w).sum() / a.w.sum()))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    d = load()
    o = pd.concat([shares(d, ["year", "sex", "origin", "edu"]), shares(d, ["year", "sex", "origin"]).assign(edu="all")])
    b = shares(d, ["year", "sex", "origin", "abroad"])
    for t, name in ((o, "origin"), (b, "birthplace")):
        t.round(3).to_csv(OUT / f"living_arrangements_us_{name}.csv", index=False)
    mix(d).round(2).to_csv(OUT / "living_arrangements_us_mix.csv", index=False)
    a = areas(d)
    z = pd.concat([shares(a, ["year", "sex", "size", "edu"]), shares(a, ["year", "sex", "size"]).assign(edu="all")])
    z.round(3).to_csv(OUT / "living_arrangements_us_metro_size.csv", index=False)
    metros(a).round(3).to_csv(OUT / "living_arrangements_us_metros.csv", index=False)
