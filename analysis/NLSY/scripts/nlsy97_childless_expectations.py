"""Do childless US women born 1980-84 expect children? NLSY97, beside women born 1957-64 in the NLSY79.

Input: data_dir("NLSY97")/nlsy97_all_1997-2023.zip from https://nlsinfo.org/accessing-data-cohorts (475 MB, 8 GB unpacked, so it is
read from the zip). The columns used are kept in data_dir("NLSY97")/childless_expectations.csv; delete it to read the zip again.

Expected children: YFER-4863, asked of everyone in 2009, 2015, 2019 and 2023, and in 2010 and 2011 of those missed before (used for
the 2009 answer). Childless: no biological children, by the created child counts (2009-2015) or the child ID list (2019, 2023).
Intervals: linearised, with the survey's strata and sampling units, on the logit scale.

Outputs (analysis/NLSY/outputs/): nlsy_expect_none_by_age.html, nlsy_childless_by_age.html, nlsy_childless_paths.html,
nlsy97_childless_expectations.csv.
"""

import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import nlsy79_wanting_none as nlsy79
from common.hfd import age_to_int, read_hfd
from common.nls import read_columns, share
from common.paths import outputs_dir
from common.plot_colors import cohort_color
from common.plotting import write_html

STEM = "nlsy97_all_1997-2023"
OUT = outputs_dir("NLSY")
ROUNDS = [2009, 2015, 2019, 2023]
YEARS = [2009, 2010, 2011, 2015, 2019, 2023]
KEEP_ONCE = ["PUBID", "KEY!SEX", "KEY!BDATE_Y", "VSTRAT", "VPSU"]
KEEP = ["CV_AGE_INT_DATE", "CV_BIO_CHILD_HH", "CV_BIO_CHILD_NR", "CV_CHILD_BIOCHILD_ID.01", "SAMPLING_WEIGHT_CC", "YFER-4863"]
OLD, NEW = "Born 1957–64", "Born 1980–84"
COLOR = {OLD: cohort_color("1957-64"), NEW: cohort_color("1980-84")}
PATHS = ["Expected none every time", "Expected children, then none", "Went back and forth", "Expected children every time"]


def extract():
    return read_columns("NLSY97", STEM, "childless_expectations.csv", lambda name, year, title: name if name in KEEP_ONCE and year == "1997"
                        else f"{name}|{year}" if name in KEEP and year in map(str, YEARS) else None)


def childless(d, y):
    """1 if no biological child, 0 if any, missing if not interviewed."""
    if y >= 2019:
        ids = d[f"CV_CHILD_BIOCHILD_ID.01|{y}"]
        return (ids == -4).astype(float).where(~ids.isin([-5, -3]))
    hh, nr = d[f"CV_BIO_CHILD_HH|{y}"], d[f"CV_BIO_CHILD_NR|{y}"]
    return ((hh.clip(lower=0) + nr.clip(lower=0)) == 0).astype(float).where(~hh.isin([-5, -3]) & (nr != -3))


def long(d):
    """One row per woman and round, with the 2010 and 2011 catch-up answers as their own rounds."""
    out = []
    for y in YEARS:
        e = d[f"YFER-4863|{y}"]
        t = pd.DataFrame(dict(id=d.PUBID, year=y, birth=d["KEY!BDATE_Y"], age=d[f"CV_AGE_INT_DATE|{y}"], stratum=d.VSTRAT, psu=d.VPSU,
                              weight=d[f"SAMPLING_WEIGHT_CC|{y}"], childless=childless(d, y),
                              none=(e == 0).astype(float).where(e >= 0), unsure=(e == -2).astype(float).where(e.isin([-2]) | (e >= 0))))
        out.append(t if y in ROUNDS else t[e.ne(-4)])
    t = pd.concat(out, ignore_index=True)
    return t[t.childless.notna() & (t.weight > 0)]


def paths(t):
    """Women childless in 2023 with an answer around 2009 and in each later round, by the order of their answers."""
    t = t.assign(round=t.year.where(t.year > 2011, 2009))
    a = t[t.none.notna()].drop_duplicates(["id", "round"], keep="first").pivot(index="id", columns="round", values="none")
    last = t[(t.year == 2023) & (t.childless == 1)].set_index("id")
    a = a.reindex(last.index).dropna()

    def name(r):
        s = "".join(str(int(v)) for v in r)
        if s == "1111":
            return PATHS[0]
        return PATHS[3] if s == "0000" else PATHS[1] if re.fullmatch("0+1+", s) else PATHS[2]

    a["path"] = a[ROUNDS].apply(name, axis=1)
    b = last.loc[a.index].reset_index()
    return [(p, *share(b.assign(x=(a.path.values == p).astype(float)), "x")) for p in PATHS], a


