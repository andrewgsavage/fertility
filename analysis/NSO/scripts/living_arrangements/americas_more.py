"""People aged 25-39 by living arrangement and education in Canada, Ecuador, Guatemala, Honduras and Puerto Rico, from open microdata.
by_education.py uses these readers; `--check` prints the quality checks for one year of each.

  Canada       census public-use files, individuals, 2011 (National Household Survey), 2016 and 2021, 2.7% of the population
               https://www150.statcan.gc.ca/n1/pub/98m0001x/2023001/{nhs11_ind_99m0001x_part_enm11,cen16_ind_98m0001x_part_rec16,
               cen21_ind_98m0001x_part_rec21}.zip (saved as nhs11_ind, cen16_ind, cen21_ind)
               CFSTAT: 1, 2 in a couple, 4, 5 child of a couple or lone parent, 6 alone; 2, 3 with children of any age.
               HDGREE: 2 to 5 medium (high school, trades, college under a year), 6 to 13 high (college of a year or more, university)
  Ecuador      INEC ENEMDU, December 2014-2019, all months 2021-2025  https://www.ecuadorencifras.gob.ec/documentos/web-inec/EMPLEO/
               medium = 6 years of secundaria or 3 of bachillerato, or tertiary study without a degree; high = degree (P12A) or postgraduate
  Guatemala    INE ENEI, 2010-2019 and 2021, rounds of a year together  https://datos.ine.gob.gt/dataset  (group "empleo")
               No education level in the 2012 file. medium = second year of diversificado (grade 5 or more); high = 4 years of university
  Honduras     INE EPHPM, 2008-2011, 2018, 2019, 2021-2025  https://ine.gob.hn/
               medium = 2 years of diversificado; high = 4 years of university or 2 of other tertiary. Students have no completed level,
               so they count by the level they attend: tertiary as medium, postgraduate as high, anything else as low
  Puerto Rico  Community Survey 1-year PUMS, years pooled in threes  https://www2.census.gov/programs-surveys/acs/data/pums/<year>/1-Year/csv_ppr.zip
               by_education.us reads it
Ecuador, Guatemala and Honduras: partner and parents by latam_other's relationship rules. Ecuador's parents code includes parents-in-law.
"""

import io
import os
import re
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

import latam_other as lat

ROOT = lat.ROOT
num = lat.num
CANADA = {2011: "nhs11_ind", 2016: "cen16_ind", 2021: "cen21_ind"}
ECU_REL = {1: "head", 2: "spouse", 3: "child", 4: "inlaw", 5: "grandchild", 6: "parent", 8: "domestic"}
GTM_REL = {1: "head", 2: "spouse", 3: "child", 4: "inlaw", 5: "grandchild", 6: "parent", 8: "sibling", 11: "domestic"}
HND_REL = {1: "head", 2: "spouse", 3: "child", 4: "child", 5: "parent", 6: "sibling", 7: "inlaw", 10: "domestic"}
# Years put together under one, where a year has about 100 people or fewer with tertiary education
HONDURAS = {2008: [2008, 2009], 2010: [2010, 2011], 2018: [2018, 2019], 2021: [2021, 2022], 2024: [2023, 2024, 2025]}
GUATEMALA = {2010: [2010, 2011], **{y: [y] for y in (*range(2013, 2020), 2021)}}
# Cut at 2010, when the weights moved to the 2010 census: men aged 25-34 fell by 14% and their share with a partner rose by 13 points in a year
PUERTO_RICO = {2009: [2008, 2009], 2011: [2010, 2011, 2012], 2014: [2013, 2014, 2015], 2018: [2016, 2017, 2018, 2019], 2023: [2021, 2022, 2023, 2024]}


def canada(y):
    """AGEGRP 9-11 (25-39), one row a person: sex, age, edu, w, cat, kid."""
    path = ROOT / "can" / f"{CANADA[y]}.zip"
    names = zipfile.ZipFile(path).namelist()
    syntax = next(n for n in names if n.lower().endswith(".sps") and "English" in n)
    text = zipfile.ZipFile(path).read(syntax).decode("latin-1").upper()
    sex = "GENDER" if y == 2021 else "SEX"
    pos = {}
    for v in ("AGEGRP", sex, "CFSTAT", "HDGREE", "WEIGHT"):
        m = re.search(rf"\b{v}\s+(\d+)(?:\s*-\s*(\d+))?\b", text)
        pos[v] = (int(m[1]), int(m[2] or m[1]) - int(m[1]) + 1)
    data = next(n for n in names if n.lower().endswith(".dat"))
    with zipfile.ZipFile(path).open(data) as f:
        a, n = pos["AGEGRP"]
        t = lat.fixed((line for line in f if line[a - 1:a - 1 + n].strip() in (b"9", b"10", b"11", b"09")), pos)
    c, h = num(t.CFSTAT), num(t.HDGREE)
    return pd.DataFrame({"sex": num(t[sex]).map({1: 2, 2: 1}), "age": num(t.AGEGRP).map({9: "25-29", 10: "30-34", 11: "35-39"}),
                         "edu": lat.level(h.where(h.between(1, 13)), [2, 3, 4, 5], list(range(6, 14))), "w": num(t.WEIGHT),
                         "cat": c.map({1: "partner", 2: "partner", 4: "parents", 5: "parents", 6: "alone"}).fillna("other"), "kid": c.isin([2, 3])})


