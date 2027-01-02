"""People aged 25-39 by living arrangement and education in Armenia and Georgia, from open microdata.

  Georgia      Geostat Labour Force Survey, 2017-2025  https://geostat.ge/en/modules/categories/130  (zips unpacked in geo/<year>)
               The four quarters of a year are in one file. Partner = person number of the spouse (99: not in the household).
               Parents by latam_other's relationship rules: the mother's and father's numbers are filled only to age 24.
               Child under 18 = a child whose mother's or father's number is the person's.
               medium = upper secondary or vocational education (codes 6 to 9); high = higher professional, bachelor's or above (10 to 13).
               Households are interviewed in several quarters: n counts people, and the sum of squared weights adds up each
               person's weights first. Files before 2020 have no household number across quarters, so they use the 2020 ratios.
  Georgia IHS  Geostat Integrated Household Survey, 2009-2016  https://geostat.ge/en/modules/categories/128  (zips in geo_ihs/)
               Another survey, so its level can differ from the Labour Force Survey's: never measure a change across 2016/2017.
               It has no family numbers, and to 2011 one code for children and children-in-law (used throughout), so families() finds couples and children
               by relationship, marital status, sex and age. --check runs the same rule on the Labour Force Survey.
               Members away for 3 months or more or who have left are dropped. Codes for education change in 2011.
  Armenia      Armstat Labour Force Survey, 2014-2024  https://www.armstat.am/en/?nid=212  (arm/lfs/<year>)
               medium = secondary, vocational or middle vocational (college) education; high = a degree.
               Members who are away stay in the household in every year, because the files to 2017 don't mark them.
               2014 has weights for three quarters only; people from the fourth are dropped.
  Armenia ILCS Armstat Integrated Living Conditions Survey, members present, 2004-2025 without 2008 and 2009, whose member
               files have no weights  https://www.armstat.am/en/?nid=206  (arm/ilcs/<year>). A check: it has few young men in
               the early years (83 per 100 women aged 25-34 in 2011, 95 in the census; 105 in 2025), probably because single
               men working away were not listed, so it overstates the fall in men's partnerships.
               Partner and parents by the relationship rules, with two changes for husbands and wives who are away:
               the head's spouse has a partner only if the head is there, and a married child and a child-in-law of the
               head only if the other, of the opposite sex, is there.

    pixi run python analysis/NSO/scripts/living_arrangements/caucasus.py [--check]

Writes analysis/NSO/outputs/living_arrangements_by_education_caucasus.csv and ..._caucasus_change.csv.
Yearly sums are cached in data/NSO/living_arrangements/by_education_caucasus/.
"""

import sys
import tempfile
import zipfile

import numpy as np
import pandas as pd
import pyreadstat

import by_education as be
import latam_other as lat
from common.paths import outputs_dir

ROOT = lat.ROOT
CACHE = ROOT / "by_education_caucasus"
OUT = outputs_dir("NSO")
YEARS = {"Georgia": range(2017, 2026), "Georgia IHS": range(2009, 2017), "Armenia": range(2014, 2025), "Armenia ILCS": [y for y in range(2004, 2026) if y not in (2008, 2009)]}
# First and latest years in the table: three years together, as in the 15-country table
BASE = {"Georgia": [2017, 2018, 2019], "Georgia IHS": [2009, 2010, 2011], "Armenia": [2014, 2015, 2016], "Armenia ILCS": [2010, 2011]}
MIN_N = 100
GEO_REL = {1: "head", 2: "spouse", 3: "child", 4: "inlaw", 5: "parent", 7: "sibling", 8: "grandchild"}
ILCS_REL = {1: "head", 2: "spouse", 3: "child", 4: "inlaw", 5: "grandchild", 6: "parent"}  # 6 includes parents-in-law
LFS_REL = {1: "head", 2: "spouse", 3: "child", 4: "parent", 5: "sibling", 6: "inlaw", 9: "grandchild", 12: "domestic"}
MEASURES = ["partner", "parents", "alone", "kid"]


def sav(folder, part, use=None):
    path = next(p for p in sorted((ROOT / folder).glob("*.sav")) if part in p.name.lower())
    have = pyreadstat.read_sav(path, metadataonly=True)[1].column_names
    return pyreadstat.read_sav(path, usecols=[c for c in use if c in have] if use else None)[0]


