"""Share of women sexually active against births at the same ages, between rounds of national surveys:
docs/background/sex-vs-births.md. All charts are of births only; sex_vs_pregnancies.py adds abortions.

Sexual activity: research/data/survey_*.csv. Births per 1,000 women at each survey's own ages:
data_dir("HFD")/HFD.zip (asfrRR) and data_dir("eurostat")/demo_frate.csv for Germany after 2017.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/sex_vs_births.py
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plotting import write_html
from sex_vs_births_cohorts import EAST, R, panel
from sex_vs_pregnancies import COLORS, corr, corr_clustered, fmt, two_way
from sexual_inactivity import NSFG_NONE, midpoint, never_series, read

OUT = outputs_dir("SURVEYS")
DATA = REPO / "research" / "data"
COUNTRY = {"US": "#1f77b4", "Britain": "#2ca02c", "Netherlands": "#ff7f0e", "Germany": "#444444", "Sweden": "#e377c2", "Norway": "#9467bd",
           "Finland": "#17becf", "France": "#8c564b", "Japan": "#d62728", "Korea": "#bcbd22"}
SYMBOLS = ["circle", "square", "diamond", "triangle-up"]


def births(code, lo, hi):
    q = R[code].unstack()[list(range(lo, hi + 1))].mean(axis=1).dropna() * 1000
    if code == "DEUTNP":  # HFD ends in 2017
        e = R["DE"].unstack()[list(range(lo, hi + 1))].mean(axis=1).dropna() * 1000
        q = pd.concat([q, e[e.index > q.index.max()]])
    return q


def series():
    """{label: (share active by survey year, country code, age from, age to, used in the correlations)}."""
    school, older = never_series()
    key = {k.split("<br>")[0]: v for k, v in school.items()}

    def active(v, sex="Women"):
        return 100 - v[v.Sex == sex].set_index("x").value.sort_index()

    def years(d):
        return d.assign(x=d.year.map(midpoint)).set_index("x").value.sort_index()

    y = read("yrbss_sexual_activity")
    y = y[y.age_low.isna() & y.age_high.isna() & (y.sex == "female") & (y.measure == "sexual intercourse in past 3 months")]
    u = read("nsfg_no_sex_past_year")
    u = u[(u.measure == NSFG_NONE) & (u.Sex == "Women")]
    c = read("csf_bajos2026_by_age")
    c = c[(c.measure == "had_sex_past_12_months") & (c.Sex == "Women")]
    n = read("natsal_never_had_sex")
    n = n[(n.measure == "never_had_sex") & (n.age_low == 16) & (n.age_high == 24) & (n.Sex == "Women")]
    p = read("natsal_partners_past_year")
    p = p[(p.sex == "women") & (p.measure == "male_partners_past_year_0")]
    q = read("natsal4_lancet_by_age")
    p = pd.concat([p, q[(q.measure == "partners_past_year_0") & (q.Sex == "Women")]])
    s = read("cbs_leefstijl_sex_past_year")
    s = s[s.sex == "both"]
    j = read("jnfs_sex_experience")
    j = j[(j.measure == "never_sex") & (j.Sex == "Women") & (j.age_low == 20) & (j.age_high == 24)]
    j = 100 - years(j).groupby(level=0).mean()
    m = read("jnfs_partnership_all")
    m = m[(m.Sex == "Women") & (m.age_low == 20) & (m.age_high == 24) & m.measure.isin(["married", "divorced_or_widowed"])]
    ever = years(m).groupby(level=0).sum()
    japan = (ever + (100 - ever) * j / 100).dropna()  # all women, the ever-married counted as active
    k = read("kyrbs_ever_had_sex")
    k = k[(k.sex == "girls") & (k.age_low == 16)]
    t = read("juse_ever_intercourse_trend")
    t = t[t.age_low.between(15, 17) & (t.age_low == t.age_high) & (t.Sex == "Women") & (t.year >= "1994")]
    t = t.assign(x=t.year.astype(int)).groupby("x").value.agg(["mean", "size"])
    band = lambda d, lo, hi: d[(d.age_low == lo) & (d.age_high == hi)]
    return {
        "US, 14–18 (past 3 months)": (years(y), "USA", 14, 18, True),
        "US, 20–24 (past year)": (100 - years(band(u, 20, 24)), "USA", 20, 24, True),
        "US, 25–29 (past year)": (100 - years(band(u, 25, 29)), "USA", 25, 29, True),
        "US, 30–34 (past year)": (100 - years(band(u, 30, 34)), "USA", 30, 34, True),
        "Britain, 16–24 (ever)": (100 - years(n), "GBR_NP", 16, 24, True),
        "Britain, 25–34 (past year)": (100 - years(band(p, 25, 34)), "GBR_NP", 25, 34, False),
        "Netherlands, 13–17 (ever)": (active(key["Netherlands, 13–17"]), "NLD", 13, 17, True),
        "Netherlands, 21–24 (ever)": (active(older["Netherlands, 21–24"], "Both"), "NLD", 21, 24, True),
        "Netherlands, 16–24 (past year)": (years(band(s, 16, 24)), "NLD", 16, 24, False),
        "Netherlands, 25–34 (past year)": (years(band(s, 25, 34)), "NLD", 25, 34, False),
        "Germany, 15–17 (ever)": (t[t["size"] == 3]["mean"], "DEUTNP", 15, 17, True),
        "Germany, 17–20 (ever)": (active(older["Germany, 17–20"], "Both"), "DEUTNP", 17, 20, True),
        "Sweden, 16–29 (ever)": (active(older["Sweden, 16–29"]), "SWE", 16, 29, True),
        "Norway, 16–19 (ever)": (active(key["Norway, upper sec."]), "NOR", 16, 19, True),
        "Finland, 16–18 general (ever)": (active(key["Finland, general upper sec."]), "FIN", 16, 18, True),
        "Finland, 16–18 vocational (ever)": (active(key["Finland, vocational"]), "FIN", 16, 18, False),
        "Finland, 14–16 (ever)": (active(key["Finland, grades 8–9"]), "FIN", 14, 16, False),
        "France, 18–29 (past year)": (years(band(c, 18, 29)), "FRATNP", 18, 29, True),
        "France, 30–39 (past year)": (years(band(c, 30, 39)), "FRATNP", 30, 39, True),
        "Japan, 20–24 (ever)": (japan, "JPN", 20, 24, True),
        "Korea, 16–17 (ever)": (years(k), "KOR", 16, 17, True),
    }


def near(b, year):
    return next((int(year) + d for d in (0, 1, -1) if int(year) + d in b.index), None)


def rounds(label, a, b):
    """Survey years with a birth rate, from 1990. US rounds after 2020 aren't comparable (YRBS 2021 was in autumn, NSFG changed)."""
    return [y for y in a.index if y >= 1990 and near(b, y) is not None and not (label.startswith("US") and y > 2020)]


