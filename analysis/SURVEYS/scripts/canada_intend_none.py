"""Canada: childless women and men who don't intend to have a child, by five-year age, 2001-2017.

2011, 2017 and men in 2006 are calculated from the General Social Survey (Family) public-use files, cycles 25, 31 and 20.
Women in 2001 and 2006 are published (Laplante and Blouin 2026, table A-1). Men in 2001 are left out, because that round asked
only how many children were intended and the published shares for women couldn't be reproduced from it.

In 2017 people were first asked about the next three years, and only those who didn't answer yes were asked about
"sometime". Table A-1 leaves out those who said yes to the first question, which raises its 2017 shares (48.1% instead of
22.8% at 30-34). Here they count as intending a child. Pregnant women weren't asked in 2011, so are left out in both years.
The script checks that it reproduces table A-1 in 2006 and 2011, and in 2017 when it makes the same omission.

Inputs: data_dir("statcan")/gss2006/x (C20PUMFM.DAT, its SPSS cards), gss2011/x (C25PUMF.DAT, SPSS_E.SPS) and gss2017/x (GSS31PUMF_en.dta), from the zips at
https://www150.statcan.gc.ca/n1/pub/45-25-0001/index-eng.htm (download in a browser).
Output: research/data/survey_canada_intend_none.csv
"""

import re

import pandas as pd

from common.paths import REPO, data_dir

PAPER = "https://www.demographic-research.org/volumes/vol55/12/55-12.pdf"
FILES = "https://www150.statcan.gc.ca/n1/pub/45-25-0001/index-eng.htm"
PUBLISHED = {2001: [8.8, 11.8, 20.4], 2006: [7.5, 8.2, 18.0], 2011: [6.2, 14.8, 19.8, 37.1], 2017: [14.2, 19.0, 48.1, 62.3]}
AGES = [20, 25, 30, 35]


def load_fixed(year, data, layout, children):
    src = data_dir("statcan") / f"gss{year}" / "x"
    pos = {}
    for line in open(src / layout, encoding="latin-1"):
        m = re.match(r"^\s*/?\s*(\w+)\s+(\d+)\s*-\s*(\d+)", line)
        if m:
            pos.setdefault(m[1], (int(m[2]) - 1, int(m[3])))
    boot = [c for c in pos if c.startswith("WTBS")]
    cols = ["WGHT_PER", "AGEC", "SEX", children, "FI_Q110", *boot]
    d = pd.read_fwf(src / data, colspecs=[pos[c] for c in cols], names=cols, header=None, encoding="latin-1")
    d = d.apply(pd.to_numeric, errors="coerce")
    d = d[(d[children] == 0) & d.FI_Q110.isin([1, 2, 9])]
    # each bootstrap weight is the mean of 25 samples
    return d.assign(low=d.AGEC // 5 * 5, no=d.FI_Q110 == 2, asked=True), boot, 25


def load_2017():
    f = data_dir("statcan") / "gss2017" / "x" / "GSS31PUMF_en.dta"
    with pd.read_stata(f, iterator=True) as r:
        boot = [c for c in r.variable_labels() if c.startswith("WTBS")]
    d = pd.read_stata(f, columns=["WGHT_PER", "AGEGR5", "SEX", "TOTCHDC", "FI_105", "FI_110", *boot], convert_categoricals=False)
    soon = d.FI_105.isin([1, 2])
    d = d[(d.TOTCHDC == 0) & (soon | d.FI_110.isin([1, 2, 3, 4, 5, 7]))]
    return d.assign(low=(d.AGEGR5 + 2) * 5, no=d.FI_110.isin([3, 4]), asked=~d.FI_105.isin([1, 2])), boot, 1


def share(d, boot, samples):
    """Weighted % not intending a child, and its bootstrap standard error."""
    w = d[["WGHT_PER", *boot]]
    p = 100 * w[d.no].sum() / w.sum()
    return p.iloc[0], (samples * ((p.iloc[1:] - p.iloc[0]) ** 2).mean()) ** 0.5


def row(year, sex, low, high, value, se, n, url, where):
    return dict(survey="GSS Family", country="CAN", year=year, sex=sex, age_low=low, age_high=high,
                measure="does not intend to have a child", denominator="childless women" if sex == "female" else "childless men",
                value=round(value, 1), unit="percent", se=se, n=n, weighted="yes", source_url=url, locator=where)


def main():
    rows = [row(y, "female", lo, lo + 4, v, None, None, PAPER, "Table A-1 (p. 411)")
            for y in (2001, 2006) for lo, v in zip(AGES, PUBLISHED[y])]
    loads = {2006: ("C20PUMFM.DAT", "C20Pumfm_SPSS_CARDS_E.sps", "TOTALCHDC"), 2011: ("C25PUMF.DAT", "SPSS_E.SPS", "TOTALCHDC")}
    for year in (2006, 2011, 2017):
        d, boot, samples = load_fixed(year, *loads[year]) if year in loads else load_2017()
        for sex, code in (("female", 2), ("male", 1)):
            for i, lo in enumerate(AGES[:3] if year == 2006 else AGES):
                g = d[(d.SEX == code) & (d.low == lo)]
                if sex == "female":  # the paper's base
                    p = share(g[g.asked], boot, samples)[0]
                    assert abs(p - PUBLISHED[year][i]) < 1.1, (year, lo, p)
                    if year == 2006:
                        continue  # published
                p, se = share(g, boot, samples)
                rows.append(row(year, sex, lo, lo + 4, p, round(se, 2), len(g), FILES, "microdata, " + ("FI_Q105 and FI_Q110" if year == 2017 else "FI_Q110")))
        for sex, code in (("women", 2), ("men", 1)):
            for lo in (20, 30):
                g = d[(d.SEX == code) & d.low.isin([lo, lo + 5])]
                print(year, sex, f"{lo}-{lo + 9}", "%.1f, se %.1f" % share(g, boot, samples), "n", len(g))
    t = pd.DataFrame(rows).astype({"n": "Int64"})
    print(t[["year", "sex", "age_low", "value", "se", "n"]].to_string())
    t.to_csv(REPO / "research" / "data" / "survey_canada_intend_none.csv", index=False, encoding="utf-8", lineterminator="\n")


if __name__ == "__main__":
    main()
