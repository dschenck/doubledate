import datetime
import operator

import dateutil.rrule
import pytest

import doubledate as dtwo


def test_generate():
    calendar = dtwo.Calendar.generate(
        datetime.date(2021, 1, 1), datetime.date(2021, 12, 31)
    )

    assert len(calendar) == 365
    assert calendar[0] == datetime.date(2021, 1, 1)
    assert calendar[-1] == datetime.date(2021, 12, 31)

    calendar = dtwo.Calendar.generate(
        datetime.date(2021, 1, 1), datetime.date(2021, 1, 1)
    )

    assert len(calendar) == 1
    assert calendar[0] == calendar[-1] == datetime.date(2021, 1, 1)

    # test if starting > ending date
    calendar = dtwo.Calendar.generate(
        datetime.date(2021, 12, 31), datetime.date(2021, 1, 1)
    )

    assert len(calendar) == 0


def test_indexing():
    cal = dtwo.Calendar(
        [datetime.date(2019, 1, 1) + datetime.timedelta(i) for i in range(45)]
    )

    assert cal[0] == datetime.date(2019, 1, 1)
    assert cal[-1] == datetime.date(2019, 2, 14)
    assert cal[0:31][-1] == datetime.date(2019, 1, 31)
    assert cal[:31][0] == datetime.date(2019, 1, 1)


def test_slicing():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]

    calendar = dtwo.Calendar(dates)

    assert calendar[0:2] == dtwo.Calendar(
        [datetime.date(2019, 8, 15), datetime.date(2019, 8, 16)]
    )
    assert calendar[-2:] == dtwo.Calendar(
        [datetime.date(2019, 8, 19), datetime.date(2019, 8, 20)]
    )
    assert calendar[datetime.date(2019, 8, 1) :] == calendar
    assert calendar[datetime.date(2019, 8, 15) :][0] == datetime.date(2019, 8, 15)
    assert calendar[datetime.date(2019, 8, 17) :][0] == datetime.date(2019, 8, 19)

    assert calendar[: datetime.date(2019, 8, 18)][-1] == datetime.date(2019, 8, 16)
    assert calendar[: datetime.date(2019, 8, 19)][-1] == datetime.date(2019, 8, 19)
    assert calendar[: datetime.date(2019, 8, 22)][-1] == datetime.date(2019, 8, 20)

    assert len(calendar[datetime.date(2019, 8, 21) :]) == 0
    assert len(calendar[: datetime.date(2019, 8, 1)]) == 0


def test_first_last():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    cdr = dtwo.Calendar(dates)

    assert cdr.first == datetime.date(2019, 8, 15)
    assert cdr.last == datetime.date(2019, 8, 20)


def test_filter():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    cdr = dtwo.Calendar(dates)

    assert cdr.filter(weekday=4) == dtwo.Calendar([datetime.date(2019, 8, 16)])


def test_groupby():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]

    cdr = dtwo.Calendar(dates)

    assert cdr.groupby("W").first() == dtwo.Calendar([dates[0], dates[2]])
    assert cdr.groupby("M").first() == dtwo.Calendar([dates[0]])
    assert cdr.groupby("Y").last() == dtwo.Calendar([dates[-1]])

    assert cdr.groupby("W").apply(lambda c: c[0:1]).combine() == dtwo.Calendar(
        dates[0:1] + dates[2:3]
    )

    assert cdr.groupby("W").apply(lambda c: c[0]).combine() == dtwo.Calendar(
        dates[0:1] + dates[2:3]
    )


def test_fa():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    cdr = dtwo.Calendar(dates)

    assert cdr.fa(datetime.date(2019, 8, 16)) == datetime.date(2019, 8, 19)
    assert cdr.fa(datetime.date(2019, 8, 17)) == datetime.date(2019, 8, 19)
    assert cdr.fa(datetime.date(2019, 8, 1)) == datetime.date(2019, 8, 15)
    assert cdr.fa(datetime.date(2019, 9, 1), None) is None


def test_lb():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    cdr = dtwo.Calendar(dates)

    assert cdr.lb(datetime.date(2019, 8, 16)) == datetime.date(2019, 8, 15)
    assert cdr.lb(datetime.date(2019, 8, 17)) == datetime.date(2019, 8, 16)
    assert cdr.lb(datetime.date(2019, 8, 30)) == datetime.date(2019, 8, 20)
    assert cdr.lb(datetime.date(2019, 8, 1), None) is None


