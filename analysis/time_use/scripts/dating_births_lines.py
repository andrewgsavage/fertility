"""US births, couples and teenage dating by birth year, as lines, a panel per measure on one birth-year axis.

One chart for women with a high school diploma, one for some college and one for all US women,
each on a linear and a log scale:
  births per 1,000 and % living with a spouse or partner, by education for women not in school (ACS; smoothed as in
    dating_births_lexis.py; couples from analysis/ACS/outputs/coupling_by_education_age_us.csv)
  % of school students who go on dates, not split by later education, smoothed over years only
  some college only: hours a week that students entering college spent with friends and at parties in their
    last school year (intermediate/twenge_2019_table1.csv, unsmoothed; averages before 2010 at the middle of
    the period)
All women, in school or not: every year from 2008 (acs_births_by_union.csv) and 2006-2007 from the file by education.
Each line is one age, labelled on the line. Dots mark where a line passes 2008, and
diamonds where a couples line passes 2019, when the ACS relationship question changed. On the log charts
every panel has the same height per log unit, so equal percentage changes have equal slopes. The panels cover the
same ratio, except the hours one, which needs a wider ratio and is taller to match.

A last chart has couples alone, by education and for all US women.

Outputs: births_dating_lines_{high_school,some_college,all_women}{,_log}.html, couples_by_birth_year_us.html.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dating_births_lexis import X, births, dating_by_grade, refine, smooth
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plotting import write_html

COLOURS = {14: "#7b3294", 16: "#c2559d", 18: "#e08214", 20: "#d7301f", 22: "#b8860b", 25: "#1b7837",
           "with friends": "#01665e", "at parties": "#8c510a"}
MARKS = {  # calendar years marked on the lines: legend text and marker
    2008: ("in 2008", dict(size=10, color="white", line=dict(color="#333", width=2))),
    2019: ("in 2019, survey question changed", dict(size=11, symbol="diamond", color="#333")),
}
COUPLED = "% in a couple"  # hover unit of the couples panels, the only ones with the 2019 mark
BORN = 1993  # birth year marked with a vertical line in every panel
OLDER, SCHOOL = (20, 22, 25), (14, 16, 18)
HOURS = {"Socialize with friends": "with friends", "Go to parties": "at parties"}  # table 1 name: label
LEVELS = {"High school": "women with a high school diploma", "Some college": "women with some college"}
ALL = "All women"
HOURS_TITLE = "Hours a week, students entering college"


def surface(rate):
    """Rates by age and year (a Series): years between surveys interpolated, smoothed, by birth year."""
    g = rate.unstack().loc[18:44]
    g = g.reindex(columns=range(g.columns.min(), g.columns.max() + 1)).interpolate(axis=1, limit_area="inside")
    return refine(smooth(smooth(g.values, 1, 0), 1.5, 1), list(g.index), list(g.columns))


def all_women():
    """Counts for all US women by age and year."""
    late = pd.read_csv(outputs_dir("ACS") / "acs_births_by_union.csv")
    early = pd.read_csv(outputs_dir("ACS") / "coupling_by_education_age_us.csv")
    d = pd.concat([early[early.year < late.year.min()], late])
    return d.groupby(["age", "year"])[["women", "coupled", "births_coupled", "births_uncoupled"]].sum()


def couples(level):
    """% living with a spouse or partner: all US women, or women not in school with one level of education."""
    if level == ALL:
        d = all_women()
    else:
        d = pd.read_csv(outputs_dir("ACS") / "coupling_by_education_age_us.csv")
        d = d[(d.education == level) & ~d.enrolled].set_index(["age", "year"])
    return surface(d.coupled / d.women * 100)


def birth_rates(level):
    if level != ALL:
        return births(level)
    d = all_women()
    return surface((d.births_coupled + d.births_uncoupled) / d.women * 1000)


def college_hours():
    """Hours a week in the last year at school, students entering college; born = survey year - 18."""
    t = pd.read_csv(intermediate_dir("time_use") / "twenge_2019_table1.csv")
    t = t[(t.grade == "College") & t.activity.isin(HOURS)].drop(columns=["unit", "grade"])
    t = t.melt(id_vars="activity", var_name="text", value_name="value").dropna()
    year = t.text.map(lambda p: sum(map(int, p.split("-"))) / len(p.split("-")))
    return t.assign(age=t.activity.map(HOURS), born=year - 18, text=t.text.str.replace("-", "–"))


def dates():
    d = dating_by_grade().stack().rename("value").rename_axis(["age", "year"]).reset_index()
    return d.assign(born=d.year - d.age, text=d.year.astype(str))


def panel(title, d, lines, unit, span):
    """One panel: its data cut to the lines and birth years shown, and the linear y range."""
    return dict(title=title, d=d[d.age.isin(lines) & d.born.between(*X)], lines=lines, unit=unit, span=span)


def log_ranges(charts):
    """Give each panel a log range centred on its measure's data in these charts, all with the same ratio from
    bottom to top except the hours panel, which has its own; height is in proportion, so slopes compare."""
    ends = {}
    for p in [p for panels in charts for p in panels]:
        lo, hi = ends.get(p["title"], (np.inf, 0))
        ends[p["title"]] = min(lo, p["d"].value.min()), max(hi, p["d"].value.max())
    half = {k: np.log10(hi / lo) / 2 + 0.05 for k, (lo, hi) in ends.items()}
    common = max(v for k, v in half.items() if k != HOURS_TITLE)
    half = {k: v if k == HOURS_TITLE else common for k, v in half.items()}
    return [[p | dict(log=[np.log10(lo * hi) / 2 + side * half[p["title"]] for side in (-1, 1)],
                      height=1.2 * half[p["title"]] / common)
             for p in panels for lo, hi in [ends[p["title"]]]] for panels in charts]


def main():
    dating = panel("% of school students who go on dates", dates(), SCHOOL, "% go on dates", (25, 90))
    couple = {k: couples(k) for k in (*LEVELS, ALL)}
    shared = {k: [panel("% of women living with a spouse or partner", couple[k], OLDER, COUPLED, (0, 55)),
                  panel("Births per 1,000 women", birth_rates(k), OLDER, " births per 1,000",
                        (20, 120) if k == ALL else (40, 170)),
                  dating] for k in (*LEVELS, ALL)}
    spent = [panel(HOURS_TITLE, college_hours(), tuple(HOURS.values()), " hours a week", (0, 15))]
    # The two education groups share their log ranges, so they compare; all women have wider ones.
    logs = dict(zip((*LEVELS, ALL), log_ranges([shared["High school"], shared["Some college"] + spent])
                    + log_ranges([shared[ALL]])))
    for level, who in {**LEVELS, ALL: "all women"}.items():
        path = f"births_dating_lines_{level.lower().replace(' ', '_')}"
        title = f"US births, couples and dating by birth year:<br>{who}"
        linear = shared[level] + (spent if level == "Some college" else [])
        chart(linear, [1.5, 2, 1.5, 1.3][:len(linear)], title, f"{path}.html")
        chart(logs[level], [p["height"] for p in logs[level]], title + ", log scale", f"{path}_log.html", log=True)
    chart([panel(who[0].upper() + who[1:], couple[k], OLDER, COUPLED, (0, 55))
           for k, who in {**LEVELS, ALL: "all women"}.items()], [1.5] * 3,
          "US women living with a spouse or partner (%)", "couples_by_birth_year_us.html")


def chart(panels, heights, title, path, log=False):
    n = len(panels)
    plot = 165 * sum(heights) + 65 * (n - 1)  # px; 65 between panels
    fig = make_subplots(rows=n, cols=1, shared_xaxes=True, vertical_spacing=65 / plot, row_heights=heights,
                        subplot_titles=[p["title"] for p in panels])
    fig.update_annotations(x=0, xanchor="left", font_size=13)
    for row, p in enumerate(panels, 1):
        if log:
            fig.update_yaxes(type="log", range=p["log"], tickvals=[1.25 * 2 ** k for k in range(9)], row=row, col=1)
        else:
            fig.update_yaxes(range=p["span"], dtick=20 if p["span"][1] > 20 else 5, tick0=0, row=row, col=1)
        for line in p["lines"]:
            g = p["d"][p["d"].age == line].sort_values("born")
            hours, right = line in HOURS.values(), p["lines"] != SCHOOL
            name, digits = (line, 1) if hours else (f"age {line}", 0)
            fig.add_trace(go.Scatter(
                x=g.born, y=g.value.round(2), mode="lines+markers" if hours else "lines", showlegend=False,
                text=g.text, line=dict(color=COLOURS[line], width=3),
                hovertemplate=f"Born %{{x:.0f}}, {name}, in %{{text}}<br>%{{y:.{digits}f}}{p['unit']}<extra></extra>"),
                row=row, col=1)
            below = line == 16  # close under age 18, so its label goes below
            end = g.iloc[-1 if right else 0]  # labels at the end where the lines are furthest apart
            fig.add_annotation(x=end.born, y=np.log10(end.value) if log else end.value, text=f"<b>{name}</b>",
                               showarrow=False, xanchor="left",
                               yanchor="middle" if right else "top" if below else "bottom",
                               xshift=5 if right else 0, yshift=0 if right else -3 if below else 3,
                               font=dict(color=COLOURS[line], size=12), row=row, col=1)
            for year, (label, marker) in MARKS.items() if p["lines"] == OLDER else ():
                at = g[g.born == year - line]
                if len(at) and (year == 2008 or p["unit"] == COUPLED):
                    fig.add_trace(go.Scatter(
                        x=at.born, y=at.value, mode="markers", name=label, showlegend=row == 1 and line == 20,
                        marker=marker, hoverinfo="skip"), row=row, col=1)
    fig.add_vline(x=BORN, line=dict(color="#555", width=1.5, dash="dot"), layer="below")  # after the traces
    fig.add_annotation(x=BORN, y=1, yref="y domain", text=f"born {BORN}", showarrow=False, xanchor="left",
                       yanchor="top", xshift=4, font=dict(size=11, color="#555"))
    fig.update_xaxes(range=X, dtick=5, tick0=0, showticklabels=True)
    fig.update_xaxes(title_text="Birth year", row=n, col=1)
    height = round(plot) + 130 + 50
    fig.update_layout(
        template="plotly_white", height=height, hovermode="closest", margin=dict(l=45, r=15, t=130, b=50),
        title=dict(text=title, y=1 - 30 / height, yanchor="top"),
        legend=dict(orientation="h", x=0, xanchor="left", y=1 + 24 / plot, yanchor="bottom",
                    itemclick=False, itemdoubleclick=False))
    write_html(fig, outputs_dir("time_use") / path)
    print(path, height)


if __name__ == "__main__":
    main()
