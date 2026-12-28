"""Birth rate by age and mother's education: facet grids in the layout of the first vs second birth
chart (analysis/HFD/scripts/cond_asfr_facet.py), and line charts by year.

Reads the curves the per-source scripts write:
  analysis/eurostat/outputs/fertility_by_education_nordic_by_age.csv   (fertility_by_education_nordic.py)
  analysis/eurostat/outputs/fertility_by_education_europe_curves.csv   (fertility_by_education_europe_curves.py)
  analysis/NSO/outputs/{mexico,brazil}_fertility_by_education.csv      (mexico/brazil_births_by_education.py)
  analysis/NSO/outputs/{colombia,taiwan}_fertility_by_education.csv   (colombia/taiwan_fertility_by_education.py)
  analysis/ACS/outputs/fertility_by_education_us_curves.csv            (ACS fertility_by_education_us.py)
Rates by 5-year age group are drawn at the band's middle; the US has single years of age, averaged
within each band for the by-year charts.

Writes to analysis/eurostat/outputs/:
  education_curves_facet.html         every country but the US: a group of three education panels
                                      per country, three countries per row, a thin line per year;
                                      countries in GROUPS, each group under a heading
  education_curves_facet_change.html  the same, each rate over the country's mean in its first three
                                      years at that age, log axis; bases under 5 per 1,000 dropped
  education_by_year_facet.html        the first of GROUPS (..._latam.html: Latin America; ..._other.html: the other
                                      two): rate by year, a panel per age band 20-24 ... 35-39 per country,
                                      a line per education level
  education_by_year_facet_log.html    the same on a log axis (and ..._latam_log.html, ..._other_log.html)
  education_share_facet.html          % of women in each education group by year and age band, in the
                                      by-year layout (and ..._latam.html, ..._other.html); women from
                                      analysis/eurostat/outputs/fertility_by_education_{nordic,europe}_women.csv,
                                      the NSO outputs and analysis/ACS/outputs/acs_births_by_education.csv (US:
                                      women not enrolled in school)
  education_curves_us.html            the US age curves, four education panels
  education_lexis_us_birth.html       the US rates by birth year and age (Lexis), four education panels
"""

import math

import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from _common import NAMES
from common.paths import outputs_dir
from common.plot_colors import PERIOD_COLORSCALE, age_color, edu_colors, period_axis
from common.plotting import write_html

GROUPS_PER_ROW = 3
SLOTS = 4  # panel slots per country group; three-level countries widen theirs to fill the group
ROW_HEIGHT = 150
WITHIN_GAP = 0.004
BETWEEN_GAP = 0.03
RATE_RANGE = (0, 300)
LOG_RATE_RANGE = (5, 300)  # by-year log axis
LOG_RATE_TICKS = [5, 10, 20, 50, 100, 200]
CHANGE_RANGE = (0.22, 3.3)
CHANGE_TICKS = [0.25, 0.5, 0.75, 1, 1.5, 2, 3]
MIN_BASE = 5
LABEL_FONT = dict(size=14, family='"Open Sans", verdana, arial, sans-serif', color="#2a3f5f")
LEVELS3 = ["Low", "Middle", "High"]
US_LEVELS = [("Less than high school", "No HS"), ("High school", "HS"),
             ("Some college", "Some coll."), ("Bachelor's or more", "BA+")]