def test_contains():
    dates = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    cdr = dtwo.Calendar(dates)

    assert dates[0] in cdr

    assert dates[-1] in cdr

    assert datetime.date(2019, 8, 17) not in cdr


def test_dayof():
    dates = [
        datetime.date(2019, 7, 14),
        datetime.date(2019, 7, 29),
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]

    cdr = dtwo.Calendar(dates)

    assert cdr.dayof("M")[dates[0]] == 1
    assert cdr.dayof("M")[dates[1]] == 2
    assert cdr.dayof("M")[dates[3]] == 2
    assert cdr.dayof("Y")[dates[3]] == 4
    assert cdr.dayof("W")[dates[4]] == 1
    assert cdr.dayof("W")[dates[-1]] == 2


def test_setmethods():
    c1 = dtwo.Calendar(
        [
            datetime.date(2019, 7, 14),
            datetime.date(2019, 7, 29),
            datetime.date(2019, 8, 15),
            datetime.date(2019, 8, 16),
            datetime.date(2019, 8, 19),
        ]
    )

    c2 = dtwo.Calendar(
        [
            datetime.date(2019, 7, 14),
            datetime.date(2019, 7, 20),
            datetime.date(2019, 8, 15),
            datetime.date(2019, 8, 17),
            datetime.date(2019, 8, 19),
        ]
    )

    assert c1.union(c2) == dtwo.Calendar(set(c1.dates).union(c2.dates))

    assert c1.intersection(c2) == dtwo.Calendar(
        set(c1.dates).intersection(set(c2.dates))
    )


def test_snap():
    dates = [
        datetime.date(2019, 7, 14),
        datetime.date(2019, 7, 29),
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    cdr = dtwo.Calendar(dates)

    refdates = [
        datetime.date(2019, 7, 14),
        datetime.date(2019, 7, 20),
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 17),
        datetime.date(2019, 8, 19),
        datetime.date(2019, 8, 20),
    ]
    ref = dtwo.Calendar(refdates)

    snapped = cdr.snap(ref)

    assert list(snapped) == [dates[0], dates[2], dates[4], dates[5]]

    snapped = cdr.snap(ref, fallback="next")

    assert list(snapped) == [
        refdates[0],
        refdates[2],
        refdates[3],
        refdates[4],
        refdates[5],
    ]

    snapped = cdr.snap(ref, fallback="previous")

    assert list(snapped) == [
        refdates[0],
        refdates[1],
        refdates[2],
        refdates[4],
        refdates[5],
    ]


def test_asof(calendar):
    # a normal, open Monday
    assert calendar.asof(datetime.date(2019, 10, 21)) == datetime.date(2019, 10, 21)

    # saturday 19/10/2019
    assert calendar.asof(datetime.date(2019, 10, 19)) == datetime.date(2019, 10, 18)

    # sunday 20/10/2019
    assert calendar.asof(datetime.date(2019, 10, 20)) == datetime.date(2019, 10, 18)

    # a date way past the last date of the calendar
    assert calendar.asof(datetime.date(2019, 12, 31)) == datetime.date(2019, 11, 15)

    # a date way before the first date
    with pytest.raises(KeyError):
        calendar.asof(datetime.date(2000, 1, 1))


def test_daysfrom(calendar):
    assert calendar.daysfrom("YS")[datetime.date(2018, 1, 10)] == 6

    assert calendar.daysfrom("WS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 10, 28) : datetime.date(2019, 10, 30)]
    )
    assert calendar.daysfrom("WS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 10, 28) : datetime.date(2019, 10, 30)]
    )

    assert calendar.daysfrom("MS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 10, 1) : datetime.date(2019, 10, 30)]
    )
    assert calendar.daysfrom("MS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 10, 1) : datetime.date(2019, 10, 30)]
    )

    assert calendar.daysfrom("QS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 10, 1) : datetime.date(2019, 10, 30)]
    )
    assert calendar.daysfrom("QS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 10, 1) : datetime.date(2019, 10, 30)]
    )

    assert calendar.daysfrom("HS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 7, 1) : datetime.date(2019, 10, 30)]
    )
    assert calendar.daysfrom("HS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 7, 1) : datetime.date(2019, 10, 30)]
    )

    assert calendar.daysfrom("YS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 1, 1) : datetime.date(2019, 10, 30)]
    )
    assert calendar.daysfrom("YS")[datetime.date(2019, 10, 31)] == len(
        calendar[datetime.date(2019, 1, 1) : datetime.date(2019, 10, 30)]
    )


