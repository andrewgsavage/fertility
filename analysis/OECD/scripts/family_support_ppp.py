"""What family support is worth per child, in constant 2024 international dollars (PPP).

1. Public spending on families per child from birth to 18, i.e. 18 times one year's spending per child
   under 18: OECD Family Database PF1.1 (cash, services
   and tax breaks, % of GDP) x World Bank GDP per head (PPP) / the share of people under 18
   (UN WPP 2024).
2. Value to a family of each change in cash support since 2010, by birth order
   (research/data/policy_value_per_child.csv): the change in what is paid from birth to 18, not
   discounted, for a child born in 2025, so every amount is converted at the 2025 PPP rate for household
   consumption (World Bank; Taiwan: IMF GDP rate) and moved to 2024 dollars with the US GDP deflator.
   An amount fixed years ago and not raised since therefore counts at what it buys now. Rows marked home or loan are paid
   only to families who buy a home or take the loan, and are kept out of the totals.
3. Cost to the state of one extra birth, from published studies.
4. The spending of 1. by type and year (SOCX programmes, which add up to PF1.1's cash and services).
5. The spending of 1. by type in 2019, split between first and later children (split_by_order: an estimate).
6. What a first, second and third child each gets by type and year, for the years whose rates by child are
   known (by_child).

Inputs: data/OECD/PF1_1_public_spending.xlsx (webfs.oecd.org/els-com/Family_Database/PF1_1_Public_spending_on_family_benefits.xlsx);
data/OECD/socx_pub_fam.csv (sdmx.oecd.org, OECD.ELS.SPD,DSD_SOCX_AGG@DF_PUB_FAM,1.0);
data/OECD/PF1_3_family_cash_benefits.xlsx (webfs.oecd.org/els-com/Family_Database/PF1_3_Family_Cash_Benefits.xlsx)
and SF_2_1_Fertility_rates.xlsx (births by order); data/HFD births by order;
data/WB/<indicator>.json (api.worldbank.org/v2/country/all/indicator/<indicator>?format=json&date=2000:2025&per_page=20000)
and imf_ppp_twn.json (www.imf.org/external/datamapper/api/v1/PPPEX/TWN); data/UN WPP 2024. Outputs (analysis/OECD/outputs/): family_spending_per_child.html and .csv,
cash_value_per_child.html and .csv, spending_vs_fertility.html, spending_by_type.html and .csv,
cash_value_by_type.html and .csv, spending_first_later.html and .csv,
spending_by_child.html and .csv; prints the tables.
"""

import csv
import json

import numpy as np
import openpyxl
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

WB = data_dir("WB")
OUT = outputs_dir("OECD")
VALUES = REPO / "research" / "data" / "policy_value_per_child.csv"
BASE = 2024
YEARS = 18  # childhood, birth to 18
NAMES = {"AUS": "Australia", "BLR": "Belarus", "CHN": "China", "EST": "Estonia", "FIN": "Finland", "FRA": "France",
         "GRC": "Greece", "HUN": "Hungary", "ITA": "Italy", "JPN": "Japan", "KOR": "South Korea", "POL": "Poland",
         "RUS": "Russia", "SRB": "Serbia", "SGP": "Singapore", "TWN": "Taiwan", "TUR": "Türkiye"}
ORDERS = ["first", "second", "third"]
COLOR = {"first": "#2a78d6", "second": "#e8a33d", "third": "#3b9c6e"}
APART = ("home", "loan")  # paid only on a home purchase or loan
# study: (country, estimate, currency, year, amount)
EXTRA_BIRTH = [("AUS", "Baby Bonus 2004", 50000, 2004, "lcu"),
               ("RUS", "Maternity capital 2007", 50000, 2007, "usd"),
               ("POL", "Family 500+ 2016", 389000, 2016, "usd")]


def wb(name):
    rows = json.loads((WB / f"{name}.json").read_text(encoding="utf-8"))[1]
    return {(r["countryiso3code"], int(r["date"])): r["value"] for r in rows if r["value"] is not None}


def us_prices():
    """{("USA", year): consumer price index}; 2025, not yet published, from the GDP deflator."""
    cpi = {k: v for k, v in wb("FP.CPI.TOTL").items() if k[0] == "USA"}
    cpi["USA", 2025] = cpi["USA", 2024] * 122.36 / 119.03  # World Bank NY.GDP.DEFL.ZS
    return cpi


def ppp_rates():
    rate = wb("PA.NUS.PRVT.PP")
    twn = json.loads((WB / "imf_ppp_twn.json").read_text(encoding="utf-8"))["values"]["PPPEX"]["TWN"]
    rate.update({("TWN", int(y)): v for y, v in twn.items()})
    return rate