US_FULL = {short: full for full, short in US_LEVELS}  # full names where the US has a chart to itself
NORDIC = ["FI", "SE", "DK", "NO"]
EUROPE_ORDER = ["EE"]  # the one register series first, then alphabetical
# Country groups, each starting a new row under its heading. Latin America is a group of its own; the rest
# are grouped on the change in the low-education rate at 20-24 (mean of the first three years vs the last
# three). Within a group, by that change, largest fall (or rise) first. A group's countries may instead be
# a list of (subheading, countries): the third group is split on the low-education share of women at 20-24
# and 25-29, mean of the first three years vs the last three (halved or more in both bands, or not).
GROUPS = [
    ("Births to low-educated women at 20–24 fell by a quarter or more",
     ["Norway", "Finland", "Latvia", "Denmark", "United States", "Sweden", "Estonia", "Taiwan",
      "Poland"]),
    ("Latin America",
     ["Mexico", "Colombia", "Brazil"]),
    ("Births to low-educated women at 20–24 fell by less than a fifth, or rose",
     [("Share of women in their 20s with low education halved or more",
       ["Portugal", "North Macedonia", "Greece", "Turkey"]),
      ("Share of women in their 20s with low education fell less, or rose",
       ["Hungary", "Slovakia", "Serbia", "Romania", "Czechia"])]),
    ("Too few low-educated women under 30 to measure",
     ["Croatia", "Slovenia"]),
]
HEAD_HEIGHT = 34  # px of a group- or subgroup-heading row
ROW_GAP = 6  # px between grid rows

BANDS = ["20-24", "25-29", "30-34", "35-39"]  # 40-44 left out: rates near zero everywhere
BAND_SLOT = {**{b: i for i, b in enumerate(BANDS)}, "30-39": 2}  # Norway's population has a 30-39 band
BAND_COLORS = {b: age_color(b) for b in BANDS}
BAND_COLORS["30-39"] = BAND_COLORS["30-34"]
LEVEL_COLORS = {**edu_colors(["Low", "Middle", "High"]), **edu_colors(["No HS", "HS", "Some coll.", "BA+"])}


def mid(band):
    lo, hi = band.str.split("-").str[0].astype(int), band.str.split("-").str[1].astype(int)
    return (lo + hi) / 2


