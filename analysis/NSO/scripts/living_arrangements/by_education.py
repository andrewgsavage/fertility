"""Where people aged 25-39 live (with a partner, with parents, alone) and whether with a child, by education, sex and year:
US, Canada, Puerto Rico, Spain, France, Italy, Mexico, Peru, Argentina, Colombia, Brazil, Chile, Ecuador, Guatemala and Honduras, from
microdata.

Education completed: low = below upper secondary, medium = upper secondary or post-secondary below tertiary, high = tertiary
(ISCED 0-2, 3-4, 5-8). Living arrangements follow the scripts the other living arrangements outputs come from:
  US         ACS 1-year PUMS (anglo.py's rules); high = associate degree or more; kid = child of the householder under 18 for
             the householder, spouse or partner, or a parent in a subfamily with children (SFR 2, 3)
  Spain      EPA, second and fourth quarters (south_east_europe.py); kid = father or mother of someone under 16 there
  France     census individual files INDREG 2011, 2016, 2022, people in households; kid = MOCO 22, 23, children of any age
  Italy      Aspetti della vita quotidiana, public-use files 2013-2024, 25-34 only
  Canada, Puerto Rico, Ecuador, Guatemala, Honduras   americas_more.py
  The rest   latam_other.py (Mexico, Peru, Argentina, Colombia, Brazil, Chile); kid = child under 18 where the file shows whose
Peru's education is in ENAHO module 500, which coupling_latam_extract.py downloads.

    pixi run python analysis/NSO/scripts/living_arrangements/by_education.py [country[:year,year] ...]

Each year is cached in data_dir("NSO")/living_arrangements/by_education as sums by sex, age and education. Brazil's and Chile's
newest files (190 MB to 1.6 GB) are downloaded one at a time and deleted after use.
Writes analysis/NSO/outputs/living_arrangements_by_education.csv.
"""

import re
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

import americas_more as more
import latam_other as lat
from anglo import ACS_CODES
from common.paths import data_dir, outputs_dir

