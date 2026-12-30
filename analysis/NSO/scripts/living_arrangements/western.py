"""Where young adults live (partner / parents / alone / other) by sex, age and year:
Germany, Austria, Switzerland, Belgium, Luxembourg, France.

Definitions follow analysis/NSO/scripts/living_arrangements_nso.py. A category that a source
does not publish is left blank, never filled with a remainder.

Germany      Destatis, Mikrozensus, Haushalte und Familien (Fachserie 1 Reihe 3, from 2021
             Statistischer Bericht), https://www.statistischebibliothek.de/mir/receive/DESerie_mods_00000209
             and https://www.statistischebibliothek.de/mir/receive/DESerie_mods_00007662; 2025 first results from
             https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Haushalte-Familien/
             People in private households at their main residence; communal housing is left out.
  2005-2009  tables 4.3 and 4.5 ("Insgesamt" block), 5-year ages by sex, all four categories:
             partner = spouses and cohabiting partners with and without children;
             parents = unmarried sons/daughters in the parental home (no partner or child of their own);
             alone = Alleinstehende in one-person households;
             other = lone parents + Alleinstehende in larger households
  2010-2025  both sexes at 25-34 and 35-44, all four, from table 4.1 / 12211-33 (population by Lebensform)
             by sex at 25-34 and 35-44: partner, alone, other; children by sex and age are not published,
             so parents is blank.
             partner = opposite-sex spouses and cohabitants by the man's and the woman's age
             (tables 3.2 and 3.3 / 12211-19 and -21); same-sex partners are missing (0.9% of
             people aged 25-34 in the both-sexes table for 2024);
             alone = 3.6 / 12211-29, -30; other = lone parents (3.4 / -23, -24) + Alleinstehende
             (3.5 / -26, -27) - alone;
             base = household members by sex (2.2 / 12211-12), which up to 2020 also counts people
             at a second residence (1-3% more people), so these shares are slightly low before 2021.
             Figures from the PDF editions (2006, 2007, 2010-2020) are typed in below, in thousands.
Austria      Statistik Austria, Mikrozensus-Arbeitskraefteerhebung, annual averages, private households
             https://www.statistik.at/statistiken/bevoelkerung-und-soziales/bevoelkerung/familien-haushalte-lebensformen
             2010-2012 Familien- und Haushaltsstatistik, table 17 (typed in below, thousands);
             2021-2023 Lebensformen nach Geschlecht und Alter; 2024-2025 Detailtabellen, sheet 2.
             partner = (Ehe-)Mann/Frau, lebt in Partnerschaft; parents = Kind in Familie;
             alone = Alleinlebend; other = lone parent + Sonstiges Haushaltsmitglied.
             2005 and 2025 parents only, 5-year ages: press release of 16 March 2026.
France       INSEE, recensement de la population, France without Mayotte; each year is a 5-year average
             centred on it. MOCO 21, 22 = partner; 11, 12 = parents; 32 = alone; 23, 31 (and 40) = other.
             2011, 2016, 2022: individual files INDREG, whole population including communal housing (40),
             https://www.insee.fr/fr/statistiques/2011232, /4171523, /8590183
             2006-2014, 2016-2018, 2022, 2023: detailed table MEN7, household population only
             (students in halls and institutions left out), 5-year ages,
             https://www.insee.fr/fr/statistiques/2120397 (2006) and later editions;
             2023 https://api.insee.fr/melodi/data/DS_RP_TD_MENAGES_FST_COMP
Luxembourg   STATEC, census 2021, whole population, single ages: DF_B1601 (household status) and DF_B1602
             (family status), https://lustat.statec.lu . partner = CPL; parents = CH_PAR; alone = P1;
             other = everyone else.
Switzerland  BFS, STATPOP household typology (experimental), 31 December 2020-2025, single ages, alone only:
             https://dam-api.bfs.admin.ch/hub/api/dam/assets/36757219/master . The other types describe
             the household, not the person's place in it, so partner and parents can't be read from them.
             2010-2022, both sexes at 15-24 and 25-44, alone only: Strukturerhebung (sample survey), table
             T40.02.01.02.07, https://dam-api.bfs.admin.ch/hub/api/dam/assets/31085099/master .
             Both count permanent residents in private households.
Belgium      Nothing beyond the Eurostat censuses and EU-SILC, which living_arrangements_eurostat_census.csv
             covers for all six countries; see research/searches/living-arrangements-western.yaml.
"""