def a_year(v0, v1, n):
    """Percentage change a year (compound)."""
    return 100 * ((v1 / v0) ** (1 / n) - 1)


def span(label, used, a, b, y0, y1):
    u0, u1 = near(b, y0), near(b, y1)
    r = dict(label=label, used=used, y0=y0, y1=y1, u0=u0, u1=u1, a0=a[y0], a1=a[y1], b0=b[u0], b1=b[u1])
    r["c_active"], r["c_birth"] = 100 * (a[y1] / a[y0] - 1), 100 * (b[u1] / b[u0] - 1)
    r["ds"], r["db"] = a_year(a[y0], a[y1], y1 - y0), a_year(b[u0], b[u1], u1 - u0)
    r["lin_s"], r["lin_b"] = (a[y1] - a[y0]) / (y1 - y0), (b[u1] - b[u0]) / (u1 - u0)
    return r


def build():
    """Non-overlapping steps of at least four years between rounds (a shorter remainder joined to the last step), the
    change since the round nearest 2009, and the change over the whole series."""
    steps, since, full = [], [], []
    for k, (a, code, lo, hi, used) in series().items():
        b = births(code, lo, hi)
        old = births(code, 30, 34)
        ok = rounds(k, a, b)
        cut = ok[:1]
        for y in ok[1:]:
            if y - cut[-1] >= 4:
                cut.append(y)
        if cut[-1] != ok[-1]:
            cut = (cut[:-1] if len(cut) > 1 else cut) + [ok[-1]]
        for p in zip(cut, cut[1:]):
            r = span(k, used, a, b, *p)
            r["placebo"] = a_year(old[r["u0"]], old[r["u1"]], r["u1"] - r["u0"])
            steps.append(r)
        since.append(span(k, used, a, b, min(ok[:-1], key=lambda y: (abs(y - 2009), y)), ok[-1]))
        full.append(span(k, used, a, b, ok[0], ok[-1]))
    return tuple(pd.DataFrame(v) for v in (steps, since, full))


TEEN = "14–18|15–17|13–17|16–18|14–16|16–17|16–19|17–20"


