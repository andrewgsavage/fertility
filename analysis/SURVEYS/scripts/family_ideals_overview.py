"""Four overview charts of what young adults want, by country, for docs/background/family-ideals.md.

1. Average number of children wanted by young adults, against births per woman (UN WPP 2024 TFR, estimates to 2023).
2. Share of childless women who want or intend no children, by five-year age, a panel per country. Austria's published share
   of all women is divided by the share who are childless (HFD exposRRpa.txt). A second chart has those whose ideal is none.
3. Average wanted by those who want any, against children per mother at ages 40-44 (HFD women by parity, exposRRpa.txt, four or
   more counting as four; living children in the survey microdata for Peru and Bolivia), for countries with both.
Survey values come from research/data/survey_*.csv (each written by its own script), the US average from the General Social
Survey (data_dir("GSS")) and Finland's from the Family Barometer table on docs/detail/ideal-family-size-over-35.md.
Where a survey gives several age bands, the average is the unweighted mean of the bands.

Outputs: analysis/SURVEYS/outputs/family_ideals_number_vs_births.html, family_ideals_want_none.html,
family_ideals_ideal_none.html, family_ideals_per_mother.html and family_ideals_overview.csv; prints the docs tables.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import age_to_int, read_hfd
from common.paths import REPO, data_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html, y_limits_switch

WANTED, BIRTHS = "#eb6834", "#2a78d6"
FINLAND = {2001: 2.28, 2006: 2.39, 2007: 2.45, 2011: 2.27, 2015: 1.99, 2018: 1.75, 2021: 2.05, 2022: 2.0}
ISO = {"Australia": "AUS", "Austria": "AUT", "Bolivia": "BOL", "Chile": "CHL", "Finland": "FIN", "France": "FRA",
       "Japan": "JPN", "Mexico": "MEX", "Peru": "PER", "Russia": "RUS", "Spain": "ESP", "United States": "USA"}
# country: file, measure, denominator, age bands (lowest ages) averaged, group
NUMBER = {
    "Australia": ("hilda_desired_children", "mean desired number of children", "all", [18, 25, 30], "Women 18–34"),
    "Austria": ("census_wanting_children", "children born plus wanted", "all", [20, 25, 30], "Women 20–34"),
    "Bolivia": ("bolivia_chile_wanted_children", "ideal number of children", "all", [20, 25, 30], "Women 20–34"),
    "Chile": ("bolivia_chile_wanted_children", "number wanted", "all", [18, 25], "Adults 18–34"),
    "Japan": ("jnfs_desired_children", "mean desired number of children", "never married", [18], "Unmarried women 18–34"),
    "Peru": ("peru_ideal_children", "ideal number of children", "all", [20, 25, 30], "Women 20–34"),
    "Russia": ("russia_desired_children", "desired number of children", "all", [18, 25, 30], "Women 18–34"),
    "Spain": ("esp_ita_wanting_children", "desired number of children", "all", [18, 25, 30], "Women 18–34"),
}
NO_CHILD = "no living children, not pregnant"
# country: file, measure, denominator, age bands (lowest ages), what the survey asks. Childless women only.
# In the order of the panels, three to a row, so that rows don't mix wanting and intending.
NO_BIRTH = "women with no live birth, not pregnant"
WANT_NONE = {
    "Mexico": ("enadid_ideal_none", "wants no children", NO_BIRTH, [20, 25, 30], "Want none"),
    "Peru": ("peru_ideal_children", "wants no children", NO_CHILD, [20, 25, 30], "Want none"),
    "Bolivia": ("bolivia_ideal_none", "wants no children", "childless", [20, 25, 30], "Want none"),
    "Ecuador": ("ecuador_want_none", "wants no (more) children", NO_CHILD, [20, 25, 30], "Want none"),
    "Austria": ("census_wanting_children", "childless and wants none", "all", [20, 25, 30], "Want none"),
    "Spain": ("esp_ita_wanting_children", "wants no children and doesn't intend any", "childless women", [18, 25, 30], "Want and intend none"),
    "United States": ("nsfg_intend_none", "does not intend to have any (more) children", "childless", [20, 25, 30], "Intend none"),
    "Canada": ("canada_intend_none", "does not intend to have a child", "childless women", [20, 25, 30], "Intend none"),
}
IDEAL_NONE = {
    "Mexico": ("enadid_ideal_none", "ideal number of children is zero", "women with no children", [20, 25, 30], "Ideal is none"),
    "Peru": ("peru_ideal_children", "ideal is no children", NO_CHILD, [20, 25, 30], "Ideal is none"),
    "Bolivia": ("bolivia_ideal_none", "ideal is no children", "childless", [20, 25, 30], "Ideal is none"),
}
CODES = {**ISO, "Ecuador": "ECU", "Canada": "CAN"}


def read(country, spec):
    f, measure, base, ages = spec[:4]
    t = pd.read_csv(REPO / "research" / "data" / f"survey_{f}.csv")
    sex = "both" if country == "Chile" else "female"
    t = t[(t.country == CODES[country]) & (t.sex == sex) & (t.measure == measure) & (t.denominator == base)
          & t.age_low.isin(ages)].copy()
    ends = t.year.astype(str).str.split("-", expand=True).astype(float)
    t["round"], t["year"] = t.year.astype(str), ends.mean(axis=1)
    if country == "Peru":
        t = t[t["round"] != "2020"]  # half of women have no answer
    if "se" not in t:
        t["se"] = float("nan")
    assert set(t.age_low) == set(ages), (country, set(t.age_low))
    return t


def us_ideal(any_only=False):
    d = pd.read_stata(data_dir("GSS") / "GSS_stata" / "gss7224_r3a.dta", convert_categoricals=False,
                      columns=["year", "age", "sex", "chldidel", "wtssps"])
    d = d[d.chldidel.between(0, 7) & d.wtssps.notna() & d.age.between(18, 34) & (d.sex == 2) & (d.year >= 2000) & (d.chldidel >= any_only)]
    d["w"] = pd.cut(d.year, [1999, 2004, 2008, 2012, 2016, 2020, 2024], labels=False)
    out = {}
    for _, g in d.groupby("w"):
        out[(g.year * g.wtssps).sum() / g.wtssps.sum()] = (g.chldidel * g.wtssps).sum() / g.wtssps.sum()
        print("GSS", g.year.min(), g.year.max(), len(g), round(list(out.values())[-1], 2))
    return pd.Series(out)


def grid(names, groups, nrows=4):
    fig = make_subplots(nrows, 3, shared_yaxes=True, shared_xaxes=True, horizontal_spacing=0.03, vertical_spacing=0.28 / nrows,
                        subplot_titles=[f"{n}<br><sup>{groups[n]}</sup>" for n in names])
    fig.update_xaxes(range=[1999, 2026.5], tickvals=[2000, 2010, 2020], showticklabels=True)
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(t=100, b=80, l=50, r=20),
                      legend=dict(orientation="h", x=0, y=-0.2 / nrows, yanchor="top"))
    return fig


def number_chart(rows):
    tfr = pd.read_csv(data_dir("UN") / "WPP2024_Demographic_Indicators_Medium.csv.gz",
                      usecols=["ISO3_code", "Time", "TFR"], low_memory=False)
    tfr = tfr[tfr.Time.between(2000, 2023)].pivot_table(index="Time", columns="ISO3_code", values="TFR")
    series = {c: read(c, s).groupby("year").value.mean() for c, s in NUMBER.items()}
    f = pd.read_csv(REPO / "research" / "data" / "survey_france_intended_children.csv")
    print("France rows:", sorted(set(f.measure)))
    series |= {"Finland": pd.Series(FINLAND), "France": pd.Series({2005: 2.5, 2024: 1.9}), "United States": us_ideal()}
    groups = {**{c: s[4] for c, s in NUMBER.items()}, "Finland": "Adults 20–45", "France": "Women under 30",
              "United States": "Women 18–34"}
    names = sorted(series)
    fig = grid(names + [""] * (12 - len(names)), {**groups, "": ""})
    print("| Country | Group | First year | Latest year | Wanted, first | Wanted, latest | Births per woman, first | "
          "Births per woman, latest |\n|---|---|--:|--:|--:|--:|--:|--:|")
    for i, c in enumerate(names):
        r, k = i // 3 + 1, i % 3 + 1
        s, b = series[c], tfr[ISO[c]]
        fig.add_trace(go.Scatter(x=b.index, y=b, name="Births per woman", legendgroup="b", showlegend=i == 0, mode="lines",
                                 line=dict(color=BIRTHS, width=2.5),
                                 hovertemplate=c + ", %{x}: %{y:.2f} births<extra></extra>"), r, k)
        s = s[s.index >= 2000]
        fig.add_trace(go.Scatter(x=s.index, y=s, name="Children wanted", legendgroup="w", showlegend=i == 0,
                                 mode="lines+markers", line=dict(color=WANTED, width=2.5), marker=dict(size=7),
                                 hovertemplate=c + ", %{x:.0f}: %{y:.2f} wanted<extra></extra>"), r, k)
        # start: the survey closest to 2010, the later one if tied
        a = min(s.index, key=lambda y: (abs(y - 2010), -y))
        z = s.index[-1]
        ya, yz = (min(int(round(y)), 2023) for y in (a, z))
        print(f"| {c} | {groups[c]} | {a:.0f} | {z:.0f} | {s[a]:.2f} | {s[z]:.2f} | {b[ya]:.2f} | {b[yz]:.2f} |")
        rows += [dict(chart="number", country=c, group=groups[c], year=round(y, 1), value=round(v, 3)) for y, v in s.items()]
    fig.update_yaxes(range=[0.9, 4.3], dtick=1, tick0=1)
    fig.update_layout(title="Number of children wanted by young adults, and births per woman")
    write_html(fig, outputs_dir("SURVEYS") / "family_ideals_number_vs_births.html")


def per_mother():
    """Children per mother at 40-44: {country: series by year}."""
    kids = ["n0", "n1", "n2", "n3", "n4"]
    e = read_hfd("exposRRpa.txt", ["code", "year", "age", *kids])
    e = e[age_to_int(e.age).between(40, 44) & (e.year >= 2000)].groupby(["code", "year"])[kids].sum()
    m = sum(k * e[f"n{k}"] for k in range(1, 5)) / e[kids[1:]].sum(axis=1)
    out = {c: m[ISO[c]] for c in ("Austria", "Japan", "Spain", "United States")}
    src = data_dir("SURVEYS") / "census-wanting-children"
    pe = pd.read_csv(src / "more" / "pe_micro" / "peru_ideal_extract.csv.gz").rename(
        columns={"V005": "w", "V012": "age", "V613": "ideal", "V219": "kids"})
    pe = pe[pe.year != 2020].assign(ideal=lambda q: q.ideal.where(q.ideal < 90))
    bo = pd.read_csv(src / "bolivia" / "extract.csv.gz").rename(columns={"ponderadorm": "w", "living": "kids"})
    wanted = {}
    for c, d in (("Peru", pe), ("Bolivia", bo)):
        q = d[d.age.between(40, 44) & (d.kids > 0)]
        out[c] = (q.kids * q.w).groupby(q.year).sum() / q.w.groupby(q.year).sum()
        q = d[d.age.between(20, 34) & (d.ideal > 0)]
        q = q.assign(band=q.age // 5, k=q.ideal * q.w).groupby(["year", "band"])[["k", "w"]].sum()
        wanted[c] = (q.k / q.w).groupby("year").mean()
    # Published averages that count none as zero: divide by the share wanting any, band by band
    for c, number, none in (
        ("Austria", NUMBER["Austria"], WANT_NONE["Austria"][:3]), ("Spain", NUMBER["Spain"], ("esp_ita_wanting_children", "childless and wants none", "all")),
        ("Japan", ("jnfs_desired_children", "mean desired number of children", "never married, intends to marry", [18]),
         ("jnfs_desired_children", "wants no children", "never married, intends to marry"))):
        a, b = (read(c, (*x[:3], number[3])).set_index(["year", "age_low"]).value for x in (number, none))
        b = b.reindex(a.index)
        assert b.notna().all(), c
        wanted[c] = (a / (1 - b / 100)).groupby("year").mean()
    wanted["United States"] = us_ideal(True)
    return out, wanted


def mother_chart(rows):
    births, wanted = per_mother()
    names = sorted(births)
    groups = {c: NUMBER[c][4] if c in NUMBER else "Women 18–34" for c in names} | {"Japan": "Women 18–34 expecting to marry"}
    fig = grid(names, {c: "Wanted: " + g[0].lower() + g[1:] for c, g in groups.items()}, 2)
    print("| Country | Group | First year | Latest year | Wanted, first | Wanted, latest | Children per mother, first | "
          "Children per mother, latest |\n|---|---|--:|--:|--:|--:|--:|--:|")
    for i, c in enumerate(names):
        b, s = births[c], wanted[c]
        s = s[s.index >= 2000]
        for v, name, color, unit in ((b, "Had: children per mother, mothers aged 40–44", BIRTHS, "per mother"),
                                     (s, "Wanted: by young women who want children (ages above each chart)", WANTED, "wanted")):
            fig.add_trace(go.Scatter(x=v.index, y=v, name=name, legendgroup=name, showlegend=i == 0,
                                     mode="lines+markers" if color == WANTED or len(v) < 5 else "lines",
                                     line=dict(color=color, width=2.5), marker=dict(size=7),
                                     hovertemplate=c + ", %{x:.0f}: %{y:.2f} " + unit + "<extra></extra>"), i // 3 + 1, i % 3 + 1)
        a, z = min(s.index, key=lambda y: (abs(y - 2010), -y)), s.index[-1]
        ya, yz = (min(b.index, key=lambda y: abs(y - round(q))) for q in (a, z))
        print(f"| {c} | {groups[c]} | {a:.0f} | {z:.0f} | {s[a]:.2f} | {s[z]:.2f} | {b[ya]:.2f} ({ya}) | {b[yz]:.2f} ({yz}) |")
        rows += [dict(chart=k, country=c, group=groups[c], year=round(y, 1), value=round(x, 3))
                 for k, v in (("wanted by those wanting any", s), ("children per mother", b)) for y, x in v.items()]
    fig.update_yaxes(range=[1, 4], dtick=1)
    fig.update_layout(title="Children mothers have had, and children young women want",
                      legend=dict(orientation="v", font_size=13, y=-0.12), margin_b=100)
    write_html(fig, outputs_dir("SURVEYS") / "family_ideals_per_mother.html")


def austria_childless():
    """Share of women with no children in Austria, by (year, lowest age of the band)."""
    kids = ["n0", "n1", "n2", "n3", "n4"]
    e = read_hfd("exposRRpa.txt", ["code", "year", "age", *kids])
    e = e[(e.code == "AUT")].assign(low=lambda d: age_to_int(d.age) // 5 * 5).groupby(["year", "low"])[kids].sum()
    return e.n0 / e.sum(axis=1)


def none_chart(rows, spec, chart, title, name):
    names, nrows = list(spec), -(-len(spec) // 3)
    fig = make_subplots(nrows, 3, horizontal_spacing=0.07, vertical_spacing=0.11,
                        subplot_titles=[f"{c}<br><sup>{spec[c][4]}</sup>" for c in names])
    table = {}
    for i, c in enumerate(names):
        t = read(c, spec[c]).sort_values("year")
        t = t[t.year >= 1999]
        if c == "Austria":  # published as a share of all women
            share = austria_childless()
            t["value"] = [v / share[int(y), lo] for v, y, lo in zip(t.value, t.year, t.age_low)]
        for j, lo in enumerate(spec[c][3]):
            s = t[t.age_low == lo]
            band = (20 + 5 * j, 24 + 5 * j)
            label, ages = f"{band[0]}–{band[1]}", f"{lo}–{int(s.age_high.iloc[0])}"
            line = dict(color=age_color(band), width=2.5)
            parts = [s]
            if c == "United States":  # new design from 2022
                parts = [s[s.year < 2020], s[s.year > 2020]]
                gap = pd.concat([parts[0].tail(1), parts[1].head(1)])
                fig.add_trace(go.Scatter(x=gap.year, y=gap.value, legendgroup=label, showlegend=False, mode="lines",
                                         line=line | dict(dash="dot", width=1.5), hoverinfo="skip"), i // 3 + 1, i % 3 + 1)
            for k, q in enumerate(parts):
                fig.add_trace(go.Scatter(
                    x=q.year + 0.25 * (j - 1), y=q.value, name=label, legendgroup=label, showlegend=i == 0 and k == 0,
                    mode="lines+markers", line=line, marker=dict(size=4 if c == "Peru" else 6), text=q["round"],
                    # Peru has a survey nearly every year, so bars would hide its lines; the docs note gives their size
                    error_y=None if c == "Peru" or q.se.isna().all() else
                    dict(type="data", array=1.96 * q.se, width=0, thickness=1),
                    hovertemplate=f"{c}, {ages}, " + "%{text}: %{y:.1f}%<extra></extra>"), i // 3 + 1, i % 3 + 1)
            table[c, lo] = s.set_index("round").value
            rows += [dict(chart=chart, country=c, group=f"childless women, {ages}", year=y, value=round(v, 1))
                     for y, v in zip(s.year, s.value)]
    fig.update_xaxes(range=[1998, 2026.5], tickvals=[2000, 2010, 2020])
    fig.update_yaxes(ticksuffix="%", nticks=6)
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(t=110, b=40, l=50, r=20),
                      title=title,
                      legend=dict(title="Age", x=0.78, y=0.24, xanchor="left", yanchor="top") if nrows == 3 else
                      dict(title="Age", orientation="h", x=0, y=-0.15, yanchor="top"))
    y_limits_switch(fig, y=1.08 if nrows == 3 else 1.4)
    # drawn in a tab that isn't open, the text has no size and the legend and buttons collapse, so draw again once it is
    write_html(fig, outputs_dir("SURVEYS") / name,
               post_script="if (!window.innerWidth) window.addEventListener('resize', () => location.reload(), {once: true});")
    print("| Country | Survey | 20–24 | 25–29 | 30–34 |\n|---|---|--:|--:|--:|")
    for c in names:
        d = pd.DataFrame({j: table[c, lo] for j, lo in enumerate(spec[c][3])})
        for r, v in d.iterrows():
            print(f"| {c} | {r.replace('-', '–')} | " + " | ".join("–" if pd.isna(x) else f"{x:.1f}" for x in v) + " |")


def main():
    rows = []
    number_chart(rows)
    mother_chart(rows)
    none_chart(rows, WANT_NONE, "none", "Childless women who want or intend no children", "family_ideals_want_none.html")
    none_chart(rows, IDEAL_NONE, "ideal none", "Childless women whose ideal is no children", "family_ideals_ideal_none.html")
    pd.DataFrame(rows).to_csv(outputs_dir("SURVEYS") / "family_ideals_overview.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
