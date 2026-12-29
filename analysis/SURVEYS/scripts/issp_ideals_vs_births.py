"""Did births fall more where young adults' ideals and attitudes shifted more? 25 high-income countries.

Change 2012-2022 in three ISSP answers (see issp_ideals.py) against the change in total fertility rate 2012-2023,
UN WPP 2024 (data_dir("UN")/WPP2024_Demographic_Indicators_Medium.csv.gz). p values are from permutations.
"Within groups" takes out the mean of Eastern Europe and of the other countries.
Outputs: research/data/survey_issp_vs_births.csv, analysis/SURVEYS/outputs/issp_ideals_vs_births.html
"""

import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from issp_ideals import LOWER, NAMES

from common.countries import COUNTRIES
from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

EAST = ["Bulgaria", "Croatia", "Czech Republic", "Hungary", "Lithuania", "Poland", "Russia", "Slovakia", "Slovenia"]
LABEL_AT = {c: at for at, names in {
    "bottom center": ["France", "Slovenia", "Croatia", "Lithuania", "Russia", "Taiwan", "Sweden"],
    "middle left": ["Netherlands", "United States"],
    "middle right": ["Iceland", "Poland", "Israel", "Japan"]}.items() for c in names}
MEASURES = {  # label: (variable, answer -> value, ages)
    "ideal is no children, 18-34": ("v29", lambda s: 100.0 * (s == 0), (18, 34)),
    "ideal is no children, 50+": ("v29", lambda s: 100.0 * (s == 0), (50, 120)),
    "mean ideal, 18-34": ("v29", lambda s: s.clip(upper=7) * 1.0, (18, 34)),
    "children interfere with parents' freedom, 18-34": ("v31", lambda s: 100.0 * (s <= 2), (18, 34)),
}


def corr(x, y, rng, reps=10000):
    """Pearson r and its two-sided permutation p."""
    x, y = (np.asarray(v, float) for v in (x, y))
    xs, ys = (x - x.mean()) / x.std(), (y - y.mean()) / y.std()
    r = (xs * ys).mean()
    perm = np.argsort(rng.random((reps, len(x))), axis=1)
    return r, (np.abs((ys[perm] * xs).mean(1)) >= abs(r) - 1e-12).mean()


def births():
    iso = {n: next(i for i, (_, names) in COUNTRIES.items() if n in names) for n in NAMES.values() if n not in LOWER}
    d = pd.read_csv(data_dir("UN") / "WPP2024_Demographic_Indicators_Medium.csv.gz",
                    usecols=["ISO3_code", "Time", "TFR"], low_memory=False)
    d = d[d.ISO3_code.isin(iso.values())].pivot_table(index="ISO3_code", columns="Time", values="TFR")
    return pd.Series({n: 100 * (d.loc[i, 2023] / d.loc[i, 2012] - 1) for n, i in iso.items()}, name="births")


def main():
    with zipfile.ZipFile(data_dir("SURVEYS") / "issp" / "ZA8795_v1-0-0.dta.zip") as f, f.open("ZA8795_v1-0-0.dta") as s:
        d = pd.read_stata(s, convert_categoricals=False, columns=["year", "country", "v29", "v31", "AGE", "WEIGHT"])
    d = d[d.year.isin([2012, 2022])].assign(name=lambda q: q.country.map(NAMES)).dropna(subset=["name"])
    tfr, rng, rows, change = births(), np.random.default_rng(1), [], {}
    for label, (var, fn, (lo, hi)) in MEASURES.items():
        q = d[d.AGE.between(lo, hi) & (d[var] >= 0)]
        q = q.assign(k=fn(q[var]) * q.WEIGHT).groupby(["name", "year"])[["k", "WEIGHT"]].sum()
        v = (q.k / q.WEIGHT).unstack()
        z = pd.concat([(v[2022] - v[2012]).rename("x"), tfr], axis=1).dropna()
        change[label] = z
        east = z.index.isin(EAST)
        for group, g in (("all", z), ("outside Eastern Europe", z[~east]), ("Eastern Europe", z[east]),
                         ("within groups", z - z.groupby(east).transform("mean"))):
            r, p = corr(g.x, g.births, rng)
            rows.append(dict(measure=label, countries=group, n=len(g), r=round(r, 2), p=round(p, 2)))
    out = pd.DataFrame(rows)
    out.to_csv(REPO / "research/data/survey_issp_vs_births.csv", index=False, lineterminator="\n")
    print(out.to_string())
    print(tfr.sort_values().round(1).to_string())

    z = change["ideal is no children, 18-34"]
    fig = go.Figure()
    for name, g, color, symbol in (("Eastern Europe", z[z.index.isin(EAST)], "#eb6834", "diamond"),
                                   ("Other countries", z[~z.index.isin(EAST)], "#2a78d6", "circle")):
        fig.add_trace(go.Scatter(x=g.x, y=g.births, text=g.index, name=name, mode="markers+text",
                                 textposition=[LABEL_AT.get(c, "top center") for c in g.index],
                                 textfont=dict(size=11, color="#52514e"), marker=dict(color=color, symbol=symbol, size=9),
                                 hovertemplate="%{text}: %{x:.1f} points, births %{y:.0f}%<extra></extra>"))
    fig.update_xaxes(title="Change in share whose ideal is no children, ages 18–34, 2012–2022 (points)")
    fig.update_yaxes(title="Change in births per woman (TFR), 2012–2023 (%)")
    fig.update_layout(template="plotly_white", title="Ideal of no children and births",
                      legend=dict(orientation="h", x=1, xanchor="right", y=1.08), margin=dict(t=80))
    write_html(fig, outputs_dir("SURVEYS") / "issp_ideals_vs_births.html")


if __name__ == "__main__":
    main()