def under_18():
    """{(ISO3, year): (children under 18, share of the population)}, WPP 2024."""
    d = pd.read_csv(data_dir("UN") / "WPP2024_PopulationBySingleAgeSex_Medium_1950-2023.csv.gz",
                    usecols=["ISO3_code", "Time", "AgeGrpStart", "PopTotal"], low_memory=False)
    d = d[(d.Time >= 2000) & d.ISO3_code.notna()]
    tot = d.groupby(["ISO3_code", "Time"]).PopTotal.sum()
    kids = d[d.AgeGrpStart < 18].groupby(["ISO3_code", "Time"]).PopTotal.sum()
    return pd.DataFrame({"kids": kids * 1000, "share": kids / tot})


# ---------- 1. spending per child ----------

def fill_tax(s):
    """Tax breaks with gaps filled between the years either side. The file writes some unreported years
    as 0 (every other year before 2009; the Netherlands and Japan in 2010), so a 0 between two years with
    tax breaks counts as a gap."""
    s = s.astype(float)
    pos = s[s > 0]
    if pos.empty:
        return s
    inside = (s.index > pos.index[0]) & (s.index < pos.index[-1])
    filled = s.mask(inside & (s == 0)).interpolate(method="index", limit_area="inside")
    return s.where(~inside, filled)


def oecd_share(start=2005):
    """iso3, name, year, total % of GDP (cash + services + tax breaks, gaps filled)."""
    ws = openpyxl.load_workbook(data_dir("OECD") / "PF1_1_public_spending.xlsx", data_only=True)["Time-series"]
    rows = list(ws.iter_rows(values_only=True))
    years = {i: int(v) for i, v in enumerate(rows[3]) if v is not None and str(v).isdigit()}
    part, names, cur = {}, {}, None
    for r in rows[4:]:
        if not r[1] or not r[0]:
            continue
        kind = str(r[0])[len(str(r[1])):].lstrip("-").lower()
        if kind == "total":
            names[r[1]] = str(r[2]).replace("Korea", "South Korea").replace("Slovak Republic", "Slovakia")
            continue
        kind = "tax" if kind.startswith("tax") else kind
        part[r[1], kind] = pd.Series({y: r[i] for i, y in years.items() if isinstance(r[i], (int, float))})
    out = []
    for c, n in names.items():
        s = pd.DataFrame({k: part.get((c, k), pd.Series(dtype=float)) for k in ("cash", "services", "tax")})
        s = s.sort_index()
        s["tax"] = fill_tax(s.tax)
        s = s[s.index >= start]
        out.append(s.assign(iso3=c, name=n).rename_axis("year").reset_index())
    return pd.concat(out)


def leave_share():
    """{(ISO3, year): public spending on maternity and parental leave, % of GDP}: SOCX programme 5.1.2,
    part of PF1.1's cash."""
    d = pd.read_csv(data_dir("OECD") / "socx_pub_fam.csv", low_memory=False)
    d = d[(d.UNIT_MEASURE == "PT_B1GQ") & (d.PROGRAMME_TYPE == "TP512")]
    return d.dropna(subset=["OBS_VALUE"]).set_index(["REF_AREA", "TIME_PERIOD"]).OBS_VALUE.to_dict()


def spending():
    d = oecd_share()
    leave = leave_share()
    d["leave"] = [leave.get((c, y), np.nan) for c, y in zip(d.iso3, d.year)]
    gdp, kids = wb("NY.GDP.PCAP.PP.KD"), under_18()
    cpi = us_prices()
    to_base = cpi["USA", BASE] / cpi["USA", 2021]  # the World Bank series is in 2021 dollars
    d["gdp"] = [gdp.get((c, y), np.nan) for c, y in zip(d.iso3, d.year)]
    d["share"] = [kids.share.get((c, y), np.nan) for c, y in zip(d.iso3, d.year)]
    for k in ("cash", "services", "tax", "leave"):
        d[k + "_child"] = YEARS * d[k] / 100 * d.gdp / d["share"] * to_base
    d["per_child"] = d.cash_child + d.services_child + d.tax_child
    d["pct_gdp"] = d.cash + d.services + d.tax
    return d.dropna(subset=["per_child"])


