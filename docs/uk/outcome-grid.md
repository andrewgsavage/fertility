# Which Outcomes Moved?

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Fertility falls if fewer people couple, if fewer couples have a first child, or if fewer mothers have another. In England & Wales between 2010 and 2022 the share of women in a couple hardly moved, while women had first births later and mothers had fewer children. This applies the [outcome grid](../factors/outcome-grid.md) to England & Wales.

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ons/outcome_grid_uk.html" style="width: 100%; height: 780px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Stage | Channel | Measure | 2010 | 2022 | Change |
|---|---|---|--:|--:|--:|
| Couple | Desire | No UK trend series found | | | |
| Couple | Age | Women aged 16–29 living in a couple | 34.0% | 32.6% | −1.4 pts |
| | | Women aged 30–34 living in a couple | 73.2% | 76.2% | +3.1 pts |
| Couple | Desire + ability | Women aged 35–39 living in a couple | 73.6% | 77.0% | +3.4 pts |
| | | Women aged 40–44 living in a couple | 71.9% | 76.1% | +4.2 pts |
| First child | Desire | Childless 18–25 saying they will "definitely not" have a child | 5–10% (2005–07) | 15% (2022–23) | up |
| First child | Age | Mean age at first birth, synthetic cohort | 27.9 | 30.3 | +2.3 years |
| | | Mothers by age 30, synthetic cohort | 53.6% | 38.1% | −15.5 pts |
| First child | Desire + ability | Mothers by age 45, synthetic cohort | 82.5% | 77.0% | −5.4 pts |
| Second+ | Desire | No UK trend series found | | | |
| Second+ | Age | Mean age at second birth, synthetic cohort | 30.5 | 32.4 | +1.9 years |
| Second+ | Desire + ability | Mothers who have a second child by 45 | 77.7% | 73.6% | −4.1 pts |
| | | Children per mother | 2.23 | 2.02 | −0.20 |
:::

:::{tab-item} Notes
```{note}
Couples: ONS [population estimates by marital status and living arrangements](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesbymaritalstatusandlivingarrangements), England & Wales, Table 6 (women), from the Labour Force Survey. For couples, dots are single years and lines a local linear fit (tricube weights reaching zero 4 years either side). The dotted line marks when in-person interviews stopped, in the pandemic; they [resumed in October 2023](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/methodologies/labourforcesurveyplannedimprovementsanditsreintroduction). Later interviews with each household were already mostly by telephone. The other lines come from birth registrations, so their yearly values are joined.

Births: ONS [childbearing for women born in different years](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/datasets/childbearingforwomenbornindifferentyearsreferencetable), Table 3, differenced into parity-progression rates by age and regrouped by calendar year. Births before 21 come from the parity mix at age 20 of the cohort turning 20 that year.

HFD: [Human Fertility Database](https://www.humanfertility.org), GBRTENW, mabRRbo.

Synthetic TFR fell from 1.84 to 1.56: 42% from fewer women becoming mothers, 58% from fewer children per mother. Desire: over half said "definitely yes" in 2005–07 ([Ní Bhrolcháin et al. 2010](https://doi.org/10.1057/pt.2010.19)); in 2022–23 just over half said "definitely" or "probably" yes (UK Generations and Gender Survey). HFD's birth-order data for England & Wales starts in 2013 and shows the same direction: mean age at first birth 28.3 to 29.2 and at second birth 30.3 to 31.5 (2013–2022). Wanting a first child in 2010–12 and 2022–24 is from Natsal, the survey of sexual behaviour ([Pathak et al. 2026](https://doi.org/10.1016/S0140-6736(26)01551-5), women with no live birth who have had vaginal sex). Desire for coupling and for second births has no published UK trend series, so no cell for ability can be isolated. Natsal asked parents whether they want more children in both surveys, but the 2022–24 answers have not been published. Natsal-4's weights are calibrated to Annual Population Survey cohabiting status by sex, so its couple shares cannot check the LFS series above.
```
:::

::::

Synthetic cohort: a woman who lives through each year's first-, second- and later-birth rates for mothers at that parity, from age 20 to 45. It shows what that year's rates imply, separate from how many mothers there already are.

## What moved

The share of women aged 30–44 living with a partner rose slightly, and under 30 it fell slightly. Factors that lower fertility through fewer partnerships (smartphones, dating apps, the political divide, left-behind young men) predict a decline, which is not seen here. They could still affect the quality or stability of couples, or couples who live apart, which this measure does not capture.

First births are mainly happening later. At 2022 rates far fewer women are mothers by 30 than at 2010 rates, and about two-thirds of that gap is made up by 45. The remaining third is first births that do not happen.

Fewer young people also want a first child. The share of childless women aged 25–34 who [definitely want children](../detail/ideal-family-size-young-adults.md#united-kingdom) fell from almost three-quarters in 2010–12 to under half in 2022–24, while the share who definitely don't rose from 4% to 17%. Part of this change may come from who took part, because the later survey had a much lower response rate and too many graduates and never-married women. Other surveys show the same trend at younger ages. The share of childless 18–25-year-olds who say they will definitely not have a child rose from 5–10% to 15% ([Berrington, Kuang & Perelli-Harris 2024](https://www.cpc.ac.uk/res/docs/PB72_Intending_to__remain_childless_are_concerns_about_climate_change_and_overpopulation_the_cause.pdf)). The surveys differ in mode and wording, so the size of the change is uncertain, but the trend is clear.

Mothers went on to have fewer children. Consequently fewer children per mother account for over half of the fall in the synthetic TFR, and fewer women becoming mothers for the rest.

## What this means for the factors table

Factors that affect only the forming of couples therefore do not explain the 2010s drop in England & Wales. Factors that only delay first births explain at most the third of the delay that is not made up later, while factors that lower desire can directly explain fewer mothers by 45. The table's preset, "young first births, not second+", leaves out the second+ cells, so factors affecting mothers (childcare costs, home size, working hours, gender equality at home, intensive parenting) matter too.
