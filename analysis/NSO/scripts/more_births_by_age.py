"""Births per woman by mother's 5-year age group and TFR for more countries in the country comparison:
the Philippines, Cuba and Puerto Rico (also by birth order), the Dominican Republic, Tunisia and Algeria, and Human Fertility Collection
countries with both 2010 and 2019.

  Philippines  PSA registered births by age group and birth order over UN WPP 2024 women: UN Demographic
               Yearbook tables 58 (with order, to 2015) and 260 (2010, age only), PSA 2019 Table 7 (saved by
               hand: psa.gov.ph blocks scripts) and PSA OpenSTAT (2023-2024). Registration is incomplete:
               TFR is 30% below UN WPP in 2010 and 16% below in 2019.
  Dominican    ONE cuadro 1.10.3, births occurring by mother's age group, 2001-2025, as registered by 2025
  Republic     (saved by hand: one.gob.do blocks scripts), over UN WPP 2024 women, to 2023. TFR is 13-19%
               below UN WPP; 84% of 2010 births were registered within two years, against 97% of 2019's.
  Cuba         Official rates: HFC CUB_01 (CEPDE/ONEI, submitted 2014) for 2005-2011; ONEI Anuario
               Demografico 2021 table 2.4 for 2012-2017 and MINSAP Anuario Estadistico de Salud 2025
               cuadro 9 for 2018-2025 (analysis/NSO/intermediate/asfr_published.csv, transcribed). 15-19 includes
               births under 15 and 45-49 those at 50+. By order: HFC CUB_01_BO to 2013; from 2014 each
               group's rate times its order shares of births in UN Demographic Yearbook table 58
               (which reproduces HFC's first-birth TFR within 0.001 in 2006-2013). No order after 2023.
  Puerto Rico  NCHS natality public-use territory files (mother resident in Puerto Rico), births by
               single age and live-birth order, over Census July 1 women: 2000-2010 intercensal,
               Vintage 2020 and Vintage 2025 municipio estimates.
  Tunisia      INS rates by 5-year group: Rapport annuel sur la situation demographique 2005 (2000-2004),
               Annuaire statistique (2005-2023, no 2013) and UN Demographic Yearbook 2025 table 10 (2024),
               transcribed into analysis/NSO/intermediate/asfr_published.csv.
  Algeria      ONS Demographie algerienne 2019 (N 890 bis), tableau 2: 2002, 2003, 2005, 2008-2019.
               ONS splits registered births by age using the mother's-age structure in its labour force
               surveys, and corrects them for under-registration.
  HFC          <CODE>_ASFRstand_TOT.txt, one series per year (official statistics first, then HFD,
               then re-estimates), single ages averaged over each 5-year group.

    pixi run python analysis/NSO/scripts/more_births_by_age.py

Raw files are cached in data_dir("NSO")/more/ (NCHS zips in data_dir("NSO")/carib/, read through 7-Zip). Outputs
(analysis/NSO/outputs/): asfr_more.csv (iso, year, group, order, asfr: births per woman; order is total, 1, 2
or 3+) and tfr_more.csv (iso, year, TFR, TFR_wpp, source).
"""

import io
import re
import subprocess
import zipfile
from collections import Counter

import pandas as pd
import requests

from common.paths import REPO, data_dir, outputs_dir
from analysis.NSO.scripts.births_by_order_rates import women, wpp_tfr

GROUPS = ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"]
UA = {"User-Agent": "Mozilla/5.0"}
RAW = data_dir("NSO") / "more"
NCHS = data_dir("NSO") / "carib"
SEVEN_ZIP = r"C:\Program Files\7-Zip\7z.exe"  # some NCHS zips use Deflate64, which zipfile can't read
PUBLISHED = REPO / "analysis" / "NSO" / "intermediate" / "asfr_published.csv"
HFC_URL = "https://www.fertilitydata.org/File/GetFile/Country/{code}%5C{file}"
# HFC countries with official or HFD rates for both 2010 and 2019. Left out: microstates (Faroe Islands,
# Greenland, Liechtenstein, San Marino, Seychelles); Moldova, whose population base changes in 2014; and North
# Macedonia and Bosnia, whose official rates use pre-census populations (TFR 0.3 below UN WPP by 2019).
HFC_ISOS = ("ARM", "AZE", "BGD", "BHR", "GEO", "IND", "ISR", "KAZ", "LUX", "MNE", "MNG", "SRB")
HFC_PREF = {"STAT": 0, "HFD": 1, "RE": 2, "ODE": 3}
DYB58 = ("https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=tableCode:58;countryCode:{m49}"
         "&DataMartId=POP&Format=csv")
