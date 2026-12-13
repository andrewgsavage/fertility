"""Charts and data for docs/research/couples-and-singles-sex.md.

How far births would have changed had only the share of women having sex changed, against what births did.

Births per woman = share sexually active x births per active woman. The "implied" change is the first factor's
ratio alone, so it assumes the women who stopped (or never started) would have had births at the average rate of
active women their age.

US: NSFG women 15-29 (never had vaginal intercourse, partner in past 12 months, vaginal intercourse in past
4 weeks), with 95% intervals from Rao-Wu bootstrap replicates (couple_single_split.py), against HFD births and
first births. Births are taken about a year later than the interviews: NSFG 2002 with births in 2003, 2006-10 with
2007-10, 2011-15 with 2012-15, 2015-19 with 2016-19. Pregnancies (births + abortions) exist from 2013 only
(CDC's reporting areas), so they are compared from 2011-15.
England & Wales: Natsal never had sex, women 16-24, 2010-12 and 2022-24 (Britain), against births and pregnancies
of women under 25, 2011 and 2023 (analysis/eurostat/outputs/young_pregnancy_rates.csv), and HFD births and first births 2013 and 2022.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/sex_active_births.py
"""

import couple_single_split as cs
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import age_to_int, read_hfd
from common.paths import REPO, outputs_dir
from common.plotting import write_html

OUT = REPO / "research" / "data" / "survey_sex_active_births.csv"
CHARTS = outputs_dir("SURVEYS")
BIRTH_YEARS = {"2002": (2003, 2003), "2006-2010": (2007, 2010), "2011-2015": (2012, 2015), "2015-2019": (2016, 2019)}
BANDS = [(15, 19), (20, 24), (25, 29)]
ACTIVE = {"ever had sex": "never", "partner in past year": "nopart", "sex in past 4 weeks": "no4"}


def births(code, lo, hi, y0, y1):
    """Births and first births per 1,000 women of these ages, pooled over the years."""
    b = read_hfd("birthsRRbo.txt")
    e = read_hfd("exposRR.txt")
    sel = []
    for d in (b, e):
        d["a"] = age_to_int(d.Age)
        sel.append(d[(d.Code == code) & d.Year.between(y0, y1) & d.a.between(lo, hi)])
    b, e = sel
    n = (y1 - y0 + 1) * (hi - lo + 1)
    assert len(b) == n and len(e) == n, (code, len(b), len(e), n)
    w = e.Exposure.sum()
    return 1000 * b.Total.sum() / w, 1000 * b.B1.sum() / w


def pregnancies(country, ages, y0, y1):
    """Births plus abortions, and births, per 1,000 women, pooled over years and ages."""
    d = pd.read_csv(REPO / "analysis" / "eurostat" / "outputs" / "young_pregnancy_rates.csv")
    d = d[(d.country == country) & d.age.isin(ages) & d.year.between(y0, y1)]
    assert len(d) == len(ages) * (y1 - y0 + 1), (country, ages, len(d))
    # pregnancies = births / (1 - abortion share): US abortions cover 43 areas, its births all of them
    preg = (d.births / (1 - d.abortion_share)).sum()
    return 1000 * preg / d.women.sum(), 1000 * d.births.sum() / d.women.sum()


def row(country, start, end, lo, hi, what, value, a=np.nan, b=np.nan):
    return dict(country=country, start=start, end=end, age_low=lo, age_high=hi, measure=what, change_pct=value,
                ci_low=a, ci_high=b)


def usa():
    d = cs.load(cs.PERIODS, 15)
    d = d[(d.sex == "female") & d.ager.between(15, 44)]
    rng = np.random.default_rng(0)
    share = {}
    for per, g in d.groupby("period"):
        w = np.column_stack([np.ones(len(g)), cs.rao_wu(g, rng)]) * g.w.to_numpy()[:, None]
        for lo, hi in BANDS:
            for name, col in ACTIVE.items():
                ok = (g.ager.between(lo, hi) & g[col].notna()).to_numpy()
                y = 1 - g[col].to_numpy()[ok]
                share[per, lo, name] = (y[:, None] * w[ok]).sum(0) / w[ok].sum(0)
                print(per, lo, hi, name, "share active %.1f n=%d" % (100 * share[per, lo, name][0], ok.sum()))
    chart(share)
    rows = []
    for start in ("2002", "2006-2010", "2011-2015"):
        for lo, hi in BANDS:
            r0, r1 = (births("USA", lo, hi, *BIRTH_YEARS[p]) for p in (start, "2015-2019"))
            a = ("USA", start, "2015-2019", lo, hi)
            rows.append(row(*a, "births", 100 * (r1[0] / r0[0] - 1)))
            rows.append(row(*a, "first births", 100 * (r1[1] / r0[1] - 1)))
            if start == "2011-2015":
                g = {15: "Under 20", 20: "20–24", 25: "25–29"}[lo]
                p0, p1 = pregnancies("United States", [g], 2013, 2015), pregnancies("United States", [g], 2016, 2019)
                rows.append(row(*a, "pregnancies", 100 * (p1[0] / p0[0] - 1)))
                print("US", g, "births 2013-15 to 2016-19, abortion file", round(100 * (p1[1] / p0[1] - 1), 1))
            for name in ACTIVE:
                q = 100 * (share["2015-2019", lo, name] / share[start, lo, name] - 1)
                rows.append(row(*a, f"implied by {name}", q[0], *np.percentile(q[1:], [2.5, 97.5])))
    return rows