def load():
    """Rows of (country, sublabel, level labels, long frame with level, year, x, band, rate); the US first."""
    out = []
    n = pd.read_csv(outputs_dir("eurostat") / "fertility_by_education_nordic_by_age.csv")
    cols = ["Lower secondary or less", "Upper secondary", "Tertiary"]
    for g in NORDIC:
        d = n[n.geo == g].melt(["year", "age"], cols, "level", "rate")
        d["level"] = d.level.map(dict(zip(cols, LEVELS3)))
        out.append((NAMES[g], "register", LEVELS3, d.assign(x=mid(d.age), band=d.age)))
    e = pd.read_csv(outputs_dir("eurostat") / "fertility_by_education_europe_curves.csv")
    geos = EUROPE_ORDER + sorted(set(e.geo) - set(EUROPE_ORDER), key=lambda g: NAMES[g])
    for g in geos:
        d = e[e.geo == g].melt(["year", "age"], ["low", "medium", "tertiary"], "level", "rate")
        d["level"] = d.level.map(dict(zip(["low", "medium", "tertiary"], LEVELS3)))
        out.append((NAMES[g], "register" if g == "EE" else "births / LFS women", LEVELS3,
                    d.assign(x=mid(d.age), band=d.age)))
    for code, name in [("mexico", "Mexico"), ("brazil", "Brazil"), ("colombia", "Colombia"), ("taiwan", "Taiwan")]:
        d = pd.read_csv(outputs_dir("NSO") / f"{code}_fertility_by_education.csv")
        d = d[d.ed != "all"].assign(rate=lambda t: t.rate * 1000)
        d["level"] = d.ed.map(dict(zip(["low", "medium", "tertiary"], LEVELS3)))
        out.append((name, "births / survey women", LEVELS3, d.assign(x=mid(d.age), band=d.age)))
    u = pd.read_csv(outputs_dir("ACS") / "fertility_by_education_us_curves.csv")
    u = u[~((u.education == "Bachelor's or more") & (u.age < 21))]
    lo = (u.age // 5) * 5
    u = u.assign(level=u.education.map(dict(US_LEVELS)), x=u.age, band=lo.astype(str) + "-" + (lo + 4).astype(str))
    out.insert(0, ("United States", "ACS, not in school", [s for _, s in US_LEVELS], u))
    return [(c, s, lv, d[["level", "year", "x", "band", "rate"]].dropna()) for c, s, lv, d in out]


def load_shares():
    """Rows as load(), with "rate" replaced by each education level's % of women in its age band
    and year; only band-years where every level has a count."""
    parts = []
    n = pd.read_csv(outputs_dir("eurostat") / "fertility_by_education_nordic_women.csv")
    e = pd.read_csv(outputs_dir("eurostat") / "fertility_by_education_europe_women.csv")
    for t in (n, e):
        parts.append(t.assign(country=t.geo.map(NAMES))[["country", "year", "age", "ed", "women"]])
    for code, name in [("mexico", "Mexico"), ("brazil", "Brazil"), ("colombia", "Colombia"), ("taiwan", "Taiwan")]:
        t = pd.read_csv(outputs_dir("NSO") / f"{code}_fertility_by_education.csv")
        parts.append(t[t.ed != "all"].assign(country=name)[["country", "year", "age", "ed", "women"]])
    w = pd.concat(parts, ignore_index=True)
    w["level"] = w.ed.map(dict(zip(["low", "medium", "tertiary"], LEVELS3)))
    u = pd.read_csv(outputs_dir("ACS") / "acs_births_by_education.csv")
    u = u[~u.enrolled & u.age.between(20, 39)]
    lo = (u.age // 5) * 5
    u = u.assign(country="United States", level=u.education.map(dict(US_LEVELS)),
                 age=lo.astype(str) + "-" + (lo + 4).astype(str))
    w = pd.concat([w, u[["country", "year", "age", "level", "women"]]], ignore_index=True)
    w = w.groupby(["country", "year", "age", "level"]).women.sum().reset_index()
    nlev = w.groupby("country")["level"].transform("nunique")
    full = w.groupby(["country", "year", "age"])["level"].transform("nunique") == nlev
    w = w[full]
    w["rate"] = w.women / w.groupby(["country", "year", "age"]).women.transform("sum") * 100
    out = []
    for c, sub, levels, _ in load():
        d = w[w.country == c].rename(columns={"age": "band"})
        out.append((c, sub, levels, d.assign(x=mid(d.band))[["level", "year", "x", "band", "rate"]]))
    return out


def add_change(d):
    first = sorted(d.year.unique())[:3]
    base = d[d.year.isin(first)].groupby(["level", "x"]).rate.mean().rename("base")
    d = d.join(base, on=["level", "x"])
    return d.assign(rate=(d.rate / d.base).where(d.base >= MIN_BASE)).dropna(), f"{first[0]}–{first[-1]}"


def color(year, axis, alpha=0.7):
    lo, hi = axis
    t = min(1.0, max(0.0, (year - lo) / (hi - lo)))
    r, g, b = pc.sample_colorscale(PERIOD_COLORSCALE, [t])[0][4:-1].split(",")
    return f"rgba({r},{g},{b},{alpha})"


def group_domains(k, per_row):
    """x domains of the k panels of each of the per_row country groups in a row."""
    gw = (1 - (per_row - 1) * BETWEEN_GAP) / per_row
    pw = (gw - (k - 1) * WITHIN_GAP) / k
    return [[(g * (gw + BETWEEN_GAP) + p * (pw + WITHIN_GAP), g * (gw + BETWEEN_GAP) + p * (pw + WITHIN_GAP) + pw)
             for p in range(k)] for g in range(per_row)]


def subgroups(cs):
    """A group's countries as [(subheading or None, countries)]."""
    return cs if cs and isinstance(cs[0], tuple) else [(None, cs)]


def grouped(rows, per_row, groups=GROUPS):
    """Lines of the grid: ("head", heading), ("sub", subheading) or ("panels", [rows]); each group and
    subgroup starts a new line. groups may be a subset of GROUPS; every country must still be in one of GROUPS."""
    by_name = {r[0]: r for r in rows}
    missing = set(by_name) - {c for _, cs in GROUPS for _, sub in subgroups(cs) for c in sub}
    if missing:
        raise ValueError(f"countries in no group: {sorted(missing)}")
    lines = []
    for head, cs in groups:
        parts = [(sh, [by_name[c] for c in sub if c in by_name]) for sh, sub in subgroups(cs)]
        if not any(rs for _, rs in parts):
            continue
        lines.append(("head", head))
        for sh, rs in parts:
            if rs and sh:
                lines.append(("sub", sh))
            lines += [("panels", rs[i:i + per_row]) for i in range(0, len(rs), per_row)]
    return lines


def grid_figure(lines, per_row, row_height, tick_px=0):
    """Subplots with a short row for each group or subgroup heading; returns the figure and the grid's height
    in px. Headings below panels sit tick_px lower, below the x tick labels of the panels above."""
    heights = [row_height if kind == "panels" else
               HEAD_HEIGHT + (tick_px if r and lines[r - 1][0] == "panels" else 0)
               for r, (kind, _) in enumerate(lines)]
    total = sum(heights) + ROW_GAP * (len(lines) - 1)
    fig = make_subplots(rows=len(lines), cols=per_row * SLOTS, horizontal_spacing=0.001,
                        vertical_spacing=ROW_GAP / total if len(lines) > 1 else 0, row_heights=heights)
    for r, (kind, head) in enumerate(lines, start=1):
        if kind != "panels":
            for col in range(1, per_row * SLOTS + 1):
                fig.update_xaxes(visible=False, row=r, col=col)
                fig.update_yaxes(visible=False, row=r, col=col)
            lo, hi = fig.get_subplot(r, 1).yaxis.domain
            # top of the row when nothing is above it but a heading, so the band labels below stay clear
            top = r == 1 or lines[r - 2][0] == "head"
            fig.add_annotation(text=f"<b>{head}</b>" if kind == "head" else head, x=0, y=hi if top else lo,
                               xref="paper", yref="paper", xanchor="left", yanchor="top" if top else "bottom",
                               showarrow=False, font=dict(LABEL_FONT, size=13 if kind == "head" else 12))
    return fig, total


def last_in_group(lines, r, g):
    """Whether group slot g on line r (1-based) shows x tick labels: the group's last line, or the
    line above it where the last line is short."""
    def panels(i):
        return lines[i - 1][1] if 1 <= i <= len(lines) and lines[i - 1][0] == "panels" else None
    nxt = panels(r + 1)
    if nxt is None:
        return True
    return panels(r + 2) is None and g >= len(nxt)


def facet(rows, change=False, per_row=GROUPS_PER_ROW, row_height=ROW_HEIGHT, title=None):
    years = [int(y) for _, _, _, d in rows for y in d.year]
    axis = period_axis(min(years), max(years))
    lines = grouped(rows, per_row) if per_row > 1 else [("panels", rows)]
    fig, plot_px = grid_figure(lines, per_row, row_height, tick_px=18)
    first = next(i for i, (k, _) in enumerate(lines, start=1) if k == "panels")
    for r, (kind, line) in enumerate(lines, start=1):
        if kind != "panels":
            continue
        for g, (country, _, levels, d) in enumerate(line):
            if change:
                d, base_years = add_change(d)
            doms = group_domains(len(levels), per_row)[g]
            for p in range(SLOTS):
                col = g * SLOTS + p + 1
                if p >= len(levels):
                    fig.update_xaxes(visible=False, row=r, col=col)
                    fig.update_yaxes(visible=False, row=r, col=col)
                    continue
                fig.update_xaxes(domain=list(doms[p]), row=r, col=col)
                lv = levels[p]
                for y, s in d[d.level == lv].groupby("year"):
                    s = s.sort_values("x")
                    val = "%{customdata:+.0%} vs " + base_years if change else "%{y:.0f} per 1,000"
                    fig.add_trace(go.Scatter(
                        x=s.x, y=s.rate, mode="lines", line=dict(width=1, color=color(int(y), axis)),
                        customdata=s.rate - 1 if change else None, showlegend=False,
                        hovertemplate=f"{country}, {US_FULL.get(lv, lv)}<br>{int(y)}, age %{{x}}<br>{val}<extra></extra>",
                    ), row=r, col=col)
                if p == 0 and per_row > 1:
                    fig.add_annotation(text=f"<b>{country}</b>", x=0.05, y=0.97, xref="x domain", yref="y domain",
                                       xanchor="left", yanchor="top", showarrow=False, font=LABEL_FONT, row=r, col=col)
                if r == first:  # level names head the top row
                    fig.add_annotation(text=US_FULL.get(lv, lv) if per_row == 1 else lv, x=0.5, y=1.0, xref="x domain", yref="y domain", yanchor="bottom",
                                       showarrow=False, font=dict(LABEL_FONT, size=12), row=r, col=col)
                last = last_in_group(lines, r, g)
                fig.update_xaxes(range=[18, 44], tickvals=[25, 40] if per_row > 1 else [20, 30, 40], tickangle=0,
                                 showticklabels=last, title_text="Age" if per_row == 1 else None, row=r, col=col)
                if change:
                    fig.update_yaxes(type="log", range=[math.log10(v) for v in CHANGE_RANGE], tickvals=CHANGE_TICKS,
                                     ticktext=[f"{t - 1:+.0%}" if t != 1 else "0%" for t in CHANGE_TICKS],
                                     showticklabels=col == 1, row=r, col=col)
                else:
                    fig.update_yaxes(range=list(RATE_RANGE), dtick=100, showticklabels=col == 1, row=r, col=col)
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", showlegend=False,
                             marker=dict(colorscale=PERIOD_COLORSCALE, cmin=axis[0], cmax=axis[1], color=[axis[0]],
                                         showscale=True, colorbar=dict(title="Year", len=min(1, 600 / plot_px),
                                                                       y=1, yanchor="top"))), row=first, col=1)
    title = title or ("Change in birth rate by age and education since each country's first three years (log scale)"
                      if change else "Birth rate by age and education, births per 1,000 women")
    fig.update_layout(template="plotly_white", title=title, height=plot_px + 130, showlegend=False,
                      margin=dict(l=50, r=80, t=90, b=50 if per_row == 1 else 40))
    return fig


