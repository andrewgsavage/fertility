"""Living arrangements of young adults in Latin America, from open household-survey microdata:
Brazil, Mexico, Chile, Argentina, Colombia, Peru. Men and women separately, weighted.

The four categories follow analysis/NSO/scripts/living_arrangements_nso.py:
  partner  a spouse or cohabiting partner is a member of the same household
  parents  a parent is in the household, no partner
  alone    one-person household
  other    everyone else (lone parents, relatives, sharers, live-in domestic workers)
The surveys cover private households only: barracks, prisons and student residences are outside the base.

Sources, and how a partner (P) and a parent (R) in the home are identified:
  Brazil     IBGE PNAD 2004-2011 (persons file, reweighted 2001-2012 release) and PNAD Continua, first visit, 2012-
             https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_anual/microdados/
             https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/Anual/Microdados/Visita/Visita_1/
             PNAD: P = reference person and spouse of the same family (V0402, V0403: a couple living with
             relatives is its own family); R = mother in the home (V0406) or child of the reference person.
             PNADC: relationship to the head only (V2005), so P and R by the relationship rules below.
  Mexico     INEGI ENIGH 2008-2024, every two years; construction "NCV" to 2014, "nueva serie" from 2016
             https://www.inegi.org.mx/programas/enigh/nc/2024/
             P and R = person numbers of partner, mother and father. 2008 has none: relationship rules + edocony.
  Chile      Ministerio de Desarrollo Social, CASEN 2006, 2009, 2011, 2013, 2015, 2017, 2022, 2024
             https://observatorio.ministeriodesarrollosocial.gob.cl/encuesta-casen
             P = head and spouse of the same family nucleus (nucleo, pco2); R = relationship rules.
             The 2020 survey was by telephone with a short form and isn't used.
  Argentina  INDEC EPH, third quarter (second quarter in 2014); 31 urban areas, no third quarter in 2007 and 2015
             https://www.indec.gob.ar/indec/web/Institucional-Indec-BasesDeDatos
             P = relationship rules + marital status CH07 (in a union, married); R = relationship rules.
  Colombia   DANE GEIH, July-September, 2010-2024 without 2021 (downloaded by
             colombia_fertility_by_education.py) https://microdatos.dane.gov.co/index.php/catalog/819
             As Argentina, with P6070 and the relationship codes of the older form in every year.
  Peru       INEI ENAHO module 200, 2008- , usual residents
             https://proyectos.inei.gob.pe/iinei/srienaho/descarga/CSV/966-Modulo02.zip
             As Argentina, with P209. The family nuclei (P203A, P203B) give the same shares within about a
             point but are missing for many people in 2020, so they are used only as a check.

Relationship rules (rule_partner, rule_parents), used where there is no person number:
  partner  head: a spouse is listed; spouse: yes; son- or daughter-in-law: yes if a child of the head is there;
           child: with marital status, in a union and a child-in-law (or, if the code doesn't exist, another
           person in a union) is there; without it, the child closest in age to each child-in-law, opposite sex first;
           others: in a union and another such person in a union is there; never where there's no marital status.
  parents  child or stepchild of the head; head or sibling with the head's parent there; grandchild with a child
           or child-in-law of the head at least 15 years older there.
`--check` compares the rules with the person numbers in surveys that have them.

    pixi run python analysis/NSO/scripts/living_arrangements/latam_other.py [--check]

Writes analysis/NSO/outputs/living_arrangements_latam_other.csv. Person extracts are cached beside the downloads.
"""

import io
import re
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

from common.dbf import read_dbf
from common.paths import data_dir, outputs_dir

ROOT = data_dir("NSO") / "living_arrangements"
OUT = outputs_dir("NSO") / "living_arrangements_latam_other.csv"
CATS = ["partner", "parents", "alone", "other"]
BANDS = {"18-24": (18, 24), "20-24": (20, 24), "25-29": (25, 29), "30-34": (30, 34), "35-39": (35, 39),
         "25-34": (25, 34)}
MIN_CELL = 300  # single years of age are written only where every cell of the country has this many people


