"""Living arrangements of young adults across Europe from Eurostat: the 2001, 2011 and 2021
censuses (family and household status) and EU-SILC (living with parents, ilc_lvps08).

API: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<code>
  cens_01nhtype  population by sex, single year of age and household status, 2001
  cens_11fs_r3   population by family status, 5-year age and sex, 2011
  cens_21fe_r2   population by family status, 5-year age and sex, 2021 (all education levels)
  cens_21he_r2   population by household status, 5-year age and sex, 2021 (all education levels)
  ilc_lvps08     share of young adults living with their parents, EU-SILC, annual

Mapping
  partner  person in a couple (2011, 2021 CPL: married, registered partnership or consensual union;
           2001: MAR + CSU)
  parents  child living with at least one parent (CH_PAR). Someone in a couple counts as a partner,
           whoever else is in the home, so CH_PAR has nobody with a partner in the home
  alone    person living alone (P1). The 2011 tables on the API have no person living alone, so for
           2011 it is one-person households by age and sex of the person, as the countries reported the
           same census to the UN: Demographic Yearbook, household characteristics, table 2
           https://unstats.un.org/unsd/demographic/products/dyb/dyb_Household/2.pdf
           Blank, with other, where the UN table has no 2011 count that can be read for certain
  other    all people less the three above: lone parents, people outside a family nucleus who do not
           live alone, and people not in a private household
Base: all usual residents, institutions included, less those whose family status is unknown (UNK).
Where the household status table has unknowns that family status does not, alone is taken over all
residents and the shortfall falls in other. Rows with 5% or more unknown are flagged. `other` is a
remainder, so the four always sum to 100; where it would be negative (Malta, men, 2011) alone and
other are blank. Slovakia 2001 is left out: 8% of men but 62% of women aged 25-49 are in a couple.

ilc_lvps08 is a different measure, in private households only. It also counts students supported by
their parents who live elsewhere (CSO Ireland:
https://www.cso.ie/en/releasesandpublications/in/silc/informationnote-youngadultsaged18to34yearslivingathomewiththeirparents).
"""

import json
import re
import urllib.request

import pandas as pd
import pypdf

from common.paths import data_dir, outputs_dir

DATA = data_dir("NSO") / "living_arrangements" / "eurostat"
OUT = outputs_dir("NSO") / "living_arrangements_eurostat_census.csv"
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
QUERIES = {
    "cens_01nhtype": "cens_01nhtype?lang=en",
    "cens_11fs_r3": "cens_11fs_r3?lang=en&geoLevel=country",
    "cens_21fe_r2": "cens_21fe_r2?lang=en&geoLevel=country&isced11=TOTAL",
    "cens_21he_r2": "cens_21he_r2?lang=en&geoLevel=country&isced11=TOTAL",
    "ilc_lvps08": "ilc_lvps08?lang=en",
}
UN_TABLE = "https://unstats.un.org/unsd/demographic/products/dyb/dyb_Household/2.pdf"
SEX = {"M": "Men", "F": "Women"}
BANDS = {"20-24": ["Y20-24"], "25-29": ["Y25-29"], "30-34": ["Y30-34"], "35-39": ["Y35-39"],
         "25-34": ["Y25-29", "Y30-34"]}
CATS = ["partner", "parents", "alone", "other"]
COLS = ["country", "sex", "age", "year"] + CATS + ["source", "flag"]
NAMES = {"Kosovo*": "Kosovo", "Germany (until 1990 former territory of the FRG)": "Germany"}
# Census years with fewer people in couples than the EU-LFS, which misses couples living with other
# adults and so is a floor (lfst_hhindws, men 25-49), or than the national survey (Spain, Italy)
FLAGS = {("Spain", 2021): "fewer couples than the labour force survey",
         ("Italy", 2011): "fewer couples than the labour force survey",
         ("Italy", 2021): "fewer couples than the labour force survey",
         ("Malta", 2021): "fewer couples than the labour force survey"}
