"""Living arrangements of young adults in East Asia, from official statistics.

    pixi run python analysis/NSO/scripts/living_arrangements/asia.py

Shares are of everyone of that sex and age unless the entry says otherwise. A column is blank where the source
does not give it. Nothing is estimated or filled in from a remainder, except `other` where the first three exist.

Japan, population census 2000-2025, every five years (e-Stat file downloads, ids in JPN below)
    partner = one per husband or wife, from the table of couples by single age of husband and wife. These are
              spouses in the same private household. The census counts couples as married whether or not the
              marriage is registered, so cohabitors who report themselves as married are in; others are in `other`.
    parents = lives with a parent and is not married (all living with a parent less the married; for the married
              the parent can be the spouse's).
    alone   = member of a one-person private household. Students in dormitories are in institutional households.
    other   = the rest, including institutions, married people whose spouse lives elsewhere (unless they live
              alone) and people whose household could not be classified.
    Base    = whole population of that age, institutions included; people of unknown age are left out. Marital
              status is unknown for 8% of people aged 25-34 in 2025 and 7% in 2020 (far fewer in 2000), and
              almost all of them are recorded as not living with a parent.
    2005 has no one-person households by single age, so it has 5-year bands only.
Singapore, SingStat M810891, residents in resident households, yearly 2010-2025
    https://tablebuilder.singstat.gov.sg/table/TS/M810891
    partner = living with spouse; parents = no spouse, with a parent or parent-in-law (with or without children);
    alone = one-person household; other = no spouse and no parent, and living only with a domestic worker.
    Only spouses are identified, so cohabitors fall in `other` or `parents`. Institutions are outside the base.
South Korea
    19-34, both sexes, 2000-2020: 2023 release on young people from the 20% census sample,
    https://eiec.kdi.re.kr/policy/materialView.do?num=245134 (table of household types, counts in thousands).
    partner = couple household, with or without children; parents = lives with parents, whoever else is there
    (2.8% of them were married in 2020); base = people in ordinary households, so not dormitories or barracks.
    alone, by sex, 2019, 2020, 2024 and 2025: one-person households by sex and age over Korean nationals, from the
    register census releases (2020 release tables 7, 8 and 37; 2025 release tables 3, 14 and 50). Nationals by sex are
    worked out from the sex ratio in 2019-2020, and as total less foreigners in 2024-2025.
    https://www.korea.kr/briefing/policyBriefingView.do?newsId=156464002
    https://eiec.kdi.re.kr/policy/materialView.do?num=284799
Hong Kong, census thematic reports on youths, tables 7.2 and charts 7.2 (2006-2016 for 15-24, 2011-2021 for 15-34)
    https://www.censtatd.gov.hk/en/data/stat_report/product/B1120104/att/B11201042016XXXXB0100.pdf
    https://www.censtatd.gov.hk/en/data/stat_report/product/B1120115/att/B11201152021XXXXB0100.pdf
    parents = living with parent(s) only; alone = living alone. The reports join spouse and children in one
    category, so `partner` and `other` are blank. 25-34 is 15-34 less 15-24.
    Base = domestic households, without foreign domestic helpers and student dormitories.
Taiwan, women only, Ministry of Health and Welfare survey of women aged 15-64, 2019 (table 29) and 2024 (table 4)
    https://www.mohw.gov.tw/dl-96609-c79fe586-f992-49e1-8ab8-add082022198.html (2024)
    partner = lives with a spouse or cohabiting partner; alone = lives alone. Answers for parents overlap with
    partner and with each other, so `parents` is blank.
China, census 2010 and 2020, table 5-2 (one-person households by age and sex) over table 3-1 (population)
    https://www.stats.gov.cn/sj/pcsj/rkpc/6rp/html/A0502a.htm, .../7rp/zk/html/A0502.xls: alone only.
"""

import csv
import json
import re
import subprocess
import sys

import openpyxl
import pandas as pd

from common.paths import data_dir, outputs_dir

DATA = data_dir("NSO") / "living_arrangements"
OUT = outputs_dir("NSO") / "living_arrangements_asia.csv"
CATS = ["partner", "parents", "alone", "other"]
COLS = ["country", "sex", "age", "year"] + CATS + ["source", "flag"]
BANDS = {"18-24": (18, 24), "20-24": (20, 24), "25-29": (25, 29), "30-34": (30, 34), "35-39": (35, 39),
         "25-34": (25, 34)}
SEXES = ["Both", "Men", "Women"]