def spending_chart(d):
    a, b = (d[d.year == y].set_index("name").per_child for y in (2010, 2019))
    x = pd.DataFrame({"a": a, "b": b}).dropna().sort_values("b")
    fig = go.Figure()
    for n, r in x.iterrows():
        fig.add_trace(go.Scatter(x=[r.a, r.b], y=[n, n], mode="lines", line=dict(color="#c9c8c4", width=2),
                                 hoverinfo="skip", showlegend=False))
    for col, year, color in (("a", 2010, "#9a9995"), ("b", 2019, "#2a78d6")):
        fig.add_trace(go.Scatter(x=x[col], y=x.index, mode="markers", name=str(year), marker=dict(size=9, color=color),
                                 hovertemplate="%{y}, " + str(year) + ": $%{x:,.0f}<extra></extra>"))
    fig.update_layout(template="plotly_white", height=20 * len(x) + 110, margin=dict(t=40, l=120, r=20, b=50),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0))
    fig.update_xaxes(title="Public spending on families per child, birth to 18, 2024 PPP $", tickprefix="$",
                     tickformat=",", rangemode="tozero", gridcolor="#ecebe8")
    fig.update_yaxes(dtick=1)
    return fig, x


# type: (label, SOCX programmes, colour); tax breaks come from PF1.1
TYPES = {"benefits": ("Child benefits", ["TP511"], "#257de0"),
         "leave": ("Leave pay", ["TP512"], "#f2a600"),
         "childcare": ("Childcare and early education", ["TP521"], "#008a17"),
         "tax": ("Tax breaks", None, "#ec4647"),
         "other": ("Other cash and services", ["TP513", "TP522", "TP523"], "#8f8e8a")}
NOT_IN_PF = {"BGR": "Bulgaria", "HRV": "Croatia", "ROU": "Romania"}  # in SOCX, without tax breaks
TOP = 150_000  # shared y axis; Luxembourg (up to $307,000) is left out, Chile's 2020-21 payments run off it


def by_type():
    """name, year and each of TYPES, $ per child from birth to 18."""
    d = pd.read_csv(data_dir("OECD") / "socx_pub_fam.csv", low_memory=False)
    d = d[d.UNIT_MEASURE == "PT_B1GQ"]
    p = d.pivot_table(index=["REF_AREA", "TIME_PERIOD"], columns="PROGRAMME_TYPE", values="OBS_VALUE")
    pf = oecd_share(2000)
    tax, names = pf.set_index(["iso3", "year"]).tax, {**dict(zip(pf.iso3, pf.name)), **NOT_IN_PF}
    gdp, kids, cpi = wb("NY.GDP.PCAP.PP.KD"), under_18(), us_prices()
    out = []
    for (c, y), r in p.iterrows():
        if c not in names or (c, y) not in kids.index:
            continue
        k = YEARS / 100 * gdp[c, y] / kids.share[c, y] * cpi["USA", BASE] / cpi["USA", 2021]
        row = {t: k * r[codes].sum(min_count=1) for t, (_, codes, _) in TYPES.items() if codes}
        out.append({"iso3": c, "name": names[c], "year": y, **row, "tax": k * tax.get((c, y), np.nan)})
    d = pd.DataFrame(out)
    # a type a country never reports or always reports as nothing gets no line
    for t in TYPES:
        d.loc[~(d.groupby("iso3")[t].transform("max") > 0), t] = np.nan
    return d[["iso3", "name", "year", *TYPES]].sort_values(["name", "year"])


def by_type_chart(d, cols=4):
    d = d[d.iso3 != "LUX"]
    names = sorted(d.name.unique())
    rows = -(-len(names) // cols)
    height = 160 * rows + 90
    fig = make_subplots(rows=rows, cols=cols, shared_xaxes="all", shared_yaxes="all", subplot_titles=names,
                        horizontal_spacing=0.025, vertical_spacing=42 / (height - 90))
    for i, n in enumerate(names):
        g = d[d.name == n].set_index("year").reindex(range(2000, d.year.max() + 1))
        for t, (label, _, color) in TYPES.items():
            if g[t].notna().any():
                fig.add_trace(go.Scatter(x=g.index, y=g[t], mode="lines", name=label, legendgroup=t, showlegend=False,
                                         line=dict(color=color, width=2),
                                         hovertemplate=n + ", %{x}<br>" + label + ": $%{y:,.0f}<extra></extra>"),
                              row=i // cols + 1, col=i % cols + 1)
    for t, (label, _, color) in TYPES.items():
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=label, legendgroup=t,
                                 line=dict(color=color, width=2)), row=1, col=1)
    fig.update_xaxes(range=[2000, d.year.max()], tickvals=[2000, 2010, 2020], gridcolor="#ecebe8", tickfont_size=10,
                     showticklabels=True)
    fig.update_yaxes(range=[0, TOP], dtick=50_000, tickprefix="$", tickformat="~s", gridcolor="#ecebe8",
                     tickfont_size=10)
    fig.update_annotations(font_size=12)
    fig.add_annotation(text="Public spending per child, birth to 18, 2024 PPP $", textangle=-90, xref="paper",
                       yref="paper", x=0, xshift=-58, y=0.5, showarrow=False, font_size=12)
    fig.update_layout(template="plotly_white", height=height, margin=dict(t=60, l=72, r=14, b=30),
                      legend=dict(orientation="h", y=1, yanchor="bottom", yref="paper", x=0, itemwidth=30))
    fig.update_layout(legend_y=1 + 24 / (height - 90))
    return fig


