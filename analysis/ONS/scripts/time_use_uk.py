"""Time spent socialising (all adults) and on entertainment, socialising and other free time (by age) in the UK since
March 2020, from the ONS Online Time Use Survey.

The March 2026 edition repeats every earlier survey period, with the same figures as the March 2023, September 2023 and
March 2024 editions (checked for both measures), so it is the only one read. Socialising on its own isn't published by age.
It is downloaded by hand from the dataset page to data/ONS/time_use/march2026.xlsx:
https://www.ons.gov.uk/peoplepopulationandcommunity/personalandhouseholdfinances/incomeandwealth/datasets/timeuseintheuk
Writes outputs/time_socialising_uk.html, time_free_by_age_uk.html and time_use_uk.csv.
"""

import openpyxl
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html, y_limits_switch

# Survey period as the workbook words it: middle of the fieldwork, label. Worksheets 17 to 26 are in this order.
PERIODS = {
    "March to April 2020": ("2020-04-11", "March–April 2020"),
    "September to October 2020": ("2020-09-23", "September–October 2020"),
    "March 2021": ("2021-03-24", "March 2021"),
    "March 2022": ("2022-03-16", "March 2022"),
    "November 2022": ("2022-11-19", "November 2022"),
    "March 2023": ("2023-03-15", "March 2023"),
    "September 2023": ("2023-09-27", "September 2023"),
    "March 2024": ("2024-03-13", "March 2024"),
    "March 2025": ("2025-03-19", "March 2025"),
    "March 2026": ("2026-03-18", "March 2026"),
}
SOCIALISING = "Socialising, spending time with friends, family, neighbours and colleagues"
FREE_TIME = "Entertainment, socialising and other free time"
AGES = {"18-24": ("18 to 24", "16 to 24"), "25-34": ("25 to 34",), "35-44": ("35 to 44",)}
ONLINE_ONLY = "2022-01-01"  # telephone interviews stopped and Northern Ireland was added after March 2021


def words(cell):
    return " ".join(str(cell).split())


def sheet(book, name):
    return [r for r in book[name].iter_rows(values_only=True)]


def socialising(book):
    rows = []
    for number, period in enumerate(PERIODS, 17):
        cells = sheet(book, str(number))
        if period not in words(cells[1][0]):
            raise ValueError(f"worksheet {number} is {cells[1][0]!r}, not {period}")
        row = next(r for r in cells if r[0] and words(r[0]) == SOCIALISING)
        rows.append([SOCIALISING, "all", period, *row[1:4]])
    return rows


def free_time(book):
    cells = sheet(book, "7")
    header = next(i for i, r in enumerate(cells) if r[0] == "Activity")
    row = next(r for r in cells[header:] if r[0] == FREE_TIME)
    by_name = {words(h): v for h, v in zip(cells[header], row) if h}
    rows = []
    for age, names in AGES.items():
        for period in PERIODS:
            name = next(n for n in names if f"Aged {n} {period} Mean" in by_name)
            values = [by_name[f"Aged {name} {period} {c}"] for c in ("Mean", "LCL", "UCL")]
            rows.append([FREE_TIME, age, period, *(v if isinstance(v, (int, float)) else None for v in values)])
    return rows


def add_lines(fig, d, color, **where):
    """One line per side of the change of method."""
    dates = d.period.map(lambda p: PERIODS[p][0])
    for part in (d[dates < ONLINE_ONLY], d[dates >= ONLINE_ONLY]):
        fig.add_trace(go.Scatter(
            x=part.period.map(lambda p: PERIODS[p][0]), y=part["mean"], mode="lines+markers", showlegend=False,
            line=dict(color=color, width=2.2), marker=dict(size=7), customdata=part.period.map(lambda p: PERIODS[p][1]),
            error_y=dict(type="data", symmetric=False, array=part.upper - part["mean"], arrayminus=part["mean"] - part.lower,
                         color=color, thickness=1, width=0),
            hovertemplate="%{customdata}: %{y:.0f} minutes a day<extra></extra>"), **where)


def style(fig, title, height, top):
    fig.update_xaxes(range=["2020-01-01", "2026-07-01"], dtick="M12", tickformat="%Y")
    fig.update_yaxes(title_text="Minutes a day", col=1)
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.98, yanchor="top"),
                      height=height, hovermode="closest", margin=dict(t=top, r=20, l=60, b=40))


if __name__ == "__main__":
    book = openpyxl.load_workbook(data_dir("ONS") / "time_use" / "march2026.xlsx", read_only=True, data_only=True)
    d = pd.DataFrame(socialising(book) + free_time(book), columns=["activity", "age", "period", "mean", "lower", "upper"])
    out = outputs_dir("ONS")
    d.to_csv(out / "time_use_uk.csv", index=False)

    fig = make_subplots(rows=1, cols=1)
    add_lines(fig, d[d.activity == SOCIALISING], "#08306b", row=1, col=1)
    style(fig, "Time spent socialising, adults of all ages, United Kingdom", 420, 60)
    fig.update_yaxes(range=[0, 45], dtick=10)
    for period in ("March to April 2020", "March 2021"):
        bottom = d[(d.activity == SOCIALISING) & (d.period == period)].lower.iloc[0]
        fig.add_annotation(x=PERIODS[period][0], y=bottom, text="Lockdown", showarrow=False, yshift=-10, font_size=11)
    write_html(fig, out / "time_socialising_uk.html")

    fig = make_subplots(rows=1, cols=3, subplot_titles=[a.replace("-", "–") for a in AGES], horizontal_spacing=0.06)
    for j, age in enumerate(AGES, 1):
        add_lines(fig, d[(d.age == age)].dropna(subset=["mean"]), age_color(age), row=1, col=j)
    style(fig, "Time on entertainment, socialising and other free time by age, United Kingdom", 450, 110)
    y_limits_switch(fig, y=1.1)
    write_html(fig, out / "time_free_by_age_uk.html")
