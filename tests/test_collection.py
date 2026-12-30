import datetime

import pytest

import doubledate as dtwo


def test_index(calendar):
    assert datetime.date(2014, 12, 16) in calendar.groupby("M")
    assert datetime.date(2014, 12, 25) not in calendar.groupby("M")


def test_collection_from_generator(calendar):
    collection = dtwo.calendar.Collection(group for group in calendar.groupby("M"))
    assert len(collection) == len(calendar.groupby("M"))


D = dtwo.date


@pytest.fixture
def months():
    return dtwo.Calendar(
        [D(2020, 1, 1), D(2020, 1, 2), D(2020, 1, 3), D(2020, 2, 3)]
    ).groupby("M")


def test_collection_rejects_non_calendars():
    with pytest.raises(TypeError):
        dtwo.calendar.Collection([1])


def test_first_and_last(months):
    assert months.first().dates == [D(2020, 1, 1), D(2020, 2, 3)]
    assert months.last().dates == [D(2020, 1, 3), D(2020, 2, 3)]


def test_nth(months):
    assert months.nth(1, onerror="skip").dates == [D(2020, 1, 2)]
    assert months.nth(2, base=1, onerror="skip").dates == [D(2020, 1, 2)]
    assert months.nth(slice(1, 3), base=1).dates == [
        D(2020, 1, 1),
        D(2020, 1, 2),
        D(2020, 2, 3),
    ]


def test_index_and_contains(months):
    assert months.index(D(2020, 2, 3)) == 1
    assert months.index(months[1]) == 1
    assert D(2020, 2, 3) in months
    assert D(2020, 3, 1) not in months
    assert months[0] in months
    with pytest.raises(IndexError):
        months.index(D(2020, 3, 1))
    with pytest.raises(ValueError):
        months.index("2020-01-01")
    with pytest.raises(ValueError):
        assert "2020-01-01" in months


@pytest.mark.parametrize(
    "onerror, expected",
    [
        ("skip", [D(2020, 1, 2)]),
        ("drop", [D(2020, 1, 2)]),
        ("first", [D(2020, 1, 2), D(2020, 2, 3)]),
        ("last", [D(2020, 1, 2), D(2020, 2, 3)]),
        (lambda period: period[0], [D(2020, 1, 2), D(2020, 2, 3)]),
    ],
)
def test_apply_onerror(months, onerror, expected):
    assert months.apply(lambda p: p[1], onerror=onerror).combine().dates == expected


def test_apply_errors_and_return_types(months):
    with pytest.raises(IndexError):
        months.apply(lambda p: p[1])
    with pytest.raises(ValueError):
        months.apply(lambda p: p[1], onerror="other")
    with pytest.raises(ValueError):
        months.apply(1)
    with pytest.raises(ValueError):
        months.apply(lambda p: 1)

    assert months.apply(list).combine() == months.combine()
    assert months.apply(lambda p: p).combine() == months.combine()


def test_filter(months):
    assert len(months.filter(lambda p: len(p) > 1)) == 1
    with pytest.raises(ValueError):
        months.filter(1)


def test_nth_open_ended_slices(months):
    assert months.nth(slice(None, 2), base=1).dates == [D(2020, 1, 1), D(2020, 2, 3)]
    assert months.nth(slice(2, None), base=1).dates == [D(2020, 1, 2), D(2020, 1, 3)]
