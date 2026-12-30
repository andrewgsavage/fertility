"""Where young adults live (with a partner, with parents, alone, other) in the US, Canada, New Zealand,
Ireland, the UK, and England and Wales. The page's categories are defined in ../living_arrangements_nso.py.

US       American Community Survey 1-year PUMS person files, ages 18-39 by single year and band, 12 years 2008-2024
         https://www2.census.gov/programs-surveys/acs/data/pums/<year>/1-Year/csv_pus.zip
         (data/ACS/acs_pus_<year>.zip, or data/NSO/acs_pums/csv_pus_<year>.zip)
         partner = married with spouse present (MSP 1), householder's spouse or unmarried partner, or a
         householder living with one; parents = child of the householder, or a householder (or their sibling)
         with the householder's parent in the home, no partner; alone = one-person household; other = the rest,
         including group quarters (prisons, barracks, dormitories). Relationships are recorded to the
         householder only, so an unmarried couple living in someone else's home is counted under parents or other.
Canada   Statistics Canada 98-10-0137 (20-24, 25-29, 30-34) and 98-10-0134 (15-24, 25-34, 35-44), censuses
         2011, 2016, 2021, people in private households
         https://www150.statcan.gc.ca/n1/tbl/csv/98100137-eng.zip, https://www150.statcan.gc.ca/n1/tbl/csv/98100134-eng.zip
         partner = married spouses and common-law partners; parents = children in census families (no partner or
         child of their own in the home); alone = persons living alone; other = lone parents, with other
         relatives, with non-relatives only
NZ       Stats NZ, Aotearoa Data Explorer CEN23_FHH_036 (individual's role in family nucleus), censuses 2013,
         2018, 2023, people in households in occupied private dwellings. The API needs a key, so the counts in
         NZL_COUNTS were read from the table the public site displays:
         https://explore.data.stats.govt.nz/vis?df[ds]=ds-nsiws-disseminate&df[id]=CEN23_FHH_036&df[ag]=STATSNZ&df[vs]=1.0
         partner = parent and spouse/partner + spouse/partner only; parents = child in a family nucleus;
         alone = person living alone; other = sole parents + other people not in a family nucleus.
         Shares are of people whose role is stated.
Ireland  CSO PxStat, censuses 2011, 2016, 2022
         https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/<table>/JSON-stat/2.0/en
         parents = living with their parents (F3059, single years; F3052, bands) over the population of that age;
         alone = one-person private households (E4076 for 2011 and 2016, F3040 for 2022) over the same population;
         partner = head or spouse in a family nucleus (E9087) less lone parents (F3037), over people in private
         households, 2011 and 2016 only; other = remainder where all three exist
UK       ONS, Young adults living with their parents (Labour Force Survey), single years to 34 and bands, 1996-2025
         https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/families/datasets/youngadultslivingwiththeirparents
         parents only: no partner or child of their own in the home; students in halls count as not with parents
England  ONS, Population estimates by marital status and living arrangements (Labour Force Survey), 2002-2025:
and      partner = living in a couple, 16-29 (18-29 in 2025), 30-34, 35-39
Wales    https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesbymaritalstatusandlivingarrangements
         Census 2011 and 2021, share of all usual residents (communal establishments count as other):
         partner = living in a couple (Nomis DC1108EW NM_747_1; ONS API living_arrangements_11a);
         parents = non-dependent children, both sexes together (ONS, More adults living with their parents, figure 1);
         alone = one-person household, both sexes together, 25-34 (Nomis DC1109EW NM_748_1 and RM057 NM_2157_1)

Writes analysis/NSO/outputs/living_arrangements_anglo.csv.
"""

import itertools
import json
import urllib.request
import zipfile

import pandas as pd

from common.paths import data_dir, outputs_dir

DATA = data_dir("NSO") / "living_arrangements"
ONS = data_dir("ONS")
CATS = ["partner", "parents", "alone", "other"]
COLUMNS = ["country", "sex", "age", "year"] + CATS + ["source", "flag"]
BANDS = {"18-24": (18, 24), "20-24": (20, 24), "25-29": (25, 29), "30-34": (30, 34), "35-39": (35, 39),
         "25-34": (25, 34)}
