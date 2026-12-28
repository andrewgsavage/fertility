"""US women and births in the past 12 months by single year of age and education, 2006 and 2007.

Extends acs_births_by_education.py back from 2008, in a separate file so the charts that start in 2008 are
unchanged. SCHL has 16 codes before 2008 instead of 24: less than high school = 1-8, high school = 9
(diploma or equivalent), some college = 10-12 (some college, associate degree), bachelor's or more = 13-16.
The education question was reworded in 2008, so check the 2007-2008 step before joining the two.

Inputs (download into data/ACS/ - not tracked in git, about 530 MB each), renamed acs_pus_<year>.zip:
  https://www2.census.gov/programs-surveys/acs/data/pums/2006/csv_pus.zip
  https://www2.census.gov/programs-surveys/acs/data/pums/2007/1-Year/csv_pus.zip

Outputs: analysis/ACS/outputs/acs_births_by_education_2006_2007.csv (weighted counts) and
fertility_by_education_us_curves_2006_2007.csv (births per 1,000 women not enrolled in school, by single
year of age, 3-year moving average, as fertility_by_education_us_curves.csv).
"""

import acs_births_by_education as acs
import pandas as pd
from fertility_by_education_us import curves

from common.paths import outputs_dir

YEARS = [2006, 2007]
EDUCATION = [
    (1, 8, "Less than high school"),
    (9, 9, "High school"),
    (10, 12, "Some college"),
    (13, 16, "Bachelor's or more"),
]


def main():
    acs.EDUCATION = EDUCATION
    d = pd.concat([acs.tabulate(y) for y in YEARS])
    d.to_csv(outputs_dir("ACS") / "acs_births_by_education_2006_2007.csv", index=False)
    curves(d).round(1).to_csv(outputs_dir("ACS") / "fertility_by_education_us_curves_2006_2007.csv", index=False)


if __name__ == "__main__":
    main()
