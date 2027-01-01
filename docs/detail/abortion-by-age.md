# Abortion Rates

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

## Share of pregnancies ending in abortion

::::{tab-set}

:::{tab-item} Europe
```{raw} html
<iframe src="../_static/eurostat/abortion_share_europe.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} England & Wales by age
```{raw} html
<iframe src="../_static/ons/abortion_share_uk.html" style="width: 100%; height: 620px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**Europe**

| Country | 1980 | 1990 | 2000 | 2010 | 2023 |
|---|--:|--:|--:|--:|--:|
| England & Wales | 16.4% | 19.8% | 22.5% | 20.8% | 32.0% |
| France | | | | (2015) 21.6% | 26.5% |
| Spain | | 8.5% | 13.8% | 18.9% | 24.1% |
| Italy | 25.0% | 22.6% | 20.3% | 16.7% | 14.7% |
| Germany | 22.5% | 16.7% | 14.9% | 14.0% | 13.3% |
| Finland | 19.3% | 15.7% | 16.2% | 14.4% | 15.9% |
| Hungary | 35.2% | 41.8% | 37.8% | 30.9% | 19.4% |
| Czechia | 30.9% | 46.0% | 27.6% | 17.0% | 14.2% |
| Poland | 16.5% | 9.8% | 0.0% | 0.2% | 0.2% |

**England & Wales by age**

| Age | 2013 | 2022 |
|---|--:|--:|
| Under 20 | 49.9% | 63.7% |
| 20–24 | 31.1% | 47.1% |
| 25–29 | 18.1% | 28.3% |
| 30–34 | 12.9% | 20.1% |
| 35+ | 16.3% | 23.2% |
:::

:::{tab-item} Notes
```{note}
Europe. Eurostat [abortions](https://ec.europa.eu/eurostat/databrowser/view/demo_fabort/default/table) and [live births](https://ec.europa.eu/eurostat/databrowser/view/demo_gind/default/table). England & Wales uses [DHSC abortion statistics](https://www.gov.uk/government/statistics/abortion-statistics-for-england-and-wales-2023) (residents, 1968–2023) with HFD and ONS births. Sweden's series ends in 2010, Norway's in 2006 and the Netherlands' in 1997; France's starts in 1994.

Abortions as a share of births + abortions; miscarriages aren't counted. Eurostat has no French data for 1995–2014. Polish women who travel abroad or use pills by post aren't counted.

England & Wales by age. [DHSC abortion statistics](https://www.gov.uk/government/statistics/abortion-statistics-for-england-and-wales-2023) (England & Wales residents, Table 3b by age, 2013–2022) and [Human Fertility Database](https://www.humanfertility.org/) births by mother's age.
```
:::

::::

## All pregnancies by age

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/eurostat/abortion_by_age_small_multiples.html" style="width: 100%; height: 1690px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Log scale
```{raw} html
<iframe src="../_static/eurostat/abortion_by_age_small_multiples_log.html" style="width: 100%; height: 1690px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Sources are listed under [Sources and coverage](#sources-and-coverage). Abortions per 100 live births by the woman's age; miscarriages aren't counted. Countries with fewer than three years of data in the period are left out. On the shared log y-axis Poland (under 1 per 100) is off the scale.
```
:::

::::

## First and later pregnancies by age

::::{tab-set}

:::{tab-item} First
```{raw} html
<iframe src="../_static/eurostat/abortion_order_ratio_first_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Second
```{raw} html
<iframe src="../_static/eurostat/abortion_order_ratio_second_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Later
```{raw} html
<iframe src="../_static/eurostat/abortion_order_ratio_later_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} All
```{raw} html
<iframe src="../_static/eurostat/abortion_order_ratio_all_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Abortions per 100 births of the same order. All pregnancies: all abortions per 100 births at that age, with abortions of unknown parity included.

