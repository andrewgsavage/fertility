"""First-birth conditional ASFR against the coupling rate, every country with both, as
connected time series, with separate age choices for the coupling rate (x) and the
first-birth rate (y).

y: first births per childless woman (HFD mi.txt, m1x), pooled over the chosen single ages
   with HFD childless-women exposures (exposRRpa.txt, E0x) as weights. UK: England and
   Wales reconstruction from ONS cohort table 3 (ages 21-45 only).
x: % married or cohabiting.
   - ILO, women, 15-24 / 25-34 / 35-44 (coupling_ilo.py), where ILO records cohabitation.
   - National statistics offices, women, any age band (analysis/NSO/scripts/coupling_nso.py): Denmark,
     Finland, Netherlands (registers, single-year ages) and the US (CPS, 25-34 only).
   - FT, both sexes, 25-34 only (analysis/FT/scripts/ft_coupling.py), for the rest.
The rates and coupling loaders are in common/coupling_hfd.py (shared with UN/, eurostat/, DHS/).

Inputs (not tracked in git): data/HFD/HFD/mi.txt and exposRRpa.txt (humanfertility.org),
plus the CSV outputs of coupling_ilo.py and ft_coupling.py.
"""

import math

import pandas as pd
import plotly.colors as pc

from common.coupling_hfd import (FIRST_YEAR, FT_CODES, ILO_CODES, NSO_CODES, X_AGES, Y_OPTS, coupling,
                                 hfd_first_birth_rates, uk_first_birth_rates)
from common.paths import outputs_dir
from common.ratio_lines import write_ratio_lines
from common.plotting import write_html
from common.trend_arrows import from_year, trend_arrows_fig, write_trend_arrows

OUTDIR = outputs_dir("ILO")
FROM_YEAR = 2000  # first year on docs/background/coupling.md; all years on detail/coupling-and-motherhood.md

# Grids: coupling at 15-24 and 25-34, each against % of the same women with a child in the same
# year (GRID0), and 2 years on (GRID: ages +2, two years later), for the gap between forming a
# couple and a first birth.
GRID0 = [("mothers 15-24", "15-24"), ("mothers 25-34", "25-34")]
GRID = [("mothers 15-24 +2y", "15-24"), ("mothers 25-34 +2y", "25-34")]
COLS = 2
GRID_Y = {"mothers 15-24": "% of women aged 15-24 with a child",
          "mothers 25-34": "% of women aged 25-34 with a child",
          "mothers 15-24 +2y": "% of the same women with a child 2 years later (aged 17-26)",
          "mothers 25-34 +2y": "% of the same women with a child 2 years later (aged 27-36)"}
# Each panel's range on both axes (15-24 stays below 40%), with
# gridlines that form squares.
PANEL_RANGE = {"15-24": (40, 10), "25-34": (100, 20)}


def grid_titles(grid, ratio=False):
    """Panel titles: the coupling ages, and the same women's ages when % with a child is taken."""
    out = []
    for yk, xa in grid:
        if not yk.endswith("+2y"):
            out.append(f"Child {xa} ÷ couple {xa}" if ratio else f"Aged {xa}: in a couple, with a child")
            continue
        lo, hi = (int(v) + 2 for v in xa.split("-"))
        out.append(f"Child {lo}-{hi}, 2 years later ÷ couple {xa}" if ratio
                   else f"In a couple {xa}, with a child at {lo}-{hi} 2 years later")
    return out


def build_series():
    rates = pd.concat([hfd_first_birth_rates(), uk_first_birth_rates()], ignore_index=True)
    cp = coupling()
    names = {**{k: f"{v} (ILO, women)" for k, v in ILO_CODES.items()},
             **{k: f"{v} (register, women)" for k, v in NSO_CODES.items()},
             **{k: f"{v} (FT, both sexes)" for k, v in FT_CODES.items()}}
    names["USA"] = "US (CPS, women)"
    names["UK"] = "UK (FT, both sexes; births E&W)"
    colors = pc.qualitative.D3 + ["#000000", "#e6ab02", "#1b9e77"]
    series = []
    for i, code in enumerate(names):
        r = rates[rates.code == code].set_index("year")
        c = cp[cp.code == code]
        years = sorted(y for y in set(r.index) & set(c.year) if y >= FIRST_YEAR)
        if not years:
            print("no overlap:", code)
            continue
        x = {a: [c[(c.age == a) & (c.year == y)].share.squeeze() if ((c.age == a) & (c.year == y)).any()
                 else None for y in years] for a in X_AGES}
        y = {k: [None if k not in r or pd.isna(r.at[yr, k]) else float(r.at[yr, k]) for yr in years]
             for k in {**Y_OPTS, **GRID_Y}}
        series.append({"name": names[code], "code": code, "color": colors[i % len(colors)],
                       "years": years, "x": x, "y": y})
    return series


def grid_axes(grid):
    """Axis titles, and each panel's own range and gridlines (PANEL_RANGE), the same on x and y."""
    axes = {}
    for i, (_, xa) in enumerate(grid):
        n = "" if i == 0 else str(i + 1)
        top, dtick = PANEL_RANGE[xa]
        grid_kw = dict(range=[0, top], dtick=dtick, tick0=0, matches=None, showticklabels=True)
        axes[f"xaxis{n}"] = dict(title_text=f"% married or cohabiting, {xa}", **grid_kw)
        axes[f"yaxis{n}"] = dict(title_text="% with a child" if i % COLS == 0 else None, **grid_kw)
    return axes