def done(d, strict=False):
    """Adds partner (unless there) and parent, then latam_other.finish and the categories."""
    d = d.reset_index(drop=True)
    d["rel"] = d.rel.fillna("other")
    if "partner" not in d:
        d["partner"] = lat.rule_partner(d)
        if strict:
            key = d.hh.astype(str) + "/" + d.sex.astype(str)
            other = d.hh.astype(str) + "/" + (3 - d.sex).astype(str)
            heads, kids, inlaws = (set(key[m]) for m in (d.rel == "head", (d.rel == "child") & d.mar, d.rel == "inlaw"))
            d["partner"] = np.select([d.rel == "spouse", d.rel == "child", d.rel == "inlaw"],
                                     [other.isin(heads), d.mar & other.isin(inlaws), other.isin(kids)], d.partner).astype(bool)
    d["parent"] = lat.rule_parents(d)
    one = 100 * (d[d.rel == "head"].groupby("hh").size().reindex(d.hh.unique(), fill_value=0) == 1).mean()
    size = d.groupby("hh").hh.transform("size")
    extra = [c for c in ("person", "mar") if c in d]
    keep = d[d.age.between(18, 39) & d.sex.isin([1, 2]) & (d.w > 0)][extra]
    out = lat.finish(d)
    out[extra] = keep.values
    out["cat"] = lat.categories(out)
    out["years"] = out.age
    out["age"] = be.five(out.age)
    out.attrs.update(one_head=one, people=len(d), households=d.hh.nunique(), size=size.groupby(d.hh).first().mean())
    return out


def georgia(y):
    ids = ["UID", "MemberNo"]
    d = sav(f"geo/{y}", "demogra", [*ids, "DiaryID", "Relationship", "Sex", "Age", "Marital_Status", "Spouse", "Mother", "Father"])
    e = sav(f"geo/{y}", "ecstat", [*ids, "Education", "I1_Education", "P_Weights"]).rename(columns={"I1_Education": "Education"})
    if "P_Weights" not in e:
        e = match(e, sav(f"geo/{y}", "personal_w", [*ids, "P_Weights"]))
    d = match(d, e)
    edu = d.Education
    out = pd.DataFrame({"hh": d.UID, "sex": d.Sex.map({1: 2, 2: 1}), "age": d.Age, "w": d.P_Weights, "rel": d.Relationship.map(GEO_REL),
                        "mar": d.Marital_Status.isin([1, 2]), "edu": lat.level(edu.where(edu.between(1, 13)), [6, 7, 8, 9], [10, 11, 12, 13])})
    who = lambda c: d.UID + "/" + d[c].where(d[c].between(1, 98)).astype("Int64").astype(str)
    me = who("MemberNo")
    out["partner"] = who("Spouse").isin(me)
    young = d.Age < 18
    out["kid"] = me.isin(set(who("Mother")[young]) | set(who("Father")[young]))
    out["person"] = (d.DiaryID.astype(str) if "DiaryID" in d else d.UID) + "/" + d.MemberNo.astype(int).astype(str)
    return done(out)


GENERATION = {1: 1, 2: 1, 3: 2, 4: 0, 5: 1, 6: 3}  # relationship codes of the Integrated Household Survey; 7 and over: not known


def families(d):
    """Couples and children from hh, sex, age, mar, ever (married) and code: 1 head, 2 spouse, 3 child or child-in-law,
    4 parent or grandparent, 5 sibling, 6 grandchild, 7 and over others. Adds rel, partner and kid."""
    d = d.reset_index(drop=True)
    sex, age, code, gen = d.sex.to_numpy(), d.age.to_numpy(), d.code.to_numpy(), d.code.map(GENERATION).to_numpy()
    mate, kid = {}, np.zeros(len(d), bool)
    for rows in d.groupby("hh").indices.values():
        heads = [[i for i in rows if code[i] == c] for c in (1, 2)]
        if all(heads):
            mate[heads[0][0]], mate[heads[1][0]] = heads[1][0], heads[0][0]
        free = [i for i in rows if d.mar[i] and age[i] >= 15 and i not in mate]
        # first within a generation, then with relatives whose generation isn't given, closest in age first
        for known in (True, False):
            pairs = sorted((abs(age[i] - age[j] - 3), i, j) for i in free for j in free if sex[i] == 1 and sex[j] == 2
                           and ((gen[i] == gen[j]) if known else (np.isnan(gen[i]) or np.isnan(gen[j]))) and abs(age[i] - age[j]) <= 25)
            for _, i, j in pairs:
                if i not in mate and j not in mate:
                    mate[i], mate[j] = j, i
        for c in (i for i in rows if age[i] < 18 and code[i] not in (1, 2, 9)):
            if code[c] in (3, 6):
                up = [i for i in rows if gen[i] == gen[c] - 1 and code[i] != 5]
            else:  # other relatives: children of siblings, grandchildren and relatives
                up = [i for i in rows if d.ever[i] and code[i] >= 5]
            up = [i for i in up if 14 <= age[i] - age[c] <= 50]
            best = min(up, key=lambda i: (not d.ever[i], sex[i] == 1, abs(age[i] - age[c] - 25)), default=None)
            if best is not None:
                kid[[i for i in (best, mate.get(best)) if i is not None]] = True
    d["partner"], d["kid"] = d.index.isin(list(mate)), kid
    d["rel"] = d.code.map({1: "head", 2: "spouse", 3: "child", 4: "parent", 5: "sibling", 6: "grandchild"})
    return d


