"""One small file per country and year for coupling_by_earnings_latam.py: people aged 20-39 in six Latin American
household surveys, with partner, employment, earnings and the sample design.

Partner, age, sex and weight follow living_arrangements/latam_other.py, so the totals match
living_arrangements_latam_other.csv. Employment, earnings and design come from:
  Mexico     INEGI ENIGH 2008-2024, every two years: poblacion (worked last month, looked for work, attends school),
             trabajos (weekly hours, all jobs) and ingresos (ing_tri, quarterly average of the last six months) for the
             income codes in MEX_WORK, which add up to INEGI's household ingtrab less pay in kind in 94-97% of households.
             Design: est_dis and upm.
  Peru       INEI ENAHO module 500, 2008-2025: ocu500, usual or last week's hours, p546 (studied last week, asked only of
             people without work) and annualised cash earnings with INEI's imputations (i524a1, i530a, i538a1, i541a).
             Design: conglome, drawn separately in each department (FichaTecnica) and by size of place (estrato).
             The same conglomerates are visited every year, and a third of the dwellings are a panel.
  Argentina  INDEC EPH, every quarter with a file: ESTADO, hours last week, CH10 and last month's earnings (P21 main job,
             TOT_P12 others). To 2014 INDEC filled in missing earnings. From 2016 they are -9, and its weight PONDIIO
             makes up for them; it is used for everything by earnings. Design: dwelling (CODUSU) within agglomeration,
             because the files have no area code. Dwellings are in for two quarters, out for two and in for two.
             Done this way, the coefficient of variation of the unemployment rate in the second quarter of 2026 is 4.0%
             (INDEC publishes 3.8%), and the median ratio of INDEC's to this one is 1.02 over 20 agglomerations.
  Brazil     IBGE PNAD 2004-2012 (V4704, V4705/V4805, V4719 usual monthly earnings from all jobs, V9058 + V9101 + V9105
             usual hours, V0602 school; design V4617, V4618 of the household file) and PNAD Continua first visits from
             2012 (VD4001, VD4002, VD4019, VD4031, V3002; design Estrato, UPA).
  Chile      CASEN 2006-2024 (activ, asiste, ytrabajocor: monthly earnings from all jobs with the ministry's
             imputations; hours in the main job; design varstrat and varunit, estrato and segmento before 2011)
  Colombia   DANE GEIH, July-September 2010-2024 without 2021 (OCI, DSI, INGLABO monthly earnings, none for
             unpaid workers by P6430, P6800 + P7045 usual
             hours, P6170 school). Design: dwelling (DIRECTORIO) within department and urban or rural area, as the files
             have no area code.

    pixi run python analysis/NSO/scripts/coupling_latam_extract.py <country> <year> [...]   e.g. Peru 2010 2011

Writes data/NSO/living_arrangements/<key>/coupling_<key>_<year>.csv.gz. Run one or a few years at a time: memory stays
under 1 GB. The PNAD Continua (190 MB) and CASEN 2022 and 2024 (0.5 and 1.6 GB) files can be deleted afterwards.
"""

import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from common.paths import data_dir

sys.path.insert(0, str(Path(__file__).parent / "living_arrangements"))
import latam_other as lat  # noqa: E402

num = lat.num
MEX_WORK = {f"P{k:03d}" for a, b in ((1, 9), (11, 16), (18, 22), (68, 81)) for k in range(a, b + 1)}
CHUNK = 5000
KEEP = ["pid", "sex", "age", "w", "w_earnings", "partner", "employed", "unemployed", "student", "hours", "earnings",
        "round", "stratum", "psu"]
clean = lambda c: re.sub(r"\W", "", c.lower()).replace("ï", "")


def young(d):
    return d[d.age.between(20, 39) & d.sex.isin([1, 2]) & (d.w > 0)]


