"""Yearly chance of moving in with a partner, separating and having a first child in the UK, by age, own earnings and
housing, from Understanding Society and the British Household Panel Survey (study 6614).

Run by a person through run_ukds.py. Variable names and codes are from public code that uses the data: CPF-Code,
SimPaths, and Kim McErlean's relationship-life-course.
"""

import re

import pandas as pd

import restricted_tables as rt

from common.restricted import codes_labelled

STUDY, OUTPUT = "6614", "ukhls_transitions.csv"
FILE = re.compile(r"^(b[a-r]|[a-z])_(indresp|hhresp)(_protect)?\.dta$", re.I)
# Years of the first of the two interviews. The two surveys don't join: 2008 has no next interview a year on.
PERIODS = [(1991, 1996), (1997, 2002), (2003, 2007), (2009, 2011), (2012, 2014), (2015, 2017), (2018, 2020), (2021, 2025)]
WEIGHTS = ["inding2_xw", "indinui_xw", "indinub_xw", "indinus_xw", "indin01_xw", "indin99_xw", "indin91_xw", "xrwght"]
PERSON = {
    "person": ["pidp"], "home": ["hidp"], "age": ["age_dv", "age", "dvage"], "sex": ["sex_dv", "sex"],
    "status_now": ["mastat_dv"], "status_old": ["mastat"], "children": ["nchild_dv", "nchild"],
    "earnings": ["fimnlabgrs_dv"], "more": ["lchmor"], "mode": ["indmode"], **{w: [w] for w in WEIGHTS},
}
PARTNER_NOW, PARTNER_OLD = [2, 3, 10], [1, 2, 7]  # married, civil partner, living as a couple, in each survey's codes
TENURE = {1: "Owned", 2: "Owned", 3: "Social rent", 4: "Social rent", 5: "Private rent", 6: "Private rent", 7: "Private rent"}
EXPECTS = {1: 1.0, 2: 1.0, 3: 0.0}  # yes; they or their partner are pregnant; no
UNSURE = [-1, -2]  # don't know, refused: the survey's usual codes, not among those the question itself uses
# How the interview was done, by the words in the variable's own labels. The web came in at wave 7 (2015). In 2020-21 some
# telephone interviews are marked face to face by mistake, so the two are also shown together, as with an interviewer.
MODES = {"Online": r"web|online|cawi", "With an interviewer": r"face|capi|f2f|tel|cati|phone"}
WEB_FROM = 2015
# Few renting couples have a first child in a year, so renters are also shown together.
SPLITS = ["earnings_third", "housing", "own_or_rent"]
# The breakdowns use ten-year bands, because few people in a five-year one have any given change.
WIDE = {"20-24": "20-29", "25-29": "20-29", "30-34": "30-39", "35-39": "30-39"}


def interview_mode(path, d, prefix, year):
    """How each person was interviewed, or None if it can't be told."""
    if "mode" not in d:
        return "With an interviewer" if year < WEB_FROM else None
    name = rt.variables(path).get(prefix + "indmode") or rt.variables(path)["indmode"]
    codes = {c: mode for mode, words in MODES.items() for c in codes_labelled(path, name, words)}
    return d["mode"].map(codes) if codes else None


def wave(path, homes, prefix, bhps, year):
    """One row per person interviewed in a wave, and notes on what it lacks."""
    d = rt.read(path, PERSON, ["person", "age", "sex", "children"], prefix)
    notes = []
    status, partner = ("status_old", PARTNER_OLD) if bhps else ("status_now", PARTNER_NOW)
    if status not in d:
        raise rt.Problem(f"no {PERSON[status][0]}")
    out = pd.DataFrame({"person": d.person, "age": d.age, "sex": d.sex.map(rt.SEXES)})
    out["partner"] = d[status].isin(partner).astype(float).where(d[status] > 0)
    out["childless"] = (d.children == 0).where(d.children >= 0)
    adults = d.age.between(20, 44)
    weight = next((w for w in WEIGHTS if w in d and (d[w][adults] > 0).mean() > 0.6), None)
    out["weight"] = d[weight] if weight else 1.0
    notes.append(f"weight {weight}" if weight else "NO WEIGHT, so each person counts the same")
    if "earnings" in d:
        out["earnings"] = d.earnings.where(d.earnings > -1e6).clip(lower=0)  # losses from self-employment count as none
    else:
        notes.append("no earnings")
    out["wants_child"] = out["unsure_child"] = float("nan")
    out["mode"] = None
    if "more" in d:
        childless = out.childless.eq(True)
        out["wants_child"] = d.more.map(EXPECTS).where(childless)
        out["unsure_child"] = d.more.isin(UNSURE).astype(float).where(childless & d.more.isin([*EXPECTS, *UNSURE]))
        out["mode"] = interview_mode(path, d, prefix, year)
        notes.append("asks about having children")
        if out["mode"].isna().mean() > 0.05:
            notes.append("CHECK: INTERVIEW MODE UNKNOWN for many people")
    out["housing"] = None
    if homes is not None and "home" in d:
        h = rt.read(homes, {"home": ["hidp"], "tenure": ["tenure_dv"]}, ["home"], prefix)
        if "tenure" in h:
            out["housing"] = d.home.map(h.drop_duplicates("home").set_index("home").tenure).map(TENURE)
    if out.housing.isna().all():
        notes.append("no housing")
    return out.drop_duplicates("person"), notes