Abortions by parity: Eurostat [demo_fabortord](https://ec.europa.eu/eurostat/databrowser/view/demo_fabortord/default/table), 2007–2024, and for England & Wales DHSC Table 2 by age and parity, 2013–2023 ([collection](https://www.gov.uk/government/collections/abortion-statistics-in-england-and-wales)). Births by order: Eurostat [demo_fordagec](https://ec.europa.eu/eurostat/databrowser/view/demo_fordagec/default/table), and the [Human Fertility Database](https://www.humanfertility.org/) for England & Wales (to 2022). Births of unknown order and abortions of unknown parity are spread in proportion. Country-years with 15% or more of abortions of unknown parity are dropped, as are Serbia, Albania and Croatia. Only countries that publish abortions by previous live births are shown. Sweden's abortion tables give previous abortions, not previous births; Denmark's give no parity. England & Wales runs to 2022, when HFD births by order end, and uses DHSC's age groups (Under 20, 20–34, 35+), so its panels aren't directly comparable with the five-group panels. England & Wales splits out women with one child only from 2021, too few years to show second pregnancies.
```
:::

::::

## Abortions and births by country

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/eurostat/abortion_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Since 2013, indexed
```{raw} html
<iframe src="../_static/eurostat/abortion_change_index.html" style="width: 100%; height: 980px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Since 2013, pregnancies
```{raw} html
<iframe src="../_static/eurostat/abortion_change_pregnancies.html" style="width: 100%; height: 980px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Data: [`abortion_by_age.csv`](../_static/eurostat/abortion_by_age.csv) and, per woman, [`abortion_change.csv`](../_static/eurostat/abortion_change.csv).

Abortions and births as listed under [Sources and coverage](#sources-and-coverage). Women by age: Eurostat [demo_pjan](https://ec.europa.eu/eurostat/databrowser/view/demo_pjan/default/table) (women on 1 January, mean of the year and the next), ONS [mid-year population estimates](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland) for England & Wales from 2011, and [Human Fertility Database](https://www.humanfertility.org/) female exposures for Scotland, the United States, Japan and England & Wales before 2011. HFD ends in 2022 for Scotland, so its rates stop there. Under 20 is divided by women aged 15–19 and 35+ by women aged 35–44. The US population is the whole country while abortions and births cover 43 reporting areas, so US rates are understated by about a quarter; the change since 2013 is unaffected. Countries without data by age for 2013, or whose latest year is before 2018 (Russia), are left out.
```
:::

::::

## Abortions to women who already have a child

::::{tab-set}

:::{tab-item} Trend
```{raw} html
<iframe src="../_static/eurostat/abortion_parity_trend.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Absolute numbers
```{raw} html
<iframe src="../_static/eurostat/abortion_parity_abs.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Absolute numbers by age
```{raw} html
<iframe src="../_static/eurostat/abortion_parity_abs_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} By age
```{raw} html
<iframe src="../_static/eurostat/abortion_parity_by_age.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Per 100 births of the same order
```{raw} html
<iframe src="../_static/eurostat/abortion_order_ratio.html" style="width: 100%; height: 980px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Eurostat [demo_fabortord](https://ec.europa.eu/eurostat/databrowser/view/demo_fabortord/default/table) (abortions by age and number of previous live births, 2007–2024); DHSC Table 3a for England & Wales (a previous pregnancy ending in a live birth or stillbirth), and by age DHSC Table 2 from each year's data tables, 2013–2023 ([collection](https://www.gov.uk/government/collections/abortion-statistics-in-england-and-wales)); Public Health Scotland's archived parity table (2000–2021); Destatis for Germany from 2021; IGJ Tabel F for the Netherlands (2022–2024); CDC Abortion Surveillance reports for the US (2014–2015 and 2018–2022; the 40–45 reporting areas change from year to year, and California, Illinois, Maryland, New Hampshire, New York State and Wisconsin are always missing). Abortions with unknown parity are left out. Country-years with 15% or more unknown are dropped, as are Serbia (break in the series in 2021), Albania and Croatia (too patchy), Italy 2012 (50% against 59–61% either side) and Germany 2019 by age (the age cells cover only 60% of abortions). The data is in [`abortion_parity.csv`](../_static/eurostat/abortion_parity.csv).

Births by order come from Eurostat [demo_fordagec](https://ec.europa.eu/eurostat/databrowser/view/demo_fordagec/default/table), and for England & Wales and Scotland from the Human Fertility Database (to 2022). Births of unknown order and abortions of unknown parity are spread in proportion. Scotland has all ages only. Germany is covered 2009–2020 from Eurostat (with three years missing) and, for all ages only, 2021–2024 from Destatis. England & Wales by age uses DHSC Table 2 (below) against HFD births grouped the same way. The US is left out: CDC's abortion counts cover a changing 40–45 areas, so there are no matching births. The data is in [`abortion_order_ratio.csv`](../_static/eurostat/abortion_order_ratio.csv).

England & Wales covers 2013–2023. England & Wales uses DHSC's own age groups (Under 20, 20–34, 35+), so its panel isn't directly comparable with the five-group panels.
```
:::

::::

## Policy changes

| Country | In force | Change |
|---|---|---|
| Portugal | July 2007 | Abortion on request legal up to 10 weeks |
| England & Wales | 30 March 2020 | Both abortion pills can be taken at home after a phone or video consultation, as a temporary COVID measure |
| Scotland | 31 March 2020 | The same home-use approval |
| Germany | July 2022 | Ban on doctors advertising abortion (§219a) repealed |
| England & Wales | 30 August 2022 | Home use made permanent |
| Hungary | 15 September 2022 | Women must be shown the foetus's vital functions before an abortion |
| Spain | March 2023 | Three-day waiting period dropped; 16–17-year-olds can consent alone |
| Finland | 1 September 2023 | Abortion on request up to 12 weeks |

```{note}
DHSC [temporary approval of home use](https://www.gov.uk/government/publications/temporary-approval-of-home-use-for-both-stages-of-early-medical-abortion--2) (England, 30 March 2020; Wales issued its own); Scottish Government [CMO(2020)09](https://www.publications.scot.nhs.uk/files/cmo-2020-09.pdf) (31 March 2020); [Health and Care Act 2022, s.178](https://www.legislation.gov.uk/ukpga/2022/31/section/178) and DHSC [press release](https://www.gov.uk/government/news/at-home-early-medical-abortions-made-permanent-in-england-and-wales) (permanent from 30 August 2022); Germany, repeal of §219a StGB, [BGBl. I 2022 S. 1082](https://dejure.org/BGBl/BGBl%20I%202022,%201082), law of 11 July 2022, published 18 July; Finland, Ministry of Social Affairs and Health, [amendments to the Abortion Act](https://stm.fi/en/-/amendments-to-the-abortion-act-approved) (in force 1 September 2023); Spain, [Ley Orgánica 1/2023](https://www.boe.es/boe/dias/2023/03/01/pdfs/BOE-A-2023-5364.pdf) (BOE, 1 March 2023); Hungary, decree 29/2022 (IX. 12.) BM amending decree 32/1992, in force 15 September 2022 ([Böll Foundation summary](https://cz.boell.org/en/2022/10/19/heartbeat-decree-hungary)); Portugal, [Lei n.º 16/2007](https://diariodarepublica.pt/dr/detalhe/lei/16-2007-519464) of 17 April 2007, regulated by Portaria 741-A/2007 of 21 June 2007.
```

## Sources and coverage

```{note}
- Abortions: Eurostat [demo_fabort](https://ec.europa.eu/eurostat/databrowser/view/demo_fabort/default/table) (legally induced abortions by age of woman), replaced by national statistics where they exist:
  - England & Wales: DHSC [abortion statistics](https://www.gov.uk/government/collections/abortion-statistics-in-england-and-wales), residents, 2004–2023 (2014 tables for 2004–2012, 2023 tables for 2013–2023). DHSC has not yet published 2024.
  - Scotland: Public Health Scotland [terminations by health board and age](https://www.opendata.nhs.scot/dataset/termination-of-pregnancy-in-scotland), Scottish residents, 2000–2025.
  - Sweden: Socialstyrelsen [Statistik om aborter 2025](https://www.socialstyrelsen.se/publikationer/statistik-om-aborter-2025-2026-6-10342/), Table 1, 1983–2025. There is no data for 2013, and a new collection method from 2014 means later years aren't fully comparable with earlier ones.
  - Norway: FHI Abortregisteret [statistics bank](https://www.fhi.no/op/abortregisteret/statistikk-fra-abortregisteret/), table A2, 1979–2025.
  - Germany: Destatis [abortions by age group](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Gesundheit/Schwangerschaftsabbrueche/_inhalt.html), 2012–2025 (Eurostat before 2012).
  - Netherlands: IGJ annual Wafz reports ([2021](https://zoek.officielebekendmakingen.nl/blg-1050878.pdf), [2024](https://zoek.officielebekendmakingen.nl/blg-1220761.pdf)), 2020–2024. IGJ counts every abortion done in the Netherlands, about a tenth of them for women living abroad. Each year's age groups are scaled to the number for women living in the Netherlands, which assumes both groups have the same age mix.
- United States: CDC [Abortion Surveillance — United States, 2022](https://www.cdc.gov/mmwr/volumes/73/ss/ss7307a1.htm), Table 4, covering the 43 areas that reported every year from 2013 to 2022. California, DC, Florida, Maine, Maryland, New Hampshire, New Jersey, Tennessee and Wyoming are missing, so the counts cover about three-quarters of US births. CDC gives each age group's share of abortions and its abortion ratio; births in those areas are derived from the two, so they carry the rounding of the ratio (under 1%). 2022 is the latest year CDC has published.
- Japan: MHLW [Report on Public Health Administration and Services](https://www.mhlw.go.jp/toukei/saikin/hw/eisei_houkoku/24/dl/kekka5.pdf) (衛生行政報告例), abortions by age for fiscal years (April–March) 2003–2024, set against HFD births for the calendar year.
- Births: Eurostat [demo_fasec](https://ec.europa.eu/eurostat/databrowser/view/demo_fasec/default/table) (live births by mother's age, 2007–2024), with the [Human Fertility Database](https://www.humanfertility.org/) for earlier years and for Japan. England & Wales uses [ONS birth registrations](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/birthsinenglandandwalesbirthregistrations) and Scotland the [NRS births time series](https://nrscotland.gov.uk/publications/births-time-series-data-2024). Where abortions run to 2025 but births stop at 2024, 2025 is left out.
- Age groups are Under 20, 20–24, 25–29, 30–34 and 35+, because DHSC publishes 35 and over as one group. Abortions or births of unknown age are spread across the known groups in proportion. Country-years missing an age group, or with 10% or more of abortions of unknown age, are left out (this drops Armenia, Moldova, Montenegro and Ukraine).
- Countries report abortions to their own residents differently, and abortions done abroad or with pills obtained outside the health system aren't counted. Poland's near-zero figures reflect its law, not an absence of abortion; Albania's figures look too low to be complete.
- Not covered: Denmark after 2014 (its register has moved to an interactive databank with no download), Belgium after 2011, France 2008–2013 (missing from Eurostat; France's own open data starts in 2016), Ireland, Austria, Greece after 2003 and Northern Ireland. Canada publishes abortions by age, but in groups (17 and under, 18–24) that don't match the ones here.
```
