"""People aged 25-39 in the American Community Survey, one row a person, with who they live with, for splits that
by_education.py doesn't make: race and ethnicity, birthplace, and the local area (PUMA).

Living arrangement, education and child are defined as in by_education.us(), which this must match.
origin: Hispanic (HISP over 1), then White, Black and Asian or Pacific Islander among other people (RAC1P 1, 2, 6-7),
and Other, which includes two or more races. abroad: foreign-born (NATIVITY 2).
PUMA codes are the 2000 areas to 2011, the 2010 areas in 2012-2021 and the 2020 areas from 2022.

Inputs: data/ACS/acs_pus_<year>.zip
Outputs: data/NSO/living_arrangements/usa/people_<year>.csv.gz, pumas_<year>.csv (everyone in each PUMA) and
births_<year>.csv.gz (women aged 15-44, in any household, with birth = gave birth in the past 12 months)
Run: python us_people.py [births] [years]. One year at a time, in chunks of 200,000 rows, because
reading whole files used too much memory. Years already extracted are skipped unless named.
"""

import gzip
import sys
import zipfile

import by_education as be
import numpy as np
import pandas as pd

from common.paths import data_dir

OUT = be.ROOT / "usa"
YEARS = [y for y in range(2008, 2025) if y != 2020]


CHUNK = 200_000


def chunks(f, cols):
    """Chunks that end at the end of a household. The files list each household's members together."""
    rest = None
    for c in pd.read_csv(f, usecols=cols, dtype={"SERIALNO": str}, chunksize=CHUNK):
        if rest is not None:
            c = pd.concat([rest, c], ignore_index=True)
        last = c.SERIALNO == c.SERIALNO.iloc[-1]
        rest = c[last]
        yield c[~last].reset_index(drop=True)
    yield rest.reset_index(drop=True)


def classify(d, rel):
    role = pd.Series("else", index=d.index)
    for k, codes in be.ACS_CODES[rel].items():
        role[d[rel].isin(codes)] = k
    hh = pd.Series(pd.factorize(d.SERIALNO)[0], index=d.index)
    has = lambda m: hh.isin(hh[m])
    size = hh.map(hh.value_counts())
    partner = (d.MSP == 1) | role.isin(["spouse", "partner"]) | ((role == "head") & has(role.isin(["spouse", "partner"])))
    parents = (role == "child") | (role.isin(["head", "sibling"]) & has(role == "parent"))
    d["cat"] = np.select([partner, (role == "head") & (size == 1), parents], ["partner", "alone", "parents"], "other")
    d["kid"] = (role.isin(["head", "spouse", "partner"]) & has((role == "child") & (d.AGEP < 18))) | d.SFR.isin([2, 3])
    d["private"] = role != "gq"
    d = d[d.AGEP.between(15, 44)].copy()
    d["edu"] = be.lat.level(d.SCHL, [16, 17, 18, 19], [20, 21, 22, 23, 24])
    d["origin"] = np.select([d.HISP > 1, d.RAC1P == 1, d.RAC1P == 2, d.RAC1P.isin([6, 7])], ["Hispanic", "White", "Black", "Asian"], "Other")
    d["abroad"] = d.NATIVITY == 2
    d["income"] = (d.PINCP * d.ADJINC / 1e6).round()
    return d.rename(columns={"SEX": "sex", "AGEP": "age", "PWGTP": "w"})


PEOPLE = ["state", "puma", "sex", "age", "edu", "origin", "abroad", "cat", "kid", "income", "w"]
WOMEN = ["state", "puma", "age", "edu", "origin", "abroad", "cat", "birth", "w"]


def extract(y, out=OUT, births_only=False):
    pumas, n, tmp, tmp_b = [], 0, out / f"people_{y}.part", out / f"births_{y}.part"
    with zipfile.ZipFile(data_dir("ACS") / f"acs_pus_{y}.zip") as z, gzip.open(tmp, "wt", compresslevel=3, newline="") as g, \
            gzip.open(tmp_b, "wt", compresslevel=3, newline="") as gb:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            with z.open(name) as f:
                header = f.readline().decode().strip().split(",")
            rel = next(r for r in be.ACS_CODES if r in header)
            st = "ST" if "ST" in header else "STATE"
            cols = ["SERIALNO", "SEX", "AGEP", "MSP", "PWGTP", "SCHL", "SFR", "HISP", "RAC1P", "NATIVITY", "PINCP", "ADJINC", "PUMA", "FER", st, rel]
            with z.open(name) as f:
                for d in chunks(f, cols):
                    d = d.rename(columns={st: "state", "PUMA": "puma"})
                    pumas.append(d.groupby(["state", "puma"]).PWGTP.sum())
                    p = classify(d, rel)
                    b = p[p.sex == 2].assign(birth=lambda t: (t.FER == 1).astype(int))
                    p = p[p.age.between(25, 39) & p.private]
                    b[WOMEN].to_csv(gb, index=False, header=n == 0)
                    p[PEOPLE].to_csv(g, index=False, header=n == 0)
                    n += len(p)
    tmp_b.replace(out / f"births_{y}.csv.gz")
    if births_only:
        tmp.unlink()
        return n
    pd.concat(pumas).groupby(level=[0, 1]).sum().rename("people").reset_index().to_csv(out / f"pumas_{y}.csv", index=False)
    tmp.replace(out / f"people_{y}.csv.gz")
    return n


if __name__ == "__main__":
    births = "births" in sys.argv  # only births_<year>.csv.gz, for years whose people file exists
    for y in [int(a) for a in sys.argv[1:] if a.isdigit()] or [y for y in YEARS if not (OUT / f"people_{y}.csv.gz").exists()]:
        print(y, extract(y, births_only=births), flush=True)
