"""Japanese National Fertility Survey (IPSS): percentages by sex and age from the published e-Stat count tables
and the report tables. Writes research/data/survey_jnfs_*.csv. Raw files: data_dir("SURVEYS")/jnfs.

Usage: pixi run python analysis/SURVEYS/scripts/jnfs_tables.py <text of r15_report.pdf, pymupdf get_text(sort=True)>
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import xlrd

from common.paths import data_dir

REPO = Path(__file__).resolve().parents[3]
RAW = data_dir("SURVEYS") / "jnfs"
OUT = REPO / "research" / "data"
COLS = "survey,country,year,sex,age_low,age_high,measure,denominator,value,unit,n,weighted,source_url,locator".split(",")
YEAR = {8: 1982, 9: 1987, 10: 1992, 11: 1997, 12: 2002, 13: 2005, 14: 2010, 15: 2015, 16: 2021}
ES = "https://www.e-stat.go.jp/stat-search/file-download?statInfId={}&fileKind={}"
R15 = ES.format("000031962850", 2)
G15 = "https://www.mhlw.go.jp/content/12601000/001702620.pdf"
rows = defaultdict(list)


def ages(s):
    s = re.sub(r"[\s　]", "", s)
    if "35歳未満" in s:
        return 18, 34
    if "19歳以下" in s:
        return 18, 19
    m = re.match(r"(\d\d)～(\d\d)歳", s)
    return (int(m[1]), int(m[2])) if m else None


def add(f, year, sex, a, measure, denom, value, n, url, loc, unit="percent", weighted="no"):
    rows[f].append(dict(survey="JNFS", country="JPN", year=year, sex=sex, age_low=a[0], age_high=a[1], measure=measure,
                        denominator=denom, value=value, unit=unit, n=n, weighted=weighted, source_url=url, locator=loc))


def num(x):
    x = str(x).strip()
    return 0.0 if x in ("-", "－", "") else float(x)


NM = "never married (unknown answers included)"
SEX = {"ある": "ever_sex", "ない": "never_sex", "経験あり": "ever_sex", "経験なし": "never_sex"}
DATE = {"交際している異性はいない": "no_opposite_sex_partner_or_friend", "友人として交際している異性がいる": "dating_as_friends",
        "恋人として交際している異性がいる": "boyfriend_or_girlfriend", "婚約者がいる": "engaged",
        "友人あるいは恋人として交際している異性がいる": "friend_or_lover_unspecified"}
COH = {"同棲経験なし": "never_cohabited", "ない": "never_cohabited", "以前していた": "past_cohabitation",
       "以前はあるが現在はしていない": "past_cohabitation", "現在している": "currently_cohabiting",
       "同棲経験あり": "ever_cohabited_unspecified"}
INT = {"いずれ結婚するつもり": "intends_to_marry", "一生結婚するつもりはない": "never_intends_to_marry"}
WISH = {"交際を望んでいる": "no_partner_wants_one", "とくに異性との交際を望んでいない": "no_partner_does_not_want_one"}


def emit(f, year, sex, a, counts, mapping, total, denom, url, loc):
    for k, v in counts.items():
        if k in mapping:
            add(f, year, sex, a, mapping[k], denom, round(100 * v / total, 2), int(total), url, loc)


def xls(name):
    s = xlrd.open_workbook(RAW / name).sheet_by_index(0)
    return [[str(c).replace("\n", "").strip() for c in s.row_values(r)] for r in range(s.nrows)]


def blocks(name, rnd, f, mapping, denom, url, loc, order):
    """Tables with a male block then a female block; columns are the total then the categories in `order`."""
    sex = None
    for v in xls(name):
        cells = [c for c in v if c]
        if not cells:
            continue
        lab = cells[0].replace("女子大", "")  # education rows named women's university
        if re.match(r"^（?男\s*　*\s*[性子]", lab):
            sex = "male"
        elif re.match(r"^（?女\s*　*\s*[性子]", lab):
            sex = "female"
        a = ages(lab)
        nums = [c for c in cells[1:] if re.fullmatch(r"-|－|[\d.]+", c)]
        if a and sex and len(nums) == len(order) + 1:
            n = [num(x) for x in nums]
            assert abs(sum(n[1:]) - n[0]) < 1, (name, v)
            emit(f, YEAR[rnd], sex, a, dict(zip(order, n[1:])), mapping, n[0], denom, url, loc)


def both_sexes(name, rnd, f, mapping, denom, url, loc, order):
    k = len(order) + 1
    for v in xls(name):
        a = ages(v[0]) or ((18, 34) if "35歳未満" in v[0] else None)
        if a and len(v) >= 2 * k + 1 and v[1]:
            for sex, c in (("male", v[1:1 + k]), ("female", v[1 + k:1 + 2 * k])):
                n = [num(x) for x in c]
                assert abs(sum(n[1:]) - n[0]) < 1, (name, v)
                emit(f, YEAR[rnd], sex, a, dict(zip(order, n[1:])), mapping, n[0], denom, url, loc)


def U(i, k=0):
    return ES.format(i, k)


so = ["ある", "ない", "不詳"]
so2 = ["経験あり", "経験なし", "不詳"]
d1 = ["婚約者がいる", "恋人として交際している異性がいる", "友人として交際している異性がいる", "交際している異性はいない", "不詳"]
d2 = ["交際している異性はいない", "友人として交際している異性がいる", "恋人として交際している異性がいる", "婚約者がいる", "不詳"]
co = ["同棲経験なし", "以前していた", "現在している", "不詳"]
wo = ["交際を望んでいる", "とくに異性との交際を望んでいない", "不詳"]
WD = "never married without an opposite-sex partner or friend (unknown answers included)"
blocks("r11_29_sex.xls", 11, "sex_experience", SEX, NM, U("000007739626"), "Table 29", so2)
blocks("r12_3-9_sex.xls", 12, "sex_experience", SEX, NM, U("000007739831"), "Table 3-9", so2)
blocks("r13_3-9_sex.xls", 13, "sex_experience", SEX, NM, U("000007740056"), "Table 3-9", so2)
both_sexes("r14_3-11_sex.xls", 14, "sex_experience", SEX, NM, U("000014891039"), "Table 3-11", so)
both_sexes("r15_3-16_sex.xls", 15, "sex_experience", SEX, NM, U("000031611157"), "Table 3-16", so)
blocks("r11_21_dating.xls", 11, "partner", DATE, NM, U("000007739618"), "Table 21", d1)
blocks("r12_3-1_dating.xls", 12, "partner", DATE, NM, U("000007739823"), "Table 3-1", d2)
blocks("r13_3-1_dating.xls", 13, "partner", DATE, NM, U("000007740048"), "Table 3-1", d2)
blocks("r14_3-1_dating.xls", 14, "partner", DATE, NM, U("000014891029"), "Table 3-1", d2)
blocks("r15_3-1_dating.xls", 15, "partner", DATE, NM, U("000031611142"), "Table 3-1", d2)
blocks("r14_3-2_wish.xls", 14, "partner_wish", WISH, WD, U("000014891030"), "Table 3-2", wo)
blocks("r15_3-2_wish.xls", 15, "partner_wish", WISH, WD, U("000031611143"), "Table 3-2", wo)
blocks("r11_28_cohab.xls", 11, "cohabitation", COH, NM, U("000007739625"), "Table 28", co)
blocks("r12_3-8_cohab.xls", 12, "cohabitation", COH, NM, U("000007739830"), "Table 3-8", co)
blocks("r13_3-8_cohab.xls", 13, "cohabitation", COH, NM, U("000007740055"), "Table 3-8", co)
both_sexes("r14_3-9_cohab.xls", 14, "cohabitation", COH, NM, U("000014891037"), "Table 3-9", co)
both_sexes("r15_3-14_cohab.xls", 15, "cohabitation", COH, NM, U("000031611155"), "Table 3-14", co)

# marriage intentions, rounds 8-15 in one table
rnd = None
for v in xls("r15_1-2_intent.xls"):
    m = re.match(r"第([０-９\d]+)回", v[0])
    if m:
        rnd = int(m[1])
    a = ages(v[1])
    if rnd and a:
        for sex, c in (("male", v[2:6]), ("female", v[6:10])):
            n = [num(x) for x in c]
            assert abs(sum(n[1:]) - n[0]) < 1, v
            emit("marriage_intention", YEAR[rnd], sex, a, dict(zip(INT, n[1:3])), INT, n[0], NM, U("000031610937"),
                 f"Table 1-2 (round {rnd})")


def r16(name, f, mapping, denom, url, loc):
    d = defaultdict(lambda: defaultdict(float))
    for line in csv.reader(open(RAW / name, encoding="cp932")):
        if len(line) == 4 and line[0] in ("男性", "女性"):
            sex, a = "male" if line[0] == "男性" else "female", ages(line[1])
            d[sex, a][line[2]] += num(line[3])
            if a[1] < 35:
                d[sex, (18, 34)][line[2]] += num(line[3])
    for (sex, a), c in sorted(d.items()):
        for k in ("婚約者がいる", "現在している"):
            if k in mapping and k not in c and "cohab" not in f or (k == "現在している" and f == "cohabitation" and k not in c):
                if not (f == "cohabitation" and k == "婚約者がいる"):
                    c[k] = 0.0
        emit(f, 2021, sex, a, c, mapping, sum(c.values()), denom, url, loc)


r16("r16_2-4-1_sex.csv", "sex_experience", SEX, NM, U("000040094917", 1), "Table 2-4-1")
r16("r16_2-1-1_dating.csv", "partner", DATE, NM, U("000040094911", 1), "Table 2-1-1")
r16("r16_2-1-2_dating_wish.csv", "partner_wish", WISH, WD, U("000040094912", 1), "Table 2-1-2")
r16("r16_2-5-1_cohab.csv", "cohabitation", COH, NM, U("000040094918", 1), "Table 2-5-1")
r16("r16_1-1-1_marriage_intention.csv", "marriage_intention", INT, NM, U("000040094843", 1), "Table 1-1-1")

# couples, round 16: sex in the past month, wives under 50 in first marriages
d = defaultdict(lambda: defaultdict(float))
for line in csv.reader(open(RAW / "r16_8-1-1_couples_sex_past_month.csv", encoding="cp932")):
    if len(line) == 4 and ages(line[0]):
        d[ages(line[0])][line[2]] += num(line[3])
for a, c in d.items():
    if a != (18, 19):  # one couple
        t = sum(c.values())
        add("couples_sex_past_month", 2021, "female", a, "no_sex_past_month",
            "wives, first marriage of both spouses (unknown answers included)", round(100 * c["なかった"] / t, 2), int(t),
            U("000040095181", 1), "Table 8-1-1")

# rounds 9-10, sexual experience and cohabitation: published percentages
S = {"male": {(18, 19): (71.9, 70.9), (20, 24): (43.0, 42.5), (25, 29): (30.0, 24.8), (30, 34): (27.1, 22.7),
              (18, 34): (43.1, 41.5), (35, 39): (None, 26.4)},
     "female": {(18, 19): (81.0, 77.3), (20, 24): (64.4, 53.0), (25, 29): (53.5, 44.4), (30, 34): (44.4, 40.9),
                (18, 34): (65.3, 56.3), (35, 39): (None, 41.3)}}
C = {"male": {(18, 19): ((1.2, .5), (.9, .2)), (20, 24): ((3.5, 1.0), (4.2, 1.3)), (25, 29): ((3.3, .7), (6.7, 1.3)),
              (30, 34): ((5.0, 1.5), (7.1, 1.6)), (18, 34): ((3.2, .9), (4.5, 1.1))},
     "female": {(18, 19): ((1.9, .8), (1.3, .8)), (20, 24): ((2.7, .8), (3.1, 1.1)), (25, 29): ((4.1, 0), (4.5, 1.4)),
                (30, 34): ((4.4, .6), (6.1, 1.6)), (18, 34): ((2.8, .7), (3.1, 1.1))}}
for sex in S:
    for a, vs in S[sex].items():
        for y, v in zip((1987, 1992), vs):
            if v is not None:
                add("sex_experience", y, sex, a, "never_sex", NM, v, "", G15, "table I-2-3, PDF p14 (round 15 summary)")
    for a, vs in C[sex].items():
        for y, (ever, now) in zip((1987, 1992), vs):
            add("cohabitation", y, sex, a, "ever_cohabited", NM, ever, "", R15, "table I-2-7, report p25")
            add("cohabitation", y, sex, a, "currently_cohabiting", NM, now, "", R15, "table I-2-7, report p25")

REF = {"male": {2010: 27.7, 2015: 26.0}, "female": {2010: 25.5, 2015: 33.4}}  # ages 35-39, not in the e-Stat tables
for sex in REF:
    for y, v in REF[sex].items():
        add("sex_experience", y, sex, (35, 39), "never_sex", NM, v, "", G15, "table I-2-3, PDF p14 (round 15 summary)")
P = {"engaged": (2.9, 3.2, 4.6, 3.9), "boyfriend_or_girlfriend": (19.4, 23.1, 26.2, 31.6),
     "dating_as_friends": (23.6, 19.2, 25.4, 19.5), "no_opposite_sex_partner_or_friend": (48.6, 47.3, 39.5, 38.9)}
for k, v in P.items():
    for sex, y, x in (("male", 1987, v[0]), ("male", 1992, v[1]), ("female", 1987, v[2]), ("female", 1992, v[3])):
        add("partner", y, sex, (18, 34), k, NM, x, "", G15, "table I-2-1, PDF p13 (round 15 summary)")

# whole-population partnership composition 1987-2015, report table I-2-3
txt = Path(sys.argv[1]).read_text(encoding="utf8")
blk = txt[txt.index("図表Ⅰ-2-3　調査・年齢別にみた、パートナーシップ構成"):]
blk = blk[:blk.index("注：国勢調査から推定")].replace("第９回", "第9回")
names = ["divorced_or_widowed", "married", "engaged", "boyfriend_or_girlfriend", "dating_as_friends",
         "no_opposite_sex_partner_or_friend", "unknown"]
a, seen18 = None, 0
for line in blk.splitlines():
    m = re.search(r"(\d\d)～(\d\d)歳", line)
    if m:
        a = (int(m[1]), int(m[2]))
        seen18 += a == (18, 19)
    m = re.search(r"第\s*(\d+)回調査\((\d{4})年\)\s+100\.0%?\s+(.*)", line)
    if m:
        v = [float(x.strip("%")) for x in m[3].split()]
        assert len(v) == 7, line
        if abs(sum(v) - 100) > .6:
            print("row does not sum to 100:", line, sum(v))
        for k, x in zip(names, v):
            add("partnership_all", int(m[2]), "male" if seen18 == 1 else "female", a, k,
                "everyone (marital status from census estimates)", x, "", R15, "table I-2-3, report p23", weighted="yes")

# round 17 (2025): secondary, from the nippon.com article; the IPSS summary PDF returns 403 to scripts
N = "https://www.nippon.com/ja/japan-data/h02910/"
for a, v in (((20, 24), 55.1), ((25, 29), 42.1), ((30, 34), 39.7)):
    add("sex_experience", 2025, "female", a, "never_sex", "never married", v, "", N, "article text; secondary report of round 17")
for sex, l in (("female", (((18, 19), 83),)), ("male", (((18, 19), 81), ((20, 24), 50), ((25, 29), 42), ((30, 34), 42)))):
    for a, v in l:
        add("sex_experience", 2025, sex, a, "never_sex", "never married", v, "", N,
            "article chart; secondary report of round 17", unit="percent (read from chart)")
for sex, v in (("female", 65.4), ("male", 74.0)):
    add("partner", 2025, sex, (18, 34), "no_opposite_sex_partner_or_friend", "never married", v, "", N,
        "article text (ages not stated; the same series is 18-34 in round 16); secondary report of round 17")

for f, r in rows.items():
    keys = [(x["year"], x["sex"], x["age_low"], x["age_high"], x["measure"]) for x in r]
    assert len(keys) == len(set(keys)), f
    r.sort(key=lambda x: (x["measure"], x["sex"], x["age_low"], x["age_high"], x["year"]))
    with open(OUT / f"survey_jnfs_{f}.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.DictWriter(fh, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(r)
    print(f, len(r), sorted({x["year"] for x in r}))
    from collections import Counter
    print("  ", Counter(x["year"] for x in r))
