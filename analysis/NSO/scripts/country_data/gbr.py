"""United Kingdom: ONS, National Records of Scotland and NISRA tables for docs/countries/united-kingdom.md."""

import urllib.request

import pandas as pd
import yaml

from common.paths import data_dir, outputs_dir

RAW = data_dir("NSO") / "country_pages" / "GBR"
ONS = data_dir("ONS")
OUT = outputs_dir("NSO") / "countries"
TOPIC = "https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages"
BIRTHS = f"{TOPIC}/livebirths/datasets"
FILE = BIRTHS.replace("gov.uk/", "gov.uk/file?uri=/")
MARRIAGES = f"{TOPIC}/marriagecohabitationandcivilpartnerships/datasets/marriagesinenglandandwales2013"
PARENTS = f"{FILE}/birthsbyparentscharacteristics"
DOWNLOADS = {
    "pc2016.xls": f"{PARENTS}/2016/birthsbyparentscharacteristics2016.xls",
    "pc2017.xls": f"{PARENTS}/2017/birthsbyparentscharacteristics2017.xls",
    "pc2018.xls": f"{PARENTS}/2018/parentscharacteristics2018workbook.xls",
    "pc2019.xls": f"{PARENTS}/2019/parentscharacteristics201912112020134413.xls",
    "pc2020.xlsx": f"{PARENTS}/2020/finalparentscharacteristics2020workbook.xlsx",
    "pc2021.xlsx": f"{PARENTS}/2021/correctionsparentscharacteristics2021workbook1.xlsx",
    "summary2022.xlsx": f"{FILE}/birthsummarytables/2022/birthssummary2022refreshedpopulations.xlsx",
    "reg2023.xlsx": f"{FILE}/birthsinenglandandwalesbirthregistrations/2023/2023birthregistrations.xlsx",
    "reg2024.xlsx": f"{FILE}/birthsinenglandandwalesbirthregistrations/2024/2024birthregistrations.xlsx",
    "cob2025.xlsx": f"{FILE}/parentscountryofbirth/2025/2025birthbyparentscountry.xlsx",
    "marriages2023.xlsx": MARRIAGES.replace("gov.uk/", "gov.uk/file?uri=/") + "/2023/marriagesworkbook2023.xlsx",
    "nisra2025.xlsx": "https://www.nisra.gov.uk/system/files/statistics/2026-11/Section%203%20-%20Births_Tables_2025.xlsx",
}
REG2025 = ONS / "2025birthregistrations.xlsx"
PC2022 = ONS / "parentscharacteristics2022.xlsx"
NRS = ONS / "scotland" / "nrs_births_ts_2024.xlsx"
EW = "England, Wales and Elsewhere"
ORDERS = ["First births", "Second births", "Third and later births"]
# Band in the ONS tables -> band in the order tables, summed to these six.
BANDS = ["Under 20", "20 to 24", "25 to 29", "30 to 34", "35 to 39", "40 and over"]


def sheet(path, name):
    return pd.read_excel(path, sheet_name=name, header=None)


def num(s):
    """Numbers from a column, some of whose cells are text with thousands separators; [x] and the like become NaN."""
    return pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce")