def test_daysto(calendar):
    assert calendar.daysto("WE")[datetime.date(2018, 10, 31)] == 2
    assert calendar.daysto("WE")[datetime.date(2018, 10, 31)] == 2

    assert calendar.daysto("ME")[datetime.date(2018, 1, 8)] == 16
    assert calendar.daysto("ME")[datetime.date(2018, 1, 8)] == 16

    assert calendar.daysto("QE")[datetime.date(2018, 5, 25)] == len(
        calendar[datetime.date(2018, 5, 26) : datetime.date(2018, 6, 30)]
    )
    assert calendar.daysto("QE")[datetime.date(2018, 5, 25)] == len(
        calendar[datetime.date(2018, 5, 26) : datetime.date(2018, 6, 30)]
    )

    assert calendar.daysto("HE")[datetime.date(2018, 5, 25)] == len(
        calendar[datetime.date(2018, 5, 26) : datetime.date(2018, 6, 30)]
    )
    assert calendar.daysto("HE")[datetime.date(2018, 5, 25)] == len(
        calendar[datetime.date(2018, 5, 26) : datetime.date(2018, 6, 30)]
    )

    assert calendar.daysto("YE")[datetime.date(2018, 5, 25)] == len(
        calendar[datetime.date(2018, 5, 26) : datetime.date(2018, 12, 31)]
    )
    assert calendar.daysto("YE")[datetime.date(2018, 5, 25)] == len(
        calendar[datetime.date(2018, 5, 26) : datetime.date(2018, 12, 31)]
    )


def test_between(calendar):
    assert calendar.daysbetween(calendar[0], calendar[99]) == len(calendar[0:99])
    assert calendar.daysbetween(calendar[50], calendar[100], "both") == 51
    assert calendar.daysbetween(calendar[50], calendar[100], "left") == 50
    assert calendar.daysbetween(calendar[50], calendar[100], "right") == 50


def test__add__(calendar):
    # add two calendars
    combined = calendar[5:20] + calendar[10:30]
    assert isinstance(calendar, dtwo.Calendar)
    assert len(combined) == 30 - 5

    # add a date to a calendar
    combined = calendar[0:5] + calendar[5]
    assert isinstance(calendar, dtwo.Calendar)
    assert len(combined) == 6


@pytest.mark.parametrize(
    "op, method",
    [
        (operator.or_, "union"),
        (operator.sub, "difference"),
        (operator.and_, "intersection"),
    ],
)
def test_set_operators(calendar, op, method):
    first, second = calendar[5:20], calendar[10:30]
    date = calendar[12]

    for other in (second, second.dates, date):
        values = [date] if other is date else other
        combined = op(first, other)
        assert type(combined) is dtwo.Calendar
        assert combined == getattr(first, method)(values)

    with pytest.raises(TypeError):
        op(first, 1)


def test_calendar_utilities(calendar):
    assert calendar.eom(datetime.date(2018, 9, 19)) == datetime.date(2018, 9, 28)
    assert calendar.som(datetime.date(2018, 9, 19)) == datetime.date(2018, 9, 4)
    assert calendar.eoq(datetime.date(2018, 9, 19)) == datetime.date(2018, 9, 28)
    assert calendar.soq(datetime.date(2018, 9, 19)) == datetime.date(2018, 7, 2)
    assert calendar.eoy(datetime.date(2018, 9, 19)) == datetime.date(2018, 12, 31)
    assert calendar.soy(datetime.date(2018, 9, 19)) == datetime.date(2018, 1, 2)
    assert calendar.eoy(datetime.date(2019, 11, 14)) == datetime.date(2019, 11, 15)
    assert calendar.eoy(datetime.date(2019, 11, 15)) == datetime.date(2019, 11, 15)
    assert calendar.soy(datetime.date(2014, 12, 22)) == datetime.date(2014, 11, 17)
    assert calendar.soy(datetime.date(2014, 11, 17)) == datetime.date(2014, 11, 17)


