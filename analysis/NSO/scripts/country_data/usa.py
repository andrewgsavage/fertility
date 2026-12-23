"""United States: NCHS birth reports and marriage rates and Census Bureau table MS-2 for docs/countries/united-states.md.

cdc.gov refuses scripted downloads (HTTP 403), so the NCHS files are saved by hand from a browser
under the names in NCHS_FILES; the Census Bureau table downloads itself.
"""

import re
import urllib.request

import pandas as pd
import pypdf
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "USA"
OUT = outputs_dir("NSO") / "countries"
NVSR = "https://www.cdc.gov/nchs/data/nvsr"
NCHS_FILES = {
    "nvsr61-01.pdf": f"{NVSR}/nvsr61/nvsr61_01.pdf",
    "nvsr61-01-tables.pdf": f"{NVSR}/nvsr61/nvsr61_01_tables.pdf",
    "nvsr66-01.pdf": f"{NVSR}/nvsr66/nvsr66_01.pdf",
    "nvsr67-01.pdf": f"{NVSR}/nvsr67/nvsr67_01.pdf",
    "nvsr67-08.pdf": f"{NVSR}/nvsr67/nvsr67_08-508.pdf",
    "nvsr68-13.pdf": f"{NVSR}/nvsr68/nvsr68_13-508.pdf",
    "nvsr70-02.pdf": f"{NVSR}/nvsr70/nvsr70-02-508.pdf",
    "nvsr70-17.pdf": f"{NVSR}/nvsr70/nvsr70-17.pdf",
    "nvsr72-01.pdf": f"{NVSR}/nvsr72/nvsr72-01.pdf",
    "nvsr73-02.pdf": f"{NVSR}/nvsr73/nvsr73-02.pdf",
    "nvsr74-1.pdf": f"{NVSR}/nvsr74/nvsr74-1.pdf",
    "nvsr75-02.pdf": f"{NVSR}/nvsr75/nvsr75-02.pdf",
    "nmdr00-24.xlsx": "https://www.cdc.gov/nchs/data/dvs/marriage-divorce/national-marriage-divorce-rates-00-24.xlsx",
}
MS2 = "https://www2.census.gov/programs-surveys/demo/tables/families/time-series/marital/ms2.xls"
AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
ORDERS = ["First births", "Second births", "Third and later births"]
# The report with each year's rates by birth order, after the last one with a time series.
ORDER_REPORTS = {2016: "nvsr67-01", 2017: "nvsr67-08", 2018: "nvsr68-13", 2019: "nvsr70-02", 2020: "nvsr70-17",
                 2021: "nvsr72-01", 2022: "nvsr73-02", 2023: "nvsr74-1"}
# Data Brief 571, figure 2: final birth rates by age, 2025.
BRIEF = "https://www.cdc.gov/nchs/data/databriefs/db571.pdf"
FINAL_2025 = {"10–14": 0.1, "15–19": 11.7, "20–24": 52.3, "25–29": 85.7, "30–34": 96.3, "35–39": 55.2, "40–44": 12.8, "45–49": 1.1}
# Final data for 2024 (nvsr75-02), table 3: all births, first, second, order not stated; and the rate at 15-44.
BIRTHS_2024 = [3628934, 1427020, 1137499, 15348]
FERTILITY_2024 = 53.8


def pages(name):
    return [p.extract_text() for p in pypdf.PdfReader(RAW / f"{name}.pdf").pages]


def numbers(text):
    return [float(v.replace(",", "")) for v in re.findall(r"(?<![\w.])\d[\d,]*\.\d", text)]


def series(name, title, columns):
    """{year: numbers} for the all-races rows of a table by year, which come first on the table's first page.

    columns is how many numbers a row must have.
    """
    page = next(t for t in pages(name) if re.search(title, t) and "All races" in t and re.search(r"\n20\d\d ?\d? ?\.", t))
    out = {}
    for line in page[page.index("All races"):].split("\n"):
        m = re.match(r"((?:19|20)\d\d)\d? ?\.[ .]*(?=\d)(.*)", line)
        if not m:
            continue
        year, values = int(m[1]), numbers(" " + m[2])
        if year in out:  # the next race group has begun
            break
        if len(values) != columns:
            raise ValueError(f"{name} {year}: {line}")
        out[year] = values
    return out


