"""US birth rates by women's education, from analysis/ACS/outputs/acs_births_by_education.csv
(written by acs_births_by_education.py).

Rates are weighted births in the past 12 months per woman, by single year of age. "Births per
woman, ages 25-44" is the sum of the single-year rates over 25-44 (a partial TFR). Ages under 25
are shown for all women only, since many are still in education. Series start in 2008 for context;
changes are measured from START (2010).

Writes analysis/ACS/outputs/:
  fertility_by_education_us_trend.html    births per woman 25-44 by education, by year
  fertility_by_education_us_age.html      % change in rate by 5-year age group, 2010 vs last year
  fertility_by_education_us_18_44.html    births per woman 18-44, women not enrolled in school, by
                                          education and year
  fertility_by_education_us_share.html    share of women 25-29 by education, by year
  fertility_by_education_us_ages.html     births per woman at 15-24 and 25-44, all women, by year
  fertility_by_education_us_curves.csv    birth rate by single year of age (3-year moving average),
                                          women not enrolled in school
  fertility_by_education_us_20_24.html     birth rate at 20-24 by education (not enrolled) and for
                                          enrolled women, by year
  fertility_by_education_us.csv           the numbers behind them
"""

import pandas as pd
import plotly.graph_objects as go

from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID, EDU_UPPER_MID, age_color
from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("ACS")
EDU = [  # low to high, fixed colors
    ("Less than high school", EDU_LOW),
    ("High school", EDU_LOWER_MID),
    ("Some college", EDU_UPPER_MID),
    ("Bachelor's or more", EDU_HIGH),
]
START = 2010  # base year for changes
ALL = ("All women", "#6b6b6b")
AGE_GROUPS = [(25, 29), (30, 34), (35, 39), (40, 44)]
LAYOUT = dict(
    template="plotly_white",
    legend=dict(orientation="h", x=0, y=1.02, xanchor="left", yanchor="bottom"),
    margin=dict(l=60, r=20, t=125, b=50),
    title_y=0.98, title_yanchor="top",
    hovermode="x unified",
)


def load():
    d = pd.read_csv(OUT / "acs_births_by_education.csv")
    return d


def partial_tfr(d, lo, hi, by):
    """Sum of single-year rates over ages lo..hi, by `by` (plus year)."""
    q = d[d.age.between(lo, hi)].groupby(["year", "age"] + by)[["births", "women"]].sum()
    return (q.births / q.women).groupby(["year"] + by).sum()


def education_share(d, lo, hi):
    w = d[d.age.between(lo, hi)].groupby(["year", "education"]).women.sum().unstack()
    return w.div(w.sum(axis=1), axis=0)[[e for e, _ in EDU]] * 100


def tables(d):
    by_edu = partial_tfr(d, 25, 44, ["education"]).unstack()[[e for e, _ in EDU]]
    by_edu["All women"] = partial_tfr(d, 25, 44, [])
    ages = pd.DataFrame({"15-24": partial_tfr(d, 15, 24, []), "25-44": partial_tfr(d, 25, 44, [])})
    share, share_25_29 = education_share(d, 25, 44), education_share(d, 25, 29)
    first, last = START, d.year.max()
    rows = []
    for lo, hi in AGE_GROUPS:
        g = d[d.age.between(lo, hi)].groupby(["year", "education"])[["births", "women"]].sum()
        r = (g.births / g.women).unstack()
        for e, _ in EDU:
            rows.append(dict(age=f"{lo}-{hi}", education=e, rate_first=r.loc[first, e] * 1000,
                             rate_last=r.loc[last, e] * 1000,
                             change=(r.loc[last, e] / r.loc[first, e] - 1) * 100))
    by_age = pd.DataFrame(rows)
    return by_edu, ages, share, share_25_29, by_age, first, last


def decompose(d, first, last, lo, hi):
    """Change in births per woman lo-hi split into within-group rate change and composition,
    by single year of age (average-weights / Kitagawa)."""
    within = comp = 0.0
    for age in range(lo, hi + 1):
        g = d[d.age == age].groupby(["year", "education"])[["births", "women"]].sum()
        r = (g.births / g.women).unstack()
        s = g.women.unstack()
        s = s.div(s.sum(axis=1), axis=0)
        within += ((r.loc[last] - r.loc[first]) * (s.loc[last] + s.loc[first]) / 2).sum()
        comp += ((s.loc[last] - s.loc[first]) * (r.loc[last] + r.loc[first]) / 2).sum()
    return within, comp


def line_chart(table, series, title, ytitle, fmt, dash_last=False):
    fig = go.Figure()
    for name, color in series:
        dash = "dash" if dash_last and name == series[-1][0] else "solid"
        fig.add_trace(go.Scatter(
            x=table.index, y=table[name], name=name, mode="lines+markers",
            line=dict(color=color, width=2, dash=dash), marker=dict(size=8),
            hovertemplate=f"{name}: %{{y:{fmt}}}<extra></extra>",
        ))
    fig.update_layout(title=title, yaxis_title=ytitle, xaxis_title=None, **LAYOUT)
    fig.update_xaxes(tickmode="array", tickvals=list(table.index))
    return fig