def read_sav(z, name, use):
    import pyreadstat
    tmp = ROOT / f"tmp_{os.getpid()}.sav"
    tmp.write_bytes(z.read(name))
    try:
        have = {c.upper(): c for c in pyreadstat.read_sav(tmp, metadataonly=True)[1].column_names}
        d = pyreadstat.read_sav(tmp, usecols=[have[c] for c in use if c in have], apply_value_formats=False)[0]
    finally:
        tmp.unlink()
    return d.rename(columns=str.upper)


def read_csv(f, use):
    raw = f.read()
    sep = max(",;\t", key=raw[:3000].split(b"\n")[0].decode("latin-1").count)
    clean = lambda c: re.sub(r"\W", "", c.upper().replace("Ï»¿", ""))
    t = pd.read_csv(io.BytesIO(raw), sep=sep, dtype=str, encoding="latin-1", usecols=lambda c: clean(c) in use)
    return t.rename(columns=clean)


def people(hh, sex, age, w, rel, mar, edu):
    d = pd.DataFrame({"hh": hh, "sex": sex, "age": age, "w": w, "rel": rel.fillna("other"), "mar": mar, "edu": edu})
    d["partner"], d["parent"] = lat.rule_partner(d), lat.rule_parents(d)
    heads = (d.rel == "head").groupby(d.hh).sum()
    out = lat.finish(d)
    out.attrs["one_head"] = 100 * (heads == 1).mean()
    return out


def key(t, cols):
    k = t[cols[0]].astype(str)
    for c in cols[1:]:
        k = k + "/" + t[c].astype(str)
    return k


def ecuador(y):
    z = zipfile.ZipFile(ROOT / "ecu" / f"{y}.zip")
    place = ["CIUDAD", "ZONA", "SECTOR", "PANELM", "VIVIENDA", "HOGAR"] if y < 2018 else ["ID_HOGAR"] + (["MES"] if y > 2020 else [])
    use = ["P02", "P03", "P04", "P06", "P10A", "P10B", "P12A", "FEXP", *place]
    name = max((n for n in z.namelist() if re.search(r"15anios|completa|persona", n.lower()) and n.lower().endswith((".csv", ".sav"))),
               key=lambda n: z.getinfo(n).file_size)
    t = read_sav(z, name, use) if name.lower().endswith(".sav") else read_csv(z.open(name), use)
    v = lambda c: num(t[c].astype(str).str.replace(",", "."))
    lev, years = v("P10A"), v("P10B")
    degree = lev.eq(10) | (lev.isin([8, 9]) & v("P12A").eq(1))
    upper = lev.isin([8, 9]) | (lev.eq(6) & years.ge(6)) | (lev.eq(7) & years.ge(3))
    edu = pd.Series(np.select([lev.isna(), degree, upper], [None, "high", "medium"], "low"), index=t.index)
    return people(key(t, place), v("P02"), v("P03").where(lambda a: a < 99), v("FEXP"), v("P04").map(ECU_REL), v("P06").isin([1, 5]), edu)