def csv_columns(f, sep, use, keep=None):
    """Columns of a large csv file as text, read in pieces; keep(t) drops rows early."""
    parts = []
    for t in pd.read_csv(f, sep=sep, encoding="latin-1", dtype=str, usecols=lambda c: clean(c) in use, chunksize=CHUNK):
        t.columns = [clean(c) for c in t]
        parts.append(t if keep is None else t[keep(t)])
    return pd.concat(parts, ignore_index=True)


def separator(line):
    return max([",", ";", "\t"], key=line.decode("latin-1").count)


def fixed(f, cols):
    """Numeric columns of a fixed-width file: {name: (1-based start, width)}."""
    parts, rows = [], []
    at = [(a - 1, a - 1 + n) for a, n in cols.values()]

    def flush():
        parts.append(pd.DataFrame([[float(v) if (v := line[a:b].strip(b" .\r\n")) else np.nan for a, b in at]
                                   for line in rows], columns=list(cols)))
        rows.clear()

    for line in f:
        rows.append(line)
        if len(rows) == CHUNK:
            flush()
    if rows:
        flush()
    return pd.concat(parts, ignore_index=True)


# ---------------------------------------------------------------- Mexico
def mexico(y):
    def table(path, use):
        z = zipfile.ZipFile(path)
        t = csv_columns(z.open(next(m for m in z.namelist() if m.lower().endswith(".csv"))), ",", use)
        t["hh"] = t.folioviv.str.strip().str.lstrip("0") + "-" + t.foliohog.str.strip()
        if "numren" in t:
            t["pid"] = t.hh + "-" + num(t.numren).astype(int).astype(str)
        return t

    ids = {"folioviv", "foliohog", "numren"}
    old, raw = y <= 2014, lat.ROOT / "mex"
    extra = {}
    for kind in ("trabajos", "ingresos"):
        name = f"ncv_{kind}_{y}_concil_2010_csv.zip" if old else f"enigh{y}_ns_{kind}_csv.zip"
        extra[kind] = lat.get(f"{lat.ENIGH}{y}/microdatos/{name}", lat.ROOT / "mex_earn" / f"{kind}_{y}.zip")
    p = table(raw / (f"ncv_poblacion_{y}.zip" if old else f"enigh{y}_ns_poblacion_csv.zip"),
              ids | {"trabajo", "trabajo_mp", "bustrab_1", "act_pnea1", "act_pnea2", "asis_esc", "est_dis", "upm"}).set_index("pid")
    if "upm" not in p:
        c = table(raw / (f"ncv_concentrado_{y}.zip" if old else f"enigh{y}_concentradohogar.zip"),
                  {"folioviv", "foliohog", "est_dis", "upm"}).set_index("hh")
        p["est_dis"], p["upm"] = p.hh.map(c.est_dis), p.hh.map(c.upm)
    jobs = table(extra["trabajos"], ids | {"htrab"})
    inc = table(extra["ingresos"], ids | {"clave", "ing_tri"})
    inc = inc[inc.clave.str.strip().isin(MEX_WORK)]
    d = young(lat.mex(y)).set_index("pid")
    p = p[~p.index.duplicated()].reindex(d.index)
    looked = [c for c in ("bustrab_1", "act_pnea1", "act_pnea2") if c in p]
    if looked:  # the 2012 file has no answer on looking for work
        d["unemployed"] = pd.concat([num(p[c]).eq(1) for c in looked], axis=1).any(axis=1)
    d["employed"] = num(p["trabajo_mp" if "trabajo_mp" in p else "trabajo"]).eq(1) | d.index.isin(jobs.pid)
    d["student"] = num(p.asis_esc).eq(1)
    d["hours"] = num(jobs.htrab).groupby(jobs.pid).sum().reindex(d.index)
    d["earnings"] = num(inc.ing_tri).groupby(inc.pid).sum().reindex(d.index).fillna(0)
    d["stratum"], d["psu"] = p.est_dis.str.strip(), p.est_dis.str.strip() + "-" + p.upm.str.strip()
    return d.reset_index()


