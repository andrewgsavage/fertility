"""Births per woman by mother's 5-year age group and TFR for Thailand, Malaysia, Singapore and Hong
Kong, for the country comparison. None of them publishes births by age and birth order together for
2010 and 2019, so these give no first-birth rows.

  Thailand   Ministry of Public Health registered live births by mother's age group, from the NSO
             Statistical Yearbook, Table 1.10 (editions 2013, 2021 and 2025: 2009-2011, 2017-2019 and
             2021-2023), transcribed below from the e-book page images, over UN WPP 2024 women.
             Births under 15 count at 15-19 and 50+ at 45-49; age not stated is spread pro rata.
  Malaysia   DOSM age-specific fertility rates and TFR (open.dosm.gov.my "TFR and ASFR",
             storage.dosm.gov.my/demography/fertility.csv), per 1,000 women. DOSM notes that
             2010-2019 will be revised.
  Singapore  SingStat table M810091 "Births and Fertility Rates, Annual", resident age-specific
             fertility rates per 1,000 women and resident TFR.
  Hong Kong  Human Fertility Collection HKG_ASFRstand_TOT.txt, official (STAT) rates by single year
             of age, averaged over each 5-year group; TFR is their sum.

    pixi run python analysis/NSO/scripts/asia_births_by_age.py

Raw files are cached in data_dir("NSO")/asia/. Outputs (analysis/NSO/outputs/): asfr_asia.csv (iso, year,
group, asfr: births per woman) and tfr_asia.csv (iso, year, TFR, TFR_wpp).
"""

import io

import pandas as pd
import requests

from common.paths import data_dir, outputs_dir
from analysis.NSO.scripts.births_by_order_rates import women, wpp_tfr

GROUPS = ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"]
UA = {"User-Agent": "Mozilla/5.0"}
RAW = data_dir("NSO") / "asia"

# Thailand, NSO Statistical Yearbook Table 1.10, live births by age group of mother:
# year: (under 15, 15-19, 20-24, 25-29, 30-34, 35-39, 40-44, 45-49, 50+, not stated, total).
THA_BIRTHS = {
    2009: (2908, 119828, 184096, 203387, 156397, 76340, 19036, 1266, 79, 1710, 765047),
    2010: (3074, 120115, 180904, 201051, 158349, 77125, 18982, 1222, 101, 766, 761689),
    2011: (3415, 129321, 186942, 204684, 167671, 80348, 20089, 1293, 73, 1195, 795031),
    2017: (2559, 82019, 153712, 167423, 146251, 83345, 19619, 1079, 45, 518, 656570),
    2018: (2385, 70181, 143958, 164831, 141958, 84225, 19380, 1065, 50, 417, 628450),
    2019: (2180, 61651, 132075, 159720, 137126, 83067, 19495, 1029, 45, 348, 596736),
    2021: (1640, 47378, 110072, 144814, 125970, 75794, 19551, 1003, 35, 212, 526469),
    2022: (1569, 40888, 98823, 135717, 118181, 69624, 18980, 1044, 45, 214, 485085),
    2023: (1736, 40602, 97544, 140793, 125668, 71705, 19687, 1086, 39, 128, 498988),
}


def cached(name, url):
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def thailand():
    w = women("THA")
    rows = []
    for year, (u15, *mid, o50, unk, total) in THA_BIRTHS.items():
        if u15 + sum(mid) + o50 + unk != total:
            raise ValueError(f"Thailand {year}: age groups don't sum to the total")
        b = list(mid)
        b[0] += u15
        b[-1] += o50
        scale = total / sum(b)  # spread not stated pro rata
        for g, n in zip(GROUPS, b):
            lo = int(g[:2])
            rows.append({"iso": "THA", "year": year, "group": g,
                         "asfr": n * scale / w.loc[year].reindex(range(lo, lo + 5)).sum()})
    return pd.DataFrame(rows)


def malaysia():
    d = pd.read_csv(cached("mys_fertility.csv", "https://storage.dosm.gov.my/demography/fertility.csv"))
    d["year"] = pd.to_datetime(d.date).dt.year
    d = d[d.age_group.isin(GROUPS)]
    return pd.DataFrame({"iso": "MYS", "year": d.year, "group": d.age_group, "asfr": d.fertility_rate / 1000})


def singapore():
    path = cached("sgp_M810091.json", "https://tablebuilder.singstat.gov.sg/api/table/tabledata/M810091")
    rows = []
    for r in pd.read_json(path).loc["row", "Data"]:
        g = r["rowText"].replace(" Years", "").replace(" ", "")
        if g in GROUPS:
            rows += [{"iso": "SGP", "year": int(c["key"]), "group": g, "asfr": float(c["value"]) / 1000}
                     for c in r["columns"] if c["value"] not in ("na", "-", "")]
    return pd.DataFrame(rows)


def hong_kong():
    path = cached("hfc_HKG_ASFRstand_TOT.txt",
                  "https://www.fertilitydata.org/File/GetFile/Country/HKG%5CHKG_ASFRstand_TOT.txt")
    d = pd.read_csv(path, skipinitialspace=True, na_values=".")
    d.columns = d.columns.str.strip()
    for k in ("Collection", "AgeDef", "RefCode"):
        d[k] = d[k].astype(str).str.strip()
    d = d[(d.Year1 == d.Year2) & (d.Collection == "STAT") & (d.AgeDef == "ACY") & (d.AgeInt == 1)]
    d = d.sort_values("RefCode").drop_duplicates(["Year1", "Age"], keep="last")
    d = d[d.Age.between(15, 49)].assign(group=lambda f: f.Age.map(lambda a: f"{a - a % 5}-{a - a % 5 + 4}"))
    g = d.groupby(["Year1", "group"]).ASFR.agg(["mean", "count"]).reset_index()
    g = g[g["count"] == 5]
    return pd.DataFrame({"iso": "HKG", "year": g.Year1, "group": g.group, "asfr": g["mean"]})


def main():
    a = pd.concat([thailand(), malaysia(), singapore(), hong_kong()], ignore_index=True)
    full = a.groupby(["iso", "year"]).group.nunique() == len(GROUPS)
    t = (5 * a.groupby(["iso", "year"]).asfr.sum())[full].rename("TFR").reset_index()
    t["TFR_wpp"] = [wpp_tfr(iso).get(y) for iso, y in zip(t.iso, t.year)]
    out = outputs_dir("NSO")
    a.sort_values(["iso", "year", "group"]).round(6).to_csv(out / "asfr_asia.csv", index=False)
    t.round(4).to_csv(out / "tfr_asia.csv", index=False)
    print(t[t.year.isin([2005, 2006, 2009, 2010, 2011, 2017, 2019, 2021, 2023, 2024])].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
