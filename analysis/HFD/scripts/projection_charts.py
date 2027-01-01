"""Charts and docs tables of the projections. Run projection_backtest.py, projection_forward.py and projection_since_published.py first.

Every panel chart runs in the same country order. Observed lines are solid; projected years 1-5 are dashed and years 6-10 fainter.
In the charts by cohort a projected line is fainter where the cohort had under half its final figure at the last observation.

Outputs (analysis/HFD/outputs/):
    projection_tfr.html                     TFR: the average, each model and the past-miss range
    projection_rates_by_age.html            birth rates by 5-year age group, average of the models
    projection_childless_by_cohort.html     childless by 25 to 45, by birth cohort, average of the models
    projection_childless_40.html            childless by 40: the average, each model and the past-miss range
    projection_children_by_cohort.html      children per woman by 25 to 45, by birth cohort, average of the models
    projection_backtest_error.html          average error 10 years on, by year projected from
    projection_backtest_error_bayesian.html the same with the Bayesian model, over the years and countries it can be fitted for
    projection_vs_agencies.html             the average against the UN, Eurostat and national projections
    projection_past_rounds.html             past official projections against the TFR observed
Tables for the Data tabs go to the folder given by --tables, as Markdown.

Run: pixi run python analysis/HFD/scripts/projection_charts.py [--tables FOLDER]
"""

import argparse
import json
import pathlib
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.country_names import COUNTRY_NAMES
from common.paths import REPO, outputs_dir
from common.plot_colors import AMBER, AQUA, BLUE, ORANGE, PINK, age_color
from common.plotting import write_html, y_limits_switch

OUT = outputs_dir("HFD")
AGENCIES = REPO / "research" / "projections" / "agency_tfr.csv"
NAMES = COUNTRY_NAMES | {"FRATNP": "France", "GBR_NP": "United Kingdom"}
REGIONS = {
    "Americas & East Asia": ["CAN", "USA", "JPN", "KOR", "TWN"],
    "Nordic & Baltic": ["DNK", "FIN", "ISL", "NOR", "SWE", "EST"],
    "Western Europe": ["BEL", "FRATNP", "DEUTNP", "IRL", "ITA", "NLD", "PRT", "ESP", "GBR_NP", "UK_ONS"],
    "Central Europe": ["AUT", "CHE", "HRV", "POL"],
}
ORDER = [c for codes in REGIONS.values() for c in codes]
REGION = {c: r for r, codes in REGIONS.items() for c in codes}
ISO = {"FRATNP": "FRA", "GBR_NP": "GBR", "DEUTNP": "DEU"}

OBSERVED = "#222222"
AVERAGE = BLUE
MODELS = {"freeze": ("Latest rates held", "#8c8c8c"), "trend": ("Trend, then held", ORANGE), "schmertmann": ("Bayesian", AQUA)}
SHORT = {"freeze": "Latest rates held", "trend": "Trend, then held", "schmertmann": "Bayesian", "average": "Average"}
AGE_GROUPS = [f"{a}–{a + 4}" for a in range(15, 45, 5)]
AGES = [25, 30, 35, 40, 45]
FAINT = 0.45
DASH, DOT = "5px,3px", "2px,2px"
NEAR = 5  # projected years drawn dashed; later ones are fainter

COLS = 3
ROW_HEIGHT = 190
TITLE_FONT = dict(size=13, family='"Open Sans", verdana, arial, sans-serif', color="#2a3f5f")
NARROW = 600  # px: below this the phone layout applies
# The margins hold the title, legend and switch: each wraps to more lines on a phone.
RESIZE = """
var gd = document.getElementById('{plot_id}');
var layouts = __LAYOUTS__, current = null;
function fit() {
    var want = gd.clientWidth < __NARROW__ ? 'phone' : 'wide';
    if (want !== current) { current = want; Plotly.relayout(gd, layouts[want]); }
}
fit();
window.addEventListener('resize', fit);
"""


# ---- drawing ----

def rgba(color, alpha):
    return f"rgba({', '.join(str(int(color[i:i + 2], 16)) for i in (1, 3, 5))}, {alpha})"