def test_splitter(calendar):
    assert isinstance(calendar.split(dtwo.BD(0, "M")).first(), dtwo.Calendar)
    assert isinstance(calendar.split(dtwo.BD(10, "M")).first(), dtwo.Calendar)
    assert isinstance(calendar.split(starting=dtwo.BD(10, "M")).first(), dtwo.Calendar)
    assert isinstance(calendar.split(ending=dtwo.BD(10, "M")).first(), dtwo.Calendar)

    # simply split on first day of month
    assert calendar.split(dtwo.BD(0)).first()[0] == datetime.date(2014, 11, 17)
    assert calendar.split(dtwo.BD(0)).last()[0] == datetime.date(2014, 11, 28)

    # simply split on first day of month
    assert calendar.split(starting=dtwo.BD(0)).first()[0] == datetime.date(2014, 11, 17)
    assert calendar.split(starting=dtwo.BD(0)).last()[0] == datetime.date(2014, 11, 28)

    # should be the same as splitting on last day of the month
    assert calendar.split(ending=dtwo.BD(-1)).first()[0] == datetime.date(2014, 11, 17)
    assert calendar.split(ending=dtwo.BD(-1)).last()[0] == datetime.date(2014, 11, 28)

    # simply split on first day of month
    assert calendar.split(ending=dtwo.BD(0)).first()[0] == datetime.date(2014, 11, 17)
    assert calendar.split(ending=dtwo.BD(0)).first()[1] == datetime.date(2014, 11, 18)
    assert calendar.split(ending=dtwo.BD(0)).first()[2] == datetime.date(2014, 12, 2)


def test_inversing_with_bounds():
    calendar = dtwo.Calendar(
        [datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)]
    ).inverse(datetime.date(2022, 1, 1), datetime.date(2022, 12, 31))

    assert calendar[0] == datetime.date(2022, 1, 1)
    assert calendar[-1] == datetime.date(2022, 12, 31)

    assert datetime.date(2022, 1, 17) not in calendar
    assert datetime.date(2022, 2, 14) not in calendar
    assert len(calendar) == 365 - 2

    # test with starting date equal to a holiday
    calendar = dtwo.Calendar(
        [datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)]
    ).inverse(datetime.date(2022, 1, 17), datetime.date(2022, 12, 31))

    assert calendar[0] == datetime.date(2022, 1, 18)


def test_inversing_with_no_bounds():
    calendar = dtwo.Calendar(
        [datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)]
    ).inverse()

    assert calendar[0] == datetime.date(2022, 1, 18)
    assert calendar[-1] == datetime.date(2022, 2, 13)


def test_equals():
    calendar = dtwo.Calendar([datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)])

    assert calendar == calendar
    assert calendar == [datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)]
    assert calendar == {datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)}
    assert calendar != [datetime.date(2022, 1, 18), datetime.date(2022, 2, 14)]
    assert calendar is not False
    assert calendar != "a string"
    assert calendar != 1


def test_apply(calendar):
    assert isinstance(
        calendar.apply(lambda date: datetime.datetime(date.year, date.month, 1)),
        dtwo.Calendar,
    )

    assert isinstance(calendar.apply(lambda date: date.year), list)


def test_resample_calendar_by_weekday(calendar):
    groups = calendar.resample("W-MON")
    assert all(len(week) < 7 for week in groups)
    assert groups.calendars[-1][0] == datetime.date(2019, 11, 12)  # Tuesday

    dates = calendar.resample("W-TUE").first()
    assert dates[-1] == datetime.date(2019, 11, 13)  # Wednesday


def test_join():
    cdr1 = dtwo.Calendar(
        [
            datetime.date(2019, 7, 13),
            datetime.date(2019, 7, 29),
            datetime.date(2019, 8, 15),
            datetime.date(2019, 8, 16),
            datetime.date(2019, 8, 19),
            datetime.date(2019, 8, 20),
        ]
    )

    cdr2 = dtwo.Calendar(
        [
            datetime.date(2019, 7, 14),
            datetime.date(2019, 7, 29),
            datetime.date(2019, 8, 15),
            datetime.date(2019, 8, 16),
            datetime.date(2019, 8, 17),
            datetime.date(2019, 8, 21),
            datetime.date(2019, 8, 22),
            datetime.date(2019, 8, 23),
        ]
    )

    join = cdr1.join(cdr2)

    assert datetime.date(2019, 7, 13) in join
    assert datetime.date(2019, 7, 14) not in join

    assert datetime.date(2019, 8, 17) not in join
    assert datetime.date(2019, 8, 23) in join

    join = cdr1.join(cdr2, on=datetime.date(2019, 8, 1))

    assert datetime.date(2019, 7, 13) in join
    assert datetime.date(2019, 7, 14) not in join

    assert datetime.date(2019, 8, 17) in join
    assert datetime.date(2019, 8, 20) not in join


