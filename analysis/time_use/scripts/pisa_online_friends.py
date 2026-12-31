"""Days a week with friends after school by time online outside school, for the same 15-year-olds in PISA 2018, for
docs/detail/young-peoples-internet-use.md. Covers the countries that asked both optional questionnaires.

`--extract` reads the 2018 student file (see pisa_friends.py) and writes online_friends_extract.csv.gz beside it. It needs
pyreadstat, which isn't in the pixi environment; the other step doesn't.

Adjusted figures come from a weighted regression in each country of days with friends on the time bands, sex, the index of
economic, social and cultural status (ESCS) and its square, grade, and an effect for each school. Standard errors use the
80 replicate weights.

Outputs: intermediate/pisa_online_friends.csv, outputs/pisa_online_friends.html and pisa_online_friends_none.html.
"""

import sys
import tempfile
import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from pisa_friends import FILES, SRC, WEIGHTS
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plotting import write_html, y_limits_switch

NAMES = dict(IRL="Ireland", ESP="Spain", BGR="Bulgaria", SRB="Serbia", GEO="Georgia", MEX="Mexico", PAN="Panama", HKG="Hong Kong")
KEEP = ["CNT", "CNTSCHID", "CNTSTUID", "ST004D01T", "ST001D01T", "ESCS", "ST016Q01NA", "WB158Q01HA", "IC006Q01TA", "IC007Q01TA",
        "IC008Q02TA", "IC008Q04TA", "IC008Q05TA"]
BANDS = {1: "Under 1", 2: "Under 1", 3: "Under 1", 4: "1–2", 5: "2–4", 6: "4–6", 7: "Over 6"}
ORDER = ["Under 1", "1–2", "2–4", "4–6", "Over 6"]


def extract():
    import pyreadstat

    with zipfile.ZipFile(FILES[2018]) as z, tempfile.TemporaryDirectory() as tmp:
        name = next(n for n in z.namelist() if n.lower().endswith(".sav"))
        d, _ = pyreadstat.read_sav(z.extract(name, tmp), usecols=KEEP + WEIGHTS)
    d[d.CNT.isin(NAMES)].to_csv(SRC / "online_friends_extract.csv.gz", index=False)


def load():
    d = pd.read_csv(SRC / "online_friends_extract.csv.gz")
    d["days"] = d.WB158Q01HA - 1
    d["none"] = (100.0 * (d.days == 0)).where(d.days.notna())
    d["school_day"], d["weekend_day"] = d.IC006Q01TA.map(BANDS), d.IC007Q01TA.map(BANDS)
    d["girl"] = (d.ST004D01T == 1).astype(float)
    return d


def brr(values):
    """Estimate and standard error from values for the full weight and the 80 replicates (first axis)."""
    return values[0], np.sqrt(((values[1:] - values[0]) ** 2).sum(0) / (80 * 0.5**2))


def adjusted(s, outcome, band, controls=True):
    """Mean outcome in each band had the bands the same mix of sex, background, grade and schools."""
    bands = [b for b in ORDER if (s[band] == b).any()]
    x = [(s[band] == b).to_numpy(float) for b in bands[1:]]
    if controls:
        escs = s.ESCS.to_numpy()
        x += [s.girl.to_numpy(), escs, escs**2]
        x += [(s.ST001D01T == g).to_numpy(float) for g in sorted(s.ST001D01T.unique())[1:]]
    m = np.column_stack([s[outcome].to_numpy(), *x])
    school = pd.factorize(s.CNTSCHID)[0]
    n = school.max() + 1
    out = []
    for col in WEIGHTS:
        w = s[col].to_numpy()
        total = np.bincount(school, w, n)
        means = np.column_stack([np.bincount(school, w * c, n) for c in m.T]) / np.where(total > 0, total, 1)[:, None]
        r = (m - means[school]) * np.sqrt(w)[:, None]
        beta = np.r_[0, np.linalg.lstsq(r[:, 1:], r[:, 0], rcond=None)[0][: len(bands) - 1]]
        share = np.array([w[(s[band] == b).to_numpy()].sum() for b in bands]) / w.sum()
        out.append(np.average(m[:, 0], weights=w) + beta - (beta * share).sum())
    return bands, np.array(out)


