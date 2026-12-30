"""Living arrangements of young adults: Denmark, Sweden, Norway, Iceland, Estonia, Latvia, Lithuania.

Categories (% of all men or women in the age group, exclusive): partner = married or cohabiting
partner in the home; parents = child of a parent in the home, no partner in the home; alone =
one-person household; other = lone parent, other household member, institution, homeless,
unclassified. A category a source does not show is blank.

Sources
  Denmark    Statistics Denmark FAM100N (persons by family type) over BEFOLK1 (population), both
             already in data/NSO, 1986-2026, single ages. Partner only.
  Sweden     SCB HushallT07 (2011-2024) and HushallT07CKM (2025), 31 December, single ages
             https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101/BE0101S/HushallT07
             partner = consensual union + marriage; parents = children; alone = living alone;
             other = lone parents, other persons, no information
  Norway     SSB 06090 (partner, 18-29 and 30-44) and 06071 (alone, 16-29), registers, 1 January
             2005-2026, base persons in private households; SSB 06831 (partner, survey, 5-year ages,
             1977-2022, whole percents); SSB 09690 (census 2011, 20-29,
             living alone, added to the Eurostat 2011 rows)
             https://data.ssb.no/api/v0/en/table/06090
  Iceland    Statistics Iceland MAN07209 (population by marital status incl. consensual union,
             1998-2026, single ages), partner only; people of unknown status
             (up to a fifth of men aged 25-34) stay in the base, which matches the 2011 and 2021 censuses;
             LIF03410 (with parents, EU-SILC)
             https://px.hagstofa.is/pxen/api/v1/en/Ibuar/fjolsk/Fjolskyldan/MAN07209.px
  Estonia    Statistics Estonia RL0704 (census 2011) and RL21703 (census 2021, 18-24 and 25-34)
             https://andmed.stat.ee/api/v1/en/stat/rahvaloendus/rel2011/leibkonnad/RL0704.PX
  Lithuania  Statistics Lithuania S3R770 (census 2001, 2011, 2021, private households): persons
             living alone in 2011, added to the Eurostat 2011 rows
             https://osp-rs.stat.gov.lt/rest_xml/data/S3R770_GBS020300
  Latvia     CSB MVS050 (one-person households by age and sex, 2020-2026), base persons in private
             households https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/MV/MVS/MVS050
  All        Eurostat censuses: cens_01nhtype (2001, single ages), cens_11fs_r3 (2011, no "alone"),
             cens_21fe_r2 + cens_21he_r2 (2021), 5-year ages
             https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/

The same country, age and year can appear under more than one `source`. Output:
analysis/NSO/outputs/living_arrangements_nordic_baltic.csv
"""

import itertools
import json
import re

import pandas as pd
import requests

from common.paths import data_dir, outputs_dir

DATA = data_dir("NSO")
RAW = DATA / "living_arrangements"
OUT = outputs_dir("NSO") / "living_arrangements_nordic_baltic.csv"
CATS = ["partner", "parents", "alone", "other"]
COLS = ["country", "sex", "age", "year"] + CATS + ["source", "flag"]
BANDS = {"18-24": (18, 24), "20-24": (20, 24), "25-29": (25, 29), "30-34": (30, 34), "35-39": (35, 39),
         "20-29": (20, 29), "25-34": (25, 34)}
EU = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
GEO = {"DK": "Denmark", "SE": "Sweden", "NO": "Norway", "IS": "Iceland", "EE": "Estonia",
       "LV": "Latvia", "LT": "Lithuania"}