UNKNOWN_FLAG = 5  # per cent of the age group with family status unknown


def fetch(code):
    f = DATA / f"{code}.json"
    if not f.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(API + QUERIES[code], timeout=300) as r:
            f.write_bytes(r.read())
    j = json.loads(f.read_text("utf-8"))
    dims = j["id"]
    cats = [sorted(j["dimension"][d]["category"]["index"], key=j["dimension"][d]["category"]["index"].get) for d in dims]
    pos = [int(k) for k in j["value"]]
    rows = []
    for p, v in zip(pos, j["value"].values()):
        r = {}
        for d, c in zip(reversed(dims), reversed(cats)):
            p, i = divmod(p, len(c))
            r[d] = c[i]
        rows.append({**r, "v": v, "status": (j.get("status") or {}).get(str(pos[len(rows)]), "")})
    d = pd.DataFrame(rows)
    d["country"] = d.geo.map(j["dimension"]["geo"]["category"]["label"]).replace(NAMES)
    return d[d.geo.str.fullmatch(r"[A-Z]{2}") & (d.geo != "EA") & (d.geo != "EU")]


def wide(code):
    d = fetch(code)
    return d[d.sex.isin(SEX)].pivot_table(index=["country", "sex", "age"], columns="hhstatus", values="v", aggfunc="sum")


def one_person(tokens):
    """The one-person count in a row of the UN table, or None if the row can't be read for certain.

    The PDF text runs the 11 columns together with spaces between thousands, so try every way of
    grouping the digits and keep those where the columns add up: total = one-person + nuclear +
    non-nuclear + unknown, and nuclear = its three parts, give or take rounding. Romania gives the
    parts of non-nuclear without their total."""
    found = set()

    def split(i, cols):
        if len(cols) == 7:
            if abs(cols[2] - sum(cols[3:6])) > 2:
                return
        if len(cols) == 11:
            rest = sum(cols[7:10]) if cols[6] is None else cols[6]
            if i == len(tokens) and abs(cols[0] - cols[1] - cols[2] - rest - (cols[10] or 0)) <= 2:
                found.add(cols[1])
            return
        if i >= len(tokens):
            return
        if not tokens[i].isdigit():  # "-" is none, "..." is not available
            split(i + 1, cols + [None if len(cols) == 6 and tokens[i] == "..." else 0])
            return
        if len(tokens[i]) > 3:
            return
        n, j = tokens[i], i + 1
        split(j, cols + [int(n)])
        while j < len(tokens) and n[0] != "0" and re.fullmatch(r"\d{3}", tokens[j]):
            n, j = n + tokens[j], j + 1
            split(j, cols + [int(n)])

    split(0, [])
    return found.pop() if len(found) == 1 else None


def un_alone():
    """People living alone at the 2010-2012 census, by country, sex and age, from the UN table."""
    pdf = DATA.parent / "un" / "dyb_household_table2.pdf"
    if not pdf.exists():
        pdf.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(UN_TABLE, pdf)
    rows, country, sex, year, prev = [], None, None, None, ""
    for page in pypdf.PdfReader(pdf).pages:
        for line in page.extract_text().splitlines():
            if m := re.search(r"reference member: (Both sexes|Male|Female)", line):
                sex = m[1]
            if m := re.match(r"\s*\d{1,2} [IVX]+ (\d{4})", line):
                country, year = re.split(r" - |\d", prev)[0].strip(" -"), int(m[1])
            if m := re.match(r"\s*(\d+) - (\d+) ?\.{3,}\s*(.*)", line):
                rows.append((country, year, sex, f"Y{m[1]}-{m[2]}", one_person(m[3].split())))
            if line.strip():
                prev = line.strip()
    d = pd.DataFrame(rows, columns=["country", "year", "sex", "age", "alone"]).dropna()
    d = d[d.year.between(2010, 2012) & d.sex.isin(["Male", "Female"])]
    d["sex"] = d.sex.map({"Male": "M", "Female": "F"})
    return d.drop_duplicates(["country", "sex", "age"], keep=False).set_index(["country", "sex", "age"]).alone.astype(float)