DYB = ("https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=tableCode:{code};countryCode:{m49}"
       "&DataMartId=POP&Format=csv")
OPENSTAT = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/1A/VS/BI/"
OPENSTAT_TABLES = {2023: "0301A1ABIA8.px", 2024: "0081A1ABIC5.px"}  # births by age group of mother and birth order
PSA_2019 = data_dir("NSO") / "phl" / "psa" / "psa_2019_tables_1-8.xlsx"  # Table 1-8 ... Philippines_2019.xlsx, saved by hand
ONE_AGE = data_dir("NSO") / "dom" / "one_1-10-3_births_by_mother_age.xlsx"  # ONE cuadro 1.10.3, saved by hand
DOM_LAST = 2023  # later years are still being registered (ONE cuadro 1.10.4)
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


def dyb_rows(m49, code):
    """UN Demographic Yearbook records by year of occurrence, latest source year: (year, age, order, births).
    Table 58 is births by age of mother and birth order, 260 by age of mother and sex (both sexes kept)."""
    z = zipfile.ZipFile(cached(f"dyb{code}_{m49}.zip", DYB.format(code=code, m49=m49)))
    d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), dtype=str, on_bad_lines="skip")
    d = d[pd.to_numeric(d.Year, errors="coerce").notna() & (d.Area == "Total")
          & (d["Record Type"] == "Data tabulated by year of occurrence")].copy()
    if "Sex" in d:
        d = d[d.Sex == "Both Sexes"]
    d = d.rename(columns={"Age of mother": "Age"}).assign(order=d.get("Birth order", "Total"))
    d = d.assign(year=d.Year.astype(int), births=d.Value.astype(float), src=d["Source Year"].astype(int))
    d = d.sort_values("src").drop_duplicates(["year", "Age", "order"], keep="last")
    return d.rename(columns={"Age": "age"})[["year", "age", "order", "births"]]


def wide_rows(year, table):
    """(year, age, order, births) from a table with a row per age group and columns Total, First, Second, ... Not Stated."""
    t = table.set_index(table.columns[0])
    return pd.DataFrame([(year, str(a), str(o), float(v)) for a, r in t.iterrows() for o, v in r.items() if pd.notna(v)],
                        columns=["year", "age", "order", "births"])


def age_group(label):
    s = label.strip().lower()
    if s == "total":
        return "total"
    if s.startswith(("unknown", "not stated")):
        return "unknown"
    if s.startswith("under"):
        return GROUPS[0]
    m = re.match(r"\d+", s)
    return group_of(int(m.group())) if m else None


def order_of(label):
    s = label.strip().lower()
    return {"total": "total", "first": "1", "second": "2"}.get(s, "unknown" if s.startswith(("unknown", "not stated")) else "3+")


def grouped_births(rows):
    """Births by 5-year group and order (total, 1, 2, 3+) per year: under 15 counts at 15-19, 50+ at 45-49,
    unknown age is spread pro rata over the groups and unknown order pro rata within each group."""
    d = rows.assign(group=rows.age.map(age_group), order=rows.order.map(order_of))
    d = d[d.group.notna() & (d.group != "total")]
    p = d.pivot_table(index=["year", "group"], columns="order", values="births", aggfunc="sum", fill_value=0)
    p = p.reindex(columns=["total", "1", "2", "3+", "unknown"], fill_value=0)
    out = []
    for year, g in p.groupby(level="year"):
        g = g.droplevel("year")
        known = g.drop(index="unknown", errors="ignore")
        if "unknown" in g.index:
            known = known + known.div(known.sum()).fillna(0).mul(g.loc["unknown"], axis=1)
        if known[["1", "2", "3+"]].to_numpy().sum() > 0:
            k = known[["1", "2", "3+"]]
            known[["1", "2", "3+"]] = k.mul(known.total / k.sum(axis=1), axis=0)
        cols = ["total", "1", "2", "3+"] if known["1"].sum() > 0 else ["total"]
        out += [(year, grp, o, known.loc[grp, o]) for grp in known.index for o in cols]
    return pd.DataFrame(out, columns=["year", "group", "order", "births"])