def test_create():
    cdr = dtwo.Calendar.create(
        freq="D", starting=datetime.date(2020, 1, 1), ending=datetime.date(2023, 12, 31)
    )
    assert len(cdr) == 4 * 365 + 1


def test_lb_fa_at_bounds():
    cdr = dtwo.Calendar(
        [
            datetime.date(2019, 8, 15),
            datetime.date(2019, 8, 16),
            datetime.date(2019, 8, 19),
        ]
    )

    # nothing strictly before the first date / strictly after the last date
    with pytest.raises(KeyError):
        cdr.lb(datetime.date(2019, 8, 15))
    with pytest.raises(KeyError):
        cdr.fa(datetime.date(2019, 8, 19))

    assert cdr.lb(datetime.date(2019, 8, 15), default=None) is None
    assert cdr.fa(datetime.date(2019, 8, 19), default=None) is None
    assert cdr.asof(datetime.date(2019, 8, 20), side="right", default=None) is None


def test_hash():
    dates = [datetime.date(2022, 1, 17), datetime.date(2022, 2, 14)]
    assert hash(dtwo.Calendar(dates)) == hash(dtwo.Calendar(list(reversed(dates))))
    assert len({dtwo.Calendar(dates), dtwo.Calendar(dates)}) == 1


def test_groupby_week_across_year_end():
    cdr = dtwo.Calendar(
        [datetime.date(2024, 1, 1) + datetime.timedelta(i) for i in range(370)]
    )
    # 2024-12-30 and 2024-12-31 belong to ISO week 1 of 2025
    week = [group for group in cdr.groupby("W") if datetime.date(2024, 12, 31) in group]
    assert week[0].dates == [
        datetime.date(2024, 12, 30) + datetime.timedelta(i) for i in range(6)
    ]
    assert all(len(group) <= 7 for group in cdr.groupby("W"))


def test_groupby_trimester(calendar):
    assert (
        len(
            calendar[datetime.date(2018, 1, 1) : datetime.date(2018, 12, 31)].groupby(
                "T"
            )
        )
        == 3
    )


def test_create_weekday_frequencies():
    cdr = dtwo.Calendar.create(
        "W-MON",
        starting=datetime.datetime(2023, 1, 1),
        ending=datetime.datetime(2023, 1, 31),
    )
    assert len(cdr) == 5
    assert all(d.weekday() == 0 for d in cdr)

    # scalar byweekday: first Monday each month
    cdr = dtwo.Calendar.create(
        "M",
        starting=datetime.datetime(2023, 1, 1),
        ending=datetime.datetime(2023, 12, 31),
        byweekday=dtwo.MON,
        bysetpos=1,
    )
    assert len(cdr) == 12
    assert cdr[0] == datetime.datetime(2023, 1, 2)

    cdr = dtwo.Calendar.create(
        "B",
        starting=datetime.datetime(2023, 1, 1),
        ending=datetime.datetime(2023, 1, 31),
    )
    assert len(cdr) == 22


def test_create_dtype():
    cdr = dtwo.Calendar.create(
        "D",
        starting=datetime.datetime(2023, 1, 1),
        ending=datetime.datetime(2023, 1, 3),
        dtype=lambda d: d.date(),
    )
    assert cdr.dates == [datetime.date(2023, 1, d) for d in (1, 2, 3)]


def test_snap_aliases():
    cdr = dtwo.Calendar([datetime.date(2019, 8, 15), datetime.date(2019, 8, 17)])
    ref = [
        datetime.date(2019, 8, 15),
        datetime.date(2019, 8, 16),
        datetime.date(2019, 8, 18),
    ]
    assert cdr.snap(ref, fallback="last") == cdr.snap(ref, fallback="previous")
    assert cdr.snap(ref, fallback="following") == cdr.snap(ref, fallback="next")


