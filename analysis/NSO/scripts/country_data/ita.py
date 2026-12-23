"""Italy: Istat's fertility, birth and marriage indicators, for docs/countries/italy.md.

Downloads IstatData SDMX tables to data/NSO/country_pages/ITA/ (skipping files already there) and
writes outputs/countries/ITA.csv and ITA.yaml. Draw the charts with country_nso.py ITA.
The API allows about 5 queries a minute and can cut a large answer short while still returning 200.
"""

import time
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "ITA"
OUT = outputs_dir("NSO") / "countries"
API = "https://esploradati.istat.it/SDMXWS/rest/data/IT1,{}"
FILES = {
    "fertility_by_order": "25_944,1.0/A.IT.TOTFERR+MAVACH.TOTAL...",
    "fertility_indicators": "25_326,1.0/A.IT...",
    "marriage_indicators": "24_84,1.0/A.IT...",
    "births_by_marriage": "25_74_DF_DCIS_NATI2_6,1.0/A.IT.LBIRTH...........",
}
ORDERS = {"FIR": "First births", "SEC": "Second births", "THI": "Third and later births"}
AGES = [(15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44)]


def load(name):
    path = RAW / f"{name}.csv"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(API.format(FILES[name]),
                                         headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
        with urllib.request.urlopen(request, timeout=300) as r:
            path.write_bytes(r.read())
        time.sleep(13)
    df = pd.read_csv(path, low_memory=False)
    if df["TIME_PERIOD"].isna().any():
        raise SystemExit(f"{path} is cut short: delete it and download again")
    return df


def link(flow):
    return API.format(FILES[flow])


def main():
    rows = []

    def add(key, group, years, values):
        rows.extend((key, group, int(y), round(float(v), 3)) for y, v in zip(years, values))

    order = load("fertility_by_order")
    period = order[order["YEAR_BIRTH_MOTHER"] == "ALL"].sort_values("YEAR_EVENT")

    def by_order(kind, code):
        return period[(period["DATA_TYPE"] == kind) & (period["BIRTH_ORDER"] == code)]

    d = by_order("TOTFERR", "ALL")
    add("tfr", "", d["YEAR_EVENT"], d["OBS_VALUE"])

    ind = load("fertility_indicators")
    rates = ind[(ind["DATA_TYPE"] == "ASFR") & (ind["CITIZENSHIP"] == "TOTAL") & ind["MOTHER_AGE"].str.match(r"Y\d+$")]
    rates = rates.assign(age=rates["MOTHER_AGE"].str[1:].astype(int))
    for lo, hi in AGES:
        d = rates[rates["age"].between(lo, hi)].groupby("TIME_PERIOD")["OBS_VALUE"].agg(["mean", "size"])
        assert (d["size"] == 5).all()
        add("asfr", f"{lo}–{hi}", d.index, d["mean"])

    d = by_order("MAVACH", "FIR")
    add("mab1", "", d["YEAR_EVENT"], d["OBS_VALUE"])
    for code, group in ORDERS.items():
        d = by_order("TOTFERR", code)
        add("births_order", group, d["YEAR_EVENT"], d["OBS_VALUE"])

    marriage = load("marriage_indicators")
    for code, group in (("FMRBRALL_FROM2017", "Women"), ("FMRBRGRALL_FROM2017", "Men")):
        d = marriage[marriage["DATA_TYPE"] == code].sort_values("TIME_PERIOD")
        add("marriages", group, d["TIME_PERIOD"], d["OBS_VALUE"] / 1000)

    births = load("births_by_marriage").pivot(index="TIME_PERIOD", columns="LIVE_BIRTHS_WITHIN_MARRIGE",
                                              values="OBS_VALUE")
    add("outside_marriage", "", births.index, 100 * (1 - births["BPM"] / births["ALL"]))

    for code, group in (("ITL", "Italian mothers"), ("FRG", "Foreign mothers")):
        d = ind[(ind["DATA_TYPE"] == "TOTFERR") & (ind["CITIZENSHIP"] == code)].sort_values("TIME_PERIOD")
        add("tfr_nationality", group, d["TIME_PERIOD"], d["OBS_VALUE"])

    # First births per woman by birth cohort, once the cohort has reached 45.
    d = order[(order["YEAR_EVENT"] == "ALL") & (order["DATA_TYPE"] == "TOTFERR") & (order["BIRTH_ORDER"] == "FIR")]
    d = d.assign(at45=d["YEAR_BIRTH_MOTHER"].astype(int) + 45).sort_values("at45")
    d = d[d["at45"] <= period["YEAR_EVENT"].astype(int).max()]
    add("childless", "", d["at45"], 100 * (1 - d["OBS_VALUE"]))

    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "ITA.csv", index=False, encoding="utf-8", lineterminator="\n")

    def note(key, title, flow, text):
        years = df.loc[df["indicator"] == key, "year"]
        return f"IstatData, [{title}]({link(flow)}), {years.min()}–{years.max()}. {text}"

    by_birth_order = ("Fertility tables by birth order", "fertility_by_order")
    fertility = ("Fertility indicators", "fertility_indicators")
    meta = {"office": "Istat", "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Births per woman",
                    decimals=2, zero=False,
                    note=note("tfr", *by_birth_order, "Within 0.01 of the Human Fertility Database from 1981 to 2023, and up to 0.04 below it before.")),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age",
                     note=note("asfr", *fertility,
                               "All citizenships. Each group is the unweighted mean of Istat's five single-year rates.")),
        "mab1": dict(tab="Age at first birth", title="Mean age at first birth", unit="Years", decimals=1, zero=False,
                     note=note("mab1", *by_birth_order,
                               "Rises about half a year in each of 2002 and 2003, when the ages for third births drop by two "
                               "years, which suggests a change in how birth order was recorded.")),
        "births_order": dict(tab="Births by order", title="Total fertility rate by birth order",
                             unit="Births per woman", decimals=2, color="order",
                             note=note("births_order", *by_birth_order,
                                       "Rates are published to two decimals. They are per woman of any parity.")),
        "marriages": dict(tab="First marriages", title="First marriages per person (total first marriage rate)",
                          unit="First marriages per person", decimals=2, color="sex",
                          note=note("marriages", "Marriages - Indicators", "marriage_indicators",
                                    "First marriage rate at all ages, divided by 1,000: the sum of first-marriage rates "
                                    "by age in the year. It falls while marriage is being postponed.")),
        "outside_marriage": dict(tab="Births outside marriage", title="Births outside marriage", unit="% of births",
                                 decimals=1,
                                 note=note("outside_marriage", "Live births inside and out of wedlock", "births_by_marriage",
                                           "All births except those with both parents married, so it includes births "
                                           "where one parent is married to someone else, and is higher than Eurostat's "
                                           "share of births to unmarried mothers. Includes parents living together.")),
        "tfr_nationality": dict(tab="By citizenship", title="Total fertility rate by citizenship of mother",
                                unit="Births per woman", decimals=2, zero=False,
                                note=note("tfr_nationality", *fertility,
                                          "Citizenship, not country of birth, so naturalised mothers count as Italian.")),
        "childless": dict(tab="Childlessness", title="Women with no children, by year they turned 45", unit="% of women",
                          decimals=0,
                          note=note("childless", *by_birth_order,
                                    "Women born 1933 to 1980: 100% minus first births per woman, summed by Istat over "
                                    "each birth cohort's life. Published to two decimals, so whole percentages. "
                                    "Not adjusted for migration.")),
    }}
    text = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000)
    (OUT / "ITA.yaml").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
