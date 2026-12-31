"""Women living with a spouse or partner against women with a child (Denmark, Finland,
the Netherlands: the national registers with single years of age, see coupling_nso.py).

Quantile ages, per country: the age by which 20%, 40% and 60% of women live with a
partner (top panel) and have had a child (bottom panel), on a shared x axis. Drawn twice:
by calendar year, and by birth cohort (cohort = year - age, so a point follows the same
women as they age). A cohort's quantile age needs the share observed below the level at
some age and reaching it later; cohorts too old (first observed above the level) or too
young (not reached it yet) are left out. Dotted guides mark the other time dimension:
calendar years by cohort, cohorts by year.

Trend arrows (common/trend_arrows.py): % in a couple (x) against % with a child (y), one
arrow per country and age: ages 25, 30 and 35 for Denmark, Finland and the Netherlands
(coloured by country), and a separate US chart for 18-24 and 25-34 (the only CPS ages).

% with a child: 100 - childless women's share of all female exposure at that age and year
(HFD exposRRpa.txt), as in common/coupling_hfd.py.

Outputs: analysis/NSO/outputs/coupling_mothers_ages_<country>.html (by year),
coupling_mothers_ages_cohort_<country>.html (by birth cohort), coupling_mothers_ages_cohort_grid.html and
coupling_share_cohort_grid.html (the three countries by cohort), coupling_mothers_trends.html,
coupling_mothers_trends_us.html (trend arrows), and coupling_mothers_trends_ew.html with its ratio
(England and Wales, for docs/detail/coupling-trends.md).
"""

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from contourpy import contour_generator
from plotly.subplots import make_subplots

from common.coupling_ew import mothers_ew
from common.coupling_hfd import _read_hfd
from common.paths import intermediate_dir
from common.plot_colors import age_color
from common.plotting import write_html
from common.ratio_lines import write_ratio_lines
from common.trend_arrows import from_year, write_trend_arrows
from coupling_nso import COLORS, OUTDIR, denmark, finland, netherlands, us

COUNTRIES = {"Denmark": ("DNK", denmark), "Finland": ("FIN", finland), "Netherlands": ("NLD", netherlands)}
AGES = list(range(18, 46))
QUANTILES = [20, 40, 60]
Q_COLORS = {20: "#e66101", 40: "#1b9e77", 60: "#5e3c99"}


def mothers(code):
    e = _read_hfd("exposRRpa.txt", ["code", "year", "age", "E0x", "E1x", "E2x", "E3x", "E4px"])
    e = e[(e.code == code) & e.age.isin(AGES)]
    e["mother"] = 100 - 100 * e.E0x / e[["E0x", "E1x", "E2x", "E3x", "E4px"]].sum(axis=1)
    return e.pivot(index="age", columns="year", values="mother")


def lead(mo, k=2):
    """age x year -> the same women k years later: % with a child at age a + k in year t + k,
    filed under (a, t)."""
    out = mo.reindex(index=[a + k for a in mo.index], columns=[t + k for t in mo.columns])
    out.index, out.columns = mo.index, mo.columns
    return out


def couples(load):
    d = load()
    d = d[(d.sex == "Women") & d.age.isin(AGES)]
    return (100 * d.couple / d["pop"]).set_axis(pd.MultiIndex.from_frame(d[["age", "year"]])).unstack("year")


def to_cohort(grid):
    """age x year -> age x birth cohort (year - age)."""
    d = grid.stack().rename("v").reset_index()
    d["cohort"] = (d.year - d.age).astype(int)
    return d.pivot(index="age", columns="cohort", values="v")


def age_at(grid, q):
    """Per column (year or cohort), the age at which the share first reaches q, linearly interpolated
    between single ages; None where it never does."""
    out = []
    for y in grid.columns:
        s = grid[y].dropna()
        hit = s[s >= q]
        if hit.empty or hit.index[0] == s.index[0]:
            out.append(None)
            continue
        a1 = hit.index[0]
        a0 = s.index[s.index.get_loc(a1) - 1]
        v0, v1 = s[a0], s[a1]
        out.append(float(a0 + (q - v0) / (v1 - v0) * (a1 - a0)))
    return out


def quantile_lines(cp, mo):
    """[(grid label, q, ages per column)] for both grids and every level."""
    mo = mo.reindex(columns=cp.columns)
    return [(label, q, age_at(grid, q)) for grid, label in [(cp, "in a couple"), (mo, "with a child")]
            for q in QUANTILES]


def box(cols, lines):
    """Axis ranges around every plotted point."""
    pts = [(x, y) for _, _, ys in lines for x, y in zip(cols, ys) if y is not None]
    return (min(p[0] for p in pts) - 1, max(p[0] for p in pts) + 1,
            int(min(p[1] for p in pts)) - 1, int(max(p[1] for p in pts)) + 2)