# ---------- first and later children ----------

PF13_ISO = {"Italy": "ITA", "Poland": "POL", "Luxembourg": "LUX", "Germany": "DEU", "Slovak Republic": "SVK",
            "Austria": "AUT", "Lithuania": "LTU", "Estonia": "EST", "Belgium": "BEL", "Romania": "ROU",
            "Denmark": "DNK", "Spain": "ESP", "Sweden": "SWE", "Ireland": "IRL", "United Kingdom": "GBR",
            "Switzerland": "CHE", "Canada": "CAN", "Japan": "JPN", "Finland": "FIN", "Netherlands": "NLD",
            "Hungary": "HUN", "Norway": "NOR", "Latvia": "LVA", "Slovenia": "SVN", "Greece": "GRC",
            "Iceland": "ISL", "France": "FRA"}
# not used: families at these earnings get nothing, or almost nothing, for one child only because of an
# income test (Bulgaria, Croatia, Czechia, Portugal, Türkiye, US); Korea pays the same for every child but
# only to age 8, so in the OECD's family only the youngest counts
FLAT = {"KOR": (1, 1, 1)}
TAX_RATES = {"HUN": (10, 30, 59)}  # HUF 10,000 a month with one child, 2 x 20,000, 3 x 33,000: what each adds
AGES = {"benefits": range(18), "tax": range(18), "other": range(18), "leave": range(1), "childcare": range(1, 6)}
SPLIT_YEAR = 2019


def births_by_order():
    """{iso3: DataFrame, index year 1990-, share of births that are first, second, third or later}.
    HFD, or OECD SF2.1 (Eurostat) where HFD has no series; gaps filled, ends held."""
    out = {}
    ws = openpyxl.load_workbook(data_dir("OECD") / "SF_2_1_Fertility_rates.xlsx", data_only=True)[
        "Births by Birth Order"]
    rows = list(ws.iter_rows(values_only=True))
    years = {i: int(v) for i, v in enumerate(rows[3]) if v is not None and str(v).isdigit()}
    iso = {**{n: c for n, c in PF13_ISO.items()}, "Czechia": "CZE", "Portugal": "PRT", "Bulgaria": "BGR",
           "Croatia": "HRV", "Türkiye": "TUR", "Korea": "KOR", "United States": "USA"}
    for i in range(4, len(rows) - 2):
        if rows[i][0] in iso and rows[i][1] == "First birth":
            d = pd.DataFrame({k: {y: rows[i + j][c] for c, y in years.items()} for j, k in enumerate(ORDERS)})
            out[iso[rows[i][0]]] = d.apply(pd.to_numeric, errors="coerce")
    code = {"DEUTNP": "DEU", "GBR_NP": "GBR"}
    for path in [data_dir("HFD") / "HFD" / "birthsRRbo.txt"]:
        h = pd.read_csv(path, sep=r"\s+", skiprows=2, na_values=".")
        h["Code"] = h.Code.replace(code)
        for c in ("B1", "B2", "B3", "B4", "B5p"):
            h[c] = pd.to_numeric(h[c], errors="coerce")
        h["third"] = h[["B3", "B4", "B5p"]].sum(axis=1, min_count=1)
        h = h.rename(columns={"B1": "first", "B2": "second"}).groupby(["Code", "Year"])[ORDERS].sum(min_count=1)
        for c in h.index.get_level_values(0).unique():
            s = h.loc[c].dropna()
            if len(s[s.index >= 2005]) >= 8:
                out[c] = s
    done = {}
    for c, d in out.items():
        d = d[d.index >= (2013 if c == "FRA" else 1990)].dropna()  # France's earlier orders count within marriage
        if len(d):
            d = d.div(d.sum(axis=1), axis=0)
            done[c] = d.reindex(range(1990, 2024)).interpolate(limit_direction="both")
    return done


def benefit_rates():
    """{iso3: what a first, second and third child each adds to family benefits}, OECD PF1.3, 2024."""
    ws = openpyxl.load_workbook(data_dir("OECD") / "PF1_3_family_cash_benefits.xlsx", data_only=True)["Chart PF1.3.C"]
    out = dict(FLAT)
    for r in ws.iter_rows(values_only=True):
        v = [c for c in r if c is not None]
        for i, c in enumerate(v[:-4]):
            if str(c).strip() in PF13_ISO:
                a, b, d = v[i + 1:i + 4]
                out[PF13_ISO[str(c).strip()]] = (a, b - a, d - b)
    return out