def by_band(d):
    """Rates by 5-year age band; single years of age (US) averaged within the band."""
    return d[d.band.isin(BAND_SLOT)].groupby(["level", "band", "year"]).rate.mean().reset_index()


# US lines use the four-level colours, so high school shares Middle's colour and some college has its own.
LEGEND = [("Low (US less than high school)", "Low"), ("Middle (US high school)", "Middle"),
          ("US some college", "Some coll."), ("High (US bachelor's or more)", "High")]


def year_facet(rows, per_row=GROUPS_PER_ROW, row_height=ROW_HEIGHT, log=False, groups=GROUPS, share=False):
    """Birth rate by year: a group of panels per country, one per age band, a line per education level;
    log=True puts the rate on a log axis; share=True plots rows from load_shares (% of women)."""
    years = [int(y) for _, _, _, d in rows for y in d.year]
    lines = grouped(rows, per_row, groups)
    fig, plot_px = grid_figure(lines, per_row, row_height, tick_px=36)
    first = next(i for i, (k, _) in enumerate(lines, start=1) if k == "panels")
    has_us = any(c == "United States" for k, line in lines if k == "panels" for c, *_ in line)
    legend = LEGEND if has_us else [(lv, lv) for lv in LEVELS3]
    for lab, lv in legend:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=lab,
                                 line=dict(color=LEVEL_COLORS[lv], width=2)), row=first, col=1)
    for r, (kind, line) in enumerate(lines, start=1):
        if kind != "panels":
            continue
        for g, (country, _, levels, d) in enumerate(line):
            b = by_band(d)
            doms = group_domains(len(BANDS), per_row)[g]
            for p in range(SLOTS):
                col = g * SLOTS + p + 1
                fig.update_xaxes(domain=list(doms[p]), row=r, col=col)
                sel = b[b.band.map(BAND_SLOT) == p]
                for lv in levels:
                    s = sel[sel.level == lv].sort_values("year")
                    if s.empty:
                        continue
                    band = s.band.iloc[0].replace("-", "–")
                    fig.add_trace(go.Scatter(
                        x=s.year, y=s.rate, mode="lines", showlegend=False,
                        line=dict(width=1.5, color=LEVEL_COLORS[lv]),
                        hovertemplate=f"{country}, {US_FULL.get(lv, lv)}, age {band}"
                                      "<br>%{x}: %{y:.0f}" + ("% of women" if share else " per 1,000")
                                      + "<extra></extra>",
                    ), row=r, col=col)
                if p == 2 and (b.band == "30-39").any():
                    fig.add_annotation(text="30–39", x=0.95, y=0.97, xref="x domain", yref="y domain",
                                       xanchor="right", yanchor="top", showarrow=False,
                                       font=dict(LABEL_FONT, size=11), row=r, col=col)
                if p == 0:
                    fig.add_annotation(text=f"<b>{country}</b>", x=0.05, y=0.97, xref="x domain", yref="y domain",
                                       xanchor="left", yanchor="top", showarrow=False, font=LABEL_FONT, row=r, col=col)
                if r == first:
                    fig.add_annotation(text=BANDS[p].replace("-", "–"), x=0.5, y=1.0, xref="x domain",
                                       yref="y domain", yanchor="bottom", showarrow=False,
                                       font=dict(LABEL_FONT, size=12), row=r, col=col)
                last = last_in_group(lines, r, g)
                fig.update_xaxes(range=[min(years) - 0.5, max(years) + 0.5], tickvals=[2010, 2015, 2020],
                                 tickangle=-90, showticklabels=last, row=r, col=col)
                if share:
                    fig.update_yaxes(range=[0, 100], tickvals=[0, 25, 50, 75, 100], ticksuffix="%",
                                     showticklabels=col == 1, row=r, col=col)
                elif log:
                    fig.update_yaxes(type="log", range=[math.log10(v) for v in LOG_RATE_RANGE],
                                     tickvals=LOG_RATE_TICKS, showticklabels=col == 1, row=r, col=col)
                else:
                    fig.update_yaxes(range=list(RATE_RANGE), dtick=100, showticklabels=col == 1, row=r, col=col)
    height = plot_px + 170
    fig.update_layout(template="plotly_white", height=height,
                      title=dict(text="Share of women in each education group, by year and age" if share else
                                 "Birth rate by year, age and education, births per 1,000 women" + (" (log scale)" if log else ""),
                                 y=1 - 25 / height, yref="container"),
                      legend=dict(orientation="h", x=0, xanchor="left", y=1 - 50 / height, yref="container",
                                  yanchor="top"),
                      margin=dict(l=50, r=30, t=110, b=60))
    return fig