def age_chart(by_age, first, last):
    fig = go.Figure()
    for e, color in EDU:
        s = by_age[by_age.education == e]
        fig.add_trace(go.Bar(
            x=s.age, y=s.change, name=e, marker_color=color,
            customdata=s[["rate_first", "rate_last"]],
            hovertemplate=(f"{e}: %{{y:+.0f}}%<br>%{{customdata[0]:.0f}} → %{{customdata[1]:.0f}} "
                           "births per 1,000 women<extra></extra>"),
        ))
    fig.add_hline(y=0, line=dict(color="#6b6b6b", width=1))
    lay = {k: v for k, v in LAYOUT.items() if k != "hovermode"}
    fig.update_layout(title=f"Change in US birth rate by age and education, {first} to {last}",
                      yaxis_title="Change in birth rate (%)", xaxis_title="Age",
                      barmode="group", bargap=0.25, bargroupgap=0.08, **lay)
    fig.update_yaxes(ticksuffix="%")
    return fig


def curves(d):
    """Births per 1,000 women not enrolled in school, by single year of age 18-44, 3-year
    centred moving average of births and women."""
    q = d[~d.enrolled & d.age.between(17, 45)].groupby(["year", "education", "age"])[["births", "women"]].sum()
    out = []
    for (y, e), g in q.groupby(level=[0, 1]):
        g = g.droplevel([0, 1]).reindex(range(17, 46)).fillna(0)
        r = g.births.rolling(3, center=True).sum() / g.women.rolling(3, center=True).sum() * 1000
        out.append(pd.DataFrame({"year": y, "education": e, "age": r.index, "rate": r.values}))
    c = pd.concat(out)
    return c[c.age.between(18, 44)]


def young(d):
    """Births per 1,000 women aged 20-24: not enrolled by education, and all enrolled women."""
    q = d[d.age.between(20, 24)]
    g = q[~q.enrolled].groupby(["year", "education"])[["births", "women"]].sum()
    t = (g.births / g.women * 1000).unstack()[[e for e, _ in EDU]]
    en = q[q.enrolled].groupby("year")[["births", "women"]].sum()
    t["Enrolled in school"] = en.births / en.women * 1000
    al = q.groupby("year")[["births", "women"]].sum()
    t["All women"] = al.births / al.women * 1000
    share = q.groupby(["year", "enrolled"]).women.sum().unstack()
    t["Share enrolled (%)"] = share[True] / share.sum(axis=1) * 100
    return t


def main():
    d = load()
    by_edu, ages, share, share_25_29, by_age, first, last = tables(d)
    out_of_school = partial_tfr(d[~d.enrolled], 18, 44, ["education"]).unstack()[[e for e, _ in EDU]]
    print(by_edu.round(3).to_string())
    print(ages.round(3).to_string())
    print(share.round(1).to_string())
    print(by_age.round(1).to_string())
    print(share_25_29.round(1).to_string())
    print(out_of_school.round(3).to_string())
    print(((out_of_school.loc[last] / out_of_school.loc[first] - 1) * 100).round(1).to_string())
    for lo, hi in [(20, 24), (25, 29), (25, 44)]:
        within, comp = decompose(d, first, last, lo, hi)
        print(f"{lo}-{hi} change {first}-{last}: {within + comp:+.3f} = within {within:+.3f} "
              f"+ composition {comp:+.3f}")

    out = by_edu.round(3).join(share.round(1).add_prefix("share_")).join(ages.round(3).add_prefix("all_"))
    out = out.join(share_25_29.round(1).add_prefix("share_25_29_")).join(out_of_school.round(3).add_prefix("18_44_out_of_school_"))
    out.to_csv(OUT / "fertility_by_education_us.csv")
    by_age.round(2).to_csv(OUT / "fertility_by_education_us_age.csv", index=False)

    write_html(line_chart(by_edu, EDU + [ALL], "US births per woman at ages 25-44, by education",
                          "Births per woman, ages 25-44", ".2f", dash_last=True),
               OUT / "fertility_by_education_us_trend.html")
    write_html(age_chart(by_age, first, last), OUT / "fertility_by_education_us_age.html")
    write_html(line_chart(out_of_school, EDU,
                          "US births per woman at ages 18-44, women not in school, by education",
                          "Births per woman, ages 18-44", ".2f"),
               OUT / "fertility_by_education_us_18_44.html")
    write_html(line_chart(share_25_29, EDU, "Education of US women aged 25-29",
                          "Share of women 25-29 (%)", ".1f"),
               OUT / "fertility_by_education_us_share.html")
    curves(d).round(1).to_csv(OUT / "fertility_by_education_us_curves.csv", index=False)
    y = young(d)
    print(y.round(1).to_string())
    y.round(1).to_csv(OUT / "fertility_by_education_us_20_24.csv")
    write_html(line_chart(y, EDU + [("Enrolled in school", "#9b59b6"), ALL],
                          "US births per 1,000 women aged 20-24, by education and enrolment",
                          "Births per 1,000 women aged 20-24", ".0f", dash_last=True),
               OUT / "fertility_by_education_us_20_24.html")
    write_html(line_chart(ages, [(a, age_color(a)) for a in ("15-24", "25-44")],
                          "US births per woman under and over 25, all women",
                          "Births per woman in the age range", ".2f"),
               OUT / "fertility_by_education_us_ages.html")


if __name__ == "__main__":
    main()
