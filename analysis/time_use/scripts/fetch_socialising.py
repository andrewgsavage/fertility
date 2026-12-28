"""Download the published socialising series by age and tidy them into outputs/socialising.csv.

Statistics Canada (The Daily, 17 June 2025, chart 4), Statistics Norway 14320, CBS 85541NED, Statistics
Sweden LE01012021SR02, BLS American Time Use Survey (API), Eurostat hlth_ds020 (2006) and ilc_scp09
(2015, 2022), and Eurostat demo_frate for births per woman at 20-29 (outputs/friends_vs_births.csv).
"""

import re

import pandas as pd
import requests

from common.paths import outputs_dir

OUT = outputs_dir("time_use")
UA = {"User-Agent": "Mozilla/5.0"}
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
BLS = {"TUU10101AA01041509": ("15–24", "socialising"), "TUU10101AA01034786": ("25–34", "socialising"),
       "TUU10101AA01034792": ("35–44", "socialising"), "TUU10101AA01066908": ("15–19", "alone"),
       "TUU10101AA01066860": ("20–24", "alone"), "TUU10101AA01066888": ("25–34", "alone"),
       "TUU10101AA01021211": ("15–24", "gaming"), "TUU10101AA01005928": ("25–34", "gaming")}


def canada():
    text = requests.get("https://www150.statcan.gc.ca/n1/daily-quotidien/250617/cg-d004-eng.htm", headers=UA, timeout=60).text
    years = [int(y) for y in re.findall(r"\d{4}", re.search(r"refpers = \[(.*?)\]", text).group(1))]
    for i, age in enumerate(["15–24", "25–64", "65+"], 1):
        vals = re.search(rf"var d{i} = \[(.*?)\]", text).group(1).replace('"', "").split(",")
        for y, v in zip(years, vals, strict=True):
            yield "Canada", "saw_friends", age, y, float(v)


def norway():
    q = {"query": [{"code": c, "selection": {"filter": "item", "values": v}} for c, v in {
        "Aktivitet": ["5.03"], "Kjonn": ["0"], "Alder": ["16-24", "25-44"],
        "ContentsCode": ["Tidsbruk", "AndelAktivitet"]}.items()], "response": {"format": "json-stat2"}}
    d = requests.post("https://data.ssb.no/api/v0/en/table/14320", json=q, timeout=60).json()
    for (key, v) in jsonstat(d):
        if key["ContentsCode"] == "Tidsbruk":  # hours.minutes
            yield "Norway", "socialising", key["Alder"].replace("-", "–"), int(key["Tid"]), round(int(v) * 60 + (v % 1) * 100)
        else:
            yield "Norway", "socialised", key["Alder"].replace("-", "–"), int(key["Tid"]), v


def netherlands():
    r = requests.get("https://opendata.cbs.nl/ODataApi/odata/85541NED/TypedDataSet", params={
        "$filter": "Marges eq 'MW00000' and (Kenmerken eq '53050  ' or Kenmerken eq '53500  ')",
        "$select": "Kenmerken,Perioden,Dagelijks_6", "$format": "json"}, timeout=60).json()["value"]
    for x in r:
        yield "Netherlands", "daily_contact", {"53050": "15–24", "53500": "25–34"}[x["Kenmerken"].strip()], int(x["Perioden"][:4]), x["Dagelijks_6"]


def sweden():
    q = {"query": [{"code": c, "selection": {"filter": "item", "values": v}} for c, v in {
        "Indikator": ["R960"], "Redovisningsgrupp": ["16-24", "25-34"], "Kon": ["00"],
        "ContentsCode": ["000007NJ"]}.items()], "response": {"format": "json"}}
    d = requests.post("https://api.scb.se/OV0104/v1/doris/en/ssd/LE/LE0101/LE0101R/LE01012021SR02", json=q, timeout=60)
    for x in d.json()["data"]:
        _, age, _, period = x["key"]
        if x["values"][0] not in ("..", "."):
            yield "Sweden", "weekly_friends", age.replace("-", "–"), int(period[-4:]), float(x["values"][0])


def united_states():
    for start, end in ((2003, 2012), (2013, 2022), (2023, 2025)):
        d = requests.post("https://api.bls.gov/publicAPI/v2/timeseries/data/", timeout=60, json={
            "seriesid": list(BLS), "startyear": str(start), "endyear": str(end)}).json()
        assert d["status"] == "REQUEST_SUCCEEDED", d["message"]
        for s in d["Results"]["series"]:
            age, measure = BLS[s["seriesID"]]
            for r in s["data"]:
                if r["value"] != "-":
                    yield "United States", measure, age, int(r["year"]), round(float(r["value"]) * 60, 1)


def jsonstat(d):
    """(category codes by dimension, value) for each filled cell of a JSON-stat 2 dataset."""
    ids, sizes = d["id"], d["size"]
    cats = [sorted(d["dimension"][i]["category"]["index"], key=d["dimension"][i]["category"]["index"].get) for i in ids]
    values = d["value"].items() if isinstance(d["value"], dict) else enumerate(d["value"])
    for n, v in values:
        if v is None:
            continue
        n, key = int(n), {}
        for i, s, c in zip(ids[::-1], sizes[::-1], cats[::-1]):
            key[i] = c[n % s]
            n //= s
        yield key, v


def eurostat(dataset, **params):
    d = requests.get(EUROSTAT + dataset, params={"format": "JSON", "lang": "en", **params}, timeout=60)
    d.raise_for_status()
    d = d.json()
    names = d["dimension"]["geo"]["category"]["label"]
    for key, v in jsonstat(d):
        yield names[key["geo"]], key, v


def europe():
    for code, age in (("Y16-24", "16–24"), ("Y25-34", "25–34")):
        for name, _, v in eurostat("hlth_ds020", sex="T", lev_limit="NONE", ind_type="FRD", frequenc="DAY", age=code):
            yield name, "daily_friends", age, 2006, v
        for name, key, v in eurostat("ilc_scp09", sex="T", isced11="TOTAL", pers_cat="FRD", frequenc="DAY", age=code):
            yield name, "daily_friends", age, int(key["time"]), v


def births_20_29():
    rows = [(name, int(key["time"]), v) for name, key, v in eurostat(
        "demo_frate", age=[f"Y{a}" for a in range(20, 30)], time=[2006, 2015, 2022])]
    d = pd.DataFrame(rows, columns=["country", "year", "rate"])
    g = d.groupby(["country", "year"]).rate.agg(["sum", "count"])
    return g[g["count"] == 10]["sum"].unstack()


def main():
    rows = [r for f in (canada, norway, netherlands, sweden, united_states, europe) for r in f()]
    d = pd.DataFrame(rows, columns=["country", "measure", "age", "year", "value"])
    d = d[~d.country.str.contains("European Union|Euro area")].replace({"Türkiye": "Turkey"})
    d.sort_values(["measure", "country", "age", "year"]).to_csv(OUT / "socialising.csv", index=False)
    f = d[d.measure == "daily_friends"].pivot_table(index="country", columns=["age", "year"], values="value")
    b = births_20_29().rename(index={"Türkiye": "Turkey"})
    f.columns = [f"friends_{a}_{y}" for a, y in f.columns]
    b.columns = [f"births_{y}" for y in b.columns]
    f.join(b).round(3).to_csv(OUT / "friends_vs_births.csv")
    print(d.groupby(["measure", "country"]).year.agg(["min", "max", "count"]).to_string())


if __name__ == "__main__":
    main()