def us_lexis(us):
    """US birth rate by birth year (x) and age (y), a panel per education level, on equal axis scales so
    survey years run down 45-degree diagonals. Years between surveys are interpolated at each age."""
    _, _, levels, d = us
    step, top = 25, 250
    n = top // step
    cols = pc.sample_colorscale("Viridis", [i / (n - 1) for i in range(n)])
    scale = [[v, c] for i, c in enumerate(cols) for v in (i / n, (i + 1) / n)]  # flat steps, edges as contours
    key_row = len(levels) + 1
    fig = make_subplots(rows=key_row, cols=1, row_heights=[1] * len(levels) + [0.06], vertical_spacing=0.05)
    surveys = sorted(d.year.unique())
    years = range(surveys[0], surveys[-1] + 1)
    ages = (int(d.x.min()), int(d.x.max()))
    x_range = [years[0] - ages[1] - 0.5, years[-1] - ages[0] + 0.5]
    y_range = [ages[0] - 0.5, ages[1] + 0.5]
    for i, lv in enumerate(levels):
        row, col, k = i + 1, 1, i + 1 if i else ""
        g = d[d.level == lv].pivot(index="x", columns="year", values="rate").reindex(columns=years)
        g = g.interpolate(axis=1, limit_area="inside").rename_axis(columns="year")
        g = g.stack().rename("rate").reset_index().assign(born=lambda t: t.year - t.x)
        z = g.pivot(index="x", columns="born", values="rate")
        text = [[f"{b + a}" + ("" if b + a in surveys else " (between surveys)") for b in z.columns] for a in z.index]
        fig.add_trace(go.Heatmap(
            x=list(z.columns), y=list(z.index), z=z.round(1).astype(object).where(z.notna(), None).values.tolist(),
            customdata=text, hoverongaps=False, coloraxis="coloraxis",
            hovertemplate=f"{US_FULL[lv]}<br>Born about %{{x}}, age %{{y}}, in %{{customdata}}"
                          "<br>%{z:.0f} per 1,000<extra></extra>"), row=row, col=col)
        for y in (2010, 2015, 2020):
            fig.add_trace(go.Scatter(x=[y - v for v in y_range], y=y_range, mode="lines", showlegend=False,
                                     hoverinfo="skip", line=dict(color="#777777", width=1.2, dash="dot")),
                          row=row, col=col)
            fig.add_annotation(x=y - y_range[1], y=y_range[1], text=str(y), showarrow=False, yanchor="bottom",
                               font=dict(size=11), row=row, col=col)
        fig.add_annotation(xref=f"x{k} domain", yref=f"y{k} domain", x=0, y=1, text=US_FULL[lv], showarrow=False,
                           xanchor="left", yanchor="bottom", yshift=14, font=dict(LABEL_FONT, size=12))
        fig.update_xaxes(range=x_range, dtick=10, tick0=0, constrain="domain", showgrid=False,
                         title_text="Birth year" if row == len(levels) else None, row=row, col=col)
        fig.update_yaxes(range=y_range, dtick=10, tick0=0, constrain="domain", showgrid=False, scaleanchor=f"x{k}",
                         title_text="Age", row=row, col=col)
    # The key is a heatmap, not a colorbar, so dark-mode browser extensions treat both alike.
    fig.add_trace(go.Heatmap(x=[step * (i + 0.5) for i in range(n)], y=[0], z=[[step * (i + 0.5) for i in range(n)]],
                             coloraxis="coloraxis", hoverinfo="skip"), row=key_row, col=1)
    fig.update_xaxes(range=[0, top], dtick=step, title_text="Births per 1,000 women", row=key_row, col=1)
    fig.update_yaxes(visible=False, row=key_row, col=1)
    fig.update_layout(template="plotly_white", height=1400, hovermode="closest",
                      coloraxis=dict(colorscale=scale, cmin=0, cmax=top, showscale=False),
                      title="Birth rate by birth year, age and education,<br>United States, women not in school",
                      margin=dict(l=50, r=15, t=110, b=50))
    return fig


