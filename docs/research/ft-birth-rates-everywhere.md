# FT: Why birth rates are falling everywhere all at once

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

The FT's [Why birth rates are falling everywhere all at once](https://www.ft.com/content/fba35eca-df3a-4ad6-b42d-eb08eb7c9ad3) (John Burn-Murdoch, 16 May 2026) argues that the decline in fertility since 2010 is tied to smartphones. Its evidence is a chart showing TFR dropping below its earlier trend after smartphones take off in each country. The chart can be reproduced, but it does not show a break at take-off, as moving the take-off dates 1–3 years later makes the gap bigger. **It shows a decline that sped up everywhere through the 2010s, measured against a straight line.**

- Searches for app stores date take-off to 2010–2013 in almost all countries, so they can't produce the FT's spread of dates. The early dates come from adoption surveys.
- With search dates the gap is about half the size, and a third of countries are at or above trend.
- Mexico's fall depends on the data source. UN data has it much smaller, and birth registrations support the FT.
- "More than two-thirds of 195 countries below 2.1" is not supported by UN data, which has just over half.

## The smartphone chart

The FT's last slide gives the gap from a linear trend over the 10 years up to take-off.

::::{tab-set}

:::{tab-item} By year
```{raw} html
<iframe src="../_static/ft/ft_br_smartphone_tfr_calendar.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Since take-off
```{raw} html
<iframe src="../_static/ft/ft_br_smartphone_tfr_aligned.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} vs trend
```{raw} html
<iframe src="../_static/ft/ft_br_smartphone_tfr_vs_trend.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Redrawn from the data in the FT's Flourish charts (visualisations 28990485, 28990534, 28990605). FT sources: UN World Population Prospects, national statistics agencies, Birth Gauge; take-off from Hudson and Moscoso Boedo (2026), Google Trends, Pew Research Center and Newzoo. The FT's first two slides show the same series for fewer countries and are left out.

The FT chart has five slides: three show TFR by calendar year for eight countries, one re-indexes them to years since take-off, and the last shows the % gap from trend. Take-off years come from matching the re-indexed slide to calendar years; every series ends in 2023, so each match is exact. Refitting the trend gives every value to within 0.001 percentage points.
```
:::

::::

| Country | FT take-off | Search take-off | % vs trend, year 5: FT | Year 5: WPP TFR | Year 8: FT | Year 8: WPP TFR |
|---|--:|--:|--:|--:|--:|--:|
| US | 2007 | 2011 | −13.0 | −13.0 | −15.8 | −15.8 |
| Australia | 2008 | 2011 | −9.4 | −9.4 | −16.8 | −16.8 |
| UK | 2009 | 2011 | −11.5 | −11.5 | −18.7 | −18.7 |
| Indonesia | 2012 | 2012 | −11.3 | −11.3 | −14.6 | −14.6 |
| Mexico | 2013 | 2012 | −6.9 | −3.4 | −17.6 | −2.0 |
| Senegal | 2013 | 2013 | −13.6 | −13.6 | −20.2 | −20.2 |
| Egypt | 2014 | 2012 | −19.5 | −19.5 | −24.1 | −24.4 |
| Iran | 2015 | 2011 | −18.7 | −18.6 | −24.4 | −21.9 |

```{note}
FT chart data read from the article's Flourish embeds (visualisations 28990445–28990605). TFR: [UN World Population Prospects 2024](https://population.un.org/wpp/) via [Our World in Data](https://ourworldindata.org/grapher/children-born-per-woman), estimates to 2023. The "WPP TFR" columns use the FT's take-off years. Search take-off: first year the annual mean of Google Trends interest in "app store", "play store", "google play" and "android market" (summed) reaches 25% of its 2004–2024 peak year.
```

### Searches

App-store searches rise, peak and then decline as phone owners stop needing to look up the store, so their rise is a usable marker of adoption. However, the rise happens at nearly the same time everywhere. Part of this is an artefact, as Android Market was renamed Google Play in 2012, which makes the dates closer to that year.