def grid(codes, height=ROW_HEIGHT):
    rows = -(-len(codes) // COLS)
    fig = make_subplots(rows=rows, cols=COLS, shared_xaxes=True, horizontal_spacing=0.07, vertical_spacing=34 / (height * rows),
                        subplot_titles=[f"<b>{NAMES[c]}</b>" for c in codes])
    fig.update_annotations(font=TITLE_FONT)
    return fig, [(i // COLS + 1, i % COLS + 1) for i in range(len(codes))], height * rows


def add(fig, at, x, y, name, color, *, width=2, dash=None, legend=None, hover=None, mode="lines", fill=None, **kw):
    """One line. hover: value format, or None for a line that isn't in the hover box. legend: show it there."""
    line = dict(color=color, width=width, dash=dash)
    fig.add_trace(go.Scatter(x=list(x), y=[None if pd.isna(v) else float(v) for v in y], mode=mode, name=name, legendgroup=name, showlegend=bool(legend), line=line,
                             fill=fill, **({"hovertemplate": f"{name}: %{{y:{hover}}}<extra></extra>"} if hover else {"hoverinfo": "skip"}), **kw), row=at[0], col=at[1])


def split(fig, at, x, y, strong, name, color, *, width, hover, dash=None):
    """A projected line whose first point is the last observed one, in full colour for the years at the start where `strong` holds and faint after. The
    hover box comes from one set of 1 px points on the line, without the first, so no year or model is listed twice."""
    x, y = list(x), list(y)
    n = 1 + int(np.cumprod(np.asarray(list(strong), dtype=int)).sum())
    for part, c in ((slice(0, n), color), (slice(n - 1, None), rgba(color, FAINT))):
        if len(x[part]) > 1:
            add(fig, at, x[part], y[part], name, c, width=width, dash=dash or DASH)
    add(fig, at, x[1:], y[1:], name, color, width=0, hover=hover, mode="markers", marker=dict(size=[1] * (len(x) - 1), color=color, line_width=0))


def legend_entry(fig, name, color, *, width=2, dash=None, mode="lines", **kw):
    """Legend entries are separate empty traces, so that the order and the line style are the same whatever the first panel holds."""
    fig.add_trace(go.Scatter(x=[None], y=[None], mode=mode, name=name, line=dict(color=color, width=width, dash=dash), hoverinfo="skip", **kw), row=1, col=1)


def band_entry(fig, name, color):
    legend_entry(fig, name, color, mode="markers", marker=dict(symbol="square", size=12, color=rgba(color, 0.18)))


def band(fig, at, x, lo, hi, color):
    add(fig, at, [*x, *list(x)[::-1]], [*hi, *list(lo)[::-1]], "Past-miss range", rgba(color, 0), width=0, fill="toself", fillcolor=rgba(color, 0.15))


def finish(fig, path, title, panels_height, *, codes=None, legend_rows=(1, 3), xticks=None, yformat=None, y_title=None, switch=True, shared=True, x_range=None, x_title=None):
    """Axes, legend, title and the y limits switch, for a desktop and a phone width. legend_rows: lines the legend takes at each."""
    fig.update_xaxes(range=x_range, tickvals=xticks, fixedrange=True, gridcolor="#eef1f6", title_standoff=6, tickangle=0, ticklabelstandoff=5)
    if yformat:
        fig.update_yaxes(tickformat=yformat)
    fig.update_yaxes(fixedrange=True, gridcolor="#eef1f6", nticks=6, rangemode="tozero" if switch else None, zeroline=True, zerolinecolor="#d5dbe6")
    if codes is not None:
        n = len(codes)
        rows = -(-n // COLS)
        for col in range(1, COLS + 1):
            last = max((r for r in range(1, rows + 1) if (r - 1) * COLS + col <= n), default=None)
            if last:
                fig.update_xaxes(showticklabels=True, title_text=x_title, row=last, col=col)
        for i, code in enumerate(codes):
            fig.update_xaxes(unifiedhovertitle=dict(text=f"<b>{NAMES[code]}</b>, %{{x}}"), row=i // COLS + 1, col=i % COLS + 1)
        for i in range(n, rows * COLS):
            fig.update_xaxes(visible=False, row=rows, col=i % COLS + 1)
            fig.update_yaxes(visible=False, row=rows, col=i % COLS + 1)
    title_px, line_px = 44, 20
    tops = [title_px + (34 if switch else 0) + line_px * n + 34 for n in legend_rows]
    height = panels_height + tops[0] + 44
    if switch:
        y_limits_switch(fig, shared=shared)
    layouts = {}
    for name, top, size in (("wide", tops[0], 16), ("phone", tops[1], 13)):
        # Panels keep to what is left of the fixed height, so positions in px are turned into fractions of it.
        plot = height - top - 44
        l = {"margin.t": top, "margin.b": 44, "margin.l": 44 if name == "wide" else 34, "margin.r": 14 if name == "wide" else 6, "title.font.size": size,
             "hoverdistance": 4 if name == "wide" else 2,  # px, about half a year: a wider reach shows other years' values
             "legend.y": 1 - (title_px + (34 if switch else 0)) / height, "legend.font.size": 12 if name == "wide" else 11}
        if switch:
            l["updatemenus[0].y"] = 1 + (top - title_px - 30) / plot
        if codes is not None:
            for i in range(len(codes)):
                l[f"annotations[{i}].font.size"] = 13 if name == "wide" else 11
            for axis in [a for a in fig.layout if a.startswith(("xaxis", "yaxis"))]:
                l[f"{axis}.tickfont.size"] = 12 if name == "wide" else 10
            if xticks and name == "phone":
                l |= {f"{a}.tickvals": xticks[::2] for a in fig.layout if str(a).startswith("xaxis")}
            elif xticks:
                l |= {f"{a}.tickvals": xticks for a in fig.layout if str(a).startswith("xaxis")}
        layouts[name] = l
    fig.update_layout(template="plotly_white", height=height, hovermode="x unified", title=dict(text=title, x=0.01, xanchor="left", y=1, yref="container", yanchor="top", pad=dict(t=12)),
                      margin=dict(t=tops[0], l=44, r=14, b=44, autoexpand=False), legend=dict(orientation="h", x=0, xanchor="left", yref="container", yanchor="top", traceorder="normal"))
    if switch:
        fig.layout.updatemenus[0].update(x=0, xanchor="left", yanchor="bottom")
    fig.update_xaxes(gridcolor="#eef1f6")
    fig.update_yaxes(gridcolor="#eef1f6")
    if y_title:
        fig.update_yaxes(title_text=y_title, col=1)
    script = RESIZE.replace("__LAYOUTS__", json.dumps(layouts)).replace("__NARROW__", str(NARROW))
    write_html(fig, OUT / path, height=f"{height}px", post_script=script, log=False)
    print(f"{path}: {height} px")


def panels(d):
    return [c for c in ORDER if c in set(d.code)]


# ---- charts ----

def model_lines(fig, at, g, x, fmt):
    """Observed, the past-miss range, each model and the average, in one panel. g: one country's rows with columns x, model, value, lead."""
    seen = g[g.model == "observed"].sort_values(x)
    last = seen.iloc[-1]
    a = g[g.model == "average"].sort_values(x)
    band(fig, at, [last[x], *a[x]], [last.value, *a.past_miss_lo], [last.value, *a.past_miss_hi], AVERAGE)
    for m, (name, color) in MODELS.items():
        p = g[g.model == m].sort_values(x)
        if len(p):
            split(fig, at, [last[x], *p[x]], [last.value, *p.value], p.lead <= NEAR, name, color, width=1.5, hover=fmt, dash=DOT)
    add(fig, at, seen[x], seen.value, "Observed", OBSERVED, hover=fmt)
    split(fig, at, [last[x], *a[x]], [last.value, *a.value], a.lead <= NEAR, "Average of models", AVERAGE, width=2.6, hover=fmt)
    five = a[a.lead == NEAR]
    add(fig, at, five[x], five.value, "5 years on", AVERAGE, mode="markers", marker=dict(size=6, color=AVERAGE))


def model_legend(fig):
    legend_entry(fig, "Observed", OBSERVED)
    legend_entry(fig, "Average of models", AVERAGE, width=2.6, dash=DASH)
    legend_entry(fig, "5 years on", AVERAGE, mode="markers", marker=dict(size=6, color=AVERAGE))
    band_entry(fig, "Past-miss range", AVERAGE)
    for name, color in MODELS.values():
        legend_entry(fig, name, color, width=1.5, dash=DOT)


def tfr_chart(years):
    d = years[years.measure == "tfr"]
    codes = panels(d)
    fig, at, height = grid(codes)
    model_legend(fig)
    for c, p in zip(codes, at):
        model_lines(fig, p, d[d.code == c], "year", ".2f")
    finish(fig, "projection_tfr.html", "Total fertility rate, observed and projected", height, codes=codes, legend_rows=(2, 4), xticks=[2000, 2010, 2020, 2030], x_range=[1999, 2036],
           yformat=".1f")


def childless_40_chart(childless):
    d = childless[childless.age == 40]
    codes = panels(d)
    fig, at, height = grid(codes)
    model_legend(fig)
    for c, p in zip(codes, at):
        g = d[d.code == c]
        if (g.model == "observed").any():
            model_lines(fig, p, g, "cohort", ".0%")
        else:  # no cohort has been followed to 40: start from the first projected one
            g = g.assign(lead=g.lead)
            first = g[g.lead == g.lead.min()]
            model_lines(fig, p, pd.concat([g[g.lead > g.lead.min()], first[first.model == "average"].assign(model="observed")]), "cohort", ".0%")
    finish(fig, "projection_childless_40.html", "Share of women childless at 40, by birth year", height, codes=codes, legend_rows=(2, 4), xticks=[1960, 1970, 1980, 1990], x_range=[1959, 1997],
           yformat=".0%")


def cohort_chart(d, path, title, fmt, yformat):
    codes = panels(d)
    fig, at, height = grid(codes)
    for a in AGES:
        legend_entry(fig, f"By {a}", age_color(a))
    legend_entry(fig, "Observed", "#777777")
    legend_entry(fig, "Projected", "#777777", dash=DASH)
    legend_entry(fig, "Under half observed", rgba("#777777", FAINT), dash=DASH)
    for c, p in zip(codes, at):
        for a in AGES:
            g = d[(d.code == c) & (d.age == a)].sort_values("cohort")
            seen, ahead = g[g.model == "observed"], g[g.model == "average"]
            color = age_color(a)
            add(fig, p, seen.cohort, seen.value, f"By {a}", color, hover=fmt)
            if len(seen):
                ahead = pd.concat([seen.tail(1), ahead])
            if len(ahead) > 1:
                split(fig, p, ahead.cohort, ahead.value, list(ahead.share_observed >= 0.5)[1:], f"By {a}", color, width=2, hover=fmt)
    finish(fig, path, title, height, codes=codes, legend_rows=(2, 4), xticks=[1960, 1970, 1980, 1990, 2000, 2010], x_range=[1959, 2011], yformat=yformat)


def rates_chart(years):
    d = years[years.measure.str.startswith("rate_")].assign(value=lambda t: t.value * 1000)
    codes = panels(d)
    fig, at, height = grid(codes)
    for a in AGE_GROUPS:
        legend_entry(fig, a, age_color(a))
    legend_entry(fig, "Observed", "#777777")
    legend_entry(fig, "Projected", "#777777", dash=DASH)
    legend_entry(fig, "6–10 years on", rgba("#777777", FAINT), dash=DASH)
    for c, p in zip(codes, at):
        for a in AGE_GROUPS:
            g = d[(d.code == c) & (d.measure == "rate_" + a.replace("–", "_"))].sort_values("year")
            seen, ahead = g[g.model == "observed"], g[g.model == "average"]
            add(fig, p, seen.year, seen.value, a, age_color(a), hover=".0f")
            split(fig, p, [seen.year.iloc[-1], *ahead.year], [seen.value.iloc[-1], *ahead.value], ahead.lead <= NEAR, a, age_color(a), width=2, hover=".0f")
    finish(fig, "projection_rates_by_age.html", "Births per 1,000 women a year, by age", height, codes=codes, legend_rows=(2, 5), xticks=[2000, 2010, 2020, 2030], x_range=[1999, 2036])


ERROR_PANELS = {"tfr": ("Total fertility rate", 1, ".2f"), "children_40": ("Children per woman by 40", 1, ".2f"), "childless_40": ("Childless at 40, percentage points", 100, ".1f")}


def error_chart(e, path, comparisons, models, title):
    e = e[e.comparison.isin(comparisons)]
    shown = [o for o in ERROR_PANELS if o in set(e.outcome)]
    fig = make_subplots(rows=len(shown), cols=1, shared_xaxes=True, vertical_spacing=0.1, subplot_titles=[
        f"<b>{ERROR_PANELS[o][0]}</b>, {e[e.outcome == o].countries.iloc[0]} countries" for o in shown])
    fig.update_annotations(font=TITLE_FONT, x=0, xanchor="left")
    styles = {"average": ("Average of models", AVERAGE), **MODELS}
    for m in models:
        legend_entry(fig, *styles[m], width=2.6 if m == "average" else 1.5)
    for row, o in enumerate(shown, 1):
        _, scale, fmt = ERROR_PANELS[o]
        for m in [*models[1:], models[0]]:
            g = e[(e.outcome == o) & (e.model.str.split("_").str[0] == m)].sort_values("jump")
            add(fig, (row, 1), g.jump, g.mean_error * scale, styles[m][0], styles[m][1], width=2.6 if m == "average" else 1.5, hover=fmt)
        fig.add_hline(y=0, line=dict(color="#555555", width=1), row=row, col=1)
        fig.update_yaxes(tickformat=".0f" if scale == 100 else ".2f" if o == "children_40" else ".1f", row=row, col=1)
    fig.update_xaxes(unifiedhovertitle=dict(text="Projected from %{x}"))
    fig.update_xaxes(title_text="Year projected from", row=len(shown), col=1)
    first = int(e.jump.min())
    finish(fig, path, title, 210 * len(shown), legend_rows=(1, 3), switch=False, x_range=[first - 1, 2013])
    return {o: (int(e[e.outcome == o].jump.min()), int(e[e.outcome == o].jump.max()), e[e.outcome == o].codes.iloc[0].split()) for o in shown}


# ---- official projections ----

UN, EUROSTAT, NATIONAL = ORANGE, AQUA, PINK
OFFICES = {"CAN": ("Statistics Canada", "2025-based", "medium"), "USA": ("US SSA Trustees", "2026 Trustees Report", "intermediate"), "JPN": ("IPSS", "2023 projection", "medium"),
           "KOR": ("Statistics Korea", "2025-based", "medium"), "FIN": ("Statistics Finland", "2024 projection", "main"), "NOR": ("SSB", "2026 projection", "main"),
           "SWE": ("SCB", "2026 projection", "main"), "FRA": ("INSEE", "2026 projections", "central"), "ITA": ("Istat", "base 1.1.2025", "median"),
           "NLD": ("CBS", "2026 projection", "main"), "ESP": ("INE", "2026-2076", "main"), "GBR": ("ONS", "2024-based", "principal")}
OFFICE_NAMES = {"US SSA Trustees": "Social Security Trustees", "SSB": "Statistics Norway", "SCB": "Statistics Sweden", "CBS": "Statistics Netherlands"}
MAIN = ["main", "medium", "baseline", "principal", "central", "intermediate", "median"]
DESTATIS = {"12th coordinated": "near constant", "13th coordinated": "G1 near constant", "15th coordinated": "G2 moderate"}


def agencies():
    a = pd.read_csv(AGENCIES, dtype=str)
    a = a[a.measure.str.startswith("TFR") & ~a.agency.isin(["US CBO", "Wittgenstein Centre", "IHME GBD"]) & (a["round"] != "WPP2010") & (a.country != "WLD")].copy()
    a["value"], a["base_year"] = a.value.astype(float), a.base_year.astype(float)
    a["year"] = a.year_or_cohort.str.split("/").str[-1].astype(int)  # "2029/2030" is a year from mid-2029 to mid-2030
    return a


def observed_tfr(years, a, code):
    """HFD's TFR from 2000, then the figures agencies have published for later years."""
    iso = ISO.get(code, code)
    if code == "DEUTNP":
        from common.projections import load_countries
        h = load_countries()[code].rates["all"].sum(axis=1).loc[2000:]
    else:
        h = years[(years.code == code) & (years.measure == "tfr") & (years.model == "observed")].set_index("year").value
    later = a[(a.country == iso) & (a.status == "observed") & (a.year > h.index.max())]
    later = later.assign(first=later["round"] != "observed series").sort_values(["first", "base_year"]).drop_duplicates("year")
    return pd.concat([h, later.set_index("year").value]).sort_index()


def vs_agencies_chart(years, a):
    codes = [c for c in ORDER if c in set(years.code) and ISO.get(c, c) in set(a.country)]
    fig, at, height = grid(codes)
    legend_entry(fig, "Observed", OBSERVED)
    legend_entry(fig, "Our average", AVERAGE, width=2.6, dash=DASH)
    legend_entry(fig, "UN", UN)
    legend_entry(fig, "Eurostat", EUROSTAT)
    legend_entry(fig, "National agency", NATIONAL)
    rows = []
    for c, p in zip(codes, at):
        iso = ISO.get(c, c)
        g = a[(a.country == iso) & (a.status == "assumed") & (a.year <= 2035)]
        lines = {"UN": (UN, g[(g["round"] == "WPP2024") & (g.variant == "medium")]), "Eurostat": (EUROSTAT, g[(g["round"] == "EUROPOP2025") & (g.variant == "baseline")])}
        if iso in OFFICES:
            agency, rnd, variant = OFFICES[iso]
            lines[agency] = (NATIONAL, g[(g.agency == agency) & (g["round"] == rnd) & (g.variant == variant)])
            assert len(lines[agency][1]), (iso, agency)
        row = {"code": c}
        for name, (color, line) in lines.items():
            line = line.sort_values("year")
            if len(line):
                add(fig, p, line.year, line.value, name, color, width=1.8, hover=".2f", mode="lines+markers" if len(line) < 5 else "lines", marker=dict(size=5, color=color))
            key = name if name in ("UN", "Eurostat") else "National"
            row |= {f"{key} {y}": line.set_index("year").value.get(y) for y in (2030, 2035)}
            row["office"] = name if key == "National" else row.get("office")
        seen = observed_tfr(years, a, c)
        o = years[(years.code == c) & (years.measure == "tfr") & (years.model == "average")].sort_values("year")
        start = years[(years.code == c) & (years.measure == "tfr") & (years.model == "observed")].sort_values("year").iloc[-1]
        add(fig, p, seen.index, seen.values, "Observed", OBSERVED, hover=".2f")
        o = o[o.year <= 2035]
        split(fig, p, [start.year, *o.year], [start.value, *o.value], o.lead <= NEAR, "Our average", AVERAGE, width=2.6, hover=".2f")
        row |= {"Ours 2030": o.set_index("year").value.get(2030), "Ours last": o.value.iloc[-1], "Ours last year": int(o.year.iloc[-1])} | {"Observed": seen.iloc[-1], "Observed year": seen.index[-1]}
        rows.append(row)
    finish(fig, "projection_vs_agencies.html", "Our average and official TFR projections", height, codes=codes, legend_rows=(1, 3),
           xticks=[2000, 2010, 2020, 2030], x_range=[1999, 2036], yformat=".1f")
    return pd.DataFrame(rows)


def round_name(agency, rnd):
    """"UN 2012", "Eurostat 2015", "Statistics Sweden 2012"."""
    rnd = re.sub(r"WPP|EUROPOP| projections?| Trustees Report| coordinated", "", rnd)
    return f"{OFFICE_NAMES.get(agency, agency).replace(' WPP', '').replace('US Census', 'Census')} {rnd}"


def past_rounds(a):
    """Main variant of every round before each agency's latest, as (country, agency, round) lines."""
    main = a.variant.isin(MAIN) | (a["round"].map(DESTATIS) == a.variant)
    newest = a[a["round"] != "observed series"].groupby(["country", "agency"]).base_year.transform("max").reindex(a.index)
    return a[main & (a["round"] != "observed series") & (a.status == "assumed") & (a.agency != "Japan MHLW") & (a.base_year < newest)]


def past_rounds_chart(years, a):
    r = past_rounds(a)
    codes = [c for c in ORDER if c != "UK_ONS" and ISO.get(c, c) in set(r.country)]
    fig, at, height = grid(codes)
    kinds = {"UN": ("UN", UN), "Eurostat": ("Eurostat", EUROSTAT), "National agency": ("National agency", NATIONAL)}
    legend_entry(fig, "Observed", OBSERVED, width=2.4)
    for name, color in kinds.values():
        legend_entry(fig, name, color, width=1.3)
    rows = []
    for c, p in zip(codes, at):
        seen = observed_tfr(years, a, c)
        for (agency, rnd), g in r[r.country == ISO.get(c, c)].groupby(["agency", "round"]):
            kind, color = kinds[{"UN WPP": "UN", "Eurostat": "Eurostat"}.get(agency, "National agency")]
            g = g.sort_values("year")
            base = int(g.base_year.iloc[0])
            rows += [{"code": c, "kind": kind, "round": rnd, "agency": agency, "lead": k, "error": v - seen[base + k]} for k in (5, 10)
                     if base + k in seen.index and (v := g.set_index("year").value.get(base + k)) is not None]
            g = g[g.year <= 2030]
            x, y = list(g.year), list(g.value)
            if base in seen.index:
                x, y = [base, *x], [seen[base], *y]
            add(fig, p, x, y, kind, color, width=1.3, hover=None)
            fig.data[-1].update(hoverinfo=None, hovertemplate=f"{round_name(agency, rnd)}: %{{y:.2f}}<extra></extra>")
        add(fig, p, seen.index, seen.values, "Observed", OBSERVED, width=2.4, hover=".2f")
    finish(fig, "projection_past_rounds.html", "Past official projections of the total fertility rate", height, codes=codes, legend_rows=(1, 2),
           xticks=[2000, 2010, 2020, 2030], x_range=[1999, 2031], yformat=".1f")
    return pd.DataFrame(rows), r


# ---- tables ----

def markdown(rows, columns, align=None):
    """rows: dicts with a code, written in chart order with the region on its first row."""
    head = ["Region", "Country", *columns]
    lines = ["| " + " | ".join(head) + " |", "|---|---|" + "".join((align or {}).get(c, "--:") + "|" for c in columns)]
    before = None
    for r in sorted(rows, key=lambda r: ORDER.index(r["code"])):
        region = REGION[r["code"]]
        lines.append("| " + " | ".join([region if region != before else "", NAMES[r["code"]], *(str(r.get(c, "")) for c in columns)]) + " |")
        before = region
    return "\n".join(lines) + "\n"


def num(v, digits=2, scale=1):
    return "–" if v is None or pd.isna(v) else f"{v * scale:.{digits}f}"


def span(values, digits=2, scale=1):
    return f"{min(values) * scale:.{digits}f}–{max(values) * scale:.{digits}f}"


def write_tables(folder, years, children, childless, errors, official, rounds, periods, comparison_info, recent):
    folder.mkdir(parents=True, exist_ok=True)

    def save(name, text):
        (folder / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")

    t, rows = years[years.measure == "tfr"], []
    for c, g in t.groupby("code"):
        last = g[g.model == "observed"].sort_values("year").iloc[-1]
        r = {"code": c, "Latest": f"{last.value:.2f} ({int(last.year)})"}
        for k in (5, 10):
            p = g[g.lead == k].set_index("model")
            r |= {f"+{k}": num(p.value["average"]), f"+{k} models": span(p.value[[m for m in MODELS if m in p.index]]), f"+{k} past misses": span(p.loc["average", ["past_miss_lo", "past_miss_hi"]])}
        rows.append(r)
    save("projection_tfr", markdown(rows, ["Latest", "+5", "+5 models", "+5 past misses", "+10", "+10 models", "+10 past misses"]))

    rows = []
    for c, g in years[years.measure.str.startswith("rate_")].groupby("code"):
        r = {"code": c}
        for a in AGE_GROUPS:
            x = g[g.measure == "rate_" + a.replace("–", "_")]
            p = x[x.model == "average"].set_index("lead").value
            r[a] = " / ".join(num(v, 0, 1000) for v in (x[x.model == "observed"].sort_values("year").value.iloc[-1], p[5], p[10]))
        rows.append(r)
    save("projection_rates_by_age", "Births per 1,000 women: latest year / 5 years on / 10 years on, average of the models.\n\n" + markdown(rows, AGE_GROUPS))

    def cohorts(d, digits, scale):
        rows = []
        for c, g in d[d.age.isin(AGES)].groupby("code"):
            r = {"code": c}
            for a in AGES:
                x = g[g.age == a].sort_values("cohort")
                seen, ahead = x[x.model == "observed"], x[x.model == "average"]
                first = f"{num(seen.value.iloc[-1], digits, scale)} ({seen.cohort.iloc[-1]})" if len(seen) else "–"
                r[f"By {a}"] = f"{first} → " + (f"{num(ahead.value.iloc[-1], digits, scale)} ({ahead.cohort.iloc[-1]})" if len(ahead) else "–")
            rows.append(r)
        return "Last observed cohort → last projected cohort (birth years in brackets), average of the models.\n\n" + markdown(rows, [f"By {a}" for a in AGES])

    save("projection_childless_by_cohort", "Childless, %. " + cohorts(childless, 0, 100))
    save("projection_children_by_cohort", "Children per woman. " + cohorts(children, 2, 1))

    rows = []
    for c, g in childless[childless.age == 40].groupby("code"):
        seen = g[g.model == "observed"].sort_values("cohort")
        p = g[(g.model != "observed") & (g.cohort == g.cohort.max())].set_index("model")
        r = {"code": c, "Last observed (birth year)": f"{num(seen.value.iloc[-1], 1, 100)} ({seen.cohort.iloc[-1]})" if len(seen) else "–", "Last projected (birth year)": f"{num(p.value['average'], 1, 100)} ({p.cohort.iloc[0]})"}
        r |= {SHORT[m]: num(p.value.get(m), 1, 100) for m in MODELS}
        r["Past misses"] = span(p.loc["average", ["past_miss_lo", "past_miss_hi"]], 1, 100)
        rows.append(r)
    save("projection_childless_40", "Childless at 40, %.\n\n" + markdown(rows, ["Last observed (birth year)", "Last projected (birth year)", *(SHORT[m] for m in MODELS), "Past misses"]))

    def error_table(comparison, models, outcomes, lead):
        p = periods[(periods.comparison == comparison) & (periods.countries_used == "fixed") & (periods.lead == lead) & periods.outcome.isin(outcomes)]
        order = [x for x in ("1945-59", "1960-74", "1975-89", "1990-99", "2000-09", "2010 on") if x in set(p.period)]
        lines = []
        for o in outcomes:
            g = p[p.outcome == o]
            scale, digits = (100, 1) if o.startswith("childless") else (1, 2)
            for m in models:
                x = g[g.model.str.split("_").str[0] == m].set_index("period")
                cells = [f"{x.mean_error[q] * scale:+.{digits}f} ({x.mean_abs_error[q] * scale:.{digits}f})" if q in x.index else "–" for q in order]
                lines.append("| " + " | ".join([ERROR_PANELS[o][0] if m == models[0] else "", SHORT[m], *cells]) + " |")
            n = g[g.model.str.startswith(models[0])].set_index("period").countries
            lines.append("| " + " | ".join(["", "Countries", *(str(int(n[q])) if q in n.index else "–" for q in order)]) + " |")
        head = "| Outcome | Model | " + " | ".join(q.replace("-", "–") for q in order) + " |\n|---|---|" + "--:|" * len(order) + "\n"
        return head + "\n".join(lines) + "\n"

    basic = ["average", "freeze", "trend"]
    text = ["Mean error, projected minus actual, by years projected from; mean size of the error in brackets. Countries scored from every year of the period.\n"]
    for lead in (10, 5):
        text += [f"**{lead} years on**\n", error_table("all births", basic, ["tfr", "children_40"], lead), error_table("first births", basic, ["childless_40"], lead)]
        text += [f"**{lead} years on, with the Bayesian model, on the countries and years it can be fitted for**\n",
                 error_table("all births, with Bayesian", [*basic, "schmertmann"], ["tfr", "children_40"], lead), error_table("first births, with Bayesian", [*basic, "schmertmann"], ["childless_40"], lead)]
    save("projection_backtest_error", "\n".join(text))

    rows = [{"code": r.code, "Latest observed": f"{r.Observed:.2f} ({int(r['Observed year'])})", "National agency": OFFICE_NAMES.get(r.office, r.office) if isinstance(r.office, str) else "–",
             "Ours, last year": f"{r['Ours last']:.2f} ({r['Ours last year']})", **{f"{k} {y}": num(r.get(f"{k} {y}")) for y in (2030, 2035) for k in ("Ours", "UN", "Eurostat", "National")}} for _, r in official.iterrows()]
    save("projection_vs_agencies", markdown(rows, ["Latest observed", "National agency", "Ours 2030", "UN 2030", "Eurostat 2030", "National 2030", "Ours, last year", "UN 2035", "Eurostat 2035", "National 2035"], {"National agency": "---"}))

    rows = []
    for c, g in rounds.groupby("code"):
        r = {"code": c}
        for kind in ("UN", "Eurostat", "National agency"):
            for k in (5, 10):
                x = g[(g.kind == kind) & (g.lead == k)].error
                r[f"{kind} +{k}"] = f"{x.mean():+.2f} ({len(x)})" if len(x) else "–"
        rows.append(r)
    save("projection_past_rounds", "Mean error of past rounds 5 and 10 years after the base year, projected minus observed; rounds in brackets.\n\n"
         + markdown(rows, [f"{k} +{n}" for k in ("UN", "Eurostat", "National agency") for n in (5, 10)]))

    last = recent[recent.year == recent.groupby("code").year.transform("max")]
    lines = ["| Country | Last HFD year | Year checked | HFD, last year | Published, same year | Published, year checked | " + " | ".join(SHORT[m] for m in ["average", *MODELS]) + " |", "|---|" + "--:|" * (5 + 1 + len(MODELS))]
    for (c, country), g in last.sort_values(["last", "country"]).groupby(["code", "country"], sort=False):
        v, f = g.set_index("model").error, g.iloc[0]
        lines.append(f"| {country} | {f['last']} | {f.year} | {num(f.hfd)} | {num(f.published_last)} | {num(f.published)} | " + " | ".join(f"{v[m]:+.2f}" if m in v.index else "–" for m in ["average", *MODELS]) + " |")
    save("projection_since_published", "Model columns are the error: projected minus published.\n\n" + "\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tables", type=pathlib.Path)
    args = parser.parse_args()
    years = pd.read_csv(OUT / "projection_forward_years.csv")
    children, childless = (pd.read_csv(OUT / f"projection_forward_{m}.csv") for m in ("children", "childless"))
    errors = pd.read_csv(OUT / "projection_backtest_error.csv")
    childless = childless[childless.code != "GBR_NP"]  # England & Wales has a far longer series
    a = agencies()
    tfr_chart(years)
    rates_chart(years)
    cohort_chart(childless, "projection_childless_by_cohort.html", "Share of women childless by age, by birth year", ".0%", ".0%")
    childless_40_chart(childless)
    cohort_chart(children, "projection_children_by_cohort.html", "Children per woman by age, by birth year", ".2f", ".1f")
    basic = ["average", "freeze", "trend"]
    info = error_chart(errors, "projection_backtest_error.html", ["all births", "first births"], basic, "Average error 10 years on (projected minus actual)")
    info |= {f"{k} with Bayesian": v for k, v in error_chart(errors[errors.outcome != "childless_40"], "projection_backtest_error_bayesian.html", ["all births, with Bayesian"],
                                                           [*basic, "schmertmann"], "Average error 10 years on, with the Bayesian model").items()}
    official = vs_agencies_chart(years, a)
    rounds, used = past_rounds_chart(years, a)
    for k, (lo, hi, codes) in info.items():
        print(k, lo, hi, ", ".join(NAMES[c] for c in codes))
    print(used.groupby(["agency"])["round"].unique().to_string())
    if args.tables:
        write_tables(args.tables, years, children, childless, errors, official, rounds, pd.read_csv(OUT / "projection_backtest_periods.csv"), info, pd.read_csv(OUT / "projection_since_published.csv"))


if __name__ == "__main__":
    main()