def get(url, path):
    """Download with curl (INEI's certificate chain fails in requests); skip if the file is there."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".part")
        subprocess.run(["curl.exe", "-sfL", "--retry", "3", "-A", "Mozilla/5.0", "-o", str(tmp), url], check=True)
        tmp.rename(path)
    return path


def num(s):
    return pd.to_numeric(s, errors="coerce")


# ---------------------------------------------------------------- relationship rules
def rule_parents(d):
    """d: hh, age, rel. rel in head, spouse, child, inlaw (child-in-law), grandchild, parent, sibling, other, domestic."""
    par_there = d.hh.isin(d.hh[d.rel == "parent"])
    gen = d[d.rel.isin(["child", "inlaw"])].groupby("hh").age.max()
    gap = d.hh.map(gen) - d.age
    return (d.rel == "child") | (d.rel.isin(["head", "sibling"]) & par_there) | ((d.rel == "grandchild") & (gap >= 15))


def rule_partner(d, inlaw_code=True):
    """d: hh, age, sex, rel, mar (in a union: True/False, or all NaN if not asked)."""
    has = {r: d.hh.isin(d.hh[d.rel == r]) for r in ("spouse", "child", "inlaw")}
    out = ((d.rel == "head") & has["spouse"]) | (d.rel == "spouse") | ((d.rel == "inlaw") & has["child"])
    if d.mar.isna().all():
        kids = d[(d.rel == "child") & (d.age >= 14) & has["inlaw"]]
        by = {h: list(zip(g.index, g.age, g.sex)) for h, g in kids.groupby("hh")}
        hit = []
        for h, age, sex in d.loc[(d.rel == "inlaw") & has["child"], ["hh", "age", "sex"]].itertuples(index=False):
            left = by.get(h)
            if left:
                best = min(left, key=lambda k: (k[2] == sex, abs(k[1] - age)))
                left.remove(best)
                hit.append(best[0])
        return out | d.index.isin(hit)
    mar = d.mar.astype(bool)
    rest = mar & ~d.rel.isin(["head", "spouse", "domestic"])
    if inlaw_code:
        out |= (d.rel == "child") & mar & has["inlaw"]
        rest &= ~d.rel.isin(["child", "inlaw"])
    return out | (rest & (d.hh.map(rest.groupby(d.hh).sum()) >= 2))


def finish(d):
    d = d.reset_index(drop=True)
    d["size"] = d.groupby("hh").hh.transform("size")
    keep = ["sex", "age", "w", "rel", "partner", "parent", "size"] + [c for c in ("rpartner", "rparent", "pid", "edu", "kid") if c in d]
    d = d[d.age.between(18, 39) & d.sex.isin([1, 2]) & (d.w > 0)][keep].copy()
    for c in keep:
        if d[c].dtype == bool:
            d[c] = d[c].astype(int)
    return d


def pairs(hh, nuc, role):
    """True for the head (1) and spouse (2) of a nucleus that has both."""
    k = hh.astype(str) + "/" + nuc.astype(str)
    return (role.eq(1) & k.isin(k[role.eq(2)])) | (role.eq(2) & k.isin(k[role.eq(1)]))


def level(codes, medium, high):
    """Education completed, from a survey's codes: high (tertiary), medium (upper secondary), low; None if not stated.
    Used by living_arrangements_by_education.py, which also uses kid: has a child under 18 in the home."""
    return pd.Series(np.select([codes.isna(), codes.isin(high), codes.isin(medium)], [None, "high", "medium"], "low"), index=codes.index)


def nucleus_kid(hh, nuc, role, children, age):
    """Head or partner of a family nucleus that has a child under 18."""
    k = hh.astype(str) + "/" + nuc.astype(str)
    return role.isin([1, 2]) & k.isin(k[role.isin(children) & (age < 18)])


# ---------------------------------------------------------------- Brazil
PNAD_DIR = ("https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_anual/"
            "microdados/")
PNAD = {2004: "PNAD_reponderado_2004", 2006: "PNAD_reponderado_2006", 2008: "PNAD_reponderado_2008",
        2009: "PNAD_reponderado_2009_20171228", 2011: "PNAD_reponderado_2011_20150814",
        2012: "PNAD_reponderado_2012_20150814"}
PNADC_DIR = ("https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/"
             "Anual/Microdados/Visita/Visita_1/Dados/")
PNADC = {2012: "20250822", 2014: "20250822", 2016: "20250822", 2018: "20250822", 2019: "20250822",
         2022: "20250822", 2023: "20250822", 2024: "20251119", 2025: "20260923"}


def fixed(f, cols):
    """Columns of a fixed-width file: {name: (1-based start, width)}."""
    rows = {k: [] for k in cols}
    for line in f:
        for k, (a, n) in cols.items():
            rows[k].append(line[a - 1:a - 1 + n])
    return pd.DataFrame(rows).apply(lambda s: s.str.decode("latin-1").str.strip())


def bra_pnad(y):
    z = zipfile.ZipFile(get(PNAD_DIR + f"reponderacao_2001_2012/{PNAD[y]}.zip",
                            ROOT / "bra" / f"{PNAD[y].replace('reponderado_', '')}.zip"))
    names = [n for n in z.namelist() if n.lower().endswith(".txt")]
    layout = z.read(next(n for n in names if re.search(r"input[ _]pes\d{4}", n.lower()))).decode("latin-1")
    pos = {m[2].upper(): (int(m[1]), int(m[3])) for m in re.finditer(r"@0*(\d+)\s+(V\w+)\s+\$?(\d+)\.", layout)}
    cols = {k: pos[k] for k in ("V0102", "V0103", "V0302", "V8005", "V0401", "V0402", "V0403", "V0406", "V4729", "V4745") if k in pos}
    with z.open(next(n for n in names if re.search(r"/pes\d{4}\.txt$", n.lower()))) as f:
        t = fixed(f, cols)
    d = pd.DataFrame({"hh": t.V0102 + t.V0103, "sex": num(t.V0302).map({2: 1, 4: 2}), "age": num(t.V8005),
                      "w": num(t.V4729)})
    d["rel"] = num(t.V0401).map({1: "head", 2: "spouse", 3: "child", 7: "domestic", 8: "domestic"}).fillna("other")
    fam = num(t.V0402)
    d["partner"] = pairs(d.hh, t.V0403, fam)
    d["parent"] = t.V0406.eq("2") | fam.eq(3) | d.rel.eq("child")
    if "V4745" in t:  # from 2007
        d["edu"] = level(num(t.V4745).where(lambda c: c < 8), [5, 6], [7])
    d["kid"] = nucleus_kid(d.hh, t.V0403, fam, [3], d.age)
    return finish(d)


V2005 = {1: "head", 2: "spouse", 3: "spouse", 4: "child", 5: "child", 6: "child", 7: "inlaw", 8: "parent",
         10: "grandchild", 11: "grandchild", 12: "sibling", 18: "domestic", 19: "domestic"}


def bra_pnadc(y):
    name = f"PNADC_{y}_visita1_{PNADC[y]}.zip"
    path = get(PNADC_DIR + name, ROOT / "bra" / name)  # about 180 MB; deleted once the extract is written
    z = zipfile.ZipFile(path)
    layouts = (ROOT / "bra").glob("input_PNADC_*.txt")
    layout = next(p for p in layouts if f"PNADC_{'2012_a_2014' if y <= 2014 else y}_" in p.name).read_text("latin-1")
    m = re.search(r"@0*(\d+)\s+VD3004\s+\$?(\d+)\.", layout)
    education = (int(m[1]), int(m[2]))
    cols = {"UPA": (12, 9), "V1008": (28, 2), "V1014": (30, 2), "V1032": (58, 15), "V2005": (92, 2),
            "V2007": (94, 1), "V2009": (103, 3), "VD3004": education}
    with z.open(next(n for n in z.namelist() if n.lower().endswith(".txt"))) as f:
        t = fixed(f, cols)
    z.close()
    d = pd.DataFrame({"hh": t.UPA + t.V1008 + t.V1014, "sex": num(t.V2007), "age": num(t.V2009), "w": num(t.V1032)})
    d["rel"] = num(t.V2005).map(V2005).fillna("other")
    d["mar"] = np.nan
    d["partner"], d["parent"] = rule_partner(d), rule_parents(d)
    d["edu"] = level(num(t.VD3004), [5, 6], [7])
    out = finish(d)
    out.attrs["delete"] = path
    return out


# ---------------------------------------------------------------- Mexico
ENIGH = "https://www.inegi.org.mx/contenidos/programas/enigh/nc/"


def enigh_rel(p):
    out = pd.Series("other", index=p.index)
    h = p // 100
    out[h == 1], out[h == 2], out[h == 3], out[h == 4] = "head", "spouse", "child", "domestic"
    for code, r in {601: "parent", 602: "parent", 603: "sibling", 604: "sibling", 605: "sibling", 609: "grandchild",
                    610: "grandchild", 617: "inlaw"}.items():
        out[p == code] = r
    return out


def mex(y):
    def table(kind):
        if y <= 2014:
            n = {"p": "poblacion", "c": "concentrado"}[kind]
            path = get(f"{ENIGH}{y}/microdatos/ncv_{n}_{y}_concil_2010_csv.zip", ROOT / "mex" / f"ncv_{n}_{y}.zip")
        else:
            n = {"p": "poblacion", "c": "concentradohogar"}[kind]
            path = get(f"{ENIGH}{y}/microdatos/enigh{y}_ns_{n}_csv.zip",
                       ROOT / "mex" / (f"enigh{y}_ns_{n}_csv.zip" if kind == "p" else f"enigh{y}_{n}.zip"))
        z = zipfile.ZipFile(path)
        n = next(m for m in z.namelist() if m.lower().endswith(".csv"))
        t = pd.read_csv(z.open(n), dtype=str, encoding="latin-1", usecols=lambda c: re.sub(r"\W", "", c.lower()) in USE)
        t.columns = [re.sub(r"\W", "", c.lower()).replace("ï", "") for c in t.columns]
        return t

    USE = {"folioviv", "ïfolioviv", "foliohog", "numren", "parentesco", "sexo", "edad", "madre_hog", "padre_hog", "pareja_hog", "id_madre",
           "id_padre", "id_pareja", "edocony", "edo_conyug", "factor", "factor_hog", "nr_madre", "nr_padre",
           "madre_id", "padre_id", "nivelaprob", "gradoaprob", "antec_esc"}
    t = table("p")
    t["hh"] = t.folioviv.str.strip().str.lstrip("0") + "-" + t.foliohog.str.strip()
    if "factor" not in t:
        c = table("c")
        c["hh"] = c.folioviv.str.strip().str.lstrip("0") + "-" + c.foliohog.str.strip()
        t["factor"] = t.hh.map(c.set_index("hh")[[k for k in c if k.startswith("factor")][0]])
        assert t.factor.notna().all(), f"ENIGH {y}: households without a weight"
    t = t.rename(columns={"id_madre": "madre_hog", "id_padre": "padre_hog", "id_pareja": "pareja_hog",
                          "edocony": "edo_conyug"})
    d = pd.DataFrame({"hh": t.hh, "sex": num(t.sexo), "age": num(t.edad), "w": num(t.factor)})
    d["pid"] = t.hh + "-" + num(t.numren).astype(int).astype(str)
    d["rel"] = enigh_rel(num(t.parentesco).fillna(0).astype(int))
    d["mar"] = num(t.edo_conyug).isin([1, 2])  # lives with partner in a union; married
    d["rpartner"], d["rparent"] = rule_partner(d), rule_parents(d)
    if "pareja_hog" in t:
        d["partner"] = num(t.pareja_hog).eq(1)
        d["parent"] = num(t.madre_hog).eq(1) | num(t.padre_hog).eq(1)
    else:
        d["partner"], d["parent"] = d.rpartner, d.rparent
        d = d.drop(columns=["rpartner", "rparent"])
    if "nivelaprob" in t:
        lev, grade, before = num(t.nivelaprob), num(t.gradoaprob), num(t.antec_esc)
        high = lev.isin([8, 9]) | (lev.eq(7) & (grade >= 4)) | (lev.isin([5, 6]) & before.ge(3) & (grade >= 2))
        medium = lev.eq(7) | (lev.eq(4) & (grade >= 3)) | (lev.isin([5, 6]) & (before.ge(3) | (grade >= 3)))
        d["edu"] = np.select([lev.isna(), high, medium], [None, "high", "medium"], "low")
        young = t[d.age < 18]
        ids = [num(young["nr_" + p if "nr_" + p in t else p + "_id"]) for p in ("madre", "padre")]
        d["kid"] = d.pid.isin(pd.concat([young.hh[i.notna()] + "-" + i.dropna().astype(int).astype(str) for i in ids]))
    return finish(d)


# ---------------------------------------------------------------- Chile
CASEN = "https://observatorio.ministeriodesarrollosocial.gob.cl/storage/docs/casen/"
PCO_OLD = {1: "head", 2: "spouse", 3: "child", 4: "child", 5: "child", 6: "parent", 8: "inlaw", 9: "grandchild",
           10: "sibling", 14: "domestic"}
PCO_NEW = {1: "head", 2: "spouse", 3: "spouse", 4: "child", 5: "child", 6: "child", 7: "parent", 9: "inlaw",
           10: "grandchild", 11: "sibling", 15: "domestic"}


def chl(y):
    if y <= 2017:
        path = get(f"{CASEN}{y}/casen_{y}.dta.zip", ROOT / "chl" / f"casen_{y}.dta.zip")
        z = zipfile.ZipFile(path)
        src = z.open(next(n for n in z.namelist() if n.endswith(".dta") and "MACOSX" not in n))
    else:
        path = get(f"{CASEN}{y}/casen_{y}.dta", ROOT / "chl" / f"casen_{y}.dta")  # 0.5 and 1.6 GB; deleted after use
        src = path
    cols = ["folio", "pco1", "nucleo", "pco2", "sexo", "edad", "ecivil", "expr"] + (["h5_10"] if y >= 2022 else [])
    # 2006 and 2009 folios repeat across areas, so the dwelling id is part of the household key
    cols += ["id_vivienda", "educc"]
    with pd.read_stata(src, columns=cols, convert_categoricals=False, chunksize=20000) as r:
        t = pd.concat(r, ignore_index=True)
    d = pd.DataFrame({"hh": t.id_vivienda.astype(str) + "/" + t.folio.astype(str), "sex": t.sexo, "age": t.edad,
                      "w": t.expr.astype(float)})
    new = y >= 2015
    d["rel"] = t.pco1.map(PCO_NEW if new else PCO_OLD).fillna("other")
    d["mar"] = t.ecivil.isin([1, 2, 3] if new else [1, 2])
    role = t.pco2.replace({3: 2}) if new else t.pco2.where(t.pco2 <= 2)
    d["partner"], d["parent"] = pairs(d.hh, t.nucleo, role), rule_parents(d)
    d["rpartner"] = rule_partner(d)
    d["edu"] = level(t.educc.where(t.educc.between(0, 6)), [4, 5], [6])
    d["kid"] = nucleus_kid(d.hh, t.nucleo, role if new else t.pco2, [4, 5, 6] if new else [3, 4, 5], d.age)
    if y >= 2022:
        d["rparent"] = d.parent | t.h5_10.eq(1)  # asked only of some people; kept to check the rules
    out = finish(d)
    if y >= 2022:
        out.attrs["delete"] = path
    return out


# ---------------------------------------------------------------- Argentina
EPH = "https://www.indec.gob.ar/ftp/cuadros/menusuperior/eph/"
CH03 = {1: "head", 2: "spouse", 3: "child", 4: "inlaw", 5: "grandchild", 6: "parent", 8: "sibling"}


def arg_quarter(y, q):
    """Path of one quarter's file. The third quarters from 2016 have shorter names, kept from the first download."""
    if y <= 2014:
        n = f"t{q}{y % 100:02d}_dbf.zip"
        return get(EPH + n, ROOT / "arg" / n)
    n = f"EPH_usu_{q}_Trim_{y}_txt.zip"
    n = {(2016, 2): "EPH_usu_2doTrim_2016_txt.zip", (2016, 3): "EPH_usu_3erTrim_2016_txt.zip",
         (2016, 4): "EPH_usu_4toTrim_2016_txt.zip", (2017, 1): "EPH_usu_1er_Trim_2017_txt.zip"}.get((y, q), n)
    return get(EPH + n, ROOT / "arg" / (f"EPH_{y}.zip" if q == 3 else n))


