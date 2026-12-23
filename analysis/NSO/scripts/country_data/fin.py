"""Statistics Finland series for docs/countries/finland.md, from the StatFin PxWeb API.

Downloads tables to data/NSO/country_pages/FIN/ and writes outputs/countries/FIN.{csv,yaml} for country_nso.py.
"""

import itertools
import json
import time
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "FIN"
OUT = outputs_dir("NSO") / "countries"
API = "https://pxdata.stat.fi/PXWeb/api/v1/en/StatFin"
FIVE = [(15, "15–19"), (20, "20–24"), (25, "25–29"), (30, "30–34"), (35, "35–39"), (40, "40–44")]
ORDERS = ["First births", "Second births", "Third and later births"]


def table(subject, tid, **select):
    """A StatFin table, with the given codes for each variable (["*"] for all). Variables not named come as their total if they have one,
    else with every code."""
    path = RAW / f"{tid}.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        query = [{"code": code, "selection": {"filter": "all" if values == ["*"] else "item", "values": values}}
                 for code, values in select.items()]
        body = {"query": query, "response": {"format": "json-stat2"}}
        req = urllib.request.Request(f"{API}/{subject}/{tid}.px", json.dumps(body).encode(), {"Content-Type": "application/json"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        time.sleep(1)
    data = json.loads(path.read_text(encoding="utf-8"))
    codes = []
    for dim in data["id"]:
        index = data["dimension"][dim]["category"]["index"]
        codes.append(sorted(index, key=index.get) if isinstance(index, dict) else index)
    df = pd.DataFrame(list(itertools.product(*codes)), columns=data["id"])
    df["value"] = pd.to_numeric(pd.Series(data["value"]), errors="coerce")
    df = df.rename(columns={"timeperiod_y": "year", "Vuosi": "year"})
    df["year"] = df["year"].astype(int)
    return df


def years(first, last=2025):
    return [str(y) for y in range(first, last + 1)]


def rows(indicator, group, series):
    return [(indicator, group, int(y), float(v)) for y, v in series.dropna().items()]


def main():
    out = []
    tfr = table("synt", "12dt", timeperiod_y=years(1960)).set_index("year")["value"]
    out += rows("tfr", "", tfr)
    fert = table("synt", "12ds", ikaryhma_10_20180101=["*"]).pivot(index="year", columns="ikaryhma_10_20180101", values="value")
    for a, label in FIVE:
        out += rows("asfr", label, fert[f"{a}-{a + 4}"])
    out += rows("mab1", "", table("synt", "14lg", contentscode=["aidin_ika_1_kerta_ka"]).set_index("year")["value"])

    # Birth rates by order: births by single year of age and order over mean population.
    births = table("synt", "12dm", **{"Äidin ikä": ["*"], "Lapsen järjestysluku": ["*"]})
    births["age"] = pd.to_numeric(births["Äidin ikä"], errors="coerce")
    births = births[births["age"].between(15, 49) & (births["Lapsen järjestysluku"] != "SSS")]
    births["group"] = births["Lapsen järjestysluku"].map({"1": ORDERS[0], "2": ORDERS[1]}).fillna(ORDERS[2])
    women = table("vaerak", "11s1", alue_23_20260101=["SSS"], timeperiod_y=years(1990), sukupuoli_9_20180101=["2"],
                  ikaryhma_10_20180101=[f"{a:03d}" for a in range(15, 50)])
    women["age"] = women["ikaryhma_10_20180101"].astype(int)
    women = women.pivot(index="age", columns="year", values="value")
    for g in ORDERS:
        by_age = births[births["group"] == g].groupby(["age", "year"])["value"].sum().unstack("year")
        by_age.index = by_age.index.astype(int)
        out += rows("births_order", g, (by_age / women).sum())

    marriage = table("ssaaty", "121u", sukupuoli_9_20180101=["2"], ikaryhma_10_20180101=["*"], contentscode=["vm21_jno1_alttius"])
    marriage = marriage.pivot(index="year", columns="ikaryhma_10_20180101", values="value")
    for a, label in FIVE[1:5]:
        out += rows("marriages", label, marriage[f"{a}-{a + 4}"])

    outside = table("synt", "12dk", contentscode=["aitieiavio_p"], timeperiod_y=years(1970))
    out += rows("outside_marriage", "", outside.set_index("year")["value"])

    education = table("synt", "13gl", sukupuoli_9_20180101=["2"], koulutusaste_17_20180101=["*"]).pivot(index="year", columns="koulutusaste_17_20180101", values="value")
    for code, g in [("9", "Basic"), ("3_4", "Upper secondary"), ("5_6", "Short-cycle tertiary or bachelor's"),
                    ("7_8", "Master's or higher")]:
        out += rows("tfr_education", g, education[code])

    origin = table("synt", "13zb", sukupuoli_9_20180101=["2"], syntypera_101_20180101=["*"]).pivot(index="year", columns="syntypera_101_20180101", values="value")
    for code, g in [("1", "Finnish background"), ("2", "Foreign background")]:
        out += rows("tfr_origin", g, origin[code])

    df = pd.DataFrame(out, columns=["indicator", "group", "year", "value"])
    df["value"] = df["value"].round(3)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "FIN.csv", index=False)
    span = {k: f"{d['year'].min()}–{d['year'].max()}" for k, d in df.groupby("indicator")}

    def link(subject, tid):
        return f"Statistics Finland [{tid}](https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__{subject}/{tid}.px/)"

    meta = {"office": "Statistics Finland", "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Births per woman", decimals=2, zero=False,
                    note=f"{link('synt', '12dt')}, {span['tfr']}; the table starts in 1776. 1961–1963 are 0.02–0.07 below the "
                         "[Human Fertility Database](https://www.humanfertility.org/); other years agree within 0.02."),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age", note=f"{link('synt', '12ds')}, {span['asfr']}."),
        "mab1": dict(tab="Age at first birth", title="Mean age of women at first birth", unit="Years", decimals=1, zero=False,
                     note=f"{link('synt', '14lg')}, {span['mab1']}. Biological mothers."),
        "births_order": dict(tab="Births by order", title="Total fertility rate by birth order", unit="Births per woman",
                             decimals=2, color="order",
                             note=f"{link('synt', '12dm')}, births by mother's age and birth order, {span['births_order']}, over "
                                  "mean population of women by single year of age "
                                  "([11s1](https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__vaerak/11s1.px/)). "
                                  "Ages 15–49. The three lines add up to the total fertility rate."),
        "marriages": dict(tab="First marriages", title="First marriages per 1,000 never-married women by age",
                          unit="Per 1,000 never-married women", decimals=1, color="age",
                          note=f"{link('ssaaty', '121u')}, {span['marriages']}. Opposite-sex marriages only. Statistics Finland "
                               "changed its concept of marriage in 2017."),
        "outside_marriage": dict(tab="Births outside marriage", title="Births outside marriage", unit="% of births", decimals=1,
                                 note=f"{link('synt', '12dk')}, {span['outside_marriage']}. Includes births to cohabiting parents."),
        "tfr_education": dict(tab="Fertility by education", title="Total fertility rate by level of education",
                              unit="Births per woman", decimals=2, zero=False,
                              note=f"{link('synt', '13gl')}, {span['tfr_education']}. Women born in Finland. Women still studying "
                                   "count at the highest level they have completed."),
        "tfr_origin": dict(tab="Fertility by origin", title="Total fertility rate by origin", unit="Births per woman",
                           decimals=2, zero=False,
                           note=f"{link('synt', '13zb')}, {span['tfr_origin']}. Foreign background means that both parents, or the "
                                "only known parent, were born abroad."),
    }}
    (OUT / "FIN.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


if __name__ == "__main__":
    main()
