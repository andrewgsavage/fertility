"""US: do young adults without a shared home have a partner elsewhere? Chart (NSFG) and GSS comparison table.

NSFG: living with a partner / a partner in the past year but none at home / none in the past year, from
couples_by_early_sex_us.csv (run couples_by_early_sex_us.py first). Web interviews began in 2022, so those rounds are
drawn as a separate dashed segment, with in-person interviews alone as open markers.
GSS: `posslqy`, asked since 2012, says directly whether a steady partner lives elsewhere.

Outputs: analysis/SURVEYS/outputs/relationship_status_us.html, relationship_status_gss.csv
Run from the repo root: pixi run python analysis/SURVEYS/scripts/relationship_status_us.py
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("SURVEYS")
STATUS = {"living with a partner": ("Living with a partner", "#1b7837"),
          "partner, not living together": ("Partner in the past year, not living together", "#e08214"),
          "no partner in the past year": ("No partner in the past year", "#7b3294")}
GSS = {"living with a partner": (1, 2), "steady partner living elsewhere": (3,), "no steady partner": (4,)}


def middle(period):
    years = [int(y) for y in period.split("-")]
    return sum(years) / len(years)


def estimate(d, yes):
    """Weighted share and 95% half-width in percent, from variation between sampling units within strata."""
    w = d.wtssps
    p = (w * yes).sum() / w.sum()
    u = (w * (yes - p) / w.sum()).groupby([d.year, d.vstrat, d.vpsu]).sum().groupby(level=[0, 1])
    return 100 * p, 196 * (u.var(ddof=1).fillna(0) * u.size()).sum() ** 0.5


def gss():
    d = pd.read_stata(next(data_dir("GSS").glob("GSS_stata/*.dta")), convert_categoricals=False,
                      columns=["year", "age", "posslqy", "wtssps", "vstrat", "vpsu", "mode"])
    d = d[d.posslqy.between(1, 4) & d.wtssps.notna()]
    new = d.year >= 2021
    rows = []
    for lo, hi in ((20, 24), (25, 34)):
        a = d.age.between(lo, hi)
        for name, g in (("2012-2018", d[a & ~new]), ("2021-2024", d[a & new]),
                        ("2021-2024 in person or phone", d[a & new & (d["mode"] <= 2)])):
            for status, codes in GSS.items():
                v, ci = estimate(g, g.posslqy.isin(codes).astype(float))
                rows.append((f"{lo}-{hi}", name, status, round(v, 1), round(ci, 1), len(g)))
    return pd.DataFrame(rows, columns=["age", "period", "status", "percent", "ci95", "n"])


def chart():
    t = pd.read_csv(OUT / "couples_by_early_sex_us.csv")
    t = t[(t.table == "status") & (t.age == "20-24")]
    fig = make_subplots(cols=2, shared_yaxes=True, horizontal_spacing=0.05, subplot_titles=["Women", "Men"])
    for col, sex in enumerate(("Women", "Men"), 1):
        for key, (name, colour) in STATUS.items():
            d = t[(t.sex == sex) & (t.measure == key)]
            person = d[d.group.str.endswith("in person")].assign(group=lambda x: x.group.str[:9])
            d = d[~d.group.str.contains(" ")]
            old, new = d[d.group < "2020"], d[d.group > "2020"]
            for g, style in ((old, "old"), (pd.concat([old.tail(1), new]), "new"), (person, "person")):
                dots = style != "new"
                fig.add_trace(go.Scatter(
                    x=g.group.map(middle), y=g.value, name=name, legendgroup=key,
                    showlegend=col == 1 and style == "old",
                    mode="markers" if style == "person" else "lines+markers",
                    line=dict(color=colour, width=2.5, dash="dash" if style == "new" else None),
                    marker=dict(size=9 if style == "person" else 7, color="white" if style == "person" else colour,
                                line=dict(color=colour, width=2 if style == "person" else 0)),
                    error_y=dict(type="data", symmetric=False, array=g.hi - g.value, arrayminus=g.value - g.lo,
                                 thickness=1, width=3, visible=style != "person"),
                    customdata=g.group + (", in person only" if style == "person" else ""),
                    hovertemplate=f"{sex}, {name}<br>%{{customdata}}: %{{y:.0f}}%<extra></extra>"), row=1, col=col)
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="In-person interviews only",
                             marker=dict(size=9, color="white", line=dict(color="#555", width=2))), row=1, col=1)
    fig.update_yaxes(range=[0, 70], dtick=10)
    fig.update_yaxes(title_text="% of people aged 20–24", col=1)
    fig.update_xaxes(range=[2000, 2026], dtick=5, tick0=2000, title_text="Survey years (middle of round)")
    fig.update_layout(template="plotly_white", title="US: partners at 20–24, at home and elsewhere", hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.2, itemclick=False, itemdoubleclick=False),
                      margin=dict(t=80, b=120, l=60, r=15))
    write_html(fig, OUT / "relationship_status_us.html")


def main():
    g = gss()
    g.to_csv(OUT / "relationship_status_gss.csv", index=False, lineterminator="\n")
    print(g.to_string())
    chart()


if __name__ == "__main__":
    main()
