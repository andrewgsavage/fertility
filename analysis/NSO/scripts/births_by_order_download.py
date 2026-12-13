"""Download Mexico's, Brazil's and Colombia's birth records and count births by year of birth, mother's age
and birth order. Each raw file is deleted once counted; the counts are kept.

  Mexico  INEGI Estadística de Nacimientos Registrados (ENR) microdata, one DBF per
          registration year, 1985-2025. Order = ORDEN_PART (order of this birth, 10 = 10+;
          it agrees with HIJOS_VIVO, children born alive including this one). Year of birth
          ANO_NAC (two digits in files registered up to 1998), mother's age at the birth EDAD_MADN; 99 or
          9999 = not stated. Many births are registered years later, so births of year Y are
          summed over all registration years.
  Brazil  DATASUS SINASC live-birth declarations by mother's residence, national file per year
          of birth (DNBR<year>.dbc on ftp.datasus.gov.br), 1996-2024. Order = QTDFILVIVO
          (previous live-born children) + 1, capped at 10; mother's age IDADEMAE.
  Colombia DANE Estadísticas Vitales (EEVV) births microdata, one zip per release from the
          NADA catalog (microdatos.dane.gov.co, direct download), 1998-2024; the 2008-2011 and
          2008-2018 releases hold several years. Order = N_HIJOSV (children born alive, including
          this one); year ANO. Mother's age EDAD_MADRE is a 5-year group code (1 = 10-14 ...
          9 = 50-54, 99 = not stated), stored as the group's first age.

    pixi run python analysis/NSO/scripts/births_by_order_download.py [mex] [bra] [col]

Writes data/NSO/<mex|bra|col>/counts/<file>.csv per raw file, then
analysis/NSO/intermediate/births_by_order_<mex|bra|col>.csv: year, age, order, births
(age -1 / order -1 = not stated), and births_by_file_<mex|bra|col>.csv: year, file, births
(file = registration year for Mexico, year of birth for Brazil and Colombia).
"""

import io
import sys
import time
import urllib.request
import zipfile

import numpy as np
import pandas as pd
import requests

from common.dbf import dbc_to_dbf, read_dbf, to_int
from common.paths import data_dir, intermediate_dir

UA = {"User-Agent": "Mozilla/5.0"}
MEX_URL = "https://www.inegi.org.mx/contenidos/programas/natalidad/microdatos/{y}/natalidad_base_datos_{y}_dbf.zip"
MEX_YEARS = range(1985, 2026)
BRA_URL = "ftp://ftp.datasus.gov.br/dissemin/publicos/SINASC/1996_/Dados/DNRES/DNBR{y}.dbc"
BRA_YEARS = range(1996, 2025)
MAX_ORDER = 10
# Colombia: data year -> NADA download URL of the release's births zip. 2017 and 2018 are in the
# 2008-2018 release, 2008-2011 in one zip.
COL_FILES = {
    **{y: f"https://microdatos.dane.gov.co/index.php/catalog/366/download/{5599 + 2 * (y - 1998)}" for y in range(1998, 2008)},
    "2008-2011": "https://microdatos.dane.gov.co/index.php/catalog/375/download/21415",
    "2012-2013": "https://microdatos.dane.gov.co/index.php/catalog/377/download/5824",
    2014: "https://microdatos.dane.gov.co/index.php/catalog/420/download/21435",
    2015: "https://microdatos.dane.gov.co/index.php/catalog/475/download/21432",
    2016: "https://microdatos.dane.gov.co/index.php/catalog/519/download/21429",
    "2017-2018": "https://microdatos.dane.gov.co/index.php/catalog/652/download/21423",
    2019: "https://microdatos.dane.gov.co/index.php/catalog/696/download/21426",
    2020: "https://microdatos.dane.gov.co/index.php/catalog/732/download/21085",
    2021: "https://microdatos.dane.gov.co/index.php/catalog/775/download/22160",
    2022: "https://microdatos.dane.gov.co/index.php/catalog/807/download/23133",
    2023: "https://microdatos.dane.gov.co/index.php/catalog/876/download/24250",
    2024: "https://microdatos.dane.gov.co/index.php/catalog/878/download/24461",
}
COL_AGE_GROUP = {k: 5 + 5 * k for k in range(1, 10)}  # EDAD_MADRE code -> first age of the group


def counts(year, age, order):
    age = np.where((age >= 10) & (age <= 60), age, -1)
    order = np.where(order >= 1, np.minimum(order, MAX_ORDER), -1)
    df = pd.DataFrame({"year": year, "age": age, "order": order})
    return df.value_counts().rename("births").reset_index()


def mex_file(reg_year):
    r = requests.get(MEX_URL.format(y=reg_year), headers=UA, timeout=600)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = next(n for n in z.namelist() if n.lower().startswith("nacim") and n.lower().endswith(".dbf"))
    tmp = data_dir("NSO") / "mex" / name
    tmp.write_bytes(z.read(name))
    try:
        d = read_dbf(tmp, {"ANO_NAC", "EDAD_MADN", "ORDEN_PART"})
        year = to_int(d["ANO_NAC"])
        width = d["ANO_NAC"].dtype.itemsize
        if width == 2:  # two-digit years, in files registered up to 1998; 99 = not stated
            year = np.where(year < 99, 1900 + year, -1)
        year = np.where((year >= 1900) & (year <= reg_year), year, -1)
        out = counts(year, to_int(d["EDAD_MADN"]), to_int(d["ORDEN_PART"]))
        del d
    finally:
        tmp.unlink()
    return out