NOMIS = "https://www.nomisweb.co.uk/api/v01/dataset/{}.data.csv?geography=2092957703&measures=20100&select={},obs_value"
ACS_YEARS = [2008, 2010, 2011, 2012, 2013, 2015, 2017, 2018, 2019, 2022, 2023, 2024]
# Codes for: householder, spouse, unmarried partner, child (birth, adopted, step), sibling, parent, group quarters
ACS_CODES = {
    "REL": dict(head=[0], spouse=[1], partner=[13], child=[2, 3, 4], sibling=[5], parent=[6], gq=[16, 17]),
    "RELP": dict(head=[0], spouse=[1], partner=[13], child=[2, 3, 4], sibling=[5], parent=[6], gq=[16, 17]),
    "RELSHIPP": dict(head=[20], spouse=[21, 23], partner=[22, 24], child=[25, 26, 27], sibling=[28], parent=[29],
                     gq=[37, 38]),
}
# Counts of men (M) and women (F): total stated, parent with partner, partner only, sole parent, child, alone
NZL_COUNTS = """
2013 20-24 M 135441 8127 20652 996 55431 4701
2013 20-24 F 136452 12849 27789 12813 42732 3540
2013 25-29 M 116553 23931 33672 1599 21192 6552
2013 25-29 F 126090 34029 37203 15450 14190 4461
2013 30-34 M 114570 49965 28419 2322 10314 7581
2013 30-34 F 128022 62640 25641 16509 6117 5826
2013 35-39 M 118980 71598 17544 3582 6840 9150
2013 35-39 F 134748 82635 14934 20166 3795 6591
2018 20-24 M 139023 5895 18828 954 62712 4239
2018 20-24 F 137145 9228 25872 7362 50493 3270
2018 25-29 M 142980 24327 40311 1692 30138 7155
2018 25-29 F 149478 35556 45312 14016 21000 4983
2018 30-34 M 133953 56370 33963 2469 13452 7746
2018 30-34 F 146328 71268 30720 15696 8517 5523
2018 35-39 M 128121 77481 18918 3246 8430 7983
2018 35-39 F 139728 87279 15888 17925 4935 5967
2023 20-24 M 139614 4911 19731 717 64866 3915
2023 20-24 F 136788 7260 25836 6657 50394 3474
2023 25-29 M 146610 21072 40104 1536 33252 7032
2023 25-29 F 149460 30396 46677 13014 22341 5478
2023 30-34 M 162327 60177 42573 2880 17850 9579
2023 30-34 F 172089 77028 39822 18597 10395 7146
2023 35-39 M 152157 87870 23259 3987 9804 9021
2023 35-39 F 161460 99189 19680 20139 5502 6783
"""


def fetch(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
            path.write_bytes(r.read())
    return path


def acs_year(year):
    """Weighted counts by sex, single year of age 18-39 and category, plus unweighted n."""
    out = []
    path = data_dir("ACS") / f"acs_pus_{year}.zip"
    if not path.exists():
        path = data_dir("NSO") / "acs_pums" / f"csv_pus_{year}.zip"
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            with z.open(name) as f:
                header = f.readline().decode().strip().split(",")
            rel = next(r for r in ACS_CODES if r in header)
            with z.open(name) as f:
                d = pd.read_csv(f, usecols=["SERIALNO", "SEX", "AGEP", "MSP", "PWGTP", rel], dtype={"SERIALNO": str})
            role = pd.Series("else", index=d.index)
            for k, codes in ACS_CODES[rel].items():
                role[d[rel].isin(codes)] = k
            hh = d.SERIALNO
            size = hh.map(hh.value_counts())
            has_partner = hh.isin(hh[role.isin(["spouse", "partner"])])
            has_parent = hh.isin(hh[role == "parent"])
            gq = role == "gq"
            partner = ~gq & ((d.MSP == 1) | role.isin(["spouse", "partner"]) | ((role == "head") & has_partner))
            child = ~gq & ~partner & (role == "child")
            parents = child | (~gq & ~partner & has_parent & role.isin(["head", "sibling"]))
            alone = ~gq & ~partner & (role == "head") & (size == 1)
            d["cat"] = "other"
            for k, m in [("partner", partner), ("parents", parents), ("alone", alone)]:
                d.loc[m, "cat"] = k
            d["gq"], d["child_of_head"] = gq * d.PWGTP, child * d.PWGTP
            d = d[d.AGEP.between(18, 39)]
            out.append(d.groupby(["SEX", "AGEP", "cat"]).agg(w=("PWGTP", "sum"), n=("PWGTP", "size"),
                                                            gq=("gq", "sum"), child_of_head=("child_of_head", "sum")))
    return pd.concat(out).groupby(level=[0, 1, 2]).sum().reset_index().assign(year=year)


def acs_counts():
    """Counts from the PUMS person files, kept in acs_counts.csv because each year takes about a minute."""
    path = DATA / "usa" / "acs_counts.csv"
    done = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["year"])
    for y in ACS_YEARS:
        if y not in set(done.year):
            done = pd.concat([done, acs_year(y)], ignore_index=True)
            done.to_csv(path, index=False)
            print("ACS", y, flush=True)
    return done


