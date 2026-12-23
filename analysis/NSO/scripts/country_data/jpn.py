"""Japan: Ministry of Health, Labour and Welfare vital statistics (e-Stat tables of the 2008 and 2025
final reports) for docs/country-data/japan.md.

    pixi run python analysis/NSO/scripts/country_data/jpn.py

The 2025 tables give rates by age and order for 2000, 2005 and every year from 2009; the 2008 tables fill
2001-2004 and 2006-2008. Table numbers are those of the report's first volume (上巻).
Raw files are cached in data_dir("NSO")/country_pages/JPN/. Writes JPN.csv and JPN.yaml.
"""

import csv
import io

import pandas as pd
import requests
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "JPN"
OUT = outputs_dir("NSO") / "countries"
URL = "https://www.e-stat.go.jp/stat-search/file-download?statInfId={}&fileKind=1"
LIST = ("https://www.e-stat.go.jp/en/stat-search/files?page=1&layout=datalist&toukei=00450011&tstat=000001028897"
        "&cycle=7&year=20250&month=0&tclass1=000001053058&tclass2=000001053061&tclass3={}")
BIRTHS, MARRIAGES = LIST.format("000001053064"), LIST.format("000001053069")
TABLES = {
    "t4-1": "000040503640",  # births, crude rate, sex ratio, TFR by year
    "t4-18": "000040525845",  # fertility rate by birth order and age
    "t4-18_2008": "000003070939",
    "t4-19": "000040503655",  # mean age of mother by birth order
    "t4-29": "000040503666",  # births in and outside marriage
    "t4-32": "000040503669",  # births by nationality of parents
    "t9-8": "000040525847",  # first marriages per 1,000 population by age
}
START = 2000


def rows(name):
    path = RAW / f"{name}.csv"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL.format(TABLES[name]), headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
        r.raise_for_status()
        path.write_bytes(r.content)
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp932")
    return [[c.strip().strip("　") for c in r] for r in csv.reader(io.StringIO(text))]


def by_year(name, section=None):
    """{year: cells after the year}, from the block headed `section` if the table has several."""
    out, on = {}, section is None
    for r in rows(name):
        if r and section and section in r[0]:
            on, out = True, {}
        elif on and r and r[0].isdigit() and len(r[0]) == 4:
            if int(r[0]) in out:  # the next block (percentages) starts over
                break
            out[int(r[0])] = r[1:]
    return out


def order_rates(name):
    """{(order, age, year): rate per woman} from table 4-18; order 0 is all births."""
    out, years, order = {}, None, -1
    for r in rows(name):
        label = r[0].replace("　", "").replace(" ", "") if r else ""
        if len(r) > 5 and not label and r[1].isdigit():
            years = [int(y) for y in r[1:]]
        elif years and label in ("総数", "第1子", "第１子", "第2子", "第２子") or years and label.startswith("第３子"):
            if not any(r[1:]):
                order += 1
                continue
            out.update({(order, "total", y): float(v) for y, v in zip(years, r[1:])})
        elif years and "～" in label:
            age = label.replace("歳", "").replace("～", "–")
            out.update({(order, age, y): float(v) for y, v in zip(years, r[1:])})
    if order != 3:
        raise ValueError(f"{name}: expected 4 blocks, got {order + 1}")
    return out


