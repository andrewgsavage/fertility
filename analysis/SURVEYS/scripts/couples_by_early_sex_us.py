"""US: did fewer teenage relationships lead to fewer couples? NSFG, women and men.

  status:  living with a partner / a partner in the past year but not living with one / no partner in the past year,
           by age and survey period
  unions:  first moved in with a partner or married by 20, 22 and 25, by birth cohort
  link:    the same by whether first sex was before 18, by birth cohort, with the change in the total split into
           fewer early starters and a change within each group

Partners are opposite-sex, sexual partners. Interviews were face to face to 2019; 2022-23 and 2024-25 (mostly web) are kept apart.
Intervals: Rao-Wu bootstrap of sampling units, as in sex_cohorts_us.py.

Inputs: data_dir("SURVEYS")/nsfg (see nsfg_measures.py).
Output: analysis/SURVEYS/outputs/couples_by_early_sex_us.csv
Run from the repo root: pixi run python analysis/SURVEYS/scripts/couples_by_early_sex_us.py
"""

import numpy as np
import pandas as pd
from nsfg_measures import WAVES, read
from sex_cohorts_us import NEW, replicate_weights

from common.paths import outputs_dir

REPS = 200
NEW_WAVES = {NEW: WAVES[NEW], "2024-2025": ("NSFG_2024_2025_FemRespPUFData.sas7bdat", None,
                                            "NSFG_2024_2025_MaleRespPUFData.sas7bdat", None, "wgt2024_2025")}
PERIODS = {**WAVES, **NEW_WAVES}
MODE = {1: "in person", 2: "web"}
STATUS = ("living with a partner", "partner, not living together", "no partner in the past year")


def year_of(s):
    """First union dates are century months to 2013-15 and calendar years after; both to decimal years."""
    s = s.where(s < 9000)
    return np.where(s > 1900, s + 0.5, 1900 + (s - 0.5) / 12)