def split_by_order(d, year=SPLIT_YEAR):
    """For each type, the spending per child under 18 that goes to first and to later children. Children
    are shared out by the birth order of the cohorts the type serves (AGES); child benefits also by
    benefit_rates, Hungary's tax breaks by TAX_RATES, everything else at the same rate for every child."""
    pop = pd.read_csv(data_dir("UN") / "WPP2024_PopulationBySingleAgeSex_Medium_1950-2023.csv.gz",
                      usecols=["ISO3_code", "Time", "AgeGrpStart", "PopTotal"], low_memory=False)
    pop = pop[(pop.Time == year) & (pop.AgeGrpStart < 18) & pop.ISO3_code.notna()].set_index(["ISO3_code", "AgeGrpStart"]).PopTotal
    births, rates, out = births_by_order(), benefit_rates(), []
    for r in d[d.year == year].itertuples():
        if r.iso3 not in births:
            continue
        for t, ages in AGES.items():
            amount = getattr(r, t)
            rate = rates.get(r.iso3) if t == "benefits" else TAX_RATES.get(r.iso3, (1, 1, 1)) if t == "tax" else (1, 1, 1)
            if amount != amount or rate is None:
                continue
            n = sum(pop[r.iso3, a] * births[r.iso3].loc[year - a] for a in ages)
            w = n * np.array(rate)
            out.append({"iso3": r.iso3, "name": r.name, "type": t, "children_first": n["first"] / n.sum(),
                        "spending_first": w["first"] / w.sum(), "first": amount * w["first"] / w.sum(),
                        "later": amount * (1 - w["first"] / w.sum())})
    return pd.DataFrame(out)


def split_chart(s):
    s = s[s.iso3 != "LUX"]
    names = sorted(s.name.unique(), reverse=True)
    fig = make_subplots(rows=1, cols=len(TYPES), shared_yaxes=True, horizontal_spacing=0.02,
                        subplot_titles=[TYPES[t][0].replace(" and ", "<br>and ") for t in TYPES])
    for i, t in enumerate(TYPES, start=1):
        g = s[s.type == t].set_index("name")
        for n, r in g.iterrows():
            fig.add_trace(go.Scatter(x=[r["first"], r.later], y=[n, n], mode="lines", showlegend=False, hoverinfo="skip",
                                     line=dict(color="#c9c8c4", width=2)), row=1, col=i)
        for k, label, color in (("first", "First children", COLOR["first"]), ("later", "Later children", COLOR["second"])):
            fig.add_trace(go.Scatter(x=g[k], y=g.index, mode="markers", name=label, legendgroup=k, showlegend=i == 1,
                                     marker=dict(size=8, color=color),
                                     hovertemplate="%{y}, " + label.lower() + "<br>" + TYPES[t][0]
                                     + ": $%{x:,.0f}<extra></extra>"), row=1, col=i)
    top = s[["first", "later"]].max().max()
    fig.update_xaxes(range=[-0.04 * top, 1.05 * top], dtick=40_000, tickprefix="$", tickformat="~s",
                     gridcolor="#ecebe8", tickfont_size=10)
    fig.update_yaxes(categoryorder="array", categoryarray=names, dtick=1, tickfont_size=11, gridcolor="#f4f3f1")
    fig.update_annotations(font_size=11)
    height = 20 * len(names) + 150
    fig.add_annotation(text=f"Public spending per child under 18, birth to 18, {SPLIT_YEAR}, 2024 PPP $", xref="paper",
                       yref="paper", x=0.5, y=0, yshift=-42, showarrow=False, font_size=12)
    fig.update_layout(template="plotly_white", height=height, margin=dict(t=90, l=100, r=10, b=60),
                      legend=dict(orientation="h", y=1 + 45 / (height - 150), yanchor="bottom", x=0))
    return fig


# child benefits: (first year, rates by child) where they differ from benefit_rates or changed after 2010.
# Italy shows the average only, and Latvia is left out: their 2024 rates date from 2022, after the spending data end.
SINCE = {"ITA": [(2022, None)],
         "EST": [(2018, (60, 60, 400))],  # EUR a month: third child 100, plus 300 for a large family
         "POL": [(2020, None)],  # 500+ paid for every child from July 2019; in 2016-2019 mainly from the second
         "JPN": [(2010, (13, 13, 13)), (2012, (1980, 1980, 2520))],  # JPY 1,000 a month; to age 15
         "LTU": [(2018, None)], "CAN": [(2017, None)], "SVN": [(2013, None)], "GRC": [(2018, None)],
         "KOR": [(2018, None)]}
NO_RATES = ("LVA", "LUX")
FROM = 2010