def bra_file(birth_year):
    folder = data_dir("NSO") / "bra"
    dbc, dbf = folder / f"DNBR{birth_year}.dbc", folder / f"DNBR{birth_year}.dbf"
    for attempt in range(30):  # the FTP data connection often times out, sometimes for minutes
        try:
            with urllib.request.urlopen(BRA_URL.format(y=birth_year), timeout=120) as resp:
                dbc.write_bytes(resp.read())
            break
        except OSError as e:
            print(f"  DNBR{birth_year} attempt {attempt + 1}: {e}")
            time.sleep(10)
    else:
        raise RuntimeError(f"DNBR{birth_year}: download failed")
    try:
        dbc_to_dbf(dbc, dbf)
        d = read_dbf(dbf, {"IDADEMAE", "QTDFILVIVO"})
        prev = to_int(d["QTDFILVIVO"])
        order = np.where((prev >= 0) & (prev < 99), prev + 1, -1)
        out = counts(np.full(len(order), birth_year), to_int(d["IDADEMAE"]), order)
        del d
    finally:
        dbc.unlink(missing_ok=True)
        dbf.unlink(missing_ok=True)
    return out


def _col_members(z, prefix=""):
    """(name, bytes) of every births data file in a zip, opening nested zips. Prefers CSV/TXT."""
    out = []
    for n in z.namelist():
        low = n.lower()
        if low.endswith(".zip"):
            out += _col_members(zipfile.ZipFile(io.BytesIO(z.read(n))), prefix + n + "/")
        elif low.endswith((".csv", ".txt")) and not any(k in low for k in ("fet", "def", "dicc", "read")):
            out.append((prefix + n, z.read(n)))
    return out


def _col_read(name, raw):
    text = raw[:5000].decode("latin1")
    first = text.splitlines()[0]
    sep = max([",", ";", "	", "|"], key=first.count)
    d = pd.read_csv(io.BytesIO(raw), sep=sep, encoding="latin1", dtype=str, low_memory=False)
    d.columns = d.columns.str.strip().str.upper().str.replace('"', "")
    need = {"ANO", "EDAD_MADRE", "N_HIJOSV"}
    if not need <= set(d.columns):
        raise ValueError(f"{name}: missing {need - set(d.columns)} in {list(d.columns)[:40]}")
    return d[list(need)]


def col_file(key):
    r = requests.get(COL_FILES[key], headers=UA, timeout=900)
    r.raise_for_status()
    members = _col_members(zipfile.ZipFile(io.BytesIO(r.content)))
    if not members:
        raise ValueError(f"Colombia {key}: no CSV/TXT births file in the zip")
    parts = []
    for name, raw in members:
        d = _col_read(name, raw)
        year = pd.to_numeric(d.ANO, errors="coerce").fillna(-1).astype(int).to_numpy()
        code = pd.to_numeric(d.EDAD_MADRE, errors="coerce").fillna(99).astype(int)
        age = code.map(COL_AGE_GROUP).fillna(-1).astype(int).to_numpy()
        order = pd.to_numeric(d.N_HIJOSV, errors="coerce").fillna(-1).astype(int)
        order = np.where((order >= 1) & (order < 99), order, -1)
        print(f"  {name}: {len(d):,} rows, years {sorted(set(year))[:6]}, "
              f"age codes {sorted(code.unique())[:12]}", flush=True)
        parts.append(counts(year, age, order))
    out = pd.concat(parts).groupby(["year", "age", "order"], as_index=False).births.sum()
    if isinstance(key, int):
        out = out[out.year == key]
    return out


def run(code, years, fetch):
    folder = data_dir("NSO") / code / "counts"
    folder.mkdir(parents=True, exist_ok=True)
    for y in years:
        path = folder / f"{y}.csv"
        if path.exists():
            continue
        t = time.time()
        c = fetch(y)
        c.to_csv(path, index=False)
        print(f"{code} {y}: {c.births.sum():,} births in {time.time() - t:.0f}s", flush=True)
    all_ = pd.concat([pd.read_csv(folder / f"{y}.csv").assign(file=y) for y in years])
    # Colombia's releases are by year of birth, some spanning several years: file = year of birth.
    all_["file"] = pd.to_numeric(all_.file, errors="coerce").fillna(all_.year).astype(int)
    out = intermediate_dir("NSO")
    out.mkdir(parents=True, exist_ok=True)
    by_order = all_.groupby(["year", "age", "order"], as_index=False).births.sum()
    by_order.to_csv(out / f"births_by_order_{code}.csv", index=False)
    # births by year of birth and file (registration year for Mexico), for late-registration completion
    by_file = all_[all_.year > 0].groupby(["year", "file"], as_index=False).births.sum()
    by_file.to_csv(out / f"births_by_file_{code}.csv", index=False)
    print(f"Saved {out / f'births_by_order_{code}.csv'} and births_by_file_{code}.csv")


if __name__ == "__main__":
    which = sys.argv[1:] or ["mex", "bra"]
    if "mex" in which:
        run("mex", MEX_YEARS, mex_file)
    if "bra" in which:
        run("bra", BRA_YEARS, bra_file)
    if "col" in which:
        run("col", list(COL_FILES), col_file)