def test_slice_cache(calendar):
    start, stop = datetime.date(2016, 1, 1), datetime.date(2016, 12, 31)

    # cached: same object returned for the same pair of dates
    sliced = calendar[start:stop]
    assert calendar[start:stop] is sliced

    # same result as the uncached (index-based) slice
    expected = calendar.dates[
        calendar.__dates__.bisect_left(start) : calendar.__dates__.bisect_right(stop)
    ]
    assert sliced.dates == expected
    assert calendar[start:stop] == calendar[start:None][:stop]

    # inverted bounds still yield an empty calendar
    assert len(calendar[stop:start]) == 0

    # date-bounded slices keep their step
    assert calendar[start:stop:2].dates == sliced.dates[::2]

    # stepped slices and half-open slices are not cached
    assert calendar[start:stop:2] is not calendar[start:stop:2]
    assert calendar[start:] is not calendar[start:]


def test_slice_cache_is_bounded(calendar, monkeypatch):
    monkeypatch.setattr(dtwo.Calendar, "SLICE_CACHE_SIZE", 2)
    a = calendar[datetime.date(2015, 1, 1) : datetime.date(2015, 6, 30)]
    calendar[datetime.date(2016, 1, 1) : datetime.date(2016, 6, 30)]
    calendar[datetime.date(2017, 1, 1) : datetime.date(2017, 6, 30)]

    assert len(calendar.__slices__) == 2
    # the least recently used slice was evicted and is recomputed
    assert calendar[datetime.date(2015, 1, 1) : datetime.date(2015, 6, 30)] is not a


def test_create_rejects_unknown_frequency():
    with pytest.raises(ValueError):
        dtwo.Calendar.create(
            "BOGUS",
            starting=datetime.datetime(2023, 1, 1),
            ending=datetime.datetime(2023, 1, 31),
        )


D = dtwo.date


@pytest.fixture
def daily():
    return dtwo.Calendar.create(
        "D", starting=D(2020, 1, 1), ending=D(2021, 12, 31), dtype=lambda d: d.date()
    )


def test_bd_validates_its_arguments():
    with pytest.raises(TypeError):
        dtwo.BD("1")
    with pytest.raises(ValueError):
        dtwo.BD(1, "X")
    with pytest.raises(ValueError):
        dtwo.BD(1, base=2)


def test_bd_daily_frequency_returns_the_calendar(daily):
    assert dtwo.BD(1, "D").resolve(daily) is daily


@pytest.mark.parametrize(
    "onerror, expected",
    [
        ("skip", []),
        ("drop", []),
        ("first", [D(2020, 1, 30)]),
        ("last", [D(2020, 1, 31)]),
        (lambda period: period[0], [D(2020, 1, 30)]),
    ],
)
def test_bd_onerror(onerror, expected):
    calendar = dtwo.Calendar([D(2020, 1, 30), D(2020, 1, 31)])
    assert dtwo.BD(10).resolve(calendar, onerror=onerror).dates == expected


def test_bd_onerror_raise_and_unknown():
    calendar = dtwo.Calendar([D(2020, 1, 31)])
    with pytest.raises(IndexError):
        dtwo.BD(10).resolve(calendar, onerror="raise")
    with pytest.raises(ValueError):
        dtwo.BD(10).resolve(calendar, onerror="other")


def test_create_from_rrule_string():
    calendar = dtwo.Calendar.create(
        rrule="FREQ=DAILY;COUNT=3", starting=dtwo.datetime(2020, 1, 1)
    )
    assert calendar.dates == [dtwo.datetime(2020, 1, d) for d in (1, 2, 3)]


def test_generate_rejects_non_dates():
    with pytest.deprecated_call(), pytest.raises(TypeError):
        dtwo.Calendar.generate("2020-01-01", D(2020, 1, 2))


def test_bounds_and_dates(daily):
    assert (daily.start, daily.first) == (D(2020, 1, 1), D(2020, 1, 1))
    assert (daily.end, daily.last) == (D(2021, 12, 31), D(2021, 12, 31))
    assert daily.index([D(2020, 1, 1), D(2020, 1, 3)]) == [0, 2]


def test_slicing_by_date_with_a_step(daily):
    sliced = daily[D(2020, 1, 1) : D(2020, 1, 5) : 2]
    assert sliced.dates == [D(2020, 1, 1), D(2020, 1, 3), D(2020, 1, 5)]


def test_add_a_single_date_and_compare():
    calendar = dtwo.Calendar([D(2020, 1, 1)])
    assert (calendar + D(2020, 1, 2)).dates == [D(2020, 1, 1), D(2020, 1, 2)]
    assert calendar != 1
    assert calendar != [D(2020, 1, 1), D(2020, 1, 2)]
    assert calendar != [["unhashable"]]


