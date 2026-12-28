"""Line chart of searches for height surgery beside rhinoplasty, quarterly, 2011-2019 average = 100.

Reads outputs/height_surgery.csv (height_surgery.py). Quarters with a month below Trends'
reporting threshold (value 0) are left out. Output: outputs/height_surgery.html.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir

OUT = outputs_dir("google_trends")
COLORS = {"Worldwide": "#222222", "United States": "#1f77b4", "United Kingdom": "#d62728",
          "Canada": "#2ca02c", "Australia": "#ff7f0e", "India": "#9467bd"}


def main():
    d = pd.read_csv(OUT / "height_surgery.csv")
    d = d[~d.partial]
    d["date"] = pd.to_datetime(d.month)
    height = d[d.request == "combined"]
    nose = d[(d.request == "benchmark") & (d.term == "rhinoplasty")]
    fig = make_subplots(1, 2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=["Height surgery", "Rhinoplasty (nose job)"])
    for col, s in enumerate([height, nose], 1):
        for place, color in COLORS.items():
            v = s[s.place == place].set_index("date").value
            base = v["2011":"2019"].mean()
            q = v.resample("QS").agg(["mean", "min"])
            y = (100 * q["mean"] / base).where(q["min"] > 0)
            fig.add_trace(go.Scatter(x=y.index, y=y.round(0), name=place, legendgroup=place,
                                     showlegend=col == 1, mode="lines",
                                     line=dict(color=color, width=3 if place == "Worldwide" else 1.6)),
                          1, col)
        fig.add_vrect(x0="2025-08-01", x1="2026-10-01", fillcolor="#999999", opacity=0.18,
                      line_width=0, row=1, col=col)
    fig.update_yaxes(rangemode="tozero", gridcolor="#e5e5e5")
    fig.update_yaxes(title_text="Search interest (2011–2019 average = 100)", col=1)
    fig.update_xaxes(gridcolor="#eeeeee", range=["2004-01-01", "2027-01-01"])
    fig.update_layout(title="Google searches for height surgery and rhinoplasty", template="plotly_white",
                      height=520, hovermode="x unified", legend=dict(orientation="h", y=-0.1))
    fig.write_html(OUT / "height_surgery.html", include_plotlyjs="cdn")


if __name__ == "__main__":
    main()