def by_age(t, last, rounds=None):
    """Three-year age bands, combining survey rounds."""
    rows = []
    for lo in range(24, last, 3):
        g = t[t.age.between(lo, lo + 2)]
        kids = g[g.year.isin(rounds)] if rounds else g
        for m, b in (("childless", kids), ("none", g[g.childless == 1]), ("unsure", g[g.childless == 1])):
            if m in b:
                rows.append((m, f"{lo}–{lo + 2}", lo + 1, *share(b, m)))
    return rows


STACK = [("No children, expecting none", "#d62728"), ("No children, expecting children or don't know", "#1f77b4"), ("Has children", "#d9d9d9")]


def stack(t, last):
    """Share of all women in each group of STACK by age, over women who have children or answered the question."""
    rows = []
    for lo in range(24, last, 3):
        g = t[t.age.between(lo, lo + 2) & ((t.childless == 0) | t.unsure.notna())]
        none = (g.childless == 1) & (g.none == 1)
        for (name, _), x in zip(STACK, (none, (g.childless == 1) & ~none, g.childless == 0)):
            rows.append((name, f"{lo}–{lo + 2}", lo + 1, *share(g.assign(x=x.astype(float)), "x")))
    return rows


def stack_figure(s):
    fig = make_subplots(1, 2, subplot_titles=(OLD, NEW), shared_yaxes=True, horizontal_spacing=0.04)
    for col, born in enumerate((OLD, NEW), 1):
        for name, color in STACK:
            g = s[(s.born == born) & (s.measure == name)]
            fig.add_trace(go.Scatter(x=g.mid, y=g.value, name=name, legendgroup=name, showlegend=col == 1, mode="lines", stackgroup="all",
                                     line=dict(color=color, width=1), text=g.ages, hovertemplate=name + ", %{text}: %{y}%<extra></extra>"), 1, col)
    fig.update_layout(template="plotly_white", title="United States: women by children and expectations, by age", margin=dict(t=90, b=110),
                      legend=dict(orientation="h", x=0, y=-0.18))
    fig.update_xaxes(title_text="Age", range=[25, 46], dtick=5)
    fig.update_yaxes(range=[0, 100])
    fig.update_yaxes(title_text="% of all women", col=1)
    return fig


def by_age_figure(s, title, ytitle, top):
    fig = nlsy79.figure(title, "Age", ytitle, top)
    for name in (OLD, NEW):
        g = s[s.born == name]
        fig.add_trace(go.Scatter(x=g.mid, y=g.value, name=name, mode="lines+markers", line=dict(color=COLOR[name], width=2.5), text=g.ages,
                                 error_y=dict(type="data", array=g.high - g.value, arrayminus=g.value - g.low, thickness=1.2, width=4),
                                 hovertemplate=name + ", %{text}: %{y}%<extra></extra>"))
    return fig


