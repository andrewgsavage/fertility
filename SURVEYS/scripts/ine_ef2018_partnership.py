"""Spain, Encuesta de Fecundidad 2018 (INE): partner status by age and sex, from INE's published counts.

Shares are weighted population counts divided by each other: women from tables 30162 (marital status),
30201 (with a partner) and 30205 (without); men from 30315 and 30352, no partner being the remainder.
Writes research/data/survey_ine_ef2018_partnership.csv.
"""

import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from common.paths import data_dir  # noqa: E402

SRC = data_dir("SURVEYS") / "ine_ef2018"
AGES = {"Menos de 25 años": (18, 24), "Menos de 30 años": (18, 29), "De 25 a 29 años": (25, 29), "De 30 a 34 años": (30, 34),
        "De 35 a 39 años": (35, 39), "De 40 a 44 años": (40, 44), "De 45 a 49 años": (45, 49), "50 y más años": (50, 55),
        "Total": (18, 55)}

def read(t):
    d = pd.read_csv(SRC / f"{t}.csv", sep=";", encoding="utf-8-sig", dtype=str)
    d["Total"] = pd.to_numeric(d["Total"].str.replace(".", "", regex=False).str.replace(",", "."), errors="coerce")
    return d[d["Número de hijos"] == "Total"]

rows = []
for sex, marital, with_p, without in (("women", 30162, 30201, 30205), ("men", 30315, 30352, None)):
    m, p = read(marital), read(with_p)
    pop = m[m["Estado Civil"] == "Total"].set_index("Edad")["Total"]
    married = m[m["Estado Civil"].isin(["Casada", "Casado"])].set_index("Edad")["Total"]
    live = p[p["Convive en pareja"] == "Pareja con la que convive"].set_index("Edad")["Total"]
    apart = p[p["Convive en pareja"] == "Pareja con la que no convive"].set_index("Edad")["Total"]
    both = p[p["Convive en pareja"] == "Total"].set_index("Edad")["Total"]
    if without:
        w = read(without)
        none = w[w.iloc[:, 1] == "Total"].set_index("Edad")["Total"]
        assert ((both + none - pop).abs() <= 3).all(), (both + none - pop)
    else:
        none = pop - both
    for name, num, loc in (("living_with_partner", live, f"tables {with_p}, {marital}"),
                           ("partner_not_living_together", apart, f"tables {with_p}, {marital}"),
                           ("no_partner", none, f"tables {without or with_p}, {marital}"),
                           ("legally_married", married, f"table {marital}")):
        for a, (lo, hi) in AGES.items():
            if a in pop.index and pd.notna(num.get(a)):
                rows.append({"survey": "INE Encuesta de Fecundidad", "country": "ESP", "year": 2018, "sex": sex, "age_low": lo,
                             "age_high": hi, "measure": name, "denominator": "all residents 18-55 in the band",
                             "value": round(100 * num[a] / pop[a], 1), "unit": "%", "n": "", "weighted": "yes",
                             "source_url": f"https://www.ine.es/jaxi/Tabla.htm?tpx={marital if name == 'legally_married' else with_p}",
                             "locator": loc})
d = pd.DataFrame(rows)
d.to_csv(REPO / "research/data/survey_ine_ef2018_partnership.csv", index=False, encoding="utf-8")
print(d.pivot_table(index=["sex", "age_low", "age_high"], columns="measure", values="value").to_string())