def order_rates(name):
    """[all, first, second] births per 1,000 women 15-44, all races, from a report's table by age and order."""
    page = next(t for t in pages(name)[8:] if re.search(r"Birth rates, by age.{0,12} of mother, live-birth", t) and "1st child" in t)
    i, j = page.index("1st child"), page.index("2nd child")
    # The first "All races" row holds the total: 12 numbers, the first being the rate at 15-44.
    return [numbers(page[:i])[-11:][0], numbers(page[i + 3:j])[0], numbers(page[j + 3:])[0]]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    missing = [f"{n}: {u}" for n, u in NCHS_FILES.items() if not (RAW / n).exists()]
    if missing:
        raise SystemExit(f"Save these from a browser to {RAW}:\n" + "\n".join(missing))
    if not (RAW / "ms2.xls").exists():
        (RAW / "ms2.xls").write_bytes(urllib.request.urlopen(MS2, timeout=60).read())
    rows = []

    # TFR, 10-14, 15-19, 15-17, 18-19, 20-24, ... 45-49; the later report wins where both have a year.
    rates = series("nvsr61-01", r"Table 4\. Birth rates, by age", 11) | series("nvsr75-02", r"Table 2\. Birth rates, by age", 11)
    for y, v in sorted(rates.items()):
        rows.append(("tfr", "", y, v[0] / 1000))
        rows += [("asfr", a, y, x) for a, x in zip(AGES, [v[2], *v[5:10]])]
    rows.append(("tfr", "", 2025, round(5 * sum(FINAL_2025.values()) / 1000, 3)))
    rows += [("asfr", a, 2025, FINAL_2025[a]) for a in AGES]

    ages = series("nvsr61-01-tables", r"Mean age of mother, by live-birth order", 9) \
        | series("nvsr75-02", r"Table 4\. Mean age of mother", 9)
    rows += [("mab1", "", y, v[1]) for y, v in sorted(ages.items())]

    order = {y: v[:3] for y, v in series("nvsr66-01", r"Table 9\. Birth rates, by live-birth order", 8).items()}
    order |= {y: order_rates(name) for y, name in ORDER_REPORTS.items()}
    # 2024: the report has births by order but not rates, so the 15-44 rate is split by them.
    order[2024] = [FERTILITY_2024] + [FERTILITY_2024 * n / (BIRTHS_2024[0] - BIRTHS_2024[-1]) for n in BIRTHS_2024[1:3]]
    for y, (total, first, second) in sorted(order.items()):
        print(y, total, first, second)
        rows += [("births_order", o, y, round(v, 1)) for o, v in zip(ORDERS, [first, second, total - first - second])]

    t = pd.read_excel(RAW / "nmdr00-24.xlsx", header=None).iloc[3:28]
    rows += [("marriages", "", int(str(y)[:4]), float(v)) for y, v in sorted(zip(t[0], t[3]), key=lambda r: str(r[0]))]

    t = pd.read_excel(RAW / "ms2.xls", header=None)
    seen = set()
    for y, men, women in t.iloc[9:, :3].itertuples(index=False):  # a revised "2021r" row comes before the original
        m = re.fullmatch(r"(\d{4})(?:\.0)?[a-z]?", str(y).strip())
        if m and int(m[1]) >= 1980 and m[1] not in seen:
            seen.add(m[1])
            rows += [("marriage_age", "Women", int(m[1]), float(women)), ("marriage_age", "Men", int(m[1]), float(men))]

    # All, 15-19, 15-17, 18-19, 20-24, ...
    unmarried = series("nvsr61-01", r"Table 16\. Birth rates for unmarried", 9) | series("nvsr75-02", r"Table 7\. Birth rates for unmarried", 9)
    for y, v in sorted(unmarried.items()):
        rows += [("unmarried", a, y, x) for a, x in zip(AGES, [v[1], *v[4:9]])]

    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    df = df[df["year"] >= 1980]
    rank = {g: i for i, g in enumerate([*AGES, *ORDERS, "Women", "Men", ""])}
    keys = {k: i for i, k in enumerate(META["indicators"])}
    df = df.sort_values(["indicator", "group", "year"], kind="stable",
                        key=lambda s: s if s.name == "year" else s.map(keys if s.name == "indicator" else rank))
    print(df.groupby(["indicator", "group"], sort=False)["year"].agg(["min", "max", "count"]))
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "USA.csv", index=False)
    (OUT / "USA.yaml").write_text(yaml.safe_dump(META, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")


REPORTS = "NCHS, National Vital Statistics Reports, Births: Final Data"
Y2010 = f"[2010]({NCHS_FILES['nvsr61-01.pdf']})"
Y2024 = f"[2024]({NCHS_FILES['nvsr75-02.pdf']})"
META = {
    "office": "National Center for Health Statistics and Census Bureau",
    "indicators": {
        "tfr": {
            "tab": "Total fertility rate", "title": "Total fertility rate", "unit": "Births per woman",
            "decimals": 2, "zero": False,
            "note": f"{REPORTS} for {Y2010}, table 4, 1980–2009, and {Y2024}, table 2, 2010–2024. 2025 is five times the sum of "
                    f"the final rates by age in [Data Brief 571]({BRIEF}). In 2023 the rate is 0.03 above the Human Fertility "
                    "Database’s (1.62 against 1.59), the only gap over 0.02 since 2010; the database makes its own "
                    "population estimates.",
        },
        "asfr": {
            "tab": "Birth rates by age", "title": "Births per 1,000 women by age", "unit": "Births per 1,000 women",
            "decimals": 1, "color": "age",
            "note": f"{REPORTS} for {Y2010}, table 4, 1980–2009, and {Y2024}, table 2, 2010–2024; [Data Brief 571]({BRIEF}), "
                    "final data for 2025.",
        },
        "mab1": {
            "tab": "Age at first birth", "title": "Mean age at first birth", "unit": "Years", "decimals": 1, "zero": False,
            "note": f"{REPORTS} for 2010, [internet table I–1]({NCHS_FILES['nvsr61-01-tables.pdf']}), 1980–2009 (every five years "
                    f"before 2000), and {Y2024}, table 4, 2010–2024. A mean over the births of the year, so it also moves "
                    "with the age structure.",
        },
        "births_order": {
            "tab": "Birth rates by order", "title": "Births per 1,000 women aged 15–44 by birth order",
            "unit": "Births per 1,000 women aged 15–44", "decimals": 1, "color": "order",
            "note": f"{REPORTS} for [2015]({NCHS_FILES['nvsr66-01.pdf']}), table 9, 1980–2015, and the reports for "
                    + ", ".join(f"[{y}]({NCHS_FILES[n + '.pdf']})" for y, n in ORDER_REPORTS.items())
                    + f"; {Y2024}: the rate at 15–44 split by the births of each order in table 3. Third and later is the total less "
                    "first and second. Not adjusted for age within 15–44. The 2020 rates are as first published.",
        },
        "marriages": {
            "tab": "Marriages", "title": "Marriages per 1,000 people", "unit": "Marriages per 1,000 people", "decimals": 1,
            "note": "NCHS [marriage rates](https://www.cdc.gov/nchs/nvss/marriage-divorce.htm), 2000–2024, provisional counts "
                    "from the states. First and later marriages, per 1,000 people of all ages. Excludes Louisiana in 2006 "
                    "and Georgia in 2013 and 2014.",
        },
        "marriage_age": {
            "tab": "Age at first marriage", "title": "Median age at first marriage", "unit": "Years", "decimals": 1,
            "zero": False, "color": "sex",
            "note": "Census Bureau [table MS-2](https://www.census.gov/data/tables/time-series/demo/families/marital.html), "
                    "1980–2026, estimated from the Current Population Survey, so it moves a few tenths of a year with "
                    "sampling. Same-sex couples are included from 2019. The bureau changed its population estimates in 2025 "
                    "and 2026, so those years’ changes are partly methodological.",
        },
        "unmarried": {
            "tab": "Unmarried women’s birth rates", "title": "Births per 1,000 unmarried women by age",
            "unit": "Births per 1,000 unmarried women", "decimals": 1, "color": "age",
            "note": f"{REPORTS} for {Y2010}, table 16, 1985–2009, and {Y2024}, table 7, 2010–2024. Unmarried includes women "
                    "living with a partner. 40–44 includes births to women 45 and over.",
        },
    },
}


if __name__ == "__main__":
    main()
