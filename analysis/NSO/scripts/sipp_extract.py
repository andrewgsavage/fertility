"""Small yearly extracts of the US Survey of Income and Program Participation (SIPP) public-use files, for
coupling_by_wealth_us.py: one record per person aged 15 and over in December, with their wealth and partner, and the 240
replicate weights of those aged 20-39.

The files are open and in the public domain: https://www2.census.gov/programs-surveys/sipp/data/datasets/. A file named for
one year asks about the year before. The main files are 0.1-0.2 GB zipped and 3-7 GB unzipped with about 5,000 columns, and
the replicate weights 0.5-1.1 GB zipped. So that memory stays small, lines are read one at a time and cut down to the
wanted columns here: pandas parses every column of a chunk even with usecols. Run one year at a time.

  pixi run python analysis/NSO/scripts/sipp_extract.py people 2024       (reference year)
  pixi run python analysis/NSO/scripts/sipp_extract.py replicates 2024   (after people)

Writes data/SIPP/people_<year>.csv.gz and data/SIPP/replicates_<year>.npz (not tracked in git). The downloads can be deleted
afterwards. A third argument stops after that many lines, as a test, and writes nothing.
"""

import csv
import gzip
import subprocess
import sys
import zipfile

import numpy as np

from common.paths import data_dir

DATA = data_dir("SIPP")
URL = "https://www2.census.gov/programs-surveys/sipp/data/datasets/"
# Reference year -> main file and replicate weights. The 2014 panel has one file per yearly interview (wave).
FILES = {2012 + w: (f"2014/w{w}/pu2014w{w}_csv.zip", f"2014/w{w}/rw14w{w}.zip") for w in range(1, 5)}
FILES |= {y - 1: (f"{y}/pu{y}_csv.zip", f"{y}/rw{y}_csv.zip") for y in range(2018, 2026)}

COLUMNS = ["SSUID", "PNUM", "SPANEL", "SWAVE", "ESEX", "TAGE_EHC", "EEDUC", "WPFINWGT", "EINTMODE",
           "EMS_EHC", "EPNSPOUS_EHC", "EPNCOHAB_EHC", "EPNSPOUSE", "EPNCOHAB",  # partners in December and at the interview
           "TNETWORTH", "TVAL_AST", "TDEBT_AST", "TEQ_HOME", "TVAL_HOME", "TEQ_VEH", "TVAL_RET", "TVAL_BANK", "TEQ_BUS",
           "TDEBT_ED", "TDEBT_USEC"]
RELATION = [f"RREL{i}" for i in range(1, 23)]  # to each person they lived with in the month
PARTNERS = {"1", "2", "3", "4"}  # spouses and unmarried partners, of either sex
REPLICATES = 240


def download(path):
    file = DATA / path.rsplit("/", 1)[1]
    if not file.exists():
        part = file.with_suffix(".part")
        subprocess.run(["curl", "-sfL", "--retry", "3", "-o", str(part), URL + path], check=True)
        part.replace(file)
    return file


def december(file, lines=None):
    """Column positions by upper-case name, then the fields of each December record."""
    with zipfile.ZipFile(file) as z, z.open(next(n for n in z.namelist() if n.lower().endswith(".csv"))) as f:
        names = {c: i for i, c in enumerate(f.readline().decode("latin-1").strip().upper().split("|"))}
        yield names
        at = names["MONTHCODE"]
        for n, line in enumerate(f, 1):
            if line.split(b"|", at + 1)[at].strip() in (b"12", b"12.0"):
                fields = line.decode("latin-1").rstrip("\r\n").split("|")
                if len(fields) != len(names):
                    raise ValueError(f"line {n} has {len(fields)} fields, not {len(names)}")
                yield fields
            if n == lines:
                return


def people(year, lines):
    rows = december(download(FILES[year][0]), lines)
    names = next(rows)
    found = [c for c in COLUMNS if c in names]
    relation = [names[c] for c in RELATION if c in names]
    print(f"{year}: {len(names):,} columns; lacks {[c for c in COLUMNS + RELATION if c not in names] or 'none'}", flush=True)
    at, age = [names[c] for c in found], names["TAGE_EHC"]
    target = DATA / f"people_{year}.csv.gz"
    part, n, young = target.with_suffix(".part"), 0, 0
    with gzip.open(part, "wt", newline="", encoding="utf-8") as out:
        w = csv.writer(out)
        w.writerow(found + ["partner_rrel"])
        for r in rows:
            if r[age] and float(r[age]) >= 15:
                w.writerow([r[i] for i in at] + [int(any(r[i] in PARTNERS for i in relation))])
                n, young = n + 1, young + (20 <= float(r[age]) <= 39)
    part.unlink() if lines else part.replace(target)
    print(f"{year}: {n:,} people aged 15 and over in December, {young:,} aged 20-39", flush=True)


def replicates(year, lines):
    with gzip.open(DATA / f"people_{year}.csv.gz", "rt", encoding="utf-8") as f:
        wanted = {(r["SSUID"], int(r["PNUM"])) for r in csv.DictReader(f) if 20 <= float(r["TAGE_EHC"]) <= 39}
    rows = december(download(FILES[year][1]), lines)
    names = next(rows)
    stem = "REPWGT" if "REPWGT1" in names else "REPWT"
    full = names.get(f"{stem}0")  # the full weight, which some files leave out; the main file has it too
    at, sid, pnum = [names[f"{stem}{i}"] for i in range(1, REPLICATES + 1)], names["SSUID"], names["PNUM"]
    keys, weights = [], []
    for r in rows:
        if (key := (r[sid], int(r[pnum]))) in wanted:
            keys.append(key)
            weights.append(np.array(["nan" if full is None else r[full]] + [r[i] for i in at], dtype="float32"))
    if not lines:
        np.savez_compressed(DATA / f"replicates_{year}.npz", ssuid=np.array([k[0] for k in keys]),
                            pnum=np.array([k[1] for k in keys]), weights=np.stack(weights))
    print(f"{year}: replicate weights for {len(keys):,} of {len(wanted):,} people aged 20-39", flush=True)


if __name__ == "__main__":
    what, year = {"people": people, "replicates": replicates}[sys.argv[1]], int(sys.argv[2])
    what(year, int(sys.argv[3]) if len(sys.argv) > 3 else None)