def guatemala(y):
    parts = []
    for path in sorted((ROOT / "gtm").glob(f"{y}_*personas.csv")):
        names = {2010: ("NUM_HOG", "PPA03", "PPA04", "PPA06", "PPA10"), 2011: ("FORMULARIO", "SEXO", "EDAD", "PPA06", "PPA10")}
        t = read_csv(open(path, "rb"), {"NUM_HOG", "NUM_HOGAR", "NUMHOG", "FORMULARIO", "FACTOR", "FACTOR_EXP", "FACTOR_EXPANSION", "SEXO", "EDAD", "PPA02",
                                        "PPA03", "PPA04", "PPA05", "PPA06", "PPA09", "PPA10", "P03A05A", "P03A05B", "PO3A05A", "PO3A05B"})
        hh, sex, age, rel, mar = names.get(y, (next((c for c in t if c.startswith("NUM")), None), "PPA02", "PPA03", "PPA05", "PPA09"))
        w = next(c for c in t if c.startswith("FACTOR"))
        lev, grade = (num(t[next(c for c in t if c.endswith(s))]) for s in ("3A05A", "3A05B"))
        second = 2 if y == 2011 else 5  # the 2011 file numbers the grades of diversificado from 1, the others from 4
        edu = np.select([lev.isna(), lev.ge(6) | (lev.eq(5) & grade.ge(4)), lev.eq(5) | (lev.eq(4) & grade.ge(second))], [None, "high", "medium"], "low")
        parts.append(people(path.stem + "/" + t[hh], num(t[sex]), num(t[age]), num(t[w].str.replace(",", ".")), num(t[rel]).map(GTM_REL),
                            num(t[mar]).isin([1, 2]), pd.Series(edu, index=t.index)))
    out = pd.concat(parts, ignore_index=True)
    out["w"] /= len(parts)
    out.attrs["one_head"] = min(p.attrs["one_head"] for p in parts)
    return out


# Level completed, its last grade, and the level attended now: names change between years
HND_ED = {2008: ("P05", "P08", "P11"), 2009: ("P105", "P108", "P111"), 2018: ("CP407", "CP410", "CP412"), 2019: ("CP407", "CP410", "CP412"), 2021: ("CP407", "CP410", "CP412")}


def honduras(y):
    z = zipfile.ZipFile(ROOT / "hnd" / ("2001_2011.zip" if y <= 2011 else f"{y}.zip"))
    name = next(n for n in z.namelist() if n.lower().endswith(".sav") and (y > 2011 or str(y) in n.split("/")[-1]))
    level_, grade_, now_ = HND_ED.get(y, ("ED05", "ED08", "ED10"))
    place = {2021: ["BOLETA"], 2023: ["ID"], 2024: ["HOGAR"]}.get(y, ["HOGAR", "NUM_HOG"])
    t = read_sav(z, name, {"RELA_J", "SEXO", "C03", "EDAD", "CIVIL", "EST_CIVIL", "FACTOR", level_, grade_, now_, *place})
    place = [c for c in place if c in t]
    t = t[num(t.RELA_J) != 11].reset_index(drop=True)  # contributors who live elsewhere
    lev, grade, now = num(t[level_]), num(t[grade_]), num(t[now_]) if now_ in t else pd.Series(np.nan, index=t.index)
    if y < 2023:
        upper, other, uni, post = [6], [7, 8], [9], [10]
    else:
        upper, other, uni, post = [5], [6, 7], [8], [9, 10, 11]
    lev, now = lev.where(lev < (11 if y < 2023 else 99)), now.where(now < (11 if y < 2023 else 99))
    high = lev.isin(post) | now.isin(post) | (lev.isin(uni) & grade.ge(4)) | (lev.isin(other) & grade.ge(2))
    medium = lev.isin(other + uni) | now.isin(other + uni) | (lev.isin(upper) & grade.ge(2))
    edu = pd.Series(np.select([lev.isna() & now.isna(), high, medium], [None, "high", "medium"], "low"), index=t.index)
    civil = num(t["CIVIL" if "CIVIL" in t else "EST_CIVIL"])
    return people(key(t, place), num(t["SEXO" if "SEXO" in t else "C03"]), num(t.EDAD), num(t.FACTOR), num(t.RELA_J).map(HND_REL), civil.isin([1, 6]), edu)


if __name__ == "__main__":
    for fn, y in ((ecuador, 2014), (ecuador, 2018), (guatemala, 2010), (guatemala, 2011), (guatemala, 2021), (honduras, 2008), (honduras, 2009), (honduras, 2010), (honduras, 2011), (honduras, 2018), (honduras, 2019), (honduras, 2021), (honduras, 2022), (honduras, 2023),
                  (honduras, 2024), (honduras, 2025)):
        if len(sys.argv) > 2 and fn.__name__ != sys.argv[2]:
            continue
        try:
            d = fn(y)
        except Exception as e:  # show every year's problem in one run
            print(fn.__name__, y, "FAILED", type(e).__name__, str(e)[:200])
            continue
        a = d[d.age.between(25, 34)]
        cat = pd.Series(lat.categories(a), index=a.index)
        print(fn.__name__, y, len(a), "aged 25-34;", f"{d.attrs['one_head']:.1f}% of households have one head; no education {100 * a.edu.isna().mean():.1f}%;",
              (100 * a.groupby(["sex", cat]).w.sum() / a.groupby("sex").w.sum()).round(1).to_dict(), a.groupby(["sex", "edu"]).size().to_dict(), flush=True)
