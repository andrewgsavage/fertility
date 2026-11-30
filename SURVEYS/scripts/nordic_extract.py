"""Build research/data/survey_*.csv for the Nordic surveys.

Usage: python -I nordic_extract.py <SURVEYS/data dir> <out dir>
Literal blocks are transcribed from the opened document; the rest is parsed from downloaded files.
"""
import csv
import itertools
import json
import sys

import pymupdf

D, OUT = sys.argv[1], sys.argv[2]
COLS = "survey,country,year,sex,age_low,age_high,measure,denominator,value,unit,n,weighted,source_url,locator".split(",")
files = {}


def add(fn, survey, country, year, sex, lo, hi, measure, denom, value, unit, n, w, url, loc):
    files.setdefault(fn, []).append([survey, country, year, sex, lo, hi, measure, denom, value, unit, n, w, url, loc])


PC = "percent"
PCC = "percent (read from chart)"

# ---- Norway: Seksualvaneundersokelsen 1987-2002 (FHI report)
FHI = "https://www.fhi.no/globalassets/dokumenterfiler/rapporter/2009-og-eldre/rapport-fra-seksualvaneundersokelsene-i-1987-1992-1997-og-2002-pdf.pdf"
S = "Seksualvaneundersokelsen"
Y4 = ["1987", "1992", "1997", "2002"]
HI = {"1987": "", "1992": "", "1997": 49, "2002": 49}
NOTE = "; sample was 18-60, report does not state whether the table is cut at 49"
for sex, vals in (("male", [7.7, 7.7, 6.2, 4.4]), ("female", [5.1, 4.3, 4.3, 3.2])):
    for y, v in zip(Y4, vals):
        add("seksualvane_never_sex", S, "NOR", y, sex, 18, HI[y], "never had intercourse", "all respondents", v, PC, "", "", FHI,
            "Table 3, p. 6" + ("" if HI[y] else NOTE))
for sex, vals in (("male", [18.2, 18.4, 18.2, 17.5]), ("female", [17.2, 17.5, 17.4, 17.1])):
    for y, v in zip(Y4, vals):
        add("seksualvane_age_first_sex", S, "NOR", y, sex, 18, 22, "median age at first intercourse (Kaplan-Meier)", "all respondents", v,
            "years", "", "", FHI, "Table 4, p. 6")
T5 = """13 2.9 2.7 3.6 4.1 1.8 1.8 2.2 3.3
14 7.5 7.8 7.4 8.7 5.8 6.0 8.3 9.2
15 18.3 17.2 18.1 19.5 16.6 17.0 21.1 23.5
16 34.8 31.8 32.5 32.6 37.5 35.8 41.6 45.7
17 49.4 45.4 51.9 50.2 57.0 54.4 59.3 64.5
18 67.4 65.2 68.1 67.2 73.1 71.3 74.5 78.4
19 76.9 74.5 77.3 76.3 82.5 80.1 83.9 86.3
20 85.4 82.4 84.9 83.5 89.2 87.0 89.3 91.1
21 89.2 85.5 89.0 87.3 92.4 90.1 92.5 93.4
22 92.2 89.2 91.9 90.7 94.6 92.2 94.5 95.2
23 94.7 91.9 94.1 93.1 96.0 93.7 96.0 96.6
24 96.5 93.2 96.0 95.2 97.3 94.5 97.6 97.4"""
for line in T5.split("\n"):
    p = line.split()
    for i, v in enumerate(p[1:]):
        y = Y4[i % 4]
        add("seksualvane_age_first_sex", S, "NOR", y, "male" if i < 4 else "female", 18, HI[y],
            f"first intercourse at or before age {p[0]}", "not stated", v, PC, "", "", FHI,
            "Table 5, p. 6 (all ages pooled)" + ("" if HI[y] else NOTE))
