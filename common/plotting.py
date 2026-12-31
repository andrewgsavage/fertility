"""Writing Plotly figures as the standalone HTML pages the docs embed in iframes."""

import json
import pathlib

# write_html's own template doesn't stretch <html>/<body> to fill the iframe, so a
# default_height of 100% would collapse; this style makes it fill the frame.
FULL_PAGE_STYLE = "<style>html, body { height: 100%; margin: 0; }</style>"

# No in-iframe UI: the range control lives in the containing docs page (outside the
# iframe, e.g. docs/uk/cond-asfr.md / later-births.md) so one control can drive several
# charts at once. This exposes the filtering as window.setRange(lo, hi) for that external
# control to call via each iframe's contentWindow.
RANGE_POST_SCRIPT = """
var gd = document.getElementById('{plot_id}');
var traceGroups = __TRACE_GROUPS__;
window.setRange = function (lo, hi) {
    var visible = traceGroups.map(function (g) { return g === null ? true : (g >= lo && g <= hi); });
    Plotly.restyle(gd, {visible: visible});
};
"""


def range_post_script(trace_groups):
    """RANGE_POST_SCRIPT for a figure whose fig.data[i] belongs to group trace_groups[i]
    (None: always visible)."""
    return RANGE_POST_SCRIPT.replace("__TRACE_GROUPS__", json.dumps(trace_groups))


def y_limits_switch(fig, *, shared=True, x=1, y=1.12):
    """Give panels the same linear y limits, from 0, with buttons to switch to separate limits for each panel.

    For panels in one unit with no negative values. Call after the traces and axis styling are in place.
    shared: which limits the chart opens on. x, y: position of the buttons' top right corner, in paper units.
    """
    tops = {}
    for t in fig.data:
        err = t.error_y.array if t.error_y.array is not None else [0] * len(t.y)
        values = [v + (e or 0) for v, e in zip(t.y, err) if v is not None and v == v]
        if values:
            axis = "yaxis" + (t.yaxis or "y")[1:]
            tops[axis] = max(tops.get(axis, 0), *values)
    fig.update_yaxes(matches=None, showticklabels=True)

    def limits(same):
        return {f"{a}.range": [0, 1.05 * (max(tops.values()) if same else top)] for a, top in tops.items()}

    fig.update_layout({k.replace(".", "_"): v for k, v in limits(shared).items()})
    fig.update_layout(updatemenus=[dict(
        type="buttons", direction="right", active=0 if shared else 1, x=x, xanchor="right", y=y, yanchor="bottom",
        font_size=11, pad=dict(t=0, b=0), showactive=True,
        buttons=[dict(label=label, method="relayout", args=[limits(same)])
                 for label, same in (("Same y limits", True), ("Separate y limits", False))])])


def keep_legend(fig):
    """Plotly drops the legend entry of a trace with no points. Give those that carry one an invisible point."""
    for t in fig.data:
        if t.showlegend and len(t.x) == 0:
            t.update(x=[None], y=[None])
    return fig


def empty_panel(fig, row, col, text="Too few people to show"):
    """Replace a panel that has no data with a line of text."""
    panel = fig.get_subplot(row, col)
    x, y = (axis.plotly_name.replace("axis", "") for axis in (panel.xaxis, panel.yaxis))
    for kind in ("shapes", "annotations"):  # lines and labels drawn across every panel; titles use paper coordinates
        fig.layout[kind] = [m for m in fig.layout[kind] if (m.xref or "").split(" ")[0] != x]
    fig.update_xaxes(visible=False, row=row, col=col)
    fig.update_yaxes(visible=False, row=row, col=col)
    fig.add_annotation(text=text, x=0.5, y=0.5, xref=f"{x} domain", yref=f"{y} domain", showarrow=False,
                       font=dict(size=11, color="#666666"))
    return fig


def write_html(fig, path, *, height="100%", post_script=None, full_page=True, log=True):
    """Write fig as a full HTML page loading plotly.js from the CDN, responsive and 100% wide.

    height: default_height (e.g. f"{fig.layout.height}px" for a fixed-height facet grid).
    post_script: JS run after the plot is drawn.
    full_page: inject FULL_PAGE_STYLE so the page fills its iframe.
    log: print "Saved <path>".
    """
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(path, include_plotlyjs="cdn", full_html=True, post_script=post_script,
                   default_width="100%", default_height=height, config={"responsive": True})
    if full_page:
        html = path.read_text(encoding="utf-8")
        path.write_text(html.replace("<head>", "<head>\n" + FULL_PAGE_STYLE, 1), encoding="utf-8")
    if log:
        print(f"Saved {path}")
    return path