Trends scales each country to its own peak, so it doesn't show what share of people had a smartphone. In poorer countries early searches come from the minority online, so the index rises before most people have a phone.

### Trend gap across 65 countries

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/smartphone_vs_trend.html" style="width: 100%; height: 520px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Years since take-off | −10 | −5 | 0 | 2 | 4 | 6 | 8 | 10 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Median % gap, 65 countries (search dates, WPP TFR) | 0.6 | −0.2 | −0.3 | −0.7 | −2.9 | −5.8 | −8.5 | −11.1 |
| Countries | 65 | 65 | 65 | 65 | 65 | 65 | 64 | 63 |

:::

:::{tab-item} Notes
```{note}
TFR: [UN WPP 2024](https://population.un.org/wpp/) via [Our World in Data](https://ourworldindata.org/grapher/children-born-per-woman), estimates to 2023, so countries with later take-off have shorter series. Take-off: [Google Trends](https://trends.google.com/) app-store searches, as in the table above. The FT median line uses the FT's eight countries, dates and TFR. Countries: the FT's eight plus 57 others, mostly with population over 10 million, with enough search volume. The y-axis is cut at ±50%: Taiwan (to +168%, a trend fitted through its 2010 low heads towards zero), Nepal and Bangladesh go above it, Ukraine (−54%, war) below.

Per-country series: `analysis/FT/outputs/smartphone_vs_trend.csv`. 63 of 65 countries cross the search threshold in 2010–2013 (Japan, South Korea, Taiwan and Sweden in 2010), China in 2014 (Google is blocked) and Ethiopia in 2016. Median gap 5–7 years after take-off −6%, against −13.7% for the FT's eight; six years after, −5.8% against −14.4%. FT dates: US 2007, Iran 2015.
```
:::

::::

With search dates the gap opens 3–4 years after take-off and grows steadily, with no sharp break. It is well below the FT's, whose eight countries are among the steeper fallers.

### Placebo dates

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/smartphone_placebo.html" style="width: 100%; height: 520px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Take-off date moved by (years) | −6 | −4 | −2 | −1 | 0 | +1 | +2 | +3 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| FT's 8 countries, FT dates and TFR (median %) | 18.5 | 7.4 | −5.0 | −11.1 | −13.7 | −16.9 | −18.0 | −17.5 |
| 65 countries, search dates, WPP TFR (median %) | 9.9 | 3.3 | −2.2 | −3.4 | −6.1 | −5.6 | −4.5 | −5.8 |

:::

:::{tab-item} Notes
```{note}
Gap = mean % difference between TFR and a linear trend over the 10 years up to the moved date, 5–7 years after that date. TFR: FT chart data (FT's eight) and [UN WPP 2024](https://population.un.org/wpp/) via [Our World in Data](https://ourworldindata.org/grapher/children-born-per-woman) (65 countries). Moving dates later shortens the post-period before 2023, so the +3 and +4 points cover fewer countries.

Per-country values: `analysis/FT/outputs/smartphone_placebo.csv`. FT countries: median −17% to −18% with dates 1–3 years later, −13.7% at the FT dates, above trend 3+ years earlier. Early anchors give large positive gaps because a 10-year line through the steeper falls of earlier decades overshoots downward. Hudson and Moscoso Boedo: teen births 3.5% lower four to six years after a cable upgrade (October 2026 version).
```
:::

::::

If smartphones caused a break at take-off, the gap should be largest at the true date and smaller for earlier or later dates. Instead it keeps growing for later dates in the FT's countries and is stable in the wider set. A straight line starting anywhere around 2010 gives a large gap, because the decline sped up everywhere, whatever the local smartphone date.

Smartphones could still be a cause, but the chart can't separate them from anything else that sped up the decline after about 2010. [Hudson and Moscoso Boedo](https://papers.ssrn.com/abstract=6676839), which the FT cites, use when fast broadband arrived in US counties, which is a better test. They find fewer teen births after a cable upgrade and no response at 25–34. The FT describes it as a 4G study, but 4G coverage is only a control and comes out near zero.

## Mexico vs the US

