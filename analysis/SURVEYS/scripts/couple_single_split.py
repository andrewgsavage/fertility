"""Charts and data for docs/research/couples-and-singles-sex.md (with sex_active_births.py).

Split the rise in no sex into fewer people in couples and less sex among couples and among singles.

Change in the share with no sex = change in the share in couples x average gap between singles and couples
(composition) + change among couples x average share in couples + change among singles x average share single
(Kitagawa, averaging the two dates). Couples in the US are married or cohabiting.

US: NSFG 2002, 2006-2010, 2011-2015 and 2015-2019 public-use files, ages 18-44; 95% intervals from 400 Rao-Wu bootstrap
replicates over the files' strata (SEST) and clusters (SECU). 2022-2023 is left out (new design).
France: CSF 2006 and 2023 figures for couples, singles and everyone (2024 report, p. 23). The share in couples isn't
printed and is solved from the three; 1992 is left out because the solved share rises 13-16 points to 2006.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/couple_single_split.py
"""

import nsfg_measures as m
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plotting import write_html

OUT = REPO / "research" / "data"
CHARTS = outputs_dir("SURVEYS")
PERIODS = {"2002": "2002", "2006-2010": "2006-2010", "2011-2013": "2011-2015", "2013-2015": "2011-2015",
           "2015-2017": "2015-2019", "2017-2019": "2015-2019"}
BANDS = [(18, 24), (25, 34), (35, 44)]
MEASURES = {"no opposite-sex partner in past 12 months": "nopart", "no vaginal intercourse in past 4 weeks": "no4",
            "never had vaginal intercourse": "never", "mean times vaginal intercourse in past 4 weeks (capped at 60)": "freq"}
ROUNDS = {"2002": 2002, "2006-2010": 2008, "2011-2015": 2013, "2015-2019": 2017}  # label: midpoint
REPS = 400


def load(periods=PERIODS, youngest=18):
    files = list(periods.values())
    out = []
    for period, pooled in periods.items():
        fd, fs, md, ms, w = m.WAVES[period]
        for sex, dat, dct, freq in [("female", fd, fs, "pst4wksx"), ("male", md, ms, "sexfreq")]:
            secu = "secu_r" if (period, sex) == ("2002", "female") else "secu"
            d = m.read(dat, dct, m.COLS + [freq, w, "sest", secu]).rename(columns={w: "w", freq: "f", secu: "secu"})
            # two 2-year files make one 4-year period: share the weights, keep their strata apart
            out.append(d.assign(period=pooled, sex=sex, w=d.w / files.count(pooled),
                                stratum=period + "/" + d.sest.astype(int).astype(str)))
    d = pd.concat(out, ignore_index=True)
    d["never"] = d.hadsex.map({1: 0.0, 2: 1.0})
    d["parts"] = d.parts1yr.where(d.parts1yr < 90).mask(d.never == 1, 0)
    f = d.f.where(d.f < 990)
    d["f4"] = f.mask(f.isna() & (d.parts == 0), 0)
    d["nopart"] = (d.parts == 0).astype(float).where(d.parts.notna())
    d["no4"] = (d.f4 == 0).astype(float).where(d.f4.notna())
    d["freq"] = d.f4.clip(upper=60)
    d["couple"] = d.rmarital.isin([1, 2])
    return d[d.rmarital.notna() & d.ager.between(youngest, 44)]


def rao_wu(d, rng):
    """Replicate weight factors: in each stratum draw n-1 of its n clusters with replacement."""
    cl = d[["stratum", "secu"]].drop_duplicates()
    key = pd.MultiIndex.from_frame(cl)
    f = np.zeros((len(cl), REPS))
    strata = cl.stratum.to_numpy()
    for s in np.unique(strata):
        ix = np.flatnonzero(strata == s)
        n = len(ix)
        assert n > 1, s
        draws = rng.multinomial(n - 1, [1 / n] * n, size=REPS).T
        f[ix] = draws * n / (n - 1)
    return f[key.get_indexer(pd.MultiIndex.from_frame(d[["stratum", "secu"]]))]


def stats(y, c, w):
    """Share in couples, value among couples and singles; w is people x replicates."""
    tot, cw = w.sum(0), w[c].sum(0)
    return cw / tot, (y[c, None] * w[c]).sum(0) / cw, (y[~c, None] * w[~c]).sum(0) / (tot - cw)


