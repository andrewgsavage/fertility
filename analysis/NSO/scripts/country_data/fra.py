"""France: births, marriages and PACS from Insee's detailed xlsx tables for docs/countries/france.md."""

import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "FRA"
OUT = outputs_dir("NSO") / "countries"
SITE = "https://www.insee.fr/fr/statistiques"
START, LAST = 1990, 2025
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def sheets(page, file):
    """{sheet name: rows as lists of non-empty cell texts}. Read as XML: openpyxl rejects these files."""
    path = RAW / f"{page}_{file}"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(f"{SITE}/fichier/{page}/{file}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    z = zipfile.ZipFile(path)
    text = lambda el: "".join(t.text or "" for t in el.iter(NS + "t"))
    shared = [text(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    names = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet")]
    files = sorted((n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n)),
                   key=lambda n: int(re.search(r"(\d+)\.xml", n)[1]))
    out = {}
    for name, f in zip(names, files, strict=True):
        out[name] = []
        for row in ET.fromstring(z.read(f)).iter(NS + "row"):
            cells = []
            for c in row:
                v = c.find(NS + "v")
                s = v.text if v is not None else text(c)
                if c.get("t") == "s" and v is not None:
                    s = shared[int(s)]
                if s and s.strip():
                    cells.append(s.strip())
            if cells:
                out[name].append(cells)
    return out


def number(s):
    try:
        return float(s)
    except ValueError:
        return None  # nd, ///


def years(rows):
    """{year: numbers after it} for rows that start with a year, such as "2024 (p)"."""
    return {int(r[0][:4]): [number(s) for s in r[1:]] for r in rows if re.fullmatch(r"\d{4}( \(\w\))?", r[0])}


rows = []


def add(indicator, group, series):
    rows.extend((indicator, group, y, round(v, 4)) for y, v in sorted(series.items())
                if v is not None and START <= y <= LAST)


NATIONAL, BIRTHS = 8999017, "https://www.insee.fr/fr/statistiques/8999017"

tfr = years(sheets(NATIONAL, "3_ICF_age_moyen_femmes.xlsx")["ICF-âge moyen-mères"])
add("tfr", "", {y: v[0] / 100 for y, v in tfr.items()})

rates = sheets(NATIONAL, "2_Taux_fecondite_femmes.xlsx")
by_group = years(rates["FM - groupe d'âges"])
# Columns: 15-19, 20-24, 15-24, 25-29, 30-34, 35-39, 40-50, 40-44, 45-50; per 100 women.
for column, age in [(0, "15–19"), (1, "20–24"), (3, "25–29"), (4, "30–34"), (5, "35–39"), (7, "40–44")]:
    add("asfr", age, {y: v[column] * 10 for y, v in by_group.items()})

mab = years(sheets(NATIONAL, "9_Age_moyen_femmes_selon_le_rang.xlsx")["age_rang"])
add("mab1", "", {y: v[0] for y, v in mab.items()})

# TFR by birth order: Insee's rate at each age, split by the order shares of births at that age.
by_age = years(rates["FR - âge détaillé"])  # ages 15 to 50, per 10,000 women
ORDERS = {"First births": [1], "Second births": [2], "Third and later births": [3, 4]}
order_tfr = {o: {} for o in ORDERS}
for name, table in sheets(NATIONAL, "10_Nais_selon_rang_agemere.xlsx").items():
    if not re.fullmatch(r"\d{4}", name):
        continue
    year, total = int(name), dict.fromkeys(ORDERS, 0.0)
    for r in table:
        m = re.match(r"(\d+) ans", r[0])
        if not m:
            continue
        age, births = int(m[1]), [float(x) for x in r[1:6]]
        ages = range(15, 19) if "moins" in r[0] else range(45, 51) if "plus" in r[0] else [age]
        rate = sum(by_age[year][a - 15] or 0 for a in ages) / 10_000
        for o, columns in ORDERS.items():
            total[o] += rate * sum(births[c] for c in columns) / births[0]
    for o in ORDERS:
        order_tfr[o][year] = total[o]
for o, series in order_tfr.items():
    add("births_order", o, series)

add("marriages", "Marriages", {y: v[0] / 1000 for y, v in years(sheets(8721187, "1_Mariages_tnup.xlsx")["FR"]).items()})
add("marriages", "PACS", {y: v[0] / 1000 for y, v in years(sheets(8721187, "3_Pacs.xlsx")["FR"]).items()
                          if y >= 2000 and v[0]})

cohorts = years(sheets(NATIONAL, "4_Descendance_femmes.xlsx")["FM"])  # per 100 women, ages 15 up
for age in (25, 30, 35, 40, 45):
    add("children_by_age", f"By {age}", {born + age: v[age - 15] / 100 for born, v in cohorts.items()
                                         if len(v) > age - 15 and v[age - 15] is not None})

add("outside_marriage", "", {y: v[0] for y, v in years(sheets(9000179, "t47.xlsx")["FM"]).items()})
born_abroad = years(sheets(9000183, "t37ter.xlsx")["FM"])
add("mothers_abroad", "", {y: 100 * v[7] / v[0] for y, v in born_abroad.items() if y >= 1998})

SCOPE = "Metropolitan France"
FRANCE = "France including the overseas departments, with Mayotte from 2014"
meta = {
    "office": "Insee",
    "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Children per woman",
                    decimals=2, zero=False,
                    note=f"Insee [NAIS3]({BIRTHS}), 1990–2025. {SCOPE}, as in the Human Fertility Database. "
                         "2023–2025 are provisional. Including the overseas departments, the rate was 2.03 in 2010 "
                         "and 1.56 in 2025."),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age",
                     note=f"Insee [NAIS2]({BIRTHS}), 1990–2025. {SCOPE}. Age is the age the mother reaches during the "
                          "year of birth. 2023–2025 are provisional."),
        "mab1": dict(tab="Age at first birth", title="Mean age at first birth", unit="Years", decimals=1, zero=False,
                     note=f"Insee [NAIS9]({BIRTHS}), 1998, 2006, 2010 and 2013–2024; no other years since 1990 are "
                          "published. Mean age at the year's first-birth rates, so it doesn't depend on how many women "
                          "there are at each age. Metropolitan France in 1998, France without Mayotte in 2006–2013, "
                          "France with Mayotte from 2014. Birth order comes from the census, because Insee finds birth "
                          "certificates unreliable for it."),
        "births_order": dict(tab="Births by order", title="Total fertility rate by birth order",
                             unit="Children per woman", decimals=2, color="order",
                             note=f"Computed from Insee [NAIS10]({BIRTHS}) (births by order and mother's age) and "
                                  "NAIS2 (birth rates by single year of age), 2014–2024: the birth rate at each age is "
                                  "split by that age's share of births of each order. France including the overseas "
                                  "departments and Mayotte. Insee takes birth order from the census, because birth "
                                  "certificates are unreliable for it, and publishes no earlier years. Birth rates for "
                                  "2023 and 2024 are provisional."),
        "marriages": dict(tab="Marriages and PACS", title="Marriages and civil partnerships (PACS)", unit="Thousand",
                          decimals=0,
                          note="Insee [marriages and PACS](https://www.insee.fr/fr/statistiques/8721187), marriages "
                               f"1990–2025 (2025 provisional), PACS 2000–2024. {FRANCE}. Both include same-sex "
                               "couples (marriages from 2013). PACS have a slight series break in 2007."),
        "children_by_age": dict(tab="Children by age", title="Children per woman by age reached that year",
                                unit="Children per woman", decimals=2,
                                note=f"Insee [NAIS4]({BIRTHS}) (children born to each birth cohort by the end of the "
                                     f"year it reaches an age), women reaching each age in 1990–2025. {SCOPE}. Years "
                                     "that use birth rates for 2023–2025 are provisional."),
        "outside_marriage": dict(tab="Births outside marriage", title="Births outside marriage", unit="% of births",
                                 decimals=1,
                                 note="Insee [T47](https://www.insee.fr/fr/statistiques/9000179), 1990–2025. "
                                      f"{SCOPE}. Parents in a PACS count as unmarried. The 2023 birth form asks about "
                                      "marriage directly and finds more married parents, which causes the drop that "
                                      "year."),
        "mothers_abroad": dict(tab="Mothers born abroad", title="Births to mothers born abroad", unit="% of births",
                               decimals=1,
                               note="Insee [T37TER](https://www.insee.fr/fr/statistiques/9000183), 1998–2025. "
                                    f"{SCOPE}. Mothers born in the overseas departments and collectivities count as "
                                    "born in France. Slight series breaks in 2010 and 2011."),
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["indicator", "group", "year", "value"]).to_csv(
        OUT / "FRA.csv", index=False, encoding="utf-8", lineterminator="\n")
    (OUT / "FRA.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
