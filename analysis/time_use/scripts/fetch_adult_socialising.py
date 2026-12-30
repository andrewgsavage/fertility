"""Download the official series on adults seeing friends and socialising, by age, into outputs/adult_socialising.csv.

Statistics Canada 45-10-0110-01 (share who saw a friend on the diary day, with and without a partner at home),
Istat Aspetti della vita quotidiana (meeting friends, and going to a disco) and the Statistics Bureau of Japan's Survey on
Time Use and Leisure Activities (e-Stat 000032229318, table 7). South Korea (KOSIS DT_1TS202004) and New Zealand (Stats NZ
Wellbeing statistics, table 3) are typed in from the published tables in intermediate/korea_new_zealand_socialising.csv.
Downloads are kept in data_dir("time_use")/adult_socialising.
"""

import io
import zipfile

import pandas as pd
import requests
import truststore

from common.paths import data_dir, intermediate_dir, outputs_dir

truststore.inject_into_ssl()  # Istat and e-Stat need the operating system's certificates

SRC = data_dir("time_use") / "adult_socialising"
OUT = outputs_dir("time_use")
ISTAT = "https://esploradati.istat.it/SDMXWS/rest/data/IT1,83_63_DF_DCCV_AVQ_PERSONE_{},1.0/all/?startPeriod=2001"
SDMX = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
UA = {"User-Agent": "Mozilla/5.0"}
PARTNER = "Household and sociodemographic characteristics"
GROUPS = {"Total, all household and sociodemographic characteristics": "all", "Married or living common-law": "partner",
          "Not married or living common-law": "no partner"}
STATS = {"Participation rate": "value", "Low 95% confidence interval, participation rate": "lo",
         "High 95% confidence interval, participation rate": "hi"}


def fetch(url, name, headers=UA):
    path = SRC / name
    if not path.exists():
        SRC.mkdir(parents=True, exist_ok=True)
        r = requests.get(url, headers=headers, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def canada():
    z = zipfile.ZipFile(fetch("https://www150.statcan.gc.ca/n1/tbl/csv/45100110-eng.zip", "45100110-eng.zip"))
    use = ["REF_DATE", "GEO", "Age group", "Gender", PARTNER, "Type of day", "Contact", "Statistics", "VALUE"]
    parts = []
    for d in pd.read_csv(io.BytesIO(z.read("45100110.csv")), usecols=use, chunksize=500_000):
        parts.append(d[(d.GEO == "Canada") & (d.Gender == "Total, gender") & (d["Type of day"] == "Total, weekdays and weekends")
                       & (d.Contact == "Friend") & d.Statistics.isin(STATS) & d[PARTNER].isin(GROUPS)])
    d = pd.concat(parts)
    d = d[d["Age group"].isin(["15 to 24 years", "25 to 34 years", "35 to 44 years"])]
    d["age"] = d["Age group"].str.replace(" to ", "–").str.replace(" years", "")
    d["group"], d["stat"] = d[PARTNER].map(GROUPS), d.Statistics.map(STATS)
    p = d.pivot_table(index=["group", "age", "REF_DATE"], columns="stat", values="VALUE").reset_index()
    return p.rename(columns={"REF_DATE": "year"}).assign(country="Canada", measure="saw_friends")


def italy():
    rows = []
    for flow, codes in (("104", {"daily_friends": ["6_EVERYD"], "weekly_friends": ["6_EVERYD", "6_GE1PWEEK", "6_1PWEEK"]}),
                        ("224", {"disco": ["6_DISCOT"]})):
        d = pd.read_csv(fetch(ISTAT.format(flow), f"istat_{flow}.csv", SDMX), low_memory=False)
        d = d[(d.MEASURE == "HSC") & (d.SEX.astype(str) == "9") & d.AGE.isin(["Y20-24", "Y25-34", "Y35-44"])]
        for c in ("EDU_LEV_HIGHEST", "LABOUR_PROFESS_STATUS_B"):
            if c in d:
                d = d[d[c].astype(str) == "99"]
        for measure, codelist in codes.items():
            s = d[d.DATA_TYPE.isin(codelist)]
            assert not s.duplicated(["AGE", "TIME_PERIOD", "DATA_TYPE"]).any()
            g = s.groupby(["AGE", "TIME_PERIOD"]).OBS_VALUE.agg(["sum", "count"]).reset_index()
            assert (g["count"] == len(codelist)).all()
            rows.append(pd.DataFrame({"country": "Italy", "measure": measure, "group": "all", "year": g.TIME_PERIOD,
                                      "age": g.AGE.str[1:].str.replace("-", "–"), "value": g["sum"].round(1)}))
    return pd.concat(rows)


def japan():
    """Minutes a day of social life: the last block of table 7, whose columns are the survey years."""
    url = "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000032229318&fileKind=0"
    d = pd.read_excel(fetch(url, "japan_table7.xlsx"), header=None)
    first = next(c for c in d if d[c].iloc[:10].astype(str).str.contains("交際").any())
    years = {c: int(d.at[8, c]) for c in range(first, first + 10)}
    assert list(years.values()) == [*range(1976, 2022, 5)]
    ages = {"20～24歳": "20–24", "25～29歳": "25–29", "30～39歳": "30–39"}
    rows = [(ages[d.at[r, 1]], y, d.at[r, c]) for r in range(10, 22) if d.at[r, 1] in ages for c, y in years.items()]
    return pd.DataFrame(rows, columns=["age", "year", "value"]).assign(country="Japan", measure="social_life", group="all")


def main():
    typed = pd.read_csv(intermediate_dir("time_use") / "korea_new_zealand_socialising.csv").assign(group="all")
    d = pd.concat([canada(), italy(), japan(), typed])
    cols = ["country", "measure", "group", "age", "year", "value", "lo", "hi"]
    d = d[cols].sort_values(cols[:5])
    d.to_csv(OUT / "adult_socialising.csv", index=False, lineterminator="\n")
    print(d.groupby(["country", "measure", "group"]).year.agg(["min", "max", "count"]).to_string())


if __name__ == "__main__":
    main()
