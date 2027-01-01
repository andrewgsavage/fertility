"""Children of the NLSY79 women: childless women expecting no children, by birth year and age, up to women born in the 1990s.

Input: data_dir("NLSCYA")/nlscya_all_1979-2020.zip and its .sdf (common/nls.py).
Expected (more) children: every two years 1994-2020, of young adults. None is answer 2 at Q12-172 (to 2016) or 0 at Q12-174.
Childless: no first birth by the month of the interview. Intervals allow for sisters.
The mothers were born in 1957-64, so the older the daughter, the younger her mother was at her birth.

Outputs (analysis/NLSY/outputs/): nlscya_expect_none_by_year.html, nlscya_expect_none_by_birth.html, nlscya_childless_expectations.csv.
"""

import re

import pandas as pd
import plotly.graph_objects as go

import nlsy79_wanting_none as nlsy79
from common.hfd import age_to_int, read_hfd
from common.nls import read_columns, share
from common.paths import outputs_dir
from common.plotting import write_html
from common.smooth import noise_ratio, trend_traces

OUT = outputs_dir("NLSY")
ROUNDS = range(1994, 2021, 2)
COHORTS = [(1975, 1979), (1980, 1984), (1985, 1989), (1990, 1994), (1995, 1999)]
ONCE = ["CPUBID", "MPUBID", "CSEX", "CMOB", "CYRB", "C1DOB~M", "C1DOB~Y", "NUMKID", "LASTINTYR"]


def pick(name, year, title):
    if year == "XRND":
        return name if name in ONCE else None
    if name in ("Q12-172", "Q12-174"):
        return f"{name}|{year}"
    if re.fullmatch(r"AGEINT(\d\d|\d{4})", name):
        return f"age|{year}"
    if re.fullmatch(r"YA\d\dWEIGHT(_REVISED)?", name):
        return f"weight{'_rev' if 'REV' in name else ''}|{year}"
    if re.fullmatch(r"(Q-1C_|(SYMBOL!)?CURDATE~)[MY]", name) and title.startswith(("DATE OF CAPI INTERVIEW", "HOUSEHOLD RECORD - INTERVIEW DATE")):
        return f"{name[-1].lower()}|{year}"
    return None


def women():
    d = read_columns("NLSCYA", "nlscya_all_1979-2020", "childless_expectations.csv", pick)
    return d[(d.CSEX == 2) & (d.NUMKID >= 0)]


def long(d):
    """One row per woman and round she was interviewed in."""
    out = []
    for y in ROUNDS:
        sel, num = d.get(f"Q12-172|{y}"), d[f"Q12-174|{y}"]
        none = (num == 0) | (sel == 2 if sel is not None else False)
        asked = none | (num > 0)
        when = d[f"y|{y}"] * 12 + d[f"m|{y}"]
        yy, mm = d["C1DOB~Y"], d["C1DOB~M"]
        first = (yy * 12 + mm.where(mm > 0, 7)).where(yy > 0)
        kid = (first <= when).astype(float).where((d.NUMKID == 0) | (yy > 0))
        w = d.get(f"weight_rev|{y}", d[f"weight|{y}"])
        out.append(pd.DataFrame(dict(id=d.CPUBID, year=y, birth=d.CYRB, mother=d.MPUBID, age=d[f"age|{y}"], weight=w, stratum=1, psu=d.MPUBID,
                                     childless=1 - kid, none=none.astype(float).where(asked), unsure=((num == -2) | (sel == -2 if sel is not None else False)).astype(float),
                                     ok=d[f"y|{y}"] > 0)))
    t = pd.concat(out, ignore_index=True)
    return t[t.ok & (t.age > 0) & (t.weight > 0) & t.childless.notna()]