def shares_by_order():
    """{(year, band): shares of births that are first, second, third and later}, England and Wales, 2013-2025."""
    births = {}
    # 2013-2016: ONS's own split of the TFR by age and order.
    year = None
    for r in sheet(RAW / "pc2016.xls", "Table 5").iloc[9:].itertuples(index=False):
        if pd.notna(r[0]) and str(r[0]).strip()[:4].isdigit():
            year = int(str(r[0]).strip()[:4])
        band = str(r[1]).strip()
        if band in BANDS and year:
            births[year, band] = [r[3], r[4], r[5] + r[6] + r[7]]
    # 2017-2022: live births by number of previous children, leaving out those not stated.
    tables = {2017: (RAW / "pc2017.xls", "Table 5"), 2018: (RAW / "pc2018.xls", "Table 5"),
              2019: (RAW / "pc2019.xls", "Table 5"), 2020: (RAW / "pc2020.xlsx", "5"),
              2021: (RAW / "pc2021.xlsx", "5"), 2022: (PC2022, "Table_5")}
    for y, (path, name) in tables.items():
        for r in sheet(path, name).itertuples(index=False):
            band = str(r[0]).strip()
            band = "40 and over" if band in ("40 to 44", "45 and over") else band
            if band in BANDS and pd.notna(r[2]):
                n = [r[2], r[3], r[4] + r[5] + r[6]]
                births[y, band] = [a + b for a, b in zip(births.get((y, band), [0, 0, 0]), n)]
    # 2023-2025: the birth registrations tables, all multiplicities.
    for y, path in {2023: RAW / "reg2023.xlsx", 2024: RAW / "reg2024.xlsx", 2025: REG2025}.items():
        t = sheet(path, "Table_7")
        t = t[(t[0] == "All maternities") & t[2].astype(str).isin(["0", "1", "2", "3", "4 and over"])]
        for r in t.itertuples(index=False):
            band = "40 and over" if r[1] in ("40 to 44", "45 and over") else r[1]
            if band not in BANDS:
                continue
            n = births.setdefault((y, band), [0, 0, 0])
            i = {"0": 0, "1": 1}.get(str(r[2]), 2)
            n[i] += r[6] + r[7]
    return {k: [x / sum(v) for x in v] for k, v in births.items()}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in DOWNLOADS.items():
        if not (RAW / name).exists():
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            (RAW / name).write_bytes(urllib.request.urlopen(request, timeout=60).read())
    rows = []

    # Total fertility rate, by country.
    t = sheet(RAW / "summary2022.xlsx", "Table_1").iloc[9:]
    ew = dict(zip(num(t[0]), num(t[6])))
    for y, path in {2023: RAW / "reg2023.xlsx", 2024: RAW / "reg2024.xlsx", 2025: REG2025}.items():
        t = sheet(path, "Table_1")
        names = t.apply(lambda col: col.astype(str).str.split().str.join(" "))
        head = names.index[names[0].str.startswith("Area of usual residence Code")][0]
        col = [c for c in t.columns if "TFR" in names.loc[head, c]][-1]  # ages 15 to 49 where there are two
        ew[y] = float(t.loc[head + 1, col])
    t = sheet(NRS, "Table_8")
    t = t[t[1] == "Scotland"]
    sco = dict(zip(num(t[0]), num(t[5])))
    t = sheet(RAW / "nisra2025.xlsx", "Table 3.14")
    head = t.index[t[0] == "Age of mother"][0]
    ni_row = t[t[0].astype(str).str.startswith("Total Period")].iloc[0]
    ni = {int(t.loc[head, c]): float(ni_row[c]) for c in t.columns[1:] if pd.notna(t.loc[head, c])}
    for group, series in [("England and Wales", ew), ("Scotland", sco), ("Northern Ireland", ni)]:
        rows += [("tfr", group, int(y), round(v, 3)) for y, v in series.items() if y >= 1980 and pd.notna(v)]

    # Birth rates by age, England and Wales.
    t = sheet(REG2025, "Table_10").iloc[6:]
    t = t[(t[1] == EW) & (t[2] == "Mother")]
    asfr = {(int(y), band): v for y, band, v in zip(t[0], t[3], num(t[5]))}
    label = {"Under 20": "15–19", "20 to 24": "20–24", "25 to 29": "25–29", "30 to 34": "30–34",
             "35 to 39": "35–39", "40 and over": "40–44", "40 to 44": "40–44"}
    for (y, band), v in asfr.items():
        if band in BANDS and y >= 1980 and pd.notna(v):
            rows.append(("asfr", label[band], y, v))

    t = sheet(REG2025, "Table_11").iloc[6:]
    t = t[t[2] == EW]
    rows += [("mab1", "", int(y), v) for y, v in zip(t[0], num(t[4])) if int(y) >= 1980 and pd.notna(v)]

    # The TFR split by birth order: each age group's rate times the share of its births of that order.
    shares = shares_by_order()
    for y in sorted({y for y, _ in shares}):
        parts = [sum(5 * asfr[y, b] / 1000 * shares[y, b][i] for b in BANDS) for i in range(3)]
        print(y, [round(p, 3) for p in parts], "sum", round(sum(parts), 3), "published", ew[y])
        rows += [("births_order", o, y, round(p, 3)) for o, p in zip(ORDERS, parts)]

    # Women marrying per 1,000 unmarried women, opposite-sex marriages.
    t = sheet(RAW / "marriages2023.xlsx", "5a")
    head = next(i for i, r in t.iterrows() if r[0] == "Year")
    for c in t.columns:
        name = " ".join(str(t.loc[head, c]).split())
        if name.startswith("Women") and name[6:] in list(label)[1:]:
            rows += [("marriages", label[name[6:]], int(y), v)
                     for y, v in zip(t.loc[head + 1:, 0], num(t.loc[head + 1:, c])) if int(y) >= 1991 and pd.notna(v)]

    # Births by registration type; the labels changed over the years.
    t = sheet(REG2025, "Table_6").iloc[6:]
    t = t[(t[1] == EW) & (t[3] == "All ages") & (t[4] == "All ages")]
    t[6] = num(t[6])
    total = {int(r[0]): r[6] for r in t.itertuples(index=False) if str(r[2]).startswith("All registration")}
    for r in t.itertuples(index=False):
        kind, y = str(r[2]).lower(), int(r[0])
        if y < 1986 or kind.startswith("all"):
            continue
        group = ("Married or civil partners" if kind.startswith("within") else
                 "Mother alone" if kind.startswith("sole") else
                 "Unmarried, same address" if "same address" in kind else
                 "Unmarried, different addresses" if "different address" in kind else None)
        if group:
            rows.append(("registration", group, y, round(100 * r[6] / total[y], 2)))

    t = sheet(RAW / "cob2025.xlsx", "Table_1")
    head = next(i for i, r in t.iterrows() if str(r[0]).startswith("Country of birth"))
    for area, group in [("UK", "Born in the UK"), ("Total outside United Kingdom", "Born outside the UK")]:
        r = t[t[0] == area].iloc[0]
        rows += [("mother_origin", group, int(float(t.loc[head, c])), r[c] / 1000) for c in t.columns[1:]]

    df = pd.DataFrame(rows, columns=["indicator", "group", "year", "value"])
    order = {k: i for i, k in enumerate(dict.fromkeys(["England and Wales", "Scotland", "Northern Ireland", *label.values(), *ORDERS,
             "Married or civil partners", "Unmarried, same address", "Unmarried, different addresses", "Mother alone",
             "Born in the UK", "Born outside the UK", ""]))}
    keys = {k: i for i, k in enumerate(META["indicators"])}
    df = df.sort_values(["indicator", "group", "year"], key=lambda s: s.map(keys if s.name == "indicator" else order)
                        if s.name != "year" else s, kind="stable")
    print(df.groupby(["indicator", "group"], sort=False)["year"].agg(["min", "max", "count"]))
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "GBR.csv", index=False)
    (OUT / "GBR.yaml").write_text(yaml.safe_dump(META, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")


REG = f"[Births in England and Wales: birth registrations]({BIRTHS}/birthsinenglandandwalesbirthregistrations), 2025 edition"
META = {
    "office": "ONS, National Records of Scotland and NISRA",
    "indicators": {
        "tfr": {
            "tab": "Total fertility rate", "title": "Total fertility rate by country", "unit": "Births per woman",
            "decimals": 2, "zero": False,
            "note": f"England and Wales: ONS [birth summary tables]({BIRTHS}/birthsummarytables) with refreshed populations, "
                    f"table 1, 1980–2022, and [birth registrations]({BIRTHS}/birthsinenglandandwalesbirthregistrations), "
                    "table 1, 2023–2025, each as first published; the 2025 edition’s rates by age add up to 1.43 for 2023, not 1.44. Scotland: National Records of Scotland "
                    "[births time series](https://www.nrscotland.gov.uk/publications/vital-events-reference-tables-2024/), "
                    "table BT.08, 1991–2024. Northern Ireland: NISRA [Registrar General Annual Report 2025, births]"
                    "(https://www.nisra.gov.uk/publications/registrar-general-annual-report-2025-births), table 3.14, "
                    "1986–2025. No UK rate on the revised populations was found, so none is shown.",
        },
        "asfr": {
            "tab": "Birth rates by age", "title": "Births per 1,000 women by age, England and Wales",
            "unit": "Births per 1,000 women", "decimals": 1, "color": "age",
            "note": f"ONS {REG}, table 10, 1980–2025. England and Wales only. 15–19 includes births to girls under 15 and 40–44 those to women 45 and over, over women aged 40–44.",
        },
        "mab1": {
            "tab": "Age at first birth", "title": "Mean age at first birth, England and Wales", "unit": "Years",
            "decimals": 1, "zero": False,
            "note": f"ONS {REG}, table 11, 1980–2025. England and Wales only. Standardised for the age structure of "
                    "women. Birth order was recorded for married women only before mid-2012 and estimated for others, "
                    "so the method changes slightly from 2013.",
        },
        "births_order": {
            "tab": "TFR by birth order", "title": "Total fertility rate by birth order, England and Wales",
            "unit": "Births per woman", "decimals": 2, "color": "order",
            "note": f"ONS birth rates by age ({REG}, table 10) times each order’s share of births at that age: "
                    f"[births by parents’ characteristics]({BIRTHS}/birthsbyparentscharacteristics), table 5, 2013–2022, "
                    "and birth registrations, table 7, 2023–2025. England and Wales only. Six age groups; births "
                    "with the number of previous children not stated are left out of the shares. The series starts in "
                    "2013, the first full year with birth order recorded for all mothers.",
        },
        "marriages": {
            "tab": "Marriages", "title": "Women marrying per 1,000 unmarried women by age, England and Wales",
            "unit": "Per 1,000 unmarried women", "decimals": 1, "color": "age",
            "note": f"ONS [Marriages in England and Wales]({MARRIAGES}), 2023 edition, table 5a, 1991–2023. England and "
                    "Wales only. Marriages to men, first and later, per 1,000 women never married, divorced or widowed, so "
                    "cohabiting women are in the denominator. Weddings were restricted in 2020 and 2021.",
        },
        "registration": {
            "tab": "Births by registration", "title": "Births by parents’ registration, England and Wales",
            "unit": "% of live births", "decimals": 1,
            "note": f"ONS {REG}, table 6, 1986–2025. England and Wales only. Shares computed from the table’s counts. "
                    "Unmarried parents registering jointly from the same address stand in for cohabiting couples.",
        },
        "mother_origin": {
            "tab": "Births by mother’s birthplace", "title": "Births by mother’s country of birth, England and Wales",
            "unit": "Thousand live births", "decimals": 1,
            "note": f"ONS [parents’ country of birth]({BIRTHS}/parentscountryofbirth), 2025 edition, table 1, "
                    "2008–2025. England and Wales only. Counts, not rates, so they also move with the number of women. "
                    "Births where the mother’s birthplace wasn’t stated are left out.",
        },
    },
}


if __name__ == "__main__":
    main()