| Year | Mexico, FT | US, FT | Mexico, WPP | US, WPP | Mexico, registers |
|---|--:|--:|--:|--:|--:|
| 2018 | 1.91 | 1.71 | 2.03 | 1.72 | 2.00 |
| 2020 | 1.75 | 1.62 | 1.99 | 1.62 | 1.78 |
| 2021 | 1.63 | 1.63 | 1.97 | 1.63 | 1.64 |
| 2022 | 1.57 | 1.65 | 1.94 | 1.66 | 1.63 |
| 2023 | 1.52 | 1.60 | 1.91 | 1.62 | 1.51 |
| 2024 | | | | | 1.41 |
| 2025 | 1.38 | 1.57 | | | |

```{note}
FT chart data from the article's Flourish embed (visualisation 28970599); its footer cites UN WPP, national statistics agencies and Birth Gauge. [UN WPP 2024](https://population.un.org/wpp/) via [Our World in Data](https://ourworldindata.org/grapher/children-born-per-woman), estimates to 2023. Mexico, registers: INEGI birth registrations over WPP women, completed for late registration (see Mexico by birth order below).

2023: Mexico 1.91 in WPP, 1.52 in the FT's series, 1.51 in registers after allowing for late registration; US 1.62 in WPP. The two sources agree on the US to within 0.02. Mexico 8 years after take-off: 2% below trend on WPP, 17.6% on the FT's series. FT series level with the US in 2021.
```

Mexico falls below the US in 2022 in the FT's own series, not 2023 as the article says. UN data has Mexico well above the US in 2023, with a much slower decline, while the two sources agree on the US.

## Countries below replacement

| Year | Set | Countries | Below 2.1 | Share | Below 1.5 |
|---|---|--:|--:|--:|--:|
| 2023 | All countries and territories | 236 | 129 | 55% | 65 |
| 2023 | Population 90,000+ | 200 | 103 | 52% | 50 |
| 2025 | All countries and territories | 236 | 134 | 57% | 68 |
| 2025 | Population 90,000+ | 200 | 107 | 54% | 53 |

```{note}
[UN WPP 2024](https://population.un.org/wpp/) via [Our World in Data](https://ourworldindata.org/grapher/fertility-rate-with-projections): estimates for 2023, medium-variant projection for 2025. Population 90,000+ approximates the 195 UN members and observers. The FT counts use national statistics and Birth Gauge where newer, which are often lower than WPP.

WPP has 52–57% of countries below 2.1, depending on the year and which territories count (such as Hong Kong, Macao and Puerto Rico).
```

The FT's "66 countries closer to one than to two" matches UN data only when territories are counted. "More than two-thirds" below 2.1 would need about 25 more countries than the UN has. This is the same kind of difference as Mexico's: recent national data running below the UN's.

## South Korea by birth order

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/hfc/kor_tfr_by_order.html" style="width: 100%; height: 460px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Year | TFR | First | Second | Third+ | Source |
|---|--:|--:|--:|--:|---|
| 1980 | 2.88 | 1.00 | 0.88 | 0.99 | ODE |
| 1984 | 1.75 | 0.83 | 0.66 | 0.26 | ODE |
| 1992 | 1.77 | 0.92 | 0.71 | 0.14 | ODE |
| 1999 | 1.48 | 0.74 | 0.59 | 0.15 | ODE |
| 2000 | 1.48 | 0.71 | 0.62 | 0.15 | HFD |
| 2015 | 1.24 | 0.67 | 0.46 | 0.11 | HFD |
| 2023 | 0.72 | 0.43 | 0.23 | 0.05 | HFD |
| 2024 | 0.75 | 0.46 | 0.24 | 0.05 | HFD |
:::

:::{tab-item} Notes
```{note}
[Human Fertility Collection](https://www.fertilitydata.org/), South Korea, period TFR by birth order, age in completed years. 1980–1999: European Demographic Observatory (ODE) research estimates; 2000–2024: Human Fertility Database vital statistics. In 2000–2007, when both exist, ODE's TFR is 0.03–0.05 above HFD's, so part of the 1999–2000 step is the change of source. A third series in HFC, Kye (2012), runs 0.01–0.03 above HFD over 2000–2015.

1980 to 1984: TFR 2.88 to 1.75, third and later births 0.99 to 0.26. 2015 to 2023: −0.52, of which first 0.23, second 0.22, third and later 0.06. First births 0.92 in 1992, 0.43 in 2023.
```
:::

