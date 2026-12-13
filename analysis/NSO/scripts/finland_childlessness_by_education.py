"""Finland: women's childlessness at 30, 35, 40 and 45 by education, 1987-2022.

Input: analysis/NSO/intermediate/finland_childlessness_by_education_digitised.csv, digitised from Figures
4a-d of Jalovaara & Miettinen (2024), https://doi.org/10.31235/osf.io/tmqhz (the paper has no
tables): line colours were traced in the embedded images, one point per year, scaled on the
gridlines. Where one line hides another, the value is interpolated. Checked against the two values
the text gives (higher tertiary at 35: 30% in 2014, 37% in 2021).

Writes analysis/NSO/outputs/finland_childlessness_by_education.{csv,html}.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID, EDU_UPPER_MID
from common.paths import intermediate_dir, outputs_dir
from common.plotting import write_html

SERIES = [("Low", EDU_LOW), ("Upper secondary", EDU_LOWER_MID), ("Lower tertiary", EDU_UPPER_MID),
          ("Higher tertiary", EDU_HIGH)]
AGES = [30, 35, 40, 45]  # the paper has nothing below 30


def chart(d):
    fig = make_subplots(rows=2, cols=2, shared_xaxes=True, vertical_spacing=0.1, horizontal_spacing=0.08,
                        subplot_titles=[f"Age {a}" for a in AGES])
    for k, a in enumerate(AGES):
        for e, color in SERIES:
            s = d[(d.age == a) & (d.education == e)].sort_values("year")
            fig.add_trace(go.Scatter(
                x=s.year, y=s.childless_pct, name=e, legendgroup=e, showlegend=k == 0, mode="lines",
                line=dict(color=color, width=2),
                hovertemplate=f"{e}, %{{x}}: %{{y:.0f}}%<extra></extra>",
            ), row=k // 2 + 1, col=k % 2 + 1)
        fig.update_yaxes(rangemode="tozero", ticksuffix="%", row=k // 2 + 1, col=k % 2 + 1)
    fig.update_layout(template="plotly_white", height=600,
                      title="Finland: women without a child, by age and education",
                      title_y=0.98, title_yanchor="top",
                      legend=dict(orientation="h", x=0, y=1.07, xanchor="left", yanchor="bottom"),
                      margin=dict(l=50, r=20, t=120, b=40))
    return fig


def main():
    d = pd.read_csv(intermediate_dir("NSO") / "finland_childlessness_by_education_digitised.csv")
    out = outputs_dir("NSO")
    d.to_csv(out / "finland_childlessness_by_education.csv", index=False)
    t = d.pivot_table(index=["age", "education"], columns="year", values="childless_pct")
    print(t[[2010, 2015, 2022]].round(0).to_string())
    write_html(chart(d), out / "finland_childlessness_by_education.html")


if __name__ == "__main__":
    main()
