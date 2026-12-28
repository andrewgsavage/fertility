"""US birth rates by birth year and age (Lexis), stacked above dating as teenagers, on one birth-year axis.

The same data and smoothing as dating_births_lexis.py, which overlays the two instead. For some college there
is a third panel: hours a week that students entering college spent at parties in their last school year
(intermediate/twenge_2019_table1.csv). Every panel uses the same x-axis and the same scale for years of age,
so a column follows one birth year.

Outputs: births_dating_lexis_stacked_{high_school,some_college}.html.
"""

import numpy as np
import plotly.colors as pc
import plotly.graph_objects as go
from contourpy import contour_generator
from dating_births_lexis import LINE_COLOUR, WIDTH, YEARS, X, births, college_parties, dating

from common.paths import outputs_dir
from common.plotting import write_html


def stepped(name, n):
    cols = pc.sample_colorscale(name, [(i + 0.5) / n for i in range(n)])
    return [[v, c] for i, c in enumerate(cols) for v in (i / n, (i + 1) / n)]


def label_gap(q, frac, half_gap):
    """Cut a contour path around the point frac of the way along it. Returns the pieces and the label's
    position and angle (Plotly's textangle, upright; both axes share one scale)."""
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])

    def point(t):
        return np.array([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])])

    at = frac * s[-1]
    lo, hi = at - half_gap, at + half_gap
    dx, dy = point(hi) - point(lo)
    angle = (-np.degrees(np.arctan2(dy, dx)) + 90) % 180 - 90
    return [np.vstack([q[s < lo], point(lo)]), np.vstack([point(hi), q[s > hi]])], (*point(at), angle)


def contour_lines(fig, z, levels, labelled, unit, n):
    """Line contours; the levels in labelled carry their value once, in a break on their longest piece."""
    gen = contour_generator(x=z.columns.values, y=z.index.values, z=np.ma.masked_invalid(z.values))
    for level in levels:
        paths = [q for q in gen.lines(level) if len(q) > 1]
        sizes = [np.hypot(*np.diff(q, axis=0).T).sum() for q in paths]
        for q, size in zip(paths, sizes):
            pieces = [q]
            if level in labelled and size == max(sizes):
                pieces, (x, y, angle) = label_gap(q, 0.5, 0.85)
                fig.add_annotation(x=x, y=y, yref=f"y{n}", text=f"{level}{unit}", showarrow=False, textangle=angle,
                                   font=dict(size=10, color=LINE_COLOUR))
            for p in pieces:
                fig.add_trace(go.Scatter(x=p[:, 0].round(2), y=p[:, 1].round(2), mode="lines", yaxis=f"y{n}",
                                         showlegend=False, hoverinfo="skip", line=dict(color=LINE_COLOUR, width=2)))


