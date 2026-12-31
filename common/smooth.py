"""Smoothed trend lines with the actual values as faint dots, for noisy series over time (AGENTS.md says when).

noise_ratio(x, y): typical noise in one value as a share of the series' range. The rule's cut-off is 0.1, for series of 8 to 19 points.
    With span, the height of the y axis, a share of that instead: whether the noise is visible. Cut-off 0.02.
smooth(x, y): (x, fitted y) for each stretch without a long gap or a large change in the data. Missing years are bridged.
trend_traces(x, y, ...): the Scatter traces for one series, dots first. log=True for a log axis: fits the logs, so
the line shows percentage changes, and leaves out values of zero or less.
mark_change(fig, x, text): a labelled dotted line in every panel, for a change of interview method the line runs across.
"""

import numpy as np
import plotly.graph_objects as go

REACH = 4  # survey intervals either side at which the weights reach zero; a longer gap splits the line
MIN_SIDE = 5  # a stretch with fewer points is joined, not smoothed


def _clean(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    keep = ~np.isnan(y)
    order = np.argsort(x[keep])
    return x[keep][order], y[keep][order]


def _stretches(x, breaks, longest):
    """Index arrays between gaps (over `longest` times the usual interval) and breaks (first x after each large change)."""
    if len(x) < 2:
        return [np.arange(len(x))]
    step = np.diff(x)
    cut = step > longest * np.median(step)
    for b in breaks:
        cut |= (x[:-1] < b) & (x[1:] >= b)
    return np.split(np.arange(len(x)), np.flatnonzero(cut) + 1)


def noise_ratio(x, y, breaks=(), span=None):
    x, y = _clean(x, y)
    second = [np.diff(y[i], 2) for i in _stretches(x, breaks, 1.5) if len(i) > 2]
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
    return [(x[i], _local_linear(x[i], y[i]) if len(i) >= MIN_SIDE else y[i]) for i in _stretches(x, breaks, REACH)]


def trend_traces(x, y, *, name, color, showlegend=True, breaks=(), width=2.2, hovertemplate=None,
                 log=False, dash=None):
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
                                line=dict(color=color, width=width, dash=dash), hoverinfo="skip")]


def mark_change(fig, x, text):
    """Put x between the last value collected the old way and the first collected the new way. Call after the traces."""
    fig.add_vline(x=x, line=dict(color="#666666", width=1, dash="dot"), row="all", col="all", annotation_text=text,
                  annotation_position="bottom left", annotation_font=dict(size=10, color="#666666"), annotation_align="right")
