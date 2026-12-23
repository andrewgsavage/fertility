"""Poland: Statistics Poland (GUS) tables to outputs/countries/POL.csv and POL.yaml, for country_nso.py."""

import io
import urllib.request
import zipfile

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "POL"
OUT = outputs_dir("NSO") / "countries"
FILES = "https://stat.gov.pl/download/gfx/portalinformacyjny/en/defaultaktualnosci/"
PAGES = "https://stat.gov.pl/en/topics/"
SOURCES = {
    "births.xls": "3286/7/1/1/tabl3en.xls",
    "births_by_order.xls": "3286/7/1/1/tabl4en.xls",
    "fertility.xls": "3286/7/1/1/tabl5en.xls",
    "situation_2025.xlsx": "3286/13/6/1/sytuacjademograficznapolskido2025.xlsx",
    "yearbook_2022.zip": "3328/3/16/1/rd_2022_tablice_21-08-2024.zip",
    "yearbook_2023.zip": "3328/3/17/1/rd_2023_tablice_21-08-2024.zip",
    "yearbook_2025.zip": "3328/3/19/1/demographic_yearbook_of_poland_2025_tables.zip",
}
STRUCTURE = f"[Structure of the population]({PAGES}population/population/structure-of-the-population,7,1.html)"
SITUATION = ("[Demographic situation in Poland up to 2025]"
             f"({PAGES}population/population/demographic-situation-in-poland-up-to-2025,13,6.html)")
YEARBOOK = PAGES + "statistical-yearbooks/statistical-yearbooks/demographic-yearbook-of-poland-{}.html"
AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
START = 2000


def fetch(name):
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(FILES + SOURCES[name], headers={"User-Agent": "Mozilla/5.0"})
        path.write_bytes(urllib.request.urlopen(request, timeout=100).read())
    return path


def sheet(name, sheet_name=0):
    return pd.read_excel(fetch(name), sheet_name=sheet_name, header=None).values.tolist()


def yearbook(year, chapter, table):
    """Rows of one table of a yearbook: chapter is the workbook's number, table the start of the sheet's name."""
    with zipfile.ZipFile(fetch(f"yearbook_{year}.zip")) as z:
        member = next(n for n in z.namelist() if n.split("/")[-1].startswith(chapter))
        sheets = pd.read_excel(io.BytesIO(z.read(member)), sheet_name=None, header=None)
    return next(d for k, d in sheets.items() if k.strip().startswith(table)).values.tolist()


def years(rows):
    """{year: cells} for rows that start with a year. Keeps the first of each year, the country total."""
    out = {}
    for r in rows:
        first = str(r[0]).strip()
        if first.isdigit() and START <= int(first) <= 2100:
            out.setdefault(int(first), r)
    return out


