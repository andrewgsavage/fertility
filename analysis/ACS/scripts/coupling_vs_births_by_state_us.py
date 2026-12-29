"""Women living in a couple vs birth rates across US states: level, and change since 2010.

Coupling and education: coupling_by_state_us.csv (ACS 1-year PUMS). Births: birth_rates_by_state_us.csv
(birth certificates), so the two have independent errors. Births by education are only in the ACS, so there
coupling is taken from one half of the sample and births from the other.

Periods pool years: EARLY, MID (before the pandemic) and LATE. 2020 is in none of them.

Outputs (analysis/ACS/outputs/):
  coupling_vs_births_by_state_us.csv         one row per state x age band
  coupling_vs_births_by_state_us_stats.csv   correlations, slopes and robustness checks
  coupling_vs_births_by_state_us_level.html, _change.html, _education.html
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("ACS")
BANDS = ["20-24", "25-29", "30-34"]
EARLY, MID, LATE = (2010, 2011, 2012), (2017, 2018, 2019), (2022, 2023, 2024)
DEGREE = "Bachelor's or more"


def load():
    a = pd.read_csv(OUT / "coupling_by_state_us.csv")
    b = pd.read_csv(outputs_dir("NCHS") / "birth_rates_by_state_us.csv")
    b = b.melt(["year", "state", "fips"], BANDS, "band", "asfr")
    return a[a.band.isin(BANDS)], b


def coupling(a, years, half=None):
    x = a[a.year.isin(years)]
    if half is not None:
        x = x[x.half == half]
    g = x.groupby(["state", "band"])[["women", "coupled"]].sum()
    return 100 * g.coupled / g.women


def fixed_education_coupling(a, years):
    """Coupling with each state's education mix held at its EARLY mix."""
    x = a[a.year.isin(years)].groupby(["state", "band", "education"])[["women", "coupled"]].sum()
    mix = a[a.year.isin(EARLY)].groupby(["state", "band", "education"]).women.sum()
    s = (100 * x.coupled / x.women).fillna(0)
    return (s * mix).groupby(["state", "band"]).sum() / mix.groupby(["state", "band"]).sum()


def build(a, b):
    names = b.drop_duplicates("fips").set_index("fips").state
    d = pd.DataFrame({
        "couple_early": coupling(a, EARLY), "couple_mid": coupling(a, MID), "couple_late": coupling(a, LATE),
        "couple_late_fixed_edu": fixed_education_coupling(a, LATE),
    })
    for h in (0, 1):
        for k, y in (("early", EARLY), ("mid", MID), ("late", LATE)):
            d[f"couple_{k}_h{h}"] = coupling(a, y, h)
    for k, y in (("early", EARLY), ("mid", MID), ("late", LATE)):
        g = a[a.year.isin(y)]
        w = g.groupby(["state", "band"]).women.sum()
        d[f"degree_{k}"] = 100 * g[g.education == DEGREE].groupby(["state", "band"]).women.sum() / w
        d[f"asfr_{k}"] = b[b.year.isin(y)].groupby(["fips", "band"]).asfr.mean().rename_axis(["state", "band"])
        d[f"women_{k}"] = w
        d[f"n_{k}"] = g.groupby(["state", "band"]).n.sum()
    for k in ("mid", "late"):
        d[f"couple_change_{k}"] = d[f"couple_{k}"] - d.couple_early
        d[f"degree_change_{k}"] = d[f"degree_{k}"] - d.degree_early
        d[f"asfr_change_{k}"] = 100 * (d[f"asfr_{k}"] / d.asfr_early - 1)
    d["couple_change_fixed_edu"] = d.couple_late_fixed_edu - d.couple_early
    d = d.reset_index().rename(columns={"state": "fips"})
    d.insert(1, "state", d.fips.map(names))
    return d


def corr(x, y, w=None):
    return np.cov(x, y, aweights=w)[0, 1] / np.sqrt(np.cov(x, aweights=w) * np.cov(y, aweights=w))


def interval(x, y, w=None, reps=4000):
    """95% bootstrap interval of the correlation, resampling states."""
    x, y = np.asarray(x), np.asarray(y)
    w = np.ones(len(x)) if w is None else np.asarray(w)
    i = np.random.default_rng(1).integers(0, len(x), (reps, len(x)))
    return np.nanpercentile([corr(x[k], y[k], w[k]) for k in i], [2.5, 97.5])


def ols(y, xs, w=None):
    """Coefficients (constant first) with heteroskedasticity-robust standard errors."""
    x = np.column_stack([np.ones(len(y)), *xs])
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    inv = np.linalg.inv(x.T @ (x * w[:, None]))
    beta = inv @ x.T @ (w * y)
    e = (y - x @ beta) * w
    v = inv @ ((x * e[:, None]).T @ (x * e[:, None])) @ inv * len(y) / (len(y) - x.shape[1])
    return beta, np.sqrt(np.diag(v))