# ---------------------------------------------------------------- Peru
def peru(y):
    code = lat.ENAHO[y]
    z = zipfile.ZipFile(lat.get(f"https://proyectos.inei.gob.pe/iinei/srienaho/descarga/CSV/{code}-Modulo05.zip",
                                lat.ROOT / "per_earn" / f"{code}-Modulo05.zip"))
    name = next(m for m in z.namelist() if m.lower().endswith("500.csv"))
    cash = ["i524a1", "i530a", "i538a1", "i541a"]
    use = {"conglome", "vivienda", "hogar", "codperso", "ubigeo", "estrato", "p208a", "ocu500", "p546", "i513t", "i518", "i520", *cash}
    t = csv_columns(z.open(name), separator(z.open(name).readline()), use,
                    lambda t: num(t.ocu500).between(1, 4) & num(t.p208a).between(18, 40))
    t["pid"] = t.conglome + "/" + t.vivienda + "/" + t.hogar + "/" + t.codperso
    t = t[~t.pid.duplicated()].set_index("pid")
    d = young(lat.per(y)).set_index("pid")
    print(f"  {100 * (~d.index.isin(t.index)).mean():.1f}% without employment data")
    d = d[d.index.isin(t.index)]
    t = t.reindex(d.index)
    d["employed"], d["unemployed"], d["student"] = num(t.ocu500).eq(1), num(t.ocu500).eq(2), num(t.p546).eq(4)
    d["hours"] = num(t.i520).where(lambda h: h > 0, num(t.i513t).fillna(0) + num(t.i518).fillna(0))
    d["earnings"] = pd.concat([num(t[c]) for c in cash], axis=1).fillna(0).sum(axis=1)
    d["stratum"], d["psu"] = t.ubigeo.str.zfill(6).str[:2] + "-" + t.estrato.str.strip(), t.conglome
    return d.reset_index()


# ---------------------------------------------------------------- Argentina
EPH_QUARTERS = {2003: (3, 4), 2007: (1, 2, 4), 2014: (2,), 2016: (2, 3, 4)}  # all four in other years; none published for 2015


def argentina(y):
    parts = []
    for q in EPH_QUARTERS.get(y, (1, 2, 3, 4)):
        t = lat.arg_raw(y, ["CODUSU", "NRO_HOGAR", "COMPONENTE", "AGLOMERADO", "CH10", "ESTADO", "PP3E_TOT", "PP3F_TOT",
                            "P21", "TOT_P12"] + (["PONDIIO"] if y > 2014 else []), q)
        t.index = t.CODUSU + "/" + t.NRO_HOGAR + "/" + num(t.COMPONENTE).astype(int).astype(str)
        t = t[num(t.ESTADO).isin([1, 2, 3])]
        d = young(lat.arg(y, q)).set_index("pid")
        assert d.index.is_unique and t.index.is_unique
        print(f"  quarter {q}: {100 * (~d.index.isin(t.index)).mean():.1f}% without employment data")
        d = d[d.index.isin(t.index)]
        t = t.reindex(d.index)
        d["employed"], d["unemployed"], d["student"] = num(t.ESTADO).eq(1), num(t.ESTADO).eq(2), num(t.CH10).eq(1)
        d["hours"] = pd.concat([num(t[c]).where(lambda h: h < 999) for c in ("PP3E_TOT", "PP3F_TOT")], axis=1).sum(axis=1)
        main, other = num(t.P21), num(t.TOT_P12).fillna(0).clip(lower=0)
        d["earnings"] = (main.fillna(0) + other).where(main.ne(-9))
        if "PONDIIO" in t:
            d["w_earnings"] = num(t.PONDIIO)
        d["round"], d["stratum"], d["psu"] = q, t.AGLOMERADO, t.AGLOMERADO + "/" + t.CODUSU
        parts.append(d.reset_index())
    return pd.concat(parts, ignore_index=True)


