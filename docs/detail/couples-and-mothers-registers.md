# Coupling and motherhood rates in national registers

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Registers in Denmark, Finland and the Netherlands give the share of women in a couple at every single age, which shows the ages where coupling and motherhood have fallen since 2010. Both declined most in percentage terms at the youngest ages. At 20 the share in a couple is down by a third to a half, and at 35 by less than a tenth.

Up to the early 30s the share with a child fell by a larger proportion than the share in a couple. At 25 it roughly halved, while the share in a couple fell by about a fifth. This suggests fewer couples explain only part of the fall in young mothers, and that women in couples are also having their first child later or not at all. By 40 there is little change in either, although the women now in their 20s have yet to reach that age.

The contours with both shares at the same age are on [Coupling](../background/coupling.md#national-registers).

Note: These plots are unaggregated so the +2 year shift doesn't carry over.

## Ages 25, 30 and 35

::::{tab-set}

:::{tab-item} +0
```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends_2000.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} +2
```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends_2000_lead.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Ratio, +0

```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends_2000_ratio.html" style="width: 100%; height: 420px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Ratio, +2

```{raw} html
<iframe src="../_static/nso/coupling_mothers_trends_2000_lead_ratio.html" style="width: 100%; height: 420px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```

:::

:::{tab-item} Notes

```{note}
Couples: women living with a spouse or partner (married, registered or cohabiting) over all women of that age, from national registers: [CBS StatLine 37620](https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37620/table) (Netherlands), Statistics Denmark [FAM100N](https://www.statbank.dk/FAM100N) over [BEFOLK1](https://www.statbank.dk/BEFOLK1), Statistics Finland [12c6](https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__perh/statfin_perh_pxt_12c6.px/). % with a child: 100 minus childless women's share of all women at that age and year, from the [Human Fertility Database](https://www.humanfertility.org/) (`exposRRpa`). The US 18–24 is on the [Eurostat chart](#with-child-eurostat-18-24), and England and Wales on [Coupling over time](#coupling-ew-mothers). More by age and year on [Coupling rates over time](coupling-trends.md). The +2 tabs pair the couple share at each age with the same cohort's % with a child two years older, two years later, plotted at the couple year, so the last two years have no value. Years before 2000 are left out; all years are on [More coupling rate charts](#coupling-over-30).
```

:::

::::

## By birth cohort

::::{tab-set}

:::{tab-item} Age
```{raw} html
<iframe src="../_static/nso/coupling_mothers_ages_cohort_grid.html" style="width: 100%; height: 680px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} % in a couple, with a child
```{raw} html
<iframe src="../_static/nso/coupling_share_cohort_grid.html" style="width: 100%; height: 560px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Contours, child 5 years later
```{raw} html
<iframe src="../_static/nso/coupling_mothers_contour_shift5.html" style="width: 100%; height: 760px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Flows
```{raw} html
<iframe src="../_static/nso/coupling_flow_contour.html" style="width: 100%; height: 760px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Flows, births 5 years later
```{raw} html
<iframe src="../_static/nso/coupling_flow_contour_shift5.html" style="width: 100%; height: 760px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes

```{note}
Same register and Human Fertility Database (HFD) sources as above. Birth cohort is calendar year minus age, so a cohort's line follows the same women as they age. Dotted lines are calendar years: on the Age tab, age = year − cohort; on the % tab, they join the couple shares observed in the same year. The contours, child 5 years later tab colours % in a couple and draws % with a child as lines, every 10 points, over single ages 18–45; age and cohort are on the same scale, so calendar years run at 45°. The share with a child is the one at each age plus 5, drawn at that age, for the same cohort, so a line on the band of its own level means women reach that share with a child 5 years after reaching it in a couple. The Flows tabs colour the yearly change in % of women in a couple along each cohort (half the change from one age below to one age above, in percentage points) and draw first births per 100 women from the HFD [order-specific fertility rates](https://www.humanfertility.org/) (`asfrRRbo`, ASFR1, not conditional on parity) as lines, so both are % of women a year; first-birth rates rise and then fall with age, so most levels appear as two lines. Negative changes are couples splitting up faster than they form. A cohort's quantile age needs the share below the level at its youngest observed age and above it later, so the youngest cohorts are cut off. Cohorts born before 1980 are left out.
```

:::

::::
