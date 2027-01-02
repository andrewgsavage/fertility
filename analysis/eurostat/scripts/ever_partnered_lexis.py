"""Europe: share who have ever lived with a partner by birth year and single year of age, a Lexis panel for each sex and
education group, ESS rounds 1-11 (coding in ever_partnered.py).

Each panel is one weighted logistic regression on a smooth surface over birth year and age (tensor product of cubic
B-splines with second-difference penalties), plus a level for each country, predicted for the panel's average mix of
countries. The penalties are chosen once for all six panels by cross-validation that leaves out whole country-rounds
(--cv prints the scores). People in education in the last 7 days are left out. Cells outside 2002-2023, or whose 95%
interval is wider than 10 points either side, are blank.

Outputs: analysis/eurostat/outputs/ever_partnered_lexis.csv, .html and _overlay.html
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from contourpy import contour_generator
from plotly.subplots import make_subplots

from _common import OUTDIR
from common.plotting import write_html
from ever_partnered import EDU, load

sys.path.append(str(Path(__file__).resolve().parents[2] / "NSO" / "scripts"))
from coupling_mothers_lexis import _cut_for_label  # noqa: E402

LABEL = {"Low": "lower secondary or less", "Medium": "upper secondary", "High": "tertiary"}
SEXES = ["Women", "Men"]
AGES, BORN = np.arange(20, 45), np.arange(1960, 2002)
YEARS = (2002, 2023)
SMOOTH = (100.0, 1.0)  # penalty along birth year and along age
MAX_HALF = 10  # widest 95% half-interval drawn, points
LINES = [30, 50, 70, 80, 90, 95]
INK = "#222222"


def basis(x, lo, hi, step):
    """Cubic B-splines with knots every `step` years."""
    centres = lo + step * np.arange(-1, np.ceil((hi - lo) / step) + 2)
    u = np.abs(x[:, None] - centres) / step
    return np.where(u < 1, 4 - 6 * u**2 + 3 * u**3, np.clip(2 - u, 0, None) ** 3) / 6


def surface(born, age):
    a, b = basis(np.asarray(born, float), 1956, 2004, 6), basis(np.asarray(age, float), 20, 45, 5)
    return (a[:, :, None] * b[:, None, :]).reshape(len(a), -1), a.shape[1], b.shape[1]


def penalty(na, nb, smooth):
    da, db = np.diff(np.eye(na), 2, axis=0), np.diff(np.eye(nb), 2, axis=0)
    return smooth[0] * np.kron(da.T @ da, np.eye(nb)) + smooth[1] * np.kron(np.eye(na), db.T @ db)


def fit(q, smooth):
    """Coefficients, covariance and the countries in order (the first has no dummy: country levels are shrunk to 0)."""
    Z, na, nb = surface(q.yrbrn, q.agea)
    countries = sorted(q.cntry.unique())
    X = np.hstack([Z, np.column_stack([q.cntry == c for c in countries]).astype(float)])
    P = np.zeros((X.shape[1],) * 2)
    P[:Z.shape[1], :Z.shape[1]] = penalty(na, nb, smooth) + 1e-4 * np.eye(Z.shape[1])
    P[Z.shape[1]:, Z.shape[1]:] = np.eye(len(countries))
    w, y, b = q.w.to_numpy(float), q.ever.to_numpy(float), np.zeros(X.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ b))
        H = (X * (w * p * (1 - p))[:, None]).T @ X + P
        step = np.linalg.solve(H, X.T @ (w * (y - p)) - P @ b)
        b += step
        if np.abs(step).max() < 1e-7:
            break
    score, inv = X * (w * (y - p))[:, None], np.linalg.inv(H)
    return b, inv @ (score.T @ score + P) @ inv, countries


def prepare(d):
    d = d[~d.enrolled & d.agea.between(20, 44)].dropna(subset=["edu", "ever", "yrbrn"])
    d = d[d.yrbrn.between(1957, 2003)]
    return d.assign(w=d.pspwght / d.groupby(["cntry", "essround"]).pspwght.transform("mean"))


def predict(q, smooth=SMOOTH):
    b, V, countries = fit(q, smooth)
    grid = pd.MultiIndex.from_product([BORN, AGES], names=["born", "age"]).to_frame(index=False)
    grid = grid[(grid.born + grid.age).between(*YEARS)].reset_index(drop=True)
    Z = surface(grid.born, grid.age)[0]
    k, mix = Z.shape[1], q.groupby("cntry").w.sum().reindex(countries).to_numpy()
    mix = mix / mix.sum()
    p = 1 / (1 + np.exp(-((Z @ b[:k])[:, None] + b[k:])))
    slope = p * (1 - p) * mix
    G = np.hstack([Z * slope.sum(axis=1)[:, None], slope])
    se = 100 * np.sqrt(np.einsum("ij,jk,ik->i", G, V, G))
    return grid.assign(value=100 * p @ mix, half=1.96 * se)


def cross_validate(d):
    """Mean log loss on held-out country-rounds, summed over the six panels."""
    fold = d.groupby(["cntry", "essround"]).ngroup().mul(7919) % 101 % 4
    for s in [(a, b) for a in (1, 10, 30, 100, 1000) for b in (1, 30, 1000)]:
        loss = 0
        for _, q in d.groupby(["sex", "edu"]):
            for f in range(4):
                test = q[fold[q.index] == f]
                b, _, countries = fit(q[fold[q.index] != f], s)
                Z = surface(test.yrbrn, test.agea)[0]
                eta = Z @ b[:Z.shape[1]] + test.cntry.map(dict(zip(countries, b[Z.shape[1]:]))).fillna(0).to_numpy()
                p = np.clip(1 / (1 + np.exp(-eta)), 1e-6, 1 - 1e-6)
                loss -= (test.w * (test.ever * np.log(p) + (1 - test.ever) * np.log(1 - p))).sum()
        print(s, round(loss / d.w.sum(), 6))


def grid_of(q):
    """Age x birth year shares, blank where the interval is too wide."""
    return q.assign(v=q.value.where(q.half <= MAX_HALF)).pivot(index="age", columns="born", values="v").reindex(index=AGES, columns=BORN)


def contour_lines(fig, z, levels, row, col, at=0.5):
    """Labelled contour lines, each cut where its label sits, `at` of the way along its longest piece."""
    gen = contour_generator(BORN.astype(float), AGES.astype(float), np.ma.masked_invalid(z.values.astype(float)))
    length = lambda p: np.hypot(*np.diff(p, axis=0).T).sum()
    for level in levels:
        paths = [p for p in gen.lines(level) if len(p) > 1]
        longest = max(paths, key=length, default=None)
        for p in paths:
            pieces = [p]
            if p is longest and length(p) > 4:
                pieces, (lx, ly, angle) = _cut_for_label(p, at, half_gap=1.3)
                fig.add_annotation(x=lx, y=ly, text=f"{level}%", showarrow=False, textangle=angle, font=dict(size=10, color=INK),
                                   bgcolor="rgba(255,255,255,0.75)", borderpad=0, row=row, col=col)
            for piece in pieces:
                fig.add_trace(go.Scatter(x=piece[:, 0], y=piece[:, 1], mode="lines", showlegend=False, hoverinfo="skip",
                                         line=dict(color=INK, width=1.6)), row=row, col=col)


def draw_overlay(t, title="Europe: ever lived with a partner, upper secondary (colour) and tertiary (lines)", path="ever_partnered_lexis_overlay.html"):
    """Upper secondary as colours and tertiary as lines at the edges of the colour bands, one panel per sex."""
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.012, x_title="Birth year", y_title="Age")
    for label, shift in zip(fig.layout.annotations, (dict(yshift=-18), dict(xshift=-26))):
        label.update(font=dict(size=13), **shift)
    x0, x1, y0, y1 = BORN[0], BORN[-1], AGES[0], AGES[-1]
    for j, s in enumerate(SEXES, 1):
        fill, line = (grid_of(t[(t.sex == s) & (t.edu == e)]) for e in ("Medium", "High"))
        fig.add_trace(go.Contour(
            x=BORN, y=AGES, z=fill.values, contours=dict(start=10, end=90, size=10, coloring="fill"), line=dict(width=0),
            colorscale="RdYlBu", reversescale=True, zmin=0, zmax=100, connectgaps=False, showscale=j == 1,
            customdata=np.dstack([line.values, np.add.outer(AGES, BORN)]),
            colorbar=dict(orientation="h", x=0.5, y=-0.24, yanchor="top", ticksuffix="%", dtick=10, len=0.6, thickness=12),
            hovertemplate=f"{s}, born %{{x}}, age %{{y}} (%{{customdata[1]}})<br>Upper secondary: %{{z:.0f}}%<br>Tertiary: %{{customdata[0]:.0f}}%<extra></extra>"),
            row=1, col=j)
        contour_lines(fig, line, range(10, 100, 10), 1, j, at=0.4)
        for year in (2010, 2020):
            xa, xb = max(x0, year - y1), min(x1, year - y0)
            fig.add_trace(go.Scatter(x=[xa, xb], y=[year - xa, year - xb], mode="lines", showlegend=False, hoverinfo="skip",
                                     line=dict(color="rgba(60,60,60,0.7)", width=1, dash="dot")), row=1, col=j)
            fig.add_annotation(x=xa, y=year - xa, text=str(year), showarrow=False, xanchor="center", yanchor="bottom",
                               font=dict(size=10, color="#444444"), row=1, col=j)
        fig.add_annotation(text=f"<b>{s}</b>", x=0.03, y=0.05, xref="x domain", yref="y domain", xanchor="left", yanchor="bottom",
                           showarrow=False, font=dict(size=14), row=1, col=j)
        fig.update_xaxes(range=[x0, x1 + 1], tickvals=list(range(1960, 2001, 5)),
                         ticktext=[str(v) if v % 10 == 0 and v > 1960 else "" for v in range(1960, 2001, 5)],
                         constrain="domain", constraintoward=["right", "left"][j - 1], row=1, col=j)
        fig.update_yaxes(range=[y0, y1 + 1], dtick=5, tick0=0, showticklabels=j == 1, constrain="domain",
                         scaleanchor=f"x{'' if j == 1 else j}", scaleratio=1, row=1, col=j)
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(t=75, r=15, l=55, b=110),
                      title=dict(text=title, x=0.01))
    write_html(fig, OUTDIR / path)


def draw(t, title="Europe: ever lived with a partner, by birth year, age and education", path="ever_partnered_lexis.html", lines=None, levels=LINES, noun=("", "")):
    """lines: a second table drawn as the contour lines over t's colours, with noun naming the two in the hover text.
    Rows are the sexes and columns the education groups, with axis labels on the outer panels only."""
    fig = make_subplots(rows=2, cols=3, horizontal_spacing=0.012, vertical_spacing=0.02, x_title="Birth year", y_title="Age")
    for label, shift in zip(fig.layout.annotations, (dict(yshift=-18), dict(xshift=-26))):
        label.update(font=dict(size=13), **shift)
    x0, x1, y0, y1 = BORN[0], BORN[-1], AGES[0], AGES[-1]
    for j, e in enumerate(EDU, 1):
        for i, s in enumerate(SEXES, 1):
            q = t[(t.sex == s) & (t.edu == e)]
            z = grid_of(q)
            over = None if lines is None else grid_of(lines[(lines.sex == s) & (lines.edu == e)])
            half = q.pivot(index="age", columns="born", values="half").reindex(index=AGES, columns=BORN)
            fig.add_trace(go.Contour(
                x=BORN, y=AGES, z=z.values, contours=dict(start=10, end=90, size=10, coloring="fill"), line=dict(width=0),
                colorscale="RdYlBu", reversescale=True, zmin=0, zmax=100, connectgaps=False, showscale=i == j == 1,
                customdata=np.dstack([half.values if over is None else over.values, np.add.outer(AGES, BORN)]),
                colorbar=dict(orientation="h", x=0.5, y=-0.17, yanchor="top", ticksuffix="%", dtick=10, len=0.6, thickness=12),
                hovertemplate=f"{s}, {LABEL[e]}<br>born %{{x}}, age %{{y}} (%{{customdata[1]}})<br>"
                              + ("%{z:.0f}% ± %{customdata[0]:.0f}" if over is None else f"{noun[0]}: %{{z:.0f}}%<br>{noun[1]}: %{{customdata[0]:.0f}}%") + "<extra></extra>"),
                row=i, col=j)
            contour_lines(fig, z if over is None else over, levels, i, j)
            for year in (2010, 2020):
                xa, xb = max(x0, year - y1), min(x1, year - y0)
                fig.add_trace(go.Scatter(x=[xa, xb], y=[year - xa, year - xb], mode="lines", showlegend=False, hoverinfo="skip",
                                         line=dict(color="rgba(60,60,60,0.7)", width=1, dash="dot")), row=i, col=j)
                if i == 1:
                    fig.add_annotation(x=xa, y=year - xa, text=str(year), showarrow=False, xanchor="center", yanchor="bottom",
                                       font=dict(size=10, color="#444444"), row=i, col=j)
            inside = dict(xref="x domain", yref="y domain", showarrow=False, font=dict(size=13), row=i, col=j)
            fig.add_annotation(text=f"<b>{s}</b>", x=0.03, y=0.05, xanchor="left", yanchor="bottom", **inside)
            if i == 1:
                fig.add_annotation(text=f"<b>{LABEL[e].capitalize()}</b>", x=0.5, y=1, yshift=14, xanchor="center", yanchor="bottom", **inside)
            n = 3 * (i - 1) + j
            # One scale for both axes; any spare room goes outside the grid, not between the panels.
            fig.update_xaxes(range=[x0, x1 + 1], tickvals=list(range(1960, 2001, 5)), ticktext=[str(v) if v % 10 == 0 and v > 1960 else "" for v in range(1960, 2001, 5)],
                             showticklabels=i == 2, constrain="domain", constraintoward=["right", "center", "left"][j - 1], row=i, col=j)
            fig.update_yaxes(range=[y0, y1 + 1], tickvals=[20, 25, 30, 35, 40, 45], ticktext=["20", "25", "30", "35", "40", ""], showticklabels=j == 1, constrain="domain", constraintoward=["bottom", "top"][i - 1],
                             scaleanchor=f"x{'' if n == 1 else n}", scaleratio=1, row=i, col=j)
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(t=90, r=15, l=55, b=110),
                      title=dict(text=title, x=0.01))
    write_html(fig, OUTDIR / path)


def surfaces(d):
    return pd.concat([predict(q).assign(sex=s, edu=e, n=len(q)) for (s, e), q in d.groupby(["sex", "edu"])], ignore_index=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = prepare(load(20, 44)).reset_index(drop=True)
    if "--cv" in sys.argv:
        return cross_validate(d)
    t = surfaces(d)
    t.round(2).to_csv(OUTDIR / "ever_partnered_lexis.csv", index=False)
    draw(t)
    draw_overlay(t)


if __name__ == "__main__":
    main()
