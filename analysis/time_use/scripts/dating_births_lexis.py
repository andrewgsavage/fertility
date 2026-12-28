"""US birth rates by birth year and age (Lexis, filled contours) with teenage dating overlaid as lines.

One graph for women with a high school diploma and one for some college (ACS, women not in school, from
analysis/ACS/outputs/fertility_by_education_us_curves.csv, and _2006_2007.csv for the two years before it). Lines: the
share of 8th, 10th and 12th graders who ever go on dates (intermediate/mtf_dating_and_later.csv), which is
not split by later education, so both graphs carry the same lines. The _shift5 versions draw dating at age a
at age a + 5, so dating at 13-19 lies over births at 18-24 of the same birth year.

Births and dating are smoothed (Gaussian: births over age and year, dating over year within each grade,
then lightly over age) and drawn on a quarter-year grid. Dating between ages 14, 16 and 18 is interpolated
in a straight line in the years with all three grades; after 2017 only 12th grade is drawn, at 18-19.

Also prints the hours a week that students entering college spent at parties in their last school year
(intermediate/twenge_2019_table1.csv), for the page's Data tab.

Outputs: births_dating_lexis_{high_school,some_college}{,_shift5}.html.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from contourpy import contour_generator

from common.paths import intermediate_dir, outputs_dir
from common.plotting import write_html

X = (1979.5, 2007.5)  # born 1980 on
YEARS = (2010, 2015, 2020)  # survey years marked on the diagonals
GRID = 0.25  # years
LINE_COLOUR = "#3b0f4f"
WIDTH = 455  # px of the plot area in the docs column, used to set the height


def smooth(z, sigma, axis):
    """Gaussian smoothing along one axis, ignoring missing cells and reweighting at the edges."""
    n = np.arange(z.shape[axis])
    w = np.exp(-0.5 * ((n[:, None] - n) / sigma) ** 2)
    ok = np.isfinite(z)
    top = np.moveaxis(np.tensordot(w, np.where(ok, z, 0), (1, axis)), 0, axis)
    out = top / np.moveaxis(np.tensordot(w, ok.astype(float), (1, axis)), 0, axis)
    return np.where(ok, out, np.nan)


def refine(z, ages, years):
    """Single-year grid (age x year) to a GRID-spaced one, linearly in both directions; missing cells
    stay missing. Returned as birth year (columns) x age (rows)."""
    a, y = np.arange(ages[0], ages[-1] + GRID / 2, GRID), np.arange(years[0], years[-1] + GRID / 2, GRID)
    z = np.array([np.interp(y, years, row) for row in z])  # np.interp gives nan next to a missing cell
    z = np.array([np.interp(a, ages, col) for col in z.T]).T
    d = pd.DataFrame(z, index=a, columns=y).rename_axis(index="age", columns="year").stack().rename("value")
    d = d.dropna().reset_index()
    return d.assign(born=d.year - d.age, text=np.floor(d.year).astype(int).astype(str))


def births(level):
    d = pd.concat([pd.read_csv(outputs_dir("ACS") / f"fertility_by_education_us_curves{part}.csv")
                   for part in ("_2006_2007", "")])
    g = d[d.education == level].pivot(index="age", columns="year", values="rate")
    g = g.reindex(columns=range(g.columns.min(), g.columns.max() + 1)).interpolate(axis=1, limit_area="inside")
    return refine(smooth(smooth(g.values, 1, 0), 1.5, 1), list(g.index), list(g.columns))


def dating_by_grade():
    """% ever dating, age (14, 16, 18) x survey year, smoothed over years only."""
    d = pd.read_csv(intermediate_dir("time_use") / "mtf_dating_and_later.csv")
    g = d[d.measure == "dating"].pivot(index="grade", columns="year", values="percent")
    g = pd.DataFrame(smooth(g.values, 1.5, 1), index=g.index + 6, columns=g.columns)
    return g


def dating():
    g = dating_by_grade()
    full = g.dropna(axis=1)
    ages = np.arange(13, 19 + GRID / 2, GRID)
    fine = np.array([np.interp(ages, [14, 16, 18], full[y]) for y in full.columns]).T
    young = refine(smooth(fine, 0.75 / GRID, 0), list(ages), list(full.columns))
    late = g.loc[[18, 18], full.columns.max():]
    old = refine(late.values, [18, 19], list(late.columns))
    return pd.concat([young, old[old.year > full.columns.max()]], ignore_index=True)


def college_parties():
    d = pd.read_csv(intermediate_dir("time_use") / "twenge_2019_table1.csv")
    s = d[(d.grade == "College") & (d.activity == "Go to parties")].iloc[0, 3:].dropna()
    rows = []
    for period, v in s.items():
        first, last = int(period[:4]), int(period[-4:])
        rows += [(18, y, float(v), period.replace("-", "–")) for y in range(first, last + 1)]
    return pd.DataFrame(rows, columns=["age", "year", "value", "text"]).assign(born=lambda t: t.year - t.age)


def contour_lines(fig, z, levels):
    """Line contours of dating, each labelled just past its upper end."""
    gen = contour_generator(x=z.columns.values, y=z.index.values, z=np.ma.masked_invalid(z.values))
    top = z.index.max()
    for level in levels:
        for q in gen.lines(level):
            if np.hypot(*np.diff(q, axis=0).T).sum() < 0.9:  # specks
                continue
            fig.add_trace(go.Scatter(x=q[:, 0].round(2), y=q[:, 1].round(2), mode="lines", showlegend=False,
                                     hoverinfo="skip", line=dict(color=LINE_COLOUR, width=2)))
            x, y = max(q[0], q[-1], key=lambda v: v[1])
            above = y > top - 0.1
            fig.add_annotation(x=x, y=y, text=f"{level}%", showarrow=False, font=dict(size=10, color=LINE_COLOUR),
                               yanchor="bottom" if above else "middle", xanchor="center" if above else "left")


def chart(level, path, shift):
    """One graph in the style of the national registers chart (contour_overlay in
    analysis/NSO/scripts/coupling_mothers_lexis.py): births as filled contours, dating as labelled lines,
    calendar years at 45 degrees. shift: dating at age a drawn at age a + shift, for the same birth year."""
    who = "some college" if level == "Some college" else "a high school diploma"
    b = births(level)
    z = b[b.born.between(*X)].pivot(index="age", columns="born", values="value")
    d = dating()
    d = d[d.born.between(*X)].assign(age=lambda t: t.age + shift)
    lines = d.pivot(index="age", columns="born", values="value")
    ages = (min(18, 13 + shift), 44)
    plot = (ages[1] - ages[0]) * WIDTH / (X[1] - X[0])  # px
    fig = go.Figure(go.Contour(
        x=list(z.columns), y=list(z.index), z=z.round(2).astype(object).where(z.notna(), None).values.tolist(),
        text=[[f"{a + c:.0f}" for c in z.columns] for a in z.index],
        colorscale="RdYlBu", reversescale=True, contours=dict(start=25, end=150, size=25, coloring="fill"),
        zmin=0, zmax=175, line=dict(width=0.5, color="white"), connectgaps=False,
        hovertemplate="Born about %{x:.0f}, age %{y:.0f}, in %{text}<br>%{z:.0f} births per 1,000<extra></extra>",
        colorbar=dict(title=dict(text="Births per 1,000 women", side="top", font_size=11), orientation="h",
                      x=0.5, xanchor="center", y=-90 / plot, yanchor="bottom", len=1, thickness=14,
                      ypad=0, xpad=0, dtick=25, tick0=0, tickfont_size=10)))
    grid = dict(type="line", line=dict(color="rgba(0,0,0,0.3)", width=1), layer="above")
    for v in range(1980, 2006, 5):
        fig.add_shape(x0=v, x1=v, y0=ages[0], y1=ages[1], **grid)
    for v in range(15, 41, 5):
        if v > ages[0]:
            fig.add_shape(x0=X[0], x1=X[1], y0=v, y1=v, **grid)
    for k in YEARS:  # calendar years, labelled at the upper end
        a = (max(ages[0], k - X[1]), min(ages[1], k - X[0]))
        fig.add_trace(go.Scatter(x=[k - v for v in a], y=a, mode="lines", showlegend=False, hoverinfo="skip",
                                 line=dict(color="rgba(80,80,80,0.6)", width=1, dash="dot")))
        fig.add_annotation(x=k - a[1], y=a[1], text=str(k), showarrow=False, xanchor="left", xshift=2,
                           bgcolor="rgba(255,255,255,0.6)", font=dict(size=9, color="#444444"))
    contour_lines(fig, lines, range(35, 86, 10))
    fig.update_xaxes(range=X, dtick=5, tick0=0, showgrid=False, zeroline=False, constrain="domain",
                     title=dict(text="Birth year", standoff=4))
    fig.update_yaxes(range=ages, dtick=5, tick0=0, showgrid=False, zeroline=False, scaleanchor="x",
                     constrain="domain", title_text="Age")
    height = round(plot) + 90 + 120
    later = f" {shift} years earlier" if shift else ""
    fig.update_layout(template="plotly_white", height=height, hovermode="closest", margin=dict(l=50, r=15, t=90, b=120),
                      title=dict(font_size=15, text=f"Births, US women with {who} (colour), and<br>"
                                                    f"% of school students dating{later} (lines)"))
    write_html(fig, outputs_dir("time_use") / path)
    print(path, height)


def main():
    for level, name in (("High school", "high_school"), ("Some college", "some_college")):
        chart(level, f"births_dating_lexis_{name}.html", 0)
        chart(level, f"births_dating_lexis_{name}_shift5.html", 5)
    p = college_parties()
    print(p[p.born.isin([1988, 1990, 1992, 1994, 1996, 1998])][["born", "value"]].to_string(index=False))


if __name__ == "__main__":
    main()
