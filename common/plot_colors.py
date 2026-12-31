"""Shared color conventions for charts: cohort-basis charts (one line per
birth cohort) use reversed Viridis, period-basis charts (one line per
calendar year) use Plasma, and lines by age use Thermal on a fixed age axis.
Buckets of cohorts or years take the color at their midpoint. Income,
earnings and wealth groups use YlGnBu, light to dark. Birth order,
sex, education and living arrangement have fixed categorical colors.
See .claude/plotting.md.
"""

import re

import plotly.colors as pc

COHORT_COLORSCALE = "Viridis_r"
PERIOD_COLORSCALE = "Plasma"

# Common color axes for long-running charts, so the same color means the
# same cohort (or calendar year) on every such page. Groups outside the
# range clamp to the end color.
COHORT_CAXIS = (1920, 2005)
PERIOD_CAXIS = (1940, 2025)

# Charts of the recent past share a second, shorter axis, so the same color
# means the same year across them too, with more contrast than the long axis
# would give: period 2000-2025, cohorts 1970-2005 (the women aged 20-40 since
# 2010, and teenagers since).
COHORT_RECENT_CAXIS = (1970, 2005)
PERIOD_RECENT_CAXIS = (2000, 2025)

# A chart spanning at least this many cohorts/years uses the long axis.
SHORT_SPAN = 30
# A recent chart covering less than this share of the recent axis would come
# out nearly one hue, so it stretches the scale over its own range instead.
RECENT_MIN_COVER = 0.4


def _axis(lo, hi, recent, long):
    if lo >= recent[0] and (hi - lo) >= RECENT_MIN_COVER * (recent[1] - recent[0]):
        return recent
    if hi - lo >= SHORT_SPAN:
        return long
    return (lo, hi)


def cohort_axis(lo, hi):
    """Recent cohort axis if the data starts in 1970 or later and covers enough of it;
    the long axis if it spans 30+ cohorts; otherwise the data's own range."""
    return _axis(lo, hi, COHORT_RECENT_CAXIS, COHORT_CAXIS)


def period_axis(lo, hi):
    """Recent period axis if the data starts in 2000 or later and covers enough of it;
    the long axis if it spans 30+ years; otherwise the data's own range."""
    return _axis(lo, hi, PERIOD_RECENT_CAXIS, PERIOD_CAXIS)


def sample_color(colorscale, value, axis):
    lo, hi = axis
    t = 0.0 if hi == lo else min(1.0, max(0.0, (value - lo) / (hi - lo)))
    return pc.sample_colorscale(colorscale, [t])[0]


def _clamp(t):
    return min(1.0, max(0.0, t))


# --- Buckets of cohorts or calendar years -------------------------------------
# A line for a group of cohorts ("1950-54", "1950s") or years ("2016-21") takes
# the cohort/period color at the group's midpoint, so it matches the full-scale
# charts.

_SPAN = re.compile(r"^\s*(\d{4})\s*(?:s|[-–]\s*(\d{2,4}))?\s*$")


def parse_span(label):
    """(lo, hi) for "1950", "1950s", "1950-54", "1950–1954" or a number."""
    if isinstance(label, (int, float)):
        return label, label
    m = _SPAN.match(str(label))
    if not m:
        raise ValueError(f"not a year or year range: {label!r}")
    lo = int(m.group(1))
    if str(label).strip().endswith("s"):
        return lo, lo + 9
    end = m.group(2)
    if end is None:
        return lo, lo
    hi = int(end) if len(end) == 4 else int(str(lo)[: 4 - len(end)] + end)
    if hi < lo:  # "1997-01"
        hi += 10 ** len(end)
    return lo, hi


def _mid(label):
    lo, hi = parse_span(label)
    return (lo + hi) / 2


def cohort_color(label, axis=COHORT_CAXIS):
    """Color for one cohort or a cohort bucket ("1950-54", "1950s")."""
    return sample_color(COHORT_COLORSCALE, _mid(label), axis)


def period_color(label, axis=PERIOD_CAXIS):
    """Color for one calendar year or a bucket of years ("2016-21")."""
    return sample_color(PERIOD_COLORSCALE, _mid(label), axis)


# --- Ages ---------------------------------------------------------------------
# One fixed scale for every chart that colors lines by age, so 30 (or "30-34")
# is the same color on every page. A band takes the color at its midpoint;
# open bands are read as five years wide ("Under 20" = 15-19, "35+" = 35-39).
# Thermal's darkest and palest ends are trimmed so every line shows on white.

AGE_COLORSCALE = "Thermal"
AGE_AXIS = (15, 45)
AGE_T = (0.05, 0.85)
ALL_AGES_COLOR = "#555555"

_AGE_BAND = re.compile(r"(\d+)\s*(?:[-–]|to)\s*(\d+)")
_AGE_UNDER = re.compile(r"(?:under|<)\s*(\d+)", re.I)
_AGE_OVER = re.compile(r"(\d+)\s*(?:\+|and over|or over|plus)", re.I)