ESTAT = "https://www.e-stat.go.jp/stat-search/file-download?statInfId={}&fileKind={}"
JPN = {  # file: (e-Stat id, file kind)
    "parents_2000.xls": ("000000033215", 0), "parents_2005.xls": ("000001128430", 0),
    "parents_2010.csv": ("000014913575", 1), "parents_2015.csv": ("000031611814", 1),
    "parents_2020.xlsx": ("000032201426", 0), "parents_2025.xlsx": ("000040506513", 0),
    "types_2000.xls": ("000000030015", 0), "types_2005.xls": ("000009223283", 0),
    "types_2010.csv": ("000012460685", 1), "types_2015.csv": ("000031473233", 1),
    "types_2020a.xlsx": ("000032142512", 0), "types_2025a.xlsx": ("000040506473", 0),
    "types_2025b.xlsx": ("000040506474", 0),
    "couples_2000.xls": ("000000031863", 0), "couples_2005.xls": ("000000038478", 0),
    "couples_2010.csv": ("000012460687", 1), "couples_2015.csv": ("000031473235", 1),
    "couples_2020.xlsx": ("000032142538", 0), "couples_2025.xlsx": ("000040506509", 0),
}
FILES = {f"jpn/{f}": ESTAT.format(*a) for f, a in JPN.items()} | {
    "sgp/M810891.json": "https://tablebuilder.singstat.gov.sg/api/table/tabledata/M810891?limit=5000",
    "chn/onep_2010.htm": "https://www.stats.gov.cn/sj/pcsj/rkpc/6rp/html/A0502a.htm",
    "chn/pop_2010.htm": "https://www.stats.gov.cn/sj/pcsj/rkpc/6rp/html/A0301a.htm",
    "chn/onep_2020.xls": "https://www.stats.gov.cn/sj/pcsj/rkpc/7rp/zk/html/A0502.xls",
    "chn/pop_2020.xls": "https://www.stats.gov.cn/sj/pcsj/rkpc/7rp/zk/html/A0301.xls",
}
CURL = r"C:\Windows\System32\curl.exe" if sys.platform == "win32" else "curl"  # e-Stat omits a certificate


def download():
    for name, url in FILES.items():
        path = DATA / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([CURL, "-sSfL", "-m", "600", "-A", "Mozilla/5.0", "-o", str(path), url], check=True)


def num(x):
    x = str(x).replace(",", "").strip()
    return 0.0 if x in ("-", "", "nan", "None") else float(x)


def age_of(label):
    """Single age from an e-Stat label such as 026_25歳, 25歳 or 25; None for bands and totals."""
    m = re.fullmatch(r"(?:\d+_)?(\d+)歳?", re.sub(r"[\s　]", "", str(label)))
    return int(m[1]) if m else None


def csv_rows(name):
    with open(DATA / "jpn" / name, encoding="cp932", errors="replace", newline="") as f:
        return list(csv.reader(f))


