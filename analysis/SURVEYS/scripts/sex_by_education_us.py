"""US: sex and coupling by education, ages 25-34, NSFG 2002 to 2015-19, with bootstrap intervals.

Degree is a bachelor's degree or more (HIEDUC >= 12). Ages 25-34 because education is mostly unfinished before 25.
Never had vaginal intercourse (HADSEX); no opposite-sex partner in the past 12 months (PARTS1YR, the never-had-sex
counted as none); the second also among those neither married nor cohabiting. 2022-23 is left out: mostly web, not
comparable. Pooled rounds use each file's own weight, halved. 95% intervals: Rao-Wu bootstrap of sampling units.

Input: the NSFG files listed in nsfg_measures.py. Outputs: analysis/SURVEYS/outputs/sex_by_education_us.csv, _changes.csv, .html, _singles.html
  and sex_by_school_track_finland.html (from research/data/survey_kouluterveyskysely_ever_sex.csv).
Run from the repo root: pixi run python analysis/SURVEYS/scripts/sex_by_education_us.py
"""

import re
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import nsfg_measures as nsfg
from common.assortative import BLUE, ORANGE
from common.paths import REPO, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("SURVEYS")
PERIOD = {"2002": "2002", "2006-2010": "2006–10", "2011-2013": "2011–15", "2013-2015": "2011–15",
          "2015-2017": "2015–19", "2017-2019": "2015–19"}
MID = {"2002": 2002, "2006–10": 2008, "2011–15": 2013, "2015–19": 2017}
EDU = {"No degree": ORANGE, "Degree": BLUE}
MEASURES = ["Never had sex", "No partner in past year", "No partner in past year, among singles",
            "Living with a partner"]
SEXES = ["Women", "Men"]
REPS = 500


def load():
    out = []
    for wave, (fd, fs, md, ms, w) in nsfg.WAVES.items():
        if wave not in PERIOD:
            continue
        for sex, dat, dct in (("Women", fd, fs), ("Men", md, ms)):
            spec = (nsfg.DIR / dct).read_text("latin1").lower()
            psu = "secu" if re.search(r"\ssecu\s", spec) else "secu_r"
            d = nsfg.read(dat, dct, ["ager", "hadsex", "parts1yr", "rmarital", "hieduc", "sest", psu, w])
            out.append(d.rename(columns={w: "w", psu: "secu"}).assign(sex=sex, wave=wave))
    d = pd.concat(out, ignore_index=True)
    d = d[d.ager.between(25, 34) & d.hieduc.between(5, 15)].reset_index(drop=True)
    d["period"] = d.wave.map(PERIOD)
    d.loc[d.period.isin(["2011–15", "2015–19"]), "w"] /= 2
    d["edu"] = np.where(d.hieduc >= 12, "Degree", "No degree")
    d["stratum"] = d.wave + "/" + d.sest.astype(int).astype(str)
    d["psu"] = d.stratum + "/" + d.secu.astype(int).astype(str)
    never = d.hadsex.map({1: 0.0, 2: 1.0})
    parts = d.parts1yr.where(d.parts1yr < 90).mask(never == 1, 0)
    none = (parts == 0).astype(float).where(parts.notna())
    couple = d.rmarital.isin([1, 2])
    d[MEASURES[0]], d[MEASURES[1]], d[MEASURES[2]], d[MEASURES[3]] = never, none, none.mask(couple), couple.astype(float)
    return d


def replicate_weights(d, rng):
    """Rao-Wu: n-1 sampling units drawn with replacement in each stratum."""
    units = d[["stratum", "psu"]].drop_duplicates()
    mult = np.ones(len(units))
    for idx in units.reset_index(drop=True).groupby("stratum").groups.values():
        n = len(idx)
        if n > 1:
            mult[idx] = np.bincount(rng.integers(0, n, n - 1), minlength=n) * n / (n - 1)
    return d.psu.map(dict(zip(units.psu, mult))).to_numpy()


def estimate(cells, w):
    r = {k: 100 * np.average(v, weights=w[i]) for k, (i, v) in cells.items()}
    for m in MEASURES:
        for s in SEXES:
            for p0 in ("2002", "2006–10"):
                ch = {e: r[m, s, e, "2015–19"] - r[m, s, e, p0] for e in EDU}
                for e in EDU:
                    r[m, s, e, f"change from {p0}"] = ch[e]
                r[m, s, "No degree minus degree", f"change from {p0}"] = ch["No degree"] - ch["Degree"]
    return r