def by_child(d):
    """For each type and year from 2010, what a first, second and third child each gets, $ from birth to 18,
    or for types and years without rates by child only the average ("mean")."""
    pop = pd.read_csv(data_dir("UN") / "WPP2024_PopulationBySingleAgeSex_Medium_1950-2023.csv.gz",
                      usecols=["ISO3_code", "Time", "AgeGrpStart", "PopTotal"], low_memory=False)
    pop = pop[(pop.Time >= FROM) & (pop.AgeGrpStart < 18) & pop.ISO3_code.notna()]
    pop = pop.set_index(["ISO3_code", "Time", "AgeGrpStart"]).PopTotal.sort_index()
    births, rates, out = births_by_order(), benefit_rates(), []
    for r in d[(d.year >= FROM) & d.iso3.isin([c for c in rates if c in births and c not in NO_RATES])].itertuples():
        for t in TYPES:
            amount, rate = getattr(r, t), None
            if amount != amount:
                continue
            if t == "benefits":
                for start, own in SINCE.get(r.iso3, [(FROM, None)]):
                    if r.year >= start:
                        rate = own or rates[r.iso3]
            elif t == "tax" and r.year >= 2011:
                rate = TAX_RATES.get(r.iso3)
            row = {"iso3": r.iso3, "name": r.name, "year": r.year, "type": t, "mean": amount}
            if rate is not None:
                n = sum(pop[r.iso3, r.year, a] * births[r.iso3].loc[r.year - a] for a in AGES[t])
                n = n / n.sum()
                row.update(zip(ORDERS, amount * np.array(rate) / (n * np.array(rate)).sum()))
            out.append(row)
    return pd.DataFrame(out).sort_values(["name", "type", "year"])


DASH = {"first": "solid", "second": "dash", "third": "dot"}


def by_child_chart(d, cols=3, top=None):
    names = sorted(d.name.unique())
    rows = -(-len(names) // cols)
    height = 185 * rows + 130
    years = range(FROM, d.year.max() + 1)
    fig = make_subplots(rows=rows, cols=cols, shared_xaxes="all", shared_yaxes="all", subplot_titles=names,
                        horizontal_spacing=0.03, vertical_spacing=44 / (height - 130))

    for i, n in enumerate(names):
        for t, (label, _, color) in TYPES.items():
            g = d[(d.name == n) & (d.type == t)].set_index("year").reindex(years)
            split = g["first"].notna()
            lines = [("mean", "average child", "solid", 0.4, g["mean"].where(~split))]
            lines += [(k, f"{k} child", DASH[k], 1, g[k]) for k in ORDERS]
            for k, who, dash, opacity, y in lines:
                if y.notna().any():
                    fig.add_trace(go.Scatter(x=list(years), y=y, mode="lines", name=f"{label}, {who}", legendgroup=t,
                                             showlegend=False, opacity=opacity, line=dict(color=color, width=2, dash=dash),
                                             hovertemplate=n + ", %{x}<br>" + f"{label}, {who}" + ": $%{y:,.0f}<extra></extra>"),
                                  row=i // cols + 1, col=i % cols + 1)
    for t, (label, _, color) in TYPES.items():
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=label, legendgroup=t,
                                 line=dict(color=color, width=2)), row=1, col=1)
    for name, dash, opacity in (("First child", "solid", 1), ("Second child", "dash", 1), ("Third child", "dot", 1),
                                ("Average child (no split)", "solid", 0.4)):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=name, legend="legend2", opacity=opacity,
                                 line=dict(color="#6b6b68", width=2, dash=dash)), row=1, col=1)
    fig.update_xaxes(range=[FROM, d.year.max()], tickvals=[2010, 2015, 2020], gridcolor="#ecebe8", tickfont_size=10,
                     showticklabels=True)
    top = top or 1.03 * d[["mean", *ORDERS]].max().max()
    fig.update_yaxes(range=[0, top], dtick=50_000, tickprefix="$", tickformat="~s", gridcolor="#ecebe8", tickfont_size=10)
    fig.update_annotations(font_size=12)
    fig.add_annotation(text="Public spending per child, birth to 18, 2024 PPP $", textangle=-90, xref="paper",
                       yref="paper", x=0, xshift=-58, y=0.5, showarrow=False, font_size=12)
    inner = height - 130
    fig.update_layout(template="plotly_white", height=height, margin=dict(t=100, l=72, r=14, b=30),
                      legend=dict(orientation="h", x=0, y=1 + 48 / inner, yanchor="bottom"),
                      legend2=dict(orientation="h", x=0, bgcolor="rgba(0,0,0,0)", y=1 + 22 / inner, yanchor="bottom"))
    return fig


# ---------- 2. cash changes ----------

