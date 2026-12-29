# Unused plots

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Charts taken off their pages, or never used on one, kept here for reference.

## Coupling against first-birth rates, by country (dropdowns)

From [Coupling](#with-child-ilo), where a grid of fixed age pairs replaced it.

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ilo/coupling_vs_cond_asfr.html" style="width: 100%; height: 600px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
First births per childless woman from the [Human Fertility Database](https://www.humanfertility.org/) (conditional fertility rates `mi`, pooled over the chosen ages with childless-women exposures `exposRRpa` as weights; % with a child = 100 minus childless women's share of all female exposure at that age and year, from `exposRRpa`); UK from the ONS England and Wales reconstruction (ages 21 and over only; % with a child from cohort table 3). Coupling from ILOSTAT where it records cohabitation, from national registers for Denmark, Finland and the Netherlands, the CPS for the US, otherwise from the FT. Country sources and years are in the Notes tab of [the full-age grid](#coupling-over-30).

Every country with both a coupling series and conditional first-birth rates: 13 countries. Each arrow is a country's straight-line trend from 2010 (Belarus from 2016) to its latest year, labelled with its country code; the lighter line is the trend before 2010. The y dropdown also offers the share of women with a child by 25, 30, 35 or 40. The coupling dropdown also has 5-year groups, which exist only for the register countries (Denmark, Finland, Netherlands); the US, Spain, Poland and the UK have 25–34 only.
```
:::

::::

## Young adults in a couple against first-birth rates (dropdowns)

From [Coupling](#with-child-eurostat-18-24), which now shows women 18–24 in a couple against % with a child by 21 and by 25.

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/eurostat/coupling_vs_cond_asfr_eurostat_trends.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Eurostat [household composition table](https://ec.europa.eu/eurostat/databrowser/view/lfst_hhindws/default/table) (EU Labour Force Survey), adults living in a couple (married or cohabiting, in their own couple household) over all persons in the group; people living with their parents are not counted as in a couple. First-birth rates and % with a child from the Human Fertility Database as on Coupling and motherhood; UK births are England and Wales (ONS reconstruction, ages 21 and over, so no first-birth rate at 20–24). 20 countries have both. EU-LFS household data has a methodology break in 2021. Denmark, Sweden and Norway start hidden (click their names to show them): Denmark and Sweden jump 15–25 points between years at 25–49 and Denmark falls to 1% at 18–24, which look like series breaks; Norway has data only from 2021, at about 3%.
```
:::

::::

(coupling-un-first-birth)=
## Coupling by 5-year age against first-birth rates, UN data

From [Partnership formation](../factors/partnership-formation.md).

::::{tab-set}

:::{tab-item} Chart

```{raw} html
<iframe src="../_static/un/coupling_vs_cond_asfr_un.html" style="width: 100%; height: 600px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
Coupling from UN World Marriage Data 2019 ([Coupling over time](coupling-trends.md), women); first-birth rates from the Human Fertility Database, pooled over the chosen single ages with childless-women exposures as weights. Countries: Austria, Belarus, Bulgaria, Canada, Chile, Czechia, Denmark, Estonia, Hungary, Japan, S Korea, Lithuania, Norway, Poland, Russia, Sweden, Ukraine. Finland, Iceland, Ireland and Taiwan have UN and HFD data but fewer than two years in common.

Coupling from the UN series, women married or in a union, by 5-year age group, against first births per childless woman. 17 countries; one point per census or survey year, so most lines have 3–6 points. Each arrow is a country's straight-line trend from its first to its latest year, labelled with its country code; faint points are every year. The y dropdown also offers the share of women with a child by 25, 30, 35 or 40.
```

:::

::::

(coupling-over-30)=
## Coupling and motherhood, all ages

The full versions of the charts on [Coupling](../background/coupling.md), which shows ages 30 and under and years from 2000 only, and the UN and DHS grids, which have too few census and survey years since 2010 for that page.

### ILO, FT and national registers, 15–24 and 25–34

::::{tab-set}

:::{tab-item} Chart

```{raw} html
<iframe src="../_static/ilo/coupling_vs_mothers_grid.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio over time

```{raw} html
<iframe src="../_static/ilo/coupling_vs_mothers_grid_ratio.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

| Country | Coupling source | Years |
|---|---|---|
| Canada, Japan, S Korea | ILO, women | 2000–2023/24 |
| Chile, Russia, Belarus | ILO, women | 2010–2020, 2010–2018, 2016–2018 |
| Denmark, Finland, Netherlands | National registers, women, any age | 1990–2025, 1992–2024, 1995–2023 |
| US | CPS (Census AD-3), women, 25–34 | 1990–2023 |
| Spain | FT, both sexes, 25–34 | 1991–2022 |
| Poland | FT, both sexes, 25–34 | 2001–2017 |
| UK | FT, both sexes, 25–34; births England and Wales | 1992–2019 |

```{note}
First births per childless woman from the [Human Fertility Database](https://www.humanfertility.org/) (conditional fertility rates `mi`, pooled over the chosen ages with childless-women exposures `exposRRpa` as weights; % with a child = 100 minus childless women's share of all female exposure at that age and year, from `exposRRpa`). UK % with a child is England and Wales: ONS [fertility for those born in different years](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/datasets/childbearingforwomenbornindifferentyearsreferencetable), table 3 from age 20 and table 2 (to the nearest percentage point) at 16–19, averaged over single ages without population weights. Coupling from ILOSTAT where it records cohabitation, from the national sources on [Coupling over time](coupling-trends.md) for Denmark, Finland, the Netherlands and the US, otherwise from the FT. HFD countries with no coupling series (e.g. France, Germany, Sweden) are left out. % with a child follows the same birth cohorts two years on: women at the coupling ages plus 2, two years after the coupling year (childless and all women's exposures summed over those ages), plotted at the coupling year, so the last two coupling years have no value.
```

:::

::::

### National registers, ages 25, 30 and 35

::::{tab-set}

:::{tab-item} Denmark, Finland, Netherlands
```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} US
```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends_us.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Ratio over time

```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends_ratio.html" style="width: 100%; height: 750px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
Couples: women living with a spouse or partner (married, registered or cohabiting) over all women of that age, from national registers: [CBS StatLine 37620](https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37620/table) (Netherlands), Statistics Denmark [FAM100N](https://www.statbank.dk/FAM100N) over [BEFOLK1](https://www.statbank.dk/BEFOLK1), Statistics Finland [12c6](https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__perh/statfin_perh_pxt_12c6.px/); US Census Bureau [Table AD-3](https://www.census.gov/data/tables/time-series/demo/families/adults.html) (CPS ASEC), which gives only 18–24 and 25–34. % with a child: 100 minus childless women's share of all women at that age and year, from the [Human Fertility Database](https://www.humanfertility.org/) (`exposRRpa`), pooled over the same ages for the US. More by age and year on [Coupling over time](coupling-trends.md).
```

:::

::::

### UN, 5-year age groups to 34

::::{tab-set}

:::{tab-item} Chart

```{raw} html
<iframe src="../_static/un/coupling_vs_mothers_grid_un.html" style="width: 100%; height: 1500px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio over time

```{raw} html
<iframe src="../_static/un/coupling_vs_mothers_grid_un_ratio.html" style="width: 100%; height: 1500px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
Coupling from UN World Marriage Data 2019 ([Coupling over time](coupling-trends.md), women married or in a union), one point per census or survey year; the same countries and coupling series as on [Coupling by 5-year age against first-birth rates](#coupling-un-first-birth). % with a child at single ages from the [Human Fertility Database](https://www.humanfertility.org/) (100 minus childless women's share of all female exposure at that age and year, from `exposRRpa`). End-of-range ratios divide % with a child by the end age by the coupling share averaged over the whole age range, youngest ages included, so they run above the middle-of-range ratios even if every mother is in a couple.
```

:::

::::

### DHS countries, 5-year age groups to 34

::::{tab-set}

:::{tab-item} Chart

```{raw} html
<iframe src="../_static/dhs/coupling_vs_mothers_un_grid.html" style="width: 100%; height: 850px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio over time

```{raw} html
<iframe src="../_static/dhs/coupling_vs_mothers_un_grid_ratio.html" style="width: 100%; height: 850px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
\% with a child from the [DHS Program API](https://api.dhsprogram.com/) (indicator `FE_CEBA_W_CH0`, women with no children ever born, by 5-year age group), DHS surveys of all women only. Coupling from UN World Marriage Data 2019 ([Coupling over time](coupling-trends.md), women married or in a union), one point per survey year, usually from the same DHS survey. 30 countries with at least two such years.

\% with a child from [Demographic and Health Surveys](https://dhsprogram.com/) (DHS), by 5-year age group, for countries not in the Human Fertility Database. Each arrow is a country's straight-line trend from its first to its latest survey year.
```

:::

::::

### DHS countries, ILO, FT and UN coupling (dropdowns)

::::{tab-set}

:::{tab-item} ILO, national and FT coupling
```{raw} html
<iframe src="../_static/dhs/coupling_vs_mothers.html" style="width: 100%; height: 600px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} UN coupling, 5-year ages
```{raw} html
<iframe src="../_static/dhs/coupling_vs_mothers_un.html" style="width: 100%; height: 600px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Ratio over time

```{raw} html
<iframe src="../_static/dhs/coupling_vs_mothers_ratio.html" style="width: 100%; height: 850px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
\% with a child from the [DHS Program API](https://api.dhsprogram.com/) (indicator `FE_CEBA_W_CH0`, women with no children ever born, by 5-year age group), DHS surveys of all women only; surveys of ever-married women (most of Egypt, Jordan, Pakistan and Bangladesh) are left out. HFD rows: childless women's share of all women in the age group, from the [Human Fertility Database](https://www.humanfertility.org/) (`exposRRpa`). Coupling from ILOSTAT (women) for 14 DHS countries, FT (both sexes, 25–34) for Angola, Cambodia, Ghana, India, Kenya and Nigeria; UN tab: UN World Marriage Data ([Coupling over time](coupling-trends.md)), 30 DHS countries, one point per survey year, usually from the same DHS survey.
```
:::

::::

(with-child-un-dhs)=
### Mothers outside couples, DHS countries

At the same coupling rate, DHS countries have far more mothers than HFD countries. In South Africa and Namibia almost half of women aged 25–29 are mothers outside a couple, so coupling there says little about first births.

| Latest survey, women aged 25–29 | Married or in a union | With a child |
|---|--:|--:|
| South Africa 2016 | 35.7% | 84.7% |
| Namibia 2013 | 37.5% | 82.7% |
| Colombia 2010 | 60.2% | 75.2% |
| Philippines 2017 | 70.7% | 70.4% |
| Ukraine 2012 (HFD) | 70.0% | 61.2% |
| Sweden 2012 (HFD) | 73.3% | 35.0% |
| Japan 2015 (HFD) | 38.0% | 25.2% |

```{note}
DHS rows: \% with a child from the [DHS Program API](https://api.dhsprogram.com/) (indicator `FE_CEBA_W_CH0`, women with no children ever born, by 5-year age group), DHS surveys of all women only; married or in a union from UN [World Marriage Data 2019](https://www.un.org/development/desa/pd/data/world-marriage-data), usually from the same DHS survey. HFD rows: childless women's share of all women aged 25–29 from the [Human Fertility Database](https://www.humanfertility.org/) (`exposRRpa`), coupling from the same UN data.
```

## US birth rates by education, by birth year (Lexis)

Goes with [Birth rates by age and education](../factors/education-age-curves.md), which shows the same rates as curves by age.

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/eurostat/education_lexis_us_birth.html" style="width: 100%; height: 1420px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
US Census Bureau [American Community Survey 1-year PUMS](https://www.census.gov/programs-surveys/acs/microdata.html), 2008, 2010, 2012, 2015, 2017, 2019, 2022 and 2024, weighted. Years between surveys are interpolated in a straight line at each age. Women enrolled in school are left out, so the group without a diploma is a selected one at young ages. Graduates are shown from age 21.

A birth is one reported in the past 12 months, and rates are 3-year moving averages across age. Birth year is survey year minus age, so it can be a year out. Education is at the survey, so women can move to a higher group as they age, and a group is not exactly the same women along a birth year.
```
:::

::::