def arg_raw(y, use, q=None):
    """Columns of the individual file as stripped text; those a year's file lacks are left out.
    q: quarter; the living-arrangements series uses the third (the second in 2014)."""
    q = q or (2 if y == 2014 else 3)
    path = arg_quarter(y, q)
    if y <= 2014:
        z = zipfile.ZipFile(path)
        tmp = ROOT / "arg" / f"tmp_{y}_{q}.dbf"
        tmp.write_bytes(z.read(next(m for m in z.namelist() if m.lower().startswith("ind") and m.lower().endswith("dbf"))))
        try:
            raw = read_dbf(tmp, set(use) - ({"PONDIIO"} if y <= 2014 else set()))
            t = pd.DataFrame({k: pd.Series(np.asarray(v)).map(lambda b: b.decode("latin-1") if isinstance(b, bytes) else b)
                              for k, v in raw.items()})
            del raw
        finally:
            tmp.unlink()
    else:
        z = zipfile.ZipFile(path)
        t = pd.read_csv(z.open(next(m for m in z.namelist() if re.search("individual|personas", m.lower()))), sep=";", dtype=str,
                        encoding="latin-1", usecols=use)
    return t.apply(lambda s: s.astype(str).str.strip())


def arg(y, q=None):
    t = arg_raw(y, ["CODUSU", "NRO_HOGAR", "COMPONENTE", "CH03", "CH04", "CH06", "CH07", "PONDERA", "NIVEL_ED"], q)
    d = pd.DataFrame({"hh": t.CODUSU + "/" + t.NRO_HOGAR, "sex": num(t.CH04), "age": num(t.CH06), "w": num(t.PONDERA)})
    d["pid"] = d.hh + "/" + num(t.COMPONENTE).astype(int).astype(str)
    d["rel"] = num(t.CH03).map(CH03).fillna("other")
    d["mar"] = num(t.CH07).isin([1, 2])
    d["partner"], d["parent"] = rule_partner(d), rule_parents(d)
    d["edu"] = level(num(t.NIVEL_ED).where(lambda c: c.between(1, 7)), [4, 5], [6])
    return finish(d)