import io
import json
import re
import shutil
import subprocess
import urllib.request
import zipfile

import pandas as pd

from common.paths import data_dir, outputs_dir

DATA = data_dir("NSO") / "living_arrangements"
OUT = outputs_dir("NSO") / "living_arrangements_western.csv"
CATS = ["partner", "parents", "alone", "other"]
COLS = ["country", "sex", "age", "year", *CATS, "source", "flag"]
SEXES = {"1": "Men", "2": "Women"}
FIVE = {"20-24": (20, 24), "25-29": (25, 29), "30-34": (30, 34), "35-39": (35, 39)}
BANDS = {"18-24": (18, 24), **FIVE, "25-34": (25, 34)}

MCR = "https://www.statistischebibliothek.de/mir/servlets/MCRFileNodeServlet/DEHeft_derivate_"
DESTATIS = ("https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Haushalte-Familien/"
            "Publikationen/Downloads-Haushalte/")
STATAT = "https://www.statistik.at/fileadmin/"
INSEE = "https://www.insee.fr/fr/statistiques/fichier/"
LUSTAT = "https://lustat.statec.lu/rest/data/LU1,DSD_CENSUS_GROUP1_3@{},1.0/all?dimensionAtObservation=AllDimensions"


def fetch(folder, name, url, headers=None):
    path = DATA / folder / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **(headers or {})})
        part = path.with_name(path.name + ".part")
        with urllib.request.urlopen(req, timeout=600) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f)
        part.replace(path)
    return path


def row(country, sex, age, year, total, source, flag="", **n):
    """Counts to shares; categories not given stay blank."""
    return {"country": country, "sex": sex, "age": age, "year": year, "source": source, "flag": flag,
            **{c: 100 * n[c] / total if n.get(c) is not None else None for c in CATS}}


# --- Germany -------------------------------------------------------------------------------
DE_XLS = {2005: "00003288/2010300057005.xls", 2008: "00003289/2010300087005.xls", 2009: "00003547/2010300097005.xls"}
DE_XLSX = {2021: "00093439/2010300217005_SB_Endergebnisse_revidiert19052025.xlsx",
           2022: "00093440/2010300227005_SB_Endergebnisse_revidiert19052025.xlsx",
           2023: "00093441/2010300237005_SB_Endergebnisse.xlsx",
           2024: "00103401/2010300247005_SBb_Endergebnisse_korr08102026.xlsx"}