::::

Korea's fall in the early 1980s was mostly third and later births, while first births stayed high until the early 1990s. Since 2015 the fall has been first and second births almost equally. First births are now less than half their 1992 level.

## Uruguay by birth order

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/hfc/ury_tfr_by_order.html" style="width: 100%; height: 460px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Year | TFR | First | Second | Third+ | Source |
|---|--:|--:|--:|--:|---|
| 1978 | 2.91 | 0.90 | 0.79 | 1.23 | HFC |
| 1988 | 2.58 | 0.92 | 0.72 | 0.94 | HFC |
| 1996 | 2.51 | 0.88 | 0.68 | 0.95 | HFC |
| 2005 | 1.99 | 0.80 | 0.56 | 0.64 | HFC |
| 2011 | 1.90 | 0.80 | 0.57 | 0.53 | HFC |
| 2013 | 1.96 | 0.85 | 0.60 | 0.51 | Estimate |
| 2021 | 1.38 | 0.62 | 0.45 | 0.31 | Estimate |

**Check of the estimate's denominators: TFR from MSP births and INE population vs HFC**

| Year | MSP/INE | HFC | Gap |
|---|--:|--:|--:|
| 1996 | 2.45 | 2.51 | −0.05 |
| 2000 | 2.15 | 2.21 | −0.06 |
| 2005 | 1.95 | 1.99 | −0.04 |
| 2008 | 1.96 | 1.97 | −0.01 |
| 2011 | 1.90 | 1.90 | 0.00 |

**Check of the estimate's order split: share of the fall in TFR by birth order**

| | First | Second | Third+ |
|---|--:|--:|--:|
| Estimate, 2013–2021 | 40% | 26% | 35% |
| Cabella et al. (2024), 2015–2021 | 41% | 31% | 29% |
:::

:::{tab-item} Notes
```{note}
1978–2011: [Human Fertility Collection](https://www.fertilitydata.org/), Uruguay, from the Latin American Fertility Database. 1978–1988 and 1993: Nathan's rates from official birth counts by 5-year age group and order, unknowns spread pro rata, births raised 2.5% for under-registration. 1996–2011: Cabella, Nathan and Pardo, [Nathan, Pardo and Cabella (2016)](https://www.demographic-research.org/articles/volume/34/20): Live Birth Certificate records, linked to the Perinatal Information System for 2008–2011, weighted for under-coverage, over INE 2013-revision population. No data for 1989–1992, 1994–1995 and 1998.

2013 and 2021 are estimates made here. Age-specific rates by 5-year group: Ministry of Public Health (MSP) [live births by mother's age](https://web.archive.org/web/20230215183142/https://uins.msp.gub.uy/materiales/2021/cuadro3natalidad.rar) over INE's [female population at 30 June](https://www.gub.uy/instituto-nacional-estadistica/estimaciones2025) (Revision 2025, based on the 2023 census). Each group's rate is split by the share of births of each order in that group in MSP's public [Perinatal Information System microdata](https://web.archive.org/web/20230215183142/https://uins.msp.gub.uy/materiales/perinatal/Base_de_datos_SIP_2021.rar) (2013 and 2021 are the only years archived), order being previous deliveries plus one. SIP covers 97% of births in 2013 and 94% in 2021, and records age in 5-year groups at the first prenatal visit. MSP's files are read from Internet Archive copies; the ministry's site refuses access from outside Uruguay. The estimate's 2021 TFR (1.38) matches the 1.37 in [Cabella et al. (2024)](https://www.demographic-research.org/articles/volume/50/16). Their Table A-1 splits the 2015–2021 fall by age and order using linked birth-certificate and SIP microdata with exposures by parity; it gives no levels by order. TFR was 1.96 in 2013 and 1.95 in 2015 on the MSP/INE basis, so the 2013–2021 split is comparable. The estimate puts about 5 points less of the fall on second births and 6 more on third and later births than the paper. Its births-over-population TFR runs 0.04–0.06 below HFC's in 1996–2006, when HFC raised births for under-registration and used the older population revision, and within 0.02 in 2007–2011.

1996–2011: −0.61, of which third and later 0.42; first births 0.88 to 0.80. 2013–2021: −0.58, first 0.23, third and later 0.20, second 0.15. Cabella et al. (2015–2021) also put about 40% on first births, second 31%, third and later 29%. First births 0.80–0.92 per woman from 1978 to 2013, 0.62 in 2021.
```
:::