def age_mid(label):
    """Representative age of an age or age band label, or None for "All ages"."""
    if isinstance(label, (int, float)):
        return label
    if isinstance(label, tuple):
        return (label[0] + label[1] + 1) / 2
    s = str(label)
    if m := _AGE_BAND.search(s):
        return (int(m.group(1)) + int(m.group(2)) + 1) / 2
    if m := _AGE_UNDER.search(s):
        return int(m.group(1)) - 2.5
    if m := _AGE_OVER.search(s):
        return int(m.group(1)) + 2.5
    if m := re.fullmatch(r"\s*(\d+)\s*", s):
        return int(m.group(1))
    return None


def age_color(label):
    """Color for an age (25), band ("25-29", (25, 29), "Under 20", "35+")."""
    age = age_mid(label)
    if age is None:
        return ALL_AGES_COLOR
    lo, hi = AGE_AXIS
    t0, t1 = AGE_T
    t = t0 + (t1 - t0) * _clamp((age - lo) / (hi - lo))
    return _hex(pc.sample_colorscale(AGE_COLORSCALE, [t])[0])


def _hex(rgb):
    """'rgb(r, g, b)' -> '#rrggbb', which matplotlib accepts as well as Plotly."""
    r, g, b = (int(float(v)) for v in re.findall(r"[\d.]+", rgb)[:3])
    return f"#{r:02x}{g:02x}{b:02x}"


# --- Income, earnings and wealth ----------------------------------------------
# Groups ranked by income, earnings or wealth, lowest lightest. YlGnBu's pale
# yellow end is trimmed so every line shows on white. People with none aren't a step
# on the scale: dotted grey.

INCOME_COLORSCALE = "YlGnBu"
INCOME_T = (0.38, 1.0)
NO_INCOME_LINE = dict(color="#8c8c8c", dash="dot")


def income_colors(labels):
    """{label: color} for thirds, quarters, fifths or other ranked groups, ordered low to high."""
    labels = list(labels)
    if len(labels) < 2:
        raise ValueError("expected at least 2 income groups")
    t0, t1 = INCOME_T
    steps = [t0 + (t1 - t0) * i / (len(labels) - 1) for i in range(len(labels))]
    return dict(zip(labels, map(_hex, pc.sample_colorscale(INCOME_COLORSCALE, steps))))


# --- Categories ---------------------------------------------------------------
# Fixed colors for groupings that recur across pages. Keys are matched
# case-insensitively by the lookup functions, so data labels can be passed as is.

BLUE, ORANGE, AQUA, AMBER, PINK, GREEN = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"
TOTAL_COLOR = "#555555"

# Birth order: first, second, third (or third and later), fourth and later.
ORDER_COLORS = {1: BLUE, 2: ORANGE, 3: AQUA, 4: AMBER, 5: PINK}

# Sex.
SEX_COLORS = {"women": "#d62728", "men": "#1f77b4"}
_SEX_ALIASES = {"female": "women", "f": "women", "woman": "women", "male": "men", "m": "men", "man": "men"}

# Education, low to high. Three levels use low/middle/high; four use all;
# degree-or-not uses the two ends.
EDU_LOW, EDU_LOWER_MID, EDU_UPPER_MID, EDU_HIGH = ORANGE, AMBER, AQUA, BLUE
EDU3_COLORS = {"low": EDU_LOW, "middle": EDU_LOWER_MID, "high": EDU_HIGH}
EDU4_COLORS = {"low": EDU_LOW, "lower-middle": EDU_LOWER_MID, "upper-middle": EDU_UPPER_MID, "high": EDU_HIGH}
DEGREE_COLORS = {"no degree": EDU_LOW, "degree": EDU_HIGH}

# Living arrangement of young adults.
LIVING_COLORS = {"partner": "#4c78a8", "parents": "#f58518", "alone": "#54a24b", "other": "#bab0ac"}


def order_color(order):
    """Color for birth order 1, 2, 3, ... or "1st", "Second", "3+", "TFR3P"."""
    if isinstance(order, str):
        words = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
        low = order.lower()
        n = next((v for k, v in words.items() if k in low), None)
        if n is None:
            m = re.search(r"\d+", order)
            if not m:
                raise ValueError(f"not a birth order: {order!r}")
            n = int(m.group())
        order = n
    return ORDER_COLORS[min(int(order), max(ORDER_COLORS))]


def sex_color(sex):
    """Color for "Women"/"Men" (or female/male, F/M); anything else is the total color."""
    key = str(sex).strip().lower()
    return SEX_COLORS.get(_SEX_ALIASES.get(key, key), TOTAL_COLOR)


def edu_colors(labels):
    """{label: color} for education labels ordered low to high. Five or more are blended between the four colors."""
    labels = list(labels)
    scale = {2: [EDU_LOW, EDU_HIGH], 3: [EDU_LOW, EDU_LOWER_MID, EDU_HIGH],
             4: [EDU_LOW, EDU_LOWER_MID, EDU_UPPER_MID, EDU_HIGH]}.get(len(labels))
    if scale is None:
        if len(labels) < 2:
            raise ValueError(f"expected at least 2 education levels, got {len(labels)}")
        stops = [[i / 3, c] for i, c in enumerate((EDU_LOW, EDU_LOWER_MID, EDU_UPPER_MID, EDU_HIGH))]
        scale = map(_hex, pc.sample_colorscale(stops, [i / (len(labels) - 1) for i in range(len(labels))]))
    return dict(zip(labels, scale))
