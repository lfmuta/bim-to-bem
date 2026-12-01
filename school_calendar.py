"""
School calendar for educational buildings: 200 days of classes per year (INI-C Table A.2, educational typology).

Days without classes: weekends, national holidays (plus Carnival, Good Friday and Corpus Christi), summer
vacation from late December until the second Monday of February and two weeks in July starting on the
second Monday of July. The start of the December vacation is set so that the year has exactly 200 days of
classes.

The simulation year is the year of the first record of the weather file (for example 2055 in a 2050s scenario
file), so that the weekdays and the movable holidays match the calendar. Without a weather file, 2023 is used.
"""
import logging
from datetime import date, timedelta
from pathlib import Path

import openstudio

CALENDAR_YEAR = 2023
SCHOOL_DAYS = 200
FIXED_HOLIDAYS = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)]
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def easter(year):
    """Easter Sunday (Gregorian calendar, anonymous algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _nth_monday(year, month, n):
    first = date(year, month, 1)
    return first + timedelta(days=(7 - first.weekday()) % 7, weeks=n - 1)


def holidays(year):
    easter_day = easter(year)
    days = {date(year, month, day) for month, day in FIXED_HOLIDAYS}
    days |= {easter_day - timedelta(days=48), easter_day - timedelta(days=47), easter_day - timedelta(days=2),
             easter_day + timedelta(days=60)}
    return days


def school_calendar(year=CALENDAR_YEAR, school_days=SCHOOL_DAYS):
    """Returns the vacation periods [(start, end)] and the holidays outside them for the given year."""
    year_holidays = holidays(year)
    classes_start = _nth_monday(year, 2, 2)
    july_start = _nth_monday(year, 7, 2)
    july_end = july_start + timedelta(days=11)

    def class_days(december_start):
        count = 0
        day = classes_start
        while day < december_start:
            if day.weekday() < 5 and day not in year_holidays and not july_start <= day <= july_end:
                count += 1
            day += timedelta(days=1)
        return count

    december_start = date(year + 1, 1, 1)
    while class_days(december_start) > school_days:
        december_start -= timedelta(days=1)
    vacations = [(date(year, 1, 1), classes_start - timedelta(days=1)), (july_start, july_end),
                 (december_start, date(year, 12, 31))]
    term_holidays = sorted(day for day in year_holidays
                           if not any(start <= day <= end for start, end in vacations))
    return vacations, term_holidays, class_days(december_start)


def _off_rule(ruleset, name):
    rule = openstudio.model.ScheduleRule(ruleset)
    rule.setName(name)
    for day_name in DAY_NAMES:
        getattr(rule, f"setApply{day_name}")(True)
    day_schedule = rule.daySchedule()
    day_schedule.setName(f"{name} Day")
    day_schedule.addValue(openstudio.Time(0, 24, 0, 0), 0.0)
    return rule


def weather_file_year(epw, default=CALENDAR_YEAR):
    """Year of the first data record of an EPW file (path or bytes), or the default when it cannot be read."""
    try:
        data = Path(epw).read_bytes() if isinstance(epw, (str, Path)) else bytes(epw)
        first_record = data.decode("latin-1").splitlines()[8]
        year = int(first_record.split(",")[0])
        return year if 1900 <= year <= 2200 else default
    except (OSError, IndexError, ValueError):
        return default


def apply_school_calendar(model, ruleset, year=None):
    """Turns the ruleset off on vacations and holidays and fixes the simulation year. Returns the days of classes."""
    year = year or CALENDAR_YEAR
    year_description = model.getYearDescription()
    year_description.setCalendarYear(year)
    vacations, term_holidays, days = school_calendar(year)
    name = ruleset.nameString()
    for start, end in vacations:
        rule = _off_rule(ruleset, f"{name} - Vacation {start:%d/%m} to {end:%d/%m}")
        rule.setStartDate(year_description.makeDate(openstudio.MonthOfYear(start.month), start.day))
        rule.setEndDate(year_description.makeDate(openstudio.MonthOfYear(end.month), end.day))
    if term_holidays:
        rule = _off_rule(ruleset, f"{name} - Holidays")
        for day in term_holidays:
            rule.addSpecificDate(year_description.makeDate(openstudio.MonthOfYear(day.month), day.day))
    logging.info(f"School calendar {year} applied to '{name}': {days} days of classes, vacations "
                 + ", ".join(f"{start:%d/%m}-{end:%d/%m}" for start, end in vacations))
    return days