def write_grid(series, grid, suffix="", height=None):
    """Trend-arrow grid and its ratio lines, one panel per (age, coupling age group) in grid."""
    # One figure: shared x and y, one 0-to-top range for every panel and both axes,
    # so slopes and levels compare across panels.
    write_trend_arrows(
        OUTDIR / f"coupling_vs_mothers_grid{suffix}.html", [s | {"label": s["code"]} for s in series],
        {xa: f"% married or cohabiting, {xa}" for _, xa in grid}, GRID_Y,
        title="% of women with a child against % married or cohabiting, by age range",
        x_suffix="%", y_suffix="%", equal=True, ratio_fan=([0.5, 1, 2, 4], "couples", "mothers"),
        panels=[{"x": xa, "y": yk, "title": t} for (yk, xa), t in zip(grid, grid_titles(grid))], cols=COLS,
        layout=dict(showlegend=False, **({"height": height} if height else {}), **grid_axes(grid)))
    write_ratio_lines(
        OUTDIR / f"coupling_vs_mothers_grid{suffix}_ratio.html", [s | {"label": s["code"]} for s in series],
        [{"x": xa, "y": yk, "title": t} for (yk, xa), t in zip(grid, grid_titles(grid, ratio=True))],
        title="% of women with a child ÷ % married or cohabiting, by year", height=height or 800, cols=COLS)


def write_combined(series, grid, suffix=""):
    """Both age ranges of `grid` on one equal-scale chart: each country appears once per age
    range, and a dotted box with a label marks each age range's arrows."""
    combined = []
    for yk, xa in grid:
        for s in series:
            if not any(v is not None for v in s["x"][xa]) or not any(v is not None for v in s["y"][yk]):
                continue
            combined.append({**s, "name": f"{s['name']}, {xa}", "label": s["code"], "group": xa,
                             "x": {"c": s["x"][xa]}, "y": {"m": s["y"][yk]}})
    boxes, top = [], 0
    for yk, xa in grid:
        xs = [v for s in combined if s["group"] == xa for v in s["x"]["c"] if v is not None]
        ys = [v for s in combined if s["group"] == xa for v in s["y"]["m"] if v is not None]
        box = (max(min(xs) - 1.5, 0), max(xs) + 1.5, max(min(ys) - 1.5, 0), max(ys) + 1.5)
        boxes.append((yk, xa, box))
        top = max(top, box[1], box[3] + 5)  # room above each box for its label
    # One range and the same gridlines on x and y, so they form squares.
    axis = dict(range=[0, 10 * math.ceil(top / 10)], dtick=10, tick0=0)
    fig, js = trend_arrows_fig(
        combined, {"c": "% married or cohabiting"}, {"m": "% with a child"},
        title="% of women with a child against % married or cohabiting",
        x_suffix="%", y_suffix="%", equal=True, ratio_fan=([0.5, 1, 2, 4], "couples", "mothers"),
        layout=dict(showlegend=False, height=640, margin=dict(t=50, r=20, l=60, b=50),
                    xaxis=axis, yaxis=axis))
    for yk, xa, (x0, x1, y0, y1) in boxes:
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1, layer="below",
                      line=dict(color="#888888", width=1, dash="dot"))
        lo, hi = (int(v) for v in xa.split("-"))
        text = (f"Aged {xa}" if not yk.endswith("+2y")
                else f"In a couple at {xa}, with a child at {lo + 2}-{hi + 2}")
        fig.add_annotation(x=x0, y=y1, text=f"<b>{text}</b>", showarrow=False, xanchor="left",
                           yanchor="bottom", font=dict(size=12, color="#555555"))
    write_html(fig, OUTDIR / f"coupling_vs_mothers_one{suffix}.html", post_script=js)


if __name__ == "__main__":
    series = build_series()
    rows = [{"country": s["name"], "year": yr, **{f"coupling_{a}": s["x"][a][i] for a in X_AGES},
             **{f"y_{k}": s["y"][k][i] for k in Y_OPTS}}
            for s in series for i, yr in enumerate(s["years"])]
    pd.DataFrame(rows).round(3).to_csv(OUTDIR / "coupling_vs_cond_asfr.csv", index=False)
    write_trend_arrows(
        OUTDIR / "coupling_vs_cond_asfr.html", [s | {"label": s["code"]} for s in series],
        {a: f"% married or cohabiting, {a}" for a in X_AGES}, Y_OPTS, "25-34", "25-29",
        title="Each country's linear trend, 2010 to latest year (points: every country-year)",
        x_suffix="%", y_suffix="%")
    write_grid(series, GRID, height=480)
    # docs/background/coupling.md: both rows, 2000 onward.
    write_grid(from_year(series, FROM_YEAR), GRID0, "_2000", height=480)
    write_grid(from_year(series, FROM_YEAR), GRID, "_2000_lead", height=480)
    write_combined(from_year(series, FROM_YEAR), GRID0, "_2000")
    write_combined(from_year(series, FROM_YEAR), GRID, "_2000_lead")
    for s in series:
        print(f"{s['name']:40s} {s['years'][0]}-{s['years'][-1]}",
              {a: sum(v is not None for v in s["x"][a]) for a in X_AGES})