def diagonals(fig, cp, xlab, rng, rows):
    """Dotted guides for the other time dimension, every 5 years, within the data's range.
    x = cohort: calendar years, age = year - cohort. x = year: cohorts, age = year - cohort."""
    x0, x1, y0, y1 = rng
    obs = cp.stack().reset_index()
    age, col = obs.iloc[:, 0], obs.iloc[:, 1]
    by_cohort = xlab != "Year"
    ks = (age + col) if by_cohort else (col - age)
    for k in range(5 * ((int(ks.min()) + 4) // 5), int(ks.max()) + 1, 5):
        if by_cohort:  # age = k - x, falling
            xa, xb = max(x0, k - y1), min(x1, k - y0)
            ya, yb, label = k - xa, k - xb, str(k)
        else:  # age = x - k, rising
            xa, xb = max(x0, k + y0), min(x1, k + y1)
            ya, yb, label = xa - k, xb - k, f"born {k}"
        if xa >= xb:
            continue
        for row in rows:
            kw = dict(row=row, col=1) if len(rows) > 1 else {}
            fig.add_trace(go.Scatter(x=[xa, xb], y=[ya, yb], mode="lines", showlegend=False, hoverinfo="skip",
                                     line=dict(color="#bbbbbb", width=1, dash="dot")), **kw)
            # Label the upper end of each guide.
            lx, ly = (xa, ya) if by_cohort else (xb, yb)
            fig.add_annotation(x=lx, y=ly, text=label, showarrow=False, yanchor="bottom",
                               xanchor="left" if by_cohort else "right", font=dict(size=10, color="#999999"), **kw)
    fig.update_xaxes(range=[x0, x1])
    fig.update_yaxes(range=[y0, y1])


def _hover(xlab, q, label):
    return ("Born " if xlab != "Year" else "") + f"%{{x}}: {q}% of women {label} by age %{{y:.1f}}<extra></extra>"


def ages_chart(name, cp, mo, xlab="Year"):
    """In a couple above, with a child below; shared x axis and the same age scale, so a
    level's line can be compared straight down."""
    cols = list(cp.columns)
    lines = quantile_lines(cp, mo)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("In a couple", "With a child"))
    for label, q, ys in lines:
        row = 1 if label == "in a couple" else 2
        fig.add_trace(go.Scatter(
            x=cols, y=ys, mode="lines", name=f"{q}% of women", legendgroup=str(q),
            showlegend=row == 1, line=dict(color=Q_COLORS[q], width=2.5),
            hovertemplate=_hover(xlab, q, label)), row=row, col=1)
    diagonals(fig, cp, xlab, box(cols, lines), rows=(1, 2))
    fig.update_layout(
        template="plotly_white", hovermode="x unified",
        title=dict(text=f"{name}: age by which 20%, 40% and 60% of women are in a couple, and have a child",
                   x=0.01, font=dict(size=14)),
        margin=dict(t=60, r=20, l=60, b=50))
    fig.update_yaxes(title_text="Age", matches="y")
    fig.update_xaxes(title_text=xlab, row=2, col=1)
    return fig


FIRST_COHORT = 1980  # docs/background/coupling.md, docs/detail/couples-and-mothers-registers.md: 1980 onward


def cohort_ages_grid(grids):
    """Quantile ages by birth cohort, a column per country: in a couple above, with a child below.
    Same axes in every panel; dotted guides mark calendar years (age = year - cohort)."""
    names = list(grids)
    fig = make_subplots(rows=2, cols=len(names), shared_xaxes=True, shared_yaxes=True,
                        horizontal_spacing=0.03, vertical_spacing=0.08,
                        subplot_titles=[f"{n}: in a couple" for n in names] + [f"{n}: with a child" for n in names])
    boxes = {}
    for c, n in enumerate(names, 1):
        cc, mc = grids[n]
        cc = cc[[k for k in cc.columns if k >= FIRST_COHORT]]
        cols = list(cc.columns)
        lines = quantile_lines(cc, mc)
        boxes[n] = box(cols, lines)
        for label, q, ys in lines:
            row = 1 if label == "in a couple" else 2
            fig.add_trace(go.Scatter(
                x=cols, y=ys, mode="lines", name=f"{q}% of women", legendgroup=str(q),
                showlegend=row == 1 and c == 1, line=dict(color=Q_COLORS[q], width=2.5),
                hovertemplate=f"{n}, " + _hover("Birth cohort", q, label)), row=row, col=c)
    x0 = min(b[0] for b in boxes.values()); x1 = max(b[1] for b in boxes.values())
    y0 = min(b[2] for b in boxes.values()); y1 = max(b[3] for b in boxes.values())
    for c, n in enumerate(names, 1):
        cc = grids[n][0].loc[:, lambda d: d.columns >= FIRST_COHORT].stack().reset_index()
        ks = cc.iloc[:, 0] + cc.iloc[:, 1]  # calendar year = age + cohort
        for k in range(5 * ((int(ks.min()) + 4) // 5), int(ks.max()) + 1, 5):
            xa, xb = max(x0, k - y1), min(x1, k - y0)
            if xa >= xb:
                continue
            for row in (1, 2):
                fig.add_trace(go.Scatter(x=[xa, xb], y=[k - xa, k - xb], mode="lines", showlegend=False,
                                         hoverinfo="skip", line=dict(color="#bbbbbb", width=1, dash="dot")),
                              row=row, col=c)
                if row == 2:  # label at the lower end, below the lines
                    fig.add_annotation(x=xb, y=k - xb, text=str(k), showarrow=False, yanchor="bottom",
                                       xanchor="right", font=dict(size=10, color="#999999"), row=row, col=c)
    fig.update_xaxes(range=[x0, x1], dtick=10)
    fig.update_yaxes(range=[y0, y1], dtick=5)
    fig.update_yaxes(title_text="Age", col=1)
    for c in range(1, len(names) + 1):
        fig.update_xaxes(title_text="Birth cohort", row=2, col=c)
    fig.update_layout(template="plotly_white", hovermode="closest",
                      title=dict(text="Age by which 20%, 40% and 60% of women are in a couple, and have a child, "
                                      f"by birth cohort ({FIRST_COHORT} onward)", x=0.01, y=0.98, yref="container", font=dict(size=14)),
                      legend=dict(orientation="h", x=0, y=1.06, yanchor="bottom"),
                      margin=dict(t=100, r=20, l=60, b=50))
    return fig


COHORT_AGES = [20, 25, 30, 35, 40]


def cohort_share_grid(grids):
    """% of women in a couple (solid) and with a child (dashed) by birth cohort, a line per age
    and a panel per country, on the same axes. Dotted guides join the ages observed in the same
    calendar year (every 5 years) on the couple lines."""
    names = list(grids)
    measures = [("in a couple", 0, "solid"), ("with a child", 1, "dash")]
    fig = make_subplots(rows=1, cols=len(names), shared_yaxes=True, horizontal_spacing=0.03,
                        subplot_titles=names)
    for label, _, dash in measures:  # line-style key
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=f"% {label}",
                                 line=dict(color="#666666", width=2.5, dash=dash)), row=1, col=1)
    xs, top = [], 0
    for c, n in enumerate(names, 1):
        for label, i, dash in measures:
            g = grids[n][i]
            for a in COHORT_AGES:
                s = g.loc[a].dropna()
                s = s[s.index - a >= FIRST_COHORT]
                xs += [s.index.min() - a, s.index.max() - a]
                top = max(top, s.max())
                fig.add_trace(go.Scatter(
                    x=[int(y - a) for y in s.index], y=s.values, mode="lines", name=f"Age {a}", showlegend=False,
                    line=dict(color=age_color(a), width=2.5, dash=dash),
                    customdata=[int(y) for y in s.index],
                    hovertemplate=f"{n}, age {a}: born %{{x}} (in %{{customdata}}): %{{y:.0f}}% {label}<extra></extra>"),
                    row=1, col=c)
                if c == 1 and i == 0:  # age labels on the couple lines; the child lines share their colours
                    fig.add_annotation(x=int(s.index[0] - a), y=float(s.iloc[0]), text=f"<b>Age {a}</b>",
                                       showarrow=False, xanchor="right", xshift=-4, yshift={40: 9, 35: -7}.get(a, 0),
                                       font=dict(size=12, color=age_color(a)), row=1, col=c)
            # Year guides on the couple lines only: the child guides span 0-85% and cross every line.
            for y in [y for y in g.columns if y % 5 == 0 and i == 0]:
                pts = [(y - a, g.at[a, y]) for a in COHORT_AGES if pd.notna(g.at[a, y]) and y - a >= FIRST_COHORT]
                if len(pts) < 2:
                    continue
                fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines", showlegend=False,
                                         hoverinfo="skip", line=dict(color="#cccccc", width=1, dash="dot")),
                              row=1, col=c)
                fig.add_annotation(x=pts[0][0], y=pts[0][1], text=str(y), showarrow=False, yanchor="top",
                                   xanchor="center", font=dict(size=10, color="#999999"), row=1, col=c)
    fig.update_xaxes(title_text="Birth cohort", range=[min(xs) - 12, max(xs) + 2], dtick=10)
    fig.update_yaxes(range=[0, 10 * math.ceil(top / 10)], dtick=10, ticksuffix="%")
    fig.update_yaxes(title_text="% of women", col=1)
    fig.update_layout(template="plotly_white", hovermode="closest",
                      title=dict(text=f"% of women in a couple, and with a child, at each age, by birth cohort "
                                      f"({FIRST_COHORT} onward)", x=0.01, y=0.98, yref="container", font=dict(size=14)),
                      legend=dict(orientation="h", x=0, y=1.06, yanchor="bottom"),
                      margin=dict(t=100, r=20, l=60, b=50))
    return fig

