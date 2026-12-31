# Coupling by earnings, housing and degree from Households Below Average Income

Steps for a person to run, following [restricted-data.md](restricted-data.md). **Agents: don't open the files, run the
script on them or read their folder.** Work only from the finished table once a person has put it in the repo.

It gives the share of men and women aged 20–49 who live with a partner, with a dependent child or with a child under 2,
by five-year age band and financial year from 1994/95. The breakdowns are what the
[Labour Force Survey table](lfs-household-run.md) lacks:

- **Own earnings:** the share with any, and the family measures for people with none, and for the lowest, middle and highest third of earners of the same age band, sex and year.
- **Housing:** the share whose family owns, rents privately, rents socially, or lives in someone else's home (with parents,
  or as a housemate). For couples, the share with children in each kind of housing. Also the family measures for people in each kind.
- **Degree:** the family measures from age 25 by whether the person has a degree, to test the peak in coupling among graduate
  men around 2010 in the Resolution Foundation's *Bye bye baby* (Figure 7).

## 1. Files

Study [5828](https://datacatalogue.ukdataservice.ac.uk/studies/study/5828), Stata version, both zips, unzipped under
`C:/Users/<you>/restricted/ukds/5828`. Subfolders are fine.

## 2. Run

In an ordinary PowerShell window, not Claude's terminal panel, from the repo:

```powershell
pixi run python analysis/DWP/scripts/hbai_coupling_by_earnings.py C:/Users/<you>/restricted/ukds/5828
```

It prints a line per year and writes `checked/hbai_coupling.csv` in that folder. The output has no file names or rows of data, so it
can be pasted to an agent.

## 3. Check

- **There is a line for each year from 1994 to 2024.** Files skipped with "no YEAR" are the resample files, for working out
  uncertainty, and aren't used.
- **Empty variables** are listed after the year. That is expected for PERSONSP before 2005 and earnings in 1994–1996 and 2004. Tell the agent about
  "NO ADULTS FOUND", "EARNINGS LEFT OUT" or "disagree".
- **The gap from the Labour Force Survey is small.** The two are separate surveys, so expect a few points. A gap of 10 or more in
  `partner`, or one that jumps between years, suggests a variable was misread.
- **The table has percentages and rounded group sizes only**, with small cells blank.

Then copy `hbai_coupling.csv` to `analysis/DWP/intermediate/` and tell the agent.

## 4. Before using the numbers

- **Third run, 2026-12-31:** added degree, which has values from 2005/06. Every earlier figure came out the same. No label for EDATTAIN mentions
  a degree, so run the script with `--degree-codes` and the codes for a degree or above from the variables guide in the download. The share
  with a degree (`any_degree`) is 1 point from the Labour Force Survey on average. A large gap would mean the wrong code.
- **Result for degree:** the report's figures for men aged 25–29 are reproduced within 2 points, so the peak among graduates is in the data. 2009/10 alone is
  61%.
- **Run on the real files, 2026-12-31:** all years 1994/95–2024/25 were read. Against the Labour Force Survey from 1996, the share with a
  partner is 1.7 points higher on average and the share with a dependent child 0.6 lower.
- **The surveys give different trends in coupling.** The gap in partners was about 3 points in 2007–2015 and between -0.5 and +1.3 from
  2017, so coupling falls more here than in the Labour Force Survey. The cause isn't known.
- **Earnings** are empty for 1994/95–1996/97 and 2004/05, so the breakdown covers 1997/98–2003/04 and 2005/06 on.
- **Variables** come from DWP's
  [methodology report](https://www.gov.uk/government/statistics/households-below-average-income-for-financial-years-ending-1995-to-2025/households-below-average-income-background-information-and-methodology-report-fye-2025)
  and two sets of public code that use the dataset: the
  [Scottish Government's](https://github.com/ScotGovAnalysis/poverty-publications) and
  [UKMOD's](https://github.com/centreformicrosimulation/UKMOD-PUBLIC). The Service's own guides count as part of the data, so
  they weren't opened.
- **Years** are financial years, named by the first: 2010 is April 2010 to March 2011. Great Britain only before 2002/03.
- **2020/21** should be left out of charts. DWP doesn't publish it because of the quality of the sample. 2021/22 was also collected by
  telephone.
- **Partner** means one living in the same household. Same-sex couples count from January 2006. Households where a married
  person's spouse is temporarily away are left out of the dataset.
- **No earnings** counts a blank amount as zero, and a self-employment loss at least as large as any pay as none. The script doesn't report how many
  blanks there are.
- **Own earnings** are gross pay and self-employment income. DWP adjusts the highest incomes to match tax records. Women's earnings
  fall after having children, so their earnings and children can't be read as cause and effect in either direction.
- **Someone else's home** means not being in the family of the household reference person, whom DWP defines as a householder.
- **Degree** is only for testing the Resolution Foundation's figure. DWP reports errors in EDATTAIN for years before 2021/22 that it can't
  correct, so its trend shouldn't be used. The degree code is found by the words in its label, because no public guide gives it.
- **Coupling by housing** can't be read as cause and effect, because people move home when they couple up.
- **`linked`** marks years where benefit incomes come from administrative records. It shouldn't affect these measures, but the weights were
  revised slightly.
- **`se`** allows for unequal weights, but not for the survey's clustered sample, so intervals are too narrow.
