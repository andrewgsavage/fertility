"""How US couples met, by period in which they first met.

How Couples Meet and Stay Together (HCMST) 2017-2022 combined public file, v2.2 (Rosenfeld,
Thomas & Hausen, Stanford). Couples who met by 2017 are from the 2017 wave and
those who met in 2018-22 from new partners in the 2020 and 2022 waves (see common/hcmst.py), so the
last period is a different, much smaller sample and its segment is dotted.

Answers overlap, except that couples who met online are left out of "Bar or restaurant": many also
name the bar where they first met in person, which makes meeting in bars look like it rose after 2010.

Input (download into data/HCMST/hcmst_2017_2022.dta - not tracked in git):
  https://stacks.stanford.edu/file/druid:hg921sg6829/HCMST%202017%20to%202022%20small%20public%20version%202.2.dta
  (landing page: https://data.stanford.edu/hcmst2017)
"""

import warnings

import pandas as pd
import plotly.graph_objects as go
from plotly.colors import qualitative

from common.hcmst import couples, share
from common.paths import outputs_dir
from common.plotting import write_html

warnings.simplefilter("ignore")
OUTPUT = outputs_dir("HCMST") / "how_couples_meet_us.html"

BINS = [1939, 1959, 1969, 1979, 1989, 1999, 2004, 2009, 2014, 2017, 2022]
LABELS = ["<1960", "1960-69", "1970-79", "1980-89", "1990-99", "2000-04", "2005-09", "2010-14", "2015-17", "2018-22"]
SERIES = {
    "Online (all kinds)": "met_online",
    "Dating site or app": "internet_dating",
    "Through friends": "met_through_friend",
    "Through family": "met_through_family",
    "Work": "met_as_through_cowork",
    "Bar or restaurant": "bar_restaurant",
    "College": "college",
    "Church": "church",
}


def load():
    d = couples()
    d.loc[d.met_online == 1, "bar_restaurant"] = 0
    d["period"] = pd.cut(d.met, BINS, labels=LABELS)
    rows = []
    for p, g in d.groupby("period", observed=True):
        for name, c in SERIES.items():
            value, margin = share(g[c], g.weight)
            rows.append(dict(period=p, series=name, n=len(g), share=value, margin=margin))
    return pd.DataFrame(rows)


def plot(d):
    fig = go.Figure()
    for s, color in zip(d.series.unique(), qualitative.Plotly):
        x = d[d.series == s]
        for part, dash in ((x[x.period != LABELS[-1]], "solid"), (x[x.period.isin(LABELS[-2:])], "dot")):
            fig.add_trace(go.Scatter(
                x=part.period, y=part.share, mode="lines+markers", name=s, legendgroup=s, showlegend=dash == "solid",
                customdata=part[["n", "margin"]], marker_color=color,
                line=dict(width=3 if s == "Online (all kinds)" else 1.8, dash=dash, color=color),
                hovertemplate=s + " %{x}: %{y:.0f}% ± %{customdata[1]:.0f} (n=%{customdata[0]})<extra></extra>",
            ))
    fig.update_yaxes(title_text="% of couples", ticksuffix="%", rangemode="tozero")
    # labels like "2000-04" parse as dates, which drops the others
    fig.update_xaxes(title_text="Period couple first met", type="category", categoryorder="array",
                     categoryarray=LABELS)
    fig.update_layout(
        template="plotly_white", title="How US couples met, by period first met (HCMST)",
        legend=dict(x=1.02, y=1.0, xanchor="left", yanchor="top"), margin=dict(r=150, t=60),
        hovermode="closest",
    )
    return fig


if __name__ == "__main__":
    fig = plot(load())
    write_html(fig, OUTPUT)
