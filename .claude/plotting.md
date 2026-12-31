# Plotting conventions (for agents)

Colors for every chart that colors lines by birth cohort, calendar year, age, income, birth order, sex, education or living arrangement. All of it lives in `common/plot_colors.py` (`from common.plot_colors import ...`) — import from there, never hardcode a colorscale name, year range or hex color for these groupings in a chart script.

## Colormaps

| Lines colored by | Colormap | Constant |
|---|---|---|
| Birth cohort | Viridis, reversed — first cohort **yellow**, later cohorts fade to purple | `COHORT_COLORSCALE` (`"Viridis_r"`) |
| Calendar (period) year | Plasma | `PERIOD_COLORSCALE` |
| Age (single ages or bands) | Green, blue, purple, red, olive at constant lightness, paler for wider bands | `age_color(label)` |
| Income, earnings or wealth group | YlGnBu, pale yellow end trimmed — lowest group **light green**, highest dark blue | `income_colors(labels)` |

The colormap tells the reader which basis a chart uses, so don't swap them or use Turbo for any of them. Colormaps for maps, scatter value scales and diverging change scales are out of scope.

## Buckets of cohorts or years

A line for a group of cohorts ("1950-54", "1950s") or calendar years ("2016-21", "1997-01") takes the cohort or period color at the group's midpoint: `cohort_color(label, axis)` / `period_color(label, axis)`, with `axis` from `cohort_axis` / `period_axis` over the buckets' full span. Projection rounds named after a base year are period buckets.

## Ages

`age_color(label)` maps an age onto one fixed axis, `AGE_AXIS = (15, 45)`, so 30 or "30-34" is the same color on every page. It accepts `25`, `"25-29"`, `"25–29"`, `"25 to 29"`, `(25, 29)`, `"Under 25"` (also "less than", "below", "<"; read as 15–24) and `"35+"` (read as 35–39). Anything it can't read as an age ("All ages") gets `ALL_AGES_COLOR`.

Hue shows the band's midpoint and lightness its width: 5-year bands and single ages have the scale's own color, bands down to 3 years are darker and bands up to 10 years paler. Bands wider than 10 years look the same as 10-year ones, so 25–44 and 30–39 share a color: don't put both on one chart. All bands of one width are about equally light, so they differ only in hue: label the lines with their ages, and don't rely on color alone. With red-green color blindness 35–39 (red) and 40–44 (olive) look alike.

Leave out bands centred above 45 ("45–49", "65+") from charts colored by age: filter with `age_on_scale(label)`, and keep the rows in the CSV if another script reads them. Charts of wider adult age ranges (voters 18–65+, school-leaving ages) keep their own categorical colors.

## Income, earnings and wealth

`income_colors(labels)` takes thirds, quarters, fifths or other ranked groups, ordered low to high, and returns `{label: color}`. The lowest group is always the lightest, so check the order of the labels. Draw people with no income or earnings with `NO_INCOME_LINE` (dotted grey), because they aren't a step on the scale. Use lines at least 2 px wide, since the lightest green is faint on white. With thirds, the middle blue is almost the same as men's `sex_color`, so split men and women into panels, not lines, on these charts. Where income is the x axis and the lines are years, the year colors apply.

## Categories

Fixed colors for groupings that recur across pages:

| Grouping | Use | Colors |
|---|---|---|
| Birth order | `ORDER_COLORS[n]`, `order_color("Second births")` | 1st blue, 2nd orange, 3rd (or 3rd+) aqua, 4th amber |
| Sex | `sex_color("Women")` (also female/male, F/M) | women red, men blue, total grey |
| Education, low to high | `edu_colors(labels)`, or `EDU_LOW`, `EDU_LOWER_MID`, `EDU_UPPER_MID`, `EDU_HIGH` | orange, amber, aqua, blue; three levels skip aqua, degree-or-not uses orange and blue, five or more are blended between the four |
| Living arrangement | `LIVING_COLORS` | partner, parents, alone, other |

Paper reproductions that copy a figure's own greyscale or line colors (so the reader can match them against the original) keep those colors.

## Common color axis

Long-running charts share one axis, so the same color means the same cohort/year on every page:

- `COHORT_CAXIS = (1920, 2005)`
- `PERIOD_CAXIS = (1940, 2025)`

Groups outside the axis clamp to the end color (clip `t` to `[0, 1]` — `pc.sample_colorscale` raises on values outside it).

## Choosing the axis: recent, long or own range

Use `cohort_axis(lo, hi)` / `period_axis(lo, hi)` with the real range of the data; they pick one of three:

1. **Recent axis** — `PERIOD_RECENT_CAXIS = (2000, 2025)`, `COHORT_RECENT_CAXIS = (1970, 2005)` — when the data starts inside it and covers at least `RECENT_MIN_COVER` (40%) of it. Charts of the recent past share colors with each other, with more contrast than the long axis gives. Examples: the 2005–2025 conditional-ASFR grid, the education age curves, the 1989–2005 historic-trends era.
2. **Long axis** (above) — when the data spans `SHORT_SPAN` (30) or more cohorts/years and doesn't qualify as recent.
3. **Own range** — anything else: a short slice of older history, or a recent chart covering too little of the recent axis (it would come out nearly one hue). The full colormap is stretched over the data: first cohort/year yellow (cohort) or dark (period), last at the other end. Examples: the 1945–1965 and 1979–1989 historic-trends eras, the 2019–2025 sexual-inactivity survey years.

If an era has an open-ended upper bound or right-censored (empty) trailing cohorts, take the last group that actually has data.

## Rules

- Pass the axis to both the line colors and the colorbar (`cmin`/`cmax` on the dummy trace), so the bar matches the lines.
- A slider/range filter only hides traces; it never changes colors.
- After changing colors, regenerate the affected `outputs/*.html` (they are tracked) and check them in a browser with the cache bypassed — the docs build copies outputs into `docs/_static`, and a stale tab looks like a failed change.