::::

Uruguay's TFR fell in two stages. Up to 2011 the decline was mostly third and later births, with first births almost unchanged. From 2013 to 2021 first births were the largest part, at about 40% of the decline.

### Uruguay first births by age, 2016–2021

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/hfc/ury_first_births_fig5.html" style="width: 100%; height: 460px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**First births per childless woman, selected ages**

| Age | 2016 | 2019 | 2021 |
|--:|--:|--:|--:|
| 16 | 0.037 | 0.021 | 0.017 |
| 19 | 0.072 | 0.051 | 0.044 |
| 22 | 0.061 | 0.049 | 0.043 |
| 25 | 0.062 | 0.048 | 0.048 |
| 28 | 0.080 | 0.062 | 0.056 |
| 32 | 0.107 | 0.086 | 0.079 |
| 36 | 0.077 | 0.072 | 0.069 |
| 40 | 0.037 | 0.037 | 0.034 |

**Period first-birth table built from these rates**

| Year | First birth by 25 | By 30 | By 50 | Mean age at first birth |
|---|--:|--:|--:|--:|
| 2016 | 44% | 62% | 86% | 25.5 |
| 2017 | 40% | 57% | 83% | 26.1 |
| 2018 | 39% | 55% | 81% | 26.2 |
| 2019 | 34% | 50% | 78% | 26.9 |
| 2020 | 34% | 50% | 77% | 26.7 |
| 2021 | 31% | 47% | 76% | 27.5 |
:::

:::{tab-item} Notes
```{note}
Digitised from Figure 5 of [Cabella et al. (2024)](https://www.demographic-research.org/articles/volume/50/16) (conditional age-specific first-birth rates: first births at each age over childless women of that age), single years of age 13–49. Their sources: Live Birth Certificate and Perinatal Information System (MSP), with INE 2013-revision population and women by parity carried forward from the 2011 census. The paper publishes no data file; values are traced from the figure's image, about ±0.002, and 11 of 206 points where lines overlap were read by eye (flagged in `research/data/cabella2024_fig5_ury_casfr1.csv`). The first-birth table applies each year's rates to a hypothetical cohort of childless women; it is a period measure, not the share of any real cohort who will have children. Its mean age at first birth rises 2.0 years from 2016 to 2021, matching the "nearly two years" in the paper's abstract.

2016 to 2021: −55% at 16, −40% at 19, −26% at 32, −10% to −11% at 36 and 40. First child by 25: 44% to 31%.
```
:::

::::

First births fell most at the youngest ages, so the early peak around 19–20 has nearly gone. At 2021 rates 76% of women would have a first child by 50, compared to 86% at 2016 rates. This means fewer women are having a first child, as well as having it later.

## Mexico by birth order

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/nso/mex_tfr_by_order.html" style="width: 100%; height: 460px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Year | TFR | First | Second | Third+ | Registered so far | WPP TFR |
|---|--:|--:|--:|--:|--:|--:|
| 1990 | 3.74 | 1.06 | 0.83 | 1.85 | 3.74 | 3.44 |
| 2000 | 2.93 | 1.10 | 0.80 | 1.04 | 2.93 | 2.71 |
| 2010 | 2.41 | 1.02 | 0.65 | 0.73 | 2.41 | 2.34 |
| 2015 | 2.20 | 0.98 | 0.62 | 0.60 | 2.19 | 2.14 |
| 2018 | 2.00 | 0.86 | 0.58 | 0.55 | 1.98 | 2.03 |
| 2020 | 1.78 | 0.78 | 0.53 | 0.48 | 1.76 | 1.99 |
| 2022 | 1.63 | 0.71 | 0.49 | 0.43 | 1.58 | 1.94 |
| 2023 | 1.51 | 0.69 | 0.45 | 0.38 | 1.44 | 1.91 |
| 2024 | 1.41 | 0.66 | 0.41 | 0.33 | 1.30 | 1.89 |

