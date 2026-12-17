"""Share of women in a couple against births per woman since 2000, by five-year age group:
2010 = 100, absolute, and absolute on a log axis.

Small multiples, six per row: three countries, each at 20-24 and 25-29. Births and first births: HFD asfrRR.txt and asfrRRbo.txt
(unweighted mean of single ages). Couples:
    Denmark, Finland, Netherlands   national registers, yearly, analysis/NSO/outputs/coupling_nso.csv
    Canada     census: 2001 UN World Marriage Data, 2006-2021 Statistics Canada
    Japan      census: 2000 and 2015 UN World Marriage Data, 2005, 2010 and 2020 national tables
    S Korea    the same
    UK         census: 2001 and 2011 Eurostat (UK), 2021 ONS (England and Wales); no comparable 20-24.
               Births: England and Wales; HFD has no births by order before 2013
    US         American Community Survey, 2008, 2010, 2019 and 2024
In the 2010 = 100 version, where a census series has no 2010 value, its 2010 base is interpolated between the censuses either side.

Outputs: analysis/HFD/outputs/coupling_since_2000.html, coupling_since_2000_abs.html, coupling_since_2000_log.html
"""

import math
import sys

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import age_to_int, read_hfd
from common.paths import ANALYSIS, outputs_dir
from common.plotting import write_html

sys.path.insert(0, str(ANALYSIS / "eurostat" / "scripts"))
from change_matrix import load_census_couples  # noqa: E402

OUT = outputs_dir("HFD")
AGES = [20, 25]
LABEL = {a: f"{a}–{a + 4}" for a in AGES}
REGISTERS = {"Denmark": "DNK", "Finland": "FIN", "Netherlands": "NLD"}
MEASURES = {"couple": ("In a couple", "#d95f02"), "births": ("Births per woman", "#1f77b4"),
            "first": ("First births per woman", "#7fb3de")}
COUNTRIES = {"Denmark": "DNK", "Finland": "FIN", "Netherlands": "NLD", "UK": "GBRTENW", "Canada": "CAN", "US": "USA",
             "Japan": "JPN", "S Korea": "KOR"}
BASE = 2010
RANGE = [30, 135]
RANGES = {"S Korea": [0, 300]}  # its changes are several times larger than the rest
ABS_NAMES = {"couple": "In a couple (%)", "births": "Births per 1,000 women", "first": "First births per 1,000 women"}
ABS_RANGE = [0, 155]
LOG_RANGE = [1.5, 200]  # one range for every country, so equal slopes are equal % changes
LOG_TICKS = [2, 5, 10, 20, 50, 100]


def births():
    """{(code, age group): DataFrame by year of births and first births per 1,000 women}"""
    a = read_hfd("asfrRR.txt", ["code", "year", "age", "births"])
    b = read_hfd("asfrRRbo.txt")
    b.columns = [c.lower() for c in b.columns]
    b = b.rename(columns={"asfr1": "first"})[["code", "year", "age", "first"]]
    d = a.merge(b, on=["code", "year", "age"], how="left")
    d["age"] = age_to_int(d.age)
    d = d[d.age.between(20, 29)]
    d["group"] = d.age // 5 * 5
    g = d.groupby(["code", "group", "year"])
    m = 1000 * pd.DataFrame({"births": g.births.mean(), "first": g["first"].mean()})
    return {k: x.droplevel([0, 1]) for k, x in m.groupby(level=[0, 1])}


def couples():
    """{(country, age group): Series by year of % of women in a couple}"""
    out = {}
    nso = pd.read_csv(outputs_dir("NSO") / "coupling_nso.csv", dtype={"age": str})
    nso = nso[nso.sex == "Women"]
    for c in REGISTERS:
        for a in AGES:
            out[c, a] = nso[(nso.country == c) & (nso.age == f"{a}-{a + 4}")].set_index("year").share.sort_index()
    un = pd.read_csv(outputs_dir("UN") / "coupling_un.csv")
    un = un[(un.sex == "Women") & un.source.str.contains("Census")]
    census, _ = load_census_couples()
    for c, iso, years in (("Canada", "CAN", (2001,)), ("Japan", "JPN", (2000, 2015)), ("S Korea", "KOR", (2000, 2015))):
        for a in AGES:
            x = un[(un.country == c) & un.year.isin(years) & (un.age == f"{a}-{a + 4}")].set_index("year").share
            assert sorted(x.index) == list(years), (c, a)
            s = dict(census[f"couple_census_{a}_{a + 4}"][iso]) | x.to_dict()
            out[c, a] = pd.Series(s).sort_index()
    ew = pd.read_csv(outputs_dir("ONS") / "coupling_by_education_census2021.csv")
    ew = ew[ew.sex == "Female"].groupby("age")[["couple", "n"]].sum()
    r = ew.loc["Aged 25 to 29 years"]
    s = {y: v for y, v in census["couple_census_25_29"]["GBR"].items() if y in (2001, 2011)}
    out["UK", 25] = pd.Series(s | {2021: 100 * r.couple / r.n})
    acs = pd.read_csv(outputs_dir("ACS") / "acs_births_by_union.csv")
    acs["group"] = acs.age // 5 * 5
    g = acs.groupby(["group", "year"])[["coupled", "women"]].sum()
    for a in AGES:
        out["US", a] = (100 * g.coupled / g.women)[a]
    return out