def panel(a, b, band, lag=0):
    """Log birth rate on coupling (points) with state and year effects, 2010-2024 without 2020, weighted by women;
    standard errors clustered by state. lag=1: coupling a year earlier; lag=-1: a year later."""
    c = a[a.band == band].groupby(["state", "year"])[["women", "coupled"]].sum()
    x = (100 * c.coupled / c.women).drop(2020, level="year")
    y = np.log(b[(b.band == band) & (b.year >= 2010)].set_index(["fips", "year"]).asfr).rename_axis(["state", "year"])
    x.index = x.index.set_levels(x.index.levels[1] + lag, level="year")
    p = pd.DataFrame({"x": x, "y": y, "w": c.women}).drop(2020, level="year").dropna()
    st, yr = pd.get_dummies(p.index.get_level_values(0)), pd.get_dummies(p.index.get_level_values(1))
    z = np.column_stack([p.x, st, yr.iloc[:, 1:]]).astype(float)
    w = p.w.to_numpy() / p.w.mean()
    inv = np.linalg.pinv(z.T @ (z * w[:, None]))
    beta = inv @ z.T @ (w * p.y.to_numpy())
    e = (p.y.to_numpy() - z @ beta) * w
    s = np.array([(z[k] * e[k, None]).sum(0) for k in
                  (p.index.get_level_values(0) == f for f in p.index.get_level_values(0).unique())])
    return beta[0], np.sqrt((inv @ s.T @ s @ inv)[0, 0]), len(p)


def by_education(a, years0=EARLY, years1=LATE):
    """Within each education group: change in coupling (one half) vs change in the ACS birth rate (the other)."""
    x = a.assign(degree=a.education == DEGREE)
    x = x[x.band.isin(["25-29", "30-34"])]
    keys = ["state", "degree", "half"]

    def rates(y):
        g = x[x.year.isin(y)].groupby(keys)[["women", "coupled", "births_coupled", "births_uncoupled"]].sum()
        return 100 * g.coupled / g.women, 1000 * (g.births_coupled + g.births_uncoupled) / g.women

    (c0, f0), (c1, f1) = rates(years0), rates(years1)
    dc, df = (c1 - c0).unstack("half"), (100 * (f1 / f0 - 1)).unstack("half")
    w = x[x.year.isin(years0)].groupby(["state", "degree"]).women.sum()
    out = []
    for deg in (False, True):
        c, f, ww = (v.xs(deg, level="degree") for v in (dc, df, w))
        crossed = [corr(c[i], f[1 - i], ww) for i in (0, 1)]
        same = [corr(c[i], f[i], ww) for i in (0, 1)]
        out.append({"check": "within education, 25-34", "band": "degree" if deg else "no degree",
                    "r_crossed_halves": np.mean(crossed), "r_same_half": np.mean(same)})
    return out


def statistics(d, a, b):
    rows = []
    for band, g in d.groupby("band"):
        w = g.women_early
        for k in ("early", "late"):
            x, y = g[f"couple_{k}"], g[f"asfr_{k}"]
            beta, se = ols(y.to_numpy(), [x, g[f"degree_{k}"]])
            nodc = g.state != "District of Columbia"
            rows.append({"check": f"level {k}", "band": band, "r": corr(x, y), "r_weighted": corr(x, y, w),
                         "lo": interval(x, y)[0], "hi": interval(x, y)[1], "r_without_dc": corr(x[nodc], y[nodc]),
                         "r_degree_births": corr(g[f"degree_{k}"], y), "r_degree_couple": corr(g[f"degree_{k}"], x),
                         "reliability": corr(g[f"couple_{k}_h0"], g[f"couple_{k}_h1"]),
                         "slope": np.polyfit(x, y, 1)[0], "slope_given_degree": beta[1], "se_given_degree": se[1]})
        for k in ("mid", "late"):
            x, y = g[f"couple_change_{k}"], g[f"asfr_change_{k}"]
            half = [g[f"couple_{k}_h{h}"] - g[f"couple_early_h{h}"] for h in (0, 1)]
            rh = corr(*half, w)
            simple, sse = ols(y.to_numpy(), [x], w)
            beta, se = ols(y.to_numpy(), [x, g[f"degree_change_{k}"], g.asfr_early], w)
            lo, hi = interval(x, y, w)
            rel = 2 * rh / (1 + rh)
            rows.append({"check": f"change to {k}", "band": band, "r": corr(x, y), "r_weighted": corr(x, y, w),
                         "lo": lo, "hi": hi, "reliability": rel,
                         "r_corrected": corr(x, y, w) / np.sqrt(rel) if rel > 0 else np.nan,
                         "births_change_at_no_coupling_change": simple[0], "se_at_no_change": sse[0],
                         "slope": simple[1], "se": sse[1], "slope_given_degree": beta[1], "se_given_degree": se[1],
                         "r_degree_births": corr(g[f"degree_change_{k}"], y, w),
                         "mean_couple_change": np.average(x, weights=w), "mean_births_change": np.average(y, weights=w),
                         "states_couple_fell": int((x < 0).sum()), "states_births_fell": int((y < 0).sum()),
                         "sd_couple_change": x.std(), "sd_births_change": y.std()})
        x, y = g.couple_change_fixed_edu, g.asfr_change_late
        rows.append({"check": "change to late, education mix fixed", "band": band, "r": corr(x, y),
                     "r_weighted": corr(x, y, w), "mean_couple_change": np.average(x, weights=w)})
        for lag, name in ((0, "same year"), (1, "coupling a year before"), (-1, "coupling a year after")):
            s, se, n = panel(a, b, band, lag)
            rows.append({"check": f"panel, {name}", "band": band, "slope": 100 * s, "se": 100 * se, "n": n})
    return pd.DataFrame(rows + by_education(a))