def tests(st):
    """Every test on the non-overlapping series (all ages and under 20), and on the under-20 series with two more Finnish groups."""
    teen = st.label.str.contains(TEEN)
    use = st[st.used]
    out = pd.concat([battery(use, "All ages"), battery(use[teen[use.index]], "Under 20"), battery(st[teen], "Under 20, nine series"),
                     battery(use[~teen[use.index]], "Ages 16–39 (bands reaching 20)"), battery(st, "All 21 series")], ignore_index=True)
    print(out.pivot_table(index="test", columns="scope", values="r", sort=False).round(2).to_string())
    print(out.round(2).to_string())
    return out


def battery(use, scope):
    use = use.reset_index(drop=True)
    mid = ((use.y0 + use.y1) / 2).to_numpy()
    young = ~use.label.str.contains("30–3")
    rows = []

    def add(name, x, y, g):
        g = np.asarray(g)
        v = corr_clustered(x, y, g)
        rows.append(dict(scope=scope, test=name, steps=len(x), series=pd.Series(g).nunique(), r=v[0], lo=v[1], hi=v[2]))

    def cols(name, d, x="ds", y="db"):
        add(name, d[x], d[y], d.label)

    def within(d, x="ds", y="db"):
        d = d[d.groupby("label").label.transform("size") > 1]
        return d.assign(**{c: d[c] - d.groupby("label")[c].transform("mean") for c in (x, y)})

    def control(*parts):
        X = np.hstack(parts)
        f = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
        return f(use.ds.to_numpy()), f(use.db.to_numpy())

    cols("All steps", use)
    cols("Within series", within(use))
    cols("Points of sex and births per 1,000", use, "lin_s", "lin_b")
    cols("Steps centred before 2010", use[mid < 2010])
    cols("Steps centred from 2010", use[mid >= 2010])
    trend = [np.ones((len(use), 1)), (mid - 2010)[:, None], np.maximum(mid - 2010, 0)[:, None]]
    add("Common trend removed, bent at 2010", *control(*trend), use.label)
    add("Common trend and series averages removed", *control(*trend[1:], pd.get_dummies(use.label, dtype=float).to_numpy()), use.label)
    cols("Placebo: births at 30–34", use[young], "ds", "placebo")
    cols("Births relative to 30–34", use[young].assign(rel=lambda d: d.db - d.placebo), "ds", "rel")
    for name, k in (("Sex one step before births", 1), ("Births one step before sex", -1)):
        cols(name, use.assign(db=use.groupby("label").db.shift(-k)).dropna(subset=["db"]))
    g = use.groupby("label")[["ds", "db"]].mean()
    v = corr(g.ds, g.db)
    rows.append(dict(scope=scope, test="One average per series", steps=len(g), series=len(g), r=v[0], lo=v[1], hi=v[2]))
    loo = [np.corrcoef(use[use.label != k].ds, use[use.label != k].db)[0, 1] for k in use.label.unique()]
    print(scope, "leave one out %.2f to %.2f" % (min(loo), max(loo)), "slope %.2f" % np.polyfit(use.ds, use.db, 1)[0])
    h = use.assign(post=mid >= 2010).groupby(["label", "post"])[["ds", "db"]].mean().unstack().dropna()
    print("  both sides of 2010:", len(h), h.mean().round(2).to_dict())
    return pd.DataFrame(rows)


PERIODS = ((2006, 2014), (2014, 2022))


def change(p, y0, y1):
    """Per country: points of girls' sex, % change in births."""
    b = p.pivot(index="country", columns="year", values=["girls", "births"])
    return pd.DataFrame(dict(g=b["girls"][y1] - b["girls"][y0], b=100 * (np.exp(b["births"][y1] - b["births"][y0]) - 1))).dropna()


def plot_teen():
    p = panel(0, 15)
    fig = make_subplots(rows=1, cols=2, shared_xaxes="all", shared_yaxes="all", horizontal_spacing=0.04, subplot_titles=[f"{a}–{b}" for a, b in PERIODS])
    for i, (y0, y1) in enumerate(PERIODS, 1):
        d = change(p, y0, y1)
        for name, color, m in (("West", "#1f77b4", ~d.index.isin(EAST)), ("East", "#d62728", d.index.isin(EAST))):
            fig.add_trace(go.Scatter(x=d.g[m], y=d.b[m], mode="markers", name=name, legendgroup=name, showlegend=i == 1, text=d.index[m],
                                     marker=dict(size=9, color=color, opacity=0.8, line=dict(width=1, color="white")),
                                     hovertemplate="%{text}<br>girls %{x:+.0f} points<br>births %{y:+.0f}%<extra></extra>"), row=1, col=i)
        ends = np.array([d.g.min(), d.g.max()])
        fig.add_trace(go.Scatter(x=ends, y=np.polyval(np.polyfit(d.g, d.b, 1), ends), mode="lines", name="Fit", showlegend=i == 1, legendgroup="Fit",
                                 line=dict(color="#555", dash="dash"), hoverinfo="skip"), row=1, col=i)
    fig.update_xaxes(title_text="Girls' sex by 15, change (points)")
    fig.update_yaxes(title_text="Births at 15–19, change", ticksuffix="%", col=1)
    fig.update_yaxes(ticksuffix="%")
    fig.update_layout(template="plotly_white", title="Change in girls' sex by 15 and in births at 15–19", margin=dict(t=90), hovermode="closest")
    write_html(fig, OUT / "sex_vs_births_teen.html")