def split(a, b):
    (p0, c0, s0), (p1, c1, s1) = a, b
    p, gap = (p0 + p1) / 2, (c0 + c1) / 2 - (s0 + s1) / 2
    return {"composition": (p1 - p0) * gap, "couples": (c1 - c0) * p, "singles": (s1 - s0) * (1 - p),
            "total": p1 * c1 + (1 - p1) * s1 - p0 * c0 - (1 - p0) * s0}


def usa():
    d = load()
    rng = np.random.default_rng(0)
    rep = {}
    rows, levels = [], []
    for k, g in d.groupby(["period", "sex"]):
        rep[k] = (g, np.column_stack([np.ones(len(g)), rao_wu(g, rng)]) * g.w.to_numpy()[:, None])
    for sex in ("female", "male"):
        for lo, hi in BANDS:
            for name, col in MEASURES.items():
                st = {}
                unit = 1 if col == "freq" else 100
                for per in ROUNDS:
                    g, w = rep[per, sex]
                    ok = (g.ager.between(lo, hi) & g[col].notna()).to_numpy()
                    st[per] = stats(g[col].to_numpy()[ok], g.couple.to_numpy()[ok], w[ok])
                    ci = [np.nanpercentile(x[1:], [2.5, 97.5]) for x in st[per]]
                    nc = int(g.couple[ok].sum())
                    tot = st[per][0] * st[per][1] + (1 - st[per][0]) * st[per][2]
                    ci.append(np.nanpercentile(tot[1:], [2.5, 97.5]))
                    for who, v, (a, b), u, n in zip(("share in couples", "couples", "singles", "everyone"), [*st[per], tot], ci,
                                                    (100, unit, unit, unit), (ok.sum(), nc, ok.sum() - nc, ok.sum()), strict=True):
                        levels.append(dict(survey="NSFG", country="USA", year=per, sex=sex, age_low=lo, age_high=hi,
                                           measure=name, group=who, value=u * v[0], ci_low=u * a, ci_high=u * b, n=int(n)))
                for start in ("2002", "2006-2010"):
                    for part, v in split(st[start], st["2015-2019"]).items():
                        a, b = np.percentile(v[1:], [2.5, 97.5])
                        rows.append(dict(survey="NSFG", country="USA", period=f"{start} to 2015-2019", sex=sex, age_low=lo,
                                         age_high=hi, measure=name, part=part, value=unit * v[0], ci_low=unit * a,
                                         ci_high=unit * b))
    return rows, levels


def france():
    d = pd.read_csv(OUT / "survey_csf_sex_past_year.csv", dtype={"year": str})
    d = d[(d.measure == "had_sex_past_12_months") & d.locator.str.startswith("p. 23")]
    who = {"in a couple": "couples", "single (célibataire)": "singles", "all, mainland France": "all"}
    w = 100 - d.assign(g=d.denominator.map(who)).pivot_table(index=["sex", "age_low", "age_high", "year"], columns="g", values="value")
    w["p"] = (w.singles - w["all"]) / (w.singles - w.couples)
    print(w.round(3).to_string())
    rows = []
    for (sex, lo, hi), g in w.groupby(level=[0, 1, 2]):
        g = g.droplevel([0, 1, 2])
        a, b = ((g.loc[y, "p"], g.loc[y, "couples"], g.loc[y, "singles"]) for y in ("2006", "2023"))
        for part, v in split(a, b).items():
            rows.append(dict(survey="CSF", country="FRA", period="2006 to 2023", sex={"women": "female", "men": "male"}[sex],
                             age_low=lo, age_high=hi, measure="no sex in past 12 months", part=part, value=v))
    return rows


LINES = {"singles": ("Singles", "#d95f02"), "everyone": ("Everyone", "#555555"), "couples": ("Couples", "#1b9e77")}


