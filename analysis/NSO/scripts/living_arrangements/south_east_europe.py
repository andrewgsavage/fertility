"""Living arrangements of young adults in Italy, Spain and Slovenia from national sources.

The other countries of the group (Portugal, Greece, Cyprus, Malta, Poland, Czechia, Slovakia,
Hungary, Croatia, Bulgaria, Romania, Türkiye) have no national series found; their census shares are
in eurostat_census.py.

  Italy     Istat Labour Force Survey, persons by role in the household (IstatData SDMX), 25-34
            723_1208 (2004-2020, old regulation), 723_1040 (from 2021)
            https://esploradati.istat.it/SDMXWS/rest/data/IT1,723_1208,1.0/<key>
            Counts = employed + unemployed + inactive.
            partner = PAC (parent in a couple) + PWOC (partner without children)
            parents = SD (son or daughter in the family nucleus, so no partner or child of their own)
            alone   = S (single: person living alone)
            other   = SPA (lone parent) + OTH (any other role)
            Base: people in private households; institutions are outside it.
  Italy     Istat Aspetti della vita quotidiana, never-married people living with at least one parent
            83_63_DF_DCCV_AVQ_PERSONE_120, 18-34 by sex and 20-24, 25-29, 30-34 both sexes: parents only
  Spain     INE Encuesta de Población Activa microdata, second and fourth quarters pooled, from 2005
            https://www.ine.es/ftp/microdatos/epa/datos_<q>t<yy>.zip (no registration)
            partner = NCONY (person number of the spouse or partner in the home) filled in
            parents = NPADRE or NMADRE filled in and no partner in the home
            alone   = no partner or parent in the home and the only person in the dwelling (NVIVI
                      within PROV)
            other   = the rest
            Coupling at 25-29 is 0-4 points above INE's Encuesta Continua de Hogares (table 01003),
            2014-2020. Weighted by FACTOREL. Base: residents of family dwellings; institutions are outside it.
  Slovenia  SURS SiStat 05E3002S, population by household status (register-based census),
            2011, 2015, 2018, 2021
            partner = married, consensual union or same-sex partner, with or without children
            parents = child of married, cohabiting, same-sex or lone parents
            alone   = living alone; other = lone parents, non-family members, institutions, other
"""

import json
import re
import ssl
import urllib.error
import urllib.request
import zipfile

import pandas as pd

from common.paths import data_dir, outputs_dir

DATA = data_dir("NSO") / "living_arrangements"
OUT = outputs_dir("NSO") / "living_arrangements_south_east_europe.csv"
ISTAT = "https://esploradati.istat.it/SDMXWS/rest/data/IT1,"
ISTAT_FILES = {
    "723_1208_25-34": "723_1208,1.0/A.IT.EMP_Y25-64+UNEMP_Y25-64+FOR_Y25-64+INAC_Y25-64...Y25-34.ALL.TOTAL.TOT.TOTAL",
    "723_1040": "723_1040,1.0/all",
    "83_63_120": "83_63_DF_DCCV_AVQ_PERSONE_120,1.0/all",
}
EPA = "https://www.ine.es/ftp/microdatos/epa/"
SURS = "https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E3002S.px"
CATS = ["partner", "parents", "alone", "other"]
COLS = ["country", "sex", "age", "year"] + CATS + ["source", "flag"]


def get(url, path, headers=None, body=None):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, data=body, headers=headers or {})
        with urllib.request.urlopen(req, timeout=600, context=ssl.create_default_context()) as r:
            path.write_bytes(r.read())
    return path