def main():
    d = extract()
    d = d[d["KEY!SEX"] == 2]
    t = long(d)
    rows = by_age(t, 45, ROUNDS)
    for y in ROUNDS:
        g = t[t.year == y]
        rows += [(f"{m}, {y}", "", y, *share(b, m)) for m, b in (("childless", g), ("none", g[g.childless == 1]))]
    cols = ["measure", "ages", "mid", "value", "low", "high", "women"]
    s = pd.concat([pd.DataFrame(rows, columns=cols).assign(born=NEW),
                   pd.DataFrame(by_age(nlsy79.long(nlsy79.women()), 48), columns=cols).assign(born=OLD)])

    # first answer at 29-31, with "don't know" in the base, as the UK's 1970 cohort study reports it at 30
    old = nlsy79.long(nlsy79.women())
    old["unsure"] = (old.expect == -2).astype(float).where((old.expect >= 0) | (old.expect == -2))
    for born, x in ((OLD, old), (NEW, t)):
        x = x[(x.childless == 1) & x.age.between(29, 31) & x.unsure.notna()].sort_values("year").drop_duplicates("id")
        x = x.assign(none=x.none.fillna(0))
        s = pd.concat([s, pd.DataFrame([(f"first answer, {m}", "29–31", 30, *share(x, m)) for m in ("none", "unsure")], columns=cols).assign(born=born)])

    asked = old.expect.groupby(old.year).transform(lambda e: (e >= 0).any())
    s = pd.concat([s, pd.DataFrame(stack(old[asked & old.childless.notna()], 48), columns=cols).assign(born=OLD),
                   pd.DataFrame(stack(t[t.year.isin(ROUNDS)], 45), columns=cols).assign(born=NEW)])
    write_html(stack_figure(s), OUT / "nlsy_children_and_expectations.html")

    p, answers = paths(t)
    s = pd.concat([s, pd.DataFrame([("path", n, None, *v) for n, *v in p], columns=cols).assign(born=NEW)])
    first = t[(t.year <= 2011) & (t.childless == 1) & t.none.notna()].drop_duplicates("id").set_index("id").none
    end = t[t.year == 2023]
    end = end[end.id.isin(first.index)].assign(first=lambda x: x.id.map(first))
    s = pd.concat([s, pd.DataFrame([("still childless in 2023", n, None, *share(end[end["first"] == v], "childless"))
                                    for v, n in ((1, "expected none in 2009–11"), (0, "expected children in 2009–11"))], columns=cols).assign(born=NEW)])
    f = t[(t.childless == 1) & t.none.notna()].assign(round=lambda x: x.year.where(x.year > 2011, 2009)).drop_duplicates(["id", "round"])
    f = f.assign(child=1 - f.id.map(t[t.year == 2023].set_index("id").childless))
    s = pd.concat([s, pd.DataFrame([(f"had a child by 2023, expected {n}", str(y), None, *share(f[(f["round"] == y) & (f.none == v)], "child"))
                                    for y in ROUNDS[:-1] for v, n in ((1, "none"), (0, "children"))], columns=cols).assign(born=NEW)])
    s.to_csv(OUT / "nlsy97_childless_expectations.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(s.to_string())

    write_html(by_age_figure(s[s.measure == "none"], "United States: childless women who expect no children, by age",
                             "% of childless women", 100), OUT / "nlsy_expect_none_by_age.html")
    write_html(by_age_figure(s[s.measure == "childless"], "United States: women with no children, by age", "% of women", 60),
               OUT / "nlsy_childless_by_age.html")
    q = s[s.measure == "path"].iloc[::-1]
    fig = go.Figure(go.Bar(x=q.value, y=q.ages, orientation="h", marker_color=COLOR[NEW],
                           error_x=dict(type="data", array=q.high - q.value, arrayminus=q.value - q.low, thickness=1.2, width=4),
                           hovertemplate="%{y}: %{x}%<extra></extra>"))
    fig.update_layout(template="plotly_white", margin=dict(t=60, l=210, b=60),
                      title="United States: women childless at 38–44, by their answers since 2009")
    fig.update_xaxes(title_text="% of women born 1980–84 still childless in 2023", range=[0, 60])
    write_html(fig, OUT / "nlsy_childless_paths.html")

    # checks: birth records by birth year; children later missing; whether women who dropped out were more often mothers
    h = read_hfd("ccfrVHbo.txt", ["code", "cohort", "age", "all", "first", "b2", "b3", "b4", "b5"])
    h["age"] = age_to_int(h.age)
    h = h[h.code == "USA"].set_index(["cohort", "age"])["first"]
    for y in ROUNDS:
        g = t[t.year == y]
        rec = [100 * (1 - (h[c, y - c] + h[c, y - c - 1]) / 2) for c in range(1980, 1985)]
        print(y, "survey", share(g, "childless")[0], "birth records, mean of birth years", round(float(np.mean(rec)), 1))
    c = pd.DataFrame({y: childless(d, y) for y in ROUNDS})
    print("children then none:", {(a, b): int(((c[a] == 0) & (c[b] == 1)).sum()) for a, b in zip(ROUNDS, ROUNDS[1:])})
    print("childless in 2015, %: interviewed 2023", share(t[(t.year == 2015) & t.id.isin(end.id.to_list() + t[t.year == 2023].id.to_list())], "childless"),
          "not", share(t[(t.year == 2015) & ~t.id.isin(t[t.year == 2023].id)], "childless"))
    a = answers[ROUNDS].astype(int)
    print("women with four answers", len(a), "switched at least twice", int((a.diff(axis=1).abs().sum(axis=1) >= 2).sum()))


if __name__ == "__main__":
    main()