def lines(levels, measure, groups, title, ytitle, out):
    """Rows women and men, one column per age band, a line per group over survey rounds."""
    d = levels[(levels.measure == measure) & levels.group.isin(groups)]
    fig = make_subplots(rows=2, cols=3, shared_xaxes=True, shared_yaxes=True, horizontal_spacing=0.03, vertical_spacing=0.12,
                        subplot_titles=[f"{s}, {a}–{b}" for s in ("Women", "Men") for a, b in BANDS])
    for i, sex in enumerate(("female", "male"), 1):
        for j, (lo, _) in enumerate(BANDS, 1):
            for k, (label, color) in groups.items():
                g = d[(d.sex == sex) & (d.age_low == lo) & (d.group == k)]
                fig.add_trace(go.Scatter(x=g.year.map(ROUNDS), y=g.value, name=label, legendgroup=k, showlegend=len(groups) > 1 and i == j == 1,
                                         mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8),
                                         error_y=dict(type="data", symmetric=False, array=g.ci_high - g.value,
                                                      arrayminus=g.value - g.ci_low, thickness=1, width=3),
                                         customdata=g[["year", "ci_low", "ci_high"]],
                                         hovertemplate=label + " %{customdata[0]}: %{y:.1f} (%{customdata[1]:.1f}–%{customdata[2]:.1f})<extra></extra>"),
                              row=i, col=j)
    style(fig, title)
    fig.update_xaxes(range=[2000, 2019], tickvals=[2005, 2010, 2015], showticklabels=True)
    fig.update_yaxes(range=[0, 1.05 * d.ci_high.max()])
    fig.update_yaxes(title_text=ytitle, col=1)
    write_html(fig, CHARTS / out)


def style(fig, title):
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01, y=0.98, yanchor="top"), hovermode="closest",
                      margin=dict(t=105, r=20, l=60, b=45), legend=dict(orientation="h", x=0, y=1.08, yanchor="bottom"))
    fig.update_annotations(font_size=13)


def french_lines():
    d = pd.read_csv(OUT / "survey_csf_sex_past_year.csv", dtype={"year": str})
    d = d[(d.measure == "had_sex_past_12_months") & d.locator.str.startswith("p. 23") & (d.age_high == 29)]
    who = {"in a couple": "couples", "single (célibataire)": "singles", "all, mainland France": "everyone"}
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Women, 18–29", "Men, 18–29"])
    for j, sex in enumerate(("women", "men"), 1):
        for k, (label, color) in LINES.items():
            g = d[(d.sex == sex) & (d.denominator.map(who) == k)].sort_values("year")
            fig.add_trace(go.Scatter(x=g.year.astype(int), y=100 - g.value, name=label, legendgroup=k, showlegend=j == 1,
                                     mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8),
                                     hovertemplate=label + " %{x}: %{y:.1f}%<extra></extra>"), row=1, col=j)
    style(fig, "No sex in the past year, France (CSF)")
    fig.update_xaxes(range=[1989, 2026], tickvals=[1992, 2006, 2023])
    fig.update_yaxes(range=[0, 55], ticksuffix="%")
    write_html(fig, CHARTS / "couples_singles_france.html")


if __name__ == "__main__":
    fr = french_lines() or france()
    us, levels = usa()
    r = pd.DataFrame(us + fr).round(2)
    r.to_csv(OUT / "survey_couple_single_split.csv", index=False, lineterminator="\n")
    lv = pd.DataFrame(levels)
    part = "no opposite-sex partner in past 12 months"
    lines(lv, part, LINES, "No opposite-sex partner in the past year, US (NSFG)", "% of group", "couples_singles_us.html")
    lines(lv, part, {"share in couples": ("Married or cohabiting", "#4c5fa8")}, "Share married or cohabiting, US (NSFG)", "% of women or men",
          "couples_singles_us_share.html")
    lines(lv, "mean times vaginal intercourse in past 4 weeks (capped at 60)", {k: LINES[k] for k in ("couples", "singles")},
          "Mean times had vaginal intercourse in the past four weeks, US (NSFG)", "Times", "couples_singles_us_frequency.html")
    lv.round(2).to_csv(OUT / "survey_nsfg_couple_single_levels.csv", index=False, lineterminator="\n")
    pd.set_option("display.width", 250)
    r["v"] = r.value.round(1).astype(str) + r.apply(lambda x: "" if pd.isna(x.ci_low) else f" ({x.ci_low:.1f},{x.ci_high:.1f})", axis=1)
    print(r.pivot(index=["measure", "period", "sex", "age_low", "age_high"], columns="part", values="v").to_string())
