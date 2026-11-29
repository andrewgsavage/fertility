"""Births per woman by mother's 5-year age group and TFR for more countries in the country comparison:
Cuba and Puerto Rico (also by birth order), Tunisia and Algeria, and Human Fertility Collection
countries with both 2010 and 2019.

  Cuba         Official rates: HFC CUB_01 (CEPDE/ONEI, submitted 2014) for 2005-2011; ONEI Anuario
               Demografico 2021 table 2.4 for 2012-2017 and MINSAP Anuario Estadistico de Salud 2025
               cuadro 9 for 2018-2025 (NSO/intermediate/asfr_published.csv, transcribed). 15-19 includes
               births under 15 and 45-49 those at 50+. By order: HFC CUB_01_BO to 2013; from 2014 each
               group's rate times its order shares of births in UN Demographic Yearbook table 58
               (which reproduces HFC's first-birth TFR within 0.001 in 2006-2013). No order after 2023.
  Puerto Rico  NCHS natality public-use territory files (mother resident in Puerto Rico), births by
               single age and live-birth order, over Census July 1 women: 2000-2010 intercensal,
               Vintage 2020 and Vintage 2025 municipio estimates.
  Tunisia      INS rates by 5-year group: Rapport annuel sur la situation demographique 2005 (2000-2004),
               Annuaire statistique (2005-2023, no 2013) and UN Demographic Yearbook 2025 table 10 (2024),
               transcribed into NSO/intermediate/asfr_published.csv.
  Algeria      ONS Demographie algerienne 2019 (N 890 bis), tableau 2: 2002, 2003, 2005, 2008-2019.
               ONS splits registered births by age using the mother's-age structure in its labour force
               surveys, and corrects them for under-registration.
  HFC          <CODE>_ASFRstand_TOT.txt, one series per year (official statistics first, then HFD,
               then re-estimates), single ages averaged over each 5-year group.

    pixi run python NSO/scripts/more_births_by_age.py

Raw files are cached in data_dir("NSO")/more/ (NCHS zips in data_dir("NSO")/carib/, read through 7-Zip). Outputs
(NSO/outputs/): asfr_more.csv (iso, year, group, order, asfr: births per woman; order is total, 1, 2
or 3+) and tfr_more.csv (iso, year, TFR, TFR_wpp, source).
"""

import io
import subprocess
import zipfile
from collections import Counter

import pandas as pd
import requests

from common.paths import REPO, data_dir, outputs_dir
from NSO.scripts.births_by_order_rates import wpp_tfr

GROUPS = ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"]
UA = {"User-Agent": "Mozilla/5.0"}
RAW = data_dir("NSO") / "more"
NCHS = data_dir("NSO") / "carib"
SEVEN_ZIP = r"C:\Program Files\7-Zip\7z.exe"  # some NCHS zips use Deflate64, which zipfile can't read
PUBLISHED = REPO / "NSO" / "intermediate" / "asfr_published.csv"
HFC_URL = "https://www.fertilitydata.org/File/GetFile/Country/{code}%5C{file}"
# HFC countries with official or HFD rates for both 2010 and 2019. Left out: microstates (Faroe Islands,
# Greenland, Liechtenstein, San Marino, Seychelles) and Moldova, whose population base changes in 2014.
HFC_ISOS = ("ARM", "AZE", "BGD", "BHR", "BIH", "GEO", "IND", "ISR", "KAZ", "LUX", "MKD", "MNE", "MNG", "SRB")
HFC_PREF = {"STAT": 0, "HFD": 1, "RE": 2, "ODE": 3}
DYB58 = ("https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=tableCode:58;countryCode:{m49}"
         "&DataMartId=POP&Format=csv")
CENSUS = "https://www2.census.gov/programs-surveys/popest/datasets/"
PR_WOMEN = {"prc-est00int-agesex.csv": CENSUS + "2000-2010/intercensal/puerto-rico/prc-est00int-agesex.csv",
            "PRM-EST2020-AGESEX.csv": CENSUS + "2010-2020/municipios/asrh/PRM-EST2020-AGESEX.csv",
            "cc-est2025-agesex-72.csv": CENSUS + "2020-2025/puerto-rico/asrh/cc-est2025-agesex-72.csv"}
# NCHS territory file layouts (0-based slices): residence, mother's age, live-birth order recode.
NCHS_LAYOUT = {2013: ((108, 110), (88, 90), (211, 212)), 2025: ((88, 90), (74, 76), (178, 179))}