# ---------------------------------------------------------------- Colombia
GEIH = {2010: "765_*", 2011: "755_*", 2012: "760_*", 2013: "761_*", 2014: "756_*", 2015: "762_*", 2016: "757_*",
        2017: "763_*", 2018: "758_*", 2019: "759_*", 2020: "764_*", 2022: "771_*", 2023: "782_*", 2024: "819_*"}
Q3 = ("julio", "agosto", "septiembre")
P6050_OLD = {1: "head", 2: "spouse", 3: "child", 4: "grandchild", 6: "domestic"}
P6050_NEW = {1: "head", 2: "spouse", 3: "child", 8: "grandchild", 10: "domestic"}  # others as in the older form


def members(z, prefix=""):
    for m in z.namelist():
        low = (prefix + m).lower()
        if m.lower().endswith(".zip"):
            if any(q in low for q in Q3):
                yield from members(zipfile.ZipFile(io.BytesIO(z.read(m))), prefix + m + "/")
        elif low.endswith(".csv") and "caracter" in low:
            yield prefix + m, z, m


def col(y):
    use = {"DIRECTORIO", "SECUENCIA_P", "HOGAR", "P6020", "P3271", "P6040", "P6050", "P6070", "P6071", "P6081", "P6083", "P6210", "P6220", "P3042", "P3043",
           "FEX_C", "FEX_C18"}
    parts = []
    for i, path in enumerate(sorted((data_dir("NSO") / "col").glob(GEIH[y]))):
        for name, z, m in members(zipfile.ZipFile(path), path.name.lower() + "/"):
            raw = z.read(m)
            head = raw[:2000].decode("latin-1")
            sep = max([";", ",", "\t"], key=head.count)
            t = pd.read_csv(io.BytesIO(raw), sep=sep, encoding="latin-1", dtype=str,
                            usecols=lambda c: re.sub(r"\W", "", c.upper().replace("Ï", "")) in use)
            t.columns = [re.sub(r"\W", "", c.upper().replace("Ï", "")) for c in t.columns]
            parts.append(t.assign(part=f"{i}-{name.split('/')[-2]}-{len(parts)}"))
    if len(parts) < 3:
        raise RuntimeError(f"GEIH {y}: {len(parts)} July-September person files")
    t = pd.concat(parts, ignore_index=True)
    w = t["FEX_C18"] if "FEX_C18" in t else t["FEX_C"]
    hh = t.part + "/" + t.DIRECTORIO + "/" + t.SECUENCIA_P + "/" + t.HOGAR
    d = pd.DataFrame({"hh": hh, "sex": num(t["P3271"] if "P3271" in t else t["P6020"]), "age": num(t.P6040),
                      "w": num(w.str.replace(",", ".")) / 3})
    d["rel"] = num(t.P6050).map(P6050_NEW if y >= 2022 else P6050_OLD).fillna("other")
    d["mar"] = num(t.P6070).isin([1, 2, 3])
    d["partner"], d["parent"] = rule_partner(d, inlaw_code=False), rule_parents(d)
    new = "P3043" in t
    diploma, lev = num(t["P3043" if new else "P6220"]), num(t["P3042" if new else "P6210"])
    d["edu"] = level(diploma.fillna(0).where(lev.between(1, 13 if new else 6) & diploma.fillna(0).lt(99)),
                     [2, 3, 4] if new else [2], list(range(5, 11)) if new else [3, 4, 5])
    if "P6071" in t:  # person numbers, in the newer form only; kept to check the rules
        d["rpartner"] = num(t.P6071).eq(1)
        d["rparent"] = num(t.P6081).eq(1) | num(t.P6083).eq(1)
    return finish(d)