def us():
    d = acs_counts()
    d["sex"] = d.SEX.map({1: "Men", 2: "Women"})
    parts = [d[d.AGEP == a].assign(age=str(a)) for a in range(18, 40)]
    parts += [d[d.AGEP.between(lo, hi)].assign(age=b) for b, (lo, hi) in BANDS.items()]
    w = pd.concat(parts).pivot_table(index=["sex", "age", "year"], columns="cat", values="w", aggfunc="sum")
    s = 100 * w.div(w.sum(axis=1), axis=0)
    s = s.reset_index()
    s["flag"] = s.year.map({
        2019: "relationship question reworded to name same-sex and opposite-sex partners",
        2022: "partner share up 2.5 to 3 points on 2019 at 25-34, which the CPS does not show"}).fillna("")
    return s.assign(country="United States", source="ACS 1-year PUMS")


def canada():
    out = []
    for pid, ages in [("98100137", {"20 to 24 years": "20-24", "25 to 29 years": "25-29", "30 to 34 years": "30-34"}),
                      ("98100134", {"15 to 24 years": "15-24", "25 to 34 years": "25-34", "35 to 44 years": "35-44"})]:
        path = fetch(f"https://www150.statcan.gc.ca/n1/tbl/csv/{pid}-eng.zip", DATA / "can" / f"{pid}-eng.zip")
        with zipfile.ZipFile(path) as z, z.open(f"{pid}.csv") as f:
            c = pd.read_csv(f, encoding="utf-8-sig", low_memory=False)
        age = next(k for k in c.columns if k.startswith("Age group"))
        value = next(k for k in c.columns if "Total - " in k)
        c = c[(c.GEO == "Canada") & c[age].isin(ages) & c["Gender (3a)"].isin(["Men+", "Women+"])]
        w = c.pivot_table(index=["Gender (3a)", age, "Census year (3)"], values=value,
                          columns="Census family status and household living arrangements (11)").reset_index()
        t = w["Total - Census family status and household living arrangements"]
        out.append(pd.DataFrame({
            "sex": w["Gender (3a)"].map({"Men+": "Men", "Women+": "Women"}), "age": w[age].map(ages),
            "year": w["Census year (3)"].astype(int),
            "partner": 100 * w["Married spouses and common-law partners"] / t,
            "parents": 100 * w["Children in census families"] / t, "alone": 100 * w["Persons living alone"] / t,
            "other": 100 * (w["Parents in one-parent families"] + w["Persons living with other relatives"]
                            + w["Persons living with non-relatives only"]) / t,
            "source": f"Statistics Canada {pid[:2]}-{pid[2:4]}-{pid[4:]}"}))
    d = pd.concat(out, ignore_index=True)
    d["flag"] = d.year.map({2021: "gender instead of sex; census taken during Covid-19"}).fillna("")
    return d.assign(country="Canada")


