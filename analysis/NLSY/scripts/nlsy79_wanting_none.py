"""US women born 1957-64: how many children they wanted in 1979 and 1982, what they expected later, and whether they had any.

Input: data_dir("NLSY79")/nlsy79_all_1979-2022.zip and its .sdf (common/nls.py).
Wanted: "How many children do you want to have?" (1979, ages 14-22) and "... altogether?" (1982, ages 17-25), asked of everyone.
Expected (more) children: most rounds from 1979 to 2012. Children ever born: NUMKID. Outcome: last interview at 44 or older.
Intervals allow for sisters in the same household; the public file has no sampling areas.

Outputs (analysis/NLSY/outputs/): nlsy79_expectations.html, nlsy79_wanted_none.html,
nlsy79_expected_none_had_child.html, nlsy79_wanting_none.csv.
"""

import re

import pandas as pd
import plotly.graph_objects as go

from common.nls import read_columns, share
from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("NLSY")


def pick(name, year, title):
    if name in ("CASEID", "SAMPLE_SEX", "SAMPLE_ID", "HHID") and year == "1979":
        return name
    if name == "FER-1B" and year in ("1979", "1982"):
        return f"want|{year}"
    if name in ("AGEATINT", "SAMPWEIGHT"):
        return f"{'age' if name == 'AGEATINT' else 'weight'}|{year}"
    if re.fullmatch(r"NUMKID\d\d", name) and not (name == "NUMKID80"):
        return f"kids|{year}"
    if re.search(r"TOTAL NUMBER OF CHILDREN (FEMALE )?R EXPECTS TO HAVE", title) and "HAS CHILDREN" not in title:
        return f"expect|{year}"
    return None


def women():
    d = read_columns("NLSY79", "nlsy79_all_1979-2022", "wanting_none.csv", pick)
    return d[d.SAMPLE_SEX == 2]


def long(d):
    """One row per woman and round she was interviewed in."""
    years = sorted({int(c.split("|")[1]) for c in d if "|" in c})
    none = pd.Series(-4, index=d.index)
    t = pd.concat([pd.DataFrame(dict(id=d.CASEID, year=y, stratum=1, psu=d.HHID, age=d.get(f"age|{y}", none), weight=d.get(f"weight|{y}", none),
                                     kids=d.get(f"kids|{y}", none), expect=d.get(f"expect|{y}", none))) for y in years])
    t = t[(t.age > 0) & (t.weight > 0)]
    t["childless"] = (t.kids == 0).astype(float).where(t.kids >= 0)
    t["none"] = (t.expect == 0).astype(float).where(t.expect >= 0)
    return t


def figure(title, xtitle, ytitle, top):
    fig = go.Figure()
    fig.update_layout(template="plotly_white", title=title, hovermode="closest", margin=dict(t=60, b=110),
                      legend=dict(orientation="h", x=0, y=-0.18))
    fig.update_yaxes(title_text=ytitle, range=[0, top])
    fig.update_xaxes(title_text=xtitle)
    return fig


def points(fig, bands, name, color, mode="lines+markers"):
    """bands: (age band, estimate, low, high, women)."""
    x, y, lo, hi, _ = zip(*bands)
    fig.add_trace(go.Scatter(x=x, y=y, name=name, mode=mode, line=dict(color=color, width=2.5), marker_size=9,
                             error_y=dict(type="data", array=[h - v for h, v in zip(hi, y)], arrayminus=[v - w for w, v in zip(lo, y)],
                                          thickness=1.2, width=4), hovertemplate=name + ", %{x}: %{y}%<extra></extra>"))


