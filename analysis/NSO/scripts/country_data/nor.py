"""Norway: Statistics Norway StatBank tables for docs/countries/norway.md."""

import json
import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "NOR"
OUT = outputs_dir("NSO") / "countries"
API = "https://data.ssb.no/api/v0/en/table/"
WHOLE = {"Region": ["0"]}
AGES = ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44"]


def table(number, **select):
    """A StatBank table as a data frame of codes and values, all years, cached as JSON-stat 2."""
    path = RAW / f"{number}.json"
    if not path.exists():
        query = [{"code": k, "selection": {"filter": "item", "values": v}} for k, v in select.items()]
        body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode()
        request = urllib.request.Request(API + number, body, {"Content-Type": "application/json"})
        content = urllib.request.urlopen(request, timeout=60).read()
        RAW.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    cube = json.loads(path.read_text(encoding="utf-8"))
    codes = []
    for dim in cube["id"]:
        index = cube["dimension"][dim]["category"]["index"]
        codes.append(sorted(index, key=index.get) if isinstance(index, dict) else index)
    df = pd.MultiIndex.from_product(codes, names=cube["id"]).to_frame(index=False)
    df["value"] = pd.to_numeric(pd.Series(cube["value"]))
    df["year"] = df["Tid"].astype(int)
    return df


def link(number, title):
    return f"Statistics Norway [table {number}, {title}](https://www.ssb.no/en/statbank/table/{number})"


def main():
    rows = []

    def add(indicator, df, group=None):
        for r in df.dropna(subset="value").itertuples():
            rows.append((indicator, getattr(r, group) if group else "", r.year, round(r.value, 3)))

    add("tfr", table("04232", **WHOLE))

    asfr = table("08555", Alder=AGES)
    asfr["g"] = asfr["Alder"].str.replace("-", "–")
    add("asfr", asfr, "g")

    add("mab1", table("07872", ContentsCode=["MorsAlder"]))

    order = table("05523", BarnNr=["00", "1", "2", "3", "4+"])
    unknown = order[(order["BarnNr"] == "00") & (order["value"] > 0)]
    print("births of unspecified order:", unknown[["year", "value"]].to_dict("records"))
    # Births of 1978-1985 include stillbirths.
    order = order[(order["BarnNr"] != "00") & (order["year"] >= 1986)].copy()
    order["g"] = order["BarnNr"].map({"1": "First births", "2": "Second births"}).fillna("Third and later births")
    add("births_order", order.groupby(["g", "year"], as_index=False)["value"].sum(), "g")

    marriage = table("05736", AldGrupp=AGES[1:5], ContentsCode=["ForstegangsgifteKv"])
    marriage["g"] = marriage["AldGrupp"].str.replace("-", "–")
    add("marriages", marriage, "g")

    couples = table("06090", Kjonn=["2"], Samlivsform=["01", "02", "03"], Alder=["18-29", "30-44"])
    couples["value"] = 100 * couples["value"] / couples.groupby(["Alder", "year"])["value"].transform("sum")
    couples = couples[couples["Samlivsform"] != "03"].copy()
    couples["g"] = (couples["Alder"].str.replace("-", "–") + ", "
                    + couples["Samlivsform"].map({"01": "married", "02": "cohabiting"}))
    add("couples", couples, "g")

    status = table("05525", **WHOLE, SamlivStatus=["01", "02", "03", "17"])
    status["g"] = status["SamlivStatus"].map({"01": "Married", "02": "Cohabiting"}).fillna("Single or other")
    status = status.groupby(["g", "year"], as_index=False)["value"].sum()
    status["value"] = 100 * status["value"] / status.groupby("year")["value"].transform("sum")
    add("births_status", status, "g")

    origin = table("12482", **WHOLE, InnvandrKatMor=["B", "C", "A_E-Ga"])
    origin["g"] = origin["InnvandrKatMor"].map(
        {"B": "Immigrants", "C": "Norwegian-born to immigrant parents", "A_E-Ga": "Other women"})
    add("tfr_origin", origin, "g")

    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    span = df.groupby("indicator")["year"].agg(["min", "max"])
    print(span)

    def years(key):
        return f"{span.loc[key, 'min']}–{span.loc[key, 'max']}"

    meta = {"office": "Statistics Norway", "indicators": {
        "tfr": dict(
            tab="Total fertility rate", title="Total fertility rate", unit="Births per woman", decimals=2, zero=False,
            note=f"{link('04232', 'total fertility rate, women')}, {years('tfr')}."),
        "asfr": dict(
            tab="Birth rates by age", title="Births per 1,000 women by age", unit="Births per 1,000 women",
            decimals=1, color="age",
            note=f"{link('08555', 'age-specific fertility rates')}, {years('asfr')}, five-year groups as published."),
        "mab1": dict(
            tab="Age at first birth", title="Mean age of mothers at first birth", unit="Years", decimals=1, zero=False,
            note=f"{link('07872', 'mean age of parent at first child’s birth')}, {years('mab1')}. A mean over the "
                 "births of the year, so it also moves with the age structure."),
        "births_order": dict(
            tab="Births by order", title="Births by birth order", unit="Live births", decimals=0, color="order",
            note=f"{link('05523', 'live births, by parity')}, {years('births_order')}. Counts, not rates. "
                 "Births of unspecified order, under 0.5% in every year, are left out."),
        "marriages": dict(
            tab="First marriages", title="First marriages per 1,000 never-married women by age",
            unit="Per 1,000 never-married women", decimals=1, color="age",
            note=f"{link('05736', 'marriage rates for first time married males and females')}, {years('marriages')}. "
                 "Rate per 1,000 mean population of women never married; same-sex marriages not included."),
        "couples": dict(
            tab="Women in couples", title="Share of women living in a couple", unit="% of women in private households",
            decimals=1,
            note=f"{link('06090', 'persons in private households, by sex, cohabiting arrangements and age')}, "
                 f"{years('couples')}, 1 January. Share computed from the table’s counts of women married, cohabiting "
                 "and not in a couple. Figures before 2014 aren’t comparable: among other changes, a number of students "
                 "were moved from their formal home address to their place of study. The age groups are the narrowest "
                 "published, so the shares also move with the age "
                 "structure within them."),
        "births_status": dict(
            tab="Births by union", title="Births by mother’s cohabitation status", unit="% of live births", decimals=1,
            note=f"{link('05525', 'live births, by cohabitation status')}, {years('births_status')}. Shares computed "
                 "from the table’s counts. “Single or other” adds the single and other marital status groups."),
        "tfr_origin": dict(
            tab="TFR by immigrant background", title="Total fertility rate by mother’s immigrant background",
            unit="Births per woman", decimals=2, zero=False,
            note=f"{link('12482', 'total fertility rate for immigration women')}, {years('tfr_origin')}. “Other "
                 "women” is the table’s “other population”: everyone who is neither an immigrant nor "
                 "Norwegian-born to two immigrant parents."),
    }}
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "NOR.csv", index=False, lineterminator="\n")
    (OUT / "NOR.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110),
                                  encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