def georgia_ihs(y):
    with zipfile.ZipFile(ROOT / "geo_ihs" / f"{y}-DB_eng.zip") as z, tempfile.TemporaryDirectory() as tmp:
        def table(part, use):
            path = z.extract(next(n for n in z.namelist() if n.lower().endswith(part + ".sav")), tmp)
            return pyreadstat.read_sav(path, usecols=use)[0]
        ids = ["UID", "MemberNo"]
        t = match(table("tblshinda02", [*ids, "Relations", "Gender", "Age", "Education", "MaritalStatus", "NotPresentNow", "Changes"]),
                  table("personal_weights", [*ids, "P_Weights"]))
        h = table("sysschedule", ["UID", "DiaryID"])
    t["diary"] = t.UID.map(h.set_index(h.UID.astype("int64").astype(str)).DiaryID)
    t = t[t.NotPresentNow.isna() & ~t.Changes.isin([3, 4, 5, 6, 7])]  # away, moved or dead
    e = t.Education.where(t.Education.between(1, 7 if y <= 2010 else 11))
    edu = lat.level(e.where(e != 7, 0), [3, 4, 5], [6]) if y <= 2010 else lat.level(e, [5, 6, 7], [8, 9, 10, 11])
    return done(families(pd.DataFrame({
        "hh": t.UID, "sex": t.Gender.map({1: 2, 2: 1}), "age": t.Age, "w": t.P_Weights, "code": t.Relations.replace({31: 3, 32: 3, 41: 4, 42: 4}).fillna(9), "edu": edu,
        "mar": t.MaritalStatus.isin([1, 2]), "ever": t.MaritalStatus.isin([1, 2, 4, 5] + [6] * (y == 2009)),
        "person": t.diary.astype(str) + "/" + t.MemberNo.astype(int).astype(str)}).reset_index(drop=True)))


def georgia_by_rule(y):
    """The Labour Force Survey read with families(), to test it against the survey's family numbers."""
    d = sav(f"geo/{y}", "demogra", ["UID", "MemberNo", "Relationship", "Sex", "Age", "Marital_Status"])
    x = georgia(y)
    d = families(pd.DataFrame({"hh": d.UID, "sex": d.Sex.map({1: 2, 2: 1}), "age": d.Age, "code": d.Relationship.map({1: 1, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4, 7: 5, 8: 6, 9: 7, 10: 8}).fillna(9),
                               "mar": d.Marital_Status.isin([1, 2]), "ever": d.Marital_Status.isin([1, 2, 4, 5])}))
    d["parent"], d["size"] = lat.rule_parents(d), d.groupby("hh").hh.transform("size")
    d["cat"] = lat.categories(d)
    return x, d


def match(a, b):
    """Merge on household and member; the household number is text in some files and a number in others."""
    for t in (a, b):
        if t.UID.dtype == object or str(t.UID.dtype).startswith("str"):
            t["UID"] = t.UID.astype(str).str.strip()
        else:
            t["UID"] = t.UID.astype("int64").astype(str)
    return a.merge(b, on=["UID", "MemberNo"], how="left", validate="1:1")


def armenia_ilcs(y, strict=True):
    new = y >= 2019
    t = sav(f"arm/ilcs/{y}", "", ["interview__key", "recno", "weight", "mem_02", "mem_03", "mem_05", "mem_08", "ed_03",
                                                    "a1_1", "a1_2", "a1_5", "age", "a1_9", "a1_10"])
    hh, sex, rel, age, mar, edu = ("interview__key", "mem_02", "mem_03", "mem_05", "mem_08", "ed_03") if new else (
        "recno", "a1_1", "a1_2", "age", "a1_5", "a1_10" if y >= 2017 else "a1_9")
    # The education codes change. Files for 2008 and 2010 carry older labels, but their shares show the 2009 codes.
    medium, high, top = (([3, 4, 5], [6, 7], 7) if new else ([5, 6, 7], [8, 9], 9) if y >= 2015 else ([5, 6, 7, 8], [9, 10], 10) if y >= 2008
                         else ([7, 8, 9, 10], [11, 12], 12) if y == 2007 else ([7, 8, 9], [10, 11], 11))
    c = t[edu].where(t[edu].between(0, top))
    return done(pd.DataFrame({"hh": t[hh], "sex": t[sex], "age": t[age], "w": t.weight if "weight" in t else np.nan, "rel": t[rel].map(ILCS_REL),
                              "mar": t[mar].isin([1, 5]), "edu": lat.level(c, medium, high)}), strict)