def scatter(d, x, y, titles, xtitle, ytitle, title, hover, zero=False):
    fig = make_subplots(rows=1, cols=len(BANDS), subplot_titles=titles, shared_yaxes=True, horizontal_spacing=0.03)
    for j, band in enumerate(BANDS, start=1):
        g = d[d.band == band]
        size = 5 + 22 * np.sqrt(g.women_early / d.women_early.max())
        fig.add_trace(go.Scatter(
            x=g[x], y=g[y], mode="markers", text=g.state, showlegend=False, customdata=g[hover[0]],
            marker=dict(size=size, color="#2c7fb8", opacity=0.6, line=dict(width=0.5, color="white")),
            hovertemplate="%{text}<br>" + hover[1] + "<extra></extra>"), row=1, col=j)
        s, c = np.polyfit(g[x], g[y], 1, w=np.sqrt(g.women_early))
        xs = np.array([g[x].min(), g[x].max()])
        fig.add_trace(go.Scatter(x=xs, y=c + s * xs, mode="lines", showlegend=False, hoverinfo="skip",
                                 line=dict(color="#555", width=1, dash="dash")), row=1, col=j)
        if zero:
            fig.add_vline(x=0, line=dict(color="#999", width=1), row=1, col=j)
    if zero:
        fig.add_hline(y=0, line=dict(color="#999", width=1))
    fig.update_xaxes(title_text=xtitle, col=2)
    fig.update_yaxes(title_text=ytitle, col=1)
    fig.update_layout(template="plotly_white", hovermode="closest", title=title, margin=dict(t=90, b=70))
    return fig


def main():
    a, b = load()
    d = build(a, b)
    stats = statistics(d, a, b)
    d.round(3).to_csv(OUT / "coupling_vs_births_by_state_us.csv", index=False)
    stats.round(4).to_csv(OUT / "coupling_vs_births_by_state_us_stats.csv", index=False)
    titles = [f"Women {b}" for b in BANDS]
    hover = (["couple_early", "couple_late", "asfr_early", "asfr_late", "degree_late"],
             "In a couple: %{customdata[0]:.1f}% to %{customdata[1]:.1f}%<br>Births per 1,000 women: "
             "%{customdata[2]:.0f} to %{customdata[3]:.0f}<br>With a degree, 2022–2024: %{customdata[4]:.0f}%")
    write_html(scatter(d, "couple_late", "asfr_late", titles, "% living in a couple", "Births per 1,000 women",
                       "Coupling and birth rates by US state, 2022–2024", hover),
               OUT / "coupling_vs_births_by_state_us_level.html")
    write_html(scatter(d, "couple_change_late", "asfr_change_late", titles, "Change in % in a couple (points)",
                       "Change in birth rate (%)", "Change by US state, 2010–2012 to 2022–2024", hover, zero=True),
               OUT / "coupling_vs_births_by_state_us_change.html")
    write_html(scatter(d, "degree_late", "asfr_late", titles, "% with a bachelor's degree or more",
                       "Births per 1,000 women", "Education and birth rates by US state, 2022–2024", hover),
               OUT / "coupling_vs_births_by_state_us_education.html")
    with pd.option_context("display.width", 250, "display.max_columns", 40, "display.max_rows", 100):
        for c, g in stats.groupby("check", sort=False):
            print("\n##", c)
            print(g.dropna(axis=1, how="all").drop(columns="check").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