def main():
    d = women()
    t = long(d)
    print(t.groupby("year").agg(n=("id", "size"), lo=("age", "min"), hi=("age", "max"), childless=("childless", "mean"), asked=("none", "count")).T.round(2).to_string())
    rows = []
    for lo, hi in COHORTS:  # only ages that every birth year in the group has reached
        c = t[t.birth.between(lo, hi)]
        for a in range(18, 40, 3):
            g = c[c.age.between(a, a + 2)].sort_values("year")
            e = g[(g.childless == 1) & g.none.notna()]
            if e.id.nunique() >= 50 and a + 2 <= 2020 - lo - 2:
                rows.append((f"{lo}–{hi}", f"{a}–{a + 2}", "childless", *share(g, "childless")))
                rows.append((f"{lo}–{hi}", f"{a}–{a + 2}", "none", *share(e, "none")))
    s = pd.DataFrame(rows, columns=["born", "ages", "measure", "value", "low", "high", "women"])
    e = t[(t.childless == 1) & t.none.notna()]
    bands = (("18–23", 18, 23, "#1f77b4", 2000), ("24–29", 24, 29, "#d62728", 2004))
    fig = nlsy79.figure("United States: childless women who expect no children, by year", "Survey year", "% of childless women", 30)
    for name, lo, hi, color, start in bands:
        v = [(y, *share(e[(e.year == y) & e.age.between(lo, hi)], "none")) for y in range(start, 2021, 2)]
        x, y = [i[0] for i in v], [i[1] for i in v]
        print(name, "noise against range", round(noise_ratio(x, y), 2), "against axis", round(noise_ratio(x, y, span=30), 3))
        fig.add_traces(trend_traces(x, y, name="Aged " + name, color=color, hovertemplate="Aged " + name + ", %{x}: %{y}%<extra></extra>"))
        rows += [(str(i[0]), name, "none, by year", *i[1:]) for i in v]
    write_html(fig, OUT / "nlscya_expect_none_by_year.html")
    fig = nlsy79.figure("United States: childless women who expect no children, by birth year", "Age", "% of childless women", 40)
    for (lo, hi), color in zip(COHORTS[1:], ("#7f7f7f", "#1f77b4", "#ff7f0e", "#d62728")):
        b = [(r[1], *r[3:]) for r in rows if r[0] == f"{lo}–{hi}" and r[2] == "none" and r[1] <= "30–32"]
        nlsy79.points(fig, b, f"Born {lo}–{hi}", color)
    write_html(fig, OUT / "nlscya_expect_none_by_birth.html")

    # answer at 18-26 and childlessness 10-14 years later, beside women born 1957-64
    both = nlsy79.long(nlsy79.women())
    for who, x, first, end in (("born 1980–90", t, (2006, 2008), (2018, 2020)), ("born 1957–64", both[both.childless.notna()], (1984, 1985), (1996, 1998))):
        a = x[x.year.isin(first) & (x.childless == 1) & x.none.notna() & x.age.between(18, 26)].sort_values("year").drop_duplicates("id").set_index("id").none
        z = x[x.year.isin(end) & x.id.isin(a.index)].sort_values("year").drop_duplicates("id", keep="last")
        rows += [(who, "18–26", f"still childless, had expected {n}", *share(z[z.id.map(a) == v], "childless")) for v, n in ((1, "none"), (0, "children"))]

    # the rise at 18-23 among daughters of mothers of the same age
    m = nlsy79.women().set_index("CASEID")["age|1979"]
    k = e[e.age.between(18, 23)].assign(mother_age=lambda q: q.birth - 1979 + q.mother.map(m))
    for lo, hi in ((24, 29), (30, 35)):
        q = k[k.mother_age.between(lo, hi)]
        print("mother", lo, hi, {n: share(q[q.year.between(a, b)], "none") for n, a, b in (("2004-12", 2004, 2012), ("2016-20", 2016, 2020))})
    rows += [(n, "18–23", "none, pooled", *share(k[k.year.between(a, b)], "none")) for n, a, b in (("2004–12", 2004, 2012), ("2016–20", 2016, 2020))]
    s = pd.DataFrame(rows, columns=["born", "ages", "measure", "value", "low", "high", "women"])
    print(s[~s.measure.isin(["none", "childless"])].to_string())
    s.to_csv(OUT / "nlscya_childless_expectations.csv", index=False, encoding="utf-8", lineterminator="\n")
    s["txt"] = s.value.astype(str) + " (" + s.low.astype(str) + "-" + s.high.astype(str) + ") n" + s.women.astype(str)
    for m in ("none", "childless"):
        print(m); print(s[s.measure == m].pivot(index="ages", columns="born", values="txt").to_string())

    h = read_hfd("ccfrVHbo.txt", ["code", "cohort", "age", "all", "first", "b2", "b3", "b4", "b5"])
    h["age"] = age_to_int(h.age)
    h = h[h.code == "USA"].set_index(["cohort", "age"])["first"]
    print("birth records, childless at exact ages 20, 23, 26, 29, 32, 35")
    for lo, hi in COHORTS:
        print(lo, [round(float(100 * (1 - pd.Series([h.get((c, a), float("nan")) for c in range(lo, hi + 1)]).mean())), 1) for a in (20, 23, 26, 29, 32, 35)])
    print("mother's age at birth, by birth year group", {f"{lo}": round(float((t[t.birth.between(lo, hi)].birth.mean())), 1) for lo, hi in COHORTS})
    old = nlsy79.long(nlsy79.women())
    for a in range(18, 36, 3):
        g = old[(old.childless == 1) & old.age.between(a, a + 2) & old.none.notna()]
        print("born 1957-64", a, share(g, "none"))


if __name__ == "__main__":
    main()