def main():
    d = women()
    t = long(d)
    print(t.groupby("year").agg(n=("id", "size"), age=("age", "median"), kids=("childless", "count"), exp=("none", "count")).T.to_string())
    rows = []

    # as in Rybinska and Morgan 2019, table 4, whose figures are lower: these are weighted and match birth records better
    for a in (24, 30, 34, 40, 46):
        g = t[t.childless.notna() & t.age.between(a - 1, a + 1)].assign(gap=lambda x: (x.age - a).abs())
        rows.append(("childless", f"at {a}", *share(g.sort_values("gap").drop_duplicates("id"), "childless")))
        g = g[(g.childless == 1) & g.none.notna()].sort_values("gap").drop_duplicates("id")
        if len(g):
            rows.append(("expecting none, of childless", f"at {a}", *share(g, "none")))

    # wanted when young -> outcome at 44+
    last = t[(t.age >= 44) & t.childless.notna()].sort_values("year").drop_duplicates("id", keep="last").set_index("id")
    w = d.set_index("CASEID")
    later = t[(t.childless == 1) & t.none.notna()]
    for y in (1979, 1982):
        want = w[f"want|{y}"].reindex(last.index)
        exp = w[f"expect|{y}"].reindex(last.index)
        first = w["kids|1982"].reindex(last.index) == 0  # no child by 1982
        base = last.assign(want=(want == 0).astype(float).where(want >= 0), exp=(exp == 0).astype(float).where(exp >= 0))[first].reset_index()
        rows.append((f"wanted none, {y}", "of women childless in 1982", *share(base, "want")))
        rows.append((f"expected none, {y}", "of women childless in 1982", *share(base, "exp")))
        for v, n in ((1, "none"), (0, "children")):
            rows.append(("childless at 44+", f"wanted {n}, {y}", *share(base[base.want == v], "childless")))
            rows.append(("childless at 44+", f"expected {n}, {y}", *share(base[base.exp == v], "childless")))
        for a, b, n in ((1, 1, "wanted none, expected none"), (1, 0, "wanted none, expected children"), (0, 1, "wanted children, expected none"),
                        (0, 0, "wanted children, expected children")):
            g = base[(base.want == a) & (base.exp == b)]
            rows.append(("childless at 44+", f"{n}, {y}", *share(g, "childless")))
        for c, n in ((1, "of women childless at 44+"), (0, "of women with children by 44+")):
            rows.append((f"wanted none, {y}", n, *share(base[base.childless == c], "want")))
            rows.append((f"expected none, {y}", n, *share(base[base.childless == c], "exp")))
        for a in (30, 34, 40):
            g = later[later.age.between(a - 1, a + 1) & (later.none == 1)].drop_duplicates("id")
            x = w[f"want|{y}"].reindex(g.id).values
            g = g.assign(want=x).query("want >= 0").assign(want=lambda q: (q.want == 0).astype(float))
            rows.append((f"wanted none, {y}", f"of childless women expecting none at {a}", *share(g, "want")))
        if y == 1979:
            g = base.merge(w[["want|1982"]], left_on="id", right_index=True)
            g = g[(g["want|1982"] >= 0) & (g.want == 1)].assign(still=lambda q: (q["want|1982"] == 0).astype(float))
            rows.append(("still wanted none in 1982", "of those who wanted none in 1979", *share(g, "still")))

    # answer at one age, outcome 12-14 years later: same spans as NLSY97 (2009 to 2023) and the 1970 British Cohort Study (30 to 42)
    for name, ages, outcome in (("24-30, 14 years later", (1988, 24, 30), (2002, 0, 99)), ("29-31, at 41-43", (None, 29, 31), (None, 41, 43))):
        def rnd(x, spec):
            y, lo, hi = spec
            return x[x.age.between(lo, hi) & ((x.year == y) if y else True)]
        g = rnd(later, ages).sort_values("year").drop_duplicates("id").set_index("id").none
        o = rnd(t[t.childless.notna()], outcome).sort_values("year").drop_duplicates("id", keep="last")
        o = o[o.id.isin(g.index)].assign(first=lambda x: x.id.map(g))
        rows.append(("expecting none, of childless", name, *share(o, "first")))
        for v, n in ((1, "expected none"), (0, "expected children")):
            rows.append(("still childless", f"{n} at {name}", *share(o[o["first"] == v], "childless")))

    # all women, by age: no children, and no children and expecting none. Only rounds that asked what women expected
    asked = t[t.childless.notna() & t.year.isin(later.year.unique())]
    asked = asked.assign(both=((asked.childless == 1) & (asked.none == 1)).astype(float).where((asked.childless == 0) | asked.none.notna()))
    bands = [(f"{a}–{a + 2}", asked[asked.age.between(a, a + 2)]) for a in range(24, 48, 3)]
    fig = figure("United States: women born 1957–64 with no children, by age", "Age", "% of all women", 60)
    for name, col, color in (("No children yet", "childless", "#1f77b4"), ("No children and expecting none", "both", "#d62728")):
        b = [(n, *share(g, col)) for n, g in bands]
        points(fig, b, name, color)
        rows += [(f"{name}, all women", *v) for v in b]
    write_html(fig, OUT / "nlsy79_expectations.html")

    # wanted in 1982, by age then
    base = last.assign(want=w["want|1982"], then=w["age|1982"], first=w["kids|1982"]).reset_index().query("first == 0")
    bars = []
    for name, keep in (("Wanted children", base.want > 0), ("Wanted none", base.want == 0)):
        bars.append((name, *share(base[keep], "childless")))
        rows += [(f"childless at 44+, {name.lower()} in 1982", f"{a}–{a + 2}", *share(base[keep & base.then.between(a, a + 2)], "childless"))
                 for a in (17, 20, 23)]
    y, x, lo, hi, _ = zip(*bars)
    fig = go.Figure(go.Bar(x=x, y=y, orientation="h", marker_color=["#1f77b4", "#d62728"], width=0.55,
                           error_x=dict(type="data", array=[h - v for h, v in zip(hi, x)], arrayminus=[v - w for w, v in zip(lo, x)],
                                        thickness=1.2, width=4), hovertemplate="%{y}: %{x}% still childless<extra></extra>"))
    fig.update_layout(template="plotly_white", margin=dict(t=80, l=140, b=60),
                      title="US women with no children at 17–25: how many never had one,<br>by what they said they wanted in 1982")
    fig.update_xaxes(title_text="% still childless at 44 or older", range=[0, 100])
    write_html(fig, OUT / "nlsy79_wanted_none.html")
    ever = base[base.want >= 0].assign(none=lambda x: (x.want == 0).astype(float))
    rows += [("wanted none in 1982", f"{a}–{a + 2}", *share(ever[ever.then.between(a, a + 2)], "none")) for a in (17, 20, 23)]

    # had a child by 44+, by what she expected while childless at each age
    e = later[later.id.isin(last.index)].sort_values("year")
    e = e.assign(child=1 - e.id.map(last.childless))
    fig = figure("United States: childless women who later had a child, by what they expected", "Age when asked", "% who had a child by 44 or older", 100)
    for name, v, color in (("Expected children", 0, "#1f77b4"), ("Expected none", 1, "#d62728")):
        b = []
        for a in range(18, 42, 3):
            g = e[e.age.between(a, a + 2)].drop_duplicates("id")
            b.append((f"{a}–{a + 2}", *share(g[g.none == v], "child")))
        points(fig, b, name, color)
        rows += [(f"had a child by 44+, {name.lower()}", *x) for x in b]
    write_html(fig, OUT / "nlsy79_expected_none_had_child.html")
    every = last.reset_index().assign(child=lambda x: 1 - x.childless, ever=lambda x: x.id.isin(e[e.none == 1].id).astype(float))
    rows += [("ever expected none", "all women", *share(every, "ever")), ("ever expected none", "mothers", *share(every[every.child == 1], "ever")),
             ("had a child by 44+", "ever expected none", *share(every[every.ever == 1], "child"))]
    before = e[(e.child == 1) & e.id.isin(e[e.none == 1].id)].drop_duplicates("id", keep="last")
    rows.append(("last answer before the child was none", "mothers who ever expected none", *share(before, "none")))

    s = pd.DataFrame(rows, columns=["measure", "group", "value", "low", "high", "women"])
    s.to_csv(OUT / "nlsy79_wanting_none.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(s.to_string())


if __name__ == "__main__":
    main()
