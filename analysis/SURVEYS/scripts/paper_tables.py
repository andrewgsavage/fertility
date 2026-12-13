"""French (ACSF/CSF, Bajos et al. 2026) and Korean (KYRBS) tables by age and survey year, from Europe PMC full texts.

France: tables 1, 3 and 4 of 10.1111/psrh.70078 (PMC13727500), after its correction of 17 October 2026.
Korea: table 1 of 10.4178/epih.e2020008 (PMC7285420). The printed n for boys 12-13 in 2006-07, 197,274, is ten
times the neighbouring periods' and is left blank.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/paper_tables.py
"""

import csv
import re
import xml.etree.ElementTree as ET

from common.paths import REPO, data_dir

SRC = data_dir("SURVEYS") / "papers-epmc"
OUT = REPO / "research" / "data"
HEAD = "survey country year sex age_low age_high measure denominator value unit n weighted source_url locator".split()
WAVES = ["1992", "2006", "2023"]
ANYONE, PARTNERED = "all respondents", "had sex in the past 12 months and in a couple or with a main partner"
EVER = "ever had a sexual partner"
FRANCE = {
    1: [("mean_lifetime_partners", EVER, "partners")],
    3: [("had_sex_past_12_months", ANYONE, "percent"), ("more_than_one_partner_past_12_months", EVER, "percent")],
    4: [("mean_times_sex_past_4_weeks", PARTNERED, "times")],
}


def rows(pmc, number):
    root = ET.parse(SRC / f"{pmc}.xml").getroot()
    for w in root.iter("table-wrap"):
        if re.fullmatch(rf"table {number}\.?", w.findtext("label").strip(), re.I):
            return [["".join(c.itertext()).strip() for c in tr] for tr in w.iter("tr")]
    raise KeyError((pmc, number))


def write(name, head, out):
    with (OUT / name).open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(head)
        w.writerows(out)
    print(name, len(out))


def france():
    out = []
    for t, measures in FRANCE.items():
        body = [r for r in rows("PMC13727500", t) if re.fullmatch(r"\d\d–\d\d", r[0])]
        assert len(body) == 6
        for age, *cells in body:
            lo, hi = age.split("–")
            cols = [(s, y, m) for s in ("women", "men") for y in WAVES for m in measures]
            for (s, y, (m, den, unit)), c in zip(cols, cells, strict=True):
                v, a, b = re.fullmatch(r"([\d.]+) \(([\d.]+)–([\d.]+)\)", c).groups()
                assert float(a) - 0.5 <= float(v) <= float(b) + 0.5, (t, age, c)
                out.append(["CSF (ACSF 1992, CSF 2006, CSF 2023)", "FRA", y, s, lo, hi, m, den, v, unit, "", "yes",
                            "https://doi.org/10.1111/psrh.70078", f"table {t}", a, b, "95% CI"])
    write("survey_csf_bajos2026_by_age.csv", HEAD + ["ci_low", "ci_high", "interval"], out)


def korea():
    out, sex = [], None
    periods = ["2006-07", "2008-09", "2010-11", "2012-13", "2014-15", "2016-17"]
    for r in rows("PMC7285420", 1)[3:]:
        if r[0] in ("Boys", "Girls"):
            sex, r = r[0].lower(), r[1:]
        lo, hi = re.fullmatch(r"(\d\d)-(\d\d)", r[0]).groups()
        for y, c, se in zip(periods, r[1::2], r[2::2], strict=True):
            n, v = re.fullmatch(r"([\d,]+) \(([\d.]+)\)", c).groups()
            n = n.replace(",", "")
            out.append(["KYRBS (Korea Youth Risk Behavior Web-based Survey)", "KOR", y, sex, lo, hi, "ever_had_sex",
                        "students who responded; age 17 includes 18", v, "percent", "" if int(n) > 100000 else n, "not stated",
                        "https://doi.org/10.4178/epih.e2020008", "table 1; se is a proportion", se])
    write("survey_kyrbs_ever_had_sex.csv", HEAD + ["se"], out)


if __name__ == "__main__":
    france()
    korea()
