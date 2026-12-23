"""Statistics Denmark series for docs/countries/denmark.md, from the StatBank API.

Downloads whole tables to data/NSO/country_pages/DNK/ and writes outputs/countries/DNK.{csv,yaml}
for country_nso.py.
"""

import json
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "DNK"
OUT = outputs_dir("NSO") / "countries"
FIVE = [(15, "15–19"), (20, "20–24"), (25, "25–29"), (30, "30–34"), (35, "35–39"), (40, "40–44")]


def table(tid, **select):
    """A StatBank table as text columns plus INDHOLD (the value); every value of each variable unless selected."""
    path = RAW / f"{tid}.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        info = json.load(urllib.request.urlopen(f"https://api.statbank.dk/v1/tableinfo/{tid}?lang=en", timeout=60))
        body = {"table": tid, "format": "CSV", "lang": "en", "valuePresentation": "Code",
                "variables": [{"code": v["id"], "values": select.get(v["id"], ["*"])} for v in info["variables"]]}
        req = urllib.request.Request("https://api.statbank.dk/v1/data", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    df = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig")
    df["TID"] = df["TID"].astype(int)
    df["INDHOLD"] = pd.to_numeric(df["INDHOLD"], errors="coerce")  # ".." is not available
    return df


def rows(indicator, group, series):
    return [(indicator, group, int(y), float(v)) for y, v in series.dropna().items()]


def main():
    out = []
    fert = table("FOD33").pivot(index="TID", columns="ALDER", values="INDHOLD")
    out += rows("tfr", "", fert["TOT1"] / 1000)
    for a, label in FIVE:
        out += rows("asfr", label, fert[[str(x) for x in range(a, a + 5)]].mean(axis=1))

    ages = table("FOD11").pivot(index="TID", columns="ALDER", values="INDHOLD")
    first = ages["610"]
    out += rows("mab1", "", first[first > 0])

    # Birth rates by order: births by age and order over women of that age, mean of the two 1 January counts.
    women = table("BEFOLK1", KØN=["2"], CIVILSTAND=["TOT"])
    women = women[women["ALDER"].str.isdigit()].astype({"ALDER": int}).pivot(index="ALDER", columns="TID", values="INDHOLD")
    mean_women = (women + women.shift(-1, axis=1)) / 2
    births = table("FODPM").astype({"MODERSALDER": int})
    births = births[births["MODERSALDER"].between(15, 49)]
    known = births[births["LFNR"] != "99"]
    total = births.groupby(["MODERSALDER", "TID"])["INDHOLD"].sum()
    scale = total / known.groupby(["MODERSALDER", "TID"])["INDHOLD"].sum()  # spreads unknown order
    group = known["LFNR"].map({"1": "First births", "2": "Second births"}).fillna("Third and later births")
    counts = known.groupby([group, "MODERSALDER", "TID"])["INDHOLD"].sum()
    for g in ["First births", "Second births", "Third and later births"]:
        by_age = (counts[g] * scale).fillna(0).unstack("TID")
        out += rows("births_order", g, (by_age / mean_women.loc[15:49, by_age.columns]).sum())

    marriages = table("VIE7").query("TYPE == 'VIRP'").set_index("TID")["INDHOLD"]
    people = table("BEFOLK2", KØN=["TOT"], ALDER=["TOT"]).set_index("TID")["INDHOLD"]
    out += rows("marriages", "", 1000 * marriages / ((people + people.shift(-1)) / 2))

    wed = table("VIE1").pivot(index="TID", columns="ALDER", values="INDHOLD")
    for code, g in [("614", "Women"), ("613", "Men")]:
        out += rows("mean_age_marriage", g, wed.loc[1960:, code])

    childless = table("BARNLOS")
    for age in (30, 35, 40, 50):
        d = childless[(childless["KØN"] == "1") & (childless["ALDER"] == str(age))].set_index("TID")["INDHOLD"]
        out += rows("childless_men", f"Aged {age}", d[d > 0] / 10)

    origin = table("FERT1").pivot(index="TID", columns="HERKOMST", values="INDHOLD")
    for code, g in [("DKK", "Danish origin"), ("IKV", "Immigrants, Western countries"),
                    ("IKIV", "Immigrants, non-Western countries")]:
        out += rows("tfr_origin", g, origin[code] / 1000)

    df = pd.DataFrame(out, columns=["indicator", "group", "year", "value"])
    df["value"] = df["value"].round(3)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "DNK.csv", index=False)
    span = {k: f"{d['year'].min()}–{d['year'].max()}" for k, d in df.groupby("indicator")}

    def link(tid):
        return f"Statistics Denmark [{tid}](https://www.statbank.dk/{tid})"

    meta = {"office": "Statistics Denmark", "indicators": {
        "tfr": dict(tab="Total fertility rate", title="Total fertility rate", unit="Births per woman", decimals=2, zero=False,
                    note=f"{link('FOD33')}, {span['tfr']}, women aged 15–49."),
        "asfr": dict(tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
                     decimals=1, color="age",
                     note=f"{link('FOD33')}, {span['asfr']}. Each group is the mean of the five published single-year rates."),
        "mab1": dict(tab="Age at first birth", title="Mean age of women at first birth", unit="Years", decimals=1, zero=False,
                     note=f"{link('FOD11')}, {span['mab1']}."),
        "births_order": dict(tab="Births by order", title="Total fertility rate by birth order", unit="Births per woman",
                             decimals=2, color="order",
                             note=f"{link('FODPM')}, births by mother's age and birth order, {span['births_order']}, the only "
                                  "years published, over women by single year of age, mean of 1 January counts "
                                  "([BEFOLK1](https://www.statbank.dk/BEFOLK1)). Ages 15–49. Births of unknown order are "
                                  "spread in proportion within age. The three lines add up to the total fertility rate."),
        "marriages": dict(tab="Marriages", title="Marriages per 1,000 people", unit="Marriages per 1,000 people", decimals=1,
                          note=f"{link('VIE7')}, {span['marriages']}, over mean population "
                               "([BEFOLK2](https://www.statbank.dk/BEFOLK2)). All marriages, including remarriages, same-sex "
                               "marriages and earlier registered partnerships."),
        "mean_age_marriage": dict(tab="Age at first marriage", title="Mean age at first marriage", unit="Years", decimals=1,
                                  zero=False, color="sex", note=f"{link('VIE1')}, {span['mean_age_marriage']}; the table starts in 1901."),
        "childless_men": dict(tab="Childless men", title="Men with no children by age", unit="% of men", decimals=1,
                              note=f"{link('BARNLOS')}, 1 January, {span['childless_men']}. Men born in Denmark only."),
        "tfr_origin": dict(tab="Fertility by origin", title="Total fertility rate by origin", unit="Births per woman",
                           decimals=2, zero=False,
                           note=f"{link('FERT1')}, {span['tfr_origin']}. Statistics Denmark's own grouping of countries. "
                                "Descendants of immigrants are not shown."),
    }}
    (OUT / "DNK.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


if __name__ == "__main__":
    main()