def cash_values():
    rate, cpi, kids = ppp_rates(), us_prices(), under_18().kids
    out = []
    for r in csv.DictReader(VALUES.open(encoding="utf-8")):
        c, y = r["iso3"], int(r["year"])
        row = dict(iso3=c, country=NAMES[c], year=y, policy=r["policy"], type=r["type"], conditional=r["conditional"], basis=r["basis"],
                   url=r["url"])
        for k in ORDERS:
            v = r[k]
            v = float(v[6:]) / kids[c, y] * 18 if v.startswith("child:") else float(v)  # national total -> per child
            row[k] = v / rate[c, 2025] * cpi["USA", BASE] / cpi["USA", 2025]
        out.append(row)
    return pd.DataFrame(out)


def cash_chart(t):
    t = t.sort_values("third")
    fig = go.Figure()
    for k in ORDERS[::-1]:
        fig.add_trace(go.Bar(y=t.index, x=t[k], orientation="h", name=f"{k.capitalize()} child", marker_color=COLOR[k],
                             hovertemplate="%{y}, " + k + " child: $%{x:,.0f}<extra></extra>"))
    fig.update_layout(template="plotly_white", barmode="group", height=38 * len(t) + 110, bargap=0.25,
                      margin=dict(t=40, l=110, r=20, b=50),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, traceorder="reversed"))
    fig.update_xaxes(title="Change in cash support from birth to 18, policies since 2010, 2024 PPP $", tickprefix="$",
                     tickformat=",", gridcolor="#ecebe8", zeroline=True, zerolinecolor="#9a9995")
    return fig


# how a cash change is paid (the type column of VALUES): (label, colour)
PAID = {"birth": ("Birth payments", "#f2a600"),
        "early": ("Allowances for the first years (to age 1–5)", "#00b894"),
        "child": ("Child allowances (to age 7–19)", "#257de0"),
        "tax": ("Tax breaks", "#ec4647"),
        "home": ("Home grant and loan write-off", "#8f8e8a")}


def cash_by_type(v):
    """country, type and the summed change for a first, second and third child."""
    return v.groupby(["country", "type"])[ORDERS].sum().reset_index()


def cash_by_type_chart(t, cols=4):
    names = sorted(t.country.unique())
    rows = -(-len(names) // cols)
    height = 190 * rows + 110
    fig = make_subplots(rows=rows, cols=cols, shared_yaxes="all", subplot_titles=names, horizontal_spacing=0.025,
                        vertical_spacing=46 / (height - 110))
    x = [k.capitalize() for k in ORDERS]
    for i, n in enumerate(names):
        g = t[t.country == n].set_index("type")
        for k, (label, color) in PAID.items():
            if k in g.index:
                fig.add_trace(go.Bar(x=x, y=g.loc[k, ORDERS], name=label, legendgroup=k, showlegend=False,
                                     marker_color=color,
                                     hovertemplate=n + ", %{x} child<br>" + label + ": $%{y:,.0f}<extra></extra>"),
                              row=i // cols + 1, col=i % cols + 1)
    for k, (label, color) in PAID.items():
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=label, legendgroup=k,
                                 marker=dict(color=color, size=11, symbol="square")), row=1, col=1)
    top = t[ORDERS].max().max()
    fig.update_yaxes(range=[-0.07 * top, 1.05 * top], dtick=25_000, tickprefix="$", tickformat="~s",
                     gridcolor="#ecebe8", zeroline=True, zerolinecolor="#9a9995", tickfont_size=10)
    fig.update_xaxes(categoryorder="array", categoryarray=x, tickfont_size=10)
    fig.update_annotations(font_size=12)
    fig.add_annotation(text="Change in support, birth to 18, policies since 2010, 2024 PPP $", textangle=-90,
                       xref="paper", yref="paper", x=0, xshift=-58, y=0.5, showarrow=False, font_size=12)
    fig.update_layout(template="plotly_white", barmode="group", bargap=0.25, bargroupgap=0.08, height=height,
                      margin=dict(t=80, l=72, r=14, b=30),
                      legend=dict(orientation="h", y=1 + 24 / (height - 110), yanchor="bottom", x=0))
    return fig


# ---------- spending against fertility ----------

def tfr():
    d = pd.read_csv(data_dir("UN") / "WPP2024_Demographic_Indicators_Medium.csv.gz",
                    usecols=["ISO3_code", "Time", "TFR"], low_memory=False)
    return d.dropna().set_index(["ISO3_code", "Time"]).TFR


