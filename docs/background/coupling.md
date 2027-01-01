# Coupling

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Women in a couple have substantially higher fertility rates than those who are not. Around 2010, young women in a couple in the US and in England and Wales had about 3 and 6 times the birth rate of those not in a couple. The gap has since widened to about 5 and 8 times ([Births in and outside couples](#births-in-and-outside-couples)).

## Fewer Couples, even fewer Children

The Financial Times did [an article](https://www.ft.com/content/43e2b4f6-5ab7-4c47-b9fd-d611c36dad74) relating coupling rates to TFR (charts on [Coupling rates over time](../detail/coupling-trends.md), TFR split on [Fewer couples or fewer births per couple](../detail/couples-vs-births-per-couple.md)). Let's compare against the reductions in fertility in younger women, where the bulk of fertility decline has occurred, instead of TFRs which include older women.

## In a couple since 2000

::::{tab-set}

:::{tab-item} 2010 = 100
```{raw} html
<iframe src="../_static/hfd/coupling_since_2000.html" style="width: 100%; height: 680px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Absolute
```{raw} html
<iframe src="../_static/hfd/coupling_since_2000_abs.html" style="width: 100%; height: 680px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Log scale
```{raw} html
<iframe src="../_static/hfd/coupling_since_2000_log.html" style="width: 100%; height: 900px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
In a couple: married or cohabiting, share of all women in the age group. Denmark, Finland and the Netherlands: national registers, yearly ([FAM100N](https://www.statbank.dk/FAM100N), [12c6](https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__perh/statfin_perh_pxt_12c6.px/), [CBS 37620](https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37620/table)). The other countries have points for census or survey years only. Canada: census, 2001 from UN [World Marriage Data 2019](https://www.un.org/development/desa/pd/data/world-marriage-data), 2006–2021 from Statistics Canada [98-10-0125-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=9810012501). Japan and South Korea: census, 2000 and 2015 from the UN, 2005, 2010 and 2020 from IPSS [Population Statistics](https://www.ipss.go.jp/syoushika/tohkei/Popular/Popular2025.asp?chap=0) and KOSIS [DT_1IN1005](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1IN1005); these count marriage. UK: 2001 and 2011 from Eurostat [cens_01nhtype](https://ec.europa.eu/eurostat/databrowser/view/cens_01nhtype/default/table) and [cens_11fs_r3](https://ec.europa.eu/eurostat/databrowser/view/cens_11fs_r3/default/table), 2021 from the ONS [census](https://www.ons.gov.uk/datasets/create) for England and Wales, taken during a lockdown; there is no comparable share for 20–24. US: [American Community Survey](https://www.census.gov/programs-surveys/acs/microdata.html) 1-year PUMS, yearly 2008–2024 (2020 from the Census Bureau's experimental release, with experimental weights), which misses couples where neither partner is the householder. Canada and the UK had no 2010 census, so their 2010 value in the 2010 = 100 chart is interpolated between the censuses either side.

Births and first births per woman of that age (ASFR), whatever her partnership: [Human Fertility Database](https://www.humanfertility.org). UK births are for England and Wales, whose first births start in 2013, so they are missing from the 2010 = 100 chart. South Korea has a wider vertical scale in the 2010 = 100 chart, marked on the right.
```
:::

::::

## Difficulties comparing coupling and fertility

There are a few difficulties in comparing coupling rates with fertility rates:

- Data on people in relationships is less available than data on fertility rates. This makes it a less useful indicator for current trends, but may allow trends to be understood from previous years.
- Social norms have changed with time. In western countries especially, couples have kids outside marriage more than in the past, making marriage rates a less useful metric.
- Studies and articles relating coupling rates and fertility rates often use TFR. TFR is difficult to reason around as it includes second and n-th births, which makes it sensitive to when couples form AND the desire for multiple children. My preference is to use metrics like % with child, or conditional age specific fertility rates when comparing against new couples forming, which do not suffer these issues. However, these require birth order data, which is not always available.
- Coupling rate data often aggregates ages, which makes trends that change with cohort take time to show up against noise in surveys. This is especially troublesome when the data is aggregated into 10 year buckets, eg 25-34, as trends in older women may mask trends in younger women. The recent fertility declines since the 2010s have seen lower birth rates in younger women, below 30, and slightly higher birth rates at older ages. This makes it difficult to pick a single age for statistics for comparison against coupling rates.

## Couples and mothers

The share of women in couples is a stock, so it shouldn't be compared against fertility rates, which are flows. Childlessness is a stock, so let's compare against that. This isn't straightforward, as there's a lag between couples forming and having children. A 2-year lag has been assumed for simplicity, though in reality it will vary with country and age, and changes with year.

:::::{dropdown} How to read these charts

If fewer couples were the only cause of fewer mothers, the share of women with a child would fall in step with the share in a couple. Comparing the two shows whether fewer women form couples, or fewer women in couples go on to have a child. Both axes are shares of all women at that age, drawn at the same scale, so the direction of a country's arrow shows which share changed. The arrow runs along the trend from 2010 to the latest year, and the lighter line behind it is the trend before 2010.

```{raw} html
<svg viewBox="0 0 360 250" role="img" aria-label="Arrow directions on a chart of % in a couple (x) against % with a child (y)" style="max-width: 360px; width: 100%; display: block; margin: 0.5em auto; color: var(--color-foreground-primary);">
<defs>
<marker id="ah-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#d95f02"/></marker>
<marker id="ah-b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#1b9e77"/></marker>
<marker id="ah-c" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7570b3"/></marker>
<marker id="ah-d" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#e7298a"/></marker>
</defs>
<line x1="40" y1="215" x2="340" y2="215" stroke="currentColor" stroke-width="1.2"/>
<line x1="40" y1="215" x2="40" y2="15" stroke="currentColor" stroke-width="1.2"/>
<text x="340" y="235" text-anchor="end" font-size="12" fill="currentColor">% in a couple &#8594;</text>
<text x="16" y="215" font-size="12" fill="currentColor" transform="rotate(-90 16 215)">% with a child &#8594;</text>
<circle cx="190" cy="115" r="3.5" fill="currentColor"/>
<line x1="190" y1="115" x2="190" y2="195" stroke="#d95f02" stroke-width="2.5" marker-end="url(#ah-a)"/>
<text x="200" y="178" font-size="13" font-weight="bold" fill="#d95f02">A</text>
<line x1="190" y1="115" x2="133" y2="172" stroke="#1b9e77" stroke-width="2.5" marker-end="url(#ah-b)"/>
<text x="116" y="186" font-size="13" font-weight="bold" fill="#1b9e77">B</text>
<line x1="190" y1="115" x2="110" y2="115" stroke="#7570b3" stroke-width="2.5" marker-end="url(#ah-c)"/>
<text x="92" y="119" font-size="13" font-weight="bold" fill="#7570b3">C</text>
<line x1="190" y1="115" x2="247" y2="58" stroke="#e7298a" stroke-width="2.5" marker-end="url(#ah-d)"/>
<text x="252" y="54" font-size="13" font-weight="bold" fill="#e7298a">D</text>
</svg>
```

- **A, straight down:** couples form at a constant rate but fewer women have a child by that age.
- **B, diagonal down and left (45°):** every lost couple is one fewer mother.
- **C, straight left:** fewer couples but no fewer mothers, so the women who no longer form couples were not the ones having children, or have them outside a couple.
- **D, diagonal up and right:** more couples and more mothers, point for point.

The dashed lines through the origin each mark a constant ratio of mothers to coupled women. An arrow along one means there are fewer couples with the same number of mothers per couple. An arrow crossing them downward means mothers per couple fell as well, and one crossing them upward means mothers per couple rose. This is a simplification, as shares of all women do not say whether the mothers are the women in couples.

It takes couples 2–5 years to have a first child ([Couple to first birth](../detail/union-to-first-birth.md)), so many women in couples near the top of an age range have their first child after it. The **+2** tabs compare the share of women in a couple with the share of the same women who have a child two years on, which covers most of that gap; the **+0** tabs compare the two in the same year.

Mothers per coupled woman over time is in the **Ratio** tabs. A flat line means fewer couples explain the fall in mothers, and a falling line means they do not explain all of it. Mothers outside a couple raise the ratio, so it can exceed 1.

:::::

(with-child-eurostat-18-24)=
### Eurostat and US, 18–24

In almost all of Western and Southern Europe, Finland, Estonia and the US, **fewer young women are in a couple than in 2010, and fewer have a child.** In most of these countries the share with a child fell by a larger proportion than the share in a couple, so fewer couples explain only part of the fall in young mothers. In Spain, Portugal, Ireland and the Netherlands couples fell by about as much as mothers, or more, so there fewer couples could account for all of it.

In contrast, the share in a couple rose in most of Central and Eastern Europe, while the share with a child generally still fell. This suggests young women in couples there are having their first child later, or not at all. Fewer couples are therefore a large part of the fall in young mothers in the first group, but the trend is not common to every country.

::::{tab-set}

:::{tab-item} +2

```{raw} html
<iframe src="../_static/eurostat/coupling_vs_cond_asfr_eurostat_default_lead.html" style="width: 100%; height: 700px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} +0

```{raw} html
<iframe src="../_static/eurostat/coupling_vs_cond_asfr_eurostat_default.html" style="width: 100%; height: 700px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio, +2

```{raw} html
<iframe src="../_static/eurostat/coupling_vs_cond_asfr_eurostat_ratio_lead.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio, +0

```{raw} html
<iframe src="../_static/eurostat/coupling_vs_cond_asfr_eurostat_ratio.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
Eurostat [household composition table](https://ec.europa.eu/eurostat/databrowser/view/lfst_hhindws/default/table) (EU Labour Force Survey), adults living in a couple (married or cohabiting, in their own couple household) over all persons in the group. A couple sharing a home with parents or other adults counts as "another type of household", not as a couple, so the share is low where young couples live with family: in Croatia in 2020, 1.1k of 138k women 18–24 were in a couple household and 135.9k in another type. US: Census Bureau [Table AD-3](https://www.census.gov/data/tables/time-series/demo/families/adults.html) (CPS ASEC), women 18–24 living with a spouse or partner, 2006–2023; unlike EU-LFS it counts couples living in someone else's household, such as with parents, so its level runs higher. First-birth rates and % with a child from the Human Fertility Database as in the charts below; UK births are England and Wales (ONS reconstruction, ages 21 and over, so no first-birth rate at 20–24). UK % with a child is England and Wales: ONS [fertility for those born in different years](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/datasets/childbearingforwomenbornindifferentyearsreferencetable), table 3 from age 20 and table 2 (to the nearest percentage point) at 16–19, averaged over single ages without population weights. 20 European countries have both. EU-LFS household data has a methodology break in 2021. Denmark, Sweden and Norway start hidden (click their names to show them): Denmark and Sweden jump 15–25 points between years at 25–49 and Denmark falls to 1% at 18–24, which look like series breaks; Norway has data only from 2021, at about 3%. Arrows start in 2010, or 2011 for Denmark. Values Eurostat flags u (low reliability) are drawn but left out of the trend arrows and the lines before 2010, are marked on hover, and are dashed on the ratio lines: Croatia in every year but 2022, Bulgaria 2015–2016 and 2019–2023, Denmark, Ireland, Slovakia and Slovenia from 2020–2021, Lithuania 2006–2008, Norway 2021 and 2023. Ratio lines are centred 3-year averages (geometric means of the years within one year either side; 2 years at the ends), with each year's value as a faint dot; a line segment is dashed where any year in its average is flagged. The averages straddle the 2021 EU-LFS break. % with a child is childless and all women's exposures summed over the ages. In the +0 tabs it is for the coupling ages and year; in the +2 tabs it follows the same birth cohorts two years on (the coupling ages plus 2, two years after the coupling year), plotted at the coupling year, so the last two coupling years have no value.

\% with a child from the [Human Fertility Database](https://www.humanfertility.org/), at single years of age. Ratio axes are logarithmic.
```

:::

::::

(with-child-ilo)=
### ILO, national registers and surveys, 15–24 and 25–34

::::{tab-set}

:::{tab-item} +2

```{raw} html
<iframe src="../_static/ilo/coupling_vs_mothers_one_2000_lead.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} +0

```{raw} html
<iframe src="../_static/ilo/coupling_vs_mothers_one_2000.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio, +2

```{raw} html
<iframe src="../_static/ilo/coupling_vs_mothers_grid_2000_lead_ratio.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio, +0

```{raw} html
<iframe src="../_static/ilo/coupling_vs_mothers_grid_2000_ratio.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

| Country | Coupling source | Years |
|---|---|---|
| Canada, Japan, S Korea | ILO, women | 2000–2023/24 |
| Chile, Russia, Belarus | ILO, women | 2010–2020, 2010–2018, 2016–2018 |
| Denmark, Finland, Netherlands | National registers, women | 2000–2025, 2000–2024, 2000–2023 |
| US | CPS ASEC, women, 25–34 only | 2000–2023 |
| Spain, Poland, UK | FT, both sexes, 25–34 only | 2000–2022, 2001–2017, 2000–2019 |

```{note}
First births per childless woman from the [Human Fertility Database](https://www.humanfertility.org/) (conditional fertility rates `mi`, pooled over the chosen ages with childless-women exposures `exposRRpa` as weights; % with a child = 100 minus childless women's share of all female exposure at that age and year, from `exposRRpa`). Coupling from ILOSTAT where it records cohabitation, otherwise from the national registers on [Coupling rates over time](../detail/coupling-trends.md) for Denmark, Finland and the Netherlands. The US, Spain, Poland and the UK have coupling at 25–34 only, from the CPS (US) and the FT's series (Spain, Poland, UK; both sexes) on [Coupling rates over time](../detail/coupling-trends.md); the US 18–24 is on the [Eurostat chart](#with-child-eurostat-18-24). UK % with a child is England and Wales: ONS [fertility for those born in different years](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/datasets/childbearingforwomenbornindifferentyearsreferencetable), table 3 from age 20 and table 2 (to the nearest percentage point) at 16–19, averaged over single ages without population weights. HFD countries with no coupling series (e.g. France, Germany, Sweden) are left out. Arrows start in 2010, or 2016 for Belarus, which has too few years for an arrow in the +2 tab. Years before 2000 are left out; all years are on [More coupling rate charts](#coupling-over-30). % with a child is childless and all women's exposures summed over the ages. In the +0 tabs it is for the coupling ages and year; in the +2 tabs it follows the same birth cohorts two years on (the coupling ages plus 2, two years after the coupling year), plotted at the coupling year, so the last two coupling years have no value.
```

:::

::::

### National registers

Denmark, Finland and the Netherlands provide data unaggregated by each age. These show the trends in coupling can also be seen in motherhood rates. This data also shows that **the decline in coupling is larger at younger ages.**

::::{tab-set}

:::{tab-item} Contours
```{raw} html
<iframe src="../_static/nso/coupling_mothers_contour.html" style="width: 100%; height: 760px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes

```{note}
Couples: women living with a spouse or partner (married, registered or cohabiting) over all women of that age, from national registers: [CBS StatLine 37620](https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37620/table) (Netherlands), Statistics Denmark [FAM100N](https://www.statbank.dk/FAM100N) over [BEFOLK1](https://www.statbank.dk/BEFOLK1), Statistics Finland [12c6](https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__perh/statfin_perh_pxt_12c6.px/). % with a child: 100 minus childless women's share of all women at that age and year, from the [Human Fertility Database](https://www.humanfertility.org/) (`exposRRpa`). Colour is % in a couple and lines are % with a child at the same age, every 10 points, over single ages 18–45. Birth cohort is calendar year minus age; age and cohort are on the same scale, so calendar years run at 45°. Cohorts born before 1980 are left out. Charts by age and with a lag are on [Coupling and motherhood rates in national registers](../detail/couples-and-mothers-registers.md).
```

:::

::::

## Births in and outside couples

Although England and Wales and the US both have fewer young women in couples than in 2010, most of the fall in fertility under 30 comes from lower birth rates among women both in and out of couples.

In England and Wales most of the fall is from women in couples having fewer children. Their birth rate fell by about a quarter from 2010 to 2019. The birth rate outside couples fell by a similar proportion, but most births are to women in couples so this contributes less.

In the US, by contrast, most of the fall at 20–24 is in births to women not in a couple, whose birth rate fell by more than a third over the same years. From the mid-30s, however, US birth rates have risen among women both in and out of couples.

Births per coupled woman also fall when couples form later, as a woman in a couple at a given age has then been in it for less time. Part of the fall in births per couple is therefore a result of later coupling ([Fewer couples or fewer births per couple](../detail/couples-vs-births-per-couple.md)).

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/hfd/births_by_union_young.html" style="width: 100%; height: 700px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Log scale
```{raw} html
<iframe src="../_static/hfd/births_by_union_young_log.html" style="width: 100%; height: 700px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} US by single age
```{raw} html
<iframe src="../_static/acs/births_by_union_age_us.html" style="width: 100%; height: 520px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} US % in a couple by age
```{raw} html
<iframe src="../_static/acs/coupled_by_age_us.html" style="width: 100%; height: 520px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**Change in births per 1,000 women of that age**

| | Years | Births per 1,000 women | Fewer couples | Births per coupled woman | Births per uncoupled woman |
|---|---|--:|--:|--:|--:|
| US 20–24 | 2008–2024 | 96 → 47 | −5 | −16 | −28 |
| US 25–29 | 2008–2024 | 123 → 87 | −5 | −16 | −14 |
| England and Wales 15–29 | 2010–2024 | 69 → 41 | −5 | −15 | −8 |

**Rates**

| | Years | % in a couple | Births per 1,000 women in a couple | Births per 1,000 women not in a couple |
|---|---|--:|--:|--:|
| US 20–24 | 2008–2024 | 24 → 20 | 202 → 131 | 62 → 26 |
| US 25–29 | 2008–2024 | 51 → 47 | 177 → 144 | 66 → 38 |
| England and Wales 15–29 | 2010–2024 | 34 → 30 | 154 → 108 | 24 → 13 |

**US, births per 1,000 women in a couple, by single age**

| Age | 2008–2010 | 2013–2015 | 2017–2019 | 2022–2024 |
|---|--:|--:|--:|--:|
| 20 | 230 | 190 | 172 | 126 |
| 22 | 203 | 174 | 160 | 135 |
| 25 | 165 | 152 | 139 | 134 |
| 27 | 166 | 157 | 149 | 144 |
| 30 | 157 | 153 | 155 | 148 |
| 32 | 143 | 143 | 145 | 146 |
| 35 | 103 | 103 | 110 | 118 |
| 37 | 73 | 75 | 77 | 89 |
| 40 | 36 | 35 | 38 | 46 |

**US, births per 1,000 women not in a couple, by single age**

| Age | 2008–2010 | 2013–2015 | 2017–2019 | 2022–2024 |
|---|--:|--:|--:|--:|
| 20 | 54 | 41 | 31 | 19 |
| 22 | 63 | 52 | 40 | 29 |
| 25 | 63 | 50 | 46 | 38 |
| 27 | 63 | 54 | 50 | 44 |
| 30 | 49 | 48 | 49 | 44 |
| 32 | 47 | 47 | 48 | 44 |
| 35 | 34 | 32 | 37 | 38 |
| 37 | 26 | 28 | 32 | 32 |
| 40 | 14 | 15 | 19 | 25 |

**US, % of women in a couple, by single age**

| Age | 2008–2010 | 2013–2015 | 2017–2019 | 2022–2024 |
|---|--:|--:|--:|--:|
| 20 | 11 | 9 | 9 | 9 |
| 22 | 23 | 19 | 18 | 20 |
| 25 | 42 | 36 | 34 | 38 |
| 27 | 50 | 46 | 45 | 48 |
| 30 | 59 | 56 | 55 | 56 |
| 32 | 63 | 61 | 61 | 61 |
| 35 | 65 | 63 | 63 | 65 |
| 37 | 67 | 65 | 65 | 67 |
| 40 | 66 | 64 | 65 | 67 |
:::

:::{tab-item} Notes
```{note}
US: American Community Survey [1-year PUMS](https://www2.census.gov/programs-surveys/acs/data/pums/) person records, every year 2008–2024; 2020 is the Census Bureau's [experimental release](https://www.census.gov/programs-surveys/acs/data/experimental-data/2020-1-year-pums.html), with experimental weights for pandemic nonresponse, so it is less comparable with other years; births = gave birth in the past 12 months; couple = married with spouse present, or the household reference person or her unmarried partner, which misses cohabiting couples where neither partner is the householder. ACS birth rates at 20–24 run 5–14% below the vital-statistics rates (NCHS births via the [Human Fertility Database](https://www.humanfertility.org/)), so the ACS fall there is slightly steeper (−45% against −40%, 2010–2024); at 25–29 they are within 8% either way. England and Wales: ONS [birth registrations](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/birthsinenglandandwalesbirthregistrations), tables 6 and 10; couple births = within marriage or civil partnership, or jointly registered by parents at the same address; couple shares from ONS [living arrangements](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesbymaritalstatusandlivingarrangements) (Labour Force Survey), which gives one group under 30 (18–29 in 2025), 2002–2025. Couple status is at the survey or registration, not at conception. In England and Wales most of the fewer-couples part comes after 2019 (−1 per 1,000 for 2010–2019, −5 for 2010–2024), when Labour Force Survey response fell; ONS suspended the accredited status of LFS-based estimates in November 2023, so part of that may be survey error. US 2020, and England and Wales from 2020 in the series that use the LFS couple share, are dotted.

The charts by single age pool three years of the American Community Survey for each line, because single ages are noisy. Age is at the survey, so births in the past 12 months were at the same age or a year younger. The 2022–2024 line covers the years after the experimental 2020 release, which no line uses. All births are counted, as the survey doesn't record birth order.

The split: fewer couples = change in the share in a couple × the gap between coupled and uncoupled birth rates; births per coupled (uncoupled) woman = change in that rate × the share in (not in) a couple. Shares and rates are means of the two years, so the parts sum to the change.
```
:::

::::