DE_2025 = "statistischer-bericht-mikrozensus-haushalte-familien-2010300257005-erstergebnisse.xlsx"
# total | with children: all, spouse, cohabiting, lone parent | without: all, spouse, cohabiting, single, of
# which in one-person household | unmarried child in the parental home. None = "/" (suppressed, under 5)
DE_PDF_5Y = {  # 2006: DEHeft_derivate_00003989/2010300067004.pdf pp. 76, 79; 2007: _00003990/2010300077004.pdf pp. 80, 83
    (2006, "Women"): {"20-24": (2389, 280, 140, 59, 81, 2109, 125, 302, 638, 517, 1044),
                      "25-29": (2439, 835, 564, 120, 152, 1604, 274, 360, 676, 582, 293),
                      "30-34": (2391, 1435, 1083, 141, 211, 957, 256, 210, 413, 369, 78),
                      "35-39": (3159, 2278, 1740, 175, 363, 882, 279, 149, 400, 363, 54)},
    (2006, "Men"): {"20-24": (2519, 80, 43, 35, None, 2439, 48, 167, 641, 534, 1583),
                    "25-29": (2504, 389, 300, 87, None, 2115, 192, 348, 940, 823, 635),
                    "30-34": (2443, 900, 771, 119, 10, 1543, 253, 250, 803, 728, 239),
                    "35-39": (3266, 1685, 1480, 179, 26, 1581, 294, 218, 899, 826, 170)},
    (2007, "Women"): {"20-24": (2369, 271, 131, 64, 75, 2099, 111, 292, 636, 515, 1060),
                      "25-29": (2448, 822, 550, 123, 148, 1626, 273, 378, 686, 593, 290),
                      "30-34": (2315, 1353, 1018, 132, 203, 962, 255, 206, 423, 379, 78),
                      "35-39": (3037, 2181, 1665, 168, 348, 856, 266, 150, 387, 356, 52)},
    (2007, "Men"): {"20-24": (2525, 73, 38, 33, None, 2452, 39, 159, 643, 540, 1610),
                    "25-29": (2456, 377, 288, 86, None, 2080, 177, 352, 933, 823, 617),
                    "30-34": (2383, 869, 739, 122, 8, 1513, 262, 259, 756, 687, 236),
                    "35-39": (3099, 1592, 1403, 164, 25, 1507, 283, 216, 846, 780, 163)},
}
# Table 4.1: total, parents in couples, lone parents, children, partners without children, Alleinstehende, Alleinlebende
DE_PDF_BOTH = {
    2010: ((9753, 2864, 364, 1244, 2213, 3068, 2659), (11926, 6603, 805, 343, 1725, 2449, 2242)),
    2011: ((9532, 2853, 394, 1213, 2149, 2922, 2542), (11196, 6303, 779, 323, 1558, 2233, 2042)),
    2012: ((9666, 2852, 405, 1222, 2155, 3032, 2547), (10786, 6052, 744, 320, 1459, 2211, 1961)),
    2013: ((9798, 2854, 399, 1251, 2233, 3062, 2593), (10487, 5898, 714, 318, 1431, 2126, 1891)),
    2014: ((10036, 2884, 407, 1264, 2307, 3173, 2663), (10245, 5738, 701, 313, 1392, 2101, 1855)),
    2015: ((10189, 2875, 403, 1282, 2343, 3286, 2744), (10097, 5628, 700, 304, 1345, 2120, 1874)),
    2016: ((10583, 2997, 399, 1322, 2436, 3430, 2821), (10060, 5702, 677, 309, 1293, 2079, 1808)),
    2017: ((10585, 3034, 346, 1294, 2559, 3353, 2922), (10071, 5795, 666, 293, 1316, 2001, 1832)),
    2018: ((10400, 2944, 328, 1285, 2588, 3255, 2857), (10086, 5767, 645, 300, 1347, 2028, 1870)),
    2019: ((10348, 2968, 330, 1259, 2537, 3255, 2861), (10297, 5959, 675, 298, 1319, 2045, 1893)),
    2020: ((10501, 2975, 284, 1273, 2729, 3240, 2805), (10227, 6078, 638, 315, 1334, 1863, 1729)),
}
# Tables 2.2, 3.2, 3.3 (opposite-sex), 3.4, 3.5, 3.6: population, spouses, cohabitants, lone parents,
# Alleinstehende, Alleinlebende; (men 25-34, women 25-34, men 35-44, women 35-44)
DE_PDF_SEX = {
    2010: ((5017, 1312, 882, 13, 1843, 1611), (4887, 1945, 907, 352, 1225, 1048),
           (6116, 3360, 652, 71, 1688, 1548), (5913, 3722, 555, 734, 761, 695)),
    2011: ((4856, 1252, 914, 15, 1742, 1522), (4812, 1865, 943, 379, 1180, 1021),
           (5699, 3136, 647, 69, 1522, 1390), (5589, 3476, 561, 711, 711, 652)),
    2012: ((4923, 1272, 890, 16, 1813, 1536), (4878, 1881, 935, 389, 1219, 1011),
           (5489, 2984, 620, 70, 1489, 1324), (5386, 3331, 533, 674, 721, 637)),
    2013: ((4991, 1257, 932, 16, 1832, 1568), (4934, 1861, 1002, 383, 1230, 1024),
           (5344, 2878, 636, 69, 1444, 1284), (5226, 3219, 551, 645, 683, 607)),
    2014: ((5129, 1257, 979, 18, 1922, 1631), (5031, 1870, 1046, 390, 1251, 1032),
           (5217, 2780, 639, 74, 1418, 1251), (5102, 3108, 557, 627, 683, 604)),
    2015: ((5253, 1268, 991, 19, 2016, 1701), (5061, 1858, 1057, 384, 1271, 1043),
           (5129, 2703, 616, 72, 1435, 1268), (5046, 3061, 545, 628, 685, 606)),
    2016: ((5548, 1337, 1030, 19, 2158, 1786), (5186, 1923, 1100, 380, 1272, 1035),
           (5146, 2719, 630, 67, 1414, 1227), (5005, 3051, 545, 610, 666, 581)),
    2017: ((5550, 1353, 1086, 18, 2115, 1849), (5161, 1939, 1160, 328, 1238, 1073),
           (5165, 2726, 678, 73, 1373, 1255), (5004, 3044, 608, 593, 627, 578)),
    2018: ((5436, 1334, 1073, 17, 2039, 1792), (5082, 1911, 1154, 311, 1217, 1065),
           (5170, 2708, 706, 66, 1378, 1272), (5007, 3013, 627, 579, 652, 599)),
    2019: ((5416, 1335, 1062, 20, 2033, 1794), (5061, 1906, 1139, 310, 1222, 1066),
           (5258, 2769, 703, 70, 1397, 1292), (5141, 3100, 637, 605, 649, 601)),
    2020: ((5417, 1379, 1089, 26, 1991, 1743), (5090, 1971, 1160, 258, 1249, 1062),
           (5156, 2826, 699, 82, 1255, 1169), (5074, 3146, 625, 555, 607, 560)),
}
DE_SRC5 = "Destatis Mikrozensus, Fachserie 1 Reihe 3, tables 4.3 and 4.5"
DE_SRCB = "Destatis Mikrozensus, population by Lebensform (table 4.1 / 12211-33)"
DE_SRCS = "Destatis Mikrozensus, couples, lone parents and singles by sex (tables 2.2, 3.2-3.6 / 12211-12 to -30)"
DE_FLAG = {2011: "Weighted to 2011 census from here",
           2016: "New sample frame from 2011 census",
           2017: "Question on unmarried partners made compulsory: more couples, fewer lone parents and singles",
           2020: "New Mikrozensus questionnaire, sample design and online form",
           2021: "Weighted to 2022 census"}