def index_2010(s):
    """s as % of its 2010 value, interpolated if 2010 is missing; None if 2010 is outside the series."""
    s = s.dropna()
    if s.empty or not s.index.min() <= BASE <= s.index.max():
        return None
    base = s.reindex(sorted({*s.index, BASE})).interpolate("index")[BASE]
    return 100 * s / base


def grid(coup, rates, scale="index"):
    """scale: "index" (2010 = 100), "abs" (% and per 1,000 women) or "log" (the same on a log axis)"""
    index = scale == "index"
    common = {"index": RANGE, "abs": ABS_RANGE, "log": LOG_RANGE}[scale]
    ranges = RANGES if index else {}
    per_row = 3
    n = -(-len(COUNTRIES) // per_row)
    fig = make_subplots(rows=n, cols=2 * per_row, shared_xaxes=True, vertical_spacing=0.11)
    # A wider gap between countries than between a country's two age groups.
    inner, outer = 0.002, 0.05
    width = (1 - per_row * inner - (per_row - 1) * outer) / (2 * per_row)
    for i, (c, code) in enumerate(COUNTRIES.items()):
        row, first = i // per_row + 1, 2 * (i % per_row) + 1
        for j, a in enumerate(AGES):
            d = rates[code, a].join(coup.get((c, a), pd.Series(dtype=float)).rename("couple"), how="outer")
            d = d[d.index >= 2000]
            for k, (name, colour) in MEASURES.items():
                s = index_2010(d[k]) if index else d[k].dropna()
                if s is None or s.empty:
                    continue
                if not index:
                    name = ABS_NAMES[k]
                lo, hi = ranges.get(c, common)
                assert lo <= s.min() and s.max() <= hi, (c, a, k)
                points = k == "couple" and c not in REGISTERS
                fig.add_trace(go.Scatter(x=s.index, y=s, name=name, legendgroup=k, showlegend=i == j == 0,
                                         mode="lines+markers" if points else "lines", marker=dict(size=6),
                                         line=dict(color=colour, width=2.2),
                                         hovertemplate=f"{name} %{{x}}: %{{y:{'.0f' if index else '.1f'}}}<extra></extra>"),
                              row=row, col=first + j)
            # Scale labels at the start of each row, and on the right edge for a country with its own scale.
            own = c in ranges and first + j == 4
            fig.update_yaxes(range=ranges.get(c, common), showticklabels=first + j == 1 or own,
                             side="right" if own else "left", row=row, col=first + j)
        x0 = (i % per_row) * (2 * width + inner + outer)
        top = fig.get_subplot(row, first).yaxis.domain[1]
        label = dict(y=top, xref="paper", yref="paper", xanchor="center", yanchor="bottom", showarrow=False)
        for j, a in enumerate(AGES):
            left = x0 + j * (width + inner)
            fig.update_xaxes(domain=[left, left + width], row=row, col=first + j)
            fig.add_annotation(text=LABEL[a], x=left + width / 2, **label)
        fig.add_annotation(text=f"<b>{c}</b>", x=x0 + width + inner / 2, yshift=15, **label)
    fig.add_vline(x=BASE, line=dict(color="#bbbbbb", width=1, dash="dot"))
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(t=135, r=10, l=32, b=30),
                      title=dict(text="Coupling and births" + {"index": ", 2010 = 100", "abs": "", "log": ", log scale"}[scale],
                                 font=dict(size=15), x=0.01, y=0.985, yanchor="top"),
                      legend=dict(orientation="h", x=0, y=1.07, yanchor="bottom"))
    fig.update_annotations(font_size=11)
    if not index:
        # These load in hidden tabs, where plotly measures legend text as 0 wide and overlaps the entries.
        fig.update_layout(legend=dict(entrywidth=175, entrywidthmode="pixels"))
    if scale == "log":
        fig.update_yaxes(type="log", range=[math.log10(v) for v in LOG_RANGE], tickvals=LOG_TICKS)
    fig.update_xaxes(tickvals=[2000, 2010, 2020], ticktext=["’00", "", "’20"], range=[1999, 2026.5], tickfont=dict(size=10))
    for i in range(len(COUNTRIES) - per_row, len(COUNTRIES)):  # the lowest panel of each column
        for j in (1, 2):
            fig.update_xaxes(showticklabels=True, row=i // per_row + 1, col=2 * (i % per_row) + j)
        # The age groups are too close together for a ’00 label on the second.
        fig.update_xaxes(ticktext=["", "", "’20"], row=i // per_row + 1, col=2 * (i % per_row) + 2)
    return fig


if __name__ == "__main__":
    coup, rates = couples(), births()
    for scale, suffix in (("index", ""), ("abs", "_abs"), ("log", "_log")):
        write_html(grid(coup, rates, scale), OUT / f"coupling_since_2000{suffix}.html")