def main():
    rows = []

    def add(indicator, group, table, column):
        rows.extend((indicator, group, year, round(float(r[column]), 4)) for year, r in sorted(table.items())
                    if str(r[column]).strip() not in (".", "nan"))

    fertility = years(sheet("fertility.xls"))
    add("tfr", "", fertility, 8)

    # The 2022 row by age adds up to a rate of 1.17, not the 1.26 beside it. The yearbook's row adds up.
    poland = next(r for r in yearbook(2023, "08", "Tabl. 77") if str(r[0]).startswith("P O L S K A"))
    by_age = [float(v) for v in poland[1:] if str(v) != "nan"][3:11]  # after births, births per 1,000 people, ages 15-49
    assert abs(sum(by_age[:7]) * 5 / 1000 - by_age[7]) < 0.01 and abs(by_age[7] - fertility[2022][8]) < 0.002, by_age
    fertility[2022][1:8] = by_age[:7]
    for year, r in fertility.items():
        assert abs(sum(r[1:8]) * 5 / 1000 - r[8]) < 0.012, (year, r)
    for i, age in enumerate(AGES, 1):
        add("asfr", age, fertility, i)
    add("mab1", "", fertility, 9)

    order = years(sheet("births_by_order.xls"))
    r = next(r for r in yearbook(2022, "08", "Tabl. 57") if str(r[1]).startswith("2021"))
    order[2021] = [2021, r[2], r[3], r[4], r[5], r[6], sum(r[7:11])]
    order = {y: [y, r[2], r[3], sum(r[4:7]) if r[2] != "." else "."] for y, r in order.items()}
    for i, group in enumerate(["First births", "Second births", "Third and later births"], 1):
        add("births_order", group, {y: [y, *(v / 1000 if v != "." else v for v in r[1:])] for y, r in order.items()}, i)

    marriages = years(yearbook(2025, "01", "Tabl. I"))
    add("marriages", "", marriages, 16)
    situation = sheet("situation_2025.xlsx", "Tablica 1A-ogółem")
    header = next(r for r in situation if str(r[0]).startswith("Wyszczególnienie"))
    i = next(i for i, r in enumerate(situation) if str(r[0]).strip().startswith("Małżeństwa"))
    column = next(c for c, v in enumerate(header) if str(v).startswith("2025"))
    rows.append(("marriages", "", 2025, float(situation[i + 1][column])))

    add("outside_marriage", "", years(sheet("births.xls")), 7)
    add("tfr_area", "Urban areas", years(sheet("fertility.xls", 1)), 8)
    add("tfr_area", "Rural areas", years(sheet("fertility.xls", 2)), 8)

    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["indicator", "group", "year", "value"]).to_csv(
        OUT / "POL.csv", index=False, lineterminator="\n")

    census = "Rates from 2020 use population based on the 2021 census"
    indicators = {
        "tfr": dict(
            tab="Total fertility rate", title="Total fertility rate", unit="Children per woman", decimals=2, zero=False,
            note=f"Statistics Poland {STRUCTURE}, table 5, 2000–2025. {census}. Within 0.02 of the Human Fertility "
                 "Database in 2000–2023."),
        "asfr": dict(
            tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women", decimals=1,
            color="age",
            note=f"Statistics Poland {STRUCTURE}, table 5, 2000–2025. {census}. 2022 is from the "
                 f"[Demographic Yearbook 2023]({YEARBOOK.format('2023,3,17')}), table 77, because the 2022 rates by age "
                 "in table 5 don't add up to its total fertility rate."),
        "mab1": dict(
            tab="Age at first birth", title="Mothers' median age at first birth", unit="Years", decimals=1, zero=False,
            note=f"Statistics Poland {STRUCTURE}, table 5, 2000–2025, no figure for 2018. Median, not mean: half of "
                 "first-time mothers are younger. It also moves with the number of women at each age. The table's mean "
                 "ages aren't used because their column headings appear to be swapped."),
        "births_order": dict(
            tab="Births by order", title="Live births by birth order", unit="Thousand births", decimals=1, color="order",
            note=f"Statistics Poland {STRUCTURE}, table 4, 2000–2025; 2021 from the "
                 f"[Demographic Yearbook 2022]({YEARBOOK.format('2022,3,16')}), table 57. No figures for 2018. Births of "
                 "unknown order are left out: 3.5% in 2024, 2.3% in 2025 and under 1% in other years. Counts, which fall "
                 "with the number of women as well as with birth rates."),
        "marriages": dict(
            tab="Marriages", title="Marriages per 1,000 people", unit="Marriages per 1,000 people", decimals=1,
            note=f"Statistics Poland [Demographic Yearbook 2025]({YEARBOOK.format('2025,3,19')}), table I, 2000–2024; "
                 f"2025 from {SITUATION}, table 1A. All marriages, including remarriages."),
        "outside_marriage": dict(
            tab="Births outside marriage", title="Births outside marriage", unit="% of live births", decimals=1,
            note=f"Statistics Poland {STRUCTURE}, table 3, 2000–2025. Includes births to cohabiting couples."),
        "tfr_area": dict(
            tab="Urban and rural", title="Total fertility rate in urban and rural areas", unit="Children per woman",
            decimals=2, zero=False,
            note=f"Statistics Poland {STRUCTURE}, table 5, 2000–2025. {census}."),
    }
    (OUT / "POL.yaml").write_text(
        yaml.safe_dump({"office": "Statistics Poland (GUS)", "indicators": indicators},
                       allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
