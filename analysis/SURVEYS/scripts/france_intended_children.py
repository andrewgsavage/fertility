"""France: number of children adults aged 18-29 intend to have, 2005 and 2024 (INED ERFI surveys).

Read from the bars of figure 3 in Bouchet-Valat & Toulemon, Population & Societies 635 (2025), to about 1 point. The
2024 bars agree with the text: none or one 27% of women and 35% of men, three or more 22% and 15%.

Outputs: research/data/survey_france_intended_children.csv, analysis/SURVEYS/outputs/fra_intended_children.html
"""

import pandas as pd
import plotly.graph_objects as go
from census_wanting_children import row
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plotting import write_html

URL = "https://shs.cairn.info/journal-population-societies-2025-7-8-page-1?lang=en"
NUMBERS = ["None", "1", "2", "3", "4 or more"]
SHARES = {("female", 2005): [4, 7, 46, 29, 13], ("female", 2024): [13, 14, 51, 16, 6],
          ("male", 2005): [4, 8, 53, 25, 9], ("male", 2024): [15, 20, 50, 10, 5]}


def main():
    rows = [row("INED ERFI", "FRA", y, sex, (18, 29), f"intended children: {n.lower()}", "all", v, "percent", URL,
                "figure 3, read from the bars") for (sex, y), vals in SHARES.items() for n, v in zip(NUMBERS, vals)]
    pd.DataFrame(rows).to_csv(REPO / "research" / "data" / "survey_france_intended_children.csv", index=False,
                              encoding="utf-8", lineterminator="\n")
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, subplot_titles=("Women", "Men"), horizontal_spacing=0.05)
    for col, sex in enumerate(("female", "male"), 1):
        for y, color in ((2005, "#a9b8c6"), (2024, "#1f5f8b")):
            fig.add_trace(go.Bar(x=NUMBERS, y=SHARES[sex, y], name=str(y), legendgroup=str(y), showlegend=col == 1,
                                 marker_color=color, hovertemplate=f"{y}, %{{x}}: about %{{y}}%<extra></extra>"),
                          row=1, col=col)
    fig.update_yaxes(title_text="% of adults aged 18–29", col=1)
    fig.update_xaxes(title_text="Children intended")
    fig.update_layout(template="plotly_white", barmode="group", margin=dict(t=80, b=110),
                      title="France: number of children 18–29s intend to have", legend=dict(orientation="h", x=0, y=-0.2))
    write_html(fig, outputs_dir("SURVEYS") / "fra_intended_children.html")


if __name__ == "__main__":
    main()
