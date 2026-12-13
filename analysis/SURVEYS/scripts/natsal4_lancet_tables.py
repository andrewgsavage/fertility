"""Natsal-4 (2022-24) sexual experience, partners and frequency by age and sex.

Transcribed from Tables 1 (women, pp. 4-5) and 2 (men, pp. 6-7) of Clifton et al. 2026, Lancet,
10.1016/S0140-6736(26)01766-6. Columns are 16-24, 25-34, 35-44, 45-59 and all (16-59); ages 16-17
come from the address-based sample only. `n` is the unweighted base of the column, before item
non-response. ci_low/ci_high are 95% CIs, or the interquartile range where the measure is a median.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/natsal4_lancet_tables.py
"""

import csv
import re

from common.paths import REPO

AGES = [(16, 24), (25, 34), (35, 44), (45, 59), (16, 59)]
N = {"women": [451, 1111, 1290, 1240, 4092], "men": [373, 605, 717, 885, 2580]}
PAGE = {"women": "Table 1, pp. 4-5", "men": "Table 2, pp. 6-7"}
T = {"women": """
ever_had_sex|62.3 (56.9-67.4)|93.6 (91.3-95.3)|94.7 (92.4-96.4)|95.3 (93.4-96.7)|88.9 (87.4-90.2)
had_sex_past_5_years|60.6 (55.1-65.9)|92.5 (90.1-94.3)|91.2 (88.5-93.3)|82.9 (80.0-85.4)|83.1 (81.5-84.7)
median_age_first_sex|18 (16-23)|16 (15-18)|17 (16-19)|17 (16-19)|17 (16-19)
had_sex_before_16|19.9 (16.0-24.5)|29.7 (26.7-33.0)|24.6 (21.8-27.7)|16.2 (13.9-18.8)|22.1 (20.6-23.7)
lifetime_partners_0|38.4 (33.3-43.8)|6.6 (4.8-9.0)|5.4 (3.7-7.8)|4.8 (3.4-6.9)|11.4 (10.1-12.9)
lifetime_partners_1|16.0 (12.4-20.5)|14.4 (11.9-17.5)|12.5 (10.3-15.1)|10.6 (8.5-13.2)|13.0 (11.6-14.4)
lifetime_partners_2|7.9 (5.5-11.4)|7.1 (5.5-9.1)|7.6 (6.0-9.6)|7.0 (5.3-9.0)|7.3 (6.4-8.4)
lifetime_partners_3_9|26.6 (22.0-31.7)|40.2 (36.7-43.9)|35.5 (32.4-38.7)|45.7 (42.1-49.3)|38.5 (36.7-40.4)
lifetime_partners_10plus|11.1 (8.0-15.2)|31.6 (28.3-35.2)|39.0 (35.8-42.4)|31.9 (28.7-35.3)|29.8 (28.0-31.6)
median_lifetime_partners|1 (0-5)|5 (2-12)|7 (2-14)|6 (3-10)|5 (2-10)
partners_past_year_0|44.0 (38.4-49.7)|13.5 (11.1-16.5)|16.8 (14.2-19.7)|30.0 (26.8-33.4)|25.4 (23.6-27.3)
partners_past_year_1|39.6 (34.2-45.2)|74.7 (71.3-77.9)|77.6 (74.5-80.4)|67.6 (64.2-70.8)|66.6 (64.6-68.6)
partners_past_year_2_4|13.7 (10.2-18.1)|8.6 (6.8-10.7)|4.7 (3.6-6.1)|2.2 (1.5-3.1)|6.4 (5.5-7.4)
partners_past_year_5plus|2.8 (1.4-5.5)|3.2 (1.9-5.3)|1.0 (0.5-1.8)|0.2 (0.1-0.6)|1.6 (1.1-2.2)
new_partner_past_year|21.7 (17.3-26.8)|17.4 (14.6-20.7)|8.3 (6.6-10.4)|3.2 (2.4-4.4)|11.2 (9.9-12.5)
median_times_past_4_weeks|0 (0-5)|3 (0-6)|2 (0-5)|0 (0-3)|1 (0-4)
""", "men": """
ever_had_sex|71.6 (65.5-77.0)|91.5 (88.2-93.9)|96.4 (94.1-97.8)|95.8 (93.4-97.4)|90.3 (88.6-91.7)
had_sex_past_5_years|70.9 (64.7-76.4)|89.9 (86.4-92.6)|91.8 (88.6-94.1)|88.8 (86.0-91.1)|86.2 (84.4-87.9)
median_age_first_sex|18 (16-20)|17 (16-20)|17 (16-20)|17 (16-19)|17 (16-20)
had_sex_before_16|19.3 (14.8-24.9)|23.6 (19.9-27.9)|20.0 (16.6-23.8)|19.2 (16.1-22.6)|20.4 (18.6-22.4)
lifetime_partners_0|28.7 (23.3-34.9)|8.7 (6.2-12.0)|3.7 (2.2-6.0)|4.2 (2.7-6.7)|9.9 (8.4-11.6)
lifetime_partners_1|26.0 (20.4-32.4)|16.1 (12.7-20.3)|11.2 (8.6-14.4)|8.2 (6.3-10.7)|14.2 (12.5-16.0)
lifetime_partners_2|8.2 (5.3-12.5)|8.9 (6.5-12.0)|5.8 (4.1-8.1)|6.1 (4.4-8.3)|7.1 (5.9-8.4)
lifetime_partners_3_9|26.5 (21.4-32.3)|29.9 (25.7-34.4)|35.1 (30.9-39.6)|36.4 (32.6-40.5)|32.7 (30.5-35.0)
lifetime_partners_10plus|10.6 (7.2-15.2)|36.4 (31.9-41.3)|44.2 (39.9-48.7)|45.1 (41.1-49.1)|36.2 (33.9-38.5)
median_lifetime_partners|1 (0-4)|5 (2-17)|7 (3-20)|8 (4-20)|5 (2-15)
partners_past_year_0|34.0 (28.1-40.4)|15.0 (11.8-18.8)|13.7 (10.8-17.1)|19.8 (16.8-23.1)|20.0 (18.1-22.1)
partners_past_year_1|41.9 (35.5-48.5)|66.4 (61.6-71.0)|71.8 (67.5-75.8)|71.7 (68.0-75.1)|64.7 (62.4-67.0)
partners_past_year_2_4|16.5 (12.4-21.5)|11.8 (9.0-15.3)|8.0 (6.1-10.4)|6.2 (4.5-8.5)|9.9 (8.5-11.5)
partners_past_year_5plus|7.7 (5.0-11.6)|6.8 (4.4-10.5)|6.5 (4.3-9.9)|2.3 (1.5-3.6)|5.4 (4.3-6.7)
new_partner_past_year|30.1 (24.5-36.4)|21.9 (17.9-26.6)|15.3 (12.2-19.0)|8.6 (6.6-11.1)|17.4 (15.5-19.4)
median_times_past_4_weeks|0 (0-4)|3 (0-6)|2 (0-4)|2 (0-4)|2 (0-5)
"""}
OUT = REPO / "research" / "data" / "survey_natsal4_lancet_by_age.csv"
URL = "https://doi.org/10.1016/S0140-6736(26)01766-6"
HEAD = ("survey country year sex age_low age_high measure denominator value unit n weighted "
        "source_url locator ci_low ci_high interval").split()

if __name__ == "__main__":
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(HEAD)
        for sex, block in T.items():
            for line in block.strip().splitlines():
                m, *cells = line.split("|")
                med = m.startswith("median")
                unit = ("years" if "age" in m else "partners" if "partners" in m else "times") if med else "percent"
                for (lo, hi), n, c in zip(AGES, N[sex], cells, strict=True):
                    v, a, b = re.fullmatch(r"([\d.]+) \(([\d.]+)-([\d.]+)\)", c).groups()
                    assert float(a) <= float(v) <= float(b), (sex, m, c)
                    w.writerow(["Natsal-4", "GBR", "2022-24", sex, lo, hi, m, "respondents with a valid answer", v, unit,
                                n, "yes", URL, PAGE[sex], a, b, "IQR" if med else "95% CI"])