def us():
    d = load()
    cells = {}
    for m in MEASURES:
        ok = d[d[m].notna()]
        for (s, e, p), g in ok.groupby(["sex", "edu", "period"]):
            cells[m, s, e, p] = (g.index.to_numpy(), g[m].to_numpy())
    w, rng = d.w.to_numpy(), np.random.default_rng(1)
    point = estimate(cells, w)
    boot = pd.DataFrame([estimate(cells, w * replicate_weights(d, rng)) for _ in range(REPS)])
    r = pd.DataFrame([(*k, v, *np.percentile(boot[k], [2.5, 97.5]), len(cells[k][0]) if k in cells else np.nan)
                      for k, v in point.items()], columns=["measure", "sex", "edu", "period", "value", "lo", "hi", "n"])
    change = r.period.str.startswith("change")
    r[~change].round(2).to_csv(OUT / "sex_by_education_us.csv", index=False)
    r[change].drop(columns="n").round(2).to_csv(OUT / "sex_by_education_us_changes.csv", index=False)
    print(r.round(1).to_string())
    for name, ms in (("sex_by_education_us", MEASURES[:2]), ("sex_by_education_us_singles", MEASURES[2:3])):
        plot(r[~change], ms, name)


def plot(r, ms, name):
    fig = make_subplots(rows=len(ms), cols=2, shared_xaxes="all", shared_yaxes="rows", horizontal_spacing=0.04,
                        vertical_spacing=0.14, subplot_titles=[f"{m}: {s.lower()}" for m in ms for s in SEXES])
    for i, m in enumerate(ms):
        for j, s in enumerate(SEXES):
            for k, (e, color) in enumerate(EDU.items()):
                g = r[(r.measure == m) & (r.sex == s) & (r.edu == e)].assign(x=lambda t: t.period.map(MID)).sort_values("x")
                fig.add_trace(go.Scatter(
                    x=g.x + (k - 0.5) * 0.4, y=g.value, name=e, legendgroup=e, showlegend=i == j == 0, mode="lines+markers",
                    line=dict(color=color, width=2), marker=dict(size=8), customdata=g[["period", "lo", "hi", "n"]],
                    error_y=dict(type="data", symmetric=False, array=g.hi - g.value, arrayminus=g.value - g.lo,
                                 color=color, thickness=1, width=0),
                    hovertemplate=f"{s}, {e.lower()}, %{{customdata[0]}}: %{{y:.1f}}% (%{{customdata[1]:.1f}} to "
                                  "%{customdata[2]:.1f})<br>n = %{customdata[3]}<extra></extra>"), row=i + 1, col=j + 1)
    title = "US, ages 25–34, by education"
    write_html(finish(fig, title, list(MID.values()), list(MID)), OUT / f"{name}.html")


def finish(fig, title, vals, text):
    fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    fig.update_xaxes(tickvals=vals, ticktext=text, showticklabels=True)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01), hovermode="closest",
                      margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.08, x=0))
    return fig


def finland():
    d = pd.read_csv(REPO / "research" / "data" / "survey_kouluterveyskysely_ever_sex.csv")
    tracks = {"Vocational": ("vocational institutions", ORANGE), "General": ("general upper secondary", BLUE)}
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Girls", "Boys"])
    for j, sex in enumerate(("female", "male")):
        for t, (text, color) in tracks.items():
            g = d[(d.sex == sex) & d.denominator.str.endswith(text)].sort_values("year")
            fig.add_trace(go.Scatter(x=g.year, y=g.value, name=t, legendgroup=t, showlegend=j == 0, mode="lines+markers",
                                     line=dict(color=color, width=2), marker=dict(size=8),
                                     hovertemplate=t + " %{x}: %{y}%<extra></extra>"), row=1, col=j + 1)
    finish(fig, "Finland, upper secondary years 1–2: ever had sex, by school track",
           [2000, 2005, 2010, 2015, 2020, 2025], ["2000", "2005", "2010", "2015", "2020", "2025"])
    write_html(fig, OUT / "sex_by_school_track_finland.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    us()
    finland()
