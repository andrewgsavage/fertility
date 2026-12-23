"""China: TFR and births per woman by 5-year age group and birth order, and % of women married by age.

Births per woman by single year of age (15-49) and order (1, 2, 3+), National Bureau of Statistics of China,
files in data/NSO/chn/ (each covers the year to 31 October):
- Census long form, 2000 (table 6-6), 2010 and 2020 (table 6-3).
- China Statistical Yearbook: annual sample survey on population changes 2003-2004, 2006-2009, 2011-2013;
  1% survey 2005. The 2014 and 2015 tables are published as images and transcribed in
  research/data/nbs_china_fertility_age_order_2014_2015.csv.
A 5-year rate is the mean of its single-year rates, so five times their sum is the TFR.

Married women by 5-year age group: census table 5-3 (2010 and 2020), all education levels.

Outputs (analysis/NSO/outputs): asfr_chn.csv, tfr_chn.csv, married_chn.csv. Used by
analysis/eurostat/scripts/change_matrix.py.
"""

import re

import pandas as pd
from bs4 import BeautifulSoup

from common.paths import REPO, data_dir, outputs_dir

D = data_dir("NSO") / "chn"
ORDERS = ("total", "1", "2", "3+")
# Columns after the age: women, then births and rates (per 1,000) by order. The yearbooks put the four birth
# counts before the four rates; the 2010 and 2020 censuses pair them.
YEARBOOK, PAIRED = (5, 6, 7, 8), (2, 4, 6, 8)
FILES = {2000: ("c2000_l0606.htm", None), 2003: ("yb2004_fert.htm", YEARBOOK), 2004: ("yb2005_fert_e.htm", YEARBOOK),
         2005: ("yb2006_fert_e.htm", YEARBOOK), 2006: ("yb2007_fert_e.htm", YEARBOOK), 2007: ("yb2008_fert_e.htm", YEARBOOK),
         2008: ("yb2009_fert_e.htm", YEARBOOK), 2009: ("yb2010_fert_e.htm", YEARBOOK), 2010: ("c2010_B0603a.htm", PAIRED),
         2011: ("yb2012_fert_e.htm", YEARBOOK), 2012: ("yb2013_fert.xls", YEARBOOK), 2013: ("yb2014_fert.xls", YEARBOOK),
         2020: ("c2020_B0603.xls", PAIRED)}
CENSUS = (2000, 2010, 2020)
# Published TFRs the sums must match.
CHECK = {2000: 1.22, 2005: 1.34, 2010: 1.18, 2015: 1.05, 2020: 1.30}


def table(name):
    """A table's rows as lists of text."""
    path = D / name
    if path.suffix == ".xls":
        return pd.read_excel(path, header=None, dtype=str).fillna("").values.tolist()
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("gb18030", "replace")
    # A blank cell can span several columns.
    return [[t for c in r.find_all(["td", "th"]) for t in [c.get_text(strip=True)] + [""] * (int(c.get("colspan") or 1) - 1)]
            for r in BeautifulSoup(text, "html.parser").find_all("tr")]


def number(text):
    text = re.sub(r"[\s,\u3000]", "", str(text))
    return float(text) if re.fullmatch(r"-?\d*\.?\d+", text) else None


def single_ages(year):
    """DataFrame(age, total, 1, 2, 3+): births per 1,000 women, checked against births over women."""
    name, cols = FILES[year]
    rows = {}
    for r in table(name):
        cells = [str(c).strip() for c in r]
        while cells and not cells[0]:
            cells = cells[1:]
        m = re.fullmatch(r"(\d\d)(?:\.0)?\s*岁?", cells[0]) if cells else None
        if m and 15 <= int(m[1]) <= 49 and int(m[1]) not in rows:
            rows[int(m[1])] = [number(c) or 0.0 for c in cells[1:]] + [0.0] * 9
    assert len(rows) == 35, (year, name, len(rows))
    out = []
    for age, v in sorted(rows.items()):
        use = cols or (YEARBOOK if abs(v[5] - 1000 * v[1] / v[0]) < 0.1 else PAIRED)
        births = (1, 2, 3, 4) if use == YEARBOOK else (1, 3, 5, 7)
        for b, c in zip(births, use):
            assert abs(1000 * v[b] / v[0] - v[c]) <= 500 / v[0] + 0.011, (year, age, v)
        out.append([age, *(v[c] for c in use)])
    return pd.DataFrame(out, columns=["age", *ORDERS])


def fertility():
    frames = [single_ages(y).assign(year=y) for y in FILES]
    t = pd.read_csv(REPO / "research" / "data" / "nbs_china_fertility_age_order_2014_2015.csv").fillna(0)
    frames.append(t.rename(columns={"rate": "total", "rate_1": "1", "rate_2": "2", "rate_3plus": "3+"})[["year", "age", *ORDERS]])
    d = pd.concat(frames).melt(["year", "age"], list(ORDERS), "order", "asfr")
    d["group"] = d.age.map(lambda a: f"{a // 5 * 5}-{a // 5 * 5 + 4}")
    d = d.groupby(["year", "group", "order"], as_index=False).asfr.mean()
    return d.assign(asfr=d.asfr / 1000, iso="CHN")[["iso", "year", "group", "order", "asfr"]]


def married():
    """Women by 5-year age group and census year: total and currently married."""
    rows = []
    for year, name in ((2010, "c2010_B0503a.htm"), (2020, "c2020_B0503.xls")):
        seen = set()
        for r in table(name):
            m = re.fullmatch(r"(20|25|30|35)-\d\d岁", re.sub(r"\s", "", str(r[0]))) if r else None
            if not m or m[1] in seen:  # the first block is all education levels
                continue
            seen.add(m[1])
            v = [int(number(c) or 0) for c in r[1:16]]
            # total, never married, married, divorced, widowed; each both sexes, men, women
            assert v[2] == v[5] + v[8] + v[11] + v[14], (year, m[1], v)
            rows.append(("CHN", year, f"{m[1]}-{int(m[1]) + 4}", v[8], v[2]))
        assert len(seen) == 4, (year, seen)
    return pd.DataFrame(rows, columns=["iso", "year", "group", "married", "women"])


def main():
    out = outputs_dir("NSO")
    a = fertility()
    tfr = a.groupby(["year", "order"]).asfr.sum().mul(5).unstack()[list(ORDERS)]
    for y, v in CHECK.items():
        assert abs(tfr.total[y] - v) < 0.011, (y, tfr.total[y], v)
    source = {y: "census" if y in CENSUS else "1% survey" if y in (2005, 2015) else "annual survey" for y in tfr.index}
    a.round(6).to_csv(out / "asfr_chn.csv", index=False)
    pd.DataFrame({"iso": "CHN", "year": tfr.index, "TFR": tfr.total.round(4).values,
                  "source": [source[y] for y in tfr.index]}).to_csv(out / "tfr_chn.csv", index=False)
    m = married()
    m.to_csv(out / "married_chn.csv", index=False)
    print(tfr.round(3).to_string())
    print(m.assign(share=(100 * m.married / m.women).round(1)).to_string())


if __name__ == "__main__":
    main()
