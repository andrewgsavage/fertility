"""Statistics Iceland series for docs/countries/iceland.md, from its PxWeb API.

Downloads tables to data/NSO/country_pages/ISL/ and writes outputs/countries/ISL.{csv,yaml} for country_nso.py.
"""

import itertools
import json
import time
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "ISL"
OUT = outputs_dir("NSO") / "countries"
ROOT = "Ibuar"
BIRTHS = f"{ROOT}/Faeddirdanir/faeddir/faedingar"
MARRIAGES = f"{ROOT}/fjolsk/giftingarogskilnadir/giftingarogskilnadir"
FAMILY = f"{ROOT}/fjolsk/Fjolskyldan"
API = "https://px.hagstofa.is/pxen/api/v1/en"
FIVE = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
ORDERS = ["First births", "Second births", "Third and later births"]


def table(folder, tid, **select):
    """A Statistics Iceland table; every code of each variable unless selected. Columns: the variables' codes, year, value."""
    path = RAW / f"{tid}.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        url = f"{API}/{folder}/{tid}.px"
        variables = [v["code"] for v in json.load(urllib.request.urlopen(url, timeout=60))["variables"]]
        query = [{"code": c, "selection": {"filter": "item", "values": select[c]} if c in select
                  else {"filter": "all", "values": ["*"]}} for c in variables]
        body = {"query": query, "response": {"format": "json-stat2"}}
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        time.sleep(1)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    codes = []
    for dim in data["id"]:
        index = data["dimension"][dim]["category"]["index"]
        codes.append(sorted(index, key=index.get) if isinstance(index, dict) else index)
    df = pd.DataFrame(list(itertools.product(*codes)), columns=data["id"])
    df["value"] = pd.to_numeric(pd.Series(data["value"]), errors="coerce")
    df = df.rename(columns={"Ár": "year", "Year": "year"})
    df["year"] = pd.to_numeric(df["year"], errors="coerce")  # five-year averages of early years drop out
    return df.dropna(subset=["year"]).astype({"year": int})


def rows(indicator, group, series):
    return [(indicator, group, int(y), float(v)) for y, v in series.dropna().items()]