def teen_panel():
    """HBSC countries: girls' sex at 15 against births at 15-19, country and wave effects."""
    rows = []

    def add(name, q, x="girls"):
        t = two_way(q, x, "births", n=1500)
        rows.append(dict(test=name, n=t["n"], countries=t["countries"], r=t["r"][0], lo=t["r"][1], hi=t["r"][2], slope=100 * t["slope"],
                         slope_lo=100 * t["slope_ci"][0], slope_hi=100 * t["slope_ci"][1]))

    for lag in (-2, 0, 2, 4):
        add("Births two years before the survey" if lag < 0 else "Births in the survey year" if lag == 0 else f"Births {lag} years later", panel(lag, 15))
    p = panel(0, 15)
    add("Survey year, West only", p[~p.country.isin(EAST)])
    add("Survey year, East only", p[p.country.isin(EAST)])
    add("Survey year, boys", p, "boys")
    old = panel(0, 30).rename(columns={"births": "old"})[["country", "year", "old"]]
    m = p.merge(old, on=["country", "year"])
    add("Placebo: births at 30–34", m.assign(births=m.old))
    add("Births relative to 30–34", m.assign(births=m.births - m.old))
    for y0, y1 in PERIODS:
        d, e = change(p, y0, y1), change(panel(0, 30), y0, y1)
        d["e"], east = e.b.reindex(d.index), d.index.isin(EAST)
        r = lambda x: x - np.where(east, x[east].mean(), x[~east].mean())
        for name, x, y in (("", d.g, d.b), (", West only", d.g[~east], d.b[~east]), (", region averages removed", r(d.g), r(d.b)), (", placebo births at 30–34", d.g, d.e)):
            v = corr(x, y)
            rows.append(dict(test=f"Change {y0}–{y1}{name}", n=len(x), countries=len(x), r=v[0], lo=v[1], hi=v[2]))
        print("change", y0, y1, len(d), "girls %.1f births %.0f%%" % tuple(d[["g", "b"]].mean()))
    out = pd.DataFrame(rows)
    print(out.round(2).to_string())
    return out