def versus_chart(d, x0=2010, x1=2019):
    f = tfr()
    p = d.pivot(index="iso3", columns="year", values="per_child")
    n = d.drop_duplicates("iso3").set_index("iso3").name
    t = pd.DataFrame({"level": p[x0], "change": 100 * (p[x1] / p[x0] - 1)}).dropna()
    t["tfr"] = [100 * (f[c, x1] / f[c, x0] - 1) for c in t.index]
    t["name"] = n.reindex(t.index)
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04)
    for i, (k, title) in enumerate((("level", f"Spending per child, birth to 18, in {x0}, 2024 PPP $"),
                                    ("change", f"Change in spending per child, {x0}–{x1}")), start=1):
        fig.add_trace(go.Scatter(x=t[k], y=t.tfr, mode="markers+text", text=t.index, textposition="top center",
                                 textfont=dict(size=9, color="#6b6b68"), marker=dict(size=8, color="#2a78d6"),
                                 hovertext=t.name, hovertemplate="%{hovertext}: %{x:,.0f}, TFR %{y:+.0f}%<extra></extra>",
                                 showlegend=False), row=1, col=i)
        fig.update_xaxes(title=title, row=1, col=i, gridcolor="#ecebe8")
    fig.update_xaxes(tickprefix="$", tickformat=",", row=1, col=1)
    fig.update_xaxes(ticksuffix="%", row=1, col=2)
    fig.update_yaxes(title=f"Change in TFR, {x0}–{x1}", ticksuffix="%", row=1, col=1)
    fig.update_yaxes(gridcolor="#ecebe8", zerolinecolor="#9a9995")
    fig.update_layout(template="plotly_white", height=460, margin=dict(t=20, l=70, r=20, b=50))
    return fig, t


def main():
    d = spending()
    d.round(3).to_csv(OUT / "family_spending_per_child.csv", index=False)
    fig, x = spending_chart(d)
    write_html(fig, OUT / "family_spending_per_child.html", height=f"{fig.layout.height}px")
    print(fig.layout.height, "px")
    print(x.round(-2).astype(int).to_string())
    fig, t = versus_chart(d)
    write_html(fig, OUT / "spending_vs_fertility.html")
    print(t.round(1).to_string())
    g = wb("NY.GDP.PCAP.PP.KD")
    t["gdp"] = [100 * (g[c, 2019] / g[c, 2010] - 1) for c in t.index]
    print("Spearman", t[["level", "change", "tfr", "gdp"]].corr("spearman").round(2).to_string())
    y = by_type()
    y.round(0).to_csv(OUT / "spending_by_type.csv", index=False)
    fig = by_type_chart(y)
    write_html(fig, OUT / "spending_by_type.html", height=f"{fig.layout.height}px")
    print(fig.layout.height, "px")
    s = split_by_order(y)
    s.round(3).to_csv(OUT / "spending_first_later.csv", index=False)
    fig = split_chart(s)
    write_html(fig, OUT / "spending_first_later.html", height=f"{fig.layout.height}px")
    print(fig.layout.height, "px")
    c = by_child(y)
    c.round(0).to_csv(OUT / "spending_by_child.csv", index=False)
    fig = by_child_chart(c)
    write_html(fig, OUT / "spending_by_child.html", height=f"{fig.layout.height}px")
    print(fig.layout.height, "px")
    v = cash_values()
    v.round(0).to_csv(OUT / "cash_value_per_child.csv", index=False)
    tot = v[~v.conditional.isin(APART)].groupby("country")[ORDERS].sum()
    fig = cash_chart(tot)
    write_html(fig, OUT / "cash_value_per_child.html", height=f"{fig.layout.height}px")
    print(fig.layout.height, "px")
    t = cash_by_type(v)
    t.round(0).to_csv(OUT / "cash_value_by_type.csv", index=False)
    fig = cash_by_type_chart(t)
    write_html(fig, OUT / "cash_value_by_type.html", height=f"{fig.layout.height}px")
    print(fig.layout.height, "px")
    print(t.round(-2).to_string())
    print(v[["country", "year", "policy", *ORDERS, "conditional"]].to_string(float_format="{:,.0f}".format))
    print(tot.round(-2).sort_values("third").to_string())
    f = tfr()
    iso = v.drop_duplicates("country").set_index("country").iso3
    chk = tot.assign(tfr=[100 * (f[iso[c], 2023] / f[iso[c], 2010] - 1) for c in tot.index])
    print(chk.tfr.round(0).to_dict(), chk.corr("spearman").tfr.round(2).to_dict())
    rate, fx, cpi = ppp_rates(), wb("PA.NUS.FCRF"), us_prices()
    for c, name, amount, y, unit in EXTRA_BIRTH:
        lcu = amount * (fx[c, y] if unit == "usd" else 1)
        print(c, name, round(lcu), "lcu ->", round(lcu / rate[c, y] * cpi["USA", BASE] / cpi["USA", y], -3))


if __name__ == "__main__":
    main()
