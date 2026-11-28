"""Birth rate by year as trend arrows (common/trend_arrows.py): a panel per education level (rows)
and age band (columns), a series per country, x = year, y = births per 1,000 women on a log
axis. Each arrow is
the country's straight-line trend from its first to its last year; points are every year.

Countries are coloured by the groups in education_curves_facet.GROUPS, a shade per country. The US
has four education groups: less than high school is drawn as low, some college as middle and
bachelor's or more as high; high school is left out. Norway's 30-39 band is drawn as 30-34.

    pixi run python eurostat/scripts/education_trend_arrows.py

Writes eurostat/outputs/education_trend_arrows.html.
"""

import math

import plotly.colors as pc

from common.paths import outputs_dir
from common.trend_arrows import write_trend_arrows
from education_curves_facet import BANDS, BAND_SLOT, GROUPS, LEVELS3, by_band, load

US_AS = {"No HS": "Low", "Some coll.": "Middle", "BA+": "High"}
CODE = {"Norway": "NO", "Finland": "FI", "Latvia": "LV", "Denmark": "DK", "United States": "US", "Sweden": "SE",
        "Estonia": "EE", "Poland": "PL", "Portugal": "PT", "North Macedonia": "MK", "Hungary": "HU", "Greece": "EL",
        "Slovakia": "SK", "Turkey": "TR", "Serbia": "RS", "Romania": "RO", "Czechia": "CZ", "Croatia": "HR",
        "Slovenia": "SI", "Mexico": "MX", "Taiwan": "TW", "Colombia": "CO", "Brazil": "BR"}
GROUP_SCALES = ["Blues", "Oranges", "Purples", "Greens"]
LOG_RANGE = (3, 320)
LOG_TICKS = [5, 10, 20, 50, 100, 200]
GROUP_NAMES = ["Fell by a quarter or more", "Fell by less than a fifth, or rose", "Too few low-educated",
               "Graduates fell too"]


def key(level, band):
    return f"{level} {band}"


def main():
    rows = {c: d for c, _, _, d in load()}
    series = []
    for (_, countries), scale, gname in zip(GROUPS, GROUP_SCALES, GROUP_NAMES):
        shades = pc.sample_colorscale(scale, [0.45 + 0.5 * i / max(len(countries) - 1, 1) for i in range(len(countries))])
        for country, color in zip(countries, shades):
            b = by_band(rows[country])
            b = b.assign(level=b.level.replace(US_AS), band=b.band.map(lambda x: BANDS[BAND_SLOT[x]]))
            b = b[b.level.isin(LEVELS3)]
            years = sorted(int(y) for y in b.year.unique())
            wide = b.pivot_table(index="year", columns=["level", "band"], values="rate").reindex(years)
            wide = wide.reindex(columns=[(lv, bd) for lv in LEVELS3 for bd in BANDS])
            y = {key(lv, bd): wide[(lv, bd)].tolist() for lv in LEVELS3 for bd in BANDS}  # NaN -> None in _clean
            series.append({"name": country, "label": CODE[country], "group": gname, "color": color,
                           "years": years, "x": {"year": [float(t) for t in years]}, "y": y})
    panels = [{"x": "year", "y": key(lv, bd)} for lv in LEVELS3 for bd in BANDS]
    font = dict(size=13, color="#2a3f5f")
    side = []  # age bands along the top, education levels down the left side
    for i, (lv, bd) in enumerate((lv, bd) for lv in LEVELS3 for bd in BANDS):
        n = "" if i == 0 else str(i + 1)
        if i < len(BANDS):
            side.append(dict(text=bd.replace("-", "–"), x=0.5, y=1.0, xref=f"x{n} domain", yref=f"y{n} domain",
                             yanchor="bottom", showarrow=False, font=font))
        if i % len(BANDS) == 0:
            side.append(dict(text=f"<b>{lv}</b>", x=-0.42, y=0.5, xref=f"x{n} domain", yref=f"y{n} domain",
                             textangle=-90, showarrow=False, font=font))
    axes = {f"xaxis{i or ''}": dict(tickvals=[2010, 2020], tickangle=0, showticklabels=i > len(panels) - len(BANDS))
            for i in [0] + list(range(2, len(panels) + 1))}
    axes |= {f"yaxis{i or ''}": dict(range=[math.log10(v) for v in LOG_RANGE], tickvals=LOG_TICKS,
                                     showticklabels=(i or 1) % len(BANDS) == 1)
             for i in [0] + list(range(2, len(panels) + 1))}
    out = outputs_dir("eurostat") / "education_trend_arrows.html"
    write_trend_arrows(
        out, series, {"year": "Year"}, {key(lv, bd): f"{lv}, {bd}" for lv in LEVELS3 for bd in BANDS},
        title="Birth rate by year, births per 1,000 women (log scale): each country's trend (points: every year)",
        panels=panels, cols=len(BANDS), legend="series", x_fmt=".0f", y_fmt=".0f", y_log=True,
        spacing=(0.012, 0.08),
        layout=dict(height=1000, annotations=side,
                    legend=dict(orientation="h", x=0, y=-0.05, yanchor="top", font=dict(size=10)),
                    margin=dict(t=80, r=10, l=70, b=230), **axes))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