PM = [[10.6, 16.2, 13.8, 9.9], [7.8, 10.6, 6.3, 10.2], [16.6, 22.2, 20.8, 21.5], [17.1, 19.1, 22.5, 25.0], [47.8, 32.0, 36.5, 33.4]]
PF = [[12.2, 14.3, 13.5, 12.7], [8.5, 12.2, 9.6, 9.5], [19.2, 26.9, 23.3, 23.4], [22.3, 22.9, 24.0, 27.4], [37.8, 23.7, 29.6, 27.1]]
for sex, rows in (("male", PM), ("female", PF)):
    for k, r in zip(("1", "2", "3-5", "6-10", "11 or more"), rows):
        for y, v in zip(Y4, r):
            add("seksualvane_partners", S, "NOR", y, sex, 18, 49, f"lifetime partners: {k}",
                "not living with a partner, never same-sex contact", v, PC, "", "", FHI, "Table 7, p. 7")

# ---- Norway 2020
T21 = "https://doi.org/10.1080/14681994.2021.1912316"
FR = ["no times", "once", "2 or 3 times", "once a week", "2 or 3 times per week", "once a day", "more often than once a day"]
for sex, dn, n, vs in (
    ("both", "all respondents", 3693, [36.8, 12.0, 22.3, 11.9, 15.0, 1.5, .5]),
    ("male", "all respondents", 1930, [34.5, 12.8, 24.1, 12.7, 14.0, 1.2, .5]),
    ("female", "all respondents", 1763, [39.3, 11.1, 20.2, 11.1, 16.1, 1.8, .4]),
    ("male", "not partnered", 401, [74.1, 9.0, 10.7, 3.7, 2.2, .2, 0.0]),
    ("male", "partnered", 1526, [24.2, 13.9, 27.6, 15.0, 17.2, 1.5, .7]),
    ("female", "not partnered", 473, [83.3, 6.6, 6.3, 1.3, 2.1, .4, 0.0]),
    ("female", "partnered", 1288, [23.2, 12.8, 25.3, 14.7, 21.2, 2.3, .5]),
):
    for l, v in zip(FR, vs):
        add("seksualvane_frequency", S, "NOR", "2020", sex, 18, 89, f"intercourse (vaginal, anal or oral) past month: {l}", dn, v, PC, n, "", T21, "Table 2, p. 7")
for lo, h, n, vs in ((18, 29, 500, [9.0, 7.4, 23.8, 19.4, 34.8, 4.2, 1.4]), (30, 44, 874, [15.6, 14.1, 31.5, 15.4, 20.3, 2.2, 1.0]),
                     (45, 59, 704, [24.4, 15.9, 27.1, 13.5, 18.0, .9, .1]), (60, 89, 736, [42.8, 14.3, 22.0, 12.4, 7.7, .8, 0.0])):
    for l, v in zip(FR, vs):
        add("seksualvane_frequency", S, "NOR", "2020", "both", lo, h, f"intercourse (vaginal, anal or oral) past month: {l}", "partnered", v, PC, n, "", T21, "Table 3, p. 7")
F22 = "https://pmc.ncbi.nlm.nih.gov/articles/PMC9734895/"
AG = [(70, 89), (60, 69), (50, 59), (40, 49), (30, 39), (18, 29)]
for sex, m, ns, ev, md in (
    ("female", "receptive vaginal sex", [180, 267, 300, 268, 375, 441], [70.6, 76.0, 80.3, 89.2, 87.2, 83.9], [20.2, 18.1, 17.7, 17.3, 17.4, 17.7]),
    ("male", "insertive vaginal sex", [327, 273, 383, 302, 385, 314], [64.5, 79.5, 79.6, 84.8, 84.7, 73.2], [21.2, 18.6, 18.7, 18.9, 18.5, 18.6]),
):
    for (lo, h), n, e, d in zip(AG, ns, ev, md):
        add("seksualvane_never_sex", S, "NOR", "2020", sex, lo, h, f"ever had {m} (penis, fingers or object)", "heterosexual respondents", e, PC, n, "", F22, "Table 1")
        add("seksualvane_age_first_sex", S, "NOR", "2020", sex, lo, h, f"median age at first {m} (Kaplan-Meier)", "heterosexual respondents", d, "years", n, "", F22, "Table 2")