# ---------------------------------------------------------------- Brazil
def brazil_pnad(y):
    z = zipfile.ZipFile(lat.ROOT / "bra" / f"{lat.PNAD[y].replace('reponderado_', '')}.zip")
    names = [n for n in z.namelist() if n.lower().endswith(".txt")]

    def table(kind, want):
        layout = z.read(next(n for n in names if re.search(rf"input[ _]{kind}\d{{4}}", n.lower()))).decode("latin-1")
        pos = {m[2].upper(): (int(m[1]), int(m[3])) for m in re.finditer(r"@0*(\d+)\s+(V\w+)\s+\$?(\d+)\.", layout)}
        with z.open(next(n for n in names if re.search(rf"/{kind}\d{{4}}\.txt$", n.lower()))) as f:
            t = fixed(f, {k: pos[k] for k in want if k in pos})
        t["hh"] = (t.V0102 * 1000 + t.V0103).astype("int64")
        return t

    t = table("pes", ["V0102", "V0103", "V0301", "V0302", "V8005", "V0402", "V0403", "V4729", "V0602", "V4704", "V4705",
                      "V4805", "V4719", "V9058", "V9101", "V9105"])
    home = table("dom", ["V0102", "V0103", "V4617", "V4618"]).dropna().set_index("hh")
    work = t["V4805" if "V4805" in t else "V4705"]
    hours = pd.concat([t[c].where(t[c] < 99) for c in ("V9058", "V9101", "V9105")], axis=1).sum(axis=1)
    d = pd.DataFrame({"pid": t.hh * 100 + t.V0301.astype(int), "sex": t.V0302.map({2: 1, 4: 2}), "age": t.V8005, "w": t.V4729,
                      "partner": lat.pairs(t.hh, t.V0403.fillna(-1).astype(int), t.V0402), "employed": work.eq(1), "unemployed": work.eq(2),
                      "student": t.V0602.eq(2), "hours": hours,
                      "earnings": t.V4719.where(t.V4719 < 999999999999).where(t.V4719.notna(), 0.0),
                      "stratum": t.hh.map(home.V4617), "psu": t.hh.map(home.V4618)})
    d = young(d[t.V4704.isin([1, 2])])
    d["psu"] = d.stratum.astype(int).astype(str) + "-" + d.psu.astype(int).astype(str)
    return d


def brazil(y):
    name = f"PNADC_{y}_visita1_{lat.PNADC[y]}.zip"
    layouts = sorted((lat.ROOT / "bra").glob("input_PNADC_*.txt"))
    layout = next(p for p in layouts if re.search(rf"PNADC_{'2012_a_2014' if y <= 2014 else y}_", p.name)).read_text("latin-1")
    pos = {m[2]: (int(m[1]), int(m[3])) for m in re.finditer(r"@0*(\d+)\s+(\w+)\s+\$?(\d+)\.", layout)}
    z = zipfile.ZipFile(lat.get(lat.PNADC_DIR + name, lat.ROOT / "bra" / name))
    want = ["Trimestre", "UPA", "Estrato", "V1008", "V1014", "V1032", "V2003", "V2005", "V2007", "V2009", "V3002", "VD4001",
            "VD4002", "VD4019", "VD4031"]
    with z.open(next(n for n in z.namelist() if n.lower().endswith(".txt"))) as f:
        t = fixed(f, {k: pos[k] for k in want})
    hh = (t.UPA * 10000 + t.V1008 * 100 + t.V1014).astype("int64")
    d = pd.DataFrame({"hh": hh, "sex": t.V2007, "age": t.V2009, "w": t.V1032, "rel": t.V2005.map(lat.V2005).fillna("other"),
                      "mar": np.nan, "pid": hh * 100 + t.V2003.astype(int)})
    d["partner"] = lat.rule_partner(d)
    d["employed"], d["unemployed"], d["student"] = t.VD4002.eq(1), t.VD4002.eq(2), t.V3002.eq(1)
    d["hours"], d["earnings"], d["round"] = t.VD4031, t.VD4019.fillna(0), t.Trimestre
    d["stratum"], d["psu"] = t.Estrato.astype(int), t.UPA.astype(int)
    return young(d[t.VD4001.isin([1, 2])])


