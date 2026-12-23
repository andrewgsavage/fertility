"""South Korea: Statistics Korea (Ministry of Data and Statistics since 2025) birth and marriage releases
for docs/country-data/south-korea.md.

    pixi run python analysis/NSO/scripts/country_data/kor.py

KOSIS blocked scripted access, so this reads the long tables in the Korean HWPX files of the yearly releases:
Birth Statistics in 2025 (August 2026) and Marriage and Divorce Statistics in 2025 (March 2026). The birth
release gives age at first birth, marriage duration and births outside marriage for 2015-2025 only; earlier
years are transcribed below from the 2010 and 2018 releases.
Raw files are cached in data_dir("NSO")/country_pages/KOR/. Writes KOR.csv and KOR.yaml.
"""

import re
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd
import requests
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "KOR"
OUT = outputs_dir("NSO") / "countries"
FILES = {
    "births_2025.hwpx": "https://mods.go.kr/boardDownload.es?bid=204&list_no=446625&seq=2",
    "marriages_2025.hwpx": "https://mods.go.kr/boardDownload.es?bid=204&list_no=444103&seq=5",
}
PAGE = "https://mods.go.kr/board.es?mid=a10301020300&bid=204&act=view&list_no={}"
BIRTHS = f"[Birth Statistics in 2025]({PAGE.format(446625)})"
MARRIAGES = f"[Marriage and Divorce Statistics in 2025]({PAGE.format(444103)})"
RELEASE_2010 = ("[2010 release](https://m.korea.kr/expertWeb/resources/files/data/document_file/2011/"
                "2010%EB%85%84%20%EC%B6%9C%EC%83%9D%ED%86%B5%EA%B3%84%28%ED%99%95%EC%A0%95%29.pdf)")
RELEASE_2018 = "[2018 release](https://www.index.go.kr/unity/potal/FileDown.do?seq=20&id=1428&div=1)"
START = 2000

# 2000-2010: 2010 release, tables 5, 7 and 9. 2011-2014: 2018 release, tables 5, 7 and 9.
EARLIER = {
    "mab1": [27.68, 27.97, 28.29, 28.57, 28.83, 29.08, 29.27, 29.42, 29.60, 29.85, 30.10, 30.2, 30.5, 30.7, 31.0],
    "within_2_years": [77.5, 76.8, 74.5, 72.7, 72.2, 71.5, 71.9, 73.0, 74.0, 72.4, 71.7, 72.9, 72.5, 72.1, 71.0],
    "outside_marriage": [0.9, 1.0, 1.1, 1.3, 1.3, 1.5, 1.5, 1.6, 1.8, 2.0, 2.1, 2.1, 2.1, 2.1, 2.0],
}
H = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"


def tables(name):
    """Every table in an HWPX file, as a list of rows of cell text."""
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.get(FILES[name], headers={"User-Agent": "Mozilla/5.0"}, timeout=900)
        r.raise_for_status()
        if len(r.content) != int(r.headers.get("Content-Length", len(r.content))):
            raise ValueError(f"{name}: incomplete download")
        path.write_bytes(r.content)
    out = []
    with zipfile.ZipFile(path) as z:
        for part in sorted(n for n in z.namelist() if re.search(r"section\d+\.xml$", n)):
            for t in ET.fromstring(z.read(part)).iter(H + "tbl"):
                cells = {}
                for c in t.iter(H + "tc"):
                    a = c.find(H + "cellAddr")
                    text = "".join(x.text or "" for x in c.iter(H + "t")).strip().replace("–", "-")
                    cells.setdefault(int(a.get("rowAddr")), {})[int(a.get("colAddr"))] = text
                out.append([[v for _, v in sorted(r.items())] for _, r in sorted(cells.items())])
    return out


def number(text):
    return float(text.replace(",", ""))


def long_table(found, *wanted):
    """{year: {column: value}} from the first table with a year per row and the wanted text in its head."""
    for t in found:
        head = " ".join(" ".join(r) for r in t[:3])
        years = [r for r in t if r[0].isdigit() and len(r[0]) == 4]
        if len(years) > 30 and all(w in head for w in wanted):
            names = next(r for r in t if len(r) == len(years[0]))
            return {int(r[0]): dict(zip(names[1:], map(number, r[1:]))) for r in years}
    raise ValueError(f"no table with {wanted}")


def wide_row(found, label, after=None):
    """{year: value} for one row of the first 2015-2025 table that has it, below the row containing `after`."""
    for t in found:
        years = next((r[1:12] for r in t if r[1:12] == [str(y) for y in range(2015, 2026)]), None)
        on = after is None
        for r in t if years else []:
            on = on or any(after in c for c in r)
            if on and label in r:
                i = r.index(label)
                return dict(zip(map(int, years), map(number, r[i + 1:i + 12])))
    raise ValueError(f"no row {label}")


