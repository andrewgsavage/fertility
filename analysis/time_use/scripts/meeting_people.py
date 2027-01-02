"""How often people meet others in person, by age: European Social Survey 2002-2023 (27 countries, and the UK on its own)
and Community Life Survey 2013/14-2021/22 (England).

Reads data/SURVEYS/socialising-dating-2026-12/ess_sclmeet_atlas_age.csv (export from atlasofsocialattitudes.eu) and the
Community Life Survey reference tables in data/SURVEYS/community_life/ (gov.uk, collection "Community Life Survey").
Writes outputs/meeting_several_europe.html, meeting_weekly_europe.html (and both with _arrows), meeting_weekly_uk.html, meeting_weekly_england.html,
meeting_people.csv, meeting_people_europe.csv (averages of rounds, for the docs' table), europe_meeting_index_2010.html and
europe_meeting_index_2010.csv (its averages). The index chart also reads outputs/socialising.csv (fetch_socialising.py) for Eurostat's survey.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from socialising_charts import age_arrows

from common.paths import data_dir, outputs_dir
from common.plot_colors import ALL_AGES_COLOR, age_color
from common.plotting import write_html
from common.smooth import smooth, trend_traces

SURVEYS = data_dir("SURVEYS")
FREQUENCIES = {
    "At least once a week": ["Once a week", "Several times a week", "Every day"],
    "Several times a week or every day": ["Several times a week", "Every day"],
}
ESS_AGES = ["15-24", "25-44"]
ROUND_YEAR = {**{n: 2000 + 2 * n for n in range(1, 10)}, 11: 2023}  # round 10 left out: pandemic, and six countries changed method
BASE_ROUNDS = [4, 5, 6]  # 2008, 2010 and 2012
POOLED = {"2006-2011": (3, 5), "2012-2019": (6, 9), "2023-2024": (11, 11)}  # rounds
PANDEMIC = 2020  # the line isn't fitted across it
CLS_AGES = {"16-24": "16 to 24", "25-34": "25 to 34", "35-49": "35 to 49"}
CLS_FILES = {"2017/18": ("y1718.xlsx", "A2"), "2018/19": ("y1819.xlsx", "A3"), "2019/20": ("y1920.xlsx", "A3")}


def ess(frequencies=FREQUENCIES):
    d = pd.read_csv(SURVEYS / "socialising-dating-2026-12" / "ess_sclmeet_atlas_age.csv")
    d = d[d.breakdown_group.isin(ESS_AGES) & (d.country_name != "Romania")]  # one round only
    d["round"] = d.wave_id.str[4:].astype(int)
    parts = [d[d.category.isin(c)].groupby(["country_name", "round", "breakdown_group", "year"], as_index=False).value.sum().assign(measure=m)
             for m, c in frequencies.items()]
    return pd.concat(parts).rename(columns={"country_name": "country", "breakdown_group": "age", "year": "period"}).assign(survey="ESS")


def community_life():
    """Met family or friends in person at least weekly: by age from each year's own table, all adults from the time series."""
    rows = []
    for year, (name, sheet) in CLS_FILES.items():
        table = pd.read_excel(SURVEYS / "community_life" / name, sheet_name=sheet, header=None)
        assert "Meet up in person" in " ".join(map(str, table.iloc[:7].values.ravel()))
        for age, label in CLS_AGES.items():
            row = next(r for r in table.values.tolist() if label in r)
            rows.append([age, year, *row[row.index(label) + 1:][:3]])
    last = pd.read_excel(SURVEYS / "community_life" / "y2122.ods", sheet_name="A3", header=None, engine="odf")
    last = last[last[0].astype(str).str.startswith("Meet up in person")]
    for age, label in CLS_AGES.items():
        row = last[last[2] == label].iloc[0].tolist()
        rows += [[age, "2020/21", *row[3:6]], [age, "2021/22", *row[8:11]]]
    series = pd.read_excel(SURVEYS / "community_life" / "y2021.xlsx", sheet_name="A2", header=None)
    years = next(r for r in series.values.tolist() if "2013/14" in r)
    values = next(r for r in series.values.tolist() if any(str(c).startswith("Meet up in person") for c in r))
    rows += [["All adults", y, v, None, None] for y, v in zip(years, values) if str(y)[4:5] == "/" and len(str(y)) == 7]
    total = last[last[2] == "Total"].iloc[0].tolist()
    rows.append(["All adults", "2021/22", *total[8:11]])
    d = pd.DataFrame(rows, columns=["age", "period", "value", "lower", "upper"])
    return d.assign(measure="At least once a week", survey="Community Life Survey", country="England")


def style(fig, title, top):
    fig.update_yaxes(range=[0, 100], dtick=20, ticksuffix="%")
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.98, yanchor="top"), height=450,
                      hovermode="closest", margin=dict(t=top, r=20, l=50, b=40),
                      legend=dict(orientation="h", x=0, y=1.1, yanchor="bottom", font=dict(size=11)))