LINE_COLOUR = "#3b0f4f"


def _longest_run(path, keep, index=False):
    """The longest run of consecutive points of path where keep is True (its first and last index
    with index=True), or None."""
    best, start = None, None
    for i, k in enumerate(list(keep) + [False]):
        if k and start is None:
            start = i
        elif not k and start is not None:
            if best is None or i - start > best[1] - best[0] + 1:
                best = (start, i - 1)
            start = None
    if best is None or best[1] == best[0]:
        return None
    return best if index else path[best[0]:best[1] + 1]


def _cut_for_label(path, frac, half_gap):
    """Split a contour path (n x 2, cohort and age) around the point frac of the way along it, leaving a
    gap half_gap years of arc length either side for the label. Returns the pieces and the label's
    position and angle (degrees, clockwise as Plotly's textangle; axes share one scale)."""
    seg = np.hypot(*np.diff(path, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    at = frac * s[-1]
    point = lambda t: np.array([np.interp(t, s, path[:, 0]), np.interp(t, s, path[:, 1])])
    lo, hi = max(0, at - half_gap), min(s[-1], at + half_gap)
    before = np.vstack([path[s < lo], point(lo)])
    after = np.vstack([point(hi), path[s > hi]])
    dx, dy = point(min(s[-1], at + 0.5)) - point(max(0, at - 0.5))
    angle = -math.degrees(math.atan2(dy, dx))
    angle = (angle + 90) % 180 - 90  # keep text upright whichever way the path runs
    return [q for q in (before, after) if len(q) > 1], (*point(at), angle)


def flow_grids(load, code):
    """Age x cohort: the yearly change in % of women in a couple along each cohort (centred
    difference over ages a - 1 to a + 1, halved), and first births per 100 women (HFD ASFR1)."""
    cc = to_cohort(couples(load))
    dc = (cc.shift(-1) - cc.shift(1)) / 2
    a = _read_hfd("asfrRRbo.txt", ["code", "year", "age", "ASFR", "ASFR1", "ASFR2", "ASFR3", "ASFR4", "ASFR5p"])
    a = a[(a.code == code) & a.age.isin(AGES)]
    return dc, to_cohort(100 * a.pivot(index="age", columns="year", values="ASFR1"))


# What contour_overlay draws: the couple measure as fill, the birth measure as lines. Stocks are
# shares of women; flows are their yearly change along a cohort (percentage points a year into
# couples) and first births per 100 women a year (ASFR1), so both flows are % of women a year.
CONTOUR_SPECS = {
    "stock": dict(fill=(10, 90, 10), zrange=(0, 100), dtick=20, fill_title="% of women in a couple",
                  fill_hover="%{z:.0f}% in a couple", line=(10, 90, 10), line_fmt="{:.0f}%",
                  line_hover="with a child", title="% of women in a couple (colour) and with a child"),
    "flow": dict(fill=(-1, 10, 1), zrange=(-1, 10), dtick=2,
                 fill_title="Change in % of women in a couple, points a year",
                 fill_hover="%{z:.1f} points a year into couples", line=(1, 9, 1), line_fmt="{:.1f}",
                 line_hover="first births per 100 women",
                 title="Yearly change in % of women in a couple (colour) and first births per 100 women"),
}


def contour_overlay(grids, shift=0, kind="stock"):
    """NCL overlay_9 style, a panel per country: filled contours of the couple measure and, on top,
    labelled line contours of the birth measure (CONTOUR_SPECS[kind]), by single age (y) and birth
    cohort (x), cohorts from FIRST_COHORT. grids: country -> (fill, lines), each age x cohort. Same
    scale on both axes, so calendar years (dotted) run at 45 degrees."""
    spec = CONTOUR_SPECS[kind]
    names = list(grids)
    # 2 x 2: the countries in reading order, the colour bar in the empty fourth cell.
    cells = [(1, 1), (1, 2), (2, 1)]
    fig = make_subplots(rows=2, cols=2, horizontal_spacing=0.08, vertical_spacing=0.1, subplot_titles=names)
    levels = dict(zip(("start", "end", "size"), spec["fill"]))
    line_levels = np.arange(spec["line"][0], spec["line"][1] + spec["line"][2] / 2, spec["line"][2])
    x0, x1, y0, y1 = FIRST_COHORT, 0, min(AGES), max(AGES)
    for c, n in enumerate(names, 1):
        r, col = cells[c - 1]
        cc, mc = grids[n]
        cc = cc.loc[[a for a in cc.index if y0 <= a <= y1], cc.columns >= FIRST_COHORT]
        # shift: the birth measure at age a + shift drawn at age a, so a line sitting on the band of
        # the same level means births follow coupling by `shift` years.
        mc = mc.set_axis(mc.index - shift, axis=0).reindex(index=cc.index, columns=cc.columns)
        x1 = max(x1, int(cc.columns.max()))
        fig.add_trace(go.Contour(
            x=list(cc.columns), y=list(cc.index), z=cc.values, contours=dict(**levels, coloring="fill"),
            colorscale="RdYlBu", reversescale=True, zmin=spec["zrange"][0], zmax=spec["zrange"][1],
            line=dict(width=0.5, color="white"),
            showscale=c == 1, connectgaps=False,
            # Both measures on hover; the lines take none, so one box shows per point.
            customdata=[["no data" if pd.isna(v) else spec["line_fmt"].format(v) for v in row] for row in mc.values],
            colorbar=dict(title=dict(text=spec["fill_title"], side="top"), orientation="h", x=0.775,
                          xanchor="center", y=0.25, yanchor="middle", len=0.35, thickness=14,
                          ticksuffix="%" if kind == "stock" else "", dtick=spec["dtick"]),
            hovertemplate=f"{n}: born %{{x}}, age %{{y}} (in %{{text}})<br>{spec['fill_hover']}"
                          f"<br>%{{customdata}} {spec['line_hover']}{f' at age %{{y}} + {shift}' if shift else ''}"
                          "<extra></extra>",
            text=[[a + k for k in cc.columns] for a in cc.index]), row=r, col=col)
        # Birth measure: lines traced here (contourpy), so each can be cut where its label goes.
        # Labels (AGENTS.md): every other level from the first (10, 30, 50... or 1, 3, 5...) once each,
        # 60% of the way along its longest piece from the oldest cohort, turned to follow the line,
        # same font in every panel.
        gen = contour_generator(np.asarray(mc.columns, float), np.asarray(mc.index, float),
                                np.ma.masked_invalid(mc.values.astype(float)))
        for li, level in enumerate(line_levels):
            paths = [p for p in gen.lines(level) if len(p) > 1]
            if not paths:
                continue
            # Label on the part of a line at least 0.6 years inside the bottom edge, so the text is not clipped.
            inner = lambda p: _longest_run(p, p[:, 1] >= y0 + 0.6)
            length = lambda q: np.hypot(*np.diff(q, axis=0).T).sum() if q is not None else 0
            longest = max(paths, key=lambda p: length(inner(p)))
            for p in paths:
                pieces = [p]
                if p is longest and li % 2 == 0 and length(inner(p)) > 2.4:
                    i0, i1 = _longest_run(p, p[:, 1] >= y0 + 0.6, index=True)
                    mid, (lx, ly, angle) = _cut_for_label(p[i0:i1 + 1], 0.6, half_gap=1.1)
                    mid[0] = np.vstack([p[:i0], mid[0]]) if i0 else mid[0]
                    mid[-1] = np.vstack([mid[-1], p[i1 + 1:]])
                    pieces = mid
                    fig.add_annotation(x=lx, y=ly, text=f"{level:g}", showarrow=False, textangle=angle,
                                       font=dict(size=10, color=LINE_COLOUR), row=r, col=col)
                for q in pieces:
                    fig.add_trace(go.Scatter(x=q[:, 0], y=q[:, 1], mode="lines", showlegend=False,
                                             hoverinfo="skip", line=dict(color=LINE_COLOUR, width=2)), row=r, col=col)
        obs = cc.stack().reset_index()
        last_year = int((obs.iloc[:, 0] + obs.iloc[:, 1]).max())
        for k in range(1995, last_year + 1, 5):  # calendar years with data: age = year - cohort
            xa, xb = max(x0, k - y1), min(int(cc.columns.max()), k - y0)
            if xa >= xb:
                continue
            fig.add_trace(go.Scatter(x=[xa, xb], y=[k - xa, k - xb], mode="lines", showlegend=False, hoverinfo="skip",
                                     line=dict(color="rgba(80,80,80,0.6)", width=1, dash="dot")), row=r, col=col)
            if col == 1:  # label each year at its upper end, just inside the left edge
                fig.add_annotation(x=xa, y=k - xa, text=str(k), showarrow=False, xanchor="left", xshift=2,
                                   bgcolor="rgba(255,255,255,0.6)", font=dict(size=9, color="#444444"),
                                   row=r, col=col)
    grid = dict(dtick=10, tick0=0)
    for c in range(1, len(names) + 1):
        r, col = cells[c - 1]
        # Major gridlines as shapes above the filled contours: Plotly draws its own gridlines under traces.
        for v in range(10 * math.ceil(x0 / 10), x1 + 1, 10):
            fig.add_vline(x=v, line=dict(color="rgba(0,0,0,0.3)", width=1), layer="above", row=r, col=col)
        for v in range(10 * math.ceil(y0 / 10), y1 + 1, 10):
            fig.add_hline(y=v, line=dict(color="rgba(0,0,0,0.3)", width=1), layer="above", row=r, col=col)
        # Axis title on the bottom panels only; in the top row it would run into the panel titles below.
        fig.update_xaxes(title_text="Birth cohort" if r == 2 else None,
                         range=[x0, x1], constrain="domain", tickangle=0, **grid,
                         row=r, col=col)
        fig.update_yaxes(range=[y0, y1], scaleanchor=f"x{'' if c == 1 else c}", scaleratio=1, constrain="domain",
                         **grid, row=r, col=col)
    fig.update_yaxes(title_text="Age", col=1)
    fig.update_xaxes(visible=False, row=2, col=2)
    fig.update_yaxes(visible=False, row=2, col=2)
    fig.update_layout(template="plotly_white", hovermode="closest", showlegend=False,
                      title=dict(text=spec["title"] + (f" {shift} years later (lines)" if shift else " (lines)")
                                      + f", by age and birth cohort ({FIRST_COHORT} onward)", x=0.01, font=dict(size=14)),
                      margin=dict(t=70, r=30, l=70, b=50))
    return fig


SCATTER_AGES = [25, 30, 35]
AGE_COLORS = {a: age_color(a) for a in (25, 30, 35, "18-24", "25-34")}
US_BANDS = {"18-24": (18, 24), "25-34": (25, 34)}


def us_series():
    """US: CPS couple shares for 18-24 and 25-34 (no single ages), and HFD % with a child
    pooled over the same ages."""
    c = us()
    c = c[c.sex == "Women"].pivot(index="age", columns="year", values="share")
    e = _read_hfd("exposRRpa.txt", ["code", "year", "age", "E0x", "E1x", "E2x", "E3x", "E4px"])
    e = e[e.code == "USA"]
    e["all"] = e[["E0x", "E1x", "E2x", "E3x", "E4px"]].sum(axis=1)
    m = {}
    for band, (lo, hi) in US_BANDS.items():
        g = e[e.age.between(lo, hi)].groupby("year")[["E0x", "all"]].sum()
        m[band] = 100 - 100 * g.E0x / g["all"]
    return c, pd.DataFrame(m).T


CODES = {"Denmark": "DK", "Finland": "FI", "Netherlands": "NL", "US": "US"}
COUNTRY_COLORS = {name: COLORS[name] for name in ("Denmark", "Finland", "Netherlands")}


EW_BANDS = ["20-24", "25-29"]


def ew_series():
    """Women in a couple at 20-24 and 25-29 (UK, April-June Labour Force Survey household files: the checked table
    analysis/ONS/intermediate/lfs_living_arrangements.csv) against % of women that age with a child (England and
    Wales, ONS cohort table 3), 2000 onward."""
    d = pd.read_csv(intermediate_dir("ONS") / "lfs_living_arrangements.csv")
    d = d[(d.sex == "Women") & (d.measure == "partner") & (d.breakdown == "all") & (d.year >= 2000)]
    mo = mothers_ew()
    out = []
    for band in EW_BANDS:
        both = pd.concat([d[d.age == band].set_index("year").percent, mo[f"mothers {band}"]], axis=1, join="inner").dropna()
        both.columns = ["couple", "mother"]
        both = both.sort_index()
        out.append({"name": f"Aged {band}", "label": band, "group": f"Aged {band}", "age": band, "color": age_color(band),
                    "years": [int(y) for y in both.index], "x": {"couple": both.couple.astype(float).tolist()},
                    "y": {"mother": both.mother.astype(float).tolist()}})
    return out


def us_ew_axes(series):  # England and Wales chart
    """Equal-scale axes from 0 to the data's top, rounded up to 10, shrinking the plot area
    (constrain="domain") instead of running the axes below 0."""
    top = lambda k: 10 * math.ceil(max(v for s in series for v in s[k][next(iter(s[k]))]) / 10)
    grid = dict(dtick=10, tick0=0, constrain="domain")
    return dict(legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"), margin=dict(t=90),
                xaxis=dict(range=[0, top("x")], **grid),
                yaxis=dict(range=[0, top("y")], scaleanchor="x", scaleratio=1, **grid))


def arrow_series(name, cp, mo, ages):
    """Trend-arrow series (common/trend_arrows.py) for one country: one per age. Single
    ages are coloured and grouped by country (age goes in an annotation by each cluster);
    the US age groups are coloured and grouped by age group."""
    out = []
    for a in ages:
        if a not in cp.index or a not in mo.index:
            continue
        x, y = cp.loc[a], mo.loc[a]
        yrs = sorted(set(x.dropna().index) & set(y.dropna().index))
        if len(yrs) < 3:
            continue
        band = isinstance(a, str)
        age = f"aged {a}" if band else f"age {a}"
        out.append({"name": f"{name}, {age}", "label": a if band else CODES[name],
                    "group": f"Aged {a} (US)" if band else name, "age": a,
                    "color": AGE_COLORS[a] if band else COUNTRY_COLORS[name], "years": [int(t) for t in yrs],
                    "x": {"couple": [float(x[t]) for t in yrs]}, "y": {"mother": [float(y[t]) for t in yrs]}})
    return out


if __name__ == "__main__":
    arrows, lead_arrows = [], []
    cohort_grids, couple_grids = {}, {}
    for name, (code, load) in COUNTRIES.items():
        cp, mo = couples(load), mothers(code)
        slug = name.lower()
        write_html(ages_chart(name, cp, mo), OUTDIR / f"coupling_mothers_ages_{slug}.html")
        arrows += arrow_series(name, cp, mo, SCATTER_AGES)
        lead_arrows += arrow_series(name, cp, lead(mo), SCATTER_AGES)
        # Cohorts: every cohort with a couple share at some age in 18-45.
        cc, mc = to_cohort(cp), to_cohort(mo)
        mc = mc.reindex(columns=cc.columns)
        cohort_grids[name], couple_grids[name] = (cc, mc), (cp, mo.reindex(columns=cp.columns))
        write_html(ages_chart(name, cc, mc, "Birth cohort"), OUTDIR / f"coupling_mothers_ages_cohort_{slug}.html")
        print(name, "cohorts", {q: [(c, round(a, 1)) for c, a in zip(cc.columns, age_at(cc, q)) if a is not None][::8]
                                for q in QUANTILES})
        y0, y1 = cp.columns[0], cp.columns[-1]
        print(name, y0, y1, {q: (age_at(cp[[y0, y1]], q), age_at(mo.reindex(columns=[y0, y1]), q)) for q in QUANTILES})
    # docs/detail/couples-and-mothers-registers.md (contour, no shift: docs/background/coupling.md):
    # the three countries side by side, by birth cohort.
    write_html(cohort_ages_grid(cohort_grids), OUTDIR / "coupling_mothers_ages_cohort_grid.html")
    write_html(cohort_share_grid(couple_grids), OUTDIR / "coupling_share_cohort_grid.html")
    stocks = {n: (to_cohort(cp), to_cohort(mo)) for n, (cp, mo) in couple_grids.items()}
    flows = {n: flow_grids(load, code) for n, (code, load) in COUNTRIES.items()}
    for kind, grids, stem in [("stock", stocks, "coupling_mothers_contour"), ("flow", flows, "coupling_flow_contour")]:
        write_html(contour_overlay(grids, kind=kind), OUTDIR / f"{stem}.html")
        write_html(contour_overlay(grids, shift=5, kind=kind), OUTDIR / f"{stem}_shift5.html")
    uc, um = us_series()
    # Both axes are % of women: one percentage point is the same length on each.
    # Same gridlines on both axes (AGENTS.md): % axes running over about 10-80%.
    kw = dict(x_suffix="%", y_suffix="%", layout=dict(xaxis=dict(dtick=10, tick0=0),
                                                       yaxis=dict(scaleanchor="x", scaleratio=1, dtick=10, tick0=0)))
    # Age labels: left of each age's cluster of points, at its mean height.
    age_notes = []
    for a in SCATTER_AGES:
        xs = [v for s in arrows if s["age"] == a for v in s["x"]["couple"]]
        ys = [v for s in arrows if s["age"] == a for v in s["y"]["mother"]]
        age_notes.append(dict(x=min(xs) - 2, y=sum(ys) / len(ys), text=f"<b>Age {a}</b>", showarrow=False,
                              xanchor="right", font=dict(size=13, color="#444444")))
    write_trend_arrows(
        OUTDIR / "coupling_mothers_trends.html", arrows,
        {"couple": "% of women in a couple"}, {"mother": "% of women with a child"},
        title="Each country's linear trend at each age, 2010 to latest year (points: every year)",
        **{**kw, "layout": {**kw["layout"], "annotations": age_notes}})
    # US: CPS age groups, not single ages, so a chart of its own.
    write_trend_arrows(
        OUTDIR / "coupling_mothers_trends_us.html", arrow_series("US", uc, um, list(US_BANDS)),
        {"couple": "% of women in a couple"}, {"mother": "% of women with a child"},
        title="US linear trend by age group, 2010 to latest year (points: every year)", **kw)
    # Ratio over time: one panel per age (Denmark, Finland, Netherlands) and per US age group.
    us_arrows = [a | {"label": "US", "color": COLORS["US"]} for a in arrow_series("US", uc, um, list(US_BANDS))]
    write_ratio_lines(
        OUTDIR / "coupling_mothers_trends_ratio.html", arrows,
        [{"x": "couple", "y": "mother", "title": f"Age {a}", "series": [s for s in arrows if s["age"] == a]}
         for a in SCATTER_AGES]
        + [{"x": "couple", "y": "mother", "title": f"US, aged {b}", "series": [s for s in us_arrows if s["age"] == b]}
           for b in US_BANDS],
        title="% of women with a child ÷ % in a couple, by year", cols=3, height=750)
    # England and Wales: its own chart, on docs/detail/coupling-trends.md. The US 18-24 is on
    # the Eurostat chart (analysis/eurostat/scripts/coupling_vs_cond_asfr_eurostat.py).
    ew = ew_series()
    # docs/detail/couples-and-mothers-registers.md: ages 25, 30 and 35, 2000 onward; with a child at the same age,
    # and 2 years later (the same women at age + 2, two years on).
    for series_, suffix, y_title, ratio_title in [
            (arrows, "", "% of women with a child", "% of women with a child ÷ % in a couple, by year"),
            (lead_arrows, "_lead", "% of the same women with a child 2 years later",
             "% with a child 2 years later ÷ % in a couple, by year")]:
        p2000 = from_year([s for s in series_ if s["age"] in SCATTER_AGES], 2000)
        p2000_notes = []
        for a in SCATTER_AGES:
            xs = [v for s in p2000 if s["age"] == a for v in s["x"]["couple"]]
            ys = [v for s in p2000 if s["age"] == a for v in s["y"]["mother"]]
            p2000_notes.append(dict(x=min(xs) - 2, y=sum(ys) / len(ys), text=f"<b>Age {a}</b>", showarrow=False,
                                    xanchor="right", font=dict(size=13, color="#444444")))
        write_trend_arrows(
            OUTDIR / f"coupling_mothers_trends_2000{suffix}.html", p2000,
            {"couple": "% of women in a couple"}, {"mother": y_title},
            title="Each country's linear trend at each age, 2010 to latest year (points: every year)",
            ratio_fan=([0.25, 0.5, 0.75, 1, 1.25], "couples", "mothers"),
            # 0-90% on both axes, so the fan starts at the origin and x does not run below 0.
            **{**kw, "layout": {"xaxis": {**kw["layout"]["xaxis"], "range": [0, 90], "constrain": "domain"},
                                "yaxis": {**kw["layout"]["yaxis"], "range": [0, 90], "constrain": "domain"},
                                "annotations": p2000_notes}})
        write_ratio_lines(
            OUTDIR / f"coupling_mothers_trends_2000{suffix}_ratio.html", p2000,
            [{"x": "couple", "y": "mother", "title": f"Age {a}" + (f", child at {a + 2}" if suffix else ""),
              "series": [s for s in p2000 if s["age"] == a]} for a in SCATTER_AGES],
            title=ratio_title, cols=3, height=420)
    write_trend_arrows(
        OUTDIR / "coupling_mothers_trends_ew.html", ew,
        {"couple": "% of women in a couple"}, {"mother": "% of women with a child"},
        title="Couples (UK) and mothers (England and Wales), linear trend from 2010 (points: every year)",
        **{**kw, "layout": us_ew_axes(ew)})
    write_ratio_lines(
        OUTDIR / "coupling_mothers_trends_ew_ratio.html", ew,
        [{"x": "couple", "y": "mother", "title": f"Aged {b}", "series": [s for s in ew if s["age"] == b]} for b in EW_BANDS],
        title="% of women with a child ÷ % in a couple, by year", cols=2, height=420)
    print("E&W", [(s["age"], y, round(x, 1), round(m, 1), round(m / x, 2)) for s in ew
                  for y, x, m in zip(s["years"], s["x"]["couple"], s["y"]["mother"]) if y in (2000, 2009, 2010, 2011, 2019, 2022, 2023, 2024, 2025)])
