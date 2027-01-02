"""Ireland, censuses 2011, 2016 and 2022: share of people aged 25-34 and 35-44 living with their parents, by education completed and sex.

  F8045  people aged 18 and over still living with their parents, by education, age and sex
  F8037  population aged 15 and over, by education, age, sex and marital status
  https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/<table>/JSON-stat/2.0/en

Low: no formal education to lower secondary. Medium: upper secondary, technical or vocational, advanced certificate or apprenticeship.
High: higher certificate and above. Students, and people whose education isn't stated, are in none of them.

Outputs: analysis/NSO/outputs/living_with_parents_by_education_ireland.csv, .html and _share.html; prints the docs' table.
"""

import itertools
import json
import sys

import pandas as pd
import plotly.graph_objects as go
import requests
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID
from common.plotting import write_html

API = "https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{}/JSON-stat/2.0/en"
CACHE = data_dir("NSO") / "living_arrangements" / "irl"
NAME = "living_with_parents_by_education_ireland"
LEVEL = {"No formal education": "low", "Primary": "low", "Lower secondary": "low", "Upper secondary": "medium", "Technical/vocational": "medium",
         "Advanced certificate/completed apprenticeship": "medium", "Higher certificate": "high",
         "Ordinary bachelor degree/professional qualification or both": "high", "Honours bachelor degree/professional qualification or both": "high",
         "Postgraduate diploma or degree": "high", "Doctorate (PhD)": "high", "Economic status - total at school, university, etc.": "student",
         "Economic status - other": "unknown", "Not stated": "unknown", "Total education ceased and not ceased": "all"}
LABEL = {"low": ("Below upper secondary", EDU_LOW), "medium": ("Upper secondary", EDU_LOWER_MID), "high": ("Tertiary", EDU_HIGH)}
SEX = {"Female": "Women", "Male": "Men"}
AGES = {"25 - 34 years": "25-34", "35 - 44 years": "35-44"}


def table(code):
    path = CACHE / f"{code}.json"
    if not path.exists():
        r = requests.get(API.format(code), timeout=120)
        r.raise_for_status()
        path.write_bytes(r.content)
    j = json.loads(path.read_text("utf-8"))
    labels = [[j["dimension"][d]["category"]["label"][c] for c in j["dimension"][d]["category"]["index"]] for d in j["id"]]
    d = pd.DataFrame(itertools.product(*labels), columns=[j["dimension"][i]["label"] for i in j["id"]]).assign(value=j["value"])
    if "Detailed Marital Status" in d:
        d = d[(d["Detailed Marital Status"] == "All marital status") & (d.Statistic == "Population aged 15 years and over")]
    d = d[d.Sex.isin(SEX) & d["Age Group"].isin(AGES)]
    d = d.assign(sex=d.Sex.map(SEX), age=d["Age Group"].map(AGES), year=d["Census Year"].astype(int), edu=d["Highest Level of Education Completed"].map(LEVEL))
    assert d.edu.notna().all()
    return d.groupby(["sex", "age", "year", "edu"]).value.sum()


def chart(s, m, title, name):
    ages = list(AGES.values()) if m == "parents" else ["25-34"]
    fig = make_subplots(rows=1, cols=2 * len(ages), subplot_titles=[f"{x} {a.replace('-', '–')}" for a in ages for x in SEX.values()], shared_yaxes=True,
                        horizontal_spacing=0.03)
    for c, (a, x) in enumerate(itertools.product(ages, SEX.values()), 1):
        for e, (label, color) in LABEL.items():
            g = s[(s.sex == x) & (s.age == a) & (s.edu == e)]
            fig.add_trace(go.Scatter(x=g.year, y=g[m], name=label, legendgroup=label, showlegend=c == 1, mode="lines+markers", line=dict(color=color, width=2),
                                     hovertemplate=f"{x} {a.replace('-', '–')}, {label.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=1, col=c)
    fig.update_yaxes(range=[0, 1.1 * s[s.age.isin(ages)][m].max()], ticksuffix="%")
    fig.update_xaxes(tickvals=[2011, 2016, 2022], range=[2009.5, 2023.5])
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01), height=430, margin=dict(t=110, l=50, r=15, b=35),
                      legend=dict(orientation="h", x=0, y=1.1, yanchor="bottom"), hovermode="closest")
    write_html(fig, outputs_dir("NSO") / name)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    home, people = table("F8045"), table("F8037")
    s = pd.DataFrame({"parents": 100 * home / people, "n": people}).reset_index()
    known = s[s.edu.isin(LABEL)].groupby(["sex", "age", "year"]).n.sum()
    s["share"] = [100 * r.n / known[(r.sex, r.age, r.year)] if r.edu in LABEL else None for r in s.itertuples()]
    s.round(2).to_csv(outputs_dir("NSO") / f"{NAME}.csv", index=False)
    chart(s, "parents", "Living with parents, Ireland", f"{NAME}.html")
    chart(s, "share", "Share at each level of education, Ireland", f"{NAME}_share.html")
    print("| Group | Education | 2011 | 2016 | 2022 | Share of group, 2011 | 2022 |\n|---|---|--:|--:|--:|--:|--:|")
    for a, x, e in itertools.product(AGES.values(), SEX.values(), LABEL):
        g = s[(s.sex == x) & (s.age == a) & (s.edu == e)].set_index("year")
        print(f"| {x} {a.replace('-', '–')} | {LABEL[e][0]} | " + " | ".join(f"{v:.0f}%" for v in g.parents) + f" | {g.share[2011]:.0f}% | {g.share[2022]:.0f}% |")
    t = people.unstack("edu")
    print((100 * t[["student", "unknown"]].div(t["all"], axis=0)).round(1).to_string())
    print("parts over total:", (t.drop(columns="all").sum(axis=1) / t["all"]).round(4).unique())
    print(s[s.edu == "all"].round(1).to_string())


if __name__ == "__main__":
    main()