def armenia(y, strict=True):
    old = y <= 2017
    sex, rel, edu, mar = ("B11", "B12", "B15", "B16") if old else ("B3", "B4", "B7", "B11")
    t = sav(f"arm/lfs/{y}", "", ["A1", "A2", "A3", "A6_Month", "B9", "B1", "ID_HH", sex, rel, edu, mar, "Age", "Age_16groups", "resident", "Weights_year", "Weights_Year",
                                "WeightsCalib_year", "WeightsCalib_Year", "Weights_1", "Weights_2", "Weights_3"])
    w = next((t[c] for c in ("WeightsCalib_year", "WeightsCalib_Year", "Weights_year", "Weights_Year") if c in t), None)
    if w is None:  # 2014 has quarterly weights only
        w = t[["Weights_1", "Weights_2", "Weights_3"]].bfill(axis=1).iloc[:, 0]
    if "ID_HH" in t:
        hh = t.ID_HH.astype("int64").astype(str)
    elif not old:
        hh = t.A1.astype(str) + "/" + t.A2.astype(str) + "/" + t.A6_Month.astype(str)
    else:  # no household number: a new household starts at each member number 1
        hh = (t.B9 <= t.B9.shift(fill_value=99)).cumsum().astype(str)
    age = t.Age if "Age" in t else t.Age_16groups * 5 - 5
    c = t[edu].where(t[edu].between(1, 11) if y != 2018 else t[edu].between(0, 11))
    high = [8, 9] if old else [8, 9, 10, 11]
    d = pd.DataFrame({"hh": hh, "sex": t[sex], "age": age, "w": w, "rel": t[rel].map(LFS_REL), "mar": t[mar] == 2, "edu": lat.level(c, [5, 6, 7], high)})
    if "resident" in t:  # 2018; the later files are of residents only
        d = d[t.resident == 1]
    return done(d, strict)


def sums(d):
    """by_education.sums, with each person's weights added up first where people appear in several quarters."""
    s = be.sums(d).set_index(["sex", "age", "edu"])
    if "person" in d:
        x = d[d.age.notna() & d.edu.notna()].assign(sex=lambda t: t.sex.map(be.SEX))
        g = x.groupby(["sex", "age", "edu", "person"]).w.sum().groupby(["sex", "age", "edu"]).agg(["size", lambda w: (w**2).sum()])
        s["n"], s["w2"] = g["size"], g.iloc[:, 1]
    return s.reset_index()


READ = {"Georgia": georgia, "Georgia IHS": georgia_ihs, "Armenia": armenia, "Armenia ILCS": armenia_ilcs}


def yearly():
    CACHE.mkdir(exist_ok=True)
    frames = []
    for c, years in YEARS.items():
        for y in years:
            path = CACHE / f"{c}_{y}.csv"
            if not path.exists():
                sums(READ[c](y)).to_csv(path, index=False)
            frames.append(pd.read_csv(path).assign(country=c, year=y))
    d = pd.concat(frames, ignore_index=True)
    # Georgia 2017-2019: rows, not people. Scale by what the 2020 file gives for both.
    full = georgia(2020)
    rows, people = (fn(full).set_index(["sex", "age", "edu"]) for fn in (be.sums, sums))
    k = [c for c in ("sex", "age", "edu")]
    early = (d.country == "Georgia") & (d.year < 2020)
    at = pd.MultiIndex.from_frame(d.loc[early, k])
    d.loc[early, "n"] = (d.loc[early, "n"] * (people.n / rows.n).reindex(at).values).round()
    d.loc[early, "w2"] *= (people.w2 / rows.w2).reindex(at).values
    out = []
    for band, parts in be.BANDS.items():
        g = d[d.age.isin(parts)].groupby(["country", "sex", "year", "edu"])[["n", "w", "w2", *MEASURES]].sum(min_count=1).reset_index()
        out.append(g.assign(age=band))
    d = pd.concat(out, ignore_index=True)
    d["share"] = 100 * d.w / d.groupby(["country", "sex", "age", "year"]).w.transform("sum")
    d["n_eff"] = d.w**2 / d.w2
    for m in MEASURES:
        d[m] = 100 * d[m] / d.w
    return d


