"""US women 15-50 living in a couple, by single year of age, education and school enrolment, with births in
the past 12 months, ACS 1-year PUMS.

Couple and births as in acs_births_by_union.py: married with spouse present, or an unmarried partner of the
household reference person. Couples in someone else's home are missed. The unmarried-partner code is REL 10 in
2006-2007 and REL/RELP 13 from 2008 (13 is institutional group quarters before that); RELSHIPP from 2019.
Education and enrolment as in acs_births_by_education.py (and _early.py for the 2006-2007 SCHL codes).

Inputs (download into data/ACS/ - not tracked in git, about 600 MB each), renamed acs_pus_<year>.zip:
  https://www2.census.gov/programs-surveys/acs/data/pums/<year>/1-Year/csv_pus.zip (2006: <year>/csv_pus.zip)
Years can be given as arguments, so files can be counted one at a time: their rows replace the same years in
the output.

Output: analysis/ACS/outputs/coupling_by_education_age_us.csv, weighted counts.
"""

import sys

import acs_births_by_education as edu
import acs_births_by_education_early as early
import acs_births_by_union as union
import pandas as pd

from common.paths import outputs_dir

YEARS = [2006, 2007, *edu.YEARS]
KEYS = ["age", "education", "enrolled"]


def tabulate(year):
    union.COLS = ["SERIALNO", "PWGTP", "AGEP", "SEX", "MSP", "FER", "REL", "RELP", "RELSHIPP", "SCHL", "SCH"]
    p = union.read_year(year)
    if "RELSHIPP" in p:
        ref, partner = p.RELSHIPP == 20, p.RELSHIPP.isin([22, 24])
    else:
        rel = p.RELP if "RELP" in p else p.REL
        ref, partner = rel == 0, rel == (10 if year < 2008 else 13)
    cohab = partner | (ref & p.SERIALNO.isin(set(p.loc[partner, "SERIALNO"])))
    w = p[(p.SEX == 2) & p.AGEP.between(15, 50)].copy()
    coupled, birth = (w.MSP == 1) | cohab.loc[w.index], w.FER == 1
    edu.EDUCATION = early.EDUCATION if year < 2008 else FULL
    w["age"], w["education"], w["enrolled"] = w.AGEP, edu.education(w.SCHL), w.SCH.isin([2, 3])
    w["women"] = w.PWGTP
    w["coupled"] = w.PWGTP.where(coupled, 0)
    w["births_coupled"] = w.PWGTP.where(coupled & birth, 0)
    w["births_uncoupled"] = w.PWGTP.where(~coupled & birth, 0)
    w["n"] = 1
    out = w.groupby(KEYS)[["women", "coupled", "births_coupled", "births_uncoupled", "n"]].sum().reset_index()
    out.insert(0, "year", year)
    return out


FULL = edu.EDUCATION


def main():
    years = [int(a) for a in sys.argv[1:]] or YEARS
    path = outputs_dir("ACS") / "coupling_by_education_age_us.csv"
    new = pd.concat([tabulate(y) for y in years])
    if path.exists():
        old = pd.read_csv(path)
        new = pd.concat([old[~old.year.isin(years)], new])
    new.astype({k: int for k in ("women", "coupled", "births_coupled", "births_uncoupled")}).sort_values(
        ["year", *KEYS]).to_csv(path, index=False)
    print("counted", years)


if __name__ == "__main__":
    main()