def load():
    out = []
    for period, (fd, fs, md, ms, w) in PERIODS.items():
        for sex, dat, dct in (("Women", fd, fs), ("Men", md, ms)):
            st, psu = ("vest", "vecl") if period in NEW_WAVES else (
                "sest", "secu_r" if (period, sex) == ("2002", "Women") else "secu")
            d = read(dat, dct, ["ager", "hadsex", "vry1stag", "parts1yr", "rmarital", "cohab1", "mardat01", "cmintvw",
                                w, st, psu] + (["ftfmode"] if period in NEW_WAVES else [])).rename(columns={w: "w", st: "st", psu: "psu"})
            d["iy"] = 1900 + (d.cmintvw - 0.5) / 12
            d["birth"] = d.iy - d.ager - 0.5
            first = pd.DataFrame({"a": year_of(d.cohab1), "b": year_of(d.mardat01)}).min(axis=1)
            d["union_age"] = first - d.birth
            d["mode"] = d.ftfmode.map(MODE) if period in NEW_WAVES else "in person"
            out.append(d.assign(period=period, sex=sex))
    d = pd.concat(out, ignore_index=True)
    d["cohort"] = (np.floor(d.birth) // 5 * 5).astype(int)
    d["together"] = d.rmarital.isin([1, 2])
    parts = d.parts1yr.where(d.parts1yr < 90).mask(d.hadsex == 2, 0)
    d["status"] = np.select([d.together, parts > 0, parts == 0], STATUS, default="")
    age1 = d.vry1stag.where(d.vry1stag < 90)
    d["early"] = np.where(d.hadsex == 2, 0.0, np.where(age1.notna(), (age1 < 18).astype(float), np.nan))
    return d


def cells(d):
    """{key: (0/1 values, rows)}: every estimate is a weighted mean of values over rows."""
    e = {}
    age, sex, per, ea = (d[c].to_numpy() for c in ("ager", "sex", "period", "early"))
    status, mode = d.status.to_numpy(), d["mode"].to_numpy()
    several = ((d.parts1yr > 1) & (d.parts1yr < 90)).to_numpy().astype(float)
    for s in ("Women", "Men"):
        for p in PERIODS:
            for m in ("all", "in person", "web") if p in NEW_WAVES else ("all",):
                for lo, hi in ((18, 19), (20, 24), (25, 29)):
                    i = np.flatnonzero((sex == s) & (per == p) & (age >= lo) & (age <= hi) & (status != "")
                                       & ((mode == m) | (m == "all")))
                    name = p if m == "all" else f"{p} {m}"
                    for k in STATUS:
                        e["status", s, f"{lo}-{hi}", name, k] = ((status == k).astype(float), i)
                    e["status", s, f"{lo}-{hi}", name, "two or more partners in the past year"] = (several, i)
        for by in (20, 22, 25):
            u = (d.union_age < by).to_numpy().astype(float)
            for c in range(1965, 2000, 5):
                i = np.flatnonzero((sex == s) & ~np.isin(per, list(NEW_WAVES)) & (age >= by)
                                   & (d.cohort == c).to_numpy() & ~np.isnan(ea))
                if len(i) < 200:
                    continue
                e["union", s, by, c, "all"] = (u, i)
                e["union", s, by, c, "share early"] = (ea, i)
                e["union", s, by, c, "first sex before 18"] = (u, i[ea[i] == 1])
                e["union", s, by, c, "later or never"] = (u, i[ea[i] == 0])
    return e


def estimates(e, w):
    return {k: (100 * np.average(v[i], weights=w[i]) if len(i) and w[i].sum() else np.nan, len(i))
            for k, (v, i) in e.items()}


def main():
    d = load()
    e = cells(d)
    base = estimates(e, d.w.to_numpy())
    rng = np.random.default_rng(1)
    reps = [estimates(e, replicate_weights(d, rng)) for _ in range(REPS)]
    rows = []
    for k, (v, n) in base.items():
        r = np.array([x[k][0] for x in reps if k in x])
        rows.append([*k, v, *np.nanpercentile(r, [2.5, 97.5]), n])
    t = pd.DataFrame(rows, columns=["table", "sex", "age", "group", "measure", "value", "lo", "hi", "n"])
    t.round(1).to_csv(outputs_dir("SURVEYS") / "couples_by_early_sex_us.csv", index=False, lineterminator="\n")
    pd.set_option("display.width", 220)
    t["txt"] = t.value.map("{:.0f}".format) + " (" + t.lo.map("{:.0f}".format) + "-" + t.hi.map("{:.0f}".format) + ")"
    print(t[t.table == "status"].pivot(index=["sex", "age", "measure"], columns="group", values="txt").to_string())
    u = t[t.table == "union"]
    print(u.pivot(index=["sex", "age", "group"], columns="measure", values="txt").to_string())
    print(u[u.measure == "all"].pivot(index=["sex", "age"], columns="group", values="n").to_string())
    def split(x, s, by, a, b):
        g = lambda c, m: x["union", s, by, c, m][0] / 100
        E, L = "first sex before 18", "later or never"
        dp = g(b, "share early") - g(a, "share early")
        fewer = dp * ((g(a, E) + g(b, E)) / 2 - (g(a, L) + g(b, L)) / 2)
        return 100 * (g(b, "all") - g(a, "all")), 100 * fewer
    for s in ("Women", "Men"):
        for by, a, b in ((20, 1980, 1995), (22, 1980, 1995), (25, 1980, 1990)):
            if ("union", s, by, b, "all") not in base: continue
            r = np.array([split(x, s, by, a, b) for x in reps])
            print(s, by, a, "to", b, "change, of which fewer early starters:", np.round(split(base, s, by, a, b), 1), np.round(np.percentile(r, [2.5, 97.5], axis=0).T, 1).tolist())


if __name__ == "__main__":
    main()
