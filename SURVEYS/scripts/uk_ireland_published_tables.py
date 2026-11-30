"""Extracts of published UK and Irish tables (Natsal, HSE 2010, ISSHR, ICCP-2003, GUI) to research/data/survey_*.csv."""
import csv
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from common.paths import data_dir  # noqa: E402

D = data_dir("SURVEYS")
P = D / "natsal-papers"
COLS = "survey country year sex age_low age_high measure denominator value unit n weighted source_url locator".split()
OUT = {}


def add(f, *v):
    assert len(v) == len(COLS), v
    OUT.setdefault(f, []).append(dict(zip(COLS, ["" if x is None else x for x in v])))


def tx(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip().replace("·", ".")


def rows(pmc, tid):
    for tw in ET.parse(P / f"{pmc}.xml").getroot().iter("table-wrap"):
        if tw.get("id") == tid:
            return [[tx(c) for c in tr] for tr in tw.iter("tr")]
    raise KeyError(tid)


def num(s):
    return re.match(r"-?[\d.]+", s.strip()).group()


def pm(k):
    return f"https://pmc.ncbi.nlm.nih.gov/articles/{k}/"


YR = {"Natsal-1": "1990-91", "Natsal-2": "1999-2001", "Natsal-3": "2010-12", "Natsal-4": "2022-24"}

# PMC6503462 (Wellings 2019): no sex, and sex 10+ times, in the past 4 weeks, three waves
for tid, sex, tab in (("tbl1", "women", "Table 1"), ("tbl2", "men", "Table 2")):
    m = None
    for r in rows("PMC6503462", tid):
        if r[0].startswith("No sex last month"):
            m, f = "no_sex_past_4_weeks", "natsal_no_sex_past_month"
        elif r[0].startswith("Sex 10"):
            m, f = "sex_10_or_more_times_past_4_weeks", "natsal_frequency"
        elif r[0].startswith("Would prefer"):
            m = None
        g = re.fullmatch(r"(\d\d)-(\d\d)", r[0])
        if m and (g or r[0] == "Overall"):
            a = (g[1], g[2]) if g else (16, 44)
            for w, c in (("Natsal-1", 1), ("Natsal-2", 2), ("Natsal-3", 4)):
                add(f, w, "GBR", YR[w], sex, *a, m, "all in age group (never had sex counted as none)", num(r[c]), "%", "", "yes", pm("PMC6503462"), tab)

# PMC5723633 (Lewis 2017) Table 1: ever vaginal intercourse at 16-18, 19-21, 22-24
DN = {
    "men": [(384, 445, 656), (480, 365, 565), (560, 390, 492), (1424, 1200, 1713)],
    "women": [(484, 465, 758), (619, 483, 631), (707, 477, 729), (1810, 1425, 2118)],
}
AGES = [(16, 18), (19, 21), (22, 24), (16, 24)]
sex, take = None, False
for r in rows("PMC5723633", "tbl1"):
    if r[0] in ("Men", "Women") and len(r) < 5:
        sex = r[0].lower()
    if r[0] == "Vaginal intercourse":
        take = True
    elif r[0] == "%" and take:
        take = False
        for i, v in enumerate(r[1:]):
            w = f"Natsal-{i % 3 + 1}"
            add("natsal_never_had_sex", w, "GBR", YR[w], sex, *AGES[i // 3], "ever_had_vaginal_intercourse_opposite_sex", "all in age group", v, "%", DN[sex][i // 3][i % 3], "yes", pm("PMC5723633"), "Table 1")

# PMC3899021 (Mercer 2013): Natsal-3 by age
AG = [(16, 24), (25, 34), (35, 44), (45, 54), (55, 64), (65, 74), (16, 74)]
N3 = {"men": [1729, 1525, 806, 794, 772, 667, 6293], "women": [2140, 2487, 1215, 1123, 1030, 874, 8869]}
LOC = " (n = whole age group before item non-response)"
for tid, sex, tab, opp in (("tbl2", "men", "Table 2", "female"), ("tbl3", "women", "Table 3", "male")):
    sec = ""
    for r in rows("PMC3899021", tid):
        j = " ".join(r)
        for k, s in (
            ("Number of partners over the lifetime", "life"),
            ("Number of partners in past year", "year"),
            ("Number of occasions of sexual intercourse", "occ"),
            ("At least one new partner", ""),
            ("Vaginal sex in past 4 weeks", ""),
        ):
            if k in j:
                sec = s
        if len(r) < 8:
            continue
        vals = r[-8:-1]
        lab = r[0] or r[1]
        out = None
        if r[0].startswith("Age (years)"):
            out = ("natsal_age_first_sex", "median_age_first_heterosexual_intercourse", "as published (participants reporting it)", "years")
        elif sec == "life" and lab == "0":
            out = ("natsal_never_had_sex", f"no_{opp}_partners_in_lifetime", "all in age group; opposite-sex partners only", "%")
        elif sec == "year" and (lab in ("0", "1") or lab in ("≥2", "2+")):
            out = ("natsal_partners_past_year", f"{opp}_partners_past_year_{'2plus' if '2' in lab else lab}", "all in age group; opposite-sex partners only", "%")
        elif sec == "occ" and lab.startswith(("Mean", "Median")):
            out = ("natsal_frequency", lab.split()[0].lower() + "_occasions_sex_past_4_weeks_opposite_sex", "had an opposite-sex partner in the past year", "occasions")
        elif lab.startswith("Vaginal sex in past 4 weeks"):
            out = ("natsal_no_sex_past_month", "vaginal_sex_past_4_weeks", "all in age group", "%")
        if out:
            f, m, den, unit = out
            for a, v, n in zip(AG, vals, N3[sex]):
                add(f, "Natsal-3", "GBR", YR["Natsal-3"], sex, *a, m, den, num(v), unit, n, "yes", pm("PMC3899021"), tab + LOC)
MAR = {"Married": "married_or_civil_partnership", "Cohabitation": "cohabiting", "Previously": "previously_married", "Single": "single_never_married"}
for r in rows("PMC3899021", "tbl1"):
    if len(r) == 15 and r[0] and r[0].split()[0] in MAR:
        for s, off in (("men", 1), ("women", 8)):
            for a, v, n in zip(AG, r[off:off + 7], N3[s]):
                add("natsal_partnership", "Natsal-3", "GBR", YR["Natsal-3"], s, *a, MAR[r[0].split()[0]], "all in age group; living apart together not separated", num(v), "%", n, "yes", pm("PMC3899021"), "Table 1")

# PMC10447381 (Natsal-COVID wave 2) Table 3
CA = [(18, 24), (25, 29), (30, 34), (35, 44), (45, 59), (18, 59)]
T3 = rows("PMC10447381", "T3")
CN, sex = {}, None
for r in T3:
    if r[0] in ("Women", "Men"):
        sex = r[0].lower()
    if r[0].startswith("Denominator"):
        CN[sex] = [re.sub(r"\D.*", "", x.replace(" ", "")) for x in r[1:7]]
sec = ""
for r in T3:
    if r[0] in ("Women", "Men"):
        sex = r[0].lower()
    if r[0].startswith(("Occasions", "Frequency of", "Number of", "Denominator")):
        sec = r[0]
    out = None
    if r[0].startswith("Occasions"):
        out = ("median_occasions_sex_past_4_weeks", "natsal_covid_frequency", "occasions")
    elif sec.startswith("Frequency of vaginal") and r[0][:6] in ("Not in", "Less t", "At lea"):
        out = ({"Not in": "no_sex_past_4_months", "Less t": "sex_less_than_weekly_past_4_months", "At lea": "sex_at_least_weekly_past_4_months"}[r[0][:6]], "natsal_covid_frequency", "%")
    elif sec.startswith("Number of sexual partners, past year") and r[0][:1] in ("0", "1", "2"):
        out = (f"partners_past_year_{r[0].split()[0].replace('+', 'plus')}", "natsal_covid_partners_past_year", "%")
    if out:
        m, f, u = out
        for a, v, n in zip(CA, r[1:7], CN[sex]):
            add(f, "Natsal-COVID wave 2", "GBR", "2021", sex, *a, m, "sexually experienced, web panel", num(v), u, n, "yes", pm("PMC10447381"), "Table 3 (n = denominator for partners)")

# Natsal-4: Sex Stats for Britain, displayed chart labels
G = {"2": "women", "1": "men"}
AT = {"-": (16, 59), "1": (16, 24), "2": (25, 34), "3": (35, 44), "4": (45, 59)}
REL = {
    "1": "married or civil partnership and living together",
    "2": "steady relationship and living together",
    "3": "steady relationship and not living together",
    "4": "not in a steady relationship",
}
CH = [
    ("never_had_sex", ["ever_had_sex", "never_had_sex"]),
    ("age_first_sex", ["age_first_sex_13_15", "age_first_sex_16_17", "age_first_sex_18_19", "age_first_sex_20plus", "not_had_sex_yet"]),
    ("partners_lifetime", [f"lifetime_partners_{x}" for x in ("0", "1", "2", "3_4", "5_9", "10plus")]),
    ("partners_past_year", [f"partners_past_year_{x}" for x in ("0", "1", "2plus")]),
    ("frequency", [f"sex_{x}_times_past_4_weeks" for x in ("0", "1_2", "3_5", "6plus")]),
    ("vaginal_sex_past_year", ["no_vaginal_sex_past_year_opposite_sex", "vaginal_sex_past_year_opposite_sex"]),
]
U = "https://www.openlearn-natsal.co.uk/comparing-natsal-statistics/"
for line in open(D / "natsal-4" / "sex_stats_tool_readings.txt", encoding="utf8"):
    if line.startswith("#"):
        continue
    t = line.split()
    rel, g, a, n = t[:4]
    if rel != "-":
        add("natsal4_partnership_counts", "Natsal-4", "GBR", "2022-24", G[g], *AT[a], "participants: " + REL[rel], "unweighted count of participants, not a prevalence", n, "participants", n, "no", U, "displayed count with filters gender, age group, relationship status")
    if t[4] == "hidden":
        continue
    for (f, ms), c in zip(CH, t[4:], strict=True):
        lab, ans = c.split("/")
        L = lab.split(",")
        k = len(ms)
        assert len(L) == 2 * k, line
        for m, v in zip(ms, L[k:]):
            q = "" if v in ("<1", ">99") else v
            den = ("cisgender participants" if f.startswith("vag") else "all participants") + (f"; {REL[rel]}" if rel != "-" else "")
            add("natsal4_" + f, "Natsal-4", "GBR", "2022-24", G[g], *AT[a], m, den, q, "% (rounded chart label)", ans, "yes", U, "Sex Stats for Britain tool with filters" + (f"; shown as {v}" if not q else ""))

# Lancet infographics on the Natsal-4 site (printed labels) and the abstract of the behaviour paper
INF = "https://www.natsal.ac.uk/researchers/natsal-4/infographics/"
for s, vs in (("women", (19.4, 18.2, 18.9, 37.7)), ("men", (19.8, 19.5, 18.2, 28.4))):
    for w, v in zip(YR, vs):
        add("natsal_never_had_sex", w, "GBR", YR[w], s, 16, 24, "never_had_sex", "all in age group", v, "%", "", "yes", INF, "SOCIAL-02.png printed labels")
for s, vs in (("women", (4, 4, 3, 2)), ("men", (4, 3, 3, 2))):
    for w, v in zip(YR, vs):
        add("natsal_frequency", w, "GBR", YR[w], s, 16, 44, "median_occasions_sex_past_4_weeks", "all in age group (never had sex counted as none)", v, "occasions", "", "yes", INF, "SOCIAL-01.png printed labels")
AB = "https://doi.org/10.1016/S0140-6736(26)01766-6"
for m, v in (("ever_had_sex", 89.4), ("had_sex_past_year", 77.0), ("one_partner_past_year", 65.5)):
    add("natsal4_headlines", "Natsal-4", "GBR", "2022-24", "both", 16, 59, m, "all participants", v, "%", 6719, "yes", AB, "abstract, read on Europe PMC (PMID 43078112)")
for s, v in (("women", 21.7), ("men", 30.1)):
    add("natsal4_headlines", "Natsal-4", "GBR", "2022-24", s, 16, 24, "new_partner_past_year", "all in age group", v, "%", "", "yes", AB, "abstract, read on Europe PMC (PMID 43078112)")

# Health Survey for England 2010, chapter 6 (read from rendered pages)
H = "https://files.digital.nhs.uk/publicationimport/pub03xxx/pub03023/heal-surv-eng-2010-resp-heal-ch6-sex.pdf"
HA = [(16, 24), (25, 34), (35, 44), (45, 54), (55, 69), (16, 69)]
HN = {"men": (322, 401, 512, 521, 723, 2479), "women": (396, 582, 698, 726, 799, 3201)}


def hse(f, s, m, den, vs, unit="%", tab="Table 6.1"):
    for a, v, n in zip(HA, vs, HN[s], strict=True):
        add(f, "HSE 2010", "England", "2010", s, *a, m, den, v, unit, n, "yes", H, tab + " (n = base for the opposite-sex question)")


for s, t in (
    ("men", [(32, 5, 3, 2, 2, 8), (7, 5, 6, 13, 28, 12), (41, 75, 85, 81, 67, 70), (8, 6, 3, 2, 2, 4), (8, 5, 2, 2, 1, 4), (3, 3, 1, 1, 0, 2), (0, 1, 0, 0, "", 0), (30.5, 4.2, 1.3, 0.6, 1.2, 7.1)]),
    ("women", [(26, 2, 2, 2, 1, 6), (4, 6, 8, 19, 36, 15), (53, 86, 88, 77, 62, 74), (9, 4, 2, 1, 0, 3), (6, 2, 1, 0, 0, 2), (1, 0, 0, "", "", 0), (1, "", "", 0, "", 0), (26.2, 2.0, 1.5, 1.1, 1.2, 5.7)]),
):
    hse("hse2010_never_had_sex", s, "never_had_sex_with_opposite_sex", "all in age group", t[0])
    hse("hse2010_never_had_sex", s, "never_had_sex_with_men_or_women", "all in age group", t[7])
    for m, v in zip(("had_sex_before_but_none_past_year", "partners_past_year_1", "partners_past_year_2", "partners_past_year_3_4", "partners_past_year_5_9", "partners_past_year_10plus"), t[1:7]):
        hse("hse2010_partners_past_year", s, m, "all in age group; opposite-sex partners", v)
for s, b, med in (("men", (22, 21, 25, 18, 15, 20), (17, 17, 17, 17, 18, 17)), ("women", (27, 18, 14, 10, 4, 14), (16, 17, 17, 18, 18, 17))):
    hse("hse2010_age_first_sex", s, "first_sex_before_16_opposite_sex", "all in age group", b, "%", "Table 6.2")
    hse("hse2010_age_first_sex", s, "median_age_first_sex_opposite_sex", "all in age group (life table)", med, "years", "Table 6.2")

# ISSHR 2004-05, Ireland
S = "https://www.esri.ie/system/files/publications/BKMNEXT084_Main%20Report.pdf"


def irl(f, s, a, m, den, v, unit, n, loc):
    add(f, "ISSHR", "IRL", "2004-05", s, *a, m, den, v, unit, n, "yes", S, loc)


I5 = [(18, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49), (50, 54), (55, 59), (60, 64)]
T61 = {
    "men": ((84.3, 95.0, 95.4, 97.2, 98.3, 94.6, 95.1, 95.3, 90.0), (17, 17, 18, 18, 19, 19, 19, 20, 22), (16.9, 17.7, 18.2, 18.8, 19.6, 19.6, 20.2, 21.5, 23.0), (759, 454, 247, 300, 347, 309, 265, 302, 205)),
    "women": ((81.8, 94.7, 97.9, 97.8, 97.7, 97.9, 98.5, 94.7, 95.6), (17, 18, 18, 19, 20, 20, 21, 22, 23), (17.4, 18.1, 18.9, 19.8, 20.6, 20.7, 21.7, 22.1, 23.1), (908, 587, 357, 573, 441, 389, 366, 368, 242)),
}
for s, (ev, md, mn, n) in T61.items():
    for i, a in enumerate(I5):
        irl("isshr_never_had_sex", s, a, "ever_had_vaginal_sex", "all in age group", ev[i], "%", n[i], "Table 6.1, p. 144")
        irl("isshr_age_first_sex", s, a, "median_age_first_vaginal_sex", "all in age group (Kaplan-Meier)", md[i], "years", n[i], "Table 6.1, p. 144")
        irl("isshr_age_first_sex", s, a, "mean_age_first_vaginal_sex", "all in age group (Kaplan-Meier)", mn[i], "years", n[i], "Table 6.1, p. 144")
I10 = [(18, 24), (25, 34), (35, 44), (45, 54), (55, 64), (18, 64)]
PL = {"men": ((11.9, 4.3, 2.9, 5.5, 7.3, 6.3), (759, 701, 647, 574, 507, 3188)), "women": ((15.3, 3.1, 2.8, 2.2, 5.6, 5.8), (908, 966, 1014, 755, 610, 4253))}
for s, (v, n) in PL.items():
    for a, x, k in zip(I10, v, n):
        irl("isshr_never_had_sex", s, a, "no_heterosexual_partner_in_lifetime", "all in age group; opposite-sex partners", x, "%", k, "Appendix Table 5.1, p. 329")
PY = {
    "men": ([(17.3, 13.6, 9.8, 15.3, 23.8, 15.4), (45.6, 71.0, 82.0, 80.8, 72.2, 70.3), (15.7, 7.2, 2.6, 2.1, 2.5, 6.2), (12.5, 5.7, 3.6, 1.5, 1.2, 5.1), (6.5, 1.4, 2.0, 0.1, 0.3, 2.2), (2.5, 1.1, 0, 0.2, 0, 0.8)], (758, 700, 644, 573, 506, 3181)),
    "women": ([(22.2, 11.1, 14.9, 21.0, 34.5, 19.7), (61.5, 82.9, 82.8, 78.14, 65.4, 74.9), (9.0, 4.5, 1.2, 0.9, 0.2, 3.3), (5.1, 0.8, 1.2, 0, 0, 1.5), (1.9, 0.6, 0, 0, 0, 0.5), (0.4, 0, 0, 0, 0, 0.1)], (908, 965, 1014, 753, 610, 4250)),
}
for s, (tab, n) in PY.items():
    for c, v in zip(("0", "1", "2", "3_4", "5_9", "10plus"), tab):
        for a, x, k in zip(I10, v, n):
            irl("isshr_partners_past_year", s, a, f"heterosexual_partners_past_year_{c}", "all in age group; opposite-sex partners", x, "%", k, "Appendix Table 5.3, p. 331")
FR = ["less_than_twice_a_year", "less_than_monthly", "less_than_weekly", "once_or_twice_a_week", "2_3_times_a_week", "4_6_times_a_week", "daily"]
FQ = {
    "men": [(9.9, 27.9, 27.3, 20.2, 10.1, 3.7, 1.0, 663), (14.7, 13.6, 24.0, 28.0, 14.6, 4.1, 1.0, 665), (11.6, 7.6, 29.7, 35.5, 12.2, 3.0, 0.4, 619), (13.1, 8.4, 36.7, 31.4, 7.5, 2.7, 0.4, 538), (20.7, 14.0, 39.2, 21.4, 4.1, 0.7, 0, 469), (13.6, 14.0, 30.8, 27.9, 10.2, 2.9, 0.6, 2954)],
    "women": [(14.6, 22.4, 21.0, 25.1, 13.2, 3.2, 0.6, 763), (12.3, 10.8, 25.6, 33.9, 13.9, 2.5, 1.0, 920), (13.9, 7.3, 30.7, 35.2, 11.1, 1.6, 0.3, 966), (17.2, 5.9, 33.0, 35.5, 7.6, 0.4, 0.4, 704), (33.4, 10.6, 36.6, 16.6, 2.2, 0.6, 0.1, 553), (17.2, 11.1, 29.1, 30.3, 10.1, 1.7, 0.5, 3906)],
}
for s, tab in FQ.items():
    for a, r in zip(I10, tab):
        assert abs(sum(r[:7]) - 100) < 0.6, (s, a, sum(r[:7]))
        for m, x in zip(FR, r):
            irl("isshr_frequency", s, a, "genital_sexual_events_" + m, "ever had a genital sexual event", x, "%", r[7], f"Appendix Table {'6.10' if s == 'men' else '6.11'}, pp. 341-342")
RS = ("not_in_relationship", "married_living_with_spouse", "cohabiting", "steady_relationship_not_living_together", "casual_relationship")
for a, r in zip(I10, [(51.1, 1.5, 5.0, 30.3, 12.1), (26.8, 36.4, 15.9, 14.4, 6.5), (16.6, 71.6, 5.5, 3.5, 2.8), (14.6, 76.4, 2.6, 3.5, 2.9), (21.3, 72.8, 1.5, 2.2, 2.2)]):
    for m, x in zip(RS, r):
        irl("isshr_partnership", "both", a, m, "all in age group", x, "%", "", "Table 2.12, p. 44 (first band printed as <25)")

# ICCP-2003, Growing Up in Ireland, Understanding Society
IC = "https://www.esri.ie/system/files/publications/BKMNEXT066_Summary%20Report_Irish%20Contraception.pdf"
for a, n, r in (((18, 25), 841, (13, 10, 42, 27, 8, 0)), ((26, 35), 1107, (4, 9, 28, 31, 25, 3)), ((36, 46), 1285, (4, 4, 18, 29, 36, 9))):
    for m, x in zip(("never_had_sex", "first_sex_15_or_under", "first_sex_16_17", "first_sex_18_19", "first_sex_20_24", "first_sex_25plus"), r):
        add("iccp2003_age_first_sex", "ICCP-2003", "IRL", "2003", "both", *a, m, "all in age group; heterosexual intercourse", x, "% (printed chart label)", n, "", IC, "p. 7")
GU = "https://www.esri.ie/system/files/publications/RS201.pdf"
for s, r in (("men", (33.4, 51.8, 14.8)), ("women", (33.1, 51.3, 15.6))):
    for m, x in zip(("first_sex_by_17", "first_sex_between_17_and_20", "never_had_sex"), r):
        add("gui98_never_had_sex", "Growing Up in Ireland '98 cohort", "IRL", "", s, 20, 20, m, "cohort at age 20 (wave 4)", x, "%", "", "yes", GU, "Table 2.1")
GL = "https://www.growingup.ie/pubs/The-Lives-of-20-Year-Olds.pdf"
for m, x in (("single_not_dating", 43), ("dating_one_person", 40), ("casually_dating", 14), ("living_together", 2), ("other", 1)):
    add("gui98_partnership", "Growing Up in Ireland '98 cohort", "IRL", "", "both", 20, 20, m, "cohort at age 20", x, "% (printed chart label)", "", "", GL, "Figure 2.15")
OA = "https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/marriagecohabitationandcivilpartnerships/adhocs/12407numberofadults16yearsandoverinanoncoresidentrelationshipandlivingaloneuk2018"
for m, x in (("non_coresident_partner", 9.81), ("non_coresident_partner_living_alone", 3.2), ("non_coresident_partner_not_living_alone", 6.61)):
    add("ukhls_living_apart_together", "Understanding Society wave 9", "GBR", "2018", "both", 16, "", m, "adults 16+ in UK households", x, "%", "", "", OA, "Sheet1")

for f, r in OUT.items():
    with open(ROOT / "research" / "data" / f"survey_{f}.csv", "w", newline="", encoding="utf8") as h:
        w = csv.DictWriter(h, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(r)
    print(f, len(r))