def ess_chart(d):
    fig = make_subplots(rows=1, cols=2, subplot_titles=list(FREQUENCIES), horizontal_spacing=0.08)
    for j, measure in enumerate(FREQUENCIES, 1):
        for age in ESS_AGES:
            x = d[(d.measure == measure) & (d.age == age)]
            name = age.replace("-", "–")
            for t in trend_traces(x.period, x.value, name=name, color=age_color(age), showlegend=j == 1, breaks=(PANDEMIC,),
                                  hovertemplate=f"{name}, %{{x}}: %{{y:.0f}}%<extra></extra>"):
                fig.add_trace(t, row=1, col=j)
    fig.update_xaxes(range=[2001, 2024], tick0=2005, dtick=5)
    style(fig, "Meeting friends, relatives or colleagues socially, United Kingdom", 120)
    return fig


def countries_chart(d, measure):
    names = sorted(d.country.unique())
    columns, rows = 5, -(-len(names) // 5)
    height = 170 * rows + 100
    fig = make_subplots(rows=rows, cols=columns, subplot_titles=names, horizontal_spacing=0.025, vertical_spacing=0.05)
    for i, country in enumerate(names):
        for age in ESS_AGES:
            x = d[(d.country == country) & (d.measure == measure) & (d.age == age)]
            name = age.replace("-", "–")
            for t in trend_traces(x.period, x.value, name=name, color=age_color(age), showlegend=i == 0, breaks=(PANDEMIC,),
                                  hovertemplate=f"{country}, {name}, %{{x}}: %{{y:.0f}}%<extra></extra>"):
                fig.add_trace(t, row=i // columns + 1, col=i % columns + 1)
    fig.update_xaxes(range=[2001, 2025], tick0=2010, dtick=10)
    style(fig, f"Meeting friends, relatives or colleagues {measure.lower()}", 100)
    fig.update_annotations(font_size=12)
    fig.update_yaxes(dtick=25, tickfont_size=10, showticklabels=False)
    fig.update_yaxes(showticklabels=True, col=1)
    fig.update_layout(height=height, legend_y=1 + 25 / (height - 140))
    return fig


def countries_arrows(d, measure, path):
    """Each country's trend since 2010 at 15-24 (x) and 25-44 (y), without round 10."""
    d = d[d["round"] != 10]
    values = {c: (p.index, p["15-24"], p["25-44"]) for c, g in d[d.measure == measure].groupby("country")
              for p in [g.pivot_table(index="period", columns="age", values="value")]}
    shown = age_arrows(values, f"Meeting friends, relatives or colleagues {measure.lower()},<br>by age: trend from 2010 to the latest survey",
                       ("15–24", "25–44"), path, 3)
    last = {c: values[c][0].max() for c in shown}
    print(measure, "arrows:", len(shown), "left out:", sorted(set(values) - set(shown)),
          "ending before 2023:", {c: y for c, y in last.items() if y < 2023})


def indices():
    """{(row, column title): index by country (rows) and year}, 2010 = 100, for countries with every survey."""
    out = {}
    e = pd.read_csv(outputs_dir("time_use") / "socialising.csv")
    # Estonia's 2022 jump (9% to 37% at 25-34) is probably a change of method.
    e = e[(e.measure == "daily_friends") & (e.country != "Estonia")]
    for row, age in enumerate(("16–24", "25–34"), 1):
        p = e[e.age == age].pivot(index="country", columns="year", values="value").dropna()
        base = p[2006] + (p[2015] - p[2006]) * (2010 - 2006) / (2015 - 2006)
        out[row, "Every day, friends<br>(Eurostat)"] = p.div(base, axis=0) * 100
    titles = {"Every day": "Every day (European<br>Social Survey)", "Several times a week or every day": "Several times<br>a week or more", "At least once a week": "At least<br>once a week"}
    d = ess({"Every day": ["Every day"], **FREQUENCIES})
    d = d[d["round"].isin(ROUND_YEAR)]
    for row, age in enumerate(ESS_AGES, 1):
        for measure, title in titles.items():
            p = d[(d.age == age) & (d.measure == measure)].pivot(index="country", columns="round", values="value").dropna()
            out[row, title] = (p.div(p[BASE_ROUNDS].mean(axis=1), axis=0) * 100).rename(columns=ROUND_YEAR)
    return out


def index_chart(data):
    """Styled like the 2019 = 100 charts in abortion_rates_since_2010.py, with the average's latest value at its end."""
    columns = list(dict.fromkeys(c for _, c in data))
    ages = {1: ("16–24", "15–24"), 2: ("25–34", "25–44")}
    fig = make_subplots(rows=2, cols=len(columns), shared_yaxes=True, shared_xaxes=True, horizontal_spacing=0.02, vertical_spacing=0.09,
                        subplot_titles=[f"{c}<br>{ages[r][min(i, 1)]}" if r == 1 else ages[r][min(i, 1)] for r in ages for i, c in enumerate(columns)])
    for (row, title), index in data.items():
        col, yearly = columns.index(title) + 1, len(index.columns) > 3
        for country, s in index.iterrows():
            x, y = smooth(s.index, s)[0] if yearly else (s.index, s)
            fig.add_trace(go.Scatter(x=x, y=y, mode="lines", showlegend=False, line=dict(color="rgba(130,130,130,0.45)", width=1.2), customdata=s,
                                     hovertemplate=f"{country} %{{x}}: %{{customdata:.0f}}<extra></extra>"), row, col)
        m, hover, first = index.mean(), "Average %{x}: %{y:.0f}<extra></extra>", row == col == 1
        if yearly:
            traces = trend_traces(m.index, m, name="Average", color="black", showlegend=first, width=3, hovertemplate=hover)
        else:
            traces = [go.Scatter(x=m.index, y=m, name="Average", legendgroup="Average", mode="lines+markers", showlegend=first,
                                 marker=dict(size=7), line=dict(color="black", width=3), hovertemplate=hover)]
        for t in traces:
            fig.add_trace(t, row, col)
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="Each country", line=dict(color="rgba(130,130,130,0.8)", width=1.2)), 1, 1)
    fig.add_hline(y=100, line=dict(color="#888888", width=1, dash="dot"))
    style(fig, "Europe: share meeting people in person, 2010 = 100", 130)
    fig.update_annotations(font_size=12)
    fig.update_yaxes(range=[0, 200], dtick=50, ticksuffix="")
    fig.update_xaxes(range=[2001, 2029], tick0=2010, dtick=10)
    fig.update_layout(height=640, legend_y=-0.1, hovermode="closest")
    for (row, title), index in data.items():
        m = index.mean()
        fig.add_annotation(x=m.index[-1] + 0.6, y=m.iloc[-1], text=f"<b>{m.iloc[-1]:.0f}</b>", showarrow=False, xanchor="left",
                           font=dict(size=13, color="black"), row=row, col=columns.index(title) + 1)
    return fig