C06 = "https://psykologtidsskriftet.no/asset/article/2008/06/Samleiefrekvens-prevalens-og-prediktorer-i-et-tilfeldig-utvalg-norske-gifte-og-samboende-heteroseksuelle-par/Samleiefrekvens-prevalens-og-prediktorer-i-et-tilfeldig-utvalg-norske-gifte-og-samboende-heteroseksuelle-par.pdf"
FL = ["5-6 times a week", "3-4 times a week", "1-2 times a week", "once a fortnight", "less often", "none"]
for sex, lo, h, n, vs in (
    ("male", 20, 35, 71, [1.4, 18.3, 42.3, 22.5, 7.0, 8.5]), ("male", 36, 50, 174, [1.1, 7.5, 45.4, 22.4, 12.6, 10.9]),
    ("male", 51, 67, 144, [1.4, 6.9, 38.9, 21.5, 16.0, 15.3]), ("female", 20, 35, 93, [1.1, 11.8, 39.8, 29.0, 10.8, 7.5]),
    ("female", 36, 50, 194, [.5, 14.4, 37.6, 23.7, 12.4, 11.3]), ("female", 51, 67, 101, [2.0, 5.0, 35.6, 23.8, 20.8, 12.9]),
):
    for l, v in zip(FL, vs):
        add("norcouples2006_frequency", "Norwegian couples survey 2006 (Synovate MMI)", "NOR", "2006", sex, lo, h, f"intercourse past 30 days: {l}",
            "married or cohabiting opposite-sex couples", v, PC, n, "", C06, "Table 2, pp. 14-15")

# ---- Ungdata
U25 = "https://kudos.dfo.no/documents/396463/files/48092.pdf"
U24 = "https://kudos.dfo.no/documents/103156/files/40699.pdf"
NM = {U25: "Ungdata 2025, p. 40", U24: "Ungdata 2024, p. 40"}
for u, y, g in ((U25, "2023-2025", {"male": [38, 51, 61], "female": [41, 55, 66]}), (U24, "2023-2024", {"male": [39, 53, 61], "female": [42, 56, 66]})):
    for sex, vs in g.items():
        for c, v in zip(("Vg1", "Vg2", "Vg3"), vs):
            add("ungdata_ever_sex", "Ungdata", "NOR", y, sex, "", "", "ever had intercourse", f"pupils in upper secondary year {c}", v, PC, "", "", u, NM[u] + ", printed chart value")
for y, m, f, u in (("2017-2019", 51, 55, U25), ("2018-2020", 52, 56, U25), ("2021", 50, 56, U25), ("2022", 48, 54, U24),
                   ("2022-2024", 48, 54, U25), ("2023-2024", 49, 55, U24), ("2023-2025", 48, 53, U25)):
    for sex, v in (("male", m), ("female", f)):
        add("ungdata_ever_sex", "Ungdata", "NOR", y, sex, "", "", "ever had intercourse", "pupils in upper secondary, all years", v, PC, "", "", u, NM[u] + ", printed chart value")
for y, u, g in (("2023-2025", U25, {"male": [4, 10, 21, 37, 51], "female": [2, 10, 23, 42, 55]}),
                ("2023-2024", U24, {"male": [4, 10, 20, 35, 51], "female": [3, 11, 26, 45, 60]})):
    for sex, vs in g.items():
        for a, v in zip((14, 15, 16, 17, 18), vs):
            add("ungdata_ever_sex", "Ungdata", "NOR", y, sex, "", "", f"first intercourse before age {a}", "all pupils in upper secondary year Vg3", v, PC, "", "", u,
                NM[u] + ", printed chart value" + ("; text gives 20 boys and 26 girls before 16, as in the 2024 report" if u == U25 and a == 16 else ""))

