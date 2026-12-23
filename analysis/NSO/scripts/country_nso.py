"""Charts of each country's own statistics office data, for its page in docs/country-data/.

Reads outputs/countries/<ISO3>.csv (indicator, group, year, value) and <ISO3>.yaml, both written by
country_data/<iso3>.py, and draws one line chart per indicator to outputs/countries/<ISO3>_<indicator>.html.
docs/_ext/country_pages.py puts them on the page. Any indicator works; the YAML names it:

    office: Istat
    indicators:
      asfr:
        tab: Birth rates by age          # tab title
        title: Births per 1,000 women by age   # chart title, after "<Country>: "
        unit: Births per 1,000 women     # y axis
        decimals: 1                      # in the Data tab
        color: age                       # age, order, sex or none
        note: "[Table](url), 1999-2024. Caveats."

Group is "" for a single line, else the line's name ("20–24", "First births").
"""

import sys

import pandas as pd
import plotly.graph_objects as go
import yaml

from common.countries import name
from common.paths import outputs_dir
from common.plot_colors import age_color, order_color, sex_color
from common.plotting import write_html

FOLDER = outputs_dir("NSO") / "countries"
PLAIN = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#7c5cd6", "#6e6e6e"]
COLORS = {"age": age_color, "order": order_color, "sex": sex_color}


def chart(iso, key, ind, df):
    fig = go.Figure()
    groups = list(dict.fromkeys(df["group"]))
    for i, group in enumerate(groups):
        d = df[df["group"] == group].sort_values("year")
        # Leave a gap where years are missing instead of drawing through it.
        d = d.set_index("year").reindex(range(d["year"].min(), d["year"].max() + 1)).reset_index()
        sparse = bool(d["value"].isna().mean() > 0.3)
        color = COLORS[ind["color"]](group) if ind.get("color", "none") in COLORS else PLAIN[i % len(PLAIN)]
        fig.add_trace(go.Scatter(
            x=d["year"], y=d["value"], name=group or ind["title"], mode="lines+markers" if sparse else "lines",
            connectgaps=sparse, line=dict(color=color, width=2), showlegend=len(groups) > 1,
            hovertemplate=f"{group + ' ' if group else ''}%{{x}}: %{{y:,.{ind.get('decimals', 1)}f}}<extra></extra>"))
    # Birth rates and counts are read against zero; mean ages and the TFR aren't.
    fig.update_layout(
        template="plotly_white", title=dict(text=f"{name(iso)}: {ind['title'][0].lower() + ind['title'][1:]}"
                                            if not ind["title"][:2].isupper() else f"{name(iso)}: {ind['title']}",
                                            x=0.01, font=dict(size=15)),
        yaxis=dict(title=ind.get("unit", ""), rangemode="tozero" if ind.get("zero", True) else "normal"),
        shapes=[dict(type="line", x0=2010, x1=2010, y0=0, y1=1, yref="paper", line=dict(color="#aaa", width=1, dash="dot"))],
        margin=dict(t=50, r=20, l=60, b=60), legend=dict(orientation="h", x=0, y=-0.12, yanchor="top"))
    write_html(fig, FOLDER / f"{iso}_{key}.html")


def main(isos):
    for meta_file in sorted(FOLDER.glob("*.yaml")):
        iso = meta_file.stem
        if isos and iso not in isos:
            continue
        meta = yaml.safe_load(meta_file.read_text(encoding="utf-8"))
        data = pd.read_csv(FOLDER / f"{iso}.csv", keep_default_na=False, dtype={"group": str})
        data["value"] = pd.to_numeric(data["value"])
        unknown = set(data["indicator"]) ^ set(meta["indicators"])
        if unknown:
            raise SystemExit(f"{iso}: in only one of the CSV and the YAML: {sorted(unknown)}")
        if data.duplicated(["indicator", "group", "year"]).any():
            raise SystemExit(f"{iso}: duplicate rows")
        for key, ind in meta["indicators"].items():
            chart(iso, key, ind, data[data["indicator"] == key])
        for old in FOLDER.glob(f"{iso}_*.html"):
            if old.stem.removeprefix(f"{iso}_") not in meta["indicators"]:
                old.unlink()


if __name__ == "__main__":
    main(sys.argv[1:])