def results(d, band, sample):
    rows = []
    for cnt, name in NAMES.items():
        s = d[(d.CNT == cnt)].dropna(subset=["days", band, "ESCS", "ST004D01T"])
        for outcome in ("days", "none"):
            raw = np.array([[np.average(g[outcome], weights=g[w]) for w in WEIGHTS] for g in (s[s[band] == b] for b in ORDER)]).T
            for kind, v in (("raw", raw), ("adjusted", adjusted(s, outcome, band)[1])):
                value, se = brr(v)
                gap, gap_se = brr(v[:, 4] - v[:, 1])
                for i, b in enumerate(ORDER):
                    rows.append(dict(sample=sample, band=band, country=name, outcome=outcome, kind=kind, hours=b, value=value[i], se=se[i],
                                     n=int((s[band] == b).sum()), share=100 * s.W_FSTUWT[s[band] == b].sum() / s.W_FSTUWT.sum(),
                                     top_vs_1_2=gap, top_vs_1_2_se=gap_se))
    return rows


def chart(out, outcome, title, unit, path):
    fig = make_subplots(2, 4, subplot_titles=list(NAMES.values()), horizontal_spacing=0.055, vertical_spacing=0.2)
    out = out[(out["sample"] == "all") & (out.band == "school_day") & (out.outcome == outcome)]
    for i, c in enumerate(NAMES.values()):
        for kind, label, color, dash in (("raw", "As answered", "#9aa5b1", "dot"), ("adjusted", "Adjusted", "#1f77b4", "solid")):
            g = out[(out.country == c) & (out.kind == kind)].set_index("hours").loc[ORDER]
            fig.add_trace(go.Scatter(x=["<1", *ORDER[1:4], ">6"], y=g.value, name=label, legendgroup=label, showlegend=i == 0, mode="lines+markers",
                                     marker=dict(size=6), line=dict(color=color, width=2.2, dash=dash),
                                     error_y=dict(array=1.96 * g.se, thickness=1, width=2),
                                     hovertemplate=f"{label}, %{{x}} hours: %{{y:.1f}}<extra></extra>"), i // 4 + 1, i % 4 + 1)
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01, font=dict(size=16)), height=620, hovermode="closest",
                      margin=dict(l=60, r=20, t=90, b=90), legend=dict(orientation="h", y=-0.17))
    fig.update_xaxes(type="category", tickfont=dict(size=10))
    fig.update_xaxes(title_text="Hours online a school day", title_font=dict(size=11), row=2)
    fig.update_yaxes(title_text=unit, col=1)
    y_limits_switch(fig, y=1.09)
    write_html(fig, outputs_dir("time_use") / path)


def table(out, kind, outcome, column, fmt):
    g = out[(out["sample"] == "all") & (out.band == "school_day") & (out.outcome == outcome) & (out.kind == kind)]
    g = g.pivot(index="country", columns="hours", values=column).loc[list(NAMES.values()), ORDER]
    rows = [f"| {c} | " + " | ".join(format(v, fmt) for v in r) + " |" for c, r in zip(g.index, g.to_numpy())]
    return "\n".join(["| Country | " + " | ".join(f"{b} hours" if b != "Under 1" else "Under 1 hour" for b in ORDER) + " |", "|---|" + "--:|" * 5, *rows])


def main():
    d = load()
    rows = results(d, "school_day", "all") + results(d, "weekend_day", "all")
    for name, keep in (("girls", d.girl == 1), ("boys", d.girl == 0), ("without the top answer", d.days < d.groupby("CNT").days.transform("max"))):
        rows += results(d[keep], "school_day", name)
    out = pd.DataFrame(rows).round(3)
    out.to_csv(intermediate_dir("time_use") / "pisa_online_friends.csv", index=False)
    chart(out, "days", "Days a week with friends after school, 2018", "Days a week", "pisa_online_friends.html")
    chart(out, "none", "No days a week with friends after school, 2018", "% of students", "pisa_online_friends_none.html")
    g = out[out.hours == "1–2"].assign(gap=lambda t: t.top_vs_1_2.round(2).astype(str) + " (" + t.top_vs_1_2_se.round(2).astype(str) + ")")
    print("Over 6 hours minus 1-2 hours (s.e.)")
    print(g.pivot(index=["outcome", "sample", "band", "kind"], columns="country", values="gap").to_string())


if __name__ == "__main__":
    extract() if "--extract" in sys.argv else main()