# ---------------------------------------------------------------- Chile
CASEN_HOURS = {2006: "o15", 2009: "o16"}  # o10 in later years


def chile(y):
    hours = CASEN_HOURS.get(y, "o10")
    design = ["estrato", "segmento"] if y <= 2009 else ["varstrat", "varunit"]
    cols = ["folio", "id_vivienda", "pco1", "nucleo", "pco2", "sexo", "edad", "expr", "asiste", "activ", "ytrabajocor", hours, *design]
    if y <= 2017:
        z = zipfile.ZipFile(lat.ROOT / "chl" / f"casen_{y}.dta.zip")
        src = z.open(next(n for n in z.namelist() if n.endswith(".dta") and "MACOSX" not in n))
    else:
        src = lat.get(f"{lat.CASEN}{y}/casen_{y}.dta", lat.ROOT / "chl" / f"casen_{y}.dta")
    parts = []
    with pd.read_stata(src, columns=cols, convert_categoricals=False, chunksize=CHUNK) as r:
        for t in r:
            t["hh"] = t.id_vivienda.astype(str) + "/" + t.folio.astype(str)
            parts.append(t.drop(columns=["id_vivienda", "folio"]))
    t = pd.concat(parts, ignore_index=True)
    role = t.pco2.replace({3: 2}) if y >= 2015 else t.pco2.where(t.pco2 <= 2)
    earn, h = t.ytrabajocor, num(t[hours])
    d = pd.DataFrame({"pid": t.index, "sex": t.sexo, "age": t.edad, "w": t.expr.astype(float), "partner": lat.pairs(t.hh, t.nucleo, role),
                      "employed": t.activ.eq(1), "unemployed": t.activ.eq(2), "student": t.asiste.eq(1),
                      "hours": h.where(h.between(1, 168)), "earnings": earn.where(earn.notna() & (earn >= 0), 0.0),
                      "stratum": t[design[0]], "psu": t[design[0]].astype(str) + "-" + t[design[1]].astype(str)})
    return young(d[t.activ.isin([1, 2, 3])])


