"""Hungary: KSH STADAT tables to outputs/countries/HUN.csv and HUN.yaml, for country_nso.py."""

import csv
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "HUN"
OUT = outputs_dir("NSO") / "countries"
URL = "https://www.ksh.hu/stadat_files/nep/en/{}"
AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
START = 2000


def link(code, title):
    return f"KSH STADAT [{title}]({URL.format(code + '.html')})"


def table(code):
    """{year: [cells]} for the rows of a STADAT table that start with a year."""
    path = RAW / f"{code}.csv"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        content = urllib.request.urlopen(URL.format(path.name), timeout=60).read()
        if content.lstrip().startswith(b"<"):  # the site answers a request it rejects with a web page
            raise SystemExit(f"{path.name}: KSH returned a page, not the table")
        path.write_bytes(content)
    rows = csv.reader(path.read_text(encoding="cp1250").splitlines(), delimiter=";")
    return {int(r[0]): r for r in rows if r and r[0].isdigit() and int(r[0]) >= START}


def number(text):
    return float(text.replace("\xa0", "").replace(" ", "").replace(",", "."))


def main():
    rows = []

    def add(indicator, group, code, column):
        rows.extend((indicator, group, year, number(r[column])) for year, r in table(code).items())

    add("tfr", "", "nep0006", 3)
    for i, age in enumerate(AGES, 1):
        add("asfr", age, "nep0008", i)
    add("mab1", "", "nep0007", 7)
    add("marriages", "", "nep0016", 4)
    add("age_first_marriage", "", "nep0016", 8)
    add("births_marital", "Married women", "nep0007", 5)
    add("births_marital", "Unmarried women", "nep0007", 6)
    add("outside_marriage", "", "nep0007", 9)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["indicator", "group", "year", "value"]).to_csv(
        OUT / "HUN.csv", index=False, lineterminator="\n")

    births = link("nep0007", "22.1.1.7, live births by characteristics")
    marriages = link("nep0016", "22.1.1.16, main indicators of marriages")
    census = ("Population is based on the 2001 census to 2011, the 2011 census from 2012 and the 2022 census after that, "
              "so rates jump between 2011 and 2012")
    indicators = {
        "tfr": dict(
            tab="Total fertility rate", title="Total fertility rate", unit="Children per woman", decimals=2, zero=False,
            note=f"{link('nep0006', '22.1.1.6, live births and total fertility rate')}, 2000–2025. {census}: "
                 "births rose 2.5% that year and the rate 9%. Within 0.02 of the Human Fertility Database in 2000–2020, except "
                 "2011 (0.03 lower) and 2020 (0.03 higher), when the two use different population estimates."),
        "asfr": dict(
            tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women", decimals=1,
            color="age",
            note=f"{link('nep0008', '22.1.1.8, live births per 1,000 females of corresponding age')}, 2001–2025. {census}."),
        "mab1": dict(
            tab="Age at first birth", title="Women's mean age at first birth", unit="Years", decimals=1, zero=False,
            note=f"{births}, 2001–2025. Mean weighted by birth rates at each age."),
        "marriages": dict(
            tab="Marriages", title="Marriages per 1,000 unmarried women", unit="Marriages per 1,000 unmarried women",
            decimals=1,
            note=f"{marriages}, 2001–2025. Women aged 15 and over; includes remarriages, which were 30% of marriages in "
                 "2025. No series for first marriages alone."),
        "age_first_marriage": dict(
            tab="Age at first marriage", title="Women's mean age at first marriage", unit="Years", decimals=1, zero=False,
            note=f"{marriages}, 2001–2025."),
        "births_marital": dict(
            tab="Births by marital status", title="Births per 1,000 married and unmarried women",
            unit="Births per 1,000 women", decimals=1,
            note=f"{births}, 2001–2025. Women aged 15–49. Unmarried women include those cohabiting, and the rates aren't "
                 "adjusted for age, so a change in who marries moves both lines."),
        "outside_marriage": dict(
            tab="Births outside marriage", title="Births outside marriage", unit="% of live births", decimals=1,
            note=f"{births}, 2001–2025. Includes births to cohabiting couples."),
    }
    (OUT / "HUN.yaml").write_text(
        yaml.safe_dump({"office": "KSH, the Hungarian Central Statistical Office", "indicators": indicators},
                       allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