def test_filter_validates_and_combines_criteria(daily):
    with pytest.raises(ValueError):
        daily.filter("not callable")
    with pytest.raises(ValueError):
        daily.filter()

    filtered = daily.filter(year=2021, semester=1, quarter=2, month=5, weekday=0)
    assert filtered.dates == [D(2021, 5, d) for d in (3, 10, 17, 24, 31)]
    assert daily.filter(year=2020, week=2).dates == [
        D(2020, 1, d) for d in range(6, 13)
    ]


def test_weekends():
    calendar = dtwo.Calendar.generate(D(2020, 1, 1), D(2020, 1, 7))
    assert calendar.weekends().dates == [D(2020, 1, 4), D(2020, 1, 5)]


@pytest.mark.parametrize(
    "method, frequency",
    [("daysfrom", "MS"), ("daysto", "ME")],
)
def test_datemaps_are_cached(daily, method, frequency):
    first = getattr(daily, method)(frequency)
    assert getattr(daily, method)(frequency) is first


@pytest.mark.parametrize(
    "bounds, expected", [("both", 5), ("left", 4), ("right", 4), (None, 3)]
)
def test_daysbetween(daily, bounds, expected):
    this, that = D(2020, 1, 1), D(2020, 1, 5)
    assert daily.daysbetween(this, that, bounds=bounds) == expected
    assert daily.daysbetween(that, this, bounds=bounds) == expected


def test_daysbetween_rejects_unknown_bounds(daily):
    with pytest.raises(ValueError):
        daily.daysbetween(D(2020, 1, 1), D(2020, 1, 5), bounds="other")


def test_offset_errors_and_lists(daily):
    assert daily.offset([D(2020, 1, 1), D(2020, 1, 2)], 1) == [
        D(2020, 1, 2),
        D(2020, 1, 3),
    ]
    with pytest.raises(ValueError):
        daily.offset(D(2019, 1, 1), 1)
    with pytest.raises(IndexError):
        daily.offset(D(2020, 1, 1), -1)
    with pytest.raises(IndexError):
        daily.offset(D(2021, 12, 31), 1)


@pytest.mark.parametrize(
    "day, days, roll, expected",
    [
        (4, 0, "forward", 6),
        (4, 0, "back", 3),
        (4, 1, "forward", 7),
        (4, -1, "back", 2),
        (3, 1, "forward", 6),  # in the calendar: not rolled
        (3, 1, "back", 6),
        (1, 1, "forward", 3),
        (9, -1, "back", 6),
    ],
)
def test_offset_roll(day, days, roll, expected):
    calendar = dtwo.Calendar([D(2020, 1, d) for d in (2, 3, 6, 7)])
    assert calendar.offset(D(2020, 1, day), days, roll=roll) == D(2020, 1, expected)
    assert calendar.offset([D(2020, 1, day)], days, roll=roll) == [D(2020, 1, expected)]


@pytest.mark.parametrize(
    "day, days, roll, error",
    [
        (4, 1, None, ValueError),
        (3, 1, "next", ValueError),
        (9, -1, "forward", IndexError),
        (1, 1, "back", IndexError),
        (7, 1, "back", IndexError),
    ],
)
def test_offset_roll_errors(day, days, roll, error):
    calendar = dtwo.Calendar([D(2020, 1, d) for d in (2, 3, 6, 7)])
    with pytest.raises(error):
        calendar.offset(D(2020, 1, day), days, roll=roll)


@pytest.mark.parametrize(
    "grouper, periods",
    [("W-FRI", 105), ("T", 6), ("H", 4), ("Y", 2)],
)
def test_groupby_frequencies(daily, grouper, periods):
    assert len(daily.groupby(grouper)) == periods


def test_groupby_iterable(daily):
    assert len(daily.groupby([d.year for d in daily])) == 2
    with pytest.raises(ValueError):
        daily.groupby([1])
    with pytest.raises(ValueError):
        daily.groupby("X")
    with pytest.raises(ValueError):
        daily.groupby(1)


def test_split_starting_and_ending(daily):
    starting = daily.split(starting=dtwo.BD(0))
    assert all(period.first.day == 1 for period in starting)
    ending = daily.split(ending=dtwo.BD(-1))
    assert all(period.last == dtwo.eom(period.last) for period in ending)

    with pytest.raises(ValueError):
        daily.split()
    with pytest.raises(TypeError):
        daily.split(1)