# ---------------------------------------------------------------- Peru
ENAHO = {2008: 284, 2009: 285, 2010: 279, 2011: 291, 2012: 324, 2013: 404, 2014: 440, 2015: 498, 2016: 546, 2017: 603,
         2018: 634, 2019: 687, 2020: 737, 2021: 759, 2022: 784, 2023: 906, 2024: 966, 2025: 1031}
P203 = {1: "head", 2: "spouse", 3: "child", 4: "inlaw", 5: "grandchild", 6: "parent", 8: "domestic", 11: "sibling"}


def per(y):
    code = ENAHO[y]
    z = zipfile.ZipFile(get(f"https://proyectos.inei.gob.pe/iinei/srienaho/descarga/CSV/{code}-Modulo02.zip",
                            ROOT / "per" / f"{code}-Modulo02.zip"))
    raw = z.read(next(m for m in z.namelist() if m.lower().endswith("200.csv")))
    head = raw[:3000].decode("latin-1").split("\n")[0]
    t = pd.read_csv(io.BytesIO(raw), sep=max([",", ";", "\t"], key=head.count), encoding="latin-1", dtype=str)
    t.columns = [re.sub(r"\W", "", c.lower()) for c in t.columns]
    assert num(t.iloc[:, 0]).mode()[0] == y, f"ENAHO {code}: file is for {t.iloc[0, 0]}, not {y}"
    a, b, c = num(t.p204), num(t.p205), num(t.p206)
    t = t[((a == 1) & (b == 2)) | ((a == 2) & (c == 1))]  # INEI's usual residents
    d = pd.DataFrame({"hh": t.conglome + "/" + t.vivienda + "/" + t.hogar, "sex": num(t.p207), "age": num(t.p208a),
                      "w": num(t.facpob07.str.replace(",", "."))})
    d["pid"] = d.hh + "/" + t.codperso
    d["rel"] = num(t.p203).map(P203).fillna("other")
    d["mar"] = num(t.p209).isin([1, 2])
    d["partner"], d["parent"] = rule_partner(d), rule_parents(d)
    # family nuclei, kept to check the rules; many are missing in 2020
    d["rpartner"] = pairs(d.hh, t.p203a, num(t.p203b)) & num(t.p203a).gt(0)
    d["rparent"] = d.parent | (num(t.p203b).eq(3) & num(t.p203a).gt(0))
    return finish(d)


