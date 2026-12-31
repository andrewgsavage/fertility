# Extending Monitoring the Future past 2017

Steps for [issue 178](https://github.com/andrewgsavage/fertility/issues/178), following the method and storage rules in
[restricted-data.md](restricted-data.md). A person has to download the files and run the script. ICPSR's [AI policy](https://wpvip.icpsr.umich.edu/icpsr/wp-content/uploads/sites/11/2025/06/ICPSR-Policy-on-the-Use-of-Large-Language-Models.pdf)
(approved 11 December 2024) bars giving its data to a model that retains it, and says to contact ICPSR before
using one that doesn't. **Agents: don't open the files, run the script on them or read its output folder.** Work
only from the finished yearly table once a person has put it in the repo.

## 1. Terms

The terms shown at download on 2026-12-28:

- Use is "solely for research or statistical purposes", with no attempt to identify anyone. If someone is
  identified by accident, make no use of it and tell ICPSR (icpsr-help@umich.edu).
- "Data or other materials" can't be redistributed without ICPSR's written agreement, so don't commit the files or
  the codebooks that come with them.
- Publications must cite each study with ICPSR's recommended citation, and authors are "required to send citations
  of their published works to ICPSR" (icpsrbibliography@umich.edu).

They don't mention summary figures or AI tools. Publishing yearly percentages looks like the statistical use they
allow, but that is a reading of the terms, not something they state. The AI policy above counts giving data to a
model that retains it as redistribution.

## 2. Download

Take the **Stata** version of every dataset in each study, not only the first: friends and parties are asked on
some questionnaire forms only, and in 12th grade those are separate datasets.

| Year | 12th grade | 8th and 10th grades |
|---|--:|--:|
| 2010 | 30985 | 30984 |
| 2011 | 34409 | 33902 |
| 2012 | 34861 | 34574 |
| 2013 | 35218 | 35166 |
| 2014 | 36263 | 36149 |
| 2015 | 36408 | 36407 |
| 2016 | 36798 | 36799 |
| 2017 | 37182 | 37183 |
| 2018 | 37416 | 37415 |
| 2019 | 37841 | 37842 |
| 2020 | 38156 | 38189 |
| 2021 | 38503 | 38502 |
| 2022 | 38882 | 38883 |
| 2023 | 39172 | 39171 |
| 2024 | 39444 | 39445 |

The page for study NNNNN is `https://www.icpsr.umich.edu/web/NAHDAP/studies/NNNNN`. The 2015–2017 files are for
checking against the values already read off published charts. Each number from 2015 was checked
against the title of its study page on 2026-12-28, as were 12th grade 2010–2013. For 2010–2014 the script was checked
only against 12th-grade codebooks. A 2025 file
for 8th and 10th grades may be study 39886, which was seen only in a search result.

Unzip everything into one folder outside the repo, keeping each study's `NNNNN-manifest.txt`, which tells the
script the year and grade.

## 3. Run

Use an ordinary PowerShell window: the script refuses to run in one an agent controls.

```powershell
pixi run python analysis/time_use/scripts/mtf_yearly_percentages.py C:/Users/A/mtf
```

It prints which variable it used in each file and writes `mtf_yearly_percentages.csv` into that folder: one row
per measure, grade and year, with the weighted percentage and the number of students. It checks the result against the
1976–2017 values in `twenge_2019_figures.csv` and `mtf_dating_and_later.csv` (in `analysis/time_use/intermediate/`).

It also writes `mtf_yearly_breakdowns.csv`: the same percentages by region of the school (four), metropolitan area or
not, sex, race (Black, White, Hispanic) and whether either parent completed college. Groups under 100 students are
left out. "CHECK no ... breakdown" on a file's line means its variable wasn't found, and lists similar labels.

A line starting "NOTE CHECK" means a questionnaire form is missing from a measure, so don't use that year yet. The
item's label may have changed: each file's line ends with any similar labels that weren't used. Labels are
documentation, not data, and are what is needed to fix the pattern at the top of the script.

## 4. Before using the numbers

| Measure | Counted as | Asked on |
|---|---|---|
| Friends | Get together with friends informally almost every day or every day | 12th: Forms 2 and 6 |
| Parties | Go to parties or other social affairs once or twice a month or more | 12th: Forms 2 and 6 |
| Going out | Two or more evenings out in a typical week | 12th: all forms |
| Dating | Ever go out with a date | 12th: all forms |
| Expect to marry, or not to | "Getting married", or "Not getting married", as most likely in the long run; the rest have no idea. Already married left out | 12th: Form 2 |
| Likely to want children | Fairly or very likely, and very likely alone, to want children if married. Already a parent left out | 12th: Form 2 |
| Number of children wanted | 0, 1, 2, 3, 4 or more, or don't know, if you could have exactly the number you want | 12th: Form 3 |
| Often lonely | Agree or mostly agree that "A lot of times I feel lonely" | 12th: Form 5. 8th and 10th: Form 3 |
| Social media | Three hours or more on an average day, from 2018 | 12th: Form 3. 8th and 10th: all forms |

- **Friends from 2018 can't be joined to earlier years.** An answer "Every day" was added above "Almost every day" in
  12th grade that year. The script counts both, but the share jumps by 9 to 10 points between 2017 and 2018 in all
  three grades, after falling every year from 2015. Parties, going out and dating don't jump, so this looks like the new answer and not
  behaviour, and 8th and 10th grades appear to have changed in the same year. Show it as a separate series from 2018.
- **Parties** has the same new answer but no jump, because its cut-off is well below the top of the scale.
- **2020** fieldwork stopped on 15 March, with 3,770 12th graders, about a quarter of the usual number.
- **2021** is low on almost every measure, and it was a pandemic year. In 12th grade it also lost most friends and
  parties answers on Form 2 and most parties answers on Form 6 to a "screen break" in the web questionnaire. The
  script prints how many students answered. Whether the loss was random is not known.
- **Marriage and children** questions went to a random half of their form from 2021, so there are roughly 600 students
  a year. A change of a few points between two years can be chance.
- **Social media** was asked in hours a week before 2018, with different bands, so earlier years aren't comparable.
- **Social media in 2024 can't be joined to 2018–2023.** The share jumps 14 to 21 points in one year in all three
  grades. [Twenge](https://www.generationtechblog.com/p/the-mind-blowing-amount-of-time-teens) quotes the question as
  naming "Facebook, Twitter, Instagram" until 2023, and TikTok, YouTube, Snapchat, Facebook, Instagram and X in 2024.
  The 2023 codebook confirms the old wording; the 2024 wording was not checked in ICPSR's documentation.
- **Loneliness in 12th grade** jumps 7 points between 2016 and 2017, too much for chance, and not in 8th or 10th
  grade. The survey's question index lists a change to the item in 2016 without saying what it was, so the cause isn't
  known. Don't present 2015–2024 as one trend: from 2017 to 2024 it rises to 46% in 2020–2021 and returns to 39%.
- **Loneliness in 8th and 10th grades** uses the answer codes in the 2002 8th-grade codebook, the only one read.
- **Paper became tablet and then web** between 2019 and 2021.
- **Dating** in 12th grade counts going out with a spouse, reworded to "spouse/partner" in 2015.
- **8th and 10th graders** are told not to count evenings out with their parents, so their going-out share isn't
  strictly comparable with 12th grade.
- **Weights** are `V5` to 2011 and `ARCHIVE_WT` from 2012 in 12th grade, and `V5` in 8th and 10th grades.

On the breakdowns:

- **Region can't test timing against birth rates.** CDC
  [teen birth rates by state](https://data.cdc.gov/resource/y268-sna3.csv), added up to the four regions, fell from
  about 2007 in every region at ages 15–19. The size differs a little: from 2007 to 2019 they fell 67% in the West and
  57–59% elsewhere. States range from 45% to 69%, but these files don't identify states.
- **Compare birth cohorts**, not the same calendar year: students are 13–18 and most births come later.
- **Some questions are blank for the West**, so a measure can have three regions.
- **Marriage and children** have about 150 students a region each year from 2021. Pool years, weighting by `n`.
- **Race** leaves out students of other or several races. **Parents' education** leaves out students who know neither
  parent's.
- **Metropolitan area** isn't in the 8th and 10th grade files, or in the 12th-grade ones for 2010, 2011 and 2024.
- **Sex** gained the answers "Other" and "Prefer not to answer" by 2023, which are left out, so who counts as male or
  female may have shifted slightly.
- The 8th and 10th grade codes for these come from the 2002 8th-grade codebook, except race, whose codes
  (the same as 12th grade) come from other researchers' public code.

What the 12th-grade series shows since 2010, pooling years:

| 12th graders | 2010–12 | 2013–15 | 2016–19 | 2022–24 |
|---|--:|--:|--:|--:|
| Expect to marry, girls | 84% | 81% | 78% | 67% |
| Expect to marry, boys | 77% | 77% | 75% | 72% |
| Want children very likely, girls | 66% | 63% | 57% | 48% |
| Want children very likely, boys | 61% | 60% | 53% | 53% |
| Want no children, girls | 3% | 5% | 7% | 15% |
| Want no children, boys | 4% | 4% | 5% | 8% |

- **Girls' expectations of marriage were falling before the pandemic**, and fell faster after 2019. Boys' barely moved.
  Girls used to expect marriage more than boys did, and no longer do.
- **Wanting children fell for both until 2019**, then only for girls.
- **Dating fell first and furthest**: 70% of 12th graders in 2010, 52% in 2017, 46% in 2024. It fell alike for girls and
  boys. By race, 2010–12 to 2022–24, it fell 25 points for Black and Hispanic students and 20 for White students.
- **Going out** fell more among boys (75% to 57%) than girls (68% to 55%), which closed most of the gap.
- **Loneliness** was already rising before the unexplained 2017 jump, from 27% in 2010–2012 to 34% in 2015.

What the 2015–2024 breakdowns show for the younger grades and regions:

- **Going out and dating fell more among boys** in 8th and 10th grades.
- **The West doesn't stand out**, although its teen birth rate fell most. From 2015–2017 to 2022–2024 its fall in going
  out was the largest of the regions in 8th grade but the smallest in 10th and 12th.
- Falls in going out and dating appear in every region, race, sex and parents' education group.

The cut-offs aren't stated in any text of Twenge, Spitzberg and Campbell 2019 that could be opened, but they
reproduce its figures: the 2002 8th-grade codebook gives 44% for friends, 72% for parties and 60% for going out on
one of the four forms, against 44%, 73% and 61% read off the paper.

The runs on 2026-12-28 covered 20 studies for 2015–2024 and 12th grade for 2010–2014. The 47 values that could be compared were within 1.8 points
of the published ones, as were the 20 for 12th grade added with 2010–2014. They are all friends, parties, going out and dating: the loneliness and social media
figures have not been checked against published ones. Marriage and children were checked for 2023 only, against
[Pew](https://www.pewresearch.org/short-reads/2025/11/14/12th-grade-girls-are-less-likely-than-boys-to-say-they-want-to-get-married-someday/):
girls and boys expecting to marry are the same, and all students are within 2 points on both questions. The table is `analysis/time_use/intermediate/mtf_yearly_percentages.csv`: the weighted
percentage, students with a valid answer (`n`), students given the question (`asked`) and questionnaire forms.

The in-person socialising page (`docs/detail/in-person-socialising.md`) uses the yearly table, through
`analysis/time_use/scripts/mtf_series.py`, and lists the 25 studies. `docs/detail/wanting-to-marry.md`
uses the breakdowns by sex and links to that list. Still to do once it is published: send ICPSR the
citation (icpsrbibliography@umich.edu). After a new year's files are run, copy the new CSVs over the old ones, rerun the
chart scripts and add the new studies to the page's list.