ROOT = lat.ROOT
CACHE = ROOT / "by_education"
num = lat.num
SEX = {1: "Men", 2: "Women"}
MEASURES = ["partner", "parents", "alone", "kid"]
BANDS = {"25-29": ["25-29"], "30-34": ["30-34"], "35-39": ["35-39"], "25-34": ["25-29", "30-34", "25-34"]}
five = lambda age: (age // 5 * 5).map({25: "25-29", 30: "30-34", 35: "35-39"})


def sums(d):
    """d: sex, age (band), edu, w, cat and, where known, kid. Weighted sums, with n and the sum of squared weights."""
    d = d[d.age.notna() & d.edu.notna() & d.sex.isin([1, 2])]
    out = pd.DataFrame({"sex": d.sex.map(SEX), "age": d.age, "edu": d.edu, "n": 1, "w": d.w, "w2": d.w**2})
    for m in MEASURES[:3]:
        out[m] = d.w * (d.cat == m)
    out["kid"] = d.w * d.kid.astype(float) if "kid" in d else np.nan
    return out.groupby(["sex", "age", "edu"]).sum(min_count=1).reset_index()


def us(y, path=None):
    parts = []
    with zipfile.ZipFile(path or data_dir("ACS") / f"acs_pus_{y}.zip") as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            with z.open(name) as f:
                header = f.readline().decode().strip().split(",")
            rel = next(r for r in ACS_CODES if r in header)
            with z.open(name) as f:
                d = pd.read_csv(f, usecols=["SERIALNO", "SEX", "AGEP", "MSP", "PWGTP", "SCHL", "SFR", rel], dtype={"SERIALNO": "category"})
            role = pd.Series("else", index=d.index)
            for k, codes in ACS_CODES[rel].items():
                role[d[rel].isin(codes)] = k
            hh = d.SERIALNO.cat.codes
            has = lambda m: hh.isin(hh[m])
            size = hh.map(hh.value_counts())
            partner = (d.MSP == 1) | role.isin(["spouse", "partner"]) | ((role == "head") & has(role.isin(["spouse", "partner"])))
            parents = (role == "child") | (role.isin(["head", "sibling"]) & has(role == "parent"))
            d["cat"] = np.select([partner, (role == "head") & (size == 1), parents], ["partner", "alone", "parents"], "other")
            d["kid"] = (role.isin(["head", "spouse", "partner"]) & has((role == "child") & (d.AGEP < 18))) | d.SFR.isin([2, 3])
            d = d[d.AGEP.between(25, 39) & (role != "gq")]
            d["edu"] = lat.level(d.SCHL, [16, 17, 18, 19], [20, 21, 22, 23, 24])
            parts.append(sums(d.assign(sex=d.SEX, age=five(d.AGEP), w=d.PWGTP.astype(float))))
    return pd.concat(parts).groupby(["sex", "age", "edu"]).sum().reset_index()


def spain(y):
    parts = []
    for q in (2, 4):
        path = ROOT / "esp" / f"datos_{q}t{y % 100:02d}.zip"
        if not path.exists():
            continue
        z = zipfile.ZipFile(path)
        f = next(n for n in z.namelist() if re.search(r"CSV/EPA.*\.(csv|tab)$", n))
        head = pd.read_csv(z.open(f), sep="\t", nrows=0).columns
        age = "EDAD5" if "EDAD5" in head else "EDAD1"
        d = pd.read_csv(z.open(f), sep="\t", dtype=str,
                        usecols=["PROV", "NVIVI", "NPERS", age, "SEXO1", "NCONY", "NPADRE", "NMADRE", "NFORMA", "FACTOREL"])
        no = {c: num(d[c]).fillna(0).astype(int) for c in ("NPERS", "NCONY", "NPADRE", "NMADRE")}
        hh, a = d.PROV + "/" + d.NVIVI, num(d[age])
        key = lambda c: hh + "/" + no[c].astype(str)
        young = a < 16
        kid = key("NPERS").isin(pd.concat([key(c)[young & (no[c] > 0)] for c in ("NPADRE", "NMADRE")]))
        cat = np.select([no["NCONY"] > 0, hh.map(hh.value_counts()) == 1, (no["NPADRE"] > 0) | (no["NMADRE"] > 0)],
                        ["partner", "alone", "parents"], "other")
        edu = d.NFORMA.str.strip().map({"AN": "low", "P1": "low", "P2": "low", "S1": "low", "SG": "medium", "SP": "medium", "SU": "high"})
        parts.append(sums(pd.DataFrame({"sex": d.SEXO1.map({"1": 1, "6": 2}), "age": five(a), "edu": edu, "kid": kid, "cat": cat,
                                        "w": num(d.FACTOREL.str.replace(",", "."))})))
    return pd.concat(parts).groupby(["sex", "age", "edu"]).sum().reset_index()


FRANCE = {2011: ("rp2011_indreg_txt.zip", "DIPL", ["13", "14", "15", "16"], ["17", "18"]),
          2016: ("RP2016_indreg_csv.zip", "DIPL_15", ["B", "C"], ["D"]),
          2022: ("RP2022_indreg.zip", "DIPL", ["13", "14", "15"], ["16", "17", "18", "19"])}


def france(y):
    name, dipl, medium, high = FRANCE[y]
    member = next(n for n in zipfile.ZipFile(ROOT / "fra" / name).namelist() if n.upper().startswith("FD_"))
    p = subprocess.Popen(["unzip", "-p", str(ROOT / "fra" / name), member], stdout=subprocess.PIPE)  # 2011 is deflate64
    parts = []
    for d in pd.read_csv(p.stdout, sep=";", encoding="latin1", chunksize=500_000, usecols=["AGEREV", "SEXE", "MOCO", dipl, "IPONDI"],
                         dtype={"MOCO": str, dipl: str}):
        d = d[d.AGEREV.between(25, 39) & (d.MOCO != "40") & ~d[dipl].isin(["ZZ", "Z"])]
        cat = d.MOCO.map({"11": "parents", "12": "parents", "21": "partner", "22": "partner", "32": "alone"}).fillna("other")
        parts.append(sums(pd.DataFrame({"sex": d.SEXE, "age": five(d.AGEREV), "edu": lat.level(d[dipl], medium, high), "w": d.IPONDI,
                                        "cat": cat, "kid": d.MOCO.isin(["22", "23"])})))
    if p.wait():
        raise RuntimeError(f"unzip failed on {name}")
    return pd.concat(parts).groupby(["sex", "age", "edu"]).sum().reset_index()


def italy(y):
    z = zipfile.ZipFile(data_dir("SURVEYS") / "istat-public-use" / f"AVQ_{y}_IT.zip")
    label = next(n for n in z.namelist() if n.endswith(f"AVQ_Classificazione_{y}_var6.html"))
    text = re.sub(r"<[^>]+>", " ", z.read(label).decode("latin1"))
    ages = {int(c): f"{a}-{b}" for c, a, b in re.findall(r"\b(\d+)\s+da\s*(\d+)\s*a\s*(\d+)", text)}
    d = pd.read_csv(z.open(next(n for n in z.namelist() if re.search(r"MICRODATI/.*\.txt$", n))), sep="\t", encoding="latin1", low_memory=False)
    d.columns = [c.lower() for c in d]
    get = lambda *names: num(d[next(c for c in names if c in d)])
    nuc, role = get("tipnu2"), get("rpnuc2")
    cat = np.select([nuc.isin([1, 2]) & role.isin([1, 2]), get("ncomp") == 1, role == 3], ["partner", "alone", "parents"], "other")
    age = get("etami", "eta").map(ages)
    return sums(pd.DataFrame({"sex": get("sesso"), "age": age.where(age.isin(["25-29", "30-34", "25-34"])), "cat": cat,
                              "w": get("coefin", "coemicro"),
                              "edu": get("istrmi", "istr").map({1: "high", 2: "high", 7: "medium", 9: "low", 10: "low"})}))


def pooled(read, years):
    """Several years of a small survey together, under one of them."""
    return lambda y: pd.concat([read(v) for v in years[y]]).groupby(["sex", "age", "edu"]).sum(min_count=1).reset_index()


def latin(key, fn):
    def read(y):
        full = fn(y)
        d = full.copy()
        if key == "per":
            z = zipfile.ZipFile(ROOT / "per_earn" / f"{lat.ENAHO[y]}-Modulo05.zip")
            name = next(m for m in z.namelist() if m.lower().endswith("500.csv"))
            line = z.open(name).readline().decode("latin-1")
            sep = max([",", ";", "\t"], key=line.count)
            clean = lambda c: re.sub(r"\W", "", c.lower()).replace("ï", "")
            t = pd.concat([c for c in pd.read_csv(z.open(name), sep=sep, encoding="latin-1", dtype=str, chunksize=20000,
                                                  usecols=lambda c: clean(c) in ("conglome", "vivienda", "hogar", "codperso", "p301a"))])
            t.columns = [clean(c) for c in t]
            pid = t.conglome + "/" + t.vivienda + "/" + t.hogar + "/" + t.codperso
            e = pd.Series(num(t.p301a).to_numpy(), index=pid)
            e = e[~e.index.duplicated()]
            d["edu"] = lat.level(d.pid.map(e).where(lambda c: c.between(1, 12)), [6, 7, 9], [8, 10, 11])
            print(f"  {100 * d.edu.isna().mean():.1f}% without education")
        d["cat"] = lat.categories(d)
        d["age"] = five(d.age)
        out = sums(d)
        if "delete" in full.attrs:
            full.attrs["delete"].unlink()
        return out
    return read


READERS = {
    "US": (us, [*range(2008, 2020), *range(2021, 2025)]),
    "Spain": (spain, list(range(2005, 2027))),
    "France": (france, list(FRANCE)),
    "Italy": (italy, list(range(2013, 2025))),
    "Mexico": (latin("mex", lat.mex), list(range(2010, 2025, 2))),
    "Peru": (latin("per", lat.per), list(lat.ENAHO)),
    "Argentina": (latin("arg", lat.arg), [y for y in range(2003, 2026) if y not in (2007, 2015)]),
    "Colombia": (latin("col", lat.col), list(lat.GEIH)),
    "Brazil": (latin("bra", lat.bra_pnad), [2008, 2009, 2011]),
    "Brazil, from 2012": (latin("bra_c", lat.bra_pnadc), list(lat.PNADC)),
    "Chile": (latin("chl", lat.chl), [2006, 2009, 2011, 2013, 2015, 2017, 2022, 2024]),
    "Canada": (lambda y: sums(more.canada(y)), list(more.CANADA)),
    "Ecuador": (latin("ecu", more.ecuador), [*range(2014, 2020), *range(2021, 2026)]),
    "Guatemala": (pooled(latin("gtm", more.guatemala), more.GUATEMALA), list(more.GUATEMALA)),
    "Honduras": (pooled(latin("hnd", more.honduras), more.HONDURAS), list(more.HONDURAS)),
    "Puerto Rico": (pooled(lambda y: us(y, ROOT / "pri" / f"{y}.zip"), more.PUERTO_RICO), list(more.PUERTO_RICO)),
}


def load():
    frames = []
    for f in sorted(CACHE.glob("*.csv")):
        country, y = f.stem.rsplit("_", 1)
        frames.append(pd.read_csv(f).assign(country=country.split(",")[0], year=int(y)))
    d = pd.concat(frames, ignore_index=True)
    out = []
    for band, parts in BANDS.items():
        g = d[d.age.isin(parts)].groupby(["country", "sex", "year", "edu"])[["n", "w", "w2", *MEASURES]].sum(min_count=1).reset_index()
        out.append(g.assign(age=band))
    d = pd.concat(out, ignore_index=True)
    d["share"] = 100 * d.w / d.groupby(["country", "sex", "age", "year"]).w.transform("sum")
    d["n_eff"] = d.w**2 / d.w2  # Kish: allows for the weights, not for clustering
    for m in MEASURES:
        d[m] = 100 * d[m] / d.w
    d["edu"] = pd.Categorical(d.edu, ["low", "medium", "high"], ordered=True)
    cols = ["country", "sex", "age", "edu", "year", *MEASURES, "share", "n", "n_eff"]
    return d.sort_values(["country", "sex", "age", "edu", "year"])[cols]


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    for arg in sys.argv[1:] or READERS:
        country, _, only = arg.partition(":")
        fn, years = READERS[country]
        years = [y for y in years if not only or str(y) in only.split(",")]
        for y in years:
            path = CACHE / f"{country}_{y}.csv"
            if not path.exists():
                fn(y).to_csv(path, index=False)
                print(country, y, flush=True)
    d = load()
    d.round(2).to_csv(outputs_dir("NSO") / "living_arrangements_by_education.csv", index=False)
    print(len(d), "rows")
