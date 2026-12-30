"""Smoothed trend lines with the actual values as faint dots, for noisy series over time (AGENTS.md says when).

noise_ratio(x, y): typical noise in one value as a share of the series' range. The rule's cut-off is 0.1.
    With span, the height of the y axis, a share of that instead: whether the noise is visible. Cut-off 0.02.
smooth(x, y): (x, fitted y) for each stretch without a gap or a break in method.
trend_traces(x, y, ...): the Scatter traces for one series, dots first. log=True for a log axis: fits the logs, so
the line shows percentage changes, and leaves out values of zero or less.
"""

import numpy as np
import plotly.graph_objects as go

REACH = 4  # survey intervals either side at which the weights reach zero
MIN_SIDE = 5  # a stretch with fewer points is joined, not smoothed


def _clean(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    keep = ~np.isnan(y)
    order = np.argsort(x[keep])
    return x[keep][order], y[keep][order]


def _stretches(x, breaks):
    """Index arrays between gaps (wider than the usual interval) and breaks (first x of each new method)."""
    if len(x) < 2:
        return [np.arange(len(x))]
    step = np.diff(x)
    cut = step > 1.5 * np.median(step)
    for b in breaks:
        cut |= (x[:-1] < b) & (x[1:] >= b)
    return np.split(np.arange(len(x)), np.flatnonzero(cut) + 1)


def noise_ratio(x, y, breaks=(), span=None):
    x, y = _clean(x, y)
    second = [np.diff(y[i], 2) for i in _stretches(x, breaks) if len(i) > 2]
    if not second or np.ptp(y) == 0:
        return float("nan")
    return float(np.sqrt(np.mean(np.concatenate(second) ** 2) / 6) / (span or np.ptp(y)))


def _local_linear(x, y):
    reach = REACH * np.median(np.diff(x))
    fit = []
    for at in x:
        w = np.sqrt(np.clip(1 - np.abs((x - at) / reach) ** 3, 0, None) ** 3)
        design = np.column_stack([np.ones_like(x), x - at])
        fit.append(np.linalg.lstsq(design * w[:, None], y * w, rcond=None)[0][0])
    return np.array(fit)


def smooth(x, y, breaks=()):
    x, y = _clean(x, y)
    return [(x[i], _local_linear(x[i], y[i]) if len(i) >= MIN_SIDE else y[i]) for i in _stretches(x, breaks)]


def trend_traces(x, y, *, name, color, showlegend=True, breaks=(), width=2.2, hovertemplate=None,
                 log=False):
    """Dots carry the hover, so readers get the actual values; the legend entry is the line's."""
    x, y = _clean(x, y)
    if log:
        x, y = x[y > 0], y[y > 0]
    traces = [go.Scatter(x=x, y=y, mode="markers", name=name, legendgroup=name, showlegend=False,
                         marker=dict(size=5, color=color, opacity=0.4), hovertemplate=hovertemplate)]
    lx, ly = [], []
    for sx, sy in smooth(x, np.log(y) if log else y, breaks):
        lx += [*sx.tolist(), None]
        ly += [*(np.exp(sy) if log else sy).tolist(), None]
    return [*traces, go.Scatter(x=lx[:-1], y=ly[:-1], mode="lines", name=name, legendgroup=name, showlegend=showlegend,
                                line=dict(color=color, width=width), hoverinfo="skip")]