ISO = {"DK": "dnk", "SE": "swe", "NO": "nor", "IS": "isl", "EE": "est", "LV": "lva", "LT": "ltu"}
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(path, url, query=None):
    """Download once: GET, or POST of a PxWeb query {variable: values or "*"}."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        if query is None:
            r = requests.get(url, headers=UA, timeout=300)
        else:
            sel = [{"code": k, "selection": {"filter": "all" if v == "*" else "item",
                                             "values": ["*"] if v == "*" else v}} for k, v in query.items()]
            r = requests.post(url, json={"query": sel, "response": {"format": "json-stat2"}}, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def jsonstat(path):
    j = json.loads(path.read_text("utf-8-sig"))
    cats = []
    for k in j["id"]:
        ix = j["dimension"][k]["category"]["index"]
        cats.append(sorted(ix, key=ix.get) if isinstance(ix, dict) else ix)
    v = j["value"]
    v = v if isinstance(v, dict) else {str(i): x for i, x in enumerate(v)}
    rows = [(*c, v.get(str(i))) for i, c in enumerate(itertools.product(*cats))]
    return pd.DataFrame(rows, columns=j["id"] + ["n"])


def shares(d, source, country):
    """Counts with a `total` column -> shares."""
    d = d.copy()
    for k in CATS:
        d[k] = 100 * d[k] / d.total if k in d else float("nan")
    return d.assign(source=source, country=country, flag=d.flag if "flag" in d else "")[COLS]


def bands(d, single=True):
    """Counts by single age (int) -> single ages 18-39 plus the bands that are complete."""
    val = [c for c in d.columns if c not in ("sex", "age", "year")]
    out = [d[d.age.between(18, 39)].assign(age=lambda x: x.age.astype(str))] if single else []
    for name, (lo, hi) in BANDS.items():
        g = d[d.age.between(lo, hi)]
        out.append(g.groupby(["sex", "year"])[val].sum(min_count=hi - lo + 1).reset_index().assign(age=name))
    return pd.concat(out, ignore_index=True)


def add_wide_bands(d):
    """5-year counts -> also 20-29 and 25-34."""
    val = [c for c in d.columns if c not in ("sex", "age", "year")]
    out = [d]
    for name, parts in {"20-29": ["20-24", "25-29"], "25-34": ["25-29", "30-34"]}.items():
        out.append(d[d.age.isin(parts)].groupby(["sex", "year"])[val].sum(min_count=2).reset_index().assign(age=name))
    return pd.concat(out, ignore_index=True)


def denmark():
    f = pd.read_csv(DATA / "dk_fam100n.csv", sep=";", encoding="utf-8-sig")
    p = pd.read_csv(DATA / "dk_befolk1.csv", sep=";", encoding="utf-8-sig")
    for x in (f, p):
        x["age"] = pd.to_numeric(x.ALDER.str.extract(r"^(\d+) years?$")[0])
    f = f[~f.FAMTYP.str.startswith("Single") & f.age.between(18, 39)]
    c = f.groupby(["KØN", "age", "TID"]).INDHOLD.sum().rename("partner").reset_index()
    d = c.merge(p[["KØN", "age", "TID", "INDHOLD"]].rename(columns={"INDHOLD": "total"}), on=["KØN", "age", "TID"])
    d = d.rename(columns={"KØN": "sex", "TID": "year"})
    return shares(bands(d[["sex", "age", "year", "partner", "total"]]), "Statistics Denmark FAM100N", "Denmark")


def sweden():
    base = "https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101/BE0101S/"
    pos = ["BBarn", "Bensf", "Bensm", "Bsamm", "Bgift", "Bbild", "Bovri"]
    q = {"Hushallsstallning": pos, "Kon": ["1", "2"], "Alder": [str(a) for a in range(18, 40)],
         "ContentsCode": "*", "Tid": "*"}
    a = jsonstat(fetch(RAW / "swe/hushallt07.json", base + "HushallT07", q))
    b = jsonstat(fetch(RAW / "swe/hushallt07ckm.json", base + "HushallT07CKM", {"Hushallstyp": ["E90"], **q}))
    d = pd.concat([a, b[a.columns]], ignore_index=True)
    w = d.pivot_table(index=["Kon", "Alder", "Tid"], columns="Hushallsstallning", values="n", aggfunc="sum").reset_index()
    out = pd.DataFrame({"sex": w.Kon.map({"1": "Men", "2": "Women"}), "age": w.Alder.astype(int),
                        "year": w.Tid.astype(int), "partner": w.Bsamm + w.Bgift, "parents": w.BBarn,
                        "alone": w.Bensm, "other": w.Bensf + w.Bbild + w.Bovri})
    out["total"] = out[CATS].sum(axis=1)
    s = shares(bands(out), "SCB HushallT07", "Sweden")
    s.loc[s.year == 2025, "flag"] = "2025 counts perturbed for disclosure control"
    return s


def norway():
    api = "https://data.ssb.no/api/v0/en/table/"
    sexes = {"1": "Men", "2": "Women"}
    a = jsonstat(fetch(RAW / "nor/06090.json", api + "06090",
                       {"Kjonn": ["1", "2"], "Samlivsform": "*", "Alder": ["18-29", "30-44"], "ContentsCode": "*", "Tid": "*"}))
    w = a.pivot_table(index=["Kjonn", "Alder", "Tid"], columns="Samlivsform", values="n").reset_index()
    w = w.assign(partner=w["01"] + w["02"], total=w["01"] + w["02"] + w["03"])
    b = jsonstat(fetch(RAW / "nor/06071.json", api + "06071",
                       {"Kjonn": ["1", "2"], "Alder": ["16-29"], "HusholdType": "*", "ContentsCode": "*", "Tid": "*"}))
    v = b.pivot_table(index=["Kjonn", "Alder", "Tid"], columns="HusholdType", values="n").reset_index()
    v = v.assign(alone=v["001"], total=v.drop(columns=["Kjonn", "Alder", "Tid"]).sum(axis=1))
    c = jsonstat(fetch(RAW / "nor/06831.json", api + "06831",
                       {"Samboere": ["16", "17"], "Kjonn": ["1", "2"],
                        "Alder": ["20-24", "25-29", "30-34", "35-39"], "ContentsCode": "*", "Tid": "*"}))
    c = c.groupby(["Kjonn", "Alder", "Tid"]).n.sum(min_count=2).dropna().rename("partner").reset_index().assign(total=100)
    out = []
    for x, src in [(w, "SSB 06090"), (v, "SSB 06071"), (c, "SSB 06831 (survey)")]:
        x = x.rename(columns={"Alder": "age", "Tid": "year"}).assign(sex=x.Kjonn.map(sexes))
        out.append(shares(x.astype({"year": int}), src, "Norway"))
    s = pd.concat(out, ignore_index=True)
    s.loc[s.source.isin(["SSB 06090", "SSB 06071"]) & (s.year == 2014), "flag"] = (
        "break in series: students moved to place of study, more cohabitors identified")
    return s


def norway_alone():
    """Persons aged 20-29 living alone, census 2011."""
    e = jsonstat(fetch(RAW / "nor/09690.json", "https://data.ssb.no/api/v0/en/table/09690",
                       {"Region": ["0"], "HusholdStatus": "*", "Kjonn": ["1", "2"], "Alder": ["20-29"],
                        "ContentsCode": "*", "Tid": "*"}))
    e = e[e.HusholdStatus == "1.1.1"]
    return dict(zip(e.Kjonn.map({"1": "Men", "2": "Women"}), e.n))


def iceland():
    api = "https://px.hagstofa.is/pxen/api/v1/en/"
    d = jsonstat(fetch(RAW / "isl/man07209.json", api + "Ibuar/fjolsk/Fjolskyldan/MAN07209.px",
                       {"Aldur": [str(a) for a in range(18, 40)], "Hjúskaparstétt": "*", "Ár": "*", "Kyn": ["1", "2"]}))
    w = d.pivot_table(index=["Kyn", "Aldur", "Ár"], columns="Hjúskaparstétt", values="n", aggfunc="sum").fillna(0).reset_index()
    out = pd.DataFrame({"sex": w.Kyn.map({"1": "Men", "2": "Women"}), "age": w.Aldur.astype(int), "year": w["Ár"].astype(int),
                        "partner": w["2"] + w["3"] + w["6"] + w["8"], "total": w["0"]})
    a = shares(bands(out), "Statistics Iceland MAN07209", "Iceland")
    a.loc[a.year == 2011, "flag"] = "break in series; unknown status falls from 11% to 8% of men 25-34"
    s = jsonstat(fetch(RAW / "isl/lif03410.json", api + "Samfelag/lifskjor/4_husnaedismal/0_stadaahusnaedismarkadi/LIF03410.px",
                       {"Ár": "*", "Aldur": "*", "Kyn": ["Karlar", "Konur"], "Bakgrunnur": ["Allir"], "Eining": ["Hlutfall"]}))
    s = s.dropna(subset=["n"])
    b = pd.DataFrame({"sex": s.Kyn.map({"Karlar": "Men", "Konur": "Women"}), "age": s.Aldur.str.replace("ara", ""),
                      "year": s["Ár"].astype(int), "parents": s.n, "total": 100})
    return pd.concat([a, shares(b, "Statistics Iceland LIF03410 (EU-SILC)", "Iceland")], ignore_index=True)


def estonia():
    api = "https://andmed.stat.ee/api/v1/en/stat/rahvaloendus/"
    d = jsonstat(fetch(RAW / "est/rl0704.json", api + "rel2011/leibkonnad/RL0704.PX",
                       {"Seaduslik perekonnaseis": ["TOTAL"], "Maakond": ["EE00"], "Isiku seisund leibkonnas": "*",
                        "Sugu": ["M", "F"], "Vanuserühm": ["Y20-24", "Y25-29", "Y30-34", "Y35-39"]}))
    d.columns = ["_a", "_b", "st", "sex", "age", "n"]
    w = d.pivot_table(index=["sex", "age"], columns="st", values="n").reset_index()
    a = pd.DataFrame({"sex": w.sex.map({"M": "Men", "F": "Women"}), "age": w.age.str[1:], "year": 2011,
                      "partner": w["01_02"] + w["03_04"], "parents": w["06_08"], "alone": w["09"],
                      "other": w["05"] + w["10_11"] + w["12"] + w["13"], "total": w["TOTAL"]})
    d = jsonstat(fetch(RAW / "est/rl21703.json", api + "rel2021/Leibkonnad-ja-perkonnad/RL21703.px",
                       {"Aasta": ["2021"], "Elukoht": ["1"], "Isiku seisund leibkonnas ja perekonnas": "*",
                        "Sugu": ["2", "3"], "Vanuserühm": ["5", "6"]}))
    d.columns = ["_a", "_b", "st", "sex", "age", "n"]
    w = d.pivot_table(index=["sex", "age"], columns="st", values="n").fillna(0).reset_index()
    b = pd.DataFrame({"sex": w.sex.map({"2": "Men", "3": "Women"}), "age": w.age.map({"5": "18-24", "6": "25-34"}),
                      "year": 2021, "partner": w["4"] + w["5"], "parents": w["7"] + w["8"], "alone": w["10"],
                      "other": w["6"] + w["11"] + w["12"] + w["13"] + w["14"], "total": w["1"]})
    b["flag"] = CENSUS_FLAGS["EE"]
    return pd.concat([shares(add_wide_bands(a), "Statistics Estonia RL0704 (census)", "Estonia"),
                      shares(b, "Statistics Estonia RL21703 (census)", "Estonia")], ignore_index=True)


def lithuania_alone():
    """Persons living alone, census 2011, 5-year ages."""
    p = fetch(RAW / "ltu/s3r770_2001_2011.xml", "https://osp-rs.stat.gov.lt/rest_xml/data/S3R770_GBS020300")
    out = {}
    for o in re.findall(r"<g:Obs>(.*?)</g:Obs>", p.read_text("utf-8"), re.S):
        k = dict(re.findall(r'id="(\w+)" value="([^"]*)"', o))
        if (k["SavivaldybesM1411"], k["LAIKOTARPIS"], k["GBS_seim_stat"]) == ("00", "2011", "1") and k["Lytis"] in "12":
            out[({"1": "Men", "2": "Women"}[k["Lytis"]], k["GBS_AMZIUS_010410"])] = float(re.search(r'ObsValue value="([^"]*)"', o)[1])
    return out


def latvia():
    d = jsonstat(fetch(RAW / "lva/mvs050.json", "https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/MV/MVS/MVS050",
                       {"AgeGroup": ["Y20-24", "Y25-29", "Y30-34", "Y35-39"], "HH_TYPE": ["ALL", "P1"],
                        "SEX": ["M", "F"], "ContentsCode": "*", "TIME": "*"}))
    w = d.pivot_table(index=["AgeGroup", "SEX", "TIME"], columns="HH_TYPE", values="n").reset_index()
    x = pd.DataFrame({"sex": w.SEX.map({"M": "Men", "F": "Women"}), "age": w.AgeGroup.str[1:], "year": w.TIME.astype(int),
                      "alone": w["P1"], "total": w["ALL"]})
    return shares(add_wide_bands(x), "CSB Latvia MVS050", "Latvia")


CENSUS_FLAGS = {
    "NO": "SSB household method changed in 2014 (students, cohabitors)",
    "EE": "register-based census: partners identified by an index, dwelling-based households",
    "LV": "register-based census: cohabitors identified only in part",
    "LT": "register-based census, dwelling-based households",
}


def censuses():
    geo = "&".join(f"geo={g}" for g in GEO)
    get = lambda c, extra="": jsonstat(fetch(RAW / f"eurostat/{c}_nordic_baltic.json", f"{EU}/{c}?lang=en{extra}&{geo}"))
    wide = lambda d, by=["geo", "sex", "age"]: d[d.sex.isin(["M", "F"])].pivot_table(
        index=by, columns="hhstatus", values="n").reset_index()
    sexes = {"M": "Men", "F": "Women"}
    lt_alone, out = lithuania_alone(), []

    w = wide(get("cens_01nhtype"))
    w = w[w.age.str.match(r"^Y\d+$") & w.P1.notna()]
    x = pd.DataFrame({"geo": w.geo, "sex": w.sex.map(sexes), "age": w.age.str[1:].astype(int), "year": 2001,
                      "partner": w.MAR + w.CSU.fillna(0), "parents": w.CH_PAR, "alone": w.P1, "total": w.TOTAL})
    x["other"] = x.total - x.partner - x.parents - x.alone
    x = x[x.age.between(18, 39)]
    # Lithuania reports no children living with parents; Denmark counts them only up to 24, and its
    # "living alone" is every single adult, flatsharers included (nobody is left over)
    x.loc[x.geo == "DK", ["alone", "other"]] = float("nan")
    x.loc[(x.geo == "LT") | ((x.geo == "DK") & (x.age > 24)), ["parents", "other"]] = float("nan")
    for g, y in x.groupby("geo"):
        out.append(shares(bands(y.drop(columns="geo")), "Eurostat cens_01nhtype (census)", GEO[g]))

    five = ["Y20-24", "Y25-29", "Y30-34", "Y35-39"]
    w = wide(get("cens_11fs_r3"))
    w = w[w.age.isin(five)]
    x = pd.DataFrame({"geo": w.geo, "sex": w.sex.map(sexes), "age": w.age.str[1:], "year": 2011, "partner": w.CPL,
                      "parents": w.CH_PAR, "total": w.TOTAL})
    x["alone"] = [lt_alone[(s, a)] if g == "LT" else float("nan") for g, s, a in zip(x.geo, x.sex, x.age)]
    x["other"] = x.total - x.partner - x.parents - x.alone
    for g, y in x[x.geo != "EE"].groupby("geo"):  # Estonia: RL0704 has all four categories
        src = "Eurostat cens_11fs_r3" + {"LT": " + Statistics Lithuania S3R770", "NO": " + SSB 09690"}.get(g, "") + " (census)"
        y = add_wide_bands(y.drop(columns="geo"))
        if g == "NO":  # national table has 20-29 only; same census, same total
            m = y.age == "20-29"
            y.loc[m, "alone"] = y[m].sex.map(norway_alone())
            y.loc[m, "other"] = y[m].total - y[m].partner - y[m].parents - y[m].alone
        out.append(shares(y, src, GEO[g]))

    f, h = wide(get("cens_21fe_r2", "&isced11=TOTAL")), wide(get("cens_21he_r2", "&isced11=TOTAL"))
    w = f[f.age.isin(five)].merge(h[["geo", "sex", "age", "P1"]], on=["geo", "sex", "age"])
    x = pd.DataFrame({"geo": w.geo, "sex": w.sex.map(sexes), "age": w.age.str[1:], "year": 2021, "partner": w.CPL,
                      "parents": w.CH_PAR, "alone": w.P1, "total": w.TOTAL})
    x["other"] = x.total - x.partner - x.parents - x.alone
    for g, y in x.groupby("geo"):
        s = shares(add_wide_bands(y.drop(columns="geo")), "Eurostat cens_21fe_r2 + cens_21he_r2 (census)", GEO[g])
        out.append(s.assign(flag=CENSUS_FLAGS.get(g, "")))
    return pd.concat(out, ignore_index=True)


def load():
    d = pd.concat([denmark(), sweden(), norway(), iceland(), estonia(), latvia(), censuses()], ignore_index=True)
    d = d.dropna(subset=CATS, how="all")
    return d.sort_values(["country", "source", "sex", "age", "year"]).reset_index(drop=True)[COLS]


if __name__ == "__main__":
    d = load()
    d[CATS] = d[CATS].round(2)
    d.to_csv(OUT, index=False)
    full = d.dropna(subset=CATS)
    print(len(d), "rows;", len(full), "with all four; max deviation from 100:", (full[CATS].sum(axis=1) - 100).abs().max())
    print("duplicate keys within a source:", d.duplicated(["country", "sex", "age", "year", "source"]).sum())