def britain():
    n = pd.read_csv(REPO / "research" / "data" / "survey_natsal_never_had_sex.csv")
    n = n[(n.measure == "never_had_sex") & (n.sex == "women")].set_index("year").value
    s0, s1 = 100 - n["2010-12"], 100 - n["2022-24"]
    ages = ["Under 20", "20–24"]
    p0, p1 = pregnancies("England & Wales", ages, 2011, 2011), pregnancies("England & Wales", ages, 2023, 2023)
    f0, f1 = births("GBRTENW", 15, 24, 2013, 2013), births("GBRTENW", 15, 24, 2022, 2022)
    a = ("GBR", "2010-12", "2022-24", 16, 24)
    print("E&W under 25: pregnancies %.1f to %.1f, births %.1f to %.1f; active %.1f to %.1f" % (p0[0], p1[0], p0[1], p1[1], s0, s1))
    # interval: published 95% CI of the 2022-24 share never had sex (Clifton 2026, p. 8: 32.6-43.1) only
    return [row(*a, "births", 100 * (p1[1] / p0[1] - 1)), row(*a, "births 2013 to 2022", 100 * (f1[0] / f0[0] - 1)),
            row(*a, "first births 2013 to 2022", 100 * (f1[1] / f0[1] - 1)),
            row(*a, "pregnancies", 100 * (p1[0] / p0[0] - 1)),
            row(*a, "implied by ever had sex", 100 * (s1 / s0 - 1), 100 * ((100 - 43.1) / s0 - 1),
                100 * ((100 - 32.6) / s0 - 1))]


def chart(share):
    """Share sexually active by survey round, and births per 1,000 women by year, at the same ages."""
    colors = dict(zip(ACTIVE, ["#1b9e77", "#7570b3", "#d95f02"]))
    titles = [f"{a}–{b}" for a, b in BANDS]
    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.03, subplot_titles=titles)
    for j, (lo, _) in enumerate(BANDS, 1):
        for name, color in colors.items():
            v = np.array([100 * share[p, lo, name] for p in cs.ROUNDS])
            a, b = np.percentile(v[:, 1:], [2.5, 97.5], axis=1)
            fig.add_trace(go.Scatter(x=list(cs.ROUNDS.values()), y=v[:, 0], name=name.capitalize(), legendgroup=name, showlegend=j == 1,
                                     mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8),
                                     error_y=dict(type="data", symmetric=False, array=b - v[:, 0], arrayminus=v[:, 0] - a,
                                                  thickness=1, width=3), customdata=np.column_stack([list(cs.ROUNDS), a, b]),
                                     hovertemplate=name.capitalize() + " %{customdata[0]}: %{y:.1f}% (%{customdata[1]:.1f}–%{customdata[2]:.1f})<extra></extra>"),
                          row=1, col=j)
    cs.style(fig, "Women sexually active, by age, US (NSFG)")
    fig.update_xaxes(range=[2000, 2019], tickvals=[2005, 2010, 2015])
    fig.update_yaxes(range=[0, 102], ticksuffix="%")
    write_html(fig, CHARTS / "sex_active_us.html")
    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.03, subplot_titles=titles)
    years = range(2000, 2020)
    for j, (lo, hi) in enumerate(BANDS, 1):
        v = [births("USA", lo, hi, y, y) for y in years]
        for k, (label, color) in enumerate([("All births", "#555555"), ("First births", "#d62728")]):
            fig.add_trace(go.Scatter(x=list(years), y=[x[k] for x in v], name=label, legendgroup=label, showlegend=j == 1, mode="lines",
                                     line=dict(color=color, width=2), hovertemplate=label + " %{x}: %{y:.1f}<extra></extra>"), row=1, col=j)
    cs.style(fig, "Births per 1,000 women, by age, US (HFD)")
    fig.update_xaxes(range=[1999, 2020], tickvals=[2005, 2010, 2015])
    fig.update_yaxes(rangemode="tozero")
    write_html(fig, CHARTS / "sex_active_us_births.html")


if __name__ == "__main__":
    r = pd.DataFrame(usa() + britain()).round(2)
    r.to_csv(OUT, index=False, lineterminator="\n")
    pd.set_option("display.width", 250)
    r["v"] = r.change_pct.round(1).astype(str) + r.apply(lambda x: "" if pd.isna(x.ci_low) else f" ({x.ci_low:.1f},{x.ci_high:.1f})", axis=1)
    print(r.pivot(index=["country", "start", "age_low"], columns="measure", values="v").fillna("").to_string())