def _de_5y(year, sex, table):
    out, sums = [], [0] * 5
    for age, v in table.items():
        total, _, sp_c, co_c, lone, _, sp, co, single, solo, child = [x or 0 for x in v]
        n = [total, sp_c + co_c + sp + co, child, solo, lone + single - solo]
        out.append((age, n))
        if age in ("25-29", "30-34"):
            sums = [a + b for a, b in zip(sums, n)]
    out.append(("25-34", sums))
    return [row("Germany", sex, a, year, n[0], DE_SRC5, partner=n[1], parents=n[2], alone=n[3], other=n[4])
            for a, n in out]


def germany():
    rows = []
    for (year, sex), table in DE_PDF_5Y.items():
        rows += _de_5y(year, sex, table)
    for year, ref in DE_XLS.items():
        path = fetch("deu", ref.split("/")[1], MCR + ref)
        for sex, sheet in (("Women", "Tabelle 4.3"), ("Men", "Tabelle 4.5")):
            x = pd.read_excel(path, sheet_name=sheet if year < 2009 else sheet[-3:].replace(".", "_"), header=None)
            x = x.map(lambda v: v.strip() if isinstance(v, str) else v).replace("", None).dropna(axis=1, how="all")
            total_row = max(i for i in range(len(x)) if "Insgesamt" in x.iloc[i].astype(str).tolist())
            table = {}
            for i in range(total_row + 1, len(x)):
                cells = [v for v in x.iloc[i].tolist() if v is not None and v == v]
                m = re.fullmatch(r"(\d+) - (\d+)", str(cells[0])) if cells else None
                if m and f"{m[1]}-{int(m[2]) - 1}" in FIVE:
                    vals = [None if v in ("/", "-") else int(float(v)) for v in cells[1:]]
                    # "with children, all" is published in the spreadsheets as the first cell after the total
                    assert len(vals) == 11, (year, sex, cells)
                    table[f"{m[1]}-{int(m[2]) - 1}"] = vals
            rows += _de_5y(year, sex, table)

    both, bysex = dict(DE_PDF_BOTH), dict(DE_PDF_SEX)
    paths = {y: fetch("deu", ref.split("/")[1], MCR + ref) for y, ref in DE_XLSX.items()}
    paths[2025] = fetch("deu", DE_2025, f"{DESTATIS}{DE_2025}?__blob=publicationFile&v=2")
    for year, path in paths.items():
        sheets = pd.read_excel(path, sheet_name=None, header=None)

        def get(sheet, lo, col=1, nth=0):
            x = sheets[f"12211-{sheet}"]
            hits = x[x[0].astype(str).str.startswith(f"{lo} bis unter")]
            return int(hits.iloc[nth, col])

        both[year] = tuple((get("33", lo), get("33", lo, 3), get("33", lo, 8), get("33", lo, 11), get("33", lo, 12),
                            get("33", lo, 17), get("33", lo, 20)) for lo in (25, 35))
        bysex[year] = tuple(
            (get("12", lo, 3 + 2 * s), get("19", lo, nth=s), get("21", lo, nth=s), get(("23", "24")[s], lo),
             get(("26", "27")[s], lo), get(("29", "30")[s], lo)) for lo in (25, 35) for s in (0, 1))
    for year, vals in both.items():
        for age, (total, couple_c, lone, child, couple, single, solo) in zip(("25-34", "35-44"), vals):
            assert abs(couple_c + lone + child + couple + single - total) <= 5, (year, age)
            rows.append(row("Germany", "Both", age, year, total, DE_SRCB, DE_FLAG.get(year, ""),
                            partner=couple_c + couple, parents=child, alone=solo, other=lone + single - solo))
    for year, vals in bysex.items():
        for (age, sex), (total, sp, co, lone, single, solo) in zip(
                (("25-34", "Men"), ("25-34", "Women"), ("35-44", "Men"), ("35-44", "Women")), vals):
            rows.append(row("Germany", sex, age, year, total, DE_SRCS, DE_FLAG.get(year, "") + ("; second residences no longer in the base" if year == 2021 else ""),
                            partner=sp + co, alone=solo, other=lone + single - solo))
    return rows