# ---- Sweden SRHR
P17 = "https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/sexuell-och-reproduktiv-halsa-och-rattigheter-i-sverige-2017/?pub=60999"
P24 = "https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/sexuell-och-reproduktiv-halsa-och-rattigheter-srhr-i-sverige-2024/?pub=158186"
BA = [(16, 29), (30, 44), (45, 64), (65, 84)]
L17 = ["no sex", "a few times", "once a month", "2-3 times a month", "once a week", "several times a week"]
D17 = "those answering the frequency question (12,384 of 14,547); the 2024 report calls 'ever had sex' the 2017 filter question"
for sex, fig, n, g in (("female", 4, 6939, [[5, 18, 8, 19, 19, 32], [8, 16, 12, 28, 19, 18], [21, 19, 10, 21, 16, 13], [58, 15, 7, 10, 7, 3]]),
                       ("male", 5, 5445, [[13, 21, 8, 18, 12, 29], [7, 17, 13, 24, 18, 21], [15, 16, 13, 25, 16, 15], [40, 21, 9, 15, 11, 5]])):
    for (lo, h), vs in zip(BA, g):
        for l, v in zip(L17, vs):
            add("srhr_frequency", "SRHR", "SWE", "2017", sex, lo, h, f"sex past 12 months: {l}", D17, v, PC, "", "yes", P17,
                f"Sexlivet del A, Figure {fig}, printed chart value; n={n} all ages")
for sex, v in (("female", 22), ("male", 18)):
    add("srhr_frequency", "SRHR", "SWE", "2017", sex, 16, 84, "sex past 12 months: no sex", D17, v, PC, "", "yes", P17, "Sexlivet del A, text above Figure 4")
add("srhr_frequency", "SRHR", "SWE", "2017", "male", 16, 29, "lacked a sex partner past 12 months", "answered the sex-life question", 29, PC, "", "yes", P17, "Sexlivet del A, 'Sexpartner'")
L24 = ["several times a week or more", "some time each week", "some time each month", "one or a few times", "no sex"]
B24 = {
    "female": [[26.39, 27.67, 23.76, 15.86, 5.56], [17.59, 30.08, 30.0, 14.81, 6.99], [11.2, 26.02, 26.32, 18.5, 17.52], [3.08, 15.79, 21.95, 13.91, 44.81]],
    "male": [[24.81, 22.18, 18.47, 20.17, 13.76], [17.77, 27.2, 29.29, 16.38, 8.81], [11.75, 27.28, 31.22, 16.31, 12.91], [6.49, 19.47, 26.58, 16.0, 30.83]],
}
PR = {("female", 16, 0): 26.5, ("female", 16, 4): 5.7, ("female", 65, 4): 44.9, ("male", 16, 0): 24.9, ("male", 16, 4): 13.9, ("male", 65, 4): 30.9}
D24 = "answered yes to 'Have you had physical sex with anyone?'"
for sex, g in B24.items():
    fig = 2 if sex == "female" else 3
    for (lo, h), vs in zip(BA, g):
        for k, (l, v) in enumerate(zip(L24, vs)):
            pr = PR.get((sex, lo, k))
            add("srhr_frequency", "SRHR", "SWE", "2024", sex, lo, h, f"physical sex past 12 months: {l}", D24, pr if pr else round(v + .1, 1),
                PC if pr else PCC, "", "yes", P24,
                f"text under Figure {fig}" if pr else f"Figure {fig}, bar height in pixels plus 0.1 (mean offset against the six values printed in the text)")
for sex, v in (("both", 17.2), ("male", 17.5), ("female", 16.9)):
    add("srhr_age_first_sex", "SRHR", "SWE", "2024", sex, 16, 84, "mean age at first sex", "ever had sex", v, "years", "", "yes", P24, "'Sexuell debut'")
add("srhr_never_sex", "SRHR", "SWE", "2024", "female", 65, 84, "answered no to 'Have you had physical sex with anyone?'", "all respondents", 37.8, PC, "", "yes", P24,
    "Discussion of filter question: the report says it was misread; 87.2% of these women have given birth")

# ---- Sweden UngKAB, Skolbarns halsovanor
K15 = "https://www.fohm.se/contentassets/11272529714342b390d40fe3200f48cf/sexualitet-halsa-bland-unga-sverige-01186-2017-1-webb.pdf"
K23 = "https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/u/ungas-halsa-relationer-och-sexliv-resultat-fran-ungkab23/?pub=141028"
for y, u, loc, vs in (("2015", K15, "p. 52", (("both", 81), ("female", 86), ("male", 76))), ("2023", K23, "'Andel som haft sex'", (("both", 73), ("female", 78), ("male", 69)))):
    for sex, v in vs:
        add("ungkab_ever_sex", "UngKAB", "SWE", y, sex, 16, 29, "ever had sex", "all respondents", v, PC, "", "yes", u, loc)
