"""HBSC: share of 15-year-olds who have had sexual intercourse, every wave with published figures.

2013/14, 2017/18, 2021/22: data.csv behind the HBSC data browser.
1997/98-2009/10: numbers printed as data labels on the bars in the WHO international reports,
transcribed below (girls, boys) from the opened PDF pages.

Inputs: SURVEYS/data/hbsc/browser_data.csv. Output: research/data/survey_hbsc_ever_had_sex.csv
"""
import pathlib

import pandas as pd
from common.paths import data_dir

ROOT = pathlib.Path(__file__).resolve().parents[2]
BROWSER = "https://data-browser.hbsc.org/wp-content/uploads/csvs/data.csv"
DENOM = "all 15-year-olds (school survey)"

# wave: (url, locator, {country: (girls, boys)})
REPORTS = {
    1998: ("https://iris.who.int/handle/10665/108253", "Fig. 10.1, p.117", {
        "Hungary": (34, 47), "Scotland": (37, 33), "Northern Ireland": (26, 30), "Latvia": (19, 36),
        "Finland": (30, 23), "Israel": (11, 44), "France": (20, 30), "Poland": (13, 30)}),
    2002: ("https://iris.who.int/handle/10665/107560", "Fig. 3.42, p.156", {
        "Greenland": (78.8, 70.8), "England": (40.4, 35.7), "Ukraine": (24.0, 47.2), "Wales": (40.1, 28.7),
        "Scotland": (34.6, 32.9), "Belgium (French)": (23.2, 34.4), "Finland": (33.1, 23.0), "Sweden": (30.9, 25.3),
        "Germany": (33.5, 22.5), "Russian Federation": (16.4, 40.9), "Slovenia": (21.6, 30.8),
        "Belgium (Flemish)": (23.7, 26.3), "Portugal": (20.3, 30.2), "Canada": (24.0, 24.7), "Italy": (20.5, 27.2),
        "Netherlands": (21.6, 24.2), "Switzerland": (20.6, 25.1), "France": (18.3, 26.1), "Greece": (9.6, 33.6),
        "Austria": (19.1, 22.1), "Israel": (9.7, 32.4), "Hungary": (16.4, 25.5), "North Macedonia": (3.6, 37.4),
        "Lithuania": (10.8, 26.4), "Czechia": (17.2, 19.4), "Estonia": (15.8, 20.1), "Latvia": (14.1, 21.8),
        "Spain": (14.8, 18.0), "Croatia": (9.7, 23.2), "Poland": (9.2, 20.9), "HBSC average": (20.2, 28.1)}),
    2006: ("https://iris.who.int/handle/10665/326503", "p.144 chart", {
        "Greenland": (66, 55), "Bulgaria": (31, 47), "Denmark": (40, 37), "Wales": (41, 30),
        "Russian Federation": (24, 44), "Iceland": (36, 29), "Scotland": (34, 30), "Luxembourg": (28, 32),
        "Greece": (18, 46), "Ukraine": (18, 40), "England": (31, 26), "Sweden": (32, 25), "Austria": (26, 31),
        "France": (23, 33), "Finland": (30, 25), "Netherlands": (27, 25), "Estonia": (23, 26), "Romania": (12, 46),
        "Italy": (22, 27), "Canada": (24, 23), "Germany": (24, 23), "Portugal": (21, 27), "Slovenia": (17, 30),
        "Belgium (Flemish)": (24, 22), "Hungary": (21, 25), "Croatia": (17, 29), "Spain": (21, 23),
        "Switzerland": (18, 23), "Latvia": (19, 22), "North Macedonia": (5, 34), "Lithuania": (12, 25),
        "Czechia": (18, 17), "Israel": (8, 23), "Slovakia": (11, 13), "HBSC average": (24, 30)}),
    2010: ("https://iris.who.int/handle/10665/326406", "p.174 chart", {
        "Greenland": (71, 46), "Denmark": (38, 38), "Wales": (39, 29), "Romania": (17, 48), "Austria": (28, 36),
        "Sweden": (32, 31), "Scotland": (35, 27), "Luxembourg": (24, 37), "Hungary": (24, 37), "England": (32, 26),
        "Iceland": (30, 28), "Ukraine": (17, 40), "Greece": (18, 39), "Norway": (30, 26), "Slovenia": (24, 31),
        "France": (23, 32), "Russian Federation": (18, 37), "Belgium (Flemish)": (28, 25), "Canada": (25, 26),
        "Italy": (22, 26), "Czechia": (26, 22), "Armenia": (2, 45), "Latvia": (18, 27), "Finland": (24, 20),
        "Portugal": (18, 27), "Germany": (24, 20), "Estonia": (23, 21), "Ireland": (17, 27), "Spain": (20, 23),
        "Netherlands": (22, 19), "Switzerland": (16, 23), "Croatia": (13, 26), "Lithuania": (12, 26),
        "North Macedonia": (3, 31), "Poland": (13, 19), "Slovakia": (10, 15), "HBSC average": (23, 29)}),
}
# Coverage stated in the reports.
DENOMS = {
    (1998, "France"): "15-year-olds in some regions only", (1998, "Israel"): "15-year-olds, Jewish secular population",
    (2002, "Israel"): "15-year-olds excluding religious schools", (2002, "Germany"): "15-year-olds in Saxony and Berlin",
    (2014, "Belgium (French)"): "subset of 15-year-olds asked the question",
}

rows = []


def add(country, year, sex, value, url, loc):
    rows.append(dict(survey="HBSC", country=country, year=year, sex=sex, age_low=15, age_high=15,
                     measure="ever_had_sex", denominator=DENOMS.get((year, country), DENOM), value=value,
                     unit="percent", n="", weighted="", source_url=url, locator=loc))


for year, (url, loc, d) in REPORTS.items():
    for c, (g, b) in d.items():
        add(c, year, "female", g, url, loc)
        add(c, year, "male", b, url, loc)

b = pd.read_csv(data_dir("SURVEYS") / "hbsc" / "browser_data.csv", encoding="utf-8-sig")
b = b[b.HBSC_id == "d_sex"]
for r in b.itertuples():
    c = "HBSC average" if r.Country.startswith("HBSC AVERAGE (GENDER)") else r.Country
    if c.startswith("HBSC AVERAGE (TOTAL)"):
        continue
    for sex, v in (("female", r.Girl), ("male", r.Boy), ("both", r.Age_group_total)):
        if pd.notna(v):
            add(c, int(r.Survey_year), sex, v, BROWSER, "HBSC_id=d_sex")

out = pd.DataFrame(rows).sort_values(["country", "year", "sex"])
out.to_csv(ROOT / "research/data/survey_hbsc_ever_had_sex.csv", index=False, encoding="utf-8")
print(len(out), out.groupby("year").country.nunique())