def new_zealand():
    rows = []
    for line in NZL_COUNTS.split("\n"):
        if line.strip():
            year, age, sex, total, parent, couple, sole, child, alone = line.split()
            total, parent, couple, sole, child, alone = map(int, (total, parent, couple, sole, child, alone))
            rows.append({"year": int(year), "age": age, "sex": {"M": "Men", "F": "Women"}[sex], "total": total,
                         "partner": parent + couple, "parents": child, "alone": alone,
                         "other": total - parent - couple - child - alone})
    d = pd.DataFrame(rows)
    band = d[d.age.isin(["25-29", "30-34"])].groupby(["year", "sex"]).sum(numeric_only=True).reset_index()
    d = pd.concat([d, band.assign(age="25-34")], ignore_index=True)
    for k in CATS:
        d[k] = 100 * d[k] / d.total
    d["flag"] = d.year.map({2018: "missing census responses filled from administrative data",
                            2023: "gender instead of sex; more administrative data on families"}).fillna("")
    return d.assign(country="New Zealand", source="Stats NZ CEN23_FHH_036")


def cso(table):
    url = f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{table}/JSON-stat/2.0/en"
    j = json.loads(fetch(url, DATA / "irl" / f"{table}.json").read_text("utf-8"))
    dims = [j["dimension"][k] for k in j["id"]]
    cats = [[c["category"]["label"][i] for i in c["category"]["index"]] for c in dims]
    d = pd.DataFrame(itertools.product(*cats), columns=[c["label"].replace(" ", "") for c in dims]).assign(n=j["value"])
    d = d.rename(columns={"SingleYearofAge": "AgeGroup", "CensusYear": "year"})
    d["age"] = d.AgeGroup.str.replace(" years", "").str.replace(" - ", "-")
    d["sex"] = d.get("Sex", pd.Series("", index=d.index)).map({"Male": "Men", "Female": "Women"})
    return d.assign(year=d.year.astype(int))


def ireland():
    key = ["sex", "age", "year"]
    f = pd.concat([cso("F3059"), cso("F3052")])
    f = f[f.sex.notna()].pivot_table(index=key, columns="Statistic", values="n")
    s = pd.DataFrame({"pop": f["Population aged 18 years and over"],
                      "parents": f["Population aged 18 years and over living with their parents"]})
    one = pd.concat([cso("E4076"), cso("F3040")])
    town = one.AggregateTownSize.isin(["Ireland", "State", "Aggregate Town Size - All", "All areas"])
    one = one[one.sex.notna() & town & one.MaritalStatus.str.startswith("All")]
    s["alone"] = one.groupby(key).n.sum()
    e = cso("E9087")
    e = e[e.sex.notna() & (e.GeneralHealth == "General health - All")]
    e = e.pivot_table(index=key, columns="StatusinFamilyNucleus", values="n")
    lone = cso("F3037")
    lone = lone[lone.NumberofChildren == "Total number"]
    lone["sex"] = lone.TypeofFamilyUnit.map({"One parent mother with children": "Women",
                                             "One parent father with children": "Men"})
    s["partner"] = e.Head + e.Spouse - lone.dropna(subset=["sex"]).groupby(key).n.sum()
    s["hh"] = e["All household residents"]
    s = s.reset_index()
    parts = [s[s.age.isin([str(a) for a in range(18, 40)] + ["20-24", "25-29", "30-34", "35-39"])]]
    for b, ages in [("25-34", ["25-29", "30-34"]), ("18-24", ["18-19", "20-24"])]:
        parts.append(s[s.age.isin(ages)].groupby(["sex", "year"])[["pop", "parents", "alone", "partner", "hh"]]
                     .sum(min_count=2).reset_index().assign(age=b))
    s = pd.concat(parts, ignore_index=True)
    s["parents"], s["alone"], s["partner"] = 100 * s.parents / s["pop"], 100 * s.alone / s["pop"], 100 * s.partner / s.hh
    s["other"] = 100 - s.partner - s.parents - s.alone
    return s.assign(country="Ireland", source="CSO F3059, F3052, E4076, F3040, E9087, F3037", flag="")


