"""Average ideal number of children at ages 20-24 since 2010, countries with two or more DHS surveys.

From the first survey in 2010 or later to the latest, at least 4 years apart, with the last survey of 2005-2009 as
context. Surveys of ever-married women only are dropped. The change in births per woman is between the same two surveys.

Inputs: data_dir("DHS")/{PR_MIDL_W_MNA,PR_IDLC_W_ID0,FE_FRTR_W_TFR}_2026-12.json, from
https://api.dhsprogram.com/rest/dhs/data?indicatorIds=<indicator>&breakdown=all&f=json (TFR: breakdown=national).
Outputs: analysis/DHS/outputs/ideal_trend_dhs.csv, ideal_trend_dhs.html
"""

import json

import pandas as pd
import plotly.graph_objects as go

from common.paths import data_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("DHS")
EVER_MARRIED = {"Afghanistan", "Bangladesh", "Egypt", "Jordan", "Pakistan", "Maldives"}
EVER_MARRIED_ROUNDS = {("Indonesia", 2007), ("Turkey", 2008)}
NAMES = {"Congo Democratic Republic": "DR Congo", "Cote d'Ivoire": "Côte d'Ivoire"}


def load(indicator, category=None):
    d = pd.DataFrame(json.loads((data_dir("DHS") / f"{indicator}_2026-12.json").read_text(encoding="utf-8"))["Data"])
    return d[d.CharacteristicCategory == category] if category else d


def main():
    key = ["CountryName", "SurveyYear"]
    ideal = load("PR_MIDL_W_MNA", "Age (5-year groups)")
    p = ideal.pivot_table(index=key, columns="CharacteristicLabel", values="Value")[["20-24", "25-29"]]
    p["none"] = load("PR_IDLC_W_ID0", "Total").set_index(key).Value
    p["tfr"] = load("FE_FRTR_W_TFR").groupby(key).Value.first()
    rows = []
    for c, g in p.groupby(level=0):
        g = g.droplevel(0)
        g = g[[(c, y) not in EVER_MARRIED_ROUNDS for y in g.index]]
        since = [y for y in g.index if y >= 2010]
        if c in EVER_MARRIED or len(since) < 2 or since[-1] - since[0] < 4:
            continue
        before = [y for y in g.index if 2005 <= y < 2010]
        r = {"country": NAMES.get(c, c), "before": before[-1] if before else None, "first": since[0], "latest": since[-1],
             "ideal_20_24_before": g["20-24"].get(before[-1]) if before else None}
        for k, name in (("20-24", "ideal_20_24"), ("25-29", "ideal_25_29"), ("none", "ideal_none_all"), ("tfr", "tfr")):
            r |= {f"{name}_first": g[k][since[0]], f"{name}_latest": g[k][since[-1]]}
        rows.append(r)
    t = pd.DataFrame(rows).astype({"before": "Int64"}).sort_values("ideal_20_24_first")
    t.to_csv(OUT / "ideal_trend_dhs.csv", index=False, encoding="utf-8", lineterminator="\n")

    fig = go.Figure()
    b = t.dropna(subset=["ideal_20_24_before"])
    grey, blue = "#c3ccd4", "#1f5f8b"
    fig.add_trace(go.Scatter(x=b.ideal_20_24_before, y=b.country, mode="markers", name="Last survey of 2005–2009",
                             marker=dict(color=grey, size=6), customdata=b.before,
                             hovertemplate="%{y}, %{customdata}: %{x}<extra></extra>"))
    for name, col, year, mark in (("First survey since 2010", "ideal_20_24_first", "first", "circle-open"),
                                  ("Latest survey", "ideal_20_24_latest", "latest", "circle")):
        fig.add_trace(go.Scatter(x=t[col], y=t.country, mode="markers", name=name, customdata=t[year],
                                 marker=dict(color=blue, size=8, symbol=mark, line=dict(color=blue, width=1.5)),
                                 hovertemplate="%{y}, %{customdata}: %{x}<extra></extra>"))
    for r in b.itertuples():
        fig.add_shape(type="line", x0=r.ideal_20_24_before, x1=r.ideal_20_24_first, y0=r.country, y1=r.country,
                      line=dict(color=grey, width=1.2), layer="below")
    for r in t.itertuples():
        if r.ideal_20_24_first != r.ideal_20_24_latest:
            fig.add_annotation(x=r.ideal_20_24_latest, ax=r.ideal_20_24_first, y=r.country, ay=r.country, xref="x", axref="x",
                               yref="y", ayref="y", showarrow=True, arrowhead=2, arrowwidth=1.8, arrowcolor=blue, text="",
                               standoff=4)
    fig.update_xaxes(title_text="Average ideal number of children, women aged 20–24", dtick=1)
    fig.update_yaxes(categoryorder="array", categoryarray=t.country, dtick=1, tickfont_size=11)
    fig.update_layout(template="plotly_white", title="Ideal number of children at 20–24 in lower-income countries since 2010",
                      hovermode="closest", margin=dict(t=70, b=100, l=110), legend=dict(orientation="h", x=0, y=-0.1))
    write_html(fig, OUT / "ideal_trend_dhs.html")

    t["d_ideal"], t["d25"] = (t.ideal_20_24_latest - t.ideal_20_24_first).round(1), (t.ideal_25_29_latest - t.ideal_25_29_first).round(1)
    t["d_tfr"], t["d_none"] = (t.tfr_latest - t.tfr_first).round(1), (t.ideal_none_all_latest - t.ideal_none_all_first).round(1)
    print(t.drop(columns=["ideal_25_29_first", "ideal_25_29_latest"]).to_string(index=False))
    for k, e in (("d_ideal", 0.2), ("d25", 0.2), ("d_tfr", 0.2), ("d_none", 1)):
        print(k, "n", len(t), f"fell {e}+:", (t[k] <= -e + 1e-9).sum(), f"rose {e}+:", (t[k] >= e - 1e-9).sum(), "median", t[k].median())


if __name__ == "__main__":
    main()