def test_lookups_on_lists(daily):
    dates = [D(2020, 2, 1), D(2020, 3, 1)]
    assert daily.fa(dates) == [D(2020, 2, 2), D(2020, 3, 2)]
    assert daily.lb(dates) == [D(2020, 1, 31), D(2020, 2, 29)]
    assert daily.asof(dates) == dates


def test_asof_rejects_unknown_side(daily):
    with pytest.raises(ValueError):
        daily.asof(D(2019, 1, 1), side="other")


def test_snap_rejects_unknown_fallback(daily):
    with pytest.raises(ValueError):
        daily.snap([], fallback="other")


def test_apply_to_non_dates(daily):
    assert daily[:2].apply(lambda d: d.day) == [1, 2]
    with pytest.raises(ValueError):
        daily.apply(1)


@pytest.mark.parametrize(
    "start_method, end_method, start, end",
    [
        ("som", "eom", D(2020, 5, 1), D(2020, 5, 31)),
        ("soq", "eoq", D(2020, 4, 1), D(2020, 6, 30)),
        ("sot", "eot", D(2020, 5, 1), D(2020, 8, 31)),
        ("sos", "eos", D(2020, 1, 1), D(2020, 6, 30)),
        ("soy", "eoy", D(2020, 1, 1), D(2020, 12, 31)),
    ],
)
def test_period_bounds(daily, start_method, end_method, start, end):
    assert getattr(daily, start_method)(D(2020, 5, 15)) == start
    assert getattr(daily, end_method)(D(2020, 5, 15)) == end
    # the calendar's own bounds are returned when a period runs past them
    assert getattr(daily, start_method)(D(2020, 1, 1)) == D(2020, 1, 1)
    assert getattr(daily, end_method)(D(2021, 12, 31)) == D(2021, 12, 31)


def test_pipe(daily):
    assert daily.pipe(len) == len(daily)


def test_difference(daily):
    assert daily[:3].difference([D(2020, 1, 2)]).dates == [D(2020, 1, 1), D(2020, 1, 3)]


def test_groupby_quarter(daily):
    assert len(daily.groupby("Q")) == 8


def test_create_accepts_a_dateutil_frequency():
    calendar = dtwo.Calendar.create(
        dateutil.rrule.DAILY,
        starting=dtwo.datetime(2020, 1, 1),
        ending=dtwo.datetime(2020, 1, 2),
    )
    assert len(calendar) == 2


@pytest.mark.parametrize("method", ["som", "soq", "sot", "sos", "soy"])
def test_period_start_of_a_later_period(daily, method):
    assert getattr(daily, method)(D(2021, 1, 15)) == D(2021, 1, 1)


def test_snap_drops_dates_by_default():
    calendar = dtwo.Calendar([D(2020, 1, 1), D(2020, 1, 2)])
    assert calendar.snap([D(2020, 1, 2)]).dates == [D(2020, 1, 2)]


@pytest.mark.parametrize(
    "days, expected",
    [
        ([], "<Calendar: empty>"),
        ([2], "<Calendar: 1 date, 2020-01-02>"),
        ([3, 2, 6], "<Calendar: 3 dates from 2020-01-02 to 2020-01-06>"),
    ],
)
def test_repr(days, expected):
    assert repr(dtwo.Calendar([dtwo.date(2020, 1, day) for day in days])) == expected


def test_collection_repr():
    calendar = dtwo.Calendar([dtwo.date(2020, 1, 2), dtwo.date(2020, 2, 3)])
    assert repr(calendar.groupby("M")) == "<Collection: 2 calendars>"
    assert repr(calendar.groupby("Y")) == "<Collection: 1 calendar>"


@pytest.mark.parametrize("freq, expected", [("h", 25), ("min", 1441), ("s", 86401)])
def test_create_intraday(freq, expected):
    calendar = dtwo.Calendar.create(freq, starting=D(2024, 1, 1), ending=D(2024, 1, 2))
    assert len(calendar) == expected


@pytest.mark.parametrize("freq", ["H", "MIN", "S", dtwo.H])
def test_create_former_intraday_codes(freq):
    with pytest.raises(ValueError, match="Expected freq"):
        dtwo.Calendar.create(freq, starting=D(2024, 1, 1), ending=D(2024, 1, 2))