def cached(name, url, folder=RAW):
    path = folder / name
    if not path.exists():
        folder.mkdir(parents=True, exist_ok=True)
        r = requests.get(url, headers=UA, timeout=600)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def group_of(age):
    return GROUPS[min(max(age, 15), 49) // 5 - 3]


def hfc(code, file):
    d = pd.read_csv(cached(f"hfc_{file}", HFC_URL.format(code=code, file=file)), skipinitialspace=True, na_values=".")
    d.columns = d.columns.str.strip()
    for k in ("Collection", "AgeDef", "RefCode"):
        d[k] = d[k].astype(str).str.strip()
    return d[d.Year1 == d.Year2]


def hfc_country(iso):
    """One series per year: official statistics first, then HFD, then re-estimates; age in completed years
    first; the latest reference. Single ages 15-49 averaged over each 5-year group."""
    d = hfc(iso, f"{iso}_ASFRstand_TOT.txt")
    d = d[(d.AgeInt == 1) & d.Age.between(15, 49) & d.Collection.isin(HFC_PREF)]
    keys = ["Year1", "Collection", "RefCode", "AgeDef"]
    s = d.groupby(keys).size().rename("n").reset_index()
    s = s[s.n == 35].assign(pref=lambda f: f.Collection.map(HFC_PREF), acy=lambda f: f.AgeDef != "ACY")
    s = s.sort_values(["Year1", "pref", "acy", "RefCode"], ascending=[True, True, True, False]).drop_duplicates("Year1")
    d = d.merge(s[keys], on=keys).assign(group=lambda f: f.Age.astype(int).map(group_of))
    g = d.groupby(["Year1", "group"]).ASFR.mean().reset_index()
    src = dict(zip(s.Year1, "HFC " + s.Collection + " " + s.RefCode))
    return pd.DataFrame({"iso": iso, "year": g.Year1, "group": g.group, "order": "total", "asfr": g.ASFR,
                         "source": g.Year1.map(src)})


def published():
    p = pd.read_csv(PUBLISHED)
    return p.assign(order="total")


def dyb58_shares(m49):
    """year -> group -> (first, second, third+) shares of births of known order, by year of occurrence."""
    z = zipfile.ZipFile(cached(f"dyb58_{m49}.zip", DYB58.format(m49=m49)))
    d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), dtype=str, on_bad_lines="skip")
    d = d[pd.to_numeric(d.Year, errors="coerce").notna() & (d.Area == "Total")
          & (d["Record Type"] == "Data tabulated by year of occurrence")].copy()
    d = d.assign(Year=d.Year.astype(int), Value=d.Value.astype(float), src=d["Source Year"].astype(int))
    d = d.sort_values("src").drop_duplicates(["Year", "Age", "Birth order"], keep="last")
    p = d.pivot_table(index=["Year", "Age"], columns="Birth order", values="Value", aggfunc="first").fillna(0)
    out = {}
    for (year, age), r in p.iterrows():
        lo = age.split(" - ")[0].rstrip(" +")
        if not lo.isdigit() or int(lo) < 10:
            continue
        known = r["Total"] - r.get("Unknown", 0)
        if known > 0:
            g = group_of(int(lo))
            a = out.setdefault(year, {}).setdefault(g, [0.0, 0.0, 0.0, 0.0])
            a[0] += r["First"]
            a[1] += r["Second"]
            a[2] += known - r["First"] - r["Second"]
            a[3] += known
    return {y: {g: tuple(v / a[3] for v in a[:3]) for g, a in gs.items()} for y, gs in out.items()}


def cuba():
    tot = hfc("CUB", "CUB_01_TOT.txt")
    tot = tot[tot.Year1.between(2005, 2011)]
    rows = [{"iso": "CUB", "year": y, "group": group_of(int(a)), "order": "total", "asfr": v,
             "source": "HFC CUB_01 (CEPDE/ONEI)"} for y, a, v in zip(tot.Year1, tot.Age, tot.ASFR)]
    total = pd.concat([pd.DataFrame(rows), published().query("iso == 'CUB'")])
    bo = hfc("CUB", "CUB_01_BO.txt")
    bo = bo[bo.Year1.between(2005, 2013)]
    rows = []
    for y, a, f1, f2, f3, f4 in zip(bo.Year1, bo.Age, bo.ASFR1, bo.ASFR2, bo.ASFR3, bo.ASFR4P):
        rows += [{"iso": "CUB", "year": y, "group": group_of(int(a)), "order": o, "asfr": v,
                  "source": "HFC CUB_01_BO (CEPDE/ONEI)"} for o, v in (("1", f1), ("2", f2), ("3+", f3 + f4))]
    shares = dyb58_shares(192)
    for r in total[total.year >= 2014].itertuples():
        s = shares.get(r.year, {}).get(r.group)
        if s:
            rows += [{"iso": "CUB", "year": r.year, "group": r.group, "order": o, "asfr": r.asfr * v,
                      "source": r.source + " x UN DYB table 58 order shares"} for o, v in zip(("1", "2", "3+"), s)]
    return pd.concat([total, pd.DataFrame(rows)])