def main():
    out = []
    tfr = table(BIRTHS, "MAN05202").query("Eining == '0'").set_index("year")["value"]
    out += rows("tfr", "", tfr[tfr.index >= 1960] / (1000 if tfr.max() > 100 else 1))
    fert = table(BIRTHS, "MAN05201").pivot(index="year", columns="Aldur", values="value")
    fert = fert[fert.index >= 1960]
    for i, label in enumerate(FIVE, 1):
        out += rows("asfr", label, fert[str(i)])
    ages = table(BIRTHS, "MAN05103")
    first = ages[(ages["Aldur foreldra"] == "0") & (ages["Börn"] == "1") & (ages["Eining"] == "0")]
    out += rows("mab1", "", first.set_index("year")["value"])

    # Births by order aren't published by age, so split the general fertility rate (births per 1,000 women aged 15-44) by order.
    births = table(BIRTHS, "MAN05104").astype({"Fæðingarröð": int})
    status = births[births["Fæðingarröð"] == 0].pivot(index="year", columns="Hjúskaparstaða", values="value")
    known = births[(births["Hjúskaparstaða"] == "0") & births["Fæðingarröð"].between(1, 10)]
    counts = known.groupby(["year", known["Fæðingarröð"].map({1: ORDERS[0], 2: ORDERS[1]}).fillna(ORDERS[2])])["value"].sum().unstack()
    share = counts.div(counts.sum(axis=1), axis=0)
    for g in ORDERS:
        out += rows("births_order", g, (share[g] * fert["0"]).loc[1980:])

    wed = table(MARRIAGES, "MAN06100").query("Division == 'GNUPRT'").set_index("year")["value"]
    out += rows("marriages", "", wed)

    # Women living with a partner: 2, 3, 6 and 8 are unmarried, married, widowed and divorced with a partner in the home.
    # Unknown status (9) is left out of the base: it rises over time, which alone would push the share down.
    pop = table(FAMILY, "MAN08213", Kyn=["2"], Aldur=[str(a) for a in range(20, 40)])
    pop["group"] = pop["Aldur"].astype(int).floordiv(5).mul(5).map(lambda a: f"{a}–{a + 4}")
    people = pop.pivot_table(index=["group", "year"], columns="Hjúskaparstétt", values="value", aggfunc="sum")
    couple = 100 * people[["2", "3", "6", "8"]].sum(axis=1) / (people["0"] - people["9"])
    for g in FIVE[1:5]:
        out += rows("coupled", g, couple[g])

    for code, g in [("1", "Married"), ("3", "Living together, not married"), ("4", "Not living together")]:
        out += rows("parents", g, (100 * status[code] / status["0"]).loc[1980:])

    citizen = table(BIRTHS, "MAN05303").pivot(index="year", columns="Eining", values="value")
    for code, g in [("1", "Icelandic citizens"), ("2", "Foreign citizens")]:
        out += rows("tfr_citizenship", g, citizen[code])

    df = pd.DataFrame(out, columns=["indicator", "group", "year", "value"])
    df["value"] = df["value"].round(3)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "ISL.csv", index=False)
    span = {k: f"{d['year'].min()}–{d['year'].max()}" for k, d in df.groupby("indicator")}

    def link(folder, tid):
        path = "__".join(folder.split("/")[1:])
        return f"Statistics Iceland [{tid}](https://px.hagstofa.is/pxen/pxweb/en/{ROOT}/{ROOT}__{path}/{tid}.px)"

    meta = {"office": "Statistics Iceland", "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Births per woman", decimals=2, zero=False,
                    note=f"{link(BIRTHS, 'MAN05202')}, {span['tfr']}; the table starts in 1853. 2010 and 2011 are 0.04 and "
                         "0.08 below the [Human Fertility Database](https://www.humanfertility.org/), at least partly because "
                         "the published rates for those years imply 2–3% more women aged 15–44 than Statistics Iceland's "
                         f"current mean population ({link(FAMILY, 'MAN08213').removeprefix('Statistics Iceland ')}), so the dip "
                         "in 2011 is overstated. A few years in the 1960s are also 0.02–0.04 below."),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age", note=f"{link(BIRTHS, 'MAN05201')}, {span['asfr']}; the table starts in 1853."),
        "mab1": dict(tab="Age at first birth", title="Mean age of women at first birth", unit="Years", decimals=1, zero=False,
                     note=f"{link(BIRTHS, 'MAN05103')}, {span['mab1']}."),
        "births_order": dict(tab="Births by order", title="Births per 1,000 women aged 15–44 by birth order",
                             unit="Births per 1,000 women aged 15–44", decimals=1, color="order",
                             note=f"{link(BIRTHS, 'MAN05104')}, births by order, {span['births_order']}. Order isn't published by "
                                  "mother's age, so the published rate for all women aged 15–44 "
                                  f"({link(BIRTHS, 'MAN05201').removeprefix('Statistics Iceland ')}) is split by each order's share "
                                  "of births. Unlike the total fertility rate, it also moves with the age mix of women. Births of "
                                  "undisclosed order are left out of the shares."),
        "marriages": dict(tab="Marriages", title="Marriages per 1,000 people", unit="Marriages per 1,000 people", decimals=1,
                          note=f"{link(MARRIAGES, 'MAN06100')}, {span['marriages']}, the last year published. All marriages, "
                               "including remarriages."),
        "coupled": dict(tab="Living with a partner", title="Women living with a partner by age", unit="% of women", decimals=1,
                        color="age",
                        note=f"{link(FAMILY, 'MAN08213')}, mean population, {span['coupled']}. Married women living with their spouse "
                             "and women in a registered consensual union, over women of known marital status. "
                             "Unknown status rose from 7% of women aged 25–29 in 2010 to 16% in 2025, so the later shares cover "
                             "fewer women; counting them in the base would show a larger fall. Couples who live together without "
                             "registering it are counted as single."),
        "parents": dict(tab="Parents' union", title="Births by parents' union", unit="% of births", decimals=1,
                        note=f"{link(BIRTHS, 'MAN05104')}, {span['parents']}."),
        "tfr_citizenship": dict(tab="Fertility by citizenship", title="Total fertility rate by mother's citizenship",
                                unit="Births per woman", decimals=2, zero=False,
                                note=f"{link(BIRTHS, 'MAN05303')}, {span['tfr_citizenship']}."),
    }}
    (OUT / "ISL.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


if __name__ == "__main__":
    main()
