"""Load ESS rounds 1-11 with whether each person has ever lived with a partner.

Ever: lives with a partner now (partner in rounds 1-4, icpart1 in 5-8, rshpsts from 9), or has been married, in a civil
union or divorced (marital, maritala, maritalb, dvrcdev, dvrcdeva), or has lived with a partner without being married
(lvgptne in rounds 1-4, lvgptnea from 5). Rounds 3 and 9 also ask the year of first living with a partner for three
months or more (lvptnyr), kept as `first_age`.
Education: low ISCED 0-2, medium 3-4, high 5+, from edulvla in rounds 1-4 and edulvlb from 5.
Ever lived with children (`child`): own, step-, adopted, foster or a partner's children live in the household now (chldhm in
rounds 1-8, the household grid rshipa2... from 2) or have done (chldhhe, asked of everyone else). `birth`: has given birth or
fathered a child (bthcld, rounds 3 and 9), for checking it.
Controls used by Sturm and Van Bavel 2024: `religious` (belongs to a religion, rlgblg), `outside` (born outside Europe,
brncntr and cntbrth) and `parents` (which parents have upper secondary education or more, edulvlfa/ma or edulvlfb/mb).
Where people live now: `with_parents` (no partner, and a parent or parent-in-law in the household grid, which round 1 lacks), `parent_home` (the same, partner or not),
`alone` (one-person household, hhmmb) and `child_home` (a child as in `child` in the household now).
Input (not tracked in git): data/eurostat/ess/*.zip (see sources/ess-integrated.yaml)
"""

import re
import zipfile

import numpy as np
import pandas as pd

from _common import DATA

REGIONS = {
    "Nordic": ["DK", "FI", "IS", "NO", "SE"],
    "Western": ["AT", "BE", "CH", "DE", "FR", "GB", "IE", "NL"],
    "Southern": ["CY", "ES", "GR", "HR", "IT", "PT", "SI"],
    "Eastern": ["BG", "CZ", "EE", "HU", "LT", "LV", "PL", "SK"],
}
EDU = ["Low", "Medium", "High"]
COLS = {"essround", "cntry", "gndr", "agea", "yrbrn", "inwyr", "inwyys", "pspwght", "edulvla", "edulvlb", "partner", "icpart1",
        "rshpsts", "marital", "maritala", "maritalb", "dvrcdev", "dvrcdeva", "lvgptne", "lvgptnea", "evlvptn",
        "lvptnyr", "edctn", "brncntr", "rlgblg", "cntbrth", "cntbrtha", "cntbrthb", "cntbrthc", "cntbrthd", "edulvlfa", "edulvlma",
        "edulvlfb", "edulvlmb", "chldhm", "chldhhe", "bthcld", "hhmmb"}
# Countries of birth counted as in Europe, with the codes for East Germany, the USSR, Czechoslovakia and Yugoslavia.
# Turkey and the Caucasus count as outside.
EUROPE = set("""AD AL AT AX BA BE BG BY CH CS CY CZ DE DK EE ES FI FO FR GB GG GI GR HR HU IE IM IS IT JE LI LT LU LV MC MD ME MK MT
NL NO PL PT RO RS RU SE SI SK SM SU UA VA XK YU 01 02 03 04 06 1000 2000 3000 4000 6000 39 150 151 154 155""".split())
PARENTS = ["Both low", "Father only", "Mother only", "Both", "Both unknown"]
# Codes meaning married, separated, divorced or widowed (or the civil-union equivalents), and never
MARRIED = {"marital": (range(1, 5), 5), "maritala": (range(1, 9), 9), "maritalb": (range(1, 6), 6)}