**Registered births vs WPP births**

| Year | Registered so far | WPP | Ratio |
|---|--:|--:|--:|
| 2010 | 2,377,000 | 2,310,000 | 1.03 |
| 2015 | 2,257,000 | 2,207,000 | 1.02 |
| 2018 | 2,070,000 | 2,122,000 | 0.98 |
| 2020 | 1,851,000 | 2,100,000 | 0.88 |
| 2022 | 1,671,000 | 2,063,000 | 0.81 |
| 2023 | 1,530,000 | 2,038,000 | 0.75 |
:::

:::{tab-item} Notes
```{note}
INEGI [birth registration statistics](https://www.inegi.org.mx/programas/natalidad/) (Estadística de Nacimientos Registrados), microdata for registration years 1985–2025, counted by year of birth, mother's age at the birth and birth order (order of this birth among children born alive, 10+ grouped). Women by single year of age: [UN WPP 2024](https://population.un.org/wpp/downloads) female population at 1 July. Order-specific rates (births of each order per woman), not conditional on parity. Births with mother's age not stated (1% to 2019, rising to 9% in 2024) are spread over the age pattern of the same order; birth order is always stated.

Many births are registered years after the birth. A year's rates are raised by the share of births registered within the same number of years among births of 2010–2014: 2024 by 8.4%, 2023 by 5.0%, 2022 by 3.2%, 2020 by 1.4%. Dotted years are raised by more than 1%. 2025 (42% still to come) is left out. Births that are never registered, and any registered twice, are not adjusted for. Up to 2017 registered births run 1–9% above WPP's. The 2009 registration file codes about twice as many births first as second, against about 1.6 times in the files either side, so 2009 has too many first births and too few second. Levels by order are overstated, most of all for first births: summed over each cohort's ages, registered first births come to 1.06–1.15 per woman for women born 1973–1979 and second births to 0.71–0.83, but no cohort can have more than one first birth per woman. Late registrations are no more often coded first than births registered on time.

WPP 2.04 million births in 2023, 1.53 million registered so far; registered births ran 2–3% above WPP's every year up to 2015. 2019–2024: WPP's births fall by at most 1.2% a year, completed registrations by 5–7.5% in every year but 2022. 1990–2010: third and later births 1.12 of 1.33; first births about one per woman in the registers, which overstate them. 2015–2024: −0.79, first 0.32 (40%), second 0.21 (26%), third and later 0.27 (34%). First births 0.98 to 0.66; mean age at first birth 24.0 to 24.9.
```
:::

::::

Birth registrations support the FT's national series. The difference from UN data is in the number of births, as the UN has births falling slowly, while registrations fall quickly.

Up to 2010 Mexico's decline was almost all third and later births, with stable first births. Since 2015 first births are the largest part, at about 40%, close to Uruguay's recent split. They fell by a third, while the rise in age at first birth would reduce them by only about a tenth. This suggests most of the decline is fewer first births, with delay explaining only a small part.

## Brazil by birth order

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/nso/bra_tfr_by_order.html" style="width: 100%; height: 460px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Year | TFR | First | Second | Third+ | WPP TFR | Order not stated |
|---|--:|--:|--:|--:|--:|--:|
| 2000 | 2.08 | 0.70 | 0.67 | 0.71 | 2.25 | 13% |
| 2005 | 1.86 | 0.67 | 0.60 | 0.59 | 1.94 | 12% |
| 2010 | 1.72 | 0.73 | 0.54 | 0.45 | 1.79 | 6% |
| 2015 | 1.81 | 0.79 | 0.59 | 0.44 | 1.78 | 6% |
| 2019 | 1.73 | 0.73 | 0.57 | 0.43 | 1.70 | 2% |
| 2022 | 1.58 | 0.67 | 0.51 | 0.40 | 1.63 | 1% |
| 2024 | 1.50 | 0.65 | 0.48 | 0.38 | 1.61 | 1% |
:::

