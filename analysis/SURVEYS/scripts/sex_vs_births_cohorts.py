"""Sex in the teens against births at 20-24 for the same cohorts: docs/background/sex-vs-births.md.

  hbsc()     15-year-old girls who have had sex (HBSC 2006-2018 waves) against births at 20-24 seven years later, panel with
             country and wave effects; the same at other lags, ages and subsets
  schools()  national school surveys, each cohort followed to about age 22
  nsfg()     US birth cohorts: share who had started by 18, 20 and 22 against births at 20-24

Births: data_dir("HFD")/HFD.zip (asfrRR) and data_dir("eurostat")/demo_frate.csv; births + abortions as in sex_vs_pregnancies.py.
Writes analysis/SURVEYS/outputs/sex_cohort_*.html and research/data/sex_cohort_tests.csv.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/sex_vs_births_cohorts.py
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html
from hbsc_vs_teen_births import EUROSTAT
from sex_vs_pregnancies import COLORS, corr_clustered, fmt, pregnancies, rate, two_way, us_rate
from sexual_inactivity import midpoint, never_series, rates, read

OUT = outputs_dir("SURVEYS")
DATA = REPO / "research" / "data"
HFD = {"Scotland": "GBR_SCO", "Canada": "CAN", "England & Wales": "GBRTENW", "Norway": "NOR"}
EAST = {"Bulgaria", "Croatia", "Czechia", "Estonia", "Hungary", "Latvia", "Lithuania", "Romania", "Serbia", "Slovakia", "Slovenia", "Georgia",
        "Poland", "Albania", "North Macedonia"}
N = 1000
R = rates()
TESTS = []


# --- 1. HBSC -----------------------------------------------------------------

EU = pd.read_csv(data_dir("eurostat") / "demo_frate.csv", usecols=["age", "geo", "TIME_PERIOD", "OBS_VALUE"])


def asfr(lo):
    """{(country, year): births per 1,000 women aged lo to lo+4}"""
    d = EU[EU.age == f"Y{lo}-{lo + 4}"].set_index(["geo", "TIME_PERIOD"]).OBS_VALUE * 1000
    out = {(c, y): v for c, g in EUROSTAT.items() for y, v in d[g].dropna().items()}
    for c, g in HFD.items():
        q = R[g].unstack()[list(range(lo, lo + 5))].mean(axis=1) * 1000
        out |= {(c, y): v for y, v in q.dropna().items()}
    return out


def hbsc_shares():
    h = read("hbsc_ever_had_sex")
    h = h[~h.country.str.contains("average")].assign(year=lambda z: z.year.astype(int))
    w = h.pivot_table(index=["country", "year"], columns="sex", values="value")
    ew = 0.945 * w.xs("England") + 0.055 * w.xs("Wales")  # by population
    return pd.concat([w, pd.concat({"England & Wales": ew.dropna()}, names=["country"])])


W = hbsc_shares()


def panel(lag=7, lo=20, values=None):
    v = values or asfr(lo)
    rows = []
    for (c, y), s in W.iterrows():
        b = next((v[c, y + lag + k] for k in (0, 1, -1) if (c, y + lag + k) in v), None)
        if y >= 2006 and b and not np.isnan(s.female):
            rows.append(dict(country=c, year=y, girls=s.female, boys=s.male, births=np.log(b)))
    p = pd.DataFrame(rows)
    return p[p.groupby("country").year.transform("size") > 1].reset_index(drop=True)


def known_pregnancies(col):
    """{(country, year): births + abortions, or abortions, per 1,000 women aged 20-24}"""
    d = pregnancies()
    d = d[(d.age == "20–24") & (d.country != "Poland")]
    return {(x.country, x.year): v for x, v in zip(d.itertuples(), d[col])}


def test(group, label, p, x="girls"):
    q = p.dropna(subset=[x])
    t = two_way(q[q.groupby("country").year.transform("size") > 1], x, "births", n=N)
    TESTS.append(dict(group=group, label=label, n=t["n"], countries=t["countries"], r=t["r"][0], lo=t["r"][1], hi=t["r"][2],
                      slope=100 * t["slope"], slope_lo=100 * t["slope_ci"][0], slope_hi=100 * t["slope_ci"][1]))


def by_region(p):
    return p.assign(year=p.year.astype(str) + np.where(p.country.isin(EAST), "E", "W"))


def relative(lo):
    """Log births at 20-24 relative to births at lo, same country and year."""
    a, b = panel(), panel(lo=lo).rename(columns={"births": "other"})[["country", "year", "other"]]
    q = a.merge(b, on=["country", "year"])
    return q.assign(births=q.births - q.other)


def hbsc():
    for lag in (-2, 0, 2, 4, 6, 7, 8, 9):
        test("lag", str(lag), panel(lag))
    p = panel()
    for lo in (15, 20, 25, 30, 35):
        test("age", f"{lo}–{lo + 4}", panel(lo=lo))
    test("sub", "All countries", p)
    test("sub", "West only", p[~p.country.isin(EAST)])
    test("sub", "East only", p[p.country.isin(EAST)])
    test("sub", "Separate wave effects, West and East", by_region(p))
    test("sub", "Births at 20–24 relative to 30–34", relative(30))
    test("sub", "Same, West and East wave effects", by_region(relative(30)))
    test("sub", "Boys", p, "boys")
    test("sub", "Births + abortions", panel(values=known_pregnancies("pregnancy_rate")))
    test("sub", "Births, same countries and waves as births + abortions", same_set())
    test("sub", "Abortions", panel(values=known_pregnancies("abortion_rate")))
    plot_residuals(p)
    plot_tests()
    t = pd.DataFrame(TESTS)
    t.round(3).to_csv(DATA / "sex_cohort_tests.csv", index=False, lineterminator="\n", encoding="utf-8")
    print(t.round(2).to_string())
    return t


def same_set():
    a = panel(values=known_pregnancies("pregnancy_rate"))[["country", "year"]]
    return panel(values=known_pregnancies("birth_rate")).merge(a, on=["country", "year"])


def residuals(p, x, y):
    Z = np.hstack([pd.get_dummies(p.country, dtype=float).to_numpy(), pd.get_dummies(p.year, dtype=float).to_numpy()[:, 1:]])
    return [v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0] for v in (p[x].to_numpy(float), p[y].to_numpy(float))]


def plot_residuals(p):
    a, b = residuals(p, "girls", "births")
    fig = go.Figure()
    for name, color, mask in (("West", "#1f77b4", ~p.country.isin(EAST)), ("East", "#d62728", p.country.isin(EAST))):
        fig.add_scatter(x=a[mask], y=100 * (np.exp(b[mask]) - 1), mode="markers", name=name, marker=dict(size=8, color=color, opacity=0.75, line=dict(width=1, color="white")),
                        customdata=np.stack([p.country[mask], p.year[mask], p.girls[mask], np.exp(p.births[mask])], axis=1),
                        hovertemplate="%{customdata[0]}, girls aged 15 in %{customdata[1]}: %{customdata[2]:.0f}% had sex<br>"
                                      "births at 20–24 seven years later: %{customdata[3]:.0f} per 1,000<extra></extra>")
    k = np.polyfit(a, 100 * b, 1)
    ends = np.array([a.min(), a.max()])
    fig.add_scatter(x=ends, y=100 * (np.exp(np.polyval(k, ends) / 100) - 1), mode="lines", name="Fit", line=dict(color="#555", dash="dash"), hoverinfo="skip")
    fig.update_xaxes(title_text="Girls who have had sex by 15, points from country and wave average")
    fig.update_yaxes(title_text="Births at 20–24 seven years later, % from average", title_font_size=12)
    fig.update_layout(template="plotly_white", title="Sex by 15 and births at 20–24, same cohort", margin=dict(t=70), hovermode="closest")
    write_html(fig, OUT / "sex_cohort_hbsc.html")


def plot_tests():
    t = pd.DataFrame(TESTS)
    fig = make_subplots(rows=1, cols=2, column_widths=[0.5, 0.5], horizontal_spacing=0.1,
                        subplot_titles=["Births at 20–24, by lag", "Births at other ages, seven years later"])
    for col, g in enumerate(("lag", "age"), 1):
        q = t[t.group == g]
        fig.add_scatter(x=q.label, y=q.r, mode="markers", marker=dict(size=9, color="#4c72b0"), showlegend=False,
                        error_y=dict(type="data", symmetric=False, array=q.hi - q.r, arrayminus=q.r - q.lo, color="#4c72b0", thickness=1.5),
                        customdata=q[["n", "countries"]], hovertemplate="%{x}: %{y:.2f}<br>%{customdata[0]} points, %{customdata[1]} countries<extra></extra>",
                        row=1, col=col)
    fig.add_hline(y=0, line=dict(color="#888", width=1))
    fig.update_xaxes(type="category")
    fig.update_xaxes(title_text="Years from age 15 to births", row=1, col=1)
    fig.update_xaxes(title_text="Age at birth", row=1, col=2)
    fig.update_yaxes(range=[-0.3, 0.8])
    fig.update_yaxes(title_text="Correlation", row=1, col=1)
    fig.update_layout(template="plotly_white", title="Correlation with girls' sex by 15", margin=dict(t=90))
    write_html(fig, OUT / "sex_cohort_lags.html")
    q = t[(t.group == "sub") & ~t.label.str.contains("bortion")].iloc[::-1]
    fig = go.Figure(go.Scatter(x=q.r, y=q.label, mode="markers", marker=dict(size=10, color="#4c72b0"), showlegend=False,
                               error_x=dict(type="data", symmetric=False, array=q.hi - q.r, arrayminus=q.r - q.lo, color="#4c72b0", thickness=1.5),
                               customdata=q[["n", "countries"]], hovertemplate="%{y}: %{x:.2f}<br>%{customdata[0]} points, %{customdata[1]} countries<extra></extra>"))
    fig.update_xaxes(zeroline=True, zerolinecolor="#444", zerolinewidth=1.5)
    fig.update_yaxes(automargin=True, ticksuffix=" ", showgrid=False)
    fig.update_xaxes(title_text="Correlation", range=[-0.7, 0.8])
    fig.update_layout(template="plotly_white", title="Seven-year lag, variants", margin=dict(t=70))
    write_html(fig, OUT / "sex_cohort_variants.html")


# --- 2. school surveys ---------------------------------------------------------

def births(code, lo=20):
    q = R[code].unstack()[list(range(lo, lo + 5))].mean(axis=1).dropna() * 1000
    if code == "DEUTNP":  # HFD ends in 2017; Eurostat after
        e = R["DE"].unstack()[list(range(lo, lo + 5))].mean(axis=1).dropna() * 1000
        q = pd.concat([q, e[e.index > q.index.max()]])
    return q


def school_series():
    """{name: (share of girls who have had sex by survey year, years until about 22, HFD code, country in the pregnancy data)}"""
    school, _ = never_series()

    def girls(key):
        v = next(v for k, v in school.items() if key in k)
        return 100 - v[v.Sex == "Women"].set_index("x").value.sort_index()

    y = read("yrbss_sexual_activity")
    y = y[y.age_low.isna() & y.age_high.isna() & (y.sex == "female") & (y.measure == "sexual intercourse in past 3 months")]
    us = y.assign(x=y.year.astype(int)).set_index("x").value.sort_index()
    t = read("juse_ever_intercourse_trend")
    t = t[t.age_low.between(15, 17) & (t.age_low == t.age_high) & (t.Sex == "Women") & (t.year >= "1994")]
    de = t.groupby("year").value.agg(["mean", "size"])
    de = de[de["size"] == 3]["mean"]
    de.index = de.index.astype(int)
    k = pd.read_csv(DATA / "survey_kyrbs_ever_had_sex.csv", dtype={"year": str})
    k = k[(k.sex == "girls") & (k.age_low == 16)]
    return {
        "US, grades 9–12 (past 3 months)": (us, 6, "USA", "US"),
        "Finland, general upper sec.": (girls("general upper"), 5, "FIN", "Finland"),
        "Finland, grades 8–9": (girls("grades 8"), 7, "FIN", "Finland"),
        "Finland, vocational": (girls("vocational"), 5, "FIN", "Finland"),
        "Germany, 15–17": (de, 6, "DEUTNP", "Germany"),
        "Korea, 16–17": (pd.Series(k.value.to_numpy(), index=k.year.map(midpoint).to_numpy()), 5.5, "KOR", None),
    }


def at(s, year):
    for d in (0, 1, -1):
        if int(round(year)) + d in s.index:
            return s[int(round(year)) + d]
    return np.nan


def followed(spec, lag=None, lo=20):
    a, L, code, country = spec
    L = L if lag is None else lag
    b = births(code, lo)
    g = us_rate("20–24") if country == "US" else rate(pregnancies(), country, ["20–24"]) if country else None
    return pd.DataFrame([dict(survey=y, t=y + L, sex=v, birth=at(b, y + L), preg=at(g.preg, y + L) if g is not None else np.nan) for y, v in a.items()])


def trend_tests(q, o):
    q = q[["survey", "sex", o]].dropna()
    if len(q) < 4:
        return None
    s, z, T = np.log(q.sex.to_numpy(float)), np.log(q[o].to_numpy(float)), q.survey.to_numpy(float)

    def res(v):
        return v - np.polyval(np.polyfit(T, v, 1), T)

    dt = np.diff(T)
    return dict(n=len(q), level=np.corrcoef(s, z)[0, 1], detrended=np.corrcoef(res(s), res(z))[0, 1],
                steps=np.corrcoef(np.exp(np.diff(s) / dt), np.exp(np.diff(z) / dt))[0, 1], first=int(T[0]), last=int(T[-1]),
                sex_change=100 * (np.exp(s[-1] - s[0]) - 1), change=100 * (np.exp(z[-1] - z[0]) - 1))


LAGS = list(range(-4, 9))


def schools():
    specs = school_series()
    rows, scan = [], {}
    for name, spec in specs.items():
        for o in ("birth", "preg"):
            e = trend_tests(followed(spec), o)
            if e:
                rows.append(dict(series=name, outcome=o, **e))
        out = [trend_tests(followed(spec, lag), "birth") for lag in LAGS]
        scan[name] = [e["detrended"] if e else np.nan for e in out]
    t = pd.DataFrame(rows)
    print(t.round(2).to_string())
    steps = []
    for name, spec in specs.items():
        if "vocational" in name or "grades 8" in name:
            continue  # one Finnish series only
        q = followed(spec)[["survey", "sex", "birth"]].dropna()
        cut = [q.iloc[0]]
        for _, e in q.iloc[1:].iterrows():
            if e.survey - cut[-1].survey >= 3.9:
                cut.append(e)
        if len(cut) > 1 and cut[-1].survey != q.iloc[-1].survey:
            cut[-1] = q.iloc[-1]
        steps += [dict(name=name, ds=100 * ((v.sex / u.sex) ** (1 / (v.survey - u.survey)) - 1), do=100 * ((v.birth / u.birth) ** (1 / (v.survey - u.survey)) - 1)) for u, v in zip(cut, cut[1:])]
    X = pd.DataFrame(steps)
    print("pooled steps", len(X), X.name.nunique(), fmt(corr_clustered(X.ds, X.do, X.name)))
    V = X.assign(**{c: X[c] - X.groupby("name")[c].transform("mean") for c in ("ds", "do")})
    print("  within series", fmt(corr_clustered(V.ds, V.do, V.name)))

    cols = 3
    fig = make_subplots(rows=2, cols=cols, subplot_titles=list(specs), horizontal_spacing=0.06, vertical_spacing=0.16, shared_xaxes="all")
    for i, (name, spec) in enumerate(specs.items()):
        q = followed(spec).dropna(subset=["birth"])
        for c, label, color in (("sex", "Girls' sex in teens", COLORS["active"]), ("birth", "Births at 20–24", COLORS["birth"])):
            z = q.dropna(subset=[c])
            if z.empty:
                continue
            fig.add_trace(go.Scatter(x=z.t, y=100 * z[c] / z[c].iloc[0], mode="lines+markers", name=label, legendgroup=c, showlegend=i == 0,
                                     line=dict(color=color, width=2), marker=dict(size=6), customdata=np.stack([z[c], z.survey], axis=1),
                                     hovertemplate=label + ": %{customdata[0]:.1f}<br>asked in %{customdata[1]:.0f}, aged about 22 in %{x:.0f}<extra></extra>"),
                          row=i // cols + 1, col=i % cols + 1)
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(range=[1996, 2026], dtick=10, tick0=2000, showticklabels=True)
    fig.update_yaxes(title_text="First = 100", col=1)
    fig.update_annotations(font_size=12)
    fig.update_layout(template="plotly_white", title="Sex in the teens and births at 20–24, by year cohort is about 22",
                      legend=dict(orientation="h", x=0, y=-0.08, yanchor="top"), margin=dict(t=80, l=55, r=15, b=70), hovermode="closest")
    write_html(fig, OUT / "sex_cohort_schools.html")

    fig = go.Figure()
    for name, v in scan.items():
        if trend_tests(followed(specs[name]), "birth")["n"] < 15:
            continue  # too few points to detrend
        fig.add_scatter(x=LAGS, y=v, mode="lines+markers", name=name, hovertemplate=name + ", %{x} years: %{y:.2f}<extra></extra>")
    fig.add_hline(y=0, line=dict(color="#888", width=1))
    fig.add_vrect(x0=4.5, x1=7.5, fillcolor="#999", opacity=0.15, line_width=0, annotation_text="Same cohort", annotation_position="top left")
    fig.update_xaxes(title_text="Years from survey to births at 20–24", dtick=2)
    fig.update_yaxes(title_text="Detrended correlation", range=[-1, 1])
    fig.update_layout(template="plotly_white", title="Sex in the teens and births at 20–24, by lag", margin=dict(t=70), hovermode="closest")
    write_html(fig, OUT / "sex_cohort_school_lags.html")
    return t


# --- 3. NSFG birth cohorts --------------------------------------------------------

def nsfg():
    x = pd.read_csv(DATA / "sex_cohorts_nsfg.csv")
    x = x[(x.sex == "Women") & (x.design == "old")]
    r, g = R["USA"], us_rate("20–24")
    rows = []
    for c in sorted(x.cohort.unique()):
        e = dict(cohort=c)
        for a in (18, 20, 22):
            v = x[(x.cohort == c) & (x.age == a)].value
            e[f"by{a}"] = 100 - v.iloc[0] if len(v) else np.nan
        cells = [r.get((b + a, a), np.nan) for b in range(c, c + 5) for a in range(20, 25)]
        e["birth"] = 1000 * np.mean(cells)
        years = [c + 2 + a for a in range(20, 25)]  # the middle cohort's years at 20-24, period rates
        e["preg"] = g.preg.reindex(years).mean() if g.preg.reindex(years).notna().all() else np.nan
        rows.append(e)
    d = pd.DataFrame(rows).dropna(subset=["by20", "birth"])
    print(d.round(1).to_string())
    out = []
    for s in ("by18", "by20", "by22"):
        for o in ("birth", "preg"):
            q = d[["cohort", s, o]].dropna()
            T, a, b = q.cohort.to_numpy(float), q[s].to_numpy(float), np.log(q[o].to_numpy(float))

            def res(v):
                return v - np.polyval(np.polyfit(T, v, 1), T)

            out.append(dict(sex=s, outcome=o, n=len(q), level=np.corrcoef(a, b)[0, 1], detrended=np.corrcoef(res(a), res(b))[0, 1],
                            steps=np.corrcoef(np.diff(a), np.diff(b))[0, 1]))
    print(pd.DataFrame(out).round(2).to_string())
    a, b = d.iloc[(d.cohort - 1980).abs().argmin()], d.iloc[-1]
    print("1980 v last", a.cohort, b.cohort, "by22 %.1f -> %.1f" % (a.by22, b.by22), "births %.1f -> %.1f" % (a.birth, b.birth),
          "carried %.0f%%" % (100 * np.log(b.by22 / a.by22) / np.log(b.birth / a.birth)))
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.1, subplot_titles=["Had started, % of women", "Per 1,000 women aged 20–24"])
    lab = [f"{c}–{str(c + 4)[2:]}" for c in d.cohort]
    for s, dash in (("by18", "dot"), ("by20", "dash"), ("by22", "solid")):
        fig.add_trace(go.Scatter(x=lab, y=d[s], name=f"Had sex by {s[2:]}", mode="lines+markers", line=dict(color=COLORS["active"], dash=dash),
                                 hovertemplate=f"Born %{{x}}, by {s[2:]}: %{{y:.0f}}%<extra></extra>"), row=1, col=1)
    for o, name, color in (("birth", "Births", COLORS["birth"]),):
        fig.add_trace(go.Scatter(x=lab, y=d[o], name=name, mode="lines+markers", line=dict(color=color),
                                 hovertemplate=f"Born %{{x}}, {name.lower()}: %{{y:.0f}}<extra></extra>"), row=1, col=2)
    fig.update_yaxes(rangemode="tozero")
    fig.update_yaxes(ticksuffix="%", row=1, col=1)
    fig.update_layout(template="plotly_white", title="US women by birth cohort: first sex and births at 20–24", margin=dict(t=90), hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.2))
    write_html(fig, OUT / "sex_cohort_nsfg.html")
    return d


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.width", 250)
    hbsc()
    schools()
    nsfg()