def change(d):
    """Base and latest years pooled (weighted), with the change and its 95% interval."""
    rows = []
    for (c, s, a, e), g in d.groupby(["country", "sex", "age", "edu"]):
        last = sorted(d[d.country == c].year.unique())[-3:]
        r = dict(country=c, sex=s, age=a, edu=e, base_years=f"{min(BASE[c])}-{max(BASE[c])}", latest_years=f"{last[0]}-{last[-1]}")
        b, l = g[g.year.isin(BASE[c])], g[g.year.isin(last)]
        r.update(n=int(b.n.sum()), n_latest=int(l.n.sum()))
        for m in [*MEASURES, "share"]:
            r[m], r[f"{m}_latest"] = b[m].mean(skipna=False), l[m].mean(skipna=False)
            r[f"{m}_change"] = r[f"{m}_latest"] - r[m]
            if m != "share":
                var = lambda t: (t[m] * (100 - t[m]) / t.n_eff).sum() / len(t) ** 2
                r[f"{m}_ci"] = 1.96 * np.sqrt(var(b) + var(l))
        rows.append(r)
    return pd.DataFrame(rows)


def check():
    for y in YEARS["Georgia"][:4]:  # families() against the family numbers
        x, d = georgia_by_rule(y)
        pct = lambda t, a: (100 * t[a].assign(parents=t["cat"] == "parents", partner=t["cat"] == "partner").groupby("sex")[["partner", "parents", "kid"]].mean()).round(1).to_dict()
        print(f"Georgia {y}, unweighted, numbers {pct(x, x.years.between(25, 34))} rule {pct(d, d.age.between(25, 34))}")
    for c, years in YEARS.items():
        for y in years:
            d = READ[c](y)
            a = d[d.years.between(25, 34)]
            pct = lambda x: (100 * x.groupby(["sex", "cat"]).w.sum() / x.groupby("sex").w.sum()).round(1)
            line = f"{c} {y}: {d.attrs['people']} people, {d.attrs['households']} households of {d.attrs['size']:.1f}, one head {d.attrs['one_head']:.1f}%; 25-34: {len(a)}"
            line += f", no education {100 * a.edu.isna().mean():.1f}%; {[f'{s}{k[:3]} {v}' for (s, k), v in pct(a).items()]}"
            line += f" married/in union {(100 * (a.w * a.mar.astype(float)).sum() / a.w.sum()):.1f}"
            if c.startswith("Armenia"):
                b = READ[c](y, strict=False)
                b = b[b.years.between(25, 34)]
                line += f" | rules unchanged: partner {pct(b)[(1, 'partner')]}, {pct(b)[(2, 'partner')]}"
            if "person" in a:
                line += f" | people {a.person.nunique()}"
            print(line + f"\n     cells {a.groupby(['sex', 'edu']).size().to_dict()}", flush=True)


def table(t, age="25-34"):
    names = {"low": "Below upper secondary", "medium": "Upper secondary", "high": "Tertiary"}
    def cell(r, m, ci=True):
        if r[m] != r[m] or r[f"{m}_latest"] != r[f"{m}_latest"] or min(r.n, r.n_latest) < MIN_N:
            return "–"
        return f"{r[m]:.0f} → {r[f'{m}_latest']:.0f} ({round(r[f'{m}_change']) or 0:+d}".replace("-", "−") + (f" ± {r[f'{m}_ci']:.0f})" if ci else ")")
    for s in ("Women", "Men"):
        print(f"**{s} aged {age.replace('-', '–')}**\n\n| Country | Years | Education | With parents | Alone | With a partner | With a child | Share of group | n |\n|---|---|---|--:|--:|--:|--:|--:|--:|")
        for c in YEARS:
            for e, label in names.items():
                for _, r in t[(t.sex == s) & (t.age == age) & (t.country == c) & (t.edu == e)].iterrows():
                    print(f"| {c} | {r.base_years} → {r.latest_years} | {label} | " + " | ".join(cell(r, m) for m in ("parents", "alone", "partner", "kid")) + f" | {cell(r, 'share', False)} | {r.n}, {r.n_latest} |")
        print()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--check" in sys.argv:
        check()
    else:
        d = yearly()
        d.loc[d.n < MIN_N, [*MEASURES, "n_eff"]] = np.nan
        d[["country", "sex", "age", "edu", "year", "n", "n_eff", *MEASURES, "share"]].round(2).to_csv(OUT / "living_arrangements_by_education_caucasus.csv", index=False)
        t = change(yearly())
        t.round(2).to_csv(OUT / "living_arrangements_by_education_caucasus_change.csv", index=False)
        table(t)