def plot_split(t):
    lab = [f"{l}<br>{int(a)}–{int(b)}" for l, a, b in zip(t.label, t.u0, t.u1)]
    fig = go.Figure()
    for v, name, color in ((t.c_birth, "Births per 1,000 women", COLORS["birth"]), (t.c_active, "Share sexually active", COLORS["active"])):
        fig.add_bar(y=lab, x=v, name=name, orientation="h", marker_color=color, hovertemplate="%{y}<br>" + name + ": %{x:+.0f}%<extra></extra>")
    fig.update_layout(template="plotly_white", barmode="group", bargap=0.3, title="Change in sexual activity and births since about 2009",
                      legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom", traceorder="reversed"), margin=dict(t=105, l=10, r=20, b=50))
    fig.update_yaxes(autorange="reversed", automargin=True, tickfont=dict(size=11))
    fig.update_xaxes(title_text="Change", ticksuffix="%", zeroline=True, zerolinecolor="#444")
    write_html(fig, OUT / "sex_vs_births_split.html")


def plot_steps(st):
    fig, seen = go.Figure(), {}
    for k, g in st.groupby("label", sort=False):
        c = k.split(",")[0]
        seen[c] = seen.get(c, -1) + 1
        fig.add_scatter(x=g.ds, y=g.db, mode="markers", name=k, marker=dict(size=10, color=COUNTRY[c], symbol=SYMBOLS[seen[c]], line=dict(width=1, color="white")),
                        customdata=np.stack([g.u0, g.u1], axis=1),
                        hovertemplate=k + " %{customdata[0]:.0f}–%{customdata[1]:.0f}<br>active %{x:+.1f}% a year<br>births %{y:+.1f}% a year<extra></extra>")
    fig.add_scatter(x=[-20, 10], y=[-20, 10], mode="lines", name="Equal change", line=dict(color="#bbb", dash="dash"), hoverinfo="skip")
    fig.update_xaxes(title_text="Share sexually active, change a year", ticksuffix="%", range=[st.ds.min() - .7, st.ds.max() + .7])
    fig.update_yaxes(title_text="Births per 1,000 women, change a year", ticksuffix="%", range=[st.db.min() - 1, st.db.max() + 1.5])
    fig.update_layout(template="plotly_white", title="Sexual activity and births between survey rounds", margin=dict(t=70), hovermode="closest")
    write_html(fig, OUT / "sex_vs_births_steps.html")


LONG = (("US, 14–18 (past 3 months)", "US, 14–18"), ("Finland, 16–18 general (ever)", "Finland, 16–18"))


def long_series():
    """Sex and births at survey years, the two series with the most rounds."""
    S, out = series(), {}
    for k, _ in LONG:
        a, code, lo, hi, _ = S[k]
        b = births(code, lo, hi)
        ok = [y for y in rounds(k, a, b) if int(y) in b.index]
        out[k] = pd.DataFrame(dict(active=[a[y] for y in ok], birth=[b[int(y)] for y in ok]), index=[int(y) for y in ok])
    return out


def timing():
    S = series()
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=[t for _, t in LONG])
    for i, (k, x) in enumerate(long_series().items(), 1):
        print(k, x.round(1).to_string(), sep="\n")
        for name, f in (("percent", np.log), ("absolute", lambda v: v)):
            L = f(x)
            t = L.index.to_numpy(float)
            res = lambda s: s - np.polyval(np.polyfit(t, s, 1), t)
            d = L.diff().dropna().div(np.diff(t), axis=0)
            d = 100 * (np.exp(d) - 1) if name == "percent" else d
            print(name, "n", len(L), "levels %.2f detrended %.2f steps" % (np.corrcoef(L.active, L.birth)[0, 1], np.corrcoef(res(L.active), res(L.birth))[0, 1]), fmt(corr(d.active, d.birth)), len(d))
            for s in (1, 2):
                print("   sex leads by", s, "%.2f" % np.corrcoef(d.active.iloc[:-s], d.birth.iloc[s:])[0, 1], "| births lead %.2f" % np.corrcoef(d.active.iloc[s:], d.birth.iloc[:-s])[0, 1])
        a, code, lo, hi, _ = S[k]
        b = births(code, lo, hi)
        a, b = a[a.index >= 1990], b[b.index >= 1990]
        a = a[a.index <= 2020] if k.startswith("US") else a
        base = 2007 if k.startswith("US") else [y for y in a.index if int(y) in (2008, 2009)][0]
        for c, name, v in (("active", "Share sexually active", a), ("birth", "Births", b)):
            fig.add_trace(go.Scatter(x=v.index, y=100 * v / v.loc[base], mode="lines+markers" if c == "active" else "lines", name=name, legendgroup=c,
                                     showlegend=i == 1, line=dict(color=COLORS[c], width=2), customdata=v,
                                     hovertemplate=name + " %{x:.0f}: %{customdata:.1f} (index %{y:.0f})<extra></extra>"), row=1, col=i)
        print("base", base)
    fig.update_yaxes(range=[0, 1.06 * max(max(t.y) for t in fig.data)])
    fig.update_xaxes(range=[1990, 2026])
    fig.update_yaxes(title_text="Index (2007 US, 2008 Finland = 100)", row=1, col=1)
    fig.update_layout(template="plotly_white", title=dict(text="Sexual activity and births", y=0.98, yanchor="top"),
                      legend=dict(orientation="h", x=0, y=1.08, yanchor="bottom"), margin=dict(t=115), hovermode="closest")
    write_html(fig, OUT / "sex_vs_births_series.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.width", 250)
    st, since, full = build()
    show = ["label", "used", "u0", "u1", "a0", "a1", "b0", "b1", "ds", "db"]
    print(st[show].round(1).to_string())
    for name, d in (("since about 2009", since), ("full", full)):
        print(name, d[show + ["c_active", "c_birth"]].round(1).to_string(), sep="\n")
    tests(st).to_csv(DATA / "sex_vs_births_tests.csv", index=False, float_format="%.3f")
    teen_panel().to_csv(DATA / "sex_vs_births_hbsc_teen.csv", index=False, float_format="%.3f")
    plot_split(since[since.used])
    plot_steps(st[st.used])
    plot_teen()
    timing()