for y, u, loc, vs in (("2015", K15, "p. 53", (("female", 16.1), ("male", 16.6))), ("2023", K23, "'Andel som haft sex'", (("both", 16.7), ("female", 16.4), ("male", 17)))):
    for sex, v in vs:
        add("ungkab_age_first_sex", "UngKAB", "SWE", y, sex, 16, 29, "mean age at first sex", "ever had sex", v, "years", "", "yes", u, loc)
DN3 = "unclear: p. 56 text says those who had ever had sex, but 55% with none at 16-19 is too high for that and fits all respondents"
for (lo, h), vs in {(16, 19): [54.6, 25.5, 9.3, 4.2, 2.9, 1.5, .9, 1.1], (20, 24): [22.5, 49.9, 10.4, 6.6, 3.7, 3.3, .4, 3.2], (25, 29): [10.9, 67.5, 8.5, 4.5, 3.7, 2.5, 0, 2.3]}.items():
    for l, v in zip(("none", "1", "2", "3", "4", "5", "6-10", "10 or more"), vs):
        add("ungkab_partners_past_year", "UngKAB", "SWE", "2015", "both", lo, h, f"partners past 12 months: {l}", DN3, v, PC, "", "yes", K15, "Table 3, p. 57")
for sex, v in (("female", 19), ("male", 33)):
    add("ungkab_partners_past_year", "UngKAB", "SWE", "2015", sex, 16, 29, "partners past 12 months: none", DN3, v, PC, "", "yes", K15, "p. 56")
for sex, v, m in (("both", 51, "single"), ("both", 46, "in a relationship"), ("female", 54, "in a relationship"), ("male", 40, "in a relationship")):
    add("ungkab_partnership", "UngKAB", "SWE", "2023", sex, 16, 29, m, "all respondents", v, PC, "", "yes", K23, "'Relationsstatus'")
SK = "https://www.fohm.se/contentassets/48b881b57779498595394ca05525d5d8/skolbarns-halsovanor-sverige-2021-2022-nationella-resultat.pdf"
for y, sex, v in (("2001-2002", "female", 31), ("2021-2022", "female", 24), ("2001-2002", "male", 25), ("2009-2010", "male", 32), ("2021-2022", "male", 22)):
    add("skolbarn_ever_sex", "Skolbarns halsovanor (HBSC Sweden)", "SWE", y, sex, 15, 15, "ever had intercourse", "all 15-year-olds", v, PC, "", "", SK, "p. 98, text")

# ---- Finland FINSEX
KO = "https://www.vaestoliitto.fi/uploads/2020/12/3fd15898-between-sexual-desire-and-reality.pdf"
FA = [(18, 24), (25, 34), (35, 44), (45, 54), (55, 64), (65, 74)]
F2 = FA[:5] + [(65, 79)]


def fin(fn, sex, measure, denom, table, unit, url, loc, ages=FA):
    for y, vs in table.items():
        yr, _, note = y.partition("|")
        for (lo, h), v in zip(ages, vs):
            add(fn, "FINSEX", "FIN", yr, sex, lo, h, measure, denom, v, unit, "", "", url, loc + ("; " + note if note else ""))


MEAN = "mean number of intercourse per month"
TPM = "times per month (read from chart)"
fin("finsex_frequency", "male", MEAN, "all respondents", {"1971": [7.0, 8.1, 6.4, 4.5], "1992": [5.6, 8.1, 7.5, 6.5, 4.2, 2.3],
    "1999": [7.2, 8.0, 6.1, 6.0, 4.8, 2.1], "2007": [7.3, 5.9, 5.0, 5.1, 4.3, 2.7]}, TPM, KO, "Figure 33, p. 130")
fin("finsex_frequency", "female", MEAN, "all respondents", {"1971": [7.7, 7.4, 5.5, 3.4], "1992": [7.3, 6.9, 6.3, 4.7, 2.5, .9],
    "1999|printed legend calls this series 2007; legend looks swapped, see the 2007 rows": [7.4, 6.5, 6.7, 5.1, 3.4, 1.8],
    "2007|printed legend calls this series 1999; assigned to 2007 because it matches the p. 130 text means for 2007 (5.8 at 18-34, 4.7 at 35-54, 2.5 at 55-74) and the text says 2007 is below 1999": [6.7, 5.2, 5.0, 4.5, 3.0, 1.5]},
    TPM, KO, "Figure 34, p. 131")
