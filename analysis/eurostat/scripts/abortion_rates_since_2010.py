"""Share of pregnancies ending in abortion, and abortions per 1,000 women, by age, for countries with data both around 2010 and after 2020.

Share = abortions / (abortions + live births); miscarriages and stillbirths aren't counted.
The abortion rate is the age-specific birth rate times the ratio: births per 1,000 women x abortions per birth.
Birth rate = births from abortion_by_age.csv / women from abortion_change.py (Under 20 per woman 15-19, 35+ per
woman 35-44). It is compared with Eurostat's published rates (demo_frate) when the script runs.

United States: the ratio is for CDC's reporting areas (44 in 2010-2012, 43 from 2013) and the birth rate is national
(HFD). The resulting abortion rate is compared with CDC's own for its reporting areas.

Reads analysis/eurostat/outputs/abortion_by_age.csv (abortion_by_age.py) and the population files listed in
abortion_change.py.

Outputs (analysis/eurostat/outputs/):
  abortion_rates_since_2010.csv        country, year, age, birth rate, abortions per 100 births, share, abortion rate
  abortion_share_since_2010.html       share of pregnancies ending in abortion, small multiples
  abortion_rate_since_2010.html        abortions per 1,000 women, small multiples
  abortion_share_index_2019.html       share of pregnancies ending in abortion, 2019 = 100, all countries, one panel per age group
  abortion_rate_index_2019.html        the same for abortions per 1,000 women
"""

import math

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import abortion_by_age_national as nat_src
from abortion_by_age import AGES, NAMES, age_group, plot_small_multiples
from abortion_change import eurostat_women, hfd_women, ons_women
from common.hfd import age_to_int, read_hfd
from common.paths import data_dir, outputs_dir
from common.plotting import write_html

OUTDIR = outputs_dir("eurostat")
AROUND_2010 = (2008, 2012)
AFTER = 2020
BASE = 2019
MEDIAN_MIN = 15  # countries needed for the median line
INDEX_RANGE = (42, 540)  # the same on both index charts
PUBLISHED_AGES = {"Y15-19": "Under 20", "Y20-24": "20–24", "Y25-29": "25–29", "Y30-34": "30–34"}
US_AREAS = "United States (43 areas)"
# CDC abortions per 1,000 women in its reporting areas, 20-24, 25-29 and 30-34: 2019 report (2010), 2022 report (2022).
US_CDC_RATE = {(2010, "20–24"): 26.8, (2010, "25–29"): 20.2, (2010, "30–34"): 13.2,
               (2022, "20–24"): 17.1, (2022, "25–29"): 17.7, (2022, "30–34"): 12.2}


def us_births():
    b = read_hfd("birthsRR.txt", ["code", "year", "age", "births"])
    b = b[b.code == "USA"]
    b["age"] = age_to_int(b.age).map(age_group)
    return b.groupby(["year", "age"]).births.sum()


def united_states(d):
    """CDC ratios from 2010 applied to national births, so abortions are scaled up to the whole country."""
    early = pd.DataFrame(nat_src.us(early=True), columns=["year", "age", "abortions", "births"])
    x = pd.concat([early, d[d.country == US_AREAS]])
    births = us_births().reindex(pd.MultiIndex.from_frame(x[["year", "age"]])).to_numpy()
    return x.assign(country=US_AREAS, abortions=x.abortions / x.births * births, births=births)


def load():
    d = pd.read_csv(OUTDIR / "abortion_by_age.csv")
    d = pd.concat([d[d.country != US_AREAS], united_states(d)])
    keep = {c for c, y in d.groupby("country").year if y.between(*AROUND_2010).any() and (y > AFTER).any()}
    d = d[d.country.isin(keep) & (d.year >= 2005)]
    hfd, ons = hfd_women(), ons_women()
    hfd = hfd[~((hfd.country == "England & Wales") & hfd.year.isin(ons.year))]
    d = d.merge(pd.concat([eurostat_women(), hfd, ons]), on=["country", "year", "age"], how="left", validate="1:1")
    # From the counts: the ratio in the csv is rounded.
    d["abortions_per_100_births"] = 100 * d.abortions / d.births
    d["abortion_share"] = 100 * d.abortions / (d.abortions + d.births)
    d["births_per_1000_women"] = 1000 * d.births / d.women
    d["abortions_per_1000_women"] = d.births_per_1000_women * d.abortions_per_100_births / 100
    d["country"] = d.country.replace(US_AREAS, "United States")
    d["age"] = pd.Categorical(d.age, AGES)
    return d.sort_values(["country", "year", "age"]).astype({"age": str})


