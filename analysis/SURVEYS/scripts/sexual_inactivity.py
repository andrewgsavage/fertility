"""Charts for docs/factors/sexual-inactivity.md, the fall in sexual activity since 2010, and
docs/research/sexual-inactivity-and-births.md, which sets it against births.

Reads the extracts in research/data/survey_*.csv (tracked in git) and writes analysis/SURVEYS/outputs/*.html. Series run
from about 2000 so that the years before 2010 show as a baseline. Bands starting at 30 or above are left out.
Birth rates: data_dir("HFD")/HFD.zip (asfrRR.txt), and data_dir("eurostat")/demo_frate.csv for Germany.

Run from the repo root: pixi run python analysis/SURVEYS/scripts/sexual_inactivity.py
"""

import sys
import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plot_colors import PERIOD_COLORSCALE, period_axis, sample_color, sex_color
from common.plotting import write_html

DATA = REPO / "research" / "data"
OUT = outputs_dir("SURVEYS")
COLORS = {s: sex_color(s) for s in ("Women", "Men")}
GREY = "#7f7f7f"
XRANGE, TICKS = [1990, 2027], [1990, 2000, 2010, 2020]  # every chart over survey years
SEX = {"women": "Women", "female": "Women", "men": "Men", "male": "Men"}


def read(name):
    d = pd.read_csv(DATA / f"survey_{name}.csv", dtype={"year": str})
    return d.assign(Sex=d.sex.map(SEX))


def midpoint(years):
    """'2010-12' -> 2011, '1990-91' -> 1990.5, '2022' -> 2022."""
    lo, _, hi = years.partition("-")
    hi = lo[:4 - len(hi)] + hi if hi else lo
    return (int(lo) + int(hi)) / 2


def age(d):
    return d.age_low.astype(int).astype(str) + "–" + d.age_high.astype(int).astype(str)


def finish(fig, title, legend_y=1.08):
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01, y=0.98, yanchor="top"), hovermode="closest",
                      margin=dict(t=105, r=20, l=45, b=45),
                      legend=dict(orientation="h", x=0, y=legend_y, xanchor="left", yanchor="bottom"))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_annotations(font_size=13)
    return fig


