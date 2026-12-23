"""Netherlands: births and marriages from CBS StatLine (OData API) for docs/countries/netherlands.md."""

import json
import urllib.parse
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "NLD"
OUT = outputs_dir("NSO") / "countries"
API = "https://opendata.cbs.nl/ODataApi/odata"
START, LAST = 1990, 2025
AGES = {"41400": "15–19", "70500": "20–24", "70600": "25–29", "70700": "30–34", "70800": "35–39", "70900": "40–44"}
TOTAL, FIRST = "T001111", "A019378"
FILTERS = {
    "85722NED": None,
    "37772ned": None,
    "37744ned": "BurgerlijkeStaatMoeder eq 'T001019' and Perioden ge '1990JJ00' and ("
                + " or ".join(f"LeeftijdVanDeMoeder eq '{a}'" for a in AGES) + ")",
    "86488NED": f"VolgordeVanGeboorteUitDeMoeder eq '{FIRST}'",
}


def table(code):
    path = RAW / f"{code}.json"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        url = f"{API}/{code}/TypedDataSet?$format=json"
        if FILTERS[code]:
            url += "&$filter=" + urllib.parse.quote(FILTERS[code])
        with urllib.request.urlopen(url, timeout=120) as r:
            path.write_bytes(r.read())
    df = pd.DataFrame(json.loads(path.read_text(encoding="utf-8"))["value"])
    if "Perioden" in df:
        df["year"] = df["Perioden"].str[:4].astype(int)
        df = df[df["year"].between(START, LAST)]
    return df


def link(code):
    return f"[{code}](https://opendata.cbs.nl/statline/#/CBS/nl/dataset/{code}/table)"


rows = []


def add(indicator, group, years, values):
    rows.extend((indicator, group, int(y), round(float(v), 4)) for y, v in zip(years, values) if pd.notna(v))


key = table("85722NED")
add("tfr", "", key["year"], key["GemiddeldKindertalPerVrouw_43"])

births = table("37744ned")
for code, age in AGES.items():
    for indicator, order in [("asfr", TOTAL), ("asfr_first", FIRST)]:
        d = births[(births["LeeftijdVanDeMoeder"] == code) & (births["VolgordeGeboorteUitDeMoeder"] == order)]
        add(indicator, age, d["year"], d["LevendgebLftMoederOp3112Rel_2"])

add("mab1", "", key["year"], key["Bij1eKind_51"])
add("births_order", "First births", key["year"], key["GemiddeldAantal1eKinderenPerVrouw_44"])
add("births_order", "Second births", key["year"], key["GemiddeldAantal2eKinderenPerVrouw_45"])
add("births_order", "Third and later births", key["year"],
    key["GemiddeldAantal3eKinderenPerVrouw_46"] + key["GemiddeldAantal4eOfVolgendeKind_47"])

unions = table("37772ned")
add("marriages", "Marriages", unions["year"], unions["HuwelijkssluitingenRelatief_2"])
add("marriages", "Registered partnerships", unions["year"], unions["TotaalPartnerschapsregistratiesRela_43"])

# Women with no child by the end of the year they turn x: 1 minus the first births per woman up to x.
# Rates after 2025 in this table are projected, so stop at the last observed year.
cohort = table("86488NED")
cohort = cohort[~cohort["LeeftijdOp31December"].isin(["10000"])].copy()
codes = cohort["LeeftijdOp31December"]
cohort["age"] = codes.map(lambda c: 15 if c == "41200" else int(c[1:3]) if c.startswith("1") else 49)
cohort["born"] = cohort["GeboortegeneratieVrouw"].str[:4].astype(int)
wide = cohort.pivot_table(index="born", columns="age", values="Vruchtbaarheidcijfers_1").sort_index(axis=1)
childless = 100 * (1 - wide.fillna(0).cumsum(axis=1))
for age in (25, 30, 35, 40, 45):
    s = childless[age]
    s.index = s.index + age
    s = s[(s.index >= START) & (s.index <= LAST)]
    add("childless", f"At {age}", s.index, s.values)

add("outside_marriage", "", key["year"],
    100 * key["MoederNietGehuwd_23"] / key["TotaalLevendGeborenKinderen_21"])

meta = {
    "office": "Statistics Netherlands (CBS)",
    "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Children per woman",
                    decimals=2, zero=False,
                    note=f"CBS StatLine {link('85722NED')}, 1990–2025. All figures are final. Residents of the "
                         "Netherlands, excluding the Caribbean Netherlands."),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age",
                     note=f"CBS StatLine {link('37744ned')}, 1990–2025. Age is the mother's age on 31 December of the "
                          "year of birth. 15–19 includes the few births to younger girls."),
        "mab1": dict(tab="Age at first birth", title="Mean age at first birth", unit="Years", decimals=1, zero=False,
                     note=f"CBS StatLine {link('85722NED')}, 1990–2025. Mean age of the mothers who had a first birth "
                          "that year, so it also depends on how many women there are at each age."),
        "births_order": dict(tab="Births by order", title="Total fertility rate by birth order",
                             unit="Children per woman", decimals=2, color="order",
                             note=f"CBS StatLine {link('85722NED')}, 1990–2025. Birth order counts the mother's live "
                                  "births. Third and later births is the sum of the CBS rates for third and for fourth "
                                  "and later births."),
        "marriages": dict(tab="Marriages", title="Marriages and registered partnerships per 1,000 people",
                          unit="Per 1,000 people", decimals=1,
                          note=f"CBS StatLine {link('37772ned')}, 1990–2025. Includes same-sex marriages (from April "
                               "2001) and remarriages. Registered partnerships began in 1998. From 2001 to 2009 they "
                               "include marriages converted into partnerships."),
        "childless": dict(tab="Childless by age", title="Women with no children, by age reached that year",
                          unit="% of women", decimals=1, color="none",
                          note=f"Computed from first-birth rates by birth cohort in CBS StatLine {link('86488NED')}, "
                               "women reaching each age in 1990–2025. The share is 1 minus the cohort's first births "
                               "per woman up to that age. It uses rates among women resident in each year, so it is "
                               "not a count of childless residents. Projected rates in the table are left out."),
        "asfr_first": dict(tab="First births by age", title="First births per 1,000 women by age",
                           unit="First births per 1,000 women", decimals=1, color="age",
                           note=f"CBS StatLine {link('37744ned')}, 1990–2025. The denominator is all women of that "
                                "age, including mothers. Age on 31 December."),
        "outside_marriage": dict(tab="Births outside marriage", title="Births outside marriage", unit="% of births",
                                 decimals=1,
                                 note=f"CBS StatLine {link('85722NED')}, 1990–2025, unmarried mothers' births divided "
                                      "by all births. From 2010 mothers in a registered partnership count as married; "
                                      "from 1998 to 2009 they don't. The fall in 2010 is this change."),
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    df["order"] = df["indicator"].map({k: i for i, k in enumerate(meta["indicators"])})
    df = df.sort_values("order", kind="stable").drop(columns="order")
    df.to_csv(OUT / "NLD.csv", index=False, encoding="utf-8", lineterminator="\n")
    (OUT / "NLD.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
