"""Children per mother, one-child share, childless share and children per woman at single ages against year, one panel per country:
the family size section of docs/background/first-vs-second-birth.md. Same countries as cond_asfr_by_year.py.

HFD women by parity (exposRRpa.txt) at each age in completed years. Four or more children count as four.
England & Wales: ONS cohort Table 3 (common.ons_table3) at exact ages, year = cohort + age.

Outputs (HFD/outputs/): family_size_per_mother.html, family_size_one_child.html, family_size_childless.html,
family_size_per_woman.html, family_size.csv.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.country_names import COUNTRY_REGIONS, country_title
from common.hfd import age_to_int, read_hfd
from common.ons_table3 import load_table3_shares
from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

OUT = outputs_dir("HFD")
FIRST_YEAR = 1990
AGES = {a: age_color(a) for a in (25, 30, 35, 40, 45)}
PARITIES = ["n0", "n1", "n2", "n3", "n4"]
COLS, ROW_HEIGHT = 5, 170


def single_ages():
    e = read_hfd("exposRRpa.txt", ["code", "year", "age", *PARITIES])
    e["age"] = age_to_int(e["age"])
    uk = [dict(code="UK_ONS", year=cohort + age, age=age, **dict(zip(PARITIES, shares)))
          for cohort, ages in load_table3_shares().items() for age, shares in ages.items()]
    return pd.concat([e, pd.DataFrame(uk)], ignore_index=True)


def by_age():
    d = single_ages().dropna()
    d = d[d.age.isin(AGES)].set_index(["code", "year", "age"])[PARITIES]
    s = d.div(d.sum(axis=1), axis=0)
    per_woman = sum(k * s[f"n{k}"] for k in range(1, 5))
    mothers = 1 - s.n0
    return pd.DataFrame(dict(p0=s.n0, p1=s.n1, p2=s.n2, p3plus=s.n3 + s.n4, per_woman=per_woman,
                             per_mother=per_woman / mothers, one_child=s.n1 / mothers)).reset_index()


def facet(p, countries, column, title, yrange, fmt, dtick):
    nrows = -(-len(countries) // COLS)
    hover_fmt = ".2f" if fmt == ".1f" else fmt
    fig = make_subplots(rows=nrows, cols=COLS, shared_yaxes=True, horizontal_spacing=0.014, vertical_spacing=0.03,
                        subplot_titles=[country_title(c) for c in countries])
    fig.update_annotations(font_size=14)
    last = int(p.year.max())
    for i, code in enumerate(countries):
        row, col = i // COLS + 1, i % COLS + 1
        for age, color in AGES.items():
            s = p[(p.code == code) & (p.age == age)].set_index("year")[column].reindex(range(FIRST_YEAR, last + 1))
            fig.add_scatter(x=s.index, y=s, mode="lines", line=dict(width=1.8, color=color), name=f"Age {age}", legendgroup=str(age),
                            showlegend=i == 0, hovertemplate=f"Age {age}: %{{y:{hover_fmt}}}<extra></extra>", row=row, col=col)
        fig.add_vline(x=2010, line=dict(color="#999", width=1, dash="dot"), row=row, col=col)
        fig.update_xaxes(range=[FIRST_YEAR, last + 1], tickvals=[1990, 2000, 2010, 2020], ticktext=["'90", "'00", "'10", "'20"],
                         showticklabels=i + COLS >= len(countries), unifiedhovertitle=dict(text=f"<b>{country_title(code)}</b>, %{{x}}"), row=row, col=col)
        fig.update_yaxes(range=yrange, dtick=dtick, tickformat=fmt, row=row, col=col)
    height = ROW_HEIGHT * nrows + 130
    fig.update_layout(template="plotly_white", height=height, hovermode="x unified", margin=dict(t=110, l=50, r=20, b=40),
                      title=dict(text=title, y=1, yref="container", yanchor="top", pad=dict(t=14)),
                      legend=dict(orientation="h", x=0, xanchor="left", yref="container", y=1 - 48 / height, yanchor="top"))
    return fig


if __name__ == "__main__":
    countries = [c for codes in COUNTRY_REGIONS.values() for c in codes]
    p = by_age()
    p = p[p.code.isin(countries) & (p.year >= FIRST_YEAR)]
    p.round(5).sort_values(["code", "age", "year"]).to_csv(OUT / "family_size.csv", index=False)
    charts = {
        "per_mother": ("per_mother", "Children per mother at age 25, 30, 35, 40 and 45", [1.2, 3.0], ".1f", 0.4),
        "one_child": ("one_child", "Share of mothers with one child at age 25, 30, 35, 40 and 45", [0, 0.8], ".0%", 0.2),
        "childless": ("p0", "Share of women with no children at age 25, 30, 35, 40 and 45", [0, 1], ".0%", 0.2),
        "per_woman": ("per_woman", "Children per woman at age 25, 30, 35, 40 and 45, including women with none", [0, 2.7], ".1f", 0.5),
    }
    for key, args in charts.items():
        fig = facet(p, countries, *args)
        write_html(fig, OUT / f"family_size_{key}.html", height=f"{fig.layout.height}px")