def openstat(table):
    path = RAW / f"psa_{table}.csv"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.post(OPENSTAT + table, json={"query": [], "response": {"format": "csv"}}, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return pd.read_csv(path, encoding="utf-8-sig")


def philippines():
    """Registered births by mother's age group and birth order over UN WPP women. UN Demographic Yearbook
    (table 58 with order; table 260 for 2010, by age only), PSA's 2019 Table 7 (downloaded by hand from
    psa.gov.ph, which blocks scripts) and PSA OpenSTAT for 2023-2024."""
    b58 = dyb_rows(608, 58)
    b260 = dyb_rows(608, 260)
    t7 = pd.read_excel(PSA_2019, sheet_name="Tab 7", header=None)
    t7 = t7.iloc[7:19, :13].dropna(how="all")
    t7.columns = ["age", "Total", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth", "Not Stated"]
    rows = pd.concat([b58, b260[~b260.year.isin(b58.year)], wide_rows(2019, t7),
                      *(wide_rows(y, openstat(t)) for y, t in OPENSTAT_TABLES.items())])
    b = grouped_births(rows[rows.year >= 2005])
    w = women("PHL")
    b["women"] = [w.loc[y].reindex(range(int(g[:2]), int(g[:2]) + 5)).sum() for y, g in zip(b.year, b.group)]
    return pd.DataFrame({"iso": "PHL", "year": b.year, "group": b.group, "order": b.order, "asfr": b.births / b.women,
                         "source": "PSA registered births ÷ UN WPP women"})


def dominican_republic():
    """ONE cuadro 1.10.3, births occurring by mother's age group and year of occurrence, registered by 2025
    (saved by hand: one.gob.do blocks scripts), over UN WPP women. Years still being registered are left out."""
    d = pd.read_excel(ONE_AGE, header=None)
    head = d.index[(d == "15 - 19").any(axis=1)][0]  # the row of age-group labels
    cols = [c for c in d.columns if pd.notna(d.loc[head, c])]
    ycol = cols[0] - 2  # year of occurrence, then the total, then the age groups
    ages = [str(d.loc[head, c]) for c in cols]
    d = d[pd.to_numeric(d[ycol], errors="coerce").between(2000, DOM_LAST)]
    rows = pd.DataFrame([(int(r[ycol]), a, "Total", float(r[c])) for _, r in d.iterrows() for a, c in zip(ages, cols)],
                        columns=["year", "age", "order", "births"])
    rows["age"] = rows.age.str.replace("Menos de 15.*", "Under 15", regex=True).str.replace("No declarada", "Not stated")
    b = grouped_births(rows[rows.year >= 2005])
    w = women("DOM")
    b["women"] = [w.loc[y].reindex(range(int(g[:2]), int(g[:2]) + 5)).sum() for y, g in zip(b.year, b.group)]
    return pd.DataFrame({"iso": "DOM", "year": b.year, "group": b.group, "order": b.order, "asfr": b.births / b.women,
                         "source": "ONE births ÷ UN WPP women"})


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
    a = pd.concat([philippines(), dominican_republic(), cuba(), puerto_rico(), published().query("iso != 'CUB'"), *map(hfc_country, HFC_ISOS)], ignore_index=True)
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
    print(o[o.index.get_level_values(1).isin([2009, 2010, 2011, 2019, 2024])].round(3).to_string())
    for iso in HFC_ISOS:  # series breaks: a different source in 2010 and 2019
        s = t[(t.iso == iso) & t.year.isin([2005, 2010, 2019])].set_index("year").source.to_dict()
        if len(set(s.values())) > 1:
            print(iso, s)


if __name__ == "__main__":
    main()