# --- Austria -------------------------------------------------------------------------------
# Table 17, thousands: total, child in family, partner, lone parent (None = suppressed, under 3), alone, other member
AT_PDF = {
    (2010, "Men"): ((260.3, 184.0, 26.7, None, 33.1, 16.5), (276.5, 95.0, 100.1, None, 66.0, 15.2), (557.4, 72.4, 353.7, None, 113.4, 15.7)),
    (2010, "Women"): ((255.6, 142.1, 60.1, 5.8, 31.8, 15.8), (276.6, 53.2, 145.6, 14.5, 53.0, 10.3), (562.1, 25.3, 413.8, 49.6, 65.3, 8.0)),
    (2011, "Men"): ((263.3, 192.1, 23.4, None, 30.7, 17.0), (276.1, 96.9, 99.0, None, 63.1, 16.8), (552.7, 69.6, 354.1, None, 111.9, 15.2)),
    (2011, "Women"): ((257.7, 140.7, 58.5, 5.5, 36.0, 17.1), (275.8, 51.6, 144.0, 16.3, 52.3, 11.7), (556.3, 23.4, 407.0, 41.4, 72.9, 11.5)),
    (2012, "Men"): ((268.4, 189.1, 26.0, None, 30.7, 22.4), (276.0, 99.9, 98.0, None, 57.6, 20.4), (552.0, 72.1, 347.1, None, 113.0, 16.9)),
    (2012, "Women"): ((260.7, 143.8, 58.5, 6.2, 31.1, 21.1), (274.5, 50.3, 143.3, 13.4, 56.3, 11.3), (554.6, 23.2, 403.3, 42.7, 76.2, 9.2)),
}
AT_PARENTS = {  # press release 14 138-057/26, % of the population in private households: men, women, both
    2005: {"20-24": (71.6, 52.1, 61.9), "25-29": (35.9, 17.4, 26.7), "30-34": (14.8, 4.8, 9.8), "35-39": (9.1, 2.4, 5.8)},
    2025: {"20-24": (67.0, 57.8, 62.5), "25-29": (29.8, 17.4, 23.7), "30-34": (14.6, 5.8, 10.3), "35-39": (7.6, 3.5, 5.6)}}
AT_SRC = "Statistik Austria Mikrozensus-Arbeitskräfteerhebung, Lebensformen by age"
AT_URL = {y: STATAT + p for y, p in {
    2021: "pages/423/lebensformen_nach_geschlecht_alter_jahresdurchschnitt_2021.ods",
    2022: "pages/423/lebensformen_nach_geschlecht_alter_jahresdurchschnitt_2022.ods",
    2023: "pages/423/lebensformen_nach_geschlecht_alter_jahresdurchschnitt_2023.ods",
    2024: "pages/423/Detailtabellen_Lebensformen_2024.ods",
    2025: "pages/423/Detailtabellen_Lebensformen_2025.ods"}.items()}


