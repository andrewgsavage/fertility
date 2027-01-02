"""Women aged 15-44 by 5-year age group and partnership status, Mexico and Colombia, from labour force surveys.

Mexico: INEGI ENOE (ENOE-N from 2020 Q3), third quarter, sociodemographic file: E_CON (1 consensual union,
  2 separated, 3 divorced, 4 widowed, 5 married, 6 single, 9 not stated), weight FAC / FAC_TRI, complete interviews of
  usual residents.
Colombia: DANE GEIH, July-September, person file: P6070 (1 and 2 living with a partner, under or over two years,
  3 married, 4 separated or divorced, 5 widowed, 6 single), weight FEX_C / FEX_C18. No 2021, whose file is on the
  older census frame.
Both are what the woman (or whoever answered for the household) says, as in the birth records.

    pixi run python analysis/NSO/scripts/women_by_partnership_latam.py [mex|col year ...]

Caches data/NSO/<mex|col>/partnership/women_<year>.csv (age, code, women, n). Writes
analysis/NSO/outputs/women_by_partnership_latam.csv (country, year, age, status, share, n).
"""

import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from colombia_fertility_by_education import GEIH, person_files, read_csv  # noqa: E402
from mexico_births_by_education import enoe_zip  # noqa: E402
from common.paths import data_dir, outputs_dir  # noqa: E402

AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
YEARS = {"mex": range(2005, 2025), "col": sorted(GEIH)}
STATUS = {"mex": {1: "cohabiting", 5: "married", 2: "no partner", 3: "no partner", 4: "no partner", 6: "no partner"},
          "col": {1: "cohabiting", 2: "cohabiting", 3: "married", 4: "no partner", 5: "no partner", 6: "no partner"}}
NAMES = {"mex": "Mexico", "col": "Colombia"}


def count(age, code, w):
    band = np.select([(age >= int(a[:2])) & (age <= int(a[3:])) for a in AGES], AGES, default="")
    d = pd.DataFrame({"age": band, "code": code.fillna(-1).astype(int), "w": w})
    return d[d.age != ""].groupby(["age", "code"]).w.agg(women="sum", n="size").reset_index()


def mexico(year):
    z = enoe_zip(year)
    raw = z.read(next(n for n in z.namelist() if "sdem" in n.lower() and n.lower().endswith(".csv")))
    want = {"r_def", "c_res", "sex", "eda", "e_con", "fac", "fac_tri"}
    d = pd.read_csv(io.BytesIO(raw), usecols=lambda c: c.strip().lower() in want, encoding="latin-1", low_memory=False)
    d.columns = [c.strip().lower() for c in d.columns]
    d = d.apply(pd.to_numeric, errors="coerce")
    d = d[(d.r_def == 0) & d.c_res.isin([1, 3]) & (d.sex == 2)]
    return count(d.eda, d.e_con, d["fac_tri"] if "fac_tri" in d else d["fac"])


def colombia(year):
    parts, weight = [], "FEX_C" if year < 2022 else "FEX_C18"
    for raw in person_files(year):
        d = read_csv(raw, usecols=lambda c: c.strip().upper() in {"P6020", "P3271", "P6040", "P6070", weight})
        d = d.apply(pd.to_numeric, errors="coerce")
        d = d[d["P6020" if "P6020" in d else "P3271"] == 2]
        parts.append(count(d.P6040, d.P6070, d[weight]))
    if len(parts) < 3:
        raise RuntimeError(f"GEIH {year}: {len(parts)} July-September person files")
    return pd.concat(parts).groupby(["age", "code"], as_index=False).sum()


def load(job):
    key, year = job
    path = data_dir("NSO") / key / "partnership" / f"women_{year}.csv"
    if not path.exists():
        d = {"mex": mexico, "col": colombia}[key](year)
        path.parent.mkdir(parents=True, exist_ok=True)
        d.to_csv(path, index=False)
        print(f"{key} {year}: {d.n.sum():,} women, {d.women.sum() / 1e6:.1f}M", flush=True)
    d = pd.read_csv(path)
    d["status"] = d.code.map(STATUS[key]).fillna("not stated")
    return d.groupby(["age", "status"], as_index=False)[["women", "n"]].sum().assign(country=NAMES[key], year=year)


def main():
    args = sys.argv[1:]
    if args:
        load((args[0], int(args[1])))
        return
    jobs = [(k, y) for k, ys in YEARS.items() for y in ys]
    with ProcessPoolExecutor(4) as ex:
        d = pd.concat(ex.map(load, jobs))
    known = d[d.status != "not stated"].copy()
    known["share"] = known.women / known.groupby(["country", "year", "age"]).women.transform("sum")
    print("Women with status not stated, %:", round(100 * (1 - known.women.sum() / d.women.sum()), 2))
    known[["country", "year", "age", "status", "share", "n"]].round(5).to_csv(
        outputs_dir("NSO") / "women_by_partnership_latam.csv", index=False)
    p = known[known.status == "no partner"].pivot_table(index=["country", "year"], columns="age", values="share")
    print((100 * p).round(1).to_string())


if __name__ == "__main__":
    main()