def pr_births(year):
    """Counter of (group, order) births to mothers resident in Puerto Rico; unknown order spread pro rata."""
    path = cached(f"Nat{year}ps.zip", f"https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/DVS/natality/Nat{year}ps.zip", NCHS)
    res, age, lbo = NCHS_LAYOUT[2013 if year <= 2013 else 2025]
    c = Counter()
    with subprocess.Popen([SEVEN_ZIP, "e", "-so", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        for line in p.stdout:
            if line[res[0]:res[1]] == b"PR":
                o = int(line[lbo[0]:lbo[1]])
                c[(group_of(int(line[age[0]:age[1]])), "unknown" if o == 9 else "1" if o == 1 else "2" if o == 2 else "3+")] += 1
    b = pd.Series(c).unstack(fill_value=0).reindex(columns=["1", "2", "3+", "unknown"], fill_value=0)
    known = b[["1", "2", "3+"]]
    b = known.mul(b.sum(axis=1) / known.sum(axis=1), axis=0)
    return b.assign(total=b.sum(axis=1))


def pr_women():
    """(year, group) -> July 1 women."""
    out = {}
    p = pd.read_csv(cached("prc-est00int-agesex.csv", PR_WOMEN["prc-est00int-agesex.csv"]), encoding="latin-1")
    p = p[(p.SEX == 2) & (p.AGE.between(15, 49))].assign(group=lambda f: f.AGE.map(group_of))
    for y in range(2005, 2010):
        out.update({(y, g): v for g, v in p.groupby("group")[f"POPESTIMATE{y}"].sum().items()})
    cols = {g: f"AGE{g[:2]}{g[3:]}_FEM" for g in GROUPS}
    for name, first, years in (("PRM-EST2020-AGESEX.csv", 3, range(2010, 2020)), ("cc-est2025-agesex-72.csv", 2, range(2020, 2026))):
        p = pd.read_csv(cached(name, PR_WOMEN[name]), encoding="latin-1")
        for code, y in zip(range(first, first + len(years)), years):
            s = p[p.YEAR == code][list(cols.values())].sum()
            out.update({(y, g): s[c] for g, c in cols.items()})
    return out


def puerto_rico():
    w = pr_women()
    rows = []
    for year in range(2005, 2026):
        for g, r in pr_births(year).iterrows():
            if (year, g) in w:
                rows += [{"iso": "PRI", "year": year, "group": g, "order": o, "asfr": r[o] / w[(year, g)],
                          "source": "NCHS births ÷ Census women"} for o in ("total", "1", "2", "3+")]
    return pd.DataFrame(rows)


def main():
    a = pd.concat([cuba(), puerto_rico(), published().query("iso != 'CUB'"), *map(hfc_country, HFC_ISOS)], ignore_index=True)
    tot = a[a.order == "total"]
    full = tot.groupby(["iso", "year"]).group.nunique() == len(GROUPS)
    t = (5 * tot.groupby(["iso", "year"]).asfr.sum())[full].rename("TFR").reset_index()
    t["TFR_wpp"] = [wpp_tfr(iso).get(y) for iso, y in zip(t.iso, t.year)]
    t["source"] = [s for s in tot.groupby(["iso", "year"]).source.first()[full]]
    out = outputs_dir("NSO")
    a = a[a.set_index(["iso", "year"]).index.isin(t.set_index(["iso", "year"]).index)]
    a.drop(columns="source").sort_values(["iso", "year", "order", "group"]).round(6).to_csv(out / "asfr_more.csv", index=False)
    t.round(4).to_csv(out / "tfr_more.csv", index=False)
    pd.set_option("display.width", 200)
    print(t[t.year.isin([2005, 2010, 2019, 2023])].pivot(index="iso", columns="year", values=["TFR", "TFR_wpp"]).round(2).to_string())
    o = a[a.order != "total"].groupby(["iso", "year", "order"]).asfr.sum().mul(5).unstack()
    print(o[o.index.get_level_values(1).isin([2010, 2019])].round(3).to_string())
    for iso in HFC_ISOS:  # series breaks: a different source in 2010 and 2019
        s = t[(t.iso == iso) & t.year.isin([2005, 2010, 2019])].set_index("year").source.to_dict()
        if len(set(s.values())) > 1:
            print(iso, s)


if __name__ == "__main__":
    main()