def shares(w, year, source):
    """w: counts by country, sex, age with columns partner, parents, alone (or NaN), unknown, total."""
    out = []
    for band, ages in BANDS.items():
        g = w[w.index.get_level_values("age").isin(ages)]
        n = g.groupby(["country", "sex"]).size()
        s = g.groupby(["country", "sex"]).sum(min_count=len(ages))
        s = s[n == len(ages)]
        base = s.total - s.unknown.fillna(0)
        r = pd.DataFrame({k: 100 * s[k] / base for k in ("partner", "parents", "alone")})
        r["other"] = 100 - r.partner - r.parents - r.alone
        u = 100 * s.unknown.fillna(0) / s.total
        r["flag"] = [f"family status unknown for {x:.0f}%, left out of the base" if x >= UNKNOWN_FLAG else "" for x in u]
        r.loc[r.other < 0, ["alone", "other"]] = float("nan")
        out.append(r.reset_index().assign(age=band, year=year, source=source))
    d = pd.concat(out)
    return d.assign(sex=d.sex.map(SEX)).dropna(subset=["partner", "parents"], how="all")


def census():
    w = wide("cens_01nhtype")
    w["CH_PAR"] = w.CH_PAR.where(w.CH_PAR > 0)  # Denmark and Lithuania have zeros: not reported
    five = lambda x: pd.DataFrame({"partner": x.MAR.fillna(0) + x.CSU.fillna(0), "parents": x.CH_PAR, "alone": x.P1,
                                   "unknown": x.UNK, "total": x.TOTAL}).where(x.MAR.notna())
    a = shares(five(w), 2001, "Eurostat census cens_01nhtype")
    w = wide("cens_11fs_r3")
    b = shares(pd.DataFrame({"partner": w.CPL, "parents": w.CH_PAR, "alone": un_alone().reindex(w.index), "unknown": w.UNK,
                             "total": w.TOTAL}), 2011, "Eurostat census cens_11fs_r3")
    b.loc[b.alone.notna(), "source"] += "; alone from UN Demographic Yearbook household table 2"
    f, h = wide("cens_21fe_r2"), wide("cens_21he_r2")
    c = shares(pd.DataFrame({"partner": f.CPL, "parents": f.CH_PAR, "alone": h.P1.reindex(f.index), "unknown": f.UNK,
                             "total": f.TOTAL}), 2021, "Eurostat census cens_21fe_r2, cens_21he_r2")
    d = pd.concat([a[a.country != "Slovakia"], b, c])
    for (country, year), text in FLAGS.items():
        hit = (d.country == country) & (d.year == year)
        d.loc[hit, "flag"] = [f"{x}; {text}".strip("; ") for x in d[hit].flag]
    return d


def silc():
    d = fetch("ilc_lvps08")
    ages = {"Y18-24": "18-24", "Y20-24": "20-24", "Y25-29": "25-29", "Y25-34": "25-34"}
    d = d[d.sex.isin(SEX) & d.age.isin(ages)].copy()
    d["flag"] = [{"b": "break in series (Eurostat)"}.get(x[:1] if x[:1] == "b" else "", "") for x in d.status]
    return d.assign(sex=d.sex.map(SEX), age=d.age.map(ages), year=d.time.astype(int), parents=d.v,
                    source="EU-SILC ilc_lvps08").reindex(columns=COLS)


def load():
    d = pd.concat([census(), silc()], ignore_index=True)[COLS]
    d[CATS] = d[CATS].astype(float).round(2)
    return d.sort_values(["source", "country", "sex", "age", "year"], ignore_index=True)


if __name__ == "__main__":
    d = load()
    d.to_csv(OUT, index=False, encoding="utf-8")
    print(d.groupby("source").agg(rows=("year", "size"), countries=("country", "nunique"), last=("year", "max")))