def link(now, after, year):
    """What changed for each person between two interviews a year apart. Blank for people it couldn't happen to."""
    d = now.merge(after[["person", "partner", "childless"]], on="person", suffixes=("", "_next"))
    d["year"] = year
    both = d.partner.notna() & d.partner_next.notna()
    d["moved_in"] = d.partner_next.where(both & (d.partner == 0))
    d["separated"] = (1 - d.partner_next).where(both & (d.partner == 1))
    couple = (d.partner == 1) & d.childless.eq(True) & d.childless_next.notna()
    d["first_child"] = d.childless_next.eq(False).astype(float).where(couple)
    return d


def prepare(d):
    """Drop who can't be used, and add age bands, periods and the breakdowns."""
    d = d[(d.weight > 0) & d.sex.notna()].copy()
    d["band"] = rt.band(d.age)
    d["period"] = None
    for a, b in PERIODS:
        d.loc[d.year.between(a, b), "period"] = f"{a}-{b}"
    d = d.dropna(subset=["band", "period"]).reset_index(drop=True)
    d["own_or_rent"] = d.housing.map({"Owned": "Owned", "Private rent": "Rented", "Social rent": "Rented"})
    if "earnings" in d:
        earners = d.earnings.where(d.earnings > 0)
        d["earnings_third"] = rt.thirds(earners, d.weight, [d.year, d.sex, d.band])
        d.loc[d.earnings == 0, "earnings_third"] = "No earnings"
    return d


def switchers(asked):
    """Answers of the same childless people the last time they were asked by an interviewer and the first time online,
    against people asked by an interviewer both times. Ages are those at the first of the two."""
    d = asked[asked.wants_child.notna()].sort_values(["person", "year"])
    after = d.groupby("person")[["year", "mode", "wants_child"]].shift(-1)
    pair = d[(d["mode"] == "With an interviewer") & after["mode"].notna()].copy()
    after = after.loc[pair.index]
    pair["wants_child_next"] = after.wants_child
    pair["asked_next"] = after["mode"].map({"Online": "Moved online", "With an interviewer": "Stayed with an interviewer"})
    pair["band"] = pair.band.map(WIDE)
    pair = pair[pair.year >= 2009]  # both kinds of pair from the same survey
    if pair.empty:
        return []
    pair["period"] = f"{int(pair.year.min())}-{int(asked.year.max())}"
    return rt.rows(pair, ["wants_child", "wants_child_next"], "asked_next")


def run(root):
    files = {}
    for p in rt.stata_files(root / STUDY):
        m = FILE.match(p.name)
        if m:
            files[m[1].lower(), m[2].lower()] = p
    waves = {}
    for (w, kind), path in sorted(files.items()):
        if kind != "indresp":
            continue
        bhps = len(w) == 2
        year = 1991 + ord(w[1]) - ord("a") if bhps else 2009 + ord(w) - ord("a")
        try:
            waves[year], notes = wave(path, files.get((w, "hhresp")), w + "_", bhps, year)
            print(f"  {year}: {'; '.join(notes)}")
        except rt.Problem as e:
            print(f"  {year}: SKIPPED, {e}")
    if not waves:
        raise rt.Problem("no interview files with the expected names")
    here = prepare(pd.concat([w.assign(year=y) for y, w in waves.items()], ignore_index=True))
    table = rt.rows(here, ["partner", "wants_child", "unsure_child"], "all")
    # Whether the fall in expecting a child is within each kind of interview, or comes from the move online.
    table += rt.rows(here, ["wants_child", "unsure_child"], "mode")
    # Among everyone asked, how many answered online, and for the same people asked before and after moving online.
    asked = here[here.unsure_child.notna() & here["mode"].notna()].assign(online=lambda d: d["mode"].eq("Online").astype(float))
    table += rt.rows(asked, ["online"], "all")
    table += switchers(asked)
    # Asked of people without children at home; split by whether they have a partner.
    here["couple"] = here.partner.map({1: "Partner", 0: "No partner"})
    table += rt.rows(here, ["wants_child"], "couple")
    pairs = [link(waves[y], waves[y + 1], y) for y in sorted(waves) if y + 1 in waves and y != 2008]
    if not pairs:
        raise rt.Problem("no two waves a year apart")
    moves = prepare(pd.concat(pairs, ignore_index=True))
    measures = ["moved_in", "separated", "first_child"]
    table += rt.rows(moves, measures, "all")
    for split in SPLITS:
        if split in moves:
            table += rt.rows(moves.assign(band=moves.band.map(WIDE)), measures, split)
    asked = here[here.wants_child.notna() & here.band.isin(["20-24", "25-29"])]
    if len(asked) and not 0.4 < (asked.wants_child * asked.weight).sum() / asked.weight.sum() < 0.95:
        print("  CHECK: the answers on having children look misread. Tell the agent")
    return rt.finish(table)