def austria():
    rows = []
    for (year, sex), vals in AT_PDF.items():
        for age, (total, child, partner, lone, solo, rest) in zip(("20-24", "25-29", "30-39"), vals):
            rows.append(row("Austria", sex, age, year, total, AT_SRC, partner=partner, parents=child, alone=solo,
                            other=rest + (lone or 0)))
    for year, url in AT_URL.items():
        path = fetch("aut", url.rsplit("/", 1)[1], url)
        x = pd.read_excel(path, sheet_name="2" if year >= 2024 else 0, header=None, engine="odf")
        head = next(i for i in range(4) if "unter" in " ".join(x.iloc[i].astype(str)))
        for sex, start in (("Men", "Männer zusammen"), ("Women", "Frauen zusammen")):
            i = x.index[x[0].astype(str).str.strip() == start][0]
            block = x.loc[i:i + 14]

            def pick(pattern, col):
                hits = block[block[0].astype(str).str.contains(pattern, regex=True)]
                assert len(hits), (year, pattern)
                return float(hits.iloc[0][col])

            for col in range(2, x.shape[1]):
                m = re.match(r"(\d+)\s*[-–]\s*(\d+)", str(x.loc[head, col]))
                if not m or not 20 <= int(m[1]) <= 35:
                    continue
                rows.append(row("Austria", sex, f"{m[1]}-{m[2]}", year, pick("zusammen", col), AT_SRC,
                                "Mikrozensus redesigned in 2021; no tables found for 2013-2020" if year == 2021 else "",
                                parents=pick("^Lebt als Kind", col), partner=pick(r"^Lebt in Partner(?:schaft|:innenschaft)$", col),
                                alone=pick("^Alleinlebend", col),
                                other=pick("Ein.Eltern", col) + pick("^Sonstiges", col)))
    for year, ages in AT_PARENTS.items():
        for age, vals in ages.items():
            for sex, v in zip(("Men", "Women", "Both"), vals):
                rows.append(row("Austria", sex, age, year, 100, "Statistik Austria press release, 16 March 2026 (Mikrozensus)", parents=v))
    return rows


# --- France --------------------------------------------------------------------------------
FR_INDREG = {2011: ("2011232/rp2011_indreg_txt.zip", "FD_indreg_2011.txt"),
             2016: ("4171523/RP2016_indreg_csv.zip", None), 2022: ("8590183/RP2022_indreg.zip", None)}
FR_MEN7 = {2006: "2120397/BTT_TD_MEN7_2006", 2007: "2120302/BTT_TD_MEN7_2007", 2008: "2119913/BTT_TD_MEN7_2008",
           2009: "2116747/BTT_TD_MEN7_2009", 2010: "2053587/BTT_TD_MEN7_2010", 2011: "2049647/BTT_TD_MEN7_2011",
           2012: "2046630/BTT_TD_MEN7_2012", 2013: "2044875/BTT_TD_MEN7_2013", 2014: "2863607/BTT_TD_MEN7_2014",
           2016: "4171364/BTT_TD_MEN7_2016", 2017: "4515470/BTT_TD_MEN7_2017", 2018: "5395823/BTT_TD_MEN7_2018",
           2022: "8582448/TD_MEN7_2022_csv"}
MOCO = {"11": "parents", "12": "parents", "21": "partner", "22": "partner", "32": "alone", "23": "other", "31": "other",
        "40": "other",
        # MOCO_DET, 2022 table: A1 is a lone parent, P1 lives with others outside a family
        "E0": "parents", "E1": "parents", "E2E3": "parents", "A0": "partner", "A2": "partner", "A3": "partner",
        "A1": "other", "P0": "alone", "P1": "other",
        # FST codes of the 2023 table
        "111": "parents", "112": "parents", "221": "partner", "222": "partner"}
FR_FLAG = {2013: "Same-sex couples counted as couples from here", 2018: "New household form; phased in over 2016-2020",
           2016: "Same-sex couples counted as couples since 2013"}