def pooled(d):
    """Average of each country's rounds in each period."""
    parts = [d[d["round"].between(*r)].groupby(["measure", "country", "age"]).value.mean().rename(p) for p, r in POOLED.items()]
    return pd.concat(parts, axis=1).round(1).reset_index()


def england_chart(d):
    fig = go.Figure()
    for k, age in enumerate(["All adults", *CLS_AGES]):
        x = d[d.age == age].sort_values("period")
        color, name = ALL_AGES_COLOR if age == "All adults" else age_color(age), age.replace("-", "–")
        fig.add_trace(go.Scatter(
            x=x.period.str[:4].astype(int) + 0.05 * (k - 1.5), y=x.value, name=name, mode="lines+markers", customdata=x.period,
            line=dict(color=color, width=2.2, dash="dot" if age == "All adults" else None), marker=dict(size=7),
            error_y=dict(type="data", symmetric=False, array=x.upper.astype(float) - x.value, arrayminus=x.value - x.lower.astype(float),
                         color=color, thickness=1, width=0),
            hovertemplate=f"{name}, %{{customdata}}: %{{y:.0f}}%<extra></extra>"))
    years = sorted(d.period.unique())
    fig.update_xaxes(tickvals=[int(y[:4]) for y in years], ticktext=years)
    style(fig, "Meeting family or friends in person at least once a week, England", 100)
    fig.update_layout(legend_y=1.02)
    return fig


if __name__ == "__main__":
    out = outputs_dir("time_use")
    a, b = ess(), community_life()
    b["value"] = b.value.astype(float)
    table = pd.concat([a, b])[["survey", "country", "measure", "age", "period", "value", "lower", "upper"]]
    table.round(1).to_csv(out / "meeting_people.csv", index=False)
    pooled(a).to_csv(out / "meeting_people_europe.csv", index=False)
    for measure, name in zip(FREQUENCIES, ("weekly", "several")):
        fig = countries_chart(a, measure)
        write_html(fig, out / f"meeting_{name}_europe.html", height=f"{fig.layout.height}px")
        countries_arrows(a, measure, out / f"meeting_{name}_europe_arrows.html")
    data = indices()
    averages = pd.concat([v.mean().rename(f"{'younger' if k[0] == 1 else 'older'}: {k[1].replace('<br>', ' ')}") for k, v in data.items()], axis=1)
    averages.sort_index().round(1).to_csv(out / "europe_meeting_index_2010.csv", index_label="year")
    for k, v in data.items():
        print(k, len(v), "countries, highest", round(v.max().max()), "fell since base:", (v.iloc[:, -1] < 100).sum())
    print("countries in every round:", ", ".join(data[1, "Every day (European<br>Social Survey)"].index))
    write_html(index_chart(data), out / "europe_meeting_index_2010.html")
    write_html(ess_chart(a[a.country == "United Kingdom"]), out / "meeting_weekly_uk.html")
    write_html(england_chart(b), out / "meeting_weekly_england.html")
