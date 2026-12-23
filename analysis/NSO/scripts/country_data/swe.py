"""Sweden: Statistics Sweden web tables for docs/countries/sweden.md.

The statistics database (statistikdatabasen.scb.se, table FruktsamhetSum and others) refused all
connections when this was written, so the figures are read from archived copies of the office's own pages.
"""

import html
import re
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "SWE"
OUT = outputs_dir("NSO") / "countries"
SCB = "https://www.scb.se/hitta-statistik/"
STATS = SCB + ("statistik-efter-amne/befolkning-och-levnadsforhallanden/befolkningens-sammansattning-och-utveckling/")
PAGES = {  # name: (date of the archived copy, address)
    "projection": ("20261026041904", STATS + "befolkningsframskrivningar/produktrelaterat/rapporter/"
                   "sveriges-framtida-befolkning-2026-2070/"),
    "parents_age": ("20261023133039", SCB + "sverige-i-siffror/manniskorna-i-sverige/foraldrars-alder-i-sverige/"),
    "births": ("20260921030632", SCB + "sverige-i-siffror/manniskorna-i-sverige/fodda-i-sverige/"),
    "marriages": ("20250704060754", SCB + "sverige-i-siffror/manniskorna-i-sverige/gifta-i-sverige"),
    "history": ("20250228013104", STATS + "befolkningsstatistik/pong/tabell-och-diagram/"
                "befolkningsstatistik-i-sammandrag/befolkningsutveckling--fodda-doda-in--och-utvandring-samt-"
                "giftermal-och-skilsmassor-17492024/"),
}


def tables(page):
    """Every table on the page, as lists of rows of cell texts."""
    path = RAW / f"{page}.html"
    if not path.exists():
        date, url = PAGES[page]
        content = urllib.request.urlopen(f"https://web.archive.org/web/{date}id_/{url}", timeout=60).read()
        RAW.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    text = path.read_text(encoding="utf-8")
    out = []
    for table in re.findall(r"(?s)<table.*?</table>", text):
        out.append([[" ".join(html.unescape(re.sub(r"(?s)<[^>]+>", " ", c)).split())
                     for c in re.findall(r"(?s)<t[dh].*?</t[dh]>", row)]
                    for row in re.findall(r"(?s)<tr.*?</tr>", table)])
    return out


def number(text):
    text = text.replace(" ", "").replace(",", ".")
    return float(text) if re.fullmatch(r"\d+(\.\d+)?", text) else None


def across(page, label):
    """Year -> value from the first table with years across the top and a row called label."""
    for t in tables(page):
        years = [int(c) for c in t[0] if re.fullmatch(r"\d{4}", c)]
        for row in t[1:]:
            if len(years) > 5 and row and row[0] == label:
                values = [number(c) for c in row[-len(years):]]
                return dict(zip(years, values))
    raise SystemExit(f"{page}: no row {label}")


def down(page, column):
    """Year -> value from the first table with years down the side and a column headed column."""
    for t in tables(page):
        if t and column in t[0]:
            i = t[0].index(column)
            return {int(r[0]): number(r[i]) for r in t[1:] if len(r) > i and re.fullmatch(r"\d{4}", r[0])
                    and number(r[i]) is not None}
    raise SystemExit(f"{page}: no column {column}")


def link(page, title):
    return f"Statistics Sweden [{title}]({PAGES[page][1]})"


def main():
    rows = []

    def add(indicator, series, group="", start=1970):
        rows.extend((indicator, group, y, round(v, 3)) for y, v in series.items() if v is not None and y >= start)

    add("tfr", down("projection", "Barn per kvinna"))
    add("mab1", across("parents_age", "Mödrar"))
    add("births", across("births", "Totalt"))
    add("births_young_old", across("parents_age", "Tonåringar"), "Mothers under 20")
    add("births_young_old", across("parents_age", "40+"), "Mothers 40 and over")

    population, marriages = down("history", "Folkmängd"), down("history", "Giftermål [1]")
    add("marriages", {y: 1000 * n / ((population[y] + population[y - 1]) / 2) for y, n in marriages.items()
                      if y - 1 in population}, start=2000)
    add("age_first_marriage", across("marriages", "Kvinnor"))

    for column, group in {"Födda i Sverige - historik": "Born in Sweden",
                          "Födda i Norden/EU - historik": "Born in other Nordic or EU countries",
                          "Födda i Asien - historik": "Born in Asia",
                          "Födda i Afrika - historik": "Born in Africa"}.items():
        add("tfr_origin", down("projection", column), group, start=2000)

    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    span = df.groupby("indicator")["year"].agg(["min", "max"])
    print(span)

    def years(key):
        return f"{span.loc[key, 'min']}–{span.loc[key, 'max']}"

    projection = link("projection", "Sveriges framtida befolkning 2026–2070")
    archived = "Read from an archived copy of the page."
    meta = {"office": "Statistics Sweden", "indicators": {
        "tfr": dict(
            tab="Total fertility rate", title="Total fertility rate", unit="Births per woman", decimals=2, zero=False,
            note=f"{projection}, observed rates, {years('tfr')}. The office’s summary tables give 1.42 for 2025, where "
                 f"this report gives 1.43. Up to 0.02 below the Human Fertility Database in 2002–2005. {archived}"),
        "mab1": dict(
            tab="Age at first birth", title="Mean age of mothers at first birth", unit="Years", decimals=1, zero=False,
            note=f"{link('parents_age', 'Föräldrars ålder i Sverige')}, {years('mab1')}. A mean over the births of the "
                 f"year, so it also moves with the age structure. {archived}"),
        "births": dict(
            tab="Births", title="Live births", unit="Live births", decimals=0,
            note=f"{link('births', 'Födda i Sverige')}, {years('births')}. {archived}"),
        "births_young_old": dict(
            tab="Teenage and over-40 mothers", title="Births to mothers under 20 and 40 and over", unit="Live births",
            decimals=0,
            note=f"{link('parents_age', 'Föräldrars ålder i Sverige')}, {years('births_young_old')}. Counts, not rates. "
                 "The page has no 2025 figure because of a change in disclosure control. Rates by age and births by "
                 f"order are in the office’s database, which could not be reached. {archived}"),
        "marriages": dict(
            tab="Marriages", title="Marriages per 1,000 people", unit="Per 1,000 people", decimals=1,
            note=f"{link('history', 'Befolkningsutveckling 1749–2024')}, {years('marriages')}. Marriages of all orders "
                 "over the mean of the populations at the start and end of the year, both from the table. The count "
                 f"was redefined from 2000, so earlier years are left out. {archived}"),
        "age_first_marriage": dict(
            tab="Age at first marriage", title="Mean age of women at first marriage", unit="Years", decimals=1,
            zero=False,
            note=f"{link('marriages', 'Gifta i Sverige')}, {years('age_first_marriage')}. The 1989 peak is a change in "
                 f"the widow’s pension that led many older cohabiting couples to marry. {archived}"),
        "tfr_origin": dict(
            tab="TFR by country of birth", title="Total fertility rate by mother’s region of birth",
            unit="Births per woman", decimals=2, zero=False,
            note=f"{projection}, observed rates, {years('tfr_origin')}. Women born in the rest of Europe, the Americas "
                 f"and Oceania are left out. The office says births soon after arrival raise the rate of women born in Africa. "
                 f"{archived}"),
    }}
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "SWE.csv", index=False, lineterminator="\n")
    (OUT / "SWE.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110),
                                  encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