def _fr_individuals(year):
    """Weighted counts by age last birthday, sex and MOCO from a 5 GB individual file; cached."""
    cache = DATA / "fra" / f"indreg_{year}_moco_age_sex.csv"
    if not cache.exists():
        ref, member = FR_INDREG[year]
        path = fetch("fra", ref.split("/")[1], INSEE + ref)
        with zipfile.ZipFile(path) as z:
            member = member or next(n for n in z.namelist() if n.upper().startswith("FD_"))
            deflate64 = z.getinfo(member).compress_type == 9
            # Python can't read deflate64, which the 2011 file uses, so it goes through the unzip program
            proc = subprocess.Popen(["unzip", "-p", str(path), member], stdout=subprocess.PIPE) if deflate64 else None
            parts = []
            for chunk in pd.read_csv(proc.stdout if proc else z.open(member), sep=";", encoding="latin1", chunksize=2_000_000,
                                     usecols=["AGEREV", "SEXE", "MOCO", "IPONDI"], dtype={"SEXE": str, "MOCO": str}):
                chunk = chunk[chunk.AGEREV.between(15, 49)]
                parts.append(chunk.groupby(["AGEREV", "SEXE", "MOCO"]).IPONDI.sum())
            if proc and proc.wait():
                raise RuntimeError(f"unzip failed on {path}")
        pd.concat(parts).groupby(level=[0, 1, 2]).sum().reset_index().to_csv(cache, index=False)
    d = pd.read_csv(cache, dtype={"SEXE": str, "MOCO": str})
    return d.rename(columns={"AGEREV": "age", "SEXE": "sex", "IPONDI": "n"}).assign(cat=lambda x: x.MOCO.map(MOCO))


def _fr_men7_national(path):
    """Sum of the communes in a MEN7 zip, by age group, sex and MOCO."""
    with zipfile.ZipFile(path) as z:
        member = next(n for n in z.namelist() if "meta" not in n.lower())
        d = pd.read_csv(z.open(member), sep=";", encoding="latin1", dtype=str,
                        usecols=lambda c: re.sub("^C_", "", c) in ("NIVGEO", "NIVEAU", "AGEQ80", "AGEQ80_17", "SEXE", "MOCO", "MOCO_DET", "NB"))
    d.columns = [re.sub("^C_", "", c).replace("NIVEAU", "NIVGEO").replace("AGEQ80_17", "AGEQ80").replace("MOCO_DET", "MOCO")
                 for c in d.columns]
    d = d[d.NIVGEO == "COM"]  # ARM repeats Paris, Lyon and Marseille by arrondissement
    d = pd.DataFrame({"age": d.AGEQ80.astype(int), "sex": d.SEXE, "moco": d.MOCO, "n": d.NB.str.replace(",", ".").astype(float)})
    return d.groupby(["age", "sex", "moco"], as_index=False).n.sum()


def _fr_men7(year):
    if year == 2023:
        path = fetch("fra", "DS_RP_TD_MENAGES_FST_COMP_2023.json",
                     "https://api.insee.fr/melodi/data/DS_RP_TD_MENAGES_FST_COMP?GEO=FRANCE-F&maxResult=2000")
        recs = [(int(o["dimensions"]["AGE"][1:3]), {"M": "1", "F": "2"}[o["dimensions"]["SEX"]], o["dimensions"]["FST"],
                 o["measures"]["OBS_VALUE_NIVEAU"]["value"])
                for o in json.loads(path.read_text("utf-8"))["observations"]
                if o["dimensions"]["SEX"] != "_T" and o["dimensions"]["FST"] != "_T"
                and re.fullmatch(r"Y(20T24|25T29|30T34|35T39)", o["dimensions"]["AGE"])]
        d = pd.DataFrame(recs, columns=["age", "sex", "moco", "n"])
    else:
        ref = FR_MEN7[year]
        cache = DATA / "fra" / f"men7_{year}_moco_age_sex.csv"
        if not cache.exists():
            _fr_men7_national(fetch("fra", ref.split("/")[1] + ".zip", f"{INSEE}{ref}.zip")).to_csv(cache, index=False)
        d = pd.read_csv(cache, dtype={"sex": str, "moco": str})
    d["cat"] = d.moco.map(MOCO)
    assert d.cat.notna().all(), year
    return d


def _fr_rows(d, year, ages, source, flag):
    out = []
    for sex in SEXES:
        for age, (lo, hi) in ages.items():
            n = d[(d.sex == sex) & d.age.between(lo, hi)].groupby("cat").n.sum()
            out.append(row("France", SEXES[sex], age, year, n.sum(), source, flag, **{c: n.get(c, 0) for c in CATS}))
    return out