# ---------------------------------------------------------------- build
SURVEYS = [
    ("Brazil", "bra", bra_pnad, [2004, 2006, 2008, 2009, 2011], "IBGE PNAD microdata",
     {}),
    ("Brazil", "bra_c", bra_pnadc, list(PNADC), "IBGE PNAD Continua microdata, first visit",
     {2012: "PNAD Continua replaces PNAD; partner inferred from relationship to head"}),
    ("Mexico", "mex", mex, list(range(2008, 2025, 2)), "INEGI ENIGH microdata",
     {2010: "partner and parent person numbers from 2010; relationship rules in 2008", 2016: "ENIGH new series"}),
    ("Chile", "chl", chl, [2006, 2009, 2011, 2013, 2015, 2017, 2022, 2024], "MDS CASEN microdata",
     {2022: "2017-census frame; new questions identify couples"}),
    ("Argentina", "arg", arg, [y for y in range(2003, 2026) if y not in (2007, 2015)],
     "INDEC EPH microdata, 31 urban areas", {2014: "second quarter, not third", 2016: "survey relaunched after 2015 gap", 2020: "telephone interviews"}),
    ("Colombia", "col", col, list(GEIH), "DANE GEIH microdata, July-September",
     {2022: "redesigned survey"}),
    ("Peru", "per", per, list(ENAHO), "INEI ENAHO microdata", {2020: "partly by telephone"}),
]


