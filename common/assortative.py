"""Educational sorting net of the education distribution.

Couple tables have the woman's education in rows and the man's in columns, low to high.

expected(): the couple table a later period would have if its women and men in couples kept
their own education distribution but matched with the base period's odds ratios (iterative
proportional fitting).

choo_siow(): the couple table implied by everyone of each education, singles included, under
the Choo & Siow (2006) model mu_ij = K_ij * sqrt(mu_i0 * mu_0j), where mu_i0 and mu_0j are the
single women and men. K (the gain from each pairing) comes from the base period.
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BLUE, ORANGE, AQUA, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#9ca3af"


def expected(base, t, n=300):
    e = base.astype(float).copy()
    r, c = t.sum(1), t.sum(0)
    for _ in range(n):
        e *= (r / e.sum(1))[:, None]
        e *= c / e.sum(0)
    return e


def gains(couples, single_w, single_m):
    return couples / np.sqrt(np.outer(single_w, single_m))


def choo_siow(K, women, men, n=20000):
    """Couple table given gains K and everyone by education (women = rows, men = columns)."""
    a, b = np.sqrt(women), np.sqrt(men)
    for _ in range(n):
        B = K @ b
        a = (-B + np.sqrt(B * B + 4 * women)) / 2
        A = a @ K
        b_new = (-A + np.sqrt(A * A + 4 * men)) / 2
        done = np.allclose(b_new, b, rtol=1e-12, atol=0)
        b = b_new
        if done:
            break
    mu = K * np.outer(a, b)
    assert np.allclose(mu.sum(1) + a * a, women) and np.allclose(mu.sum(0) + b * b, men)
    return mu


def same(t):
    return np.trace(t) / t.sum()


def shares(t):
    """Same level, woman more educated, man more educated."""
    s = t.sum()
    return np.trace(t) / s, np.tril(t, -1).sum() / s, np.triu(t, 1).sum() / s


def ratio(base, t):
    """Mixed couples, actual over expected with the base period's matching."""
    return (1 - same(t)) / (1 - same(expected(base, t)))


def table(w_lev, m_lev, wt, k, smooth=0.0):
    """Weighted couple table and its effective sample size."""
    wt = np.asarray(wt, float)
    t = np.full((k, k), smooth)
    np.add.at(t, (np.asarray(w_lev, int), np.asarray(m_lev, int)), wt)
    return t, wt.sum() ** 2 / (wt ** 2).sum()


def draw(t, neff, rng):
    """One multinomial resample of a couple table (cells kept above zero so it can be a base)."""
    return rng.multinomial(int(round(neff)), t.ravel() / t.sum()).reshape(t.shape) + 0.25


def boot(base, t, n=500, seed=0):
    """Bootstrap draws of ratio(); base and t are (table, effective n) pairs."""
    rng = np.random.default_rng(seed)
    return np.array([ratio(draw(*base, rng), draw(*t, rng)) for _ in range(n)])


def summary(base, t, n_boot=500):
    e = expected(base[0], t[0])
    s, hypo, hyper = shares(t[0])
    es, ehypo, ehyper = shares(e)
    rnd = same(np.outer(t[0].sum(1), t[0].sum(0)) / t[0].sum())
    out = dict(same=100 * s, expected_same=100 * es, random_same=100 * rnd,
               woman_more=100 * hypo, expected_woman_more=100 * ehypo,
               man_more=100 * hyper, expected_man_more=100 * ehyper, ratio=(1 - s) / (1 - es))
    if t is base:
        return out | dict(lo=np.nan, hi=np.nan, sd=np.nan)
    b = boot(base, t, n_boot)
    return out | dict(lo=np.percentile(b, 2.5), hi=np.percentile(b, 97.5), sd=b.std())


def style(fig, title, **layout):
    fig.update_layout(template="plotly_white", title=title, margin=dict(t=70, b=70),
                      legend=dict(orientation="h", x=0, y=-0.15), **layout)
    return fig


def ratio_lines(d, x, series, colors, title):
    """Actual / expected mixed couples over time, one line per value of `series`, with 95% ranges."""
    fig = go.Figure()
    for i, (name, g) in enumerate(d.groupby(series, sort=False)):
        fig.add_trace(go.Scatter(
            x=g[x], y=g.ratio, name=name, mode="lines+markers", marker=dict(size=8, color=colors[i]),
            line=dict(color=colors[i], width=2), customdata=g[["lo", "hi", "same", "expected_same"]],
            error_y=dict(type="data", symmetric=False, array=g.hi - g.ratio, arrayminus=g.ratio - g.lo,
                         color=colors[i], thickness=1, width=3),
            hovertemplate=name + " %{x}: %{y:.2f} (%{customdata[0]:.2f} to %{customdata[1]:.2f})<br>same level "
            "%{customdata[2]:.1f}%, expected %{customdata[3]:.1f}%<extra></extra>"))
    fig.add_hline(y=1, line=dict(color="grey", dash="dot"))
    return style(fig, title, yaxis_title="Mixed couples, actual ÷ expected")


def share_lines(d, x, title):
    """Same-level couples (%): actual, with base-period matching, and with random matching."""
    names = list(dict.fromkeys(d.series))
    fig = make_subplots(rows=1, cols=len(names), shared_yaxes=True, subplot_titles=names, horizontal_spacing=0.04)
    for c, name in enumerate(names, 1):
        g = d[d.series == name]
        for col, label, color, dash in [("same", "Actual", BLUE, "solid"),
                                        ("expected_same", "Expected with base-period matching", ORANGE, "solid"),
                                        ("random_same", "Random matching", GREY, "dot")]:
            fig.add_trace(go.Scatter(x=g[x], y=g[col], name=label, legendgroup=label, showlegend=c == 1,
                                     mode="lines+markers", marker=dict(size=7),
                                     line=dict(color=color, width=2, dash=dash),
                                     hovertemplate=label + " %{x}: %{y:.1f}%<extra></extra>"), row=1, col=c)
    fig.update_yaxes(range=[0, 100])
    fig.update_yaxes(title="Couples at the same level (%)", col=1)
    return style(fig, title)
