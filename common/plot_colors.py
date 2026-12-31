"""Shared color conventions for charts: cohort-basis charts (one line per
birth cohort) use reversed Viridis, period-basis charts (one line per
calendar year) use Plasma, and lines by age use a fixed scale of their own, hue
for the age and lightness for the width of the band.
Buckets of cohorts or years take the color at their midpoint. Income,
earnings and wealth groups use YlGnBu, light to dark. Birth order,
sex, education and living arrangement have fixed categorical colors.
See .claude/plotting.md.
"""

import math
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
# One fixed scale for every chart that colors lines by age, so "30-34" is the
# same color on every page. Hue is the band's midpoint: green at 15, through
# blue, purple and red, to olive at 45, all about equally light. Lightness is the
# band's width: 5-year bands and single ages have the scale's own color,
# narrower ones (to 3 years) are darker, wider ones (to 10 years) paler.
# "Under 25" is read as 15-24, the ages it covers here; "35+" as 35-39,
# because rates in open top bands come mostly from the youngest ages.

AGE_AXIS = (15, 45)
AGE_WIDTHS = (3, 10)  # years; narrower and wider bands clamp
# OKLCH degrees by age. Steps are wider at the top, so 30-34, 35-39 and 40-44 can be told apart.
AGE_HUES = {15: 155, 17.5: 177, 22.5: 220, 27.5: 263, 32.5: 305, 37.5: 380, 42.5: 470, 45: 480}
AGE_LIGHTNESS, AGE_CHROMA = 0.6, 0.17  # of a 5-year band, chroma cut to what sRGB can show
ALL_AGES_COLOR = "#555555"

_AGE_BAND = re.compile(r"(\d+)\s*(?:[-–]|to)\s*(\d+)")
_AGE_UNDER = re.compile(r"(?:under|below|less than|younger than|<)\s*(\d+)", re.I)
_AGE_OVER = re.compile(r"(\d+)\s*(?:\+|and over|or over|plus)", re.I)


def age_span(label):
    """(lowest age, age after the highest) of an age band label, (25, 25) for a single age,
    or None for "All ages"."""
    if isinstance(label, (int, float)):
        return label, label
    if isinstance(label, tuple):
        return label[0], label[1] + 1
    s = str(label)
    if m := _AGE_BAND.search(s):
        return int(m.group(1)), int(m.group(2)) + 1
    if m := _AGE_UNDER.search(s):
        top = int(m.group(1))
        return (AGE_AXIS[0] if top > AGE_AXIS[0] else top - 5), top
    if m := _AGE_OVER.search(s):
        return int(m.group(1)), int(m.group(1)) + 5
    if m := re.fullmatch(r"\s*(\d+)\s*", s):
        return int(m.group(1)), int(m.group(1))
    return None


def age_mid(label):
    """Middle of an age band, a single age itself, or None for "All ages"."""
    span = age_span(label)
    return None if span is None else (span[0] + span[1]) / 2


def age_on_scale(label):
    """False for bands centred above 45 ("45-49", "65+"), which charts by age leave out."""
    mid = age_mid(label)
    return mid is None or mid <= AGE_AXIS[1]


def age_color(label):
    """Color for an age (25), band ("25-29", (25, 29)) or open band ("Under 20", "35+")."""
    span = age_span(label)
    if span is None:
        return ALL_AGES_COLOR
    hue = _age_hue(min(AGE_AXIS[1], max(AGE_AXIS[0], (span[0] + span[1]) / 2)))
    width = span[1] - span[0] or 5
    extra = min(AGE_WIDTHS[1], max(AGE_WIDTHS[0], width)) - 5
    chroma = _max_chroma(AGE_LIGHTNESS, AGE_CHROMA, hue) * (1 - 0.06 * max(0, extra))
    light = AGE_LIGHTNESS + (0.022 if extra > 0 else 0.035) * extra  # wide bands stay readable on white
    rgb = _oklch_to_linear(light, _max_chroma(light, chroma, hue), hue)
    return "#" + "".join(f"{round(255 * _gamma(_clamp(v))):02x}" for v in rgb)


def _age_hue(age):
    ages = list(AGE_HUES)
    lo, hi = next((a, b) for a, b in zip(ages, ages[1:]) if age <= b)
    return AGE_HUES[lo] + (AGE_HUES[hi] - AGE_HUES[lo]) * (age - lo) / (hi - lo)


def _oklch_to_linear(light, chroma, hue):
    """Linear sRGB of an OKLCH color (Ottosson 2020); outside 0-1 if sRGB can't show it."""
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    x = (light + 0.3963377774 * a + 0.2158037573 * b) ** 3
    y = (light - 0.1055613458 * a - 0.0638541728 * b) ** 3
    z = (light - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
            -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
            -0.0041960863 * x - 0.7034186147 * y + 1.7076147010 * z)


def _max_chroma(light, chroma, hue):
    """The chroma, or the most sRGB can show at this lightness and hue if that is less."""
    while chroma > 0 and not all(-1e-4 <= v <= 1.0001 for v in _oklch_to_linear(light, chroma, hue)):
        chroma -= 0.002
    return max(0.0, chroma)


def _gamma(v):
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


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