def chart(level, path, college):
    """Panels in the style of the national registers chart (contour_overlay in
    analysis/NSO/scripts/coupling_mothers_lexis.py): filled contours, labelled lines, gridlines on top."""
    # title, data, ages shown, colour map, contour levels (first, last, step), levels labelled, unit, key title, hover
    panels = [("Births, women with " + ("some college" if college else "a high school diploma"), births(level),
               (18, 44), dict(colorscale="RdYlBu", reversescale=True), (25, 150, 25), (25, 75, 125), "",
               "Births per 1,000 women", "%{z:.0f} births per 1,000"),
              ("Go on dates, all school students", dating(), (13, 19), dict(colorscale="YlGn"),
               (35, 85, 10), (45, 65), "%", "% who go on dates", "%{z:.0f}% go on dates")]
    if college:
        panels.append(("Hours a week at parties, students entering college", college_parties(), (17, 19), None,
                       (1, 6, 1), (), "", "Hours a week at parties", "%{z:.1f} hours a week at parties"))
    unit, gap, key, key_gap = WIDTH / (X[1] - X[0]), 34, 14, 48
    heights = [(p[2][1] - p[2][0]) * unit for p in panels]
    total = sum(heights) + gap * (len(panels) - 1) + 78 + len(panels) * key + (len(panels) - 1) * key_gap
    key_top = total - sum(heights) - gap * (len(panels) - 1) - 78
    fig, y = go.Figure(), total
    for i, (title, d, ages, cmap, (first, end, step), labelled, suffix, name, hover) in enumerate(panels):
        n = "" if i == 0 else str(i + 1)
        d = d[d.born.between(*X)]
        z = d.pivot(index="age", columns="born", values="value")
        text = d.pivot(index="age", columns="born", values="text").fillna("")
        key_y = key_top - i * (key + key_gap)
        common = dict(x=list(z.columns), y=list(z.index), customdata=text.values.tolist(), yaxis=f"y{n}",
                      z=z.round(2).astype(object).where(z.notna(), None).values.tolist(),
                      hovertemplate="Born about %{x:.0f}, age %{y:.0f}, in %{customdata}<br>" + hover + "<extra></extra>")
        if cmap:
            fig.add_trace(go.Contour(
                **common, **cmap, contours=dict(start=first, end=end, size=step, coloring="fill"),
                zmin=first - step, zmax=end + step, line=dict(width=0), connectgaps=False,
                colorbar=dict(title=dict(text=name, side="top", font_size=11), orientation="h", x=0.5, xanchor="center",
                              y=max(0, (key_y - key) / total), yanchor="bottom", len=1, thickness=key, ypad=0, xpad=0,
                              dtick=step, tick0=first, ticksuffix=suffix, tickfont_size=10)))
            contour_lines(fig, z, range(first, end + 1, step), labelled, suffix, n)
        else:  # five-year averages and single years: steps, not a surface; its key is a heatmap too
            scale = dict(colorscale=stepped("Purples", end - first), zmin=first, zmax=end, showscale=False)
            fig.add_trace(go.Heatmap(**common, **scale, hoverongaps=False))
            mids = [first + 0.5 + k for k in range(end - first)]
            fig.add_trace(go.Heatmap(x=mids, y=[0], z=[mids], xaxis="x9", yaxis="y9", hoverinfo="skip", **scale))
            fig.update_layout(
                xaxis9=dict(range=[first, end], dtick=1, anchor="y9", showgrid=False, tickfont_size=10),
                yaxis9=dict(domain=[max(0, (key_y - key) / total), key_y / total], visible=False, anchor="x9"))
            fig.add_annotation(xref="paper", yref="paper", x=0, y=key_y / total, text=name, showarrow=False,
                               xanchor="left", yanchor="bottom", font=dict(size=11))
        fig.update_layout({f"yaxis{n}": dict(
            domain=[max(0, (y - heights[i]) / total), min(1, y / total)], range=ages, scaleanchor="x",
            constrain="domain", constraintoward="bottom" if i == 0 else "top", showgrid=False, zeroline=False,
            dtick=5, tick0=0, title_text="Age" if i < 2 else None)})
        if i == 2:
            fig.update_layout({f"yaxis{n}": dict(tickvals=[18])})
        grid = dict(line=dict(color="rgba(0,0,0,0.3)", width=1), layer="above", yref=f"y{n}")
        for v in range(1980, 2006, 5):
            fig.add_shape(type="line", x0=v, x1=v, y0=ages[0], y1=ages[1], **grid)
        for v in range(15, 41, 5) if i < 2 else ():
            if ages[0] < v < ages[1]:
                fig.add_shape(type="line", x0=X[0], x1=X[1], y0=v, y1=v, **grid)
        for k in YEARS:  # survey years, labelled at the upper end
            a = (max(ages[0], k - X[1]), min(ages[1], k - X[0]))
            fig.add_trace(go.Scatter(x=[k - v for v in a], y=a, mode="lines", yaxis=f"y{n}", showlegend=False,
                                     hoverinfo="skip", line=dict(color="rgba(80,80,80,0.6)", width=1, dash="dot")))
            fig.add_annotation(x=k - a[1], y=a[1], yref=f"y{n}", text=str(k), showarrow=False, xanchor="left",
                               yanchor="middle" if i == 0 else "top", xshift=2, bgcolor="rgba(255,255,255,0.6)",
                               font=dict(size=9, color="#444444"))
        fig.add_annotation(xref="x domain", yref=f"y{n} domain", x=0, y=1, text=title, showarrow=False,
                           xanchor="left", yanchor="bottom", yshift=3, font=dict(size=12))
        y -= heights[i] + gap
    fig.update_layout(xaxis=dict(range=X, dtick=5, tick0=0, constrain="domain", showgrid=False, zeroline=False,
                                 title=dict(text="Birth year", standoff=4), anchor=f"y{len(panels)}"))
    height = round(total) + 90 + 35
    fig.update_layout(template="plotly_white", height=height, hovermode="closest", margin=dict(l=50, r=15, t=90, b=35),
                      title=f"US birth rates and teenage dating, by birth year:<br>{level.lower()}")
    write_html(fig, outputs_dir("time_use") / path)
    print(path, height)


def main():
    chart("High school", "births_dating_lexis_stacked_high_school.html", college=False)
    chart("Some college", "births_dating_lexis_stacked_some_college.html", college=True)


if __name__ == "__main__":
    main()