def compare_with_published(d):
    f = pd.read_csv(data_dir("eurostat") / "demo_frate.csv", usecols=["age", "geo", "TIME_PERIOD", "OBS_VALUE"])
    f = f[f.age.isin(PUBLISHED_AGES) & f.geo.isin(NAMES)]
    f = f.assign(age=f.age.map(PUBLISHED_AGES), country=f.geo.map(NAMES), year=f.TIME_PERIOD)
    x = d.merge(f, on=["country", "year", "age"])
    gap = (x.births_per_1000_women / (1000 * x.OBS_VALUE) - 1).abs()
    print(f"Birth rates against demo_frate: {len(x)} compared, {(gap < 0.02).mean():.0%} within 2%, largest gap {gap.max():.1%}")
    us = d[d.country == "United States"].set_index(["year", "age"]).abortions_per_1000_women
    print("US abortion rate, ours and CDC's:", {k: (round(us[k], 1), v) for k, v in US_CDC_RATE.items()})


def plot_index(d, value, title, start=2005):
    """One panel per age group: a grey line per country at 2019 = 100, and the median country in black with its
    latest value at the end. Log axis, same range on
    every panel, so the same percentage change has the same slope throughout."""
    d = d.dropna(subset=[value])
    d = d[d.year >= start]
    countries = sorted(d.country.unique())
    wide = {a: g.pivot(index="year", columns="country", values=value) for a, g in d.groupby("age")}
    # Italy has no 2019: its base is interpolated between 2018 and 2020.
    wide = {a: 100 * w / w.interpolate(method="index", limit_area="inside").loc[BASE] for a, w in wide.items()}
    fig = make_subplots(rows=2, cols=3, subplot_titles=AGES, horizontal_spacing=0.06, vertical_spacing=0.13)
    for i, a in enumerate(AGES):
        cell = dict(row=i // 3 + 1, col=i % 3 + 1)
        for c in countries:
            y = wide[a][c].dropna()
            fig.add_trace(go.Scatter(
                x=y.index, y=y, mode="lines", name=c, showlegend=False,
                line=dict(color="rgba(130,130,130,0.45)", width=1.2),
                hovertemplate=f"{c} {a} %{{x}}: %{{y:.0f}}<extra></extra>"), **cell)
        # Fill missing years inside a country's series so the median doesn't jump when a country skips a year.
        w = wide[a].interpolate(method="index", limit_area="inside")
        m = w.median(axis=1)[w.count(axis=1) >= MEDIAN_MIN]
        fig.add_trace(go.Scatter(
            x=m.index, y=m, mode="lines", name="Median country", legendgroup="median", legendrank=1, showlegend=i == 0,
            line=dict(color="black", width=3), hovertemplate=f"Median {a} %{{x}}: %{{y:.0f}}<extra></extra>"), **cell)
        fig.add_annotation(x=2024.4, y=math.log10(m.iloc[-1]), text=f"<b>{m.iloc[-1]:.0f}</b>", showarrow=False,
                           xanchor="left", font=dict(size=13, color="black"), **cell)
        print(f"{value} {a}: median {m.iloc[-1]:.0f} in {m.index[-1]}")
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="Each country",
                             line=dict(color="rgba(130,130,130,0.8)", width=1.2)), row=1, col=1)
    lo, hi = min(w.min().min() for w in wide.values()), max(w.max().max() for w in wide.values())
    assert INDEX_RANGE[0] < lo and hi < INDEX_RANGE[1], (value, lo, hi)
    fig.update_yaxes(type="log", range=[math.log10(v) for v in INDEX_RANGE], tickvals=[50, 100, 200, 400])
    fig.update_xaxes(range=[start, 2029], dtick=5, tickfont_size=10)
    fig.add_hline(y=100, line=dict(color="#888", width=1, dash="dot"))
    fig.update_layout(template="plotly_white", height=540, title=dict(text=f"{title}, {BASE} = 100 (log scale)", y=0.985),
                      legend=dict(x=0.72, y=0.28, xanchor="left", yanchor="top", font_size=13),
                      margin=dict(t=80, l=45, r=15, b=30), hovermode="closest")
    return fig


if __name__ == "__main__":
    d = load()
    compare_with_published(d)
    cols = ["births_per_1000_women", "abortions_per_100_births", "abortion_share", "abortions_per_1000_women"]
    d[["country", "year", "age", *cols]].round(2).to_csv(OUTDIR / "abortion_rates_since_2010.csv", index=False)
    write_html(plot_small_multiples(d, value="abortion_share", title="Pregnancies ending in abortion, by age"),
               OUTDIR / "abortion_share_since_2010.html")
    write_html(plot_small_multiples(d.dropna(subset=["women"]), value="abortions_per_1000_women",
                                    title="Abortions per 1,000 women, by age", suffix=""),
               OUTDIR / "abortion_rate_since_2010.html")
    write_html(plot_index(d, "abortion_share", "Share of pregnancies ending in abortion"),
               OUTDIR / "abortion_share_index_2019.html")
    write_html(plot_index(d, "abortions_per_1000_women", "Abortions per 1,000 women"),
               OUTDIR / "abortion_rate_index_2019.html")