B3 = ((18, 34), (35, 54), (55, 74))
for sex, vs, wk in (("male", [6.3, 5.0, 3.7], [66, 65, 53]), ("female", [5.8, 4.7, 2.5], [62, 60, 35])):
    for (lo, h), v, w in zip(B3, vs, wk):
        add("finsex_frequency", "FINSEX", "FIN", "2007", sex, lo, h, MEAN, "all respondents", v, "times per month", "", "", KO, "p. 130, text")
        add("finsex_frequency", "FINSEX", "FIN", "2007", sex, lo, h, "had sex in the last week", "all respondents", w, PC, "", "", KO, "p. 127, text")
for sex, a, o in (("male", 10, 17), ("female", 14, 32)):
    add("finsex_no_sex_past_year", "FINSEX", "FIN", "2007", sex, 18, 74, "a year or more since last sex", "all respondents", a, PC, "", "", KO, "p. 127, text")
    add("finsex_no_sex_past_year", "FINSEX", "FIN", "2007", sex, 55, 74, "a year or more since last sex", "all respondents", o, PC, "", "", KO, "p. 127, text")
NA = [(18, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49)]
for c, sn, y, M, F in (("NOR", "Seksualvaneundersokelsen (NEM)", "1997", [47, 53, 54, 62, 60, 46, 50], [52, 60, 59, 57, 59, 58, 52]),
                       ("FIN", "FINSEX", "2007", [59, 53, 57, 44, 39, 42, 58], [50, 57, 46, 51, 47, 48, 38])):
    for sex, vs, l in (("male", M, "Figure 31"), ("female", F, "Figure 32")):
        for (lo, h), v in zip(NA, vs):
            add("finsex_frequency" if c == "FIN" else "seksualvane_frequency", sn, c, y, sex, lo, h, "intercourse at least once a week in last month",
                "not stated", v, PCC, "", "", KO, l + ", p. 129")
fin("finsex_age_first_sex", "female", "first intercourse before age 18", "not stated", {"1971": [42, 22, 18, 7], "1992": [61, 60, 42, 28, 16, 8],
    "1999": [77, 61, 62, 32, 13, 17], "2007": [74, 68, 60, 60, 32, 18]}, PCC, KO, "Figure 18, p. 86")
fin("finsex_age_first_sex", "male", "first intercourse before age 18", "not stated", {"1971": [60, 41, 32, 38], "1992": [58, 58, 48, 36, 42, 36],
    "1999": [52, 50, 46, 43, 14, 22], "2007": [64, 54, 51, 45, 40, 19]}, PCC, KO, "Figure 19, p. 87")
VP = "https://www.vaestoliitto.fi/artikkelit/ketka-haluavat-paljon-seksia/"
VE = "https://www.vaestoliitto.fi/artikkelit/ketka-eivat-halua-seksia/"
fin("finsex_frequency", "male", "intercourse at least twice a week", "not stated", {"1971": [39, 50, 36, 20], "1992": [35, 49, 46, 37, 20, 4],
    "1999": [38, 47, 36, 35, 24, 4], "2007": [43, 34, 25, 27, 21, 8], "2015": [32, 26, 27, 29, 21, 10]}, PCC, VP, "Kuvio 1", F2)
fin("finsex_frequency", "female", "intercourse at least twice a week", "not stated", {"1971": [45, 44, 32, 13], "1992": [44, 42, 39, 27, 12, 3],
    "1999": [41, 37, 38, 28, 14, 5], "2007": [39, 25, 28, 20, 13, 4], "2015": [42, 25, 21, 16, 14, 4]}, PCC, VP, "Kuvio 2", F2)