def xlsx_rows(name):
    """National rows of a large e-Stat workbook, kept in a small CSV beside it."""
    path = DATA / "jpn" / name
    small = path.with_name(path.stem + "_national.csv")
    if not small.exists():
        ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
        rows = [r for r in ws.iter_rows(values_only=True) if "00000_全国" in r[:4]]
        with open(small, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)
    with open(small, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def jp_parents(year):
    """{(sex, age): [population, unmarried or unknown living with a parent]}"""
    pop, co, married = {}, {}, {}
    if year <= 2005:
        x = pd.read_excel(DATA / "jpn" / f"parents_{year}.xls", header=None, sheet_name=None)
        if year == 2000:
            s = list(x.values())
            blocks = [(s[0], pop, co), (s[2], None, married)]
            col, first = 9, 13
            assert "有 配 偶" in str(s[2].iat[9, 8])
        else:
            d = list(x.values())[0]
            assert "有 配 偶" in str(d.iat[587, 8])
            blocks = [(d.iloc[12:100], pop, co), (d.iloc[588:676], None, married)]
            col, first = 9, 14
        for d, p, c in blocks:
            for _, r in d.iterrows():
                a = age_of(r.iat[col])
                if a is not None and pd.notna(r.iat[first]):
                    for k, sex in enumerate(SEXES):
                        if p is not None:
                            p[sex, a] = num(r.iat[first + 5 * k])
                        c[sex, a] = num(r.iat[first + 5 * k + 2])
    elif year <= 2015:
        w = 5 if year == 2010 else 6
        for r in csv_rows(f"parents_{year}.csv"):
            if len(r) > 9 and r[2:4] == ["00000", "a"] and r[4] == "rodo2BX.0000" and age_of(r[8]) is not None:
                a, v = age_of(r[8]), r[9:]
                for k, sex in enumerate(SEXES):
                    pop[sex, a] = num(v[w * k])
                    co[sex, a] = num(v[w * k + 2])
                    married[sex, a] = num(v[2 * 3 * w + w * k + 2])
    else:
        lab = {"0_総数": "Both", "1_男": "Men", "2_女": "Women"}
        for r in xlsx_rows(f"parents_{year}.xlsx"):
            mar, sex, rest = r[2], lab[r[3]], r[4:]
            if year == 2020:
                if rest[0] != "0_総数":
                    continue
                rest = rest[1:]
            a = age_of(rest[0])
            if a is None:
                continue
            if mar == "0_総数":
                pop[sex, a], co[sex, a] = num(rest[1]), num(rest[3])
            elif mar == "2_有配偶":
                married[sex, a] = num(rest[3])
    return pd.DataFrame([(s, a, n, co[s, a] - married.get((s, a), 0)) for (s, a), n in pop.items()],
                        columns=["sex", "age", "total", "parents"])


def jp_alone(year):
    out = {}
    if year == 2000:
        d = list(pd.read_excel(DATA / "jpn" / "types_2000.xls", header=None, sheet_name=None).values())[0]
        for sex, i in zip(SEXES, (18, 111, 202)):
            for _, r in d.iloc[i:i + 90].iterrows():
                a = age_of(r.iat[8])
                if a is not None:
                    out.setdefault((sex, a), num(r.iat[29]))
    elif year == 2005:  # 5-year bands, keyed by the first age
        d = list(pd.read_excel(DATA / "jpn" / "types_2005.xls", header=None, sheet_name=None).values())[0]
        for sex, i in zip(SEXES, (15, 139, 263)):
            for _, r in d.iloc[i:i + 14].iterrows():
                m = re.match(r"\s*(\d+)\s*～", str(r.iat[9]))
                if m:
                    out[sex, int(m[1])] = num(r.iat[30])
    elif year <= 2015:
        code = {"01": "Both", "02": "Men", "03": "Women"}
        for r in csv_rows(f"types_{year}.csv"):
            if len(r) > 28 and r[2:4] == ["00000", "a"] and r[4] == "hai3A.0000" and age_of(r[8]) is not None:
                out[code[r[1]], age_of(r[8])] = num(r[9 + 19])
    else:
        lab = {"0_総数": "Both", "1_男": "Men", "2_女": "Women"}
        for f in ["types_2020a.xlsx"] if year == 2020 else ["types_2025a.xlsx", "types_2025b.xlsx"]:
            for r in xlsx_rows(f):
                if r[4] == "0_総数" and age_of(r[5]) is not None:
                    out[lab[r[3]], age_of(r[5])] = num(r[6 + 19])
        for (s, a) in [k for k in out if k[0] == "Both"]:
            if ("Women", a) not in out:
                out["Women", a] = out["Both", a] - out["Men", a]
    return pd.DataFrame([(s, a, n) for (s, a), n in out.items()], columns=["sex", "age", "alone"])


def jp_partner(year):
    """Husbands and wives in couples living in the same private household, by single age."""
    if year <= 2005:
        d = list(pd.read_excel(DATA / "jpn" / f"couples_{year}.xls", header=None, sheet_name=None).values())[0]
        grid = [[r.iat[10]] + r.iloc[14:].tolist() for _, r in d.iloc[15:].iterrows()]
        total = d.iloc[14, 14:].tolist()
    elif year <= 2015:
        rows = [r for r in csv_rows(f"couples_{year}.csv") if len(r) > 60 and r[1:4] == ["01", "00000", "a"]]
        total = rows[0][7:]
        grid = [[r[6].replace("夫が", "")] + r[7:] for r in rows[1:]]
    else:
        rows = xlsx_rows(f"couples_{year}.xlsx")
        total = rows[0][4:]
        grid = [[r[3]] + r[4:] for r in rows[1:]]
    out = []
    for r in grid:
        a = age_of(r[0])
        if a is not None and 15 <= a < 60:
            out.append(("Men", a, num(r[1])))
    out += [("Women", a, num(total[a - 14])) for a in range(15, 60)]  # total[0] is all ages, total[1] age 15
    d = pd.DataFrame(out, columns=["sex", "age", "partner"])
    return pd.concat([d, d.groupby("age", as_index=False).partner.sum().assign(sex="Both")])


def shares(g, total):
    g = g.copy()
    for k in ("partner", "parents", "alone"):
        g[k] = 100 * g[k] / g[total]
    g["other"] = 100 - g.partner - g.parents - g.alone
    return g


def japan():
    out = []
    for year in range(2000, 2026, 5):
        d = jp_parents(year).merge(jp_partner(year), on=["sex", "age"])
        alone = jp_alone(year)
        if year == 2005:
            d["band"] = d.age // 5 * 5
            five = d.groupby(["sex", "band"], as_index=False)[["total", "parents", "partner"]].sum()
            five = five.merge(alone.rename(columns={"age": "band"}), on=["sex", "band"])
            parts = [five[five.band == lo].assign(age=n) for n, (lo, hi) in BANDS.items() if hi - lo == 4]
            two = five[five.band.isin([25, 30])].groupby("sex", as_index=False)[["total", *CATS[:3]]].sum()
            parts.append(two.assign(age="25-34"))
        else:
            d = d.merge(alone, on=["sex", "age"])
            parts = [d[d.age.between(18, 39)].assign(age=lambda x: x.age.astype(str))]
            for n, (lo, hi) in BANDS.items():
                g = d[d.age.between(lo, hi)]
                assert len(g) == 3 * (hi - lo + 1), (year, n, len(g))
                parts.append(g.groupby("sex", as_index=False)[["total", *CATS[:3]]].sum().assign(age=n))
        out.append(shares(pd.concat(parts), "total").assign(year=year))
    return pd.concat(out).assign(country="Japan", source="Population census (e-Stat)", flag="")


def singapore():
    d = json.loads((DATA / "sgp" / "M810891.json").read_text("utf-8"))["Data"]["row"]
    v = {(r["seriesNo"], int(c["key"])): float(c["value"]) for r in d for c in r["columns"]
         if re.fullmatch(r"[\d.]+", c["value"])}
    name = {r["seriesNo"]: r["rowText"] for r in d}
    rows = []
    for n, sex, age in [("3", "Both", "25-34"), ("9", "Men", "25-34"), ("15", "Women", "25-34"),
                        ("4", "Both", "35-49"), ("10", "Men", "35-49"), ("16", "Women", "35-49")]:
        assert age[:2] in name[n] and age[3:] in name[n], name[n]
        for y in sorted(y for s, y in v if s == n):
            t = v[n, y]
            p = [v[f"{n}.1", y], v[f"{n}.2.1.1", y] + v[f"{n}.2.2.1", y], v[f"{n}.3", y]]
            src = "Census" if y in (2010, 2020) else "General Household Survey" if y in (2015, 2025) else \
                "Comprehensive Labour Force Survey"
            rows.append(["Singapore", sex, age, y, *[100 * x / t for x in p], 100 - 100 * sum(p) / t,
                         f"SingStat M810891 ({src})", ""])
    out = pd.DataFrame(rows, columns=COLS)
    out.loc[out.year.isin([2011, 2015, 2016, 2020, 2021, 2025]), "flag"] = "change of source"
    return out


def korea():
    rows = []
    # thousands: people 19-34 in ordinary households, alone, with parents, couple household, other
    src = "Census 20% sample, young people release 2023"
    for y, t, a, p, c, o in [(2000, 11851, 781, 5470, 4394, 1206), (2005, 11054, 1052, 5421, 3299, 1283),
                             (2010, 9976, 1253, 5108, 2484, 1131), (2015, 9770, 1259, 5708, 2000, 804),
                             (2020, 9615, 1935, 5321, 1489, 870)]:
        rows.append(["South Korea", "Both", "19-34", y, *[100 * x / t for x in (c, p, a, o)], src,
                     "register census from 2015" if y == 2015 else ""])
    # thousands: one-person households and Korean nationals. 2019-2020 nationals by sex from the sex ratio.
    def split(total, ratio):
        return total * ratio / (100 + ratio), total * 100 / (100 + ratio)
    reg = [("20-29", 2019, (587, 531), split(3204 + 3343, 112.2)), ("20-29", 2020, (650, 617), split(3193 + 3423, 111.3)),
           ("30-39", 2019, (664, 372), split(3030 + 3791, 106.2)), ("30-39", 2020, (715, 401), split(3033 + 3594, 106.7)),
           ("30-39", 2024, (878, 526), (3702 - 360, 3246 - 206)), ("30-39", 2025, (897, 546), (3746 - 367, 3264 - 206))]
    for age, y, n, pop in reg:
        for sex, a, t in [("Men", n[0], pop[0]), ("Women", n[1], pop[1]), ("Both", sum(n), sum(pop))]:
            rows.append(["South Korea", sex, age, y, None, None, 100 * a / t, None, "Register census releases", ""])
    return pd.DataFrame(rows, columns=COLS)


def hong_kong():
    # people in domestic households, living with parent(s) only, living alone
    young = {2006: (858445, 801842, 9935), 2011: (843171, 797350, 7390), 2016: (750340, 705447, 8804)}
    wide = {2011: (1785150, 1289250, 62613), 2016: (1694977, 1225278, 58321), 2021: (1461032, 1060610, 64545)}
    diff = {y: tuple(w - n for w, n in zip(wide[y], young[y])) for y in (2011, 2016)}
    rows = []
    for age, d in [("15-24", young), ("25-34", diff), ("15-34", wide)]:
        for y, (t, p, a) in d.items():
            rows.append(["Hong Kong", "Both", age, y, None, 100 * p / t, 100 * a / t, None, "Census, youths report", ""])
    for sex, age, y, p in [("Men", "15-24", 2016, 94.9), ("Women", "15-24", 2016, 93.0),
                           ("Men", "15-34", 2021, 77.0), ("Women", "15-34", 2021, 68.2)]:
        rows.append(["Hong Kong", sex, age, y, None, p, None, None, "Census, youths report", ""])
    return pd.DataFrame(rows, columns=COLS)


def taiwan():
    v = {("15-24", 2019): (2.75, 2.27), ("25-34", 2019): (34.72, 4.39), ("35-44", 2019): (68.79, 3.23),
         ("15-24", 2024): (2.71, 3.66), ("25-34", 2024): (29.66, 6.09), ("35-44", 2024): (58.29, 4.48)}
    return pd.DataFrame([["Taiwan", "Women", age, y, p, None, a, None, "MOHW survey of women aged 15-64", ""]
                         for (age, y), (p, a) in v.items()], columns=COLS)


def htm_rows(name):
    s = (DATA / "chn" / name).read_bytes().decode("gb18030", errors="replace")
    clean = [[re.sub(r"<[^>]+>|&nbsp;|[\s　]", "", c) for c in re.findall(r"<td.*?</td>", r, flags=re.S | re.I)]
             for r in re.findall(r"<tr.*?</tr>", s, flags=re.S | re.I)]
    return [[c for c in r if c] for r in clean]


def china():
    rows = []
    for y in (2010, 2020):
        read = (lambda n: htm_rows(f"{n}_2010.htm")) if y == 2010 else (
            lambda n: [[re.sub(r"[\s　]", "", str(c)) for c in r if pd.notna(c)]
                       for r in pd.read_excel(DATA / "chn" / f"{n}_2020.xls", header=None).values.tolist()])
        one, pop = read("onep"), read("pop")
        head = next(r for r in one if any("20-24岁" in c for c in r) and any("30-34岁" in c for c in r))
        bands = [c for c in head if re.match(r"\d", c)]
        nat = next(r for r in one if r and r[0] == "全国")[1:]
        assert len(nat) == 3 * (len(bands) + 1), (y, len(nat), bands)
        for band in ("20-24", "25-29", "30-34", "35-39"):
            i = 3 * (1 + bands.index(band + "岁"))
            p = next(r for r in pop if r and r[0] == band + "岁")[1:4]
            for k, sex in enumerate(SEXES):
                rows.append([sex, band, y, num(nat[i + k]), num(p[k])])
    d = pd.DataFrame(rows, columns=["sex", "age", "year", "alone", "total"])
    wide = d[d.age.isin(["25-29", "30-34"])].groupby(["sex", "year"], as_index=False)[["alone", "total"]].sum()
    d = pd.concat([d, wide.assign(age="25-34")])
    d["alone"] = 100 * d.alone / d.total
    # 5.4 million one-person households under 15 in 2020 (2.6 million in 2010), so absent members look undercounted
    d["flag"] = d.year.map({2010: "", 2020: "one-person households probably overcounted"})
    return d.assign(country="China", source="Population census, tables 5-2 and 3-1", partner=None, parents=None,
                    other=None)


def load():
    download()
    parts = [f()[COLS].astype(dict.fromkeys(CATS, float)) for f in
             (japan, singapore, korea, hong_kong, taiwan, china)]
    return pd.concat(parts, ignore_index=True)


def main():
    d = load()
    full = d.dropna(subset=CATS)
    assert ((full[CATS].sum(axis=1) - 100).abs() < 0.5).all() and (full[CATS] >= 0).all().all()
    assert not d.duplicated(["country", "sex", "age", "year"]).any()
    d[CATS] = d[CATS].round(4)
    d.to_csv(OUT, index=False)
    print(f"{OUT}: {len(d)} rows")


if __name__ == "__main__":
    main()