def panels(n, cols, titles):
    rows = -(-n // cols)
    return make_subplots(rows=rows, cols=cols, shared_xaxes="all", shared_yaxes="all", subplot_titles=titles,
                         horizontal_spacing=0.03, vertical_spacing=0.14 if rows < 3 else 0.105)


def over_time(specs, cols, title, out, legend_y, unit="%", fmt=".0f"):
    """One panel per (title, data, broken): x over years, a line per sex. `broken` is the year from which a
    changed survey isn't comparable: the line to it is dotted and its marker open."""
    fig = panels(len(specs), cols, [s[0] for s in specs])
    shown = set()
    for i, (_, d, broken) in enumerate(specs):
        for s in ("Women", "Men", "Both"):
            g = d[d.Sex == s].sort_values("x")
            if g.empty:
                continue
            label = "Women and men together" if s == "Both" else s
            segments = [(g[g.x < broken] if broken else g, "solid", "circle")]
            if broken:
                segments.append((g.tail(2), "dot", ["circle", "circle-open"]))
            for seg, dash, symbol in segments:
                fig.add_trace(go.Scatter(x=seg.x, y=seg.value, name=label, legendgroup=s, showlegend=s not in shown,
                                         mode="lines+markers", customdata=seg.year,
                                         line=dict(color=COLORS.get(s, GREY), width=2, dash=dash), marker=dict(size=8, symbol=symbol),
                                         hovertemplate=label + " %{customdata}: %{y:" + fmt + "}" + unit + "<extra></extra>"),
                              row=i // cols + 1, col=i % cols + 1)
                shown.add(s)
    if any(s[2] for s in specs):
        fig.add_trace(go.Scatter(x=[None], y=[None], name="Changed survey, not comparable", mode="lines+markers",
                                 line=dict(color=GREY, width=2, dash="dot"), marker=dict(size=8, symbol="circle-open")))
    finish(fig, title, legend_y)
    fig.update_layout(title=dict(y=1, pad_t=10), margin_t=125)  # title pinned to the top edge, clear of the legend
    fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    fig.update_xaxes(range=XRANGE, tickvals=TICKS, showticklabels=True)
    fig.update_yaxes(ticksuffix=unit)
    # linked axes autoscale to the last panel only
    fig.update_yaxes(range=[0, 1.08 * max(s[1].value.max() for s in specs)])
    write_html(fig, OUT / out)
    return {t: d.pivot_table(index="x", columns="Sex", values="value") for t, d, _ in specs}


def never_series():
    """Never-had-sex series by sex over survey years: {panel: data} for school-age and for older panels."""
    b = read("natsal_never_had_sex")
    b = b[(b.measure == "never_had_sex") & (b.age_low == 16) & (b.age_high == 24) & (b.year != "1990-91")]
    g = read("juse_ever_intercourse")
    g = g[(g.sex == "both") & (g.age_low == g.age_high) & g.age_low.between(17, 20) & g.year.isin(["2019", "2025"])]
    g = (100 - g.groupby("year").value.mean()).reset_index().assign(Sex="Both")
    t = read("juse_ever_intercourse_trend")
    t = t[t.age_low.between(15, 17) & (t.age_low == t.age_high) & (t.year >= "2001")]
    t = (100 - t.groupby(["Sex", "year"]).value.mean()).reset_index()
    u = read("nsfg_never_had_sex")
    u = u[(u.age_low == 20) & (u.age_high == 24)]
    y = read("yrbss_sexual_activity")
    y = y[(y.measure == "never had sexual intercourse") & y.age_low.isna() & y.age_high.isna() & y.Sex.notna() & (y.year >= "2001")]
    j = read("jnfs_sex_experience")
    j = j[(j.measure == "never_sex") & j.year.between("2002", "2021") & (j.age_low == 20) & (j.age_high == 24)]
    s = read("ungkab_ever_sex")
    s = s[s.Sex.notna()].assign(value=lambda z: 100 - z.value)
    n = read("ungdata_ever_sex")
    n = n[n.denominator.str.contains("all years") & n.locator.str.contains("2025")].assign(value=lambda z: 100 - z.value)
    f = read("kouluterveyskysely_ever_sex").assign(value=lambda z: 100 - z.value)
    d = read("so25_reports")
    d = d[(d.measure == "ever_vaginal_intercourse") & (d.age_low == 13) & (d.age_high == 17)].assign(value=lambda z: 100 - z.value)
    o = pd.concat([read("so25_reports"), read("so25_ever_intercourse_statline")])
    o = o[(o.measure == "ever_vaginal_intercourse") & (o.age_low == 21) & (o.age_high == 24) & (o.sex == "both")]
    o = o.drop_duplicates("year").assign(value=lambda z: 100 - z.value, Sex="Both")
    z = read("youth2000_ever_sex")
    z = z[(z.measure == "ever_sex") & (z.age_low == 13) & (z.age_high == 18) & z.Sex.notna()].assign(value=lambda q: 100 - q.value)
    school = {"US, grades 9–12<br>(about 14–18)": y, "Germany, 15–17": t, "Netherlands, 13–17": d, "New Zealand, secondary<br>(about 13–18)": z}
    school |= {f"Finland, {name}": f[f.denominator.str.contains(key)] for name, key in
               (("general upper sec.<br>(about 16–18)", "general upper"), ("vocational<br>(about 16–18+)", "vocational"),
                ("grades 8–9<br>(about 14–16)", "grades 8 and 9"))}
    school |= {"Norway, upper sec.<br>(about 16–19)": n}
    older = {"Britain, 16–24": b, "Netherlands, 21–24": o, "Germany, 17–20": g,
             "Sweden, 16–29": s, "US, 20–24": u, "Japan, never-married, 20–24": j}
    return [{k: v.assign(x=v.year.map(midpoint)) for k, v in q.items()} for q in (school, older)]


def never_over_time():
    """One panel per survey and age group, youngest first. Germany at
    17-20 is in the by-age chart."""
    school, older = never_series()
    skip = "Germany, 17"
    specs = [(k, v, 2022 if k.startswith("US, 20") else None) for k, v in (school | older).items() if not k.startswith(skip)]
    return over_time(specs, 4, "Never had sex", "never_sex.html", 1.06)


NSFG_NONE = "no opposite-sex partner in past 12 months (incl. never had sex)"


def past_year():
    u = read("nsfg_no_sex_past_year")
    u = u[u.measure == NSFG_NONE]
    n0, n1 = read("natsal_partners_past_year"), read("natsal4_lancet_by_age")
    n = pd.concat([n0[((n0.sex == "women") & (n0.measure == "male_partners_past_year_0")) | ((n0.sex == "men") & (n0.measure == "female_partners_past_year_0"))],
                   n1[n1.measure == "partners_past_year_0"]])
    d = read("cbs_leefstijl_sex_past_year")
    d = d[d.sex == "both"].assign(value=lambda z: 100 - z.value, Sex="Both")
    c = read("csf_bajos2026_by_age")
    c = c[c.measure == "had_sex_past_12_months"].assign(value=lambda z: 100 - z.value)
    specs = []
    for name, q, lo, hi, broken in (("US", u, 20, 24, 2022), ("Britain", n, 16, 24, None), ("Netherlands", d, 16, 24, None), ("France", c, 18, 29, None),
                                    ("US", u, 25, 29, 2022), ("Britain", n, 25, 34, None), ("Netherlands", d, 25, 34, None)):
        r = q[(q.age_low == lo) & (q.age_high == hi)]
        specs.append((f"{name}, {lo}–{hi}", r.assign(x=r.year.map(midpoint)), broken))
    return over_time(specs, 4, "No sex or no partner in the past year", "no_sex_past_year.html", 1.1)


def frequency():
    d = read("finsex_frequency")
    d = d[(d.measure == "intercourse at least twice a week") & (d.age_high <= 34) & (d.year >= "1992")]
    d = d.assign(x=d.year.astype(int), band=age(d))
    specs = [(f"Finland, {b}", d[d.band == b], None) for b in sorted(d.band.unique())]
    out = over_time(specs, 2, "Intercourse at least twice a week", "frequency_over_time.html", 1.12)
    c = read("csf_bajos2026_by_age")
    c = c[(c.measure == "mean_times_sex_past_4_weeks") & (c.age_high == 29)]
    c = c.assign(x=c.year.astype(int), band=age(c))
    specs = [(f"France, partnered, {b}", c[c.band == b], None) for b in ("18–29",)]
    return out | over_time(specs, 1, "Times had sex in the past four weeks", "frequency_france.html", 1.12, "", ".1f")


# Share sexually active against births at the same ages: label, birth-rate code, ages, birth years
COMPARE = [
    ("US, 14–18, sex in past 3 months", "USA", (14, 18), (2011, 2023)),
    ("US, 20–24, partner in past year", "USA", (20, 24), (2008, 2018)),
    ("US, 25–29, partner in past year", "USA", (25, 29), (2008, 2018)),
    ("Britain, 16–24, ever had sex", "GBR_NP", (16, 24), (2011, 2022)),
    ("Netherlands, 21–24, ever had sex", "NLD", (21, 24), (2012, 2023)),
    ("Germany, 17–20, ever had sex", "DE", (17, 20), (2019, 2024)),
    ("Sweden, 16–29, ever had sex", "SWE", (16, 29), (2015, 2023)),
    ("Finland, 16–18, ever had sex", "FIN", (16, 18), (2010, 2024)),
    ("France, 18–29, sex in past year", "FRATNP", (18, 29), (2006, 2023)),
]


def rates():
    h = pd.read_csv(zipfile.ZipFile(data_dir("HFD") / "HFD.zip").open("asfrRR.txt"), sep=r"\s+", skiprows=2)
    h = pd.DataFrame(dict(code=h.Code, year=h.Year, age=h.Age.str.strip("+-").astype(int), v=pd.to_numeric(h.ASFR, errors="coerce")))
    e = pd.read_csv(data_dir("eurostat") / "demo_frate.csv", usecols=["age", "geo", "TIME_PERIOD", "OBS_VALUE"])
    e = e[(e.geo == "DE") & e.age.str.fullmatch(r"Y\d\d")]
    e = pd.DataFrame(dict(code="DE", year=e.TIME_PERIOD, age=e.age.str[1:].astype(int), v=e.OBS_VALUE))
    return pd.concat([h, e]).dropna().set_index(["code", "year", "age"]).v


def births():
    """Women's share sexually active against births at the same ages. `carried` is the fall in the share active as a
    share of the fall in births: an upper limit on what less sex explains."""
    school, older = never_series()
    r = rates()

    def at(d, years, sex="Women"):
        d = d[d.Sex == sex].set_index("x").value
        return [100 - d[y] for y in years]

    y = read("yrbss_sexual_activity")
    y = y[(y.measure == "sexual intercourse in past 3 months") & y.age_low.isna() & y.age_high.isna() & (y.sex == "female")].set_index("year").value
    u = read("nsfg_no_sex_past_year")
    u = u[u.measure == NSFG_NONE].assign(x=lambda z: z.year.map(midpoint))
    c = read("csf_bajos2026_by_age")
    c = c[(c.measure == "had_sex_past_12_months") & (c.age_low == 18) & (c.age_high == 29) & (c.Sex == "Women")].set_index("year").value
    fin = np.mean([at(v, (2010, 2025)) for k, v in school.items() if "general" in k or "vocational" in k], axis=0)
    active = [(y["2011"], y["2023"]),
              at(u[(u.age_low == 20) & (u.age_high == 24)], (2008, 2018)), at(u[(u.age_low == 25) & (u.age_high == 29)], (2008, 2018)),
              at(older["Britain, 16–24"], (2011, 2023)), at(older["Netherlands, 21–24"], (2012, 2023), "Both"),
              at(older["Germany, 17–20"], (2019, 2025), "Both"), at(older["Sweden, 16–29"], (2015, 2023)), fin, (c["2006"], c["2023"])]
    rows = []
    for (label, code, (lo, hi), by), (a0, a1) in zip(COMPARE, active):
        f0, f1 = (1000 * np.mean([r[code, yr, a] for a in range(lo, hi + 1)]) for yr in by)
        rows.append(dict(label=label, a0=a0, a1=a1, by=by, f0=f0, f1=f1, active=100 * (a1 / a0 - 1), births=100 * (f1 / f0 - 1),
                         carried=100 * (a1 / a0 - 1) / (f1 / f0 - 1)))
    t = pd.DataFrame(rows)
    fig = go.Figure()
    for name, col, color in (("Share sexually active", "active", "#d62728"), ("Births at those ages", "births", GREY)):
        fig.add_trace(go.Bar(y=t.label, x=t[col], name=name, orientation="h", marker=dict(color=color, cornerradius=4),
                             hovertemplate="%{y}<br>" + name + ": %{x:.0f}%<extra></extra>"))
    finish(fig, "Change in sexual activity and in births at the same ages", 1.02)
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08)
    fig.update_yaxes(ticksuffix="", autorange="reversed", automargin=True, side="right", ticks="outside", ticklen=6, tickcolor="rgba(0,0,0,0)")
    fig.update_xaxes(ticksuffix="%", range=[-72, 0])
    write_html(fig, OUT / "sex_vs_births.html")
    print(t.round(1).to_string())
    bands = [(12, 19), (20, 24), (25, 29), (30, 34), (35, 55)]
    for code in ("USA", "GBR_NP", "NLD", "SWE", "FIN", "NOR", "FRATNP", "JPN", "DE"):
        q = r[code].unstack().dropna(thresh=20)
        a, b = q.loc[2010], q.loc[q.index.max()]
        part = [a.loc[lo:hi].sum() - b.loc[lo:hi].sum() for lo, hi in bands]
        print(code, q.index.max(), f"TFR {a.sum():.2f} -> {b.sum():.2f}", [f"{x:+.2f} ({100 * x / sum(part):.0f}%)" for x in part])
    return t


def speeds():
    school, older = never_series()
    for k, v in (school | older).items():
        for sex in ("Women", "Men", "Both"):
            g = v[v.Sex == sex].set_index("x").value.sort_index()
            if len(g) > 1:
                print(k.replace("<br>", " "), sex, " ".join(f"{a}:{g[a]:.1f}" for a in g.index),
                      "| steps", " ".join(f"{(g[b] - g[a]) / (b - a):+.1f}" for a, b in zip(g.index, g.index[1:])))


def never_by_age():
    """Germany: share not having started, over age, a line per survey year."""
    g = read("juse_ever_intercourse")
    g = g[(g.sex == "both") & (g.age_low == g.age_high) & g.year.isin(["2019", "2025"])]
    by_age([("", g.assign(value=100 - g.value, age=g.age_low))], "Never had sex by age, Germany, sexes together", "never_sex_by_age.html", [13, 26])


def by_age(specs, title, out, xrange):
    """One panel per (title, data): x over age, a line per survey year."""
    fig = panels(len(specs), len(specs), [s[0] for s in specs])
    years = sorted({y for _, d in specs for y in d.year})
    axis, shown = period_axis(int(years[0]), int(years[-1])), set()
    for y in years:
        for col, (_, d) in enumerate(specs, 1):
            q = d[d.year == y].sort_values("age")
            if q.empty:
                continue
            banded = (q.age != q.age.round()).any()
            where = ", %{customdata[0]:.0f}–%{customdata[1]:.0f}" if banded else ", age %{x:.0f}"
            fig.add_trace(go.Scatter(x=q.age, y=q.value, name=y, legendgroup=y, showlegend=y not in shown, mode="lines+markers",
                                     marker=dict(size=6), line=dict(width=2, color=sample_color(PERIOD_COLORSCALE, int(y), axis)),
                                     customdata=q[["age_low", "age_high"]], hovertemplate=y + where + ": %{y:.0f}%<extra></extra>"),
                          row=1, col=col)
            shown.add(y)
    finish(fig, title, 1.1)
    fig.update_xaxes(range=xrange, dtick=5, tick0=15, title_text="Age")
    fig.update_yaxes(range=[0, 102], dtick=25)
    write_html(fig, OUT / out)


def hbsc():
    d = read("hbsc_ever_had_sex")
    d = d[d.year.isin(["2014", "2022"]) & d.Sex.notna() & ~d.country.str.contains("average")]
    w = d.pivot_table(index="country", columns=["Sex", "year"], values="value").dropna()
    w = w.loc[w["Women"]["2022"].sort_values().index]
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Girls", "Boys"])
    axis = period_axis(2014, 2022)
    for col, s in enumerate(["Women", "Men"], 1):
        xs, ys = [], []
        for c in w.index:
            xs += [w.loc[c, (s, "2014")], w.loc[c, (s, "2022")], None]
            ys += [c, c, None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#cccccc", width=2), showlegend=False,
                                 hoverinfo="skip"), row=1, col=col)
        for y in ("2014", "2022"):
            color = sample_color(PERIOD_COLORSCALE, int(y), axis)
            fig.add_trace(go.Scatter(x=w[(s, y)], y=w.index, mode="markers", name=y, legendgroup=y, showlegend=col == 1,
                                     marker=dict(size=9, color=color, line=dict(width=1, color="#555")),
                                     hovertemplate="%{y} " + y + ": %{x:.0f}%<extra></extra>"), row=1, col=col)
    finish(fig, "15-year-olds who have had sex (HBSC)", 1.03)
    fig.update_yaxes(ticksuffix="", automargin=True, dtick=1, tickfont=dict(size=10))
    fig.update_xaxes(ticksuffix="%", rangemode="tozero")
    write_html(fig, OUT / "ever_sex_15_hbsc.html")
    return w


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for tables in (never_over_time(), past_year(), frequency()):
        for panel, table in tables.items():
            print(panel, table.round(1).to_string(), "", sep="\n")
    never_by_age()
    births()
    speeds()
    w = hbsc()
    print(len(w), w.mean().round(1).to_dict())
    for s in ("Women", "Men"):
        c = w[s]["2022"] - w[s]["2014"]
        print(s, "fell", int((c < 0).sum()), "rose", int((c > 0).sum()), "same", int((c == 0).sum()))
    print(w.astype(int).to_string())
