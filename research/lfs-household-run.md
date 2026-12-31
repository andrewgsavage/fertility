# Living arrangements by age from the Labour Force Survey

Steps for a person to run, following [restricted-data.md](restricted-data.md). **Agents: don't open the files, run the
script on them or read their folder.** Work only from the finished table once a person has put it in the repo.

It gives the share of men and women aged 16–49 who live with a partner (married or cohabiting), with parents or alone,
and who live with a dependent child or a child under 1. Figures are by single year of age and five-year band, by degree
from age 25, and for the child measures by whether the person is in a couple. ONS's published living arrangements
don't give these by narrow age and education together.

## 1. Register and download

Register at the [UK Data Service](https://ukdataservice.ac.uk/), create a project, and add the studies below to it. The licence
allows only the use described in the project. A description that covers this:

> Non-commercial research on the decline in fertility. Calculates weighted percentages by age, sex and education (living
> with a partner, with parents, alone, with children) and publishes them as disclosure-checked tables and charts on a
> public website. Files are analysed on my own computer. AI tools help to write the code and the text, and are given
> only disclosure-checked tables.

Download the **Stata** version of the April–June household file for each year:

| Year | Study | Year | Study | Year | Study |
|---|--:|---|--:|---|--:|
| 2000 | 6036 | 2009 | 6292 | 2018 | 8389 |
| 2001 | 5461 | 2010 | 6575 | 2019 | 8514 |
| 2002 | 5462 | 2011 | 7101 | 2020 | 8679 |
| 2003 | 5463 | 2012 | 7102 | 2021 | 8852 |
| 2004 | 5464 | 2013 | 7527 | 2022 | 9017 |
| 2005 | 5465 | 2014 | 7586 | 2023 | 9142 |
| 2006 | 5500 | 2015 | 7817 | 2024 | 9303 |
| 2007 | 5716 | 2016 | 8045 | 2025 | 9445 |
| 2008 | 6034 | 2017 | 8249 | 2026 | 9622 |

Earlier years, for a longer background trend:

| Year | Study | Quarter | Does the script read it? |
|---|--:|---|---|
| 1996 | 7870 | April–June | Should |
| 1997 | 5459 | April–June | Should |
| 1998 | 6035 | April–June | Should |
| 1999 | 5460 | April–June | Should |
| 1995 | 3940 | March–May | Not yet |
| 1994 | 3939 | March–May | Not yet |
| 1993 | 3938 | March–May | Not yet |
| 1992 | 3937 | March–May | Not yet |
| 1990 | 3936 | Annual | Not yet |

Files before 1996 use a different variable for the type of family, so the script skips them. There is no household file for 1991
or before 1990, only the main annual survey (1975, 1977, 1979, 1981 and 1983–1991).

Each study's page is `https://datacatalogue.ukdataservice.ac.uk/studies/study/NNNN`. The numbers come from the titles in the
[series list](https://datacatalogue.ukdataservice.ac.uk/series/series/2000026#access-data) on 2026-12-30. Try 2010, 2019 and 2025
first: if those work, the rest should.

## 2. Run

Unzip everything into one folder, then in an ordinary PowerShell window, from the repo:

```powershell
pixi run python analysis/ONS/scripts/lfs_household_living_arrangements.py C:/Users/A/restricted/ukds/lfs-household
```

It prints a line per file and writes `checked/lfs_living_arrangements.csv` in that folder.

## 3. Check

- **Every file has a line with the right year.** "SKIPPED" gives the reason. "no X or Y" means the file lacks a variable the
  guide lists: tell the agent that message.
- **The gap from ONS's figures is small.** ONS publishes the share living with parents from the same survey, and the script
  prints the difference. An average within about 1 point suggests the definitions match. A larger gap in some years only suggests
  a different weight or a renamed variable.
- **The table has percentages and rounded group sizes only**, with small cells blank.

Then copy `lfs_living_arrangements.csv` to `analysis/ONS/intermediate/` and tell the agent.

## 4. Before using the numbers

- **Checked against ONS, 2026-12-30:** 1996–2026 were read. The share living with parents matches ONS's
  published figures for 1996–2025 at ages 18–34 within 0.3 points in all 1,199 comparisons. The other measures have no
  published figures to compare with here.
- **Variables** come from the [user guides on the ONS website](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/employmentandemployeetypes/methodologies/labourforcesurveyuserguidance)
  (volume 3 for 2007, 2010, 2012 and 2026, and volumes 1, 8 and 10), not from the UK Data Service's copies.
- **Living with parents** means a never-married person with no partner or child of their own in the household. The survey
  lists students in halls at their parents' address. The script counts them as "other" where HALLRES marks them, because
  ONS counts them as not living with their parents. PERSNO 91–97 should mark them too, but doesn't in these files.
- **Partner** means one living in the same household. A married person whose spouse lives elsewhere isn't counted.
- **Same-sex couples** were one family type until civil partnerships were added in 2006, and are counted as cohabiting in that type.
- **Children** include stepchildren living with the person, and only dependent ones (under 16, or 16–18 in full-time education).
  A child under 1 is a rough guide to births in the last year.
- **Weights** were last revised at different times: ONS lists separate ones for April–June 2000–2001, 2002–2011, 2012–2019,
  2020–2023 and 2024 on. Check for jumps between them.
- **2020 to 2024** are less certain: ONS changed how it first contacted households in March 2020 and fewer took part. It says the
  achieved sample is now back to about its pre-pandemic size.
- **Degree before 1999** isn't comparable: the share of women with a degree who have a partner drops by 3 to 8 points
  between 1998 and 1999. The charts by degree start in 2000.
- **Degree** is only known for people who answered, while living arrangements cover everyone in the household. The
  qualification variable was replaced in 2004, 2005, 2008, 2011, 2015 and 2022.
- **`se`** allows for unequal weights, but not for people in one household being alike, so intervals are slightly too narrow.