fin("finsex_no_sex_past_year", "male", "no intercourse in the past year", "single", {"2015": [6, 17, 34, 36, 55, 68]}, PCC, VE, "Kuvio 4")
fin("finsex_no_sex_past_year", "female", "no intercourse in the past year", "single", {"2015": [7, 27, 38, 55, 79, 86]}, PCC, VE, "Kuvio 4")
for sex, v in (("male", 26), ("female", 45)):
    add("finsex_no_sex_past_year", "FINSEX", "FIN", "2015", sex, 18, 79, "no intercourse in the past year", "single", v, PC, "", "", VE, "text above Kuvio 4")

# ---- Finland school health survey
for i, g in ((3142, "pupils in grades 8 and 9"), (3147, "students in years 1 and 2 of general upper secondary"), (3152, "students in years 1 and 2 of vocational institutions")):
    for sex in ("male", "female"):
        rows = json.load(open(f"{D}/sotkanet/{i}_{sex}.json", encoding="utf8"))
        for x in sorted((x for x in rows if x["region"] == 658), key=lambda x: x["year"]):
            add("kouluterveyskysely_ever_sex", "Kouluterveyskysely (THL)", "FIN", x["year"], sex, "", "", "ever had intercourse", g, x["value"], PC, "", "",
                f"https://sotkanet.fi/rest/1.1/json?indicator={i}&genders={sex}", f"Sotkanet indicator {i}, region 658 (whole country)")

# ---- Denmark SEXUS
SX = "https://files.projektsexus.dk/2019-10-26_SEXUS-rapport_2017-2018"
doc = pymupdf.open(f"{D}/sexus/sexus_rapport_2017_2018.pdf")
EV = "ever had sex with a person of the other sex"
PY = "had sex with a person of the other sex in the past year"


def num(s):
    return float(s.replace(".", "").replace(",", "."))


for tab, page, fn, m, dn in (
    ("3.06", 106, "never_sex", "no sexual experience with others", "all respondents"),
    ("3.15", 136, "partnership", "has spouse, steady partner or boyfriend/girlfriend", "all respondents"),
    ("3.21", 172, "age_first_sex", "first sex with a person of the other sex before age 15", EV),
    ("3.22", 180, "partners", "lifetime partners of the other sex: 1", EV),
    ("3.23", 182, "partners", "lifetime partners of the other sex: 10 or more", EV),
    ("3.24", 186, "no_sex", "no sex with a person of the other sex in the past year", EV),
    ("3.25", 188, "partners", "3 or more partners of the other sex in the past year", EV),
    ("3.26", 194, "no_sex", "no sex with a person of the other sex in the past 4 weeks", PY),
    ("3.27", 196, "frequency", "sex with a person of the other sex 10 or more times in the past 4 weeks", PY),
    ("3.28", 200, "frequency", "sex with a person of the other sex in the past 7 days", EV),
    ("3.29", 204, "never_sex", "ever had vaginal intercourse with a person of the other sex", EV),
    ("3.30", 206, "frequency", "vaginal intercourse with a person of the other sex in the past 7 days", "ever had vaginal intercourse"),
):
    ls = [l.strip() for l in doc[page - 1].get_text().split("\n") if l.strip()]
    assert any(l.startswith("Tabel " + tab) for l in ls)
    sex, got = None, 0
    for k, l in enumerate(ls):
        if l.startswith("Alder, m"):
            sex = "male"
        elif l.startswith("Alder, k"):
            sex = "female"
        elif l.startswith("Bop"):
            sex = None
        elif l in ("Mænd", "Kvinder"):
            row = ("male" if l == "Mænd" else "female", 15, 89)
        elif sex and l.endswith(" år") and (l[0].isdigit() or l[0] == "≥"):
            a = l[:-3]
            lo, h = (75, 89) if a[0] == "≥" else map(int, a.split("-"))
            row = (sex, lo, h)
        else:
            continue
        if l.startswith(("Alder", "Bop")):
            continue
        # label, percent, odds ratio, CI or "(reference)", n
        assert ls[k + 3].startswith("("), (tab, ls[k:k + 5])
        add("sexus_" + fn, "Project SEXUS", "DNK", "2017-2018", *row, m, dn, num(ls[k + 1]), PC, int(num(ls[k + 4])), "yes", SX, f"Table {tab}, p. {page}")
        got += 1
    assert got == 16, (tab, got)