def france():
    rows = []
    single = {str(a): (a, a) for a in range(18, 40)}
    for year in FR_INDREG:
        rows += _fr_rows(_fr_individuals(year), year, {**single, **BANDS, "18-29": (18, 29), "30-39": (30, 39)},
                         "INSEE census individual file, whole population", FR_FLAG.get(year, "") if year == 2016 else "")
    for year in [*FR_MEN7, 2023]:
        rows += _fr_rows(_fr_men7(year), year, {**FIVE, "25-34": (25, 34)}, "INSEE census table MEN7, people in households",
                         FR_FLAG.get(year, "") if year != 2016 else "")
    return rows


# --- Luxembourg ----------------------------------------------------------------------------
def luxembourg():
    frames = []
    for flow, dim in (("DF_B1601", "HST: Household status"), ("DF_B1602", "FST: Familly status")):
        path = fetch("lux", f"{flow}.csv", LUSTAT.format(flow), {"Accept": "application/vnd.sdmx.data+csv;labels=both"})
        d = pd.read_csv(path)
        d = pd.DataFrame({"sex": d["SEX: Sex"].str.split(":").str[0], "age": d["AGE: Age class"].str.split(":").str[0],
                          "code": d[dim].str.split(":").str[0], "n": d["OBS_VALUE"]})
        frames.append(d[d.age.str.fullmatch(r"Y\d+")].pivot_table(index=["sex", "age"], columns="code", values="n"))
    hh, fam = (f.reset_index().assign(age=lambda x: x.age.str[1:].astype(int)) for f in frames)
    rows = []
    for code, sex in (("M", "Men"), ("F", "Women")):
        for age, (lo, hi) in {**{str(a): (a, a) for a in range(18, 40)}, **BANDS}.items():
            h = hh[(hh.sex == code) & hh.age.between(lo, hi)].sum(numeric_only=True)
            f = fam[(fam.sex == code) & fam.age.between(lo, hi)].sum(numeric_only=True)
            assert abs(h["_T"] - f["_T"]) < 1
            rows.append(row("Luxembourg", sex, age, 2021, h["_T"], "STATEC census 2021 (lustat DF_B1601, DF_B1602)",
                            partner=f["CPL"], parents=f["CH_PAR"], alone=h["P1"],
                            other=h["_T"] - f["CPL"] - f["CH_PAR"] - h["P1"]))
    return rows


# --- Switzerland ---------------------------------------------------------------------------
def switzerland():
    path = fetch("che", "statpop_alterspyramide_haushaltstyp_36757219.json",
                 "https://dam-api.bfs.admin.ch/hub/api/dam/assets/36757219/master")
    data = json.loads(path.read_text("utf-8-sig"))["data"]
    rows = []
    for year, types in data.items():
        t = {k: pd.DataFrame(v).set_index("age") for k, v in types["25"].items()}
        for key, sex in (("man", "Men"), ("woman", "Women")):
            for age, (lo, hi) in {**{str(a): (a, a) for a in range(18, 40)}, **BANDS}.items():
                rows.append(row("Switzerland", sex, age, int(year), t["Total"].loc[lo:hi, key].sum(),
                                "BFS STATPOP household typology (experimental)", alone=t["Einpers"].loc[lo:hi, key].sum()))
    path = fetch("che", "T40.02.01.02.07_31085099.xlsx", "https://dam-api.bfs.admin.ch/hub/api/dam/assets/31085099/master")
    for year, x in pd.read_excel(path, sheet_name=None, header=None).items():
        for age in ("15-24", "25-44"):
            r = x[x[2].astype(str).str.strip() == age].iloc[0]
            rows.append(row("Switzerland", "Both", age, int(year), r[3], "BFS Strukturerhebung, table T40.02.01.02.07", alone=r[5]))
    return rows


def load():
    df = pd.DataFrame(germany() + austria() + france() + luxembourg() + switzerland())[COLS]
    df[CATS] = df[CATS].astype(float).round(2)
    return df.sort_values(["country", "source", "sex", "age", "year"], ignore_index=True)


if __name__ == "__main__":
    out = load()
    out.to_csv(OUT, index=False, encoding="utf-8")
    print(f"{len(out)} rows to {OUT}")