# ---------------------------------------------------------------- Colombia
def colombia(y):
    ids = {"directorio", "secuencia_p", "hogar", "orden"}
    files = {}

    def walk(z, prefix=""):
        for m in z.namelist():
            low = (prefix + m).lower()
            if m.lower().endswith(".zip"):
                if any(q in low for q in lat.Q3) and not re.match("dta|dat|sav", low.split("/")[-1]):  # up to 2 GB unpacked
                    yield from walk(zipfile.ZipFile(io.BytesIO(z.read(m))), prefix + m + "/")
            elif low.endswith(".csv") and any(q in low for q in lat.Q3):
                yield low, z, m

    parts = []
    for path in sorted((data_dir("NSO") / "col").glob(lat.GEIH[y])):
        files = {}
        for low, z, m in walk(zipfile.ZipFile(path), path.name.lower() + "/"):
            base = low.split("/")[-1]
            kind = ("who" if "caracter" in base else "work" if base.startswith("ocupados") else
                    "no" if re.match("no ocupados|desocupados", base) else None)
            if kind:
                files.setdefault(next(q for q in lat.Q3 if q in low), {})[kind] = (z, m)
        for month, f in files.items():
            def table(kind, use):
                z, m = f[kind]
                t = csv_columns(z.open(m), separator(z.open(m).readline()), ids | use)
                t["pid"] = t.directorio.str.strip() + "/" + t.secuencia_p.str.strip() + "/" + t.hogar.str.strip() + "/" + t.orden.str.strip()
                return t

            t = table("who", {"p6020", "p3271", "p6040", "p6050", "p6070", "p6170", "fex_c", "fex_c18", "dpto", "clase", "dsi"})
            work = table("work", {"oci", "inglabo", "p6430", "p6800", "p7045"}).set_index("pid")
            jobless = t if "dsi" in t else table("no", {"dsi"})  # in the persons file to 2020
            assert t.pid.is_unique and work.index.is_unique, f"{y} {month}"
            w = t["fex_c18" if "fex_c18" in t else "fex_c"]
            d = pd.DataFrame({"pid": month[0:2] + "/" + t.pid, "hh": t.pid.str.rsplit("/", n=1).str[0],
                              "sex": num(t["p3271" if "p3271" in t else "p6020"]), "age": num(t.p6040),
                              "w": num(w.str.replace(",", ".")) / 3,
                              "rel": num(t.p6050).map(lat.P6050_NEW if y >= 2022 else lat.P6050_OLD).fillna("other"),
                              "mar": num(t.p6070).isin([1, 2, 3]), "student": num(t.p6170).eq(1)})
            d["partner"] = lat.rule_partner(d, inlaw_code=False)
            j = work.reindex(t.pid)
            d["employed"] = t.pid.isin(work.index[num(work.oci).eq(1)]).to_numpy()
            d["unemployed"] = t.pid.isin(jobless.pid[num(jobless.dsi).eq(1)]).to_numpy()
            d["hours"] = (num(j.p6800).where(lambda h: h < 999).fillna(0) + num(j.p7045).where(lambda h: h < 999).fillna(0)).to_numpy()
            unpaid = num(j.p6430).isin([6] if y >= 2022 else [6, 7])  # left blank in INGLABO
            pay = num(j.inglabo.str.replace(",", ".")).mask(unpaid, 0.0)
            d["earnings"] = np.where(d.employed, pay.to_numpy(), 0.0)  # missing where the person didn't say
            d["round"], d["stratum"] = month[0:2], t.dpto.str.strip() + "-" + t.clase.str.strip()
            d["psu"] = month[0:2] + "/" + t.directorio.str.strip()
            parts.append(young(d).drop(columns=["hh", "rel", "mar"]))
    assert len(parts) == 3, f"GEIH {y}: {len(parts)} months"
    return pd.concat(parts, ignore_index=True)


READERS = {"Mexico": ("mex", mexico), "Peru": ("per", peru), "Argentina": ("arg", argentina), "Brazil": ("bra_c", brazil),
           "Brazil, PNAD": ("bra", brazil_pnad), "Chile": ("chl", chile), "Colombia": ("col", colombia)}


def path(country, y):
    key = READERS[country][0]
    return lat.ROOT / key.split("_")[0] / f"coupling_{key}_{y}.csv.gz"


def extract(country, y):
    d = READERS[country][1](y).copy()
    if "w_earnings" not in d:
        d["w_earnings"] = d.w
    if "round" not in d:
        d["round"] = 1
    d = d[[c for c in KEEP if c in d]]
    for c in d:
        if d[c].dtype == bool:
            d[c] = d[c].astype(int)
    assert d[["stratum", "psu", "partner", "employed"]].notna().all().all(), f"{country} {y}: missing design or status"
    p = path(country, y)
    tmp = p.with_name(p.name.replace(".csv.gz", ".part.csv.gz"))
    d.to_csv(tmp, index=False)
    tmp.replace(p)
    work = d[d.employed.eq(1)]
    print(f"{country} {y}: {len(d):,} rows, {d.pid.nunique():,} people, {d.stratum.nunique()} strata, {d.psu.nunique():,} clusters; "
          f"employed: {100 * work.earnings.isna().mean():.1f}% earnings missing, {100 * work.earnings.eq(0).mean():.1f}% none, "
          f"{100 * (~(work.hours > 0)).mean():.1f}% no hours; not employed with earnings "
          f"{100 * d[d.employed.eq(0)].earnings.gt(0).mean():.1f}%", flush=True)


if __name__ == "__main__":
    for year in sys.argv[2:]:
        extract(sys.argv[1], int(year))