def main():
    births, marriages = tables("births_2025.hwpx"), tables("marriages_2025.hwpx")
    data = []

    def add(ind, group, year, value):
        if year >= START:
            data.append((ind, group, year, value))

    rates = long_table(births, "합계출산율", "45-49세")
    ages = ["15-19세", "20-24세", "25-29세", "30-34세", "35-39세", "40-44세"]
    for y, v in rates.items():
        add("tfr", "", y, v["합계출산율"])
        if abs(sum(v[a] for a in [*ages, "45-49세"]) / 200 - v["합계출산율"]) > 0.03:
            raise ValueError(f"{y}: rates by age don't sum to the TFR")
    for a in ages:
        for y, v in rates.items():
            add("asfr", a[:5].replace("-", "–"), y, v[a])
    for y, v in {**dict(enumerate(EARLIER["mab1"], START)), **wide_row(births, "첫째아", "출산연령")}.items():
        add("mab1", "", y, round(v, 1))
    order = long_table(births, "첫째아", "넷째아 이상", "(단위: 명)")
    for name, cols in {"First births": ["첫째아"], "Second births": ["둘째아"],
                       "Third and later births": ["셋째아", "넷째아 이상"]}.items():
        for y, v in order.items():
            add("births_order", name, y, sum(v[c] for c in cols))
    unknown = {y: 1 - sum(v[c] for c in v if c != "계*") / v["계*"] for y, v in order.items() if y >= START}
    print(f"births of unknown order: {min(unknown.values()):.2%} to {max(unknown.values()):.2%}")
    wives = long_table(marriages, "여자인구", "일반혼인율")
    for a in ages[1:5]:
        for y, v in wives.items():
            add("marriages", a[:5].replace("-", "–"), y, v[a])
    for y, v in {**dict(enumerate(EARLIER["within_2_years"], START)),
                 **wide_row(births, "2년 미만", "첫째아")}.items():
        add("within_2_years", "", y, v)
    for y, v in {**dict(enumerate(EARLIER["outside_marriage"], START)), **wide_row(births, "혼인 외", "비중")}.items():
        add("outside_marriage", "", y, v)

    korean = "Births registered by Korean nationals."
    spliced = f"2000–2010 from the {RELEASE_2010}, 2011–2014 from the {RELEASE_2018}."
    meta = {"office": "Statistics Korea (Ministry of Data and Statistics)", "indicators": {
        "tfr": {"tab": "Total fertility rate", "title": "Total fertility rate", "unit": "Births per woman",
                "decimals": 2, "zero": False, "note": f"{BIRTHS}, table 2 of the appendix, {START}–2025, final. {korean}"},
        "asfr": {"tab": "Birth rates by age", "title": "Births per 1,000 women by age",
                 "unit": "Births per 1,000 women", "decimals": 1, "color": "age",
                 "note": f"{BIRTHS}, table 2 of the appendix, {START}–2025, five-year groups as published. {korean}"},
        "mab1": {"tab": "Age at first birth", "title": "Mean age of mothers at first birth", "unit": "Years",
                 "decimals": 1, "zero": False,
                 "note": f"{BIRTHS}, table 5, 2015–2025. {spliced} Average over the births of the year, so it also "
                         "moves with the age structure of women."},
        "births_order": {"tab": "Births by order", "title": "Births by birth order", "unit": "Live births",
                         "decimals": 0, "color": "order",
                         "note": f"{BIRTHS}, table 3 of the appendix, {START}–2025. Counts, not rates. Births of unknown "
                                 "order, under 1% every year, are left out."},
        "marriages": {"tab": "Marriages by age", "title": "Marriages per 1,000 women by age",
                      "unit": "Marriages per 1,000 women", "decimals": 1, "color": "age",
                      "note": f"{MARRIAGES}, appendix, {START}–2025. All marriages registered in the year, first and later, "
                              "per 1,000 women of that age, married or not."},
        "within_2_years": {"tab": "First births soon after marriage",
                           "title": "First births within two years of marriage", "unit": "% of first births",
                           "decimals": 1, "zero": False,
                           "note": f"{BIRTHS}, table 9, 2015–2025. {spliced} From the start of married life, registered or "
                                   "not. Covers only couples who had a first birth that year."},
        "outside_marriage": {"tab": "Births outside marriage", "title": "Births outside marriage",
                             "unit": "% of births", "decimals": 1,
                             "note": f"{BIRTHS}, table 10, 2015–2025. {spliced} By legal marital status, leaving out births "
                                     "where it is unknown."},
    }}
    df = pd.DataFrame(data, columns=["indicator", "group", "year", "value"])
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "KOR.csv", index=False, lineterminator="\n")
    (OUT / "KOR.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


if __name__ == "__main__":
    main()