:::{tab-item} Notes
```{note}
Ministry of Health [SINASC](https://datasus.saude.gov.br/nascidos-vivos-desde-1994) live-birth declarations, national files by mother's residence (DATASUS FTP), 2000–2024, counted by mother's age and order (previous live-born children plus one). Women by single year of age: [UN WPP 2024](https://population.un.org/wpp/downloads) female population at 1 July. Order-specific rates, not conditional on parity. Births with order or age not stated are spread pro rata; order is not stated for 13% of births in 2000, falling to 1% from 2022, which understates first births in the early years if most of them are first births. 1996–1999 are left out: order is not stated for 15–47% of births. SINASC's TFR is 4–8% below WPP's in 2000–2007 and within 4% in 2008–2023; years more than 5% below are dotted (2000–2004, 2006–2007 and 2024, when WPP's figure is a projection).

TFR 2.08 (2000), 1.72 (2010), 1.81 (2015), 1.50 (2024). 2015–2024: −0.31, first 0.14 (45%), second 0.11 (35%), third and later 0.06 (19%). First births 0.67–0.73 per woman in 2000–2010. SINASC's 2024 TFR is 0.11 below WPP's projection.
```
:::

::::

Brazil's decline in the 2000s was all second and later births. Since 2015 first births are the largest part, at 45%. This is similar to the recent trends in Uruguay and Mexico.

## The article's other charts

### TFR by region

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_tfr_by_region.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28957389. FT sources: UN World Population Prospects, national statistics agencies, Birth Gauge. Regional groupings and weights are the FT's and aren't documented.

Redrawn from the article's Flourish charts, as are those below; data in `analysis/FT/outputs/ft_birth_rates_everywhere.csv`. Eastern Asia 1.65 (2010) to 0.96 (2025); Latin America 2.06 to 1.39, with a drop of 0.18 from 2023 to 2024; Northern Europe and high-income average 1.39–1.40.
```
:::

::::

Latin America has fallen to the level of Northern Europe and the high-income average, and Eastern Asia to below one child per woman. Latin America's latest fall is large for one year.

### Mexico vs the US, FT series

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_mexico_vs_us.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28970599. FT sources: UN World Population Prospects, national statistics agencies, Birth Gauge. WPP's own figures are in the Mexico vs the US table above.
```
:::

::::

### Japan's working-age population

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_japan_productivity.html" style="width: 100%; height: 460px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28974152, 1995–2019. FT sources: World Bank, UN, and The Wealth of Working Nations (Fernández-Villaverde et al., 2024).

2019, 1995 = 100: GDP per working-age adult 142 (others 139–146), working-age share 85 (94–100), GDP per capita 120 (132–144).
```
:::

::::

Japan's GDP per working-age adult has grown in line with comparable countries. Its working-age share has fallen, so its GDP per person has not.

### Ideal vs actual family size

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_ideal_vs_actual.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28974495. "Actual" is the tempo-adjusted TFR. FT sources: Eurobarometer, Generations and Gender Survey, and South Korea's National Fertility and Family Health and Welfare Surveys. Survey years differ by country.

Ideal 2.3–2.5 in the UK, France and Finland; South Korea 2.22 to 1.96. Actual, 2011 to 2022: Finland 1.98 to 1.39, UK 1.92 to 1.63; South Korea 1.52 (2015) to 1.00 (2021).
```
:::

::::

Ideal family size barely moved in the UK, France and Finland and fell slightly in South Korea. The gap widened because actual fertility fell.

