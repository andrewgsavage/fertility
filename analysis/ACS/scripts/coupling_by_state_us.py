"""US women 15-44 living in a couple, by state, 5-year age band and education, with births in the past
12 months, ACS 1-year PUMS, 2008-2024.

Couple, births and education as in coupling_by_education_age_us.py: married with spouse present, or an
unmarried partner of the household reference person. Couples in someone else's home are missed.
State of residence is ST, or STATE from 2023.

Households are split at random into halves (a hash of SERIALNO), so that coupling can be measured in one
half and births in the other. Taken from the same women, their sampling errors are correlated, which would
create a link between the two across states.

Inputs: the national person zips, about 600 MB a year, from
  https://www2.census.gov/programs-surveys/acs/data/pums/<year>/1-Year/csv_pus.zip
  (2020: acs/experimental/2020/data/pums/1-Year/csv_pus.zip)
A year not already in data/ACS/ as acs_pus_<year>.zip is downloaded there and kept. Four years are done at a
time. Years can be given as arguments; their rows replace the same
years in the output.

Output: analysis/ACS/outputs/coupling_by_state_us.csv, weighted counts, and n (women in the sample).
"""

import subprocess
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
import zipfile

import acs_births_by_education as edu
import pandas as pd

from common.paths import data_dir, outputs_dir

YEARS = list(range(2008, 2025))
BASE = "https://www2.census.gov/programs-surveys/acs/"
COLS = {"SERIALNO", "PWGTP", "AGEP", "SEX", "MSP", "FER", "REL", "RELP", "RELSHIPP", "SCHL", "ST", "STATE"}
KEYS = ["state", "band", "education", "half"]
SUMS = ["women", "coupled", "births_coupled", "births_uncoupled", "n"]
OUT = outputs_dir("ACS") / "coupling_by_state_us.csv"


def url(year):
    if year == 2020:
        return BASE + "experimental/2020/data/pums/1-Year/csv_pus.zip"
    return BASE + f"data/pums/{year}/1-Year/csv_pus.zip"


def read(path):
    parts = []
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            with z.open(name) as f:
                for c in pd.read_csv(f, usecols=lambda c: c in COLS, chunksize=500_000, dtype={"SERIALNO": str}):
                    parts.append(c)
    return pd.concat(parts, ignore_index=True)


def women(p):
    """Women 15-44, with columns for each key and each weighted count."""
    p = p.rename(columns={"STATE": "ST"})
    if "RELSHIPP" in p:
        ref, partner = p.RELSHIPP == 20, p.RELSHIPP.isin([22, 24])
    else:
        rel = p.RELP if "RELP" in p else p.REL
        ref, partner = rel == 0, rel == 13
    cohab = partner | (ref & p.SERIALNO.isin(set(p.loc[partner, "SERIALNO"])))
    w = p[(p.SEX == 2) & p.AGEP.between(15, 44)].copy()
    coupled, birth = (w.MSP == 1) | cohab.loc[w.index], w.FER == 1
    lo = w.AGEP // 5 * 5
    w["state"], w["band"] = w.ST, lo.astype(str) + "-" + (lo + 4).astype(str)
    w["education"] = edu.education(w.SCHL)
    w["half"] = [zlib.crc32(s.encode()) % 2 for s in w.SERIALNO]
    w["women"] = w.PWGTP
    w["coupled"] = w.PWGTP.where(coupled, 0)
    w["births_coupled"] = w.PWGTP.where(coupled & birth, 0)
    w["births_uncoupled"] = w.PWGTP.where(~coupled & birth, 0)
    w["n"] = 1
    return w


def tabulate(p, year):
    out = women(p).groupby(KEYS)[SUMS].sum().astype(int).reset_index()
    out.insert(0, "year", year)
    return out


def run(year, count=tabulate):
    path = data_dir("ACS") / f"acs_pus_{year}.zip"
    if path.exists():
        return count(read(path), year)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    subprocess.run(["curl", "-sSf", "--retry", "5", "--retry-all-errors", "-C", "-", "-o", str(tmp), url(year)],
                   check=True)
    tmp.rename(path)
    return count(read(path), year)


def count_years(years, out, keys, count=tabulate):
    with ProcessPoolExecutor(4) as ex:
        jobs = {ex.submit(run, y, count): y for y in years}
        for j in as_completed(jobs):
            new = j.result()
            if out.exists():
                old = pd.read_csv(out)
                new = pd.concat([old[old.year != jobs[j]], new])
            new.sort_values(["year", *keys]).to_csv(out, index=False)
            print("counted", jobs[j], flush=True)


def main():
    count_years([int(a) for a in sys.argv[1:]] or YEARS, OUT, KEYS)


if __name__ == "__main__":
    main()