def persons(key, fn, y):
    folder = ROOT / key.split("_")[0]
    cache = folder / f"persons_{key}_{y}.csv.gz"
    if not cache.exists():
        folder.mkdir(parents=True, exist_ok=True)
        d = fn(y)
        d.to_csv(cache, index=False)
        print(f"{key} {y}: {len(d):,} people aged 18-39", flush=True)
        if "delete" in d.attrs:
            d.attrs["delete"].unlink()
    return pd.read_csv(cache)


def categories(d, partner="partner", parent="parent"):
    p, r = d[partner].astype(bool), d[parent].astype(bool)
    return np.select([p, d["size"] == 1, r], ["partner", "alone", "parents"], "other")


def shares(d, cat):
    d = d.assign(cat=cat, sex=d.sex.map({1: "Men", 2: "Women"}))
    groups = [(b, d[d.age.between(*r)]) for b, r in BANDS.items()] + [(str(a), g) for a, g in d.groupby("age")]
    out = []
    for name, g in groups:
        w = g.pivot_table(index="sex", columns="cat", values="w", aggfunc="sum").reindex(columns=CATS).fillna(0)
        w = 100 * w.div(w.sum(axis=1), axis=0)
        out.append(w.assign(age=str(name).replace(".0", ""), n=g.groupby("sex").size()).reset_index())
    return pd.concat(out, ignore_index=True)


