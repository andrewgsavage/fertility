"""Families with dependent children by number of dependent children, UK, 1996-2025: the BBC's
"44% of families have one dependent child" (docs/detail/one-and-done.md).

ONS Families and Households, UK 2025 (Labour Force Survey), Table 3. Download (data/ONS/families/, not tracked in git):
https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/families/datasets/familiesandhouseholdsfamiliesandhouseholds/current/familiesandhouseholdsuk2025.xlsx
Share = families with one / two / three or more dependent children over all families with dependent children.

Outputs (analysis/ONS/outputs/): families_by_dependent_children_uk.html, families_by_dependent_children_uk.csv.
"""

import openpyxl
import pandas as pd
import plotly.graph_objects as go

from common.paths import data_dir, outputs_dir
from common.plot_colors import ORDER_COLORS
from common.plotting import write_html
from common.smooth import mark_change, trend_traces

SOURCE = data_dir("ONS") / "families" / "familiesandhouseholdsuk2025.xlsx"
OUT = outputs_dir("ONS")
LINES = {"One child": ORDER_COLORS[1], "Two children": ORDER_COLORS[2], "Three or more children": ORDER_COLORS[3]}


def load():
    rows = list(openpyxl.load_workbook(SOURCE, read_only=True, data_only=True)["3"].iter_rows(values_only=True))
    header = next(r for r in rows if r[0] and str(r[0]).startswith("Number of families"))
    i = next(i for i, r in enumerate(rows) if r[0] == "All families")
    block = {"All": rows[i], **{str(r[0]).strip(): r for r in rows[i + 1:i + 4]}}
    out = [dict(year=int(c[:4]), **{k: r[j] for k, r in block.items()}) for j, c in enumerate(header) if c and str(c).endswith("Estimate")]
    d = pd.DataFrame(out).set_index("year").sort_index()
    return d[list(LINES)].div(d.All, axis=0)


if __name__ == "__main__":
    d = load()
    d.round(4).to_csv(OUT / "families_by_dependent_children_uk.csv")
    fig = go.Figure()
    for label, color in LINES.items():
        fig.add_traces(trend_traces(d.index, d[label], name=label, color=color, width=2,
                                    hovertemplate=f"{label}: %{{y:.1%}}<extra></extra>"))
    fig.add_vline(x=2010, line=dict(color="#999", width=1, dash="dot"))
    mark_change(fig, 2019.5, "By phone<br>2020–23")
    fig.update_layout(template="plotly_white", height=420, hovermode="x unified", margin=dict(t=90, l=50, r=20, b=40),
                      title=dict(text="UK families with dependent children, by number of dependent children", y=1, yref="container", yanchor="top", pad=dict(t=14)),
                      legend=dict(orientation="h", x=0, xanchor="left", yref="container", y=0.86, yanchor="top"),
                      yaxis=dict(range=[0, 0.55], tickformat=".0%", dtick=0.1), xaxis=dict(dtick=5))
    write_html(fig, OUT / "families_by_dependent_children_uk.html")
