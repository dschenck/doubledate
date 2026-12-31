"""
A Calendar of pandas Timestamps behaves as the same Calendar of dates, and
returns Timestamps.
"""

import datetime

import pandas as pd
import pytest

import doubledate as dtwo

# weekdays of the first half of 2024, with a gap on Friday 29 March
INDEX = pd.bdate_range("2024-01-01", "2024-06-28").drop(pd.Timestamp("2024-03-29"))
DAYS = [timestamp.date() for timestamp in INDEX]

PRESENT = datetime.date(2024, 3, 8)
MISSING = datetime.date(2024, 3, 9)  # a Saturday


@pytest.fixture
def calendar():
    return dtwo.Calendar(INDEX)


@pytest.fixture
def reference():
    return dtwo.Calendar(DAYS)


def ts(date):
    return pd.Timestamp(date)


def assert_same(actual, expected):
    """
    actual holds Timestamps, on the same days as the dates in expected
    """
    if isinstance(expected, datetime.date):
        assert type(actual) is pd.Timestamp
        assert actual == ts(expected)
    else:
        actual, expected = list(actual), list(expected)
        assert len(actual) == len(expected)
        for a, e in zip(actual, expected, strict=True):
            assert_same(a, e)


def test_construction(calendar, reference):
    assert_same(calendar, reference)
    assert_same(dtwo.Calendar(pd.Series(INDEX)), reference)
    assert_same(dtwo.Calendar([*INDEX[::-1], INDEX[0]]), reference)


def test_create_with_timestamps():
    calendar = dtwo.Calendar.create(
        "B",
        starting=ts("2024-01-01"),
        ending=ts("2024-01-31"),
        dtype=pd.Timestamp,
    )
    assert_same(
        calendar,
        dtwo.Calendar(d for d in DAYS if d.month == 1),
    )


def test_membership(calendar):
    assert ts(PRESENT) in calendar
    assert ts(MISSING) not in calendar
    assert calendar.index(ts(PRESENT)) == DAYS.index(PRESENT)


@pytest.mark.parametrize("method", ["asof", "lb", "fa"])
@pytest.mark.parametrize("date", [PRESENT, MISSING])
def test_lookup(calendar, reference, method, date):
    assert_same(getattr(calendar, method)(ts(date)), getattr(reference, method)(date))


@pytest.mark.parametrize("method", ["asof", "lb", "fa"])
def test_lookup_of_an_index(calendar, reference, method):
    dates = [PRESENT, MISSING]
    assert_same(
        getattr(calendar, method)(pd.DatetimeIndex(dates)),
        getattr(reference, method)(dates),
    )


@pytest.mark.parametrize(
    "date, roll", [(PRESENT, None), (MISSING, "forward"), (MISSING, "back")]
)
def test_offset(calendar, reference, date, roll):
    assert_same(
        calendar.offset(ts(date), 2, roll=roll),
        reference.offset(date, 2, roll=roll),
    )


@pytest.mark.parametrize(
    "method",
    ["som", "eom", "soq", "eoq", "sot", "eot", "sos", "eos", "soy", "eoy"],
)
def test_period_boundaries(calendar, reference, method):
    assert_same(
        getattr(calendar, method)(ts(PRESENT)), getattr(reference, method)(PRESENT)
    )


@pytest.mark.parametrize("frequency", ["Y", "H", "T", "Q", "M", "W", "W-FRI"])
def test_dayof(calendar, reference, frequency):
    actual = calendar.dayof(frequency)
    expected = reference.dayof(frequency)
    assert actual[ts(PRESENT)] == expected[PRESENT]
    assert [actual[t] for t in INDEX] == [expected[d] for d in DAYS]


@pytest.mark.parametrize("method, frequency", [("daysfrom", "MS"), ("daysto", "ME")])
def test_day_counts(calendar, reference, method, frequency):
    actual = getattr(calendar, method)(frequency)
    expected = getattr(reference, method)(frequency)
    assert [actual[t] for t in INDEX] == [expected[d] for d in DAYS]


def test_daysbetween(calendar, reference):
    assert calendar.daysbetween(ts(PRESENT), ts("2024-04-02")) == (
        reference.daysbetween(PRESENT, datetime.date(2024, 4, 2))
    )


def test_slicing(calendar, reference):
    assert_same(calendar[0], reference[0])
    assert_same(calendar[-5:], reference[-5:])
    assert_same(
        calendar[ts(PRESENT) : ts("2024-04-02")],
        reference[PRESENT : datetime.date(2024, 4, 2)],
    )


@pytest.mark.parametrize("frequency", ["Y", "H", "T", "Q", "M", "W", "W-FRI"])
def test_groupby(calendar, reference, frequency):
    actual = calendar.groupby(frequency)
    expected = reference.groupby(frequency)
    assert_same(actual, expected)
    assert_same(actual.first(), expected.first())
    assert_same(actual.last(), expected.last())


def test_nth_and_split(calendar, reference):
    assert_same(calendar.groupby("M").nth(2), reference.groupby("M").nth(2))
    assert_same(calendar.split(on=dtwo.BD(1)), reference.split(on=dtwo.BD(1)))


def test_filter_and_inverse(calendar, reference):
    assert_same(calendar.filter(month=3), reference.filter(month=3))
    assert_same(calendar.inverse(), reference.inverse())


def test_set_operations(calendar, reference):
    extra = datetime.date(2024, 7, 1)
    assert_same(calendar + ts(extra), reference + extra)
    assert_same(calendar.union([ts(extra)]), reference.union([extra]))
    assert_same(calendar.difference([ts(PRESENT)]), reference.difference([PRESENT]))
    assert_same(
        calendar.intersection([ts(PRESENT), ts(MISSING)]),
        reference.intersection([PRESENT, MISSING]),
    )


def test_timezone_aware():
    index = pd.bdate_range("2024-01-01", "2024-01-31", tz="Europe/Paris")
    calendar = dtwo.Calendar(index)
    saturday = pd.Timestamp("2024-01-06", tz="Europe/Paris")
    assert calendar.asof(saturday) == index[4]
    assert calendar.fa(saturday) == index[5]
    assert calendar.eom(index[0]) == index[-1]
    assert str(calendar.asof(saturday).tz) == "Europe/Paris"