def one_round(path):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv"))
        d = pd.read_csv(z.open(name), usecols=lambda c: c in COLS or re.fullmatch(r"rshipa\d+", c), low_memory=False)
    col, cuts = ("edulvlb", [-1, 229, 499, 800]) if "edulvlb" in d else ("edulvla", [0, 2, 4, 5])
    d["edu"] = pd.cut(pd.to_numeric(d[col], errors="coerce"), cuts, labels=EDU).astype(object)
    if "partner" in d or "icpart1" in d:
        d["couple"] = d["partner" if "partner" in d else "icpart1"].map({1: 1.0, 2: 0.0})
    else:
        d["couple"] = d.rshpsts.map({**{v: 1.0 for v in range(1, 7)}, 66: 0.0})
    status = next(c for c in MARRIED if c in d)
    wed, never = MARRIED[status]
    lived = d["lvgptnea" if "lvgptnea" in d else "lvgptne"]
    divorced = d["dvrcdeva" if "dvrcdeva" in d else "dvrcdev"]
    yes = d.couple.eq(1) | d[status].isin(wed) | divorced.eq(1) | lived.eq(1)
    no = d.couple.eq(0) & d[status].eq(never) & lived.eq(2)
    d["ever"] = np.select([yes, no], [1.0, 0.0], np.nan)
    d.loc[d.couple.isna(), "ever"] = np.nan
    here = d[[c for c in d if c.startswith("rshipa")]].eq(2).any(axis=1) | (d.chldhm.eq(1) if "chldhm" in d else False)
    d["child"] = np.select([here | d.chldhhe.isin([1, 6]), d.chldhhe.eq(2)], [1.0, 0.0], np.nan)
    d["child_home"] = here.astype(float)
    d["alone"] = d.hhmmb.eq(1).astype(float).where(d.hhmmb.between(1, 60) & d.couple.notna())
    grid = d[[c for c in d if c.startswith("rshipa")]]
    if len(grid.columns):
        known = d.couple.eq(1) | d.hhmmb.eq(1) | grid.isin(range(1, 7)).any(axis=1)
        d["parent_home"] = grid.eq(3).any(axis=1).astype(float).where(known & d.couple.notna())
        d["with_parents"] = d.parent_home * d.couple.eq(0)
    if "bthcld" in d:
        d["birth"] = d.bthcld.map({1: 1.0, 2: 0.0})
    d["enrolled"] = d.edctn.eq(1)
    d["religious"] = d.rlgblg.map({1: 1.0, 2: 0.0})
    birth = d[next(c for c in d if c.startswith("cntbrth"))].astype(str).str.strip()
    birth = birth.where(~birth.isin(["66", "77", "88", "99", "6666", "7777", "8888", "9999", "65", "6500", "nan"]))
    d["outside"] = np.select([d.brncntr.eq(1), d.brncntr.eq(2) & birth.notna()], [0.0, (~birth.isin(EUROPE)).astype(float)], np.nan)
    f, m = (pd.cut(pd.to_numeric(d[c], errors="coerce"), cuts, labels=EDU).astype(object)
            for c in (("edulvlfb", "edulvlmb") if "edulvlfb" in d else ("edulvlfa", "edulvlma")))
    fh, mh = f.isin(EDU[1:]), m.isin(EDU[1:])
    d["parents"] = np.select([fh & mh, fh, mh, f.isna() & m.isna()], ["Both", "Father only", "Mother only", "Both unknown"], "Both low")
    if "lvptnyr" in d:
        d["first_age"] = d.lvptnyr.where(d.lvptnyr < 3000) - d.yrbrn.where(d.yrbrn < 3000)
        d["ever_3m"] = d.evlvptn.map({1: 1.0, 2: 0.0})
    return d


def load(lo=20, hi=45):
    paths = sorted((DATA / "ess").glob("*.zip"), key=lambda p: int(re.match(r"ESS(\d+)", p.name)[1]))
    keep = ["essround", "cntry", "gndr", "agea", "yrbrn", "pspwght", "edu", "couple", "ever", "enrolled", "religious", "outside", "parents", "first_age", "ever_3m", "child", "birth", "parent_home", "with_parents", "alone", "child_home"]
    d = pd.concat([one_round(p).query("@lo <= agea <= @hi").reindex(columns=keep) for p in paths], ignore_index=True)
    d["region"] = d.cntry.map({c: r for r, cs in REGIONS.items() for c in cs})
    d["sex"] = d.gndr.map({1: "Men", 2: "Women"})
    d = d[d.region.notna() & d.sex.notna()]
    return d.assign(yrbrn=d.yrbrn.where(d.yrbrn < 3000))