def load():
    frames = []
    for country, key, fn, years, source, flags in SURVEYS:
        for y in years:
            d = persons(key, fn, y)
            frames.append(shares(d, categories(d)).assign(country=country, year=y, source=source, flag=flags.get(y, "")))
    d = pd.concat(frames, ignore_index=True)
    single = ~d.age.str.contains("-")
    least = d[single].groupby("country").n.min()
    d = d[~single | d.country.map(least).ge(MIN_CELL)]
    d[CATS] = d[CATS].round(2)
    return d.sort_values(["country", "sex", "age", "year"])[["country", "sex", "age", "year"] + CATS + ["source", "flag"]]


def check():
    """The other way of finding partners and parents minus the one used, in points, at 25-34, by survey and year."""
    for country, key, fn, years, *_ in SURVEYS:
        for y in years:
            d = persons(key, fn, y)
            if "rpartner" in d or "rparent" in d:
                a = shares(d, categories(d)).query("age == '25-34'").set_index("sex")[CATS]
                b = shares(d, categories(d, "rpartner" if "rpartner" in d else "partner",
                                         "rparent" if "rparent" in d else "parent")).query("age == '25-34'")
                diff = (b.set_index("sex")[CATS] - a).round(1)
                print(country, y, {s: diff.loc[s].tolist() for s in diff.index})
    for y in (2012,):  # Brazil: both surveys
        old, new = persons("bra", bra_pnad, y), persons("bra_c", bra_pnadc, y)
        for a in ("20-24", "25-34"):
            print("Brazil", y, a, "PNAD\n", shares(old, categories(old)).query("age == @a").round(1).to_string())
            print("PNADC\n", shares(new, categories(new)).query("age == @a").round(1).to_string())


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        t = load()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        t.to_csv(OUT, index=False)
        print(f"Wrote {OUT}: {len(t):,} rows")