def istat(name):
    f = get(ISTAT + ISTAT_FILES[name], DATA / "ita" / f"{name}.csv",
            {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
    return pd.read_csv(f, dtype=str)


def italy_lfs():
    out = []
    for name, suffix, flag in [("723_1208_25-34", "_Y25-64", ""), ("723_1040", "", "new EU-LFS regulation")]:
        d = istat(name)
        d = d[(d.REF_AREA == "IT") & (d.AGE == "Y25-34") & d.SEX.isin(["M", "F"]) & (d.EDU_LEV_HIGHEST == "ALL")
              & (d.CITIZENSHIP == "TOTAL") & (d.NUMBER_OF_CHILDREN == "TOT") & (d.AGE_OF_YOUNGEST_CHILD == "TOTAL")
              & d.DATA_TYPE.isin([k + suffix for k in ("EMP", "UNEMP", "INAC")])].copy()
        d["v"] = d.OBS_VALUE.astype(float)
        w = d.pivot_table(index=["SEX", "TIME_PERIOD"], columns="ROLE_IN_HOUSEHOLD", values="v", aggfunc="sum").reset_index()
        year = w.TIME_PERIOD.astype(int)
        r = pd.DataFrame({"sex": w.SEX.map({"M": "Men", "F": "Women"}), "year": year,
                          "partner": 100 * (w.PAC + w.PWOC) / w.TOT, "parents": 100 * w.SD / w.TOT,
                          "alone": 100 * w.S / w.TOT, "other": 100 * (w.SPA + w.OTH) / w.TOT})
        r["flag"] = [flag if y == year.min() else "" for y in year]
        out.append(r.assign(source=f"Istat Labour Force Survey {name[:8]}"))
    return pd.concat(out).assign(country="Italy", age="25-34")


def italy_youth():
    d = istat("83_63_120")
    d = d[(d.REF_AREA == "IT") & (d.DATA_TYPE == "18_YOUNG") & (d.MEASURE == "HSC") & (d.EDU_LEV_HIGHEST == "99")
          & (d.LABOUR_PROFESS_STATUS_B == "99")]
    return pd.DataFrame({"country": "Italy", "sex": d.SEX.map({"1": "Men", "2": "Women", "9": "Both"}),
                         "age": d.AGE.str[1:], "year": d.TIME_PERIOD.astype(int), "parents": d.OBS_VALUE.astype(float),
                         "source": "Istat Aspetti della vita quotidiana 83_63_120 (never married, with a parent)",
                         "flag": ""}).query("age != '18-19'")


def epa_quarter(year, q):
    name = f"datos_{q}t{year % 100:02d}.zip"
    try:
        z = zipfile.ZipFile(get(EPA + name, DATA / "esp" / name))
    except urllib.error.HTTPError:
        return None
    f = next(n for n in z.namelist() if re.search(r"CSV/EPA.*\.(csv|tab)$", n))
    head = pd.read_csv(z.open(f), sep="\t", nrows=0).columns
    age = "EDAD5" if "EDAD5" in head else "EDAD1"
    d = pd.read_csv(z.open(f), sep="\t", dtype=str,
                    usecols=["PROV", "NVIVI", age, "SEXO1", "NCONY", "NPADRE", "NMADRE", "FACTOREL"])
    here = lambda c: ~d[c].fillna("00").str.strip().isin(["", "0", "00"])
    size = d.groupby(["PROV", "NVIVI"]).NVIVI.transform("size")
    d["partner"] = here("NCONY")
    d["parents"] = ~d.partner & (here("NPADRE") | here("NMADRE"))
    d["alone"] = ~d.partner & ~d.parents & (size == 1)
    d["other"] = ~d.partner & ~d.parents & ~d.alone
    d["w"] = d.FACTOREL.str.replace(",", ".").astype(float)
    d["low"], d["year"] = d[age].astype(int), year
    d = d[d.low.isin([20, 25, 30, 35])]
    w = d[CATS].mul(d.w, axis=0).assign(total=d.w, sex=d.SEXO1.map({"1": "Men", "6": "Women"}), low=d.low, year=year)
    return w.groupby(["sex", "low", "year"]).sum().reset_index()


def spain(first=2005, last=2026):
    qs = {(y, q): epa_quarter(y, q) for y in range(first, last + 1) for q in (2, 4)}
    d = pd.concat([x for x in qs.values() if x is not None])
    out = []
    for age, lows in {"20-24": [20], "25-29": [25], "30-34": [30], "35-39": [35], "25-34": [25, 30]}.items():
        g = d[d.low.isin(lows)].groupby(["sex", "year"])[CATS + ["total"]].sum().reset_index()
        out.append(pd.concat([g[["sex", "year"]], g[CATS].div(g.total, axis=0) * 100], axis=1).assign(age=age))
    d = pd.concat(out).assign(country="Spain", source="INE Encuesta de Población Activa microdata", flag="")
    d.loc[d.year == 2020, "flag"] = "Covid year"
    d.loc[d.year == 2021, "flag"] = "new EU-LFS regulation"
    one = {y for y in d.year.unique() if qs[(y, 4)] is None}
    d.loc[d.year.isin(one), "flag"] = "second quarter only"
    return d


def slovenia():
    pick = lambda c, v: {"code": c, "selection": {"filter": "item", "values": v}}
    body = {"query": [pick("KOHEZIJSKA REGIJA", ["0"]), pick("STAROST", ["5", "6", "7", "8"]), pick("SPOL", ["1", "2"])],
            "response": {"format": "json-stat2"}}
    f = get(SURS, DATA / "svn" / "05E3002S.json", {"Content-Type": "application/json"}, json.dumps(body).encode())
    j = json.loads(f.read_text("utf-8"))
    names = ["area", "age", "sex", "year", "status"]
    idx = pd.MultiIndex.from_product([list(j["dimension"][k]["category"]["index"]) for k in j["id"]], names=names)
    d = pd.Series(j["value"], index=idx, name="n", dtype=float).fillna(0).unstack("status").reset_index()
    group = {"partner": ["1", "2", "5", "6", "18", "19"], "parents": ["7", "8", "9", "10", "20"], "alone": ["11"],
             "other": ["3", "4", "12", "13", "14", "15"]}
    for k, codes in group.items():
        d[k] = d[codes].sum(axis=1)
    out = []
    ages = {"20-24": ["5"], "25-29": ["6"], "30-34": ["7"], "35-39": ["8"], "25-34": ["6", "7"]}
    for age, codes in ages.items():
        g = d[d.age.isin(codes)].groupby(["sex", "year"])[CATS + ["0"]].sum().reset_index()
        out.append(pd.concat([g[["sex", "year"]], g[CATS].div(g["0"], axis=0) * 100], axis=1).assign(age=age))
    d = pd.concat(out)
    return d.assign(country="Slovenia", sex=d.sex.map({"1": "Men", "2": "Women"}), year=d.year.astype(int),
                    source="SURS SiStat 05E3002S", flag="")


def load():
    d = pd.concat([italy_lfs(), italy_youth(), spain(), slovenia()], ignore_index=True)[COLS]
    d[CATS] = d[CATS].astype(float).round(2)
    return d.sort_values(["country", "source", "sex", "age", "year"], ignore_index=True)


if __name__ == "__main__":
    d = load()
    d.to_csv(OUT, index=False, encoding="utf-8")
    full = d.dropna(subset=CATS)
    print("largest gap from 100:", (full[CATS].sum(axis=1) - 100).abs().max().round(2))
    print(full[full.age == "25-34"].drop(columns="source").to_string())
