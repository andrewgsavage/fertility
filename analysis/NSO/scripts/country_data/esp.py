"""Spain: INE's basic demographic indicators, for docs/countries/spain.md.

Downloads the INE API tables to data/NSO/country_pages/ESP/ (skipping files already there) and
writes outputs/countries/ESP.csv and ESP.yaml. Draw the charts with country_nso.py ESP.
"""

import json
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "ESP"
OUT = outputs_dir("NSO") / "countries"
API = "https://servicios.ine.es/wstempus/jsCache/ES/DATOS_TABLA/{}"

# indicator: (table, {series code: group}, first year)
SERIES = {
    "tfr": (1407, {"IDB72160": ""}, 1975),
    "asfr": (29293, {"IDB359302": "15–19", "IDB37223": "20–24", "IDB37224": "25–29",
                     "IDB37225": "30–34", "IDB37226": "35–39", "IDB37227": "40–44"}, 1975),
    "mab1": (48879, {"IDB80626": ""}, 1975),
    "births_order": (1407, {"IDB72393": "First births", "IDB72394": "Second births",
                            "IDB72395": "Third and later births", "IDB72396": "Third and later births"}, 1975),
    "marriages": (1379, {"IDB8400": "Women", "IDB8397": "Men"}, 1976),
    "outside_marriage": (1410, {"IDB47579": ""}, 1975),
    "tfr_nationality": (1407, {"IDB72161": "Spanish mothers", "IDB72162": "Foreign mothers"}, 2002),
    "foreign_mothers": (2776, {"IDB86407": ""}, 2002),
}


def link(table):
    return f"https://www.ine.es/jaxiT3/Tabla.htm?t={table}"


def load(table):
    path = RAW / f"{table}.json"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(API.format(table), timeout=60) as r:
            path.write_bytes(r.read())
    return {s["COD"]: s for s in json.loads(path.read_text(encoding="utf-8"), strict=False)}


def main():
    rows = []
    for key, (table, codes, start) in SERIES.items():
        data = load(table)
        for code, group in codes.items():
            rows += [(key, group, d["Anyo"], d["Valor"]) for d in data[code]["Data"]
                     if d["Anyo"] >= start and d["Valor"] is not None]
    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    # Third and fourth-or-later births are added together.
    df = df.groupby(["indicator", "group", "year"], sort=False, as_index=False)["value"].sum()
    df["value"] = df["value"].round(3)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "ESP.csv", index=False, encoding="utf-8", lineterminator="\n")

    last = {k: df.loc[df["indicator"] == k, "year"].max() for k in SERIES}
    first = {k: df.loc[df["indicator"] == k, "year"].min() for k in SERIES}

    def note(key, title, text):
        return f"INE, Basic demographic indicators, [{title}]({link(SERIES[key][0])}), {first[key]}–{last[key]}. {text}"

    meta = {"office": "INE", "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Births per woman",
                    decimals=2, zero=False,
                    note=note("tfr", "total fertility rate by birth order and nationality",
                              "Residents of Spain. Within 0.01 of the Human Fertility Database in every year.")),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age",
                     note=note("asfr", "fertility rates by five-year age group of the mother", "All nationalities.")),
        "mab1": dict(tab="Age at first birth", title="Mean age at first birth", unit="Years", decimals=1, zero=False,
                     note=note("mab1", "mean age at motherhood by birth order",
                               "Computed from fertility rates, so not affected by the age structure of women.")),
        "births_order": dict(tab="Births by order", title="Total fertility rate by birth order",
                             unit="Births per woman", decimals=2, color="order",
                             note=note("births_order", "total fertility rate by birth order and nationality",
                                       "Third and later is the sum of the published third and fourth-and-later rates. "
                                       "Rates are published to two decimals. They are per woman of any parity.")),
        "marriages": dict(tab="First marriages", title="First marriages per person (total first marriage rate)",
                          unit="First marriages per person", decimals=2, color="sex",
                          note=note("marriages", "total first marriage rate by sex and nationality",
                                    "Sum of first-marriage rates by age in the year: the share who would ever marry at "
                                    "that year's rates. It falls while marriage is being postponed.")),
        "outside_marriage": dict(tab="Births outside marriage", title="Births to unmarried mothers", unit="% of births",
                                 decimals=1,
                                 note=note("outside_marriage", "share of births to unmarried mothers",
                                           "Includes mothers living with a partner.")),
        "tfr_nationality": dict(tab="By nationality", title="Total fertility rate by nationality of mother",
                                unit="Births per woman", decimals=2, zero=False,
                                note=note("tfr_nationality", "total fertility rate by birth order and nationality",
                                          "Nationality, not country of birth, so naturalised mothers count as Spanish.")),
        "foreign_mothers": dict(tab="Births to foreign mothers", title="Births to mothers of foreign nationality",
                                unit="% of births", decimals=1,
                                note=note("foreign_mothers", "births by nationality of the mother and birth order",
                                          "Nationality, not country of birth.")),
    }}
    (OUT / "ESP.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000),
                                  encoding="utf-8")


if __name__ == "__main__":
    main()