def main():
    data = []

    def add(ind, group, year, value):
        if year >= START:
            data.append((ind, group, year, value))

    tfr = {y: float(v[-1]) for y, v in by_year("t4-1").items() if v[-1] != "…"}
    for y, v in tfr.items():
        add("tfr", "", y, v)
    rates = order_rates("t4-18_2008") | order_rates("t4-18")
    years = sorted({y for _, _, y in rates if y >= START})
    for age in ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]:
        for y in years:
            add("asfr", age, y, round(rates[0, age, y] * 200, 2))  # sum of 5 single-year rates -> mean per 1,000
    for y, v in by_year("t4-19").items():
        add("mab1", "", y, float(v[1]))
    for o, name in enumerate(["First births", "Second births", "Third and later births"], 1):
        for y in years:
            add("births_order", name, y, rates[o, "total", y])
    for y in years:
        total = sum(rates[o, "total", y] for o in (1, 2, 3))
        if abs(total - rates[0, "total", y]) > 0.001 or abs(total - tfr[y]) > 0.006:
            raise ValueError(f"{y}: orders sum to {total}, TFR {tfr[y]}")
    wives = by_year("t9-8", "妻")
    for i, age in enumerate(["20–24", "25–29", "30–34", "35–39"], 1):
        for y, v in wives.items():
            add("marriages", age, y, float(v[i]))
    for y, v in by_year("t4-29").items():
        add("outside_marriage", "", y, round(100 * int(v[2]) / int(v[0]), 2))
    for y, v in by_year("t4-32").items():
        foreign = int(v[0]) - int(v[1])
        if foreign != int(v[2]):
            raise ValueError(f"{y}: parents' nationality doesn't add up")
        add("foreign_parent", "", y, round(100 * foreign / int(v[0]), 2))

    revised = "Births for 2004, 2006 and 2009–2017 include the 2019 correction for late municipal reports."
    japanese = "Births in Japan to Japanese nationals; rates are per Japanese woman."
    meta = {"office": "Ministry of Health, Labour and Welfare", "indicators": {
        "tfr": {"tab": "Total fertility rate", "title": "Total fertility rate", "unit": "Births per woman",
                "decimals": 2, "zero": False,
                "note": f"[Vital Statistics, table 4-1]({BIRTHS}), {START}–2025, final figures. {japanese} The 2025 "
                        "rate will be recalculated with the 2025 census population."},
        "asfr": {"tab": "Birth rates by age", "title": "Births per 1,000 women by age",
                 "unit": "Births per 1,000 women", "decimals": 1, "color": "age",
                 "note": f"[Vital Statistics, table 4-18]({BIRTHS}), {START}–2025, 2001–2004 and 2006–2008 from the 2008 "
                         "edition. The table sums the rates at the five single ages; they are divided by five here. "
                         f"15–19 includes births under 15. {revised}"},
        "mab1": {"tab": "Age at first birth", "title": "Mean age of mothers at first birth", "unit": "Years",
                 "decimals": 1, "zero": False,
                 "note": f"[Vital Statistics, table 4-19]({BIRTHS}), {START}–2025. Average over the births of the year, "
                         "so it also moves with the age structure of women. Order counts all of the mother's live births."},
        "births_order": {"tab": "TFR by birth order", "title": "TFR by birth order", "unit": "Births per woman",
                         "decimals": 2, "color": "order",
                         "note": f"[Vital Statistics, table 4-18]({BIRTHS}), {START}–2025, 2001–2004 and 2006–2008 from the "
                                 "2008 edition. Per woman whatever her number of children. The three orders sum to the "
                                 f"TFR. {revised}"},
        "marriages": {"tab": "First marriages by age", "title": "First marriages per 1,000 women by age",
                      "unit": "First marriages per 1,000 women", "decimals": 1, "color": "age",
                      "note": f"[Vital Statistics, table 9-8]({MARRIAGES}), {START}–2025. Per 1,000 women of that age, "
                              "married or not, by age when married life began. Only marriages registered in the year "
                              "married life began, so the level is lower than for all marriages."},
        "outside_marriage": {"tab": "Births outside marriage", "title": "Births outside marriage",
                             "unit": "% of births", "decimals": 1,
                             "note": f"[Vital Statistics, table 4-29]({BIRTHS}), {START}–2025. Births to parents not "
                                     "legally married to each other."},
        "foreign_parent": {"tab": "Births with a foreign parent", "title": "Births with one foreign parent",
                           "unit": "% of births", "decimals": 1,
                           "note": f"[Vital Statistics, table 4-32]({BIRTHS}), {START}–2025. One Japanese and one foreign "
                                   "parent. Births to two foreign parents aren't in these statistics. Births outside "
                                   "marriage to Japanese mothers count as having two Japanese parents."},
    }}
    df = pd.DataFrame(data, columns=["indicator", "group", "year", "value"])
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "JPN.csv", index=False, lineterminator="\n")
    (OUT / "JPN.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


if __name__ == "__main__":
    main()