def uk():
    path = fetch("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/families/"
                 "datasets/youngadultslivingwiththeirparents/current/youngadults2025.xlsx",
                 DATA / "gbr" / "youngadults2025.xlsx")
    rows = []
    for sheet, sex in [("Males", "Men"), ("Females", "Women")]:
        x = pd.read_excel(path, sheet_name=sheet, header=None)
        h = x.index[x[0].astype(str).str.startswith("Age (years)")][0]
        names = x.loc[h].astype(str)
        body = x.loc[h + 1:].copy()
        body = body[body[0].astype(str).str.fullmatch(r"\d+")]
        for y in range(1996, 2026):
            with_parents = names[names == f"{y} Living with parents estimate"].index[0]
            total = names[names == f"{y} Total population estimate"].index[0]
            rows.append(pd.DataFrame({"a": body[0].astype(int), "parents": body[with_parents].astype(float),
                                      "total": body[total].astype(float), "year": y, "sex": sex}))
    d = pd.concat(rows)
    parts = [d[d.a == a].assign(age=str(a)) for a in range(18, 35)]
    parts += [d[d.a.between(lo, hi)].assign(age=b) for b, (lo, hi) in BANDS.items() if hi < 35]
    s = pd.concat(parts).groupby(["sex", "age", "year"])[["parents", "total"]].sum().reset_index()
    s["parents"] = 100 * s.parents / s.total
    s["flag"] = s.year.map({2020: "Labour Force Survey moved from face-to-face to telephone interviews"}).fillna("")
    return s.assign(country="United Kingdom", source="ONS young adults living with their parents (LFS)")


def ew_lfs():
    """Partner share, England and Wales, annual."""
    path = ONS / "families" / "maritalstatuslivingarrangements2002to2025englandandwales.xlsx"
    rows = []
    for sheet, sex in [("5", "Men"), ("6", "Women")]:
        x = pd.read_excel(path, sheet_name=sheet, header=None)
        h = x.index[x[0].astype(str).str.startswith("Living arrangements")][0]
        body = x.loc[h + 1:]
        for col, name in x.loc[h].items():
            if str(name).endswith("Estimate"):
                n = pd.to_numeric(body[col], errors="coerce")
                for band in ["16 to 29", "18 to 29", "30 to 34", "35 to 39"]:
                    b = body[1] == band
                    if n[b].notna().sum() < 4:
                        continue
                    couple = body[0].astype(str).str.startswith("Living in a couple")
                    rows.append({"sex": sex, "age": band.replace(" to ", "-"), "year": int(str(name)[:4]),
                                 "partner": 100 * n[b & couple].sum() / n[b].sum()})
    d = pd.DataFrame(rows)
    d["flag"] = d.year.map({2020: "Labour Force Survey moved from face-to-face to telephone interviews"}).fillna("")
    return d.assign(country="England and Wales", source="ONS living arrangements (LFS)")