### Coupling at 25–34

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_coupling_25_34.html" style="width: 100%; height: 740px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28955750. FT sources: International Labour Organization, Arab Barometer, Demographic and Health Surveys, national statistics agencies. Some countries count only legal marriage; see [coupling trends](../detail/coupling-trends.md) for the ILO and UN series.

2015 to 2023: East Asia 54% to 48%, Latin America 57% to 52%, Middle East and north Africa 58% to 46%, South Asia 83–85%, Sub-Saharan Africa 63–64%.
```
:::

::::

Coupling fell in East Asia, Latin America and, most steeply, the Middle East and north Africa. It is unchanged in South Asia and Sub-Saharan Africa.

### Children per mother

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_children_per_mother.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28994739. FT sources: Human Fertility Database and Shaw (2025), On a microdemographic framework for decomposing contemporary fertility dynamics. The chart doesn't say what age range the share of women who are mothers covers. Years differ by country.

The FT drew the two measures on two y-axes; here they are two rows of panels. US 1995 to 2022: children per mother 2.33 to 2.58, share with children 85% to 64%. Chile 1995 to 2020: share 94% to 65%, children per mother 2.46 to 2.26.
```
:::

::::

Children per mother rose in the US while the share of women who have children fell. Chile's share fell sharply with a small fall in children per mother. This suggests the fall is mostly fewer women becoming mothers.

### Coupling by education

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_coupling_by_education.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28959991. FT sources: UK Household Longitudinal Study, UK Family Resources Survey, US Current Population Survey. UK 1992–2019, US 1980–2024.

Ages 25–34. US 1980–2024: non-graduates 70% to 49%, graduates 67% to 58%. UK 1992–2019: 71% to 56%, 66% to 61%.
```
:::

::::

Graduates used to be the less likely group to be in a couple and are now the more likely, in both the US and the UK. Coupling fell in both groups, much more among non-graduates.

### Coupling vs TFR

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_coupling_vs_tfr.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28957217. Both series are indexed to 2010 = 100. Coupling rate is marriage or any co-residential union, depending on the country's data. FT sources: OECD, Our World in Data, Demographic and Health Surveys, Arab Barometer, national statistics agencies.

Latest year, coupling and TFR indices: Finland 74 and 73, Mexico 80 and 82, Türkiye 79 and 73, South Korea 72 and 65, US 90 and 85.
```
:::

::::

Coupling and TFR have fallen by similar proportions in most countries. This doesn't separate fewer couples from fewer births per couple, which is on [couples vs births per couple](../detail/couples-vs-births-per-couple.md).

### Earnings of young women vs men

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_earnings_gap.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28989486. Women's average earnings as a % of men's at ages 24–28. FT sources: UK Household Longitudinal Study, US Current Population Survey.

Women's earnings as a share of men's. Bottom half, 1994–2021: UK 66% to 94%, US 40% to 68%. Top half, 1994–2023: 77–79% to 87% in both.
```
:::

::::

Women's earnings rose relative to men's in both halves of the distribution, and most in the bottom half.

### Socialising

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_socialising.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28973302: the FT's smoothed lines for 15–29-year-olds. Each panel uses a different measure and y-axis range, both taken from the FT. FT sources: American Time Use Survey, Korean Time Use Survey, European Social Survey.

Korea, 15–29, socialising in person: 42 minutes a day (1999), 20 (2024). US, 15–29, free time with others: 66% (2003), 52% (2024). Socialising at least weekly, 2002–2023: UK 88% to 72%, Europe 88% to 78%.
```
:::

::::

Young people spend less time with others in all the countries shown, with time socialising in person halving in Korea.

### Left–right placement

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ft/ft_br_left_right_by_sex.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
FT chart data, Flourish visualisation 28989105. Average self-placement on a 0–10 left–right scale, under-30s. FT source: European Social Survey; the countries pooled and the weighting aren't stated.

Without a degree, gap 0.54 points (2002) to 0.90 (2023); graduates 0.63–0.65. Moved left without a degree: women 0.79 points, men 0.43.
```
:::

::::

The gap between young men and women grew among those without a degree and was unchanged among graduates. The article says men "have not" moved; on its own data men without a degree moved left about half as far as women.
