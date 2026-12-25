"""Charts for docs/research/assessing-policy-interventions.md and docs/research/targeting-births-policy.md, from HFD.

Outputs (analysis/HFD/outputs/):
  policy_tfr_tempo_cohort.html   TFR, tempo-adjusted TFR and completed cohort fertility, four countries with large policies
  policy_cohort_change_30.html   births per woman by 30 against the 1980 cohort, with the size of policy estimates
  policy_cohort_change_40.html   the same by 40, against the 1970 cohort
  policy_parity_progression.html share of women going on to a first, second and third child, by cohort
  policy_cohort_change.csv, policy_parity_progression.csv
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.country_names import COUNTRY_NAMES, COUNTRY_REGIONS
from common.hfd import age_to_int, read_hfd
from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("HFD")
POLICIES = {"HUN": [(2011, "Tax allowance"), (2019, "Family Protection Plan")], "POL": [(2016, "Family 500+")],
            "RUS": [(2007, "Maternity capital")], "EST": [(2004, "Parental benefit"), (2017, "Large-family allowance")]}
LINES = {"SWE": "#1f77b4", "FIN": "#17becf", "NLD": "#ff7f0e", "AUT": "#8c564b", "HUN": "#2ca02c", "POL": "#d62728",
         "EST": "#9467bd", "USA": "#444444", "JPN": "#e377c2", "TWN": "#bcbd22"}
POLICY_EFFECT = (5, 12)  # % rise in births in the studies on docs/research/targeting-births-policy.md
CODES = sorted({c for codes in COUNTRY_REGIONS.values() for c in codes} | set(LINES))


def name(code):
    return COUNTRY_NAMES.get(code, code)


def tempo():
    tfr = read_hfd("tfrRR.txt", ["code", "year", "tfr", "tfr40"]).set_index(["code", "year"]).tfr
    adj = read_hfd("adjtfrRR.txt", ["code", "year", "adj"]).set_index(["code", "year"]).adj
    ccf = read_hfd("tfrVH.txt", ["code", "cohort", "ccf", "ccf40"]).merge(
        read_hfd("mabVH.txt", ["code", "cohort", "mab", "mab40"]), on=["code", "cohort"]).dropna(subset=["ccf", "mab"])
    fig = make_subplots(rows=2, cols=2, shared_yaxes=True, horizontal_spacing=0.03, vertical_spacing=0.12,
                        subplot_titles=[name(c) for c in POLICIES])
    for i, (code, policies) in enumerate(POLICIES.items()):
        row, col = i // 2 + 1, i % 2 + 1
        years = range(1985, 2025)
        # Centred three-year mean; a gap stays a gap.
        smooth = adj[code].reindex(range(1984, 2026)).rolling(3, center=True).mean().reindex(years)
        cohort = ccf[ccf.code == code]
        for label, x, y, color in [("TFR", list(years), tfr[code].reindex(years), "#d62728"),
                                   ("TFR adjusted for timing", list(years), smooth, "#1f77b4"),
                                   ("Children per woman, completed", cohort.cohort + cohort.mab, cohort.ccf, "#444444")]:
            fig.add_scatter(x=x, y=y, mode="lines", name=label, legendgroup=label, showlegend=i == 0,
                            line=dict(color=color, width=2), row=row, col=col,
                            hovertemplate="%{x:.0f}: %{y:.2f}<extra>" + label + "</extra>")
        for j, (year, label) in enumerate(policies):
            fig.add_vline(x=year, line=dict(color="#999", width=1, dash="dot"), row=row, col=col)
            fig.add_annotation(x=year, y=2.42 - 0.11 * j, text=label, showarrow=False, xanchor="right", xshift=-3,
                               font=dict(size=11, color="#666"), row=row, col=col)
        fig.update_xaxes(range=[1985, 2025], dtick=10, tick0=1990, row=row, col=col)
        fig.update_yaxes(range=[1.0, 2.5], dtick=0.5, tickformat=".1f", row=row, col=col)
    fig.update_layout(template="plotly_white", height=620, margin=dict(t=110, l=50, r=20, b=40),
                      title=dict(text="Children per woman: yearly rate, adjusted rate and completed", y=1, yref="container",
                                 yanchor="top", pad=dict(t=14)),
                      legend=dict(orientation="h", x=0, xanchor="left", yref="container", y=1 - 45 / 620, yanchor="top"))
    write_html(fig, OUT / "policy_tfr_tempo_cohort.html", height="620px")


def cohort_change():
    c = read_hfd("ccfrVH.txt", ["code", "cohort", "age", "births"])
    c["age"] = age_to_int(c["age"])
    rows = []
    for age, base, first in ((30, 1980, 1970), (40, 1970, 1960)):
        p = c[(c.age == age) & c.code.isin(CODES)].pivot(index="cohort", columns="code", values="births")
        change = (p / p.loc[base] - 1).loc[first:].dropna(axis=1, how="all")
        rows.append(change.stack().rename("change").reset_index().assign(age=age))
        fig = go.Figure()
        lo, hi = POLICY_EFFECT
        fig.add_scatter(x=[first, 1995, 1995, first], y=[-lo / 100, -lo / 100, -hi / 100, -hi / 100], fill="toself",
                        mode="lines", line=dict(width=0), fillcolor="rgba(120,120,120,0.25)", hoverinfo="skip",
                        name=f"Size of policy effects ({lo}–{hi}%)")
        for code, color in LINES.items():
            if code in change:
                s = change[code].dropna()
                fig.add_scatter(x=s.index, y=s, mode="lines", name=name(code), line=dict(color=color, width=2),
                                hovertemplate="born %{x}: %{y:+.0%}<extra>" + name(code) + "</extra>")
        fig.add_hline(y=0, line=dict(color="#666", width=1))
        last = int(change[[k for k in LINES if k in change]].dropna(how="all").index.max())
        fig.update_xaxes(title="Year of birth", range=[first, last + 0.5])
        fig.update_yaxes(tickformat="+.0%")
        fig.update_layout(template="plotly_white", height=480, margin=dict(t=60, l=60, r=20, b=50),
                          title=f"Births per woman by age {age}, against women born in {base}")
        write_html(fig, OUT / f"policy_cohort_change_{age}.html", height="480px")
    out = pd.concat(rows)
    out.round(4).to_csv(OUT / "policy_cohort_change.csv", index=False)
    return out


def progression():
    p = read_hfd("pprVHbo.txt", ["code", "cohort", "first", "second", "third", "fourth"]).dropna(subset=["first"])
    p = p[p.code.isin(CODES)]
    p.to_csv(OUT / "policy_parity_progression.csv", index=False)
    panels = {"first": "First child", "second": "Second, after one",
              "third": "Third, after two"}
    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.02, subplot_titles=list(panels.values()))
    for j, key in enumerate(panels):
        for code, color in LINES.items():
            s = p[(p.code == code) & (p.cohort >= 1940)]
            if len(s):
                fig.add_scatter(x=s.cohort, y=s[key], mode="lines", name=name(code), legendgroup=code, showlegend=j == 0,
                                line=dict(color=color, width=2), row=1, col=j + 1,
                                hovertemplate="born %{x}: %{y:.0%}<extra>" + name(code) + "</extra>")
        fig.update_xaxes(title="Year of birth", range=[1940, 1976], dtick=10, tick0=1940, row=1, col=j + 1)
    fig.update_yaxes(range=[0, 1], dtick=0.2, tickformat=".0%")
    fig.update_layout(template="plotly_white", height=440, margin=dict(t=70, l=50, r=20, b=50),
                      legend=dict(orientation="h", x=0, y=-0.2, yanchor="top"),
                      title="Share of women who go on to the next child")
    write_html(fig, OUT / "policy_parity_progression.html", height="440px")
    return p


if __name__ == "__main__":
    tempo()
    change = cohort_change()
    for age in (30, 40):
        t = change[change.age == age].pivot(index="code", columns="cohort", values="change")
        print(age, t.iloc[:, -16:].round(3).to_string())
    p = progression()
    print(p.sort_values("cohort").groupby("code").tail(1).describe().to_string())