def main():
    rows = load()
    shares = load_shares()
    us, rest = rows[0], rows[1:]
    us_title = "United States, births per 1,000 women not in school"
    figs = {
        "education_curves_facet.html": facet(rest),
        "education_curves_facet_change.html": facet(rest, change=True),
        "education_curves_us.html": facet([us], per_row=1, row_height=300,
                                          title=f"Birth rate by age and education, {us_title}"),
    }
    figs["education_lexis_us_birth.html"] = us_lexis(us)
    # by year: a chart per set of groups
    for suffix, groups in [("", GROUPS[:1]), ("_latam", GROUPS[1:2]), ("_other", GROUPS[2:])]:
        figs[f"education_by_year_facet{suffix}.html"] = year_facet(rows, groups=groups)
        figs[f"education_by_year_facet{suffix}_log.html"] = year_facet(rows, log=True, groups=groups)
        figs[f"education_share_facet{suffix}.html"] = year_facet(shares, groups=groups, share=True)
    out = outputs_dir("eurostat")
    for name, fig in figs.items():
        # fixedrange: no zoom/pan, so no axis drag zones (an up-down resize cursor on hover)
        fig.update_xaxes(fixedrange=True)
        fig.update_yaxes(fixedrange=True)
        write_html(fig, out / name, height=f"{fig.layout.height}px")
    print(f"{len(rest)} countries plus the US")


if __name__ == "__main__":
    main()
