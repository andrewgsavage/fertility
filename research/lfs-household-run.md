# Living arrangements by age from the Labour Force Survey

Steps for a person to run, following [restricted-data.md](restricted-data.md). **Agents: don't open the files, run the
script on them or read their folder.** Work only from the finished table once a person has put it in the repo.

It gives the share of men and women aged 16–49 who live with a partner (married or cohabiting), with parents or alone,
and who live with a dependent child or a child under 1. Figures are by single year of age and five-year band, by degree
and by level of qualification below a degree from age 25 (from 20 for people who aren't full-time students), by country of birth, and for the child measures by whether the person is in a couple.
ONS's published living arrangements don't give these by narrow age and education together.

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
| 1995 | 3940 | March–May | Yes, without degree |
| 1994 | 3939 | March–May | Yes, without degree |
| 1993 | 3938 | March–May | No: its months aren't the ones expected |
| 1992 | 3937 | March–May | Yes, without degree |
| 1990 | 3936 | March–May | No: it has no AYFL19 (age of youngest child) |

The files before 1996 are optional. They use a different variable for the type of
family, which doesn't separate married from cohabiting couples, so those two measures are left out. Until 1995 interviewers decided who
belonged to which family, and ONS had to correct 1992 and 1993, so compare 1995 with 1996 before using them. There is no household file for 1991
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

- **Fourth run, 2027-01-02:** added education at 20–24 without full-time students, and everyone at 16–24 split by whether they are one
  (`student`). Every earlier figure came out the same. Each file's line should name CURED (to 2007)
  or CURED8 (since). "NO CURRENT EDUCATION" means the file lacks both, so that year has no education at 20–24: tell the agent.
- **Full-time students** are codes 1–3 of CURED or CURED8, ONS's own definition. The codes are the same in the guides for 2002, 2007, 2010, 2013,
  2017, 2022 and 2026. People whose answer isn't known count as not students, as in ONS's own count per household.
- **Third run, 2026-12-31:** added qualifications below a degree, country of birth and 1992, 1994 and 1995. Every earlier figure came out the same.
  CRY01 uses CRY12's country codes from 2007. "NO COUNTRY OF BIRTH" on a file's line means the
  file lacks CRY12, CRY01 and CRY: tell the agent.
- **Qualifications below a degree** (`level`) are higher education or A level, GCSE A\*–C, other and none. Berrington, Stone and Falkingham
  used five groups in [2009](https://repository.lboro.ac.uk/articles/journal_contribution/The_changing_living_arrangements_of_young_adults_in_the_UK_/9472820),
  with higher education below a degree counted with degrees. In [2011](https://www.demographic-research.org/volumes/vol25/20/) they
  merged A level and GCSE, because living arrangements differed little between them.
- **Other isn't merged with none.** Of people aged 16–34 with "other" qualifications in 2008, 44% had foreign ones and about a third had UK ones
  such as GCSEs below grade C (2009 paper, note 22). Its trend follows migration.
- **`level_share`** is each level's share of people whose qualification is known. Look for jumps in 2004, 2005, 2008, 2011, 2015 and 2022,
  when the variable changed. The codes mean the same in ONS's guides for 1992–2002, 2021, 2022, 2023 and 2026. The guides for
  2004–2010 weren't checked.
- **Country of birth:** few people born abroad have a parent to live with in the UK. In 2021–2024, 5% of those aged 18–34 and in the labour force
  lived with one, against 38% of those born in the UK
  ([Ramos and Berrington 2026](https://doi.org/10.1093/esr/jcaf058), Table 2). `education_uk_born` gives the split by degree without them.
  From 2015, country of birth isn't filled in for people who didn't answer.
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