def ew_census():
    gbr = DATA / "gbr"
    p11 = pd.read_csv(fetch(NOMIS.format("NM_792_1", "c_age_name,c_sex_name"), gbr / "dc1117ew_ew.csv"))
    p11["a"] = pd.to_numeric(p11.C_AGE_NAME.str.extract(r"^Age (\d+)$")[0])
    pop11 = p11.dropna(subset=["a"]).pivot_table(index="a", columns="C_SEX_NAME", values="OBS_VALUE")
    pop11.columns = [{"All persons": "Both", "Males": "Men", "Females": "Women"}[c] for c in pop11.columns]
    c11 = pd.read_csv(fetch(NOMIS.format("NM_747_1", "geography_name,c_age_name,c_sex_name,c_larpuk11_name"),
                            gbr / "dc1108ew_ew.csv"))
    c11 = c11[c11.C_LARPUK11_NAME == "Living in a couple: Total"].pivot_table(index="C_AGE_NAME", columns="C_SEX_NAME",
                                                                            values="OBS_VALUE")
    c11.columns = [{"All persons": "Both", "Males": "Men", "Females": "Women"}[c] for c in c11.columns]
    j = json.loads(fetch("https://api.beta.ons.gov.uk/v1/population-types/UR/census-observations?area-type=nat,K04000001"
                         "&dimensions=resident_age_101a,sex,living_arrangements_11a",
                         gbr / "ew2021_la_syoa.json").read_text("utf-8"))
    d21 = pd.DataFrame([[x["option"] for x in o["dimensions"][1:]] + [o["observation"]] for o in j["observations"]],
                       columns=["age", "sex", "la", "n"])
    d21["a"] = pd.to_numeric(d21.age.str.extract(r"Aged (\d+) year")[0])
    d21["sex"] = d21.sex.map({"Male": "Men", "Female": "Women"})
    couple = d21.la.str.startswith("Living in")
    pop21, c21 = (x.pivot_table(index="a", columns="sex", values="n", aggfunc="sum").assign(Both=lambda t: t.Men + t.Women)
                  for x in (d21, d21[couple]))
    fig = pd.read_excel(fetch("https://www.ons.gov.uk/visualisations/dvc2249/fig1age/datadownload.xlsx",
                              gbr / "ons_dvc2249_fig1age.xlsx"), header=None)
    fig = fig[pd.to_numeric(fig[0], errors="coerce").notna()].astype(float).set_index(0)
    kids = {2011: fig[1], 2021: fig[2]}
    a11 = pd.read_csv(fetch(NOMIS.format("NM_748_1", "geography_name,c_age_name,c_sex_name,c_hhchuk11_name"),
                            gbr / "dc1109ew_ew.csv"))
    a21 = pd.read_csv(fetch(NOMIS.format("NM_2157_1", "c2021_age_6b_name,c2021_hhfamcomp_15_name"), gbr / "rm057_ew.csv"))
    alone = {2011: a11[(a11.C_AGE_NAME == "Age 25 to 34") & (a11.C_SEX_NAME == "All persons")
                       & (a11.C_HHCHUK11_NAME == "One person household: Total")].OBS_VALUE.iloc[0],
             2021: a21[(a21.C2021_AGE_6B_NAME == "Aged 25 to 34 years")
                       & (a21.C2021_HHFAMCOMP_15_NAME == "One-person household")].OBS_VALUE.iloc[0]}
    rows = []
    for year, pop in [(2011, pop11), (2021, pop21)]:
        for band, (lo, hi) in BANDS.items():
            if band == "18-24":
                continue
            for sex in ["Men", "Women", "Both"]:
                n = pop.loc[lo:hi, sex]
                if year == 2021:
                    c = c21.loc[lo:hi, sex].sum()
                else:
                    c = sum(c11.at[f"Age {k} to {k + 4}", sex] for k in range(lo, hi, 5))
                r = {"sex": sex, "age": band, "year": year, "partner": 100 * c / n.sum()}
                if sex == "Both":
                    r["parents"] = (kids[year].loc[lo:hi] * n).sum() / n.sum()
                    if band == "25-34":
                        r["alone"] = 100 * alone[year] / n.sum()
                        r["other"] = 100 - r["partner"] - r["parents"] - r["alone"]
                rows.append(r)
        rows += [{"sex": "Both", "age": str(a), "year": year, "parents": kids[year].loc[a]} for a in range(20, 40)]
    d = pd.DataFrame(rows)
    d["flag"] = d.year.map({2021: "census taken during Covid-19"}).fillna("")
    return d.assign(country="England and Wales", source="Census 2011 and 2021 (ONS, Nomis)")


def load():
    d = pd.concat([us(), canada(), new_zealand(), ireland(), uk(), ew_lfs(), ew_census()], ignore_index=True)
    d = d.reindex(columns=COLUMNS)
    return d.sort_values(["country", "source", "sex", "age", "year"]).reset_index(drop=True)


if __name__ == "__main__":
    out = load()
    full = out.dropna(subset=CATS)
    assert (full[CATS].sum(axis=1) - 100).abs().max() < 0.5
    assert out[CATS].min().min() >= 0
    out[CATS] = out[CATS].astype(float).round(2)
    out.to_csv(outputs_dir("NSO") / "living_arrangements_anglo.csv", index=False)
    print(len(out), "rows;", out.groupby("country").size().to_dict())
