"""NSSHB 2009 and 2018: penile-vaginal intercourse in the past year, read from a published paper.

Herbenick et al. 2022 (Arch Sex Behav 51:1419), Tables 1, 2 and 4, and the NSSHB key findings page.
Output: research/data/survey_nsshb_intercourse_past_year.csv
"""

import pandas as pd

from common.paths import REPO

PAPER = "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8604196/fullTextXML"
KEY = "https://nationalsexstudy.indiana.edu/keyfindings/index.html"
NO = "no penile-vaginal intercourse in past year (incl. never)"
ALL = "adolescents or adults answering"
rows = []


def add(year, sex, lo, hi, measure, value, n, url, loc):
    rows.append(dict(survey="NSSHB", country="USA", year=year, sex=sex, age_low=lo, age_high=hi, measure=measure,
                     denominator=ALL, value=value, unit="percent", n=n, weighted="yes", source_url=url, locator=loc))


for year, lo, hi, value, n in [("2009", 14, 17, 79.5, 807), ("2018", 14, 17, 89.0, 812),
                               ("2009", 18, 49, 23.5, 2945), ("2018", 18, 49, 28.1, 3554)]:
    add(year, "all", lo, hi, NO, value, n, PAPER, "Table 4; n is weighted")
# no, less than weekly, weekly or more: weighted counts, both years pooled
for lo, hi, t, (a, b, c) in [(14, 15, 1, (706, 39, 12)), (16, 17, 1, (664, 116, 62)), (18, 24, 2, (467, 254, 307)),
                             (25, 29, 2, (317, 521, 622)), (30, 39, 2, (403, 766, 770)), (40, 49, 2, (528, 818, 689))]:
    s = a + b + c
    loc = f"Table {t}, share computed from weighted counts; both years pooled"
    add("2009 and 2018", "all", lo, hi, NO, round(100 * a / s, 1), s, PAPER, loc)
    add("2009 and 2018", "all", lo, hi, "penile-vaginal intercourse less than once a week, past year", round(100 * b / s, 1), s, PAPER, loc)
    add("2009 and 2018", "all", lo, hi, "penile-vaginal intercourse at least once a week, past year", round(100 * c / s, 1), s, PAPER, loc)
add("2009", "male", 17, 17, "vaginal intercourse in past year", 40, "", KEY, "Key Findings page")
add("2009", "male", 17, 17, "vaginal intercourse in past 90 days", 27, "", KEY, "Key Findings page")
pd.DataFrame(rows).to_csv(REPO / "research" / "data" / "survey_nsshb_intercourse_past_year.csv", index=False,
                          encoding="utf-8", lineterminator="\n")
print(len(rows))