# ---- registers and household statistics
def js(path):
    d = json.load(open(path, encoding="utf8"))
    ids = d["id"]
    cats = [sorted(d["dimension"][i]["category"]["index"], key=d["dimension"][i]["category"]["index"].get) for i in ids]
    v = d["value"]
    for n, key in enumerate(itertools.product(*cats)):
        yield dict(zip(ids, key)), (v[n] if isinstance(v, list) else v.get(str(n)))


for k, v in js(f"{D}/ssb/06831.json"):
    if v is None:
        continue
    lo, h = k["Alder"].split("-")
    add("ssb_partnership", "SSB cohabitation statistics (surveys)", "NOR", k["Tid"], "female" if k["Kjonn"] == "2" else "male", lo, h,
        {"16": "cohabiting", "17": "married", "18": "not in a union"}[k["Samboere"]], "all persons", v, PC, "", "", "https://www.ssb.no/statbank/table/06831", "table 06831")
rows, tot = {}, {}
for k, v in js(f"{D}/ssb/06090.json"):
    t = (k["Tid"], k["Kjonn"], k["Alder"])
    tot[t] = tot.get(t, 0) + (v or 0)
    rows[t + (k["Samlivsform"],)] = v or 0
for (y, s, a, f), v in rows.items():
    if a in ("18-29", "30-44", "45-66"):
        lo, h = a.split("-")
        add("ssb_partnership", "SSB household register", "NOR", y, "female" if s == "2" else "male", lo, h,
            {"01": "married, in couple", "02": "cohabiting", "03": "not in couple"}[f], "persons in private households",
            round(100 * v / tot[(y, s, a)], 2), PC, tot[(y, s, a)], "register", "https://www.ssb.no/statbank/table/06090", "table 06090, 1 January; break between 2013 and 2014")
SC = {"Bsamm": "cohabiting", "Bgift": "married or registered partner, in couple", "BBarn": "living with parent(s), no own partner or child",
      "Bensm": "living alone", "Bensf": "lone parent", "Bbild": "other, not living alone"}
for f, tb in (("HushallT07_2011_2024", "HushallT07"), ("HushallT07CKM_2025_allhouseholds", "HushallT07CKM")):
    rows, tot = {}, {}
    for k, v in js(f"{D}/scb/{f}.json"):
        t = (k["Tid"], k["Kon"], k["Alder"])
        tot[t] = tot.get(t, 0) + (v or 0)
        rows[t + (k["Hushallsstallning"],)] = v or 0
    for (y, s, a, h), v in rows.items():
        if h in SC:
            add("scb_partnership", "SCB household register", "SWE", y, "male" if s == "1" else "female", a, a, SC[h], "all registered persons (incl. household unknown)",
                round(100 * v / tot[(y, s, a)], 2), PC, tot[(y, s, a)], "register", "https://www.statistikdatabasen.scb.se/goto/sv/ssd/" + tb, f"table {tb}, 31 December")
for f in ("MAN07209_1998_2012", "MAN07209_2013_2026"):
    r = {}
    for k, v in js(f"{D}/hagstofa/{f}.json"):
        r[(k["Ár"], k["Kyn"], k["Aldur"], k["Hjúskaparstétt"])] = v or 0
    for y, s, a in sorted({x[:3] for x in r}):
        c = {x: r[(y, s, a, x)] for x in "0123456789"}
        for mm, v in (("cohabiting", c["2"] + c["6"] + c["8"]), ("married, living with spouse", c["3"]), ("married, separate domiciles", c["4"]),
                      ("single (not married or cohabiting)", c["1"] + c["5"] + c["7"]), ("marital status unknown", c["9"])):
            add("hagstofa_partnership", "Statistics Iceland register", "ISL", y, "male" if s == "1" else "female", a, a, mm, "all persons (incl. unknown marital status)",
                round(100 * v / c["0"], 2), PC, c["0"], "register", "https://px.hagstofa.is/pxen/pxweb/en/Ibuar/Ibuar__fjolsk__Fjolskyldan/MAN07209.px",
                "MAN07209, 1 January; consensual union = categories 2, 6, 8")

for fn, rows in files.items():
    with open(f"{OUT}/survey_{fn}.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        w.writerows(rows)
    print(fn, len(rows))
