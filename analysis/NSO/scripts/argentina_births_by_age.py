"""Argentina's births per woman by mother's 5-year age group and TFR, 2005-2024.

Births: Ministerio de Salud, DEIS nacidos vivos registrados, one CSV per year
(https://www.argentina.gob.ar/salud/deis/datos/nacidosvivos), counts by mother's age group
IMEDAD (under 15, 15-19 ... 40-44, 45+, not stated). The files have no birth order.
Births with age not stated are spread over the age groups pro rata. Under 15 counts at 10-14
and 45+ at 45-49 (women 45-49 as the denominator).

Women: UN WPP 2024 female population by single age (analysis/NSO/scripts/births_by_order_rates.women).

    pixi run python analysis/NSO/scripts/argentina_births_by_age.py

Raw CSVs are cached in data_dir("NSO")/arg/. Output: analysis/NSO/outputs/asfr_arg.csv
(year, group, births, women, asfr) and tfr_arg.csv (year, TFR, TFR_wpp).
"""

import io

import pandas as pd
import requests

from common.paths import data_dir, outputs_dir
from analysis.NSO.scripts.births_by_order_rates import women, wpp_tfr

BASE = "https://www.argentina.gob.ar/sites/default/files/2021/03/"
FILES = {**{y: f"nacweb{y % 100:02d}.csv" for y in range(2005, 2020)},
         2020: "nacweb20_0.csv", 2021: "nacweb21_0.csv", 2022: "nacweb22_0.csv", 2023: "nacweb23.csv",
         2024: "datos_sobre_nacidos_vivos_2024.csv"}
GROUPS = {1: 10, 2: 15, 3: 20, 4: 25, 5: 30, 6: 35, 7: 40, 8: 45}  # IMEDAD code -> first age of the group


def births(year):
    path = data_dir("NSO") / "arg" / FILES[year]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(BASE + FILES[year], headers={"User-Agent": "Mozilla/5.0"}, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    raw = path.read_bytes().decode("latin1").lstrip("﻿ï»¿")
    sep = ";" if raw.splitlines()[0].count(";") > raw.splitlines()[0].count(",") else ","
    d = pd.read_csv(io.StringIO(raw), sep=sep, dtype=str)
    d.columns = d.columns.str.strip().str.upper()
    code = pd.to_numeric(d.IMEDAD.str.extract(r"^(\d)")[0], errors="coerce")
    n = pd.to_numeric(d.CUENTA)
    b = n.groupby(code.map(GROUPS).fillna(-1).astype(int)).sum()
    known = b.drop(-1, errors="ignore")
    return known * (1 + b.get(-1, 0) / known.sum())


def main():
    w = women("ARG")
    rows = []
    for year in FILES:
        b = births(year)
        for lo, v in b.items():
            wom = w.loc[year].reindex(range(lo, lo + 5)).sum()
            rows.append({"year": year, "group": f"{lo}-{lo + 4}", "births": v, "women": wom, "asfr": v / wom})
    a = pd.DataFrame(rows)
    t = (5 * a.groupby("year").asfr.sum()).rename("TFR").reset_index()
    t["TFR_wpp"] = t.year.map(wpp_tfr("ARG"))
    out = outputs_dir("NSO")
    a.round(6).to_csv(out / "asfr_arg.csv", index=False)
    t.round(4).to_csv(out / "tfr_arg.csv", index=False)
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
