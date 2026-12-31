import calendar
import datetime
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any, Generic, TypeAlias, TypeVar, cast, overload

import dateutil.parser

import doubledate.constants as constants

#: any date type (e.g. ``datetime.date``, ``datetime.datetime``); functions
#: annotated with ``D`` return the same type as the date they are given
D = TypeVar("D", bound=datetime.date)
V = TypeVar("V")

#: a weekday, either as a string (e.g. ``"MON"``) or an integer (Monday is 0)
Weekday: TypeAlias = str | int

#: a date written year first: YYYY-MM-DD (or with "/", "." or spaces) or YYYYMMDD
_YEAR_FIRST = re.compile(
    r"(?<!\d)(?:\d{4}([-/. ])\d{1,2}\1\d{1,2}|(?:19|20)\d{2}(?:0[1-9]|1[0-2])\d{2})(?!\d)"
)


def _weekday_number(weekday: Weekday) -> int:
    """
    Returns the weekday as an integer (Monday is :code:`0`).
    """
    if not isinstance(weekday, str):
        if weekday not in range(7):
            raise ValueError(
                f"expected weekday to be between 0 (Monday) and 6 (Sunday), "
                f"received {weekday}"
            )
        return weekday
    try:
        return constants.WEEKDAYS[weekday]
    except KeyError:
        raise ValueError(
            f"expected weekday to be one of {', '.join(constants.WEEKDAYS)}, "
            f"received {weekday}"
        ) from None


def today() -> datetime.date:
    """
    Returns today's date as a :code:`datetime.date` object.

    Returns
    -------
    datetime.date
        today's date

    See Also
    --------
    :func:`~doubledate.tomorrow`
        tomorrow's date
    :func:`~doubledate.yesterday`
        yesterday's date
    :func:`~doubledate.now`
        current datetime
    """
    return datetime.date.today()


def tomorrow() -> datetime.date:
    """
    Returns tomorrow's date as a :code:`datetime.date` object.

    Returns
    -------
    datetime.date
        tomorrow's date

    See Also
    --------
    :func:`~doubledate.today`
        today's date
    :func:`~doubledate.yesterday`
        yesterday's date
    :func:`~doubledate.now`
        current datetime
    """
    return datetime.date.today() + datetime.timedelta(days=1)


def yesterday() -> datetime.date:
    """
    Returns yesterday's date as a :code:`datetime.date` object.

    Returns
    -------
    datetime.date
        yesterday's date

    See Also
    --------
    :func:`~doubledate.today`
        today's date
    :func:`~doubledate.tomorrow`
        tomorrow's date
    :func:`~doubledate.now`
        current datetime
    """
    return datetime.date.today() - datetime.timedelta(days=1)


def now() -> datetime.datetime:
    """
    Returns :code:`datetime.datetime.now()`

    Returns
    -------
    datetime.datetime
        current datetime

    See Also
    --------
    :func:`~doubledate.today`
        today's date
    :func:`~doubledate.tomorrow`
        tomorrow's date
    :func:`~doubledate.yesterday`
        yesterday's date
    """
    return datetime.datetime.now()


def semester(date: datetime.date, *, base: int = 1) -> int:
    """
    Returns the semester of the given date.

    The first semester runs from 1 January to 30 June; the second
    from 1 July to 31 December.

    Parameters
    ----------
    date : datetime.date
        the date from which to determine the semester
    base : int, optional
        the index of the first semester (default is :code:`1`)

    Returns
    -------
    int
        semester's index

    Examples
    --------
    >>> semester(datetime.date(2020, 1, 10))
    1

    >>> semester(datetime.date(2020, 1, 10), base=0)
    0

    See Also
    --------
    :func:`~doubledate.trimester`
        trimester of a date
    :func:`~doubledate.quarter`
        quarter of a date
    :func:`~doubledate.sos`
        start of the semester
    :func:`~doubledate.eos`
        end of the semester
    """
    return (date.month - 1) // 6 + base


def trimester(date: datetime.date, *, base: int = 1) -> int:
    """
    Returns the trimester of the given date.

    Trimesters run from 1 January to 30 April, 1 May to 31 August
    and 1 September to 31 December.

    Parameters
    ----------
    date : datetime.date
        the date from which to determine the trimester
    base : int, optional
        the index of the first trimester (default is :code:`1`)

    Returns
    -------
    int
        trimester's index

    Examples
    --------
    >>> trimester(datetime.date(2020, 5, 10))
    2

    >>> trimester(datetime.date(2020, 5, 10), base=0)
    1

    >>> trimester(datetime.date(2020, 9, 10))
    3

    See Also
    --------
    :func:`~doubledate.semester`
        semester of a date
    :func:`~doubledate.quarter`
        quarter of a date
    :func:`~doubledate.sot`
        start of the trimester
    :func:`~doubledate.eot`
        end of the trimester
    """
    return (date.month - 1) // 4 + base


def quarter(date: datetime.date, *, base: int = 1) -> int:
    """
    Returns the quarter of the given date.

    Quarters run from 1 January to 31 March, 1 April to 30 June,
    1 July to 30 September and 1 October to 31 December.

    Parameters
    ----------
    date : datetime.date
        the date from which to determine the quarter
    base : int, optional
        the index of the first quarter (default is :code:`1`)

    Returns
    -------
    int
        quarter's index

    Examples
    --------
    >>> quarter(datetime.date(2020, 1, 10))
    1

    >>> quarter(datetime.date(2020, 1, 10), base=0)
    0

    See Also
    --------
    :func:`~doubledate.semester`
        semester of a date
    :func:`~doubledate.trimester`
        trimester of a date
    :func:`~doubledate.soq`
        start of the quarter
    :func:`~doubledate.eoq`
        end of the quarter
    """
    return (date.month - 1) // 3 + base


def sow(date: D, offset: int = 0, weekday: Weekday = "MON") -> D:
    """
    Returns the start of the week, i.e. the first date on or before the given date whose
    weekday is equal to the weekday argument, and offset by a given number of weeks.

    The weekday is given by name, or as an integer (Monday is :code:`0`).

    Parameters
    ----------
    date : datetime.date
        the date from which to determine the start of the week
    offset : int, optional
        the number of weeks from which to offset the most recent start
        of the week (default is :code:`0`)
    weekday : {:code:`"MON"`, :code:`"TUE"`, :code:`"WED"`, :code:`"THU"`, :code:`"FRI"`, :code:`"SAT"`, :code:`"SUN"`} or int, optional
        the weekday which defines the start of the week (default is :code:`"MON"`)

    Returns
    -------
    :code:`datetime.date`
        The start of the week

    Raises
    ------
    ValueError
        if the weekday is not a recognised name, or an integer between :code:`0` and :code:`6`

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15) #Wednesday
    >>> sow(today)
    datetime.date(2020, 1, 13) #last Monday

    >>> sow(today, 1)
    datetime.date(2020, 1, 20) #following Monday

    >>> sow(today, weekday="WED")
    datetime.date(2020, 1, 15) #today

    >>> sow(today, weekday="THU")
    datetime.date(2020, 1, 9) #last Thursday

    See Also
    --------
    :func:`~doubledate.eow`
        end of the week
    :func:`~doubledate.floor`
        start of any period
    """
    weekday = _weekday_number(weekday)
    return date + datetime.timedelta(offset * 7 - ((date.weekday() - weekday) % 7))


def next(weekday: Weekday, *, asof: datetime.date | None = None) -> datetime.date:
    """
    Returns the first weekday strictly after the :code:`asof` date (or today) for which
    the weekday is equal to the passed :code:`weekday` argument.

    The weekday is given by name, or as an integer (Monday is :code:`0`).

    Parameters
    ----------
    weekday : {:code:`"MON"`, :code:`"TUE"`, :code:`"WED"`, :code:`"THU"`, :code:`"FRI"`, :code:`"SAT"`, :code:`"SUN"`} or int
        the target weekday
    asof : datetime.date, optional
        the date from which to determine the next date (default is :code:`today`)

    Returns
    -------
    :code:`datetime.date`
        The first weekday strictly after the asof date

    Raises
    ------
    ValueError
        if the weekday is not a recognised name, or an integer between :code:`0` and :code:`6`

    Examples
    --------
    >>> next("WED", asof=datetime.date(2020,1,15))
    datetime.date(2020, 1, 22)

    >>> next("MON", asof=datetime.date(2020,1,15))
    datetime.date(2020, 1, 20)

    See Also
    --------
    :func:`~doubledate.last`
        previous given weekday
    :func:`~doubledate.offset`
        offset a date
    :func:`~doubledate.sow`
        start of the week
    :func:`~doubledate.eow`
        end of the week
    """
    return sow(asof or today(), offset=1, weekday=weekday)


def eow(date: D, offset: int = 0, weekday: Weekday = "SUN") -> D:
    """
    Returns the end of the week, i.e. the first date on or after the given date whose
    weekday is equal to the :code:`weekday` argument, and offset by a given number
    of weeks.

    The weekday is given by name, or as an integer (Monday is :code:`0`).

    Parameters
    ----------
    date : datetime.date
        the date from which to determine the end of the week
    offset : int, optional
        the number of weeks from which to offset the most recent end
        of the week (default is :code:`0`)
    weekday : {:code:`"MON"`, :code:`"TUE"`, :code:`"WED"`, :code:`"THU"`, :code:`"FRI"`, :code:`"SAT"`, :code:`"SUN"`} or int, optional
        the weekday which defines the end of the week (default is :code:`"SUN"`)

    Returns
    -------
    :code:`datetime.date`
        The end of the week


    Raises
    ------
    ValueError
        if the weekday is not a recognised name, or an integer between :code:`0` and :code:`6`

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15) #Wednesday
    >>> eow(today)
    datetime.date(2020, 1, 19) #Sunday (by default)

    >>> eow(today, 1)
    datetime.date(2020, 1, 26) #following Sunday

    >>> eow(today, weekday="THU")
    datetime.date(2020, 1, 16) #first Thursday on or after today

    >>> eow(today, weekday="THU", offset=-1)
    datetime.date(2020, 1, 9) #most recent Thursday strictly before today

    See Also
    --------
    :func:`~doubledate.sow`
        start of the week
    :func:`~doubledate.ceil`
        end of any period
    """
    weekday = _weekday_number(weekday)
    return date + datetime.timedelta((weekday - date.weekday()) % 7 + offset * 7)


def last(weekday: Weekday, *, asof: datetime.date | None = None) -> datetime.date:
    """
    Returns the most recent date strictly before today (or the :code:`asof` date) for
    which the weekday is equal to the passed :code:`weekday` argument.

    Parameters
    ----------
    weekday : {:code:`"MON"`, :code:`"TUE"`, :code:`"WED"`, :code:`"THU"`, :code:`"FRI"`, :code:`"SAT"`, :code:`"SUN"`} or int
        the target weekday
    asof : datetime.date, optional
        the date from which to determine the last date (default is :code:`today`)

    Returns
    -------
    :code:`datetime.date`
        The most recent weekday strictly before the asof date

    Raises
    ------
    ValueError
        if the weekday is not a recognised name, or an integer between :code:`0` and :code:`6`

    Examples
    --------
    >>> last("MON", asof=datetime.date(2020, 1, 15))
    datetime.date(2020, 1, 13)

    >>> last("SUN", asof=datetime.date(2020, 1, 15))
    datetime.date(2020, 1, 12)

    >>> last("WED", asof=datetime.date(2020, 1, 15))
    datetime.date(2020, 1, 8)

    See Also
    --------
    :func:`~doubledate.next`
        next given weekday
    :func:`~doubledate.offset`
        offset a date
    :func:`~doubledate.sow`
        start of the week
    :func:`~doubledate.eow`
        end of the week
    """
    if asof is None:
        asof = today()

    weekday = _weekday_number(weekday)

    if weekday == asof.weekday():
        return asof - datetime.timedelta(days=7)

    return sow(asof, weekday=weekday)


def som(date: D, offset: int = 0) -> D:
    """
    Returns the start of the month for the given :code:`date`, then optionally offsets
    it by :code:`offset` months.

    Parameters
    ----------
    date : datetime.date
        The date for which to compute the start of the month
    offset : int, optional
        The number of months from which to offset the start of
        the month

    Returns
    -------
    :code:`datetime.date`
        The start of the month

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15)
    >>> som(today)
    datetime.date(2020, 1, 1) #start of the current month

    >>> som(today, 1)
    datetime.date(2020, 2, 1) #first of February

    >>> som(today, -1)
    datetime.date(2019, 12, 1) #start of the previous month

    See Also
    --------
    :func:`~doubledate.eom`
        end of the month
    :func:`~doubledate.floor`
        start of any period
    :meth:`Calendar.som <doubledate.Calendar.som>`
        first open day of the month
    """
    return date.replace(
        year=(date.year + (date.month + offset - 1) // 12),
        month=((date.month - 1 + 12 * date.year + offset) % 12 + 1),
        day=1,
    )


def eom(date: D, offset: int = 0) -> D:
    """
    Returns the last date of month for the given date, then optionally offsets it by
    :code:`offset` months.

    Parameters
    ----------
    date : datetime.date
        The date for which to compute the end of the month
    offset : int, optional
        The number of months from which to offset the end of
        the month

    Returns
    -------
    :code:`datetime.date`
        The end of the month

    Notes
    -----
    This function emulates Excel's EOMONTH function

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15)
    >>> eom(today)
    datetime.date(2020, 1, 31)

    >>> eom(today, 1)
    datetime.date(2020, 2, 29) #2020 is a leap year

    >>> eom(today, -1)
    datetime.date(2019, 12, 31) #end of previous month

    See Also
    --------
    :func:`~doubledate.som`
        start of the month
    :func:`~doubledate.ceil`
        end of any period
    :meth:`Calendar.eom <doubledate.Calendar.eom>`
        last open day of the month
    """
    if offset == 0:
        return date.replace(
            day=calendar.monthrange(year=date.year, month=date.month)[1]
        )
    return eom(som(date, offset))


def soq(date: D, offset: int = 0) -> D:
    """
    Returns the first date of the quarter, i.e. one of 1 January, 1 April, 1 July or 1
    October, then optionally offsets it by :code:`offset` quarters.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the start of the quarter
    offset : int, optional
        an offset from the start of the quarter of the date

    Returns
    -------
    datetime.date
        The start of the quarter

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15)
    >>> soq(today)
    datetime.date(2020, 1, 1)

    >>> soq(today, 1)
    datetime.date(2020, 4, 1)

    See Also
    --------
    :func:`~doubledate.eoq`
        end of the quarter
    :func:`~doubledate.floor`
        start of any period
    :meth:`Calendar.soq <doubledate.Calendar.soq>`
        first open day of the quarter
    """
    return (eoq(date, offset) - datetime.timedelta(2 * 31 + 1)).replace(day=1)


def eoq(date: D, offset: int = 0) -> D:
    """
    Returns the end of the quarter, i.e. one of 31 March, 30 June, 30 September or 31
    December, then optionally offsets it by :code:`offset` quarters.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the end of the quarter
    offset : int, optional
        an offset from the end of the quarter of the date

    Returns
    -------
    datetime.date
        The end of the quarter

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15)
    >>> eoq(today)
    datetime.date(2020, 3, 31)

    >>> eoq(today, 1)
    datetime.date(2020, 6, 30)

    See Also
    --------
    :func:`~doubledate.soq`
        start of the quarter
    :func:`~doubledate.ceil`
        end of any period
    :meth:`Calendar.eoq <doubledate.Calendar.eoq>`
        last open day of the quarter
    """
    return eom(
        date.replace(
            year=((date.month - 1) + date.year * 12 + 3 * offset) // 12,
            month=3 * (((date.month - 1) // 3 + offset) % 4 + 1),
            day=1,
        )
    )


def eot(date: D, offset: int = 0) -> D:
    """
    Returns the end of the calendar trimester, i.e. one of 30 April, 31 August or 31
    December, then optionally offsets it by :code:`offset` trimesters.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the end of the trimester
    offset : int, optional
        an offset from the end of the trimester of the date

    Returns
    -------
    datetime.date
        The end of the trimester

    Examples
    --------
    >>> today = datetime.date(2020, 1, 15)
    >>> eot(today)
    datetime.date(2020, 4, 30)

    >>> eot(today, 1)
    datetime.date(2020, 8, 31)

    See Also
    --------
    :func:`~doubledate.sot`
        start of the trimester
    :func:`~doubledate.ceil`
        end of any period
    :meth:`Calendar.eot <doubledate.Calendar.eot>`
        last open day of the trimester
    """
    return eom(
        date.replace(
            year=((date.month - 1) + date.year * 12 + 4 * offset) // 12,
            month=4 * (((date.month - 1) // 4 + offset) % 3 + 1),
            day=1,
        )
    )


def sot(date: D, offset: int = 0) -> D:
    """
    Returns the first date of the calendar trimester, i.e. one of 1 January, 1 May or 1
    September, then optionally offsets it by :code:`offset` trimesters.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the start of the trimester
    offset : int, optional
        an offset from the start of the trimester of the date

    Returns
    -------
    datetime.date
        The start of the trimester

    Examples
    --------
    >>> sot(datetime.date(2020, 5, 15))
    datetime.date(2020, 5, 1)

    >>> sot(datetime.date(2020, 5, 15), 1)
    datetime.date(2020, 9, 1)

    See Also
    --------
    :func:`~doubledate.eot`
        end of the trimester
    :func:`~doubledate.floor`
        start of any period
    :meth:`Calendar.sot <doubledate.Calendar.sot>`
        first open day of the trimester
    """
    return (eot(date, offset) - datetime.timedelta(3 * 31 + 1)).replace(day=1)


def eos(date: D, offset: int = 0) -> D:
    """
    Returns the end of the calendar semester, i.e. one of 30 June or 31 December, then
    optionally offsets it by :code:`offset` semesters.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the end of the semester
    offset : int, optional
        an offset from the end of the semester of the date

    Returns
    -------
    datetime.date
        The end of the semester

    Examples
    --------
    >>> eos(datetime.date(2020, 5, 15))
    datetime.date(2020, 6, 30)

    >>> eos(datetime.date(2020, 5, 15), 1)
    datetime.date(2020, 12, 31)

    See Also
    --------
    :func:`~doubledate.sos`
        start of the semester
    :func:`~doubledate.ceil`
        end of any period
    :meth:`Calendar.eos <doubledate.Calendar.eos>`
        last open day of the semester
    """
    return eom(
        date.replace(
            year=((date.month - 1) + date.year * 12 + 6 * offset) // 12,
            month=6 * (((date.month - 1) // 6 + offset) % 2 + 1),
            day=1,
        )
    )


def sos(date: D, offset: int = 0) -> D:
    """
    Returns the first date of the calendar semester, i.e. one of 1 January or 1 July,
    then optionally offsets it by :code:`offset` semesters.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the start of the semester
    offset : int, optional
        an offset from the start of the semester of the date

    Returns
    -------
    datetime.date
        The start of the semester

    Examples
    --------
    >>> sos(datetime.date(2020, 5, 15))
    datetime.date(2020, 1, 1)

    >>> sos(datetime.date(2020, 5, 15), 1)
    datetime.date(2020, 7, 1)

    See Also
    --------
    :func:`~doubledate.eos`
        end of the semester
    :func:`~doubledate.floor`
        start of any period
    :meth:`Calendar.sos <doubledate.Calendar.sos>`
        first open day of the semester
    """
    return (eos(date, offset) - datetime.timedelta(5 * 31 + 1)).replace(day=1)


def soy(date: D, offset: int = 0) -> D:
    """
    Returns the start of the year, i.e. the 1st January of the date's year, then
    optionally offset by :code:`offset` years.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the start of the year
    offset : int, optional
        an offset from the start of the year of the date

    Returns
    -------
    datetime.date
        The start of the year

    Examples
    --------
    >>> soy(datetime.date(2020, 5, 15))
    datetime.date(2020, 1, 1)

    >>> soy(datetime.date(2020, 5, 15), 1)
    datetime.date(2021, 1, 1)

    See Also
    --------
    :func:`~doubledate.eoy`
        end of the year
    :func:`~doubledate.floor`
        start of any period
    :meth:`Calendar.soy <doubledate.Calendar.soy>`
        first open day of the year
    """
    return type(date)(date.year + offset, 1, 1)


def eoy(date: D, offset: int = 0) -> D:
    """
    Returns the end of the year, i.e. the 31 December of the date's year, then
    optionally offset by :code:`offset` years.

    Parameters
    ----------
    date : datetime.date
        the date from which to compute the end of the year
    offset : int, optional
        an offset from the end of the year of the date

    Returns
    -------
    datetime.date
        The end of the year

    Examples
    --------
    >>> eoy(datetime.date(2020, 5, 15))
    datetime.date(2020, 12, 31)

    >>> eoy(datetime.date(2020, 5, 15), 1)
    datetime.date(2021, 12, 31)

    See Also
    --------
    :func:`~doubledate.soy`
        start of the year
    :func:`~doubledate.ceil`
        end of any period
    :meth:`Calendar.eoy <doubledate.Calendar.eoy>`
        last open day of the year
    """
    return type(date)(date.year + offset, 12, 31)


def floor(date: D, frequency: str) -> D:
    """
    Returns the first date of the frequency (e.g. quarter) for the date passed as first
    argument.

    Parameters
    ----------
    date : datetime-like
        the date
    frequency : {:code:`"Y"`, :code:`"H"`, :code:`"T"`, :code:`"Q"`, :code:`"M"`, :code:`"W"`, :code:`"W-MON"`, :code:`"W-TUE"`, :code:`"W-WED"`, :code:`"W-THU"`, :code:`"W-FRI"`, :code:`"W-SAT"`, :code:`"W-SUN"`}
        one of :code:`Y`, :code:`H`, :code:`T`, :code:`Q`, :code:`M`, :code:`W` or :code:`W-MON` to :code:`W-SUN` for, respectively, year, semester,
        trimester, quarter, month, week (or specific weekday)

    Raises
    ------
    ValueError
        if the frequency, or the weekday of a weekly frequency, is not recognised

    Examples
    --------
    >>> floor(datetime.date(2020, 4, 10), "Y")
    datetime.date(2020, 1, 1) #start of year

    >>> floor(datetime.date(2020, 7, 4), "Q")
    datetime.date(2020, 7, 1) #start of quarter

    See Also
    --------
    :func:`~doubledate.ceil`
        end of any period
    :func:`~doubledate.sow`
        start of the week
    :func:`~doubledate.som`
        start of the month
    :func:`~doubledate.soq`
        start of the quarter
    :func:`~doubledate.sot`
        start of the trimester
    :func:`~doubledate.sos`
        start of the semester
    :func:`~doubledate.soy`
        start of the year
    """
    if frequency == "Y":
        return soy(date)
    if frequency == "H":
        return sos(date)
    if frequency == "T":
        return sot(date)
    if frequency == "Q":
        return soq(date)
    if frequency == "M":
        return som(date)
    if frequency[0] == "W":
        if len(frequency) > 1:
            return sow(date, weekday=frequency[-3:])
        return sow(date)
    raise ValueError(f"Unrecognized frequency {frequency}")


def ceil(date: D, frequency: str) -> D:
    """
    Returns the end of the frequency (e.g. quarter) for the date passed as first
    argument.

    Parameters
    ----------
    date : datetime-like
        the date to offset
    frequency : {:code:`"Y"`, :code:`"H"`, :code:`"T"`, :code:`"Q"`, :code:`"M"`, :code:`"W"`, :code:`"W-MON"`, :code:`"W-TUE"`, :code:`"W-WED"`, :code:`"W-THU"`, :code:`"W-FRI"`, :code:`"W-SAT"`, :code:`"W-SUN"`}
        one of :code:`Y`, :code:`H`, :code:`T`, :code:`Q`, :code:`M`, :code:`W` or :code:`W-MON` to :code:`W-SUN` for, respectively, year, semester,
        trimester, quarter, month, week (or specific weekday)

    Raises
    ------
    ValueError
        if the frequency, or the weekday of a weekly frequency, is not recognised

    Examples
    --------
    >>> ceil(datetime.date(2020, 4, 10), "Y")
    datetime.date(2020, 12, 31) #end of year

    >>> ceil(datetime.date(2020, 7, 4), "Q")
    datetime.date(2020, 9, 30) #end of quarter

    See Also
    --------
    :func:`~doubledate.floor`
        start of any period
    :func:`~doubledate.eow`
        end of the week
    :func:`~doubledate.eom`
        end of the month
    :func:`~doubledate.eoq`
        end of the quarter
    :func:`~doubledate.eot`
        end of the trimester
    :func:`~doubledate.eos`
        end of the semester
    :func:`~doubledate.eoy`
        end of the year
    """
    if frequency == "Y":
        return eoy(date)
    if frequency == "H":
        return eos(date)
    if frequency == "T":
        return eot(date)
    if frequency == "Q":
        return eoq(date)
    if frequency == "M":
        return eom(date)
    if frequency[0] == "W":
        if len(frequency) > 1:
            return eow(date, weekday=frequency[-3:])
        return eow(date)
    raise ValueError(f"Unrecognized frequency {frequency}")


def isleap(year: int | datetime.date) -> bool:
    """
    Returns whether the given year (or date's year) is a leap-year.

    Parameters
    ----------
    year : int, datetime.date
        the year, or the date for whose year to determine
        whether it is a leap year or not

    Examples
    --------
    >>> isleap(2020)
    True #2020 is a leap year

    >>> isleap(datetime.date(2020, 4, 10))
    True #also accepts a datetime
    """
    if isinstance(year, datetime.date):
        return isleap(year.year)
    return calendar.isleap(year)


@overload
def parse(
    date: D, dayfirst: bool = ..., yearfirst: bool = ..., fuzzy: bool = ...
) -> D: ...


@overload
def parse(
    date: str, dayfirst: bool = ..., yearfirst: bool = ..., fuzzy: bool = ...
) -> datetime.date: ...


def parse(
    date: str | datetime.date,
    dayfirst: bool = True,
    yearfirst: bool = True,
    fuzzy: bool = False,
) -> datetime.date:
    """
    Parses a string into a datetime.date object.

    Dates (and datetimes) are returned unchanged.

    Strings containing a date written year first (e.g. :code:`"2020-03-04"`,
    :code:`"2020/03/04"` or :code:`"20200304"`) are read as year, month, day, as in ISO 8601,
    whatever the value of :code:`dayfirst`.

    Parameters
    ----------
    date : str, datetime.date
        the value to parse
    dayfirst, yearfirst, fuzzy : bool, optional
        passed through to :code:`dateutil.parser.parse`. :code:`fuzzy` defaults to :code:`False`;
        :code:`dayfirst` (default :code:`True`)
        is ignored for dates written year first

    Returns
    -------
    datetime.date

    Raises
    ------
    ValueError
        if the string cannot be read as a date

    See Also
    --------
    :meth:`diem.parse <doubledate.diem.parse>`
        parse a value into a diem
    """
    if isinstance(date, datetime.date):
        return date
    if _YEAR_FIRST.search(date):
        dayfirst = False
    return dateutil.parser.parse(
        date, dayfirst=dayfirst, yearfirst=yearfirst, fuzzy=fuzzy
    ).date()


def offset(
    date: D,
    days: int | None = None,
    weekdays: int | None = None,
    weeks: int | None = None,
    months: int | None = None,
    years: int | None = None,
    to: str | None = None,
    handle: int | Callable[[D, int], int] = 0,
) -> D:
    """
    Returns the date offset either by a number of frequencies or else to the nearest
    frequency. Only one of the :code:`days`, :code:`weekdays`, :code:`weeks`,
    :code:`months`, :code:`years` or :code:`to` must be provided.

    Parameters
    ----------
    date : datetime-like
        the reference date to offset
    days : int, optional
        to offset the reference date by *n* calendar days
    weekdays : int, optional
        to offset the reference date by *n* weekdays
    weeks : int, optional
        to offset the reference date by *n* weeks
    months : int, optional
        to offset the reference date by *n* months. See notes below
        on handling out-of-range dates (e.g. 31 Jan + 1m)
    years : int, optional
        to offset the reference date by *n* years. See notes below
        if the reference date is 29 February
    to : {:code:`"MON"`, :code:`"TUE"`, :code:`"WED"`, :code:`"THU"`, :code:`"FRI"`, :code:`"SAT"`, :code:`"SUN"`, :code:`"EOM"`, :code:`"EOQ"`, :code:`"EOS"`, :code:`"EOY"`}, optional
        the next given weekday (the date itself if it already falls on it), or the
        end of the month, quarter, semester or year
    handle : int, function, optional
        optional callback function (or integer) to customize the way out-of-range
        dates are handled (e.g. 31 Jan + 1m). See note below

    Raises
    ------
    ValueError
        on invalid arguments

    Notes
    -----
    When adding months or years, there may be ambiguity as to what the function should
    return when the "intended" target date is out-of-range. For example, 31 January + 1m
    should - in a perfect world - yield 31 February... which is out-of-range.

    By default, the function will handle these out-of-range cases by returning the last
    calendar date in the target month (e.g. 28 February, or 29 February if the year is a
    leap year).
    ::

        >>> offset(datetime.date(2020, 1, 31), months=1)
        datetime.date(2020, 2, 29)

    You can customize this behavior using the :code:`handle` argument, which can take
    either an integer or a callback function:

    - if given an integer (e.g. 1), the function adds that number of days to the end
      of target month (e.g. 28 February + 1 day is 1 March)

    ::

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=0)
        datetime.date(2020, 2, 29)

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=1)
        datetime.date(2020, 3, 1)

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=2)
        datetime.date(2020, 3, 2)

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=-1)
        datetime.date(2020, 2, 28)

        >>> offset(datetime.date(2020, 2, 29), years=1, handle=1)
        datetime.date(2021, 3, 1)


    - if given a callback function (e.g. lambda function), the function must accept the
      end of the month (e.g. 28 February) and the number of gap days between the "intended"
      target date (e.g. 31 February) and the most recent feasible date (29 February)
      and return an integer (e.g. 1). The result of the callback function is then added to
      end of the month.

    ::

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=lambda eom, gap: 0)
        datetime.date(2020, 2, 29)

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=lambda eom, gap: 1)
        datetime.date(2020, 3, 1)

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=lambda eom, gap: 2)
        datetime.date(2020, 3, 2)

        >>> offset(datetime.date(2020, 1, 31), months=1, handle=lambda eom, gap: gap)
        datetime.date(2020, 3, 2) #gap is 2 as 2020 is a leap year

        >>> offset(datetime.date(2021, 1, 31), months=1, handle=lambda eom, gap: gap)
        datetime.date(2021, 3, 3) #gap is 3 as 2021 is not a leap year

        >>> offset(datetime.date(2020, 8, 31), months=1, handle=lambda eom, gap: gap)
        datetime.date(2020, 10, 1) #gap is 1

    Examples
    --------
    >>> today = datetime.date(2020, 1, 10)
    >>> today
    datetime.date(2020, 1, 10) #Friday

    >>> offset(today, days=1)
    datetime.date(2020, 1, 11) #Saturday

    >>> offset(today, weekdays=1)
    datetime.date(2020, 1, 13) #Monday

    >>> offset(today, weekdays=-1)
    datetime.date(2020, 1, 9) #Thursday

    >>> offset(today, weeks=1)
    datetime.date(2020, 1, 17) #Friday next week

    >>> offset(today, weekdays=5)
    datetime.date(2020, 1, 17) #also Friday next week

    >>> offset(today, months=1)
    datetime.date(2020, 2, 10)

    >>> jan31 = datetime.date(2020, 1, 31)
    >>> offset(jan31, months=1)
    datetime.date(2020, 2, 29) #defaults to end of month

    >>> offset(jan31, months=1, handle=1)
    datetime.date(2020, 3, 1)

    >>> offset(jan31, months=1, handle=lambda eom, days: 1)
    datetime.date(2020, 3, 1) #handle returns 1

    >>> offset(jan31, months=1, handle=lambda eom, days: days)
    datetime.date(2020, 3, 2) #handle returns the size of the gap

    See Also
    --------
    :func:`~doubledate.next`
        next given weekday
    :func:`~doubledate.last`
        previous given weekday
    :meth:`Calendar.offset <doubledate.Calendar.offset>`
        offset by a number of open days
    """
    if sum(arg is not None for arg in [days, weekdays, weeks, months, years, to]) != 1:
        raise ValueError(
            "you must pass exactly one of days, weekdays, weeks, months, years or to"
        )
    if days is not None:
        return date + datetime.timedelta(days=days)
    if weekdays is not None:
        if date.weekday() > 4:
            raise ValueError("cannot offset non weekday date by weekdays")
        weeks, days = weekdays // 5, weekdays % 5
        return date + datetime.timedelta(
            7 * weeks + days + (2 if date.weekday() + days >= 5 else 0)
        )
    if weeks is not None:
        return date + datetime.timedelta(7 * weeks)
    if months is not None:
        try:
            return som(date, months).replace(day=date.day)
        except ValueError:
            # the target day does not exist in the target month (e.g. 31 Jan + 1m)
            if not callable(handle):
                return eom(date, months) + datetime.timedelta(handle)
            monthend = eom(date, months)
            return monthend + datetime.timedelta(
                handle(monthend, (date.day - monthend.day))
            )
    if years is not None:
        try:
            return date.replace(year=date.year + years)
        except ValueError:
            # 29 February + 1 year...  adjust with the handle
            if not callable(handle):
                return date.replace(
                    year=date.year + years, day=date.day - 1
                ) + datetime.timedelta(handle)
            monthend = date.replace(year=date.year + years, day=date.day - 1)
            return monthend + datetime.timedelta(
                handle(monthend, (date.day - monthend.day))
            )
    if to is not None:
        if to in constants.WEEKDAYS:
            if date.weekday() == constants.WEEKDAYS[to]:
                return date
            if date.weekday() > constants.WEEKDAYS[to]:
                return date + datetime.timedelta(
                    7 - (date.weekday() - constants.WEEKDAYS[to])
                )
            return date + datetime.timedelta(constants.WEEKDAYS[to] - date.weekday())
        if to == "EOM":
            return eom(date, 0)
        if to == "EOQ":
            return eoq(date, 0)
        if to == "EOS":
            return eos(date, 0)
        if to == "EOY":
            return eoy(date, 0)
        raise ValueError(
            f"to should be one of MON,...,SUN or one of EOM,EOQ,EOS,EOY; received {to}"
        )
    raise ValueError(  # pragma: no cover (unreachable)
        "you must pass exactly one of days, weekdays, weeks, months, years or to"
    )


def _calendar_day(date: datetime.date) -> datetime.date:
    """
    Returns the date without its time of day, to compare against period bounds.
    """
    return date.date() if isinstance(date, datetime.datetime) else date


def _period_end(date: datetime.date, frequency: str) -> datetime.date:
    """
    Returns the last day of the period containing the date, as counted by dayof.

    Unlike ceil, :code:`"W-THU"` means a week *starting* on Thursday.
    """
    if frequency.startswith("W-"):
        return _calendar_day(floor(date, frequency)) + datetime.timedelta(days=6)
    return _calendar_day(ceil(date, frequency))


class datemap(Generic[V]):
    """
    Read-only sorted dictionary mapping dates to values.

    Unlike a :code:`dict`, iterating over a :code:`datemap` yields its values (in date
    order), not its keys.

    Examples
    --------
    .. code-block::

        >>> import doubledate as dtwo
        >>> import datetime

        >>> holidays = [
        ...     datetime.date(2022, 1, 17),
        ...     datetime.date(2022, 5, 30),
        ...     datetime.date(2022, 6, 4),
        ...     datetime.date(2022, 9, 5),
        ...     datetime.date(2022, 11, 11),
        ...     datetime.date(2022, 12, 24),
        ...     datetime.date(2022, 12, 26)
        ... ]

        >>> mapping = dtwo.datemap({d: i for i, d in enumerate(holidays)})
        >>> mapping[datetime.date(2022, 6, 4)]
        2

    See Also
    --------
    :func:`~doubledate.dayof`
        position of a date within its period
    :func:`~doubledate.daysfrom`
        days since the start of the period
    :func:`~doubledate.daysto`
        days to the end of the period
    """

    def __init__(self, mapping: Mapping[datetime.date, V]) -> None:
        self._mapping = {date: mapping[date] for date in sorted(mapping)}

    def __len__(self) -> int:
        return len(self._mapping)

    def __contains__(self, value: object) -> bool:
        return value in self._mapping

    def __iter__(self) -> Iterator[V]:
        return iter(self._mapping.values())

    @overload
    def __getitem__(self, value: datetime.date) -> V: ...

    @overload
    def __getitem__(self, value: Iterable[datetime.date]) -> list[V]: ...

    def __getitem__(
        self, value: datetime.date | Iterable[datetime.date]
    ) -> V | list[V]:
        if isinstance(value, datetime.date):
            try:
                return self._mapping[value]
            except KeyError:
                raise KeyError(f"{value} not in datemap") from None
        return [self[v] for v in value]


@overload
def dayof(
    frequency: str,
    dates: datetime.date,
    *,
    calendar: Iterable[datetime.date] | None = ...,
    base: int = ...,
) -> int: ...


@overload
def dayof(
    frequency: str,
    dates: Iterable[datetime.date],
    *,
    calendar: Iterable[datetime.date] | None = ...,
    base: int = ...,
) -> list[int]: ...


@overload
def dayof(
    frequency: str,
    dates: None = ...,
    *,
    calendar: Iterable[datetime.date],
    base: int = ...,
) -> datemap[int]: ...


def dayof(
    frequency: str,
    dates: None | datetime.date | Iterable[datetime.date] = None,
    *,
    calendar: Iterable[datetime.date] | None = None,
    base: int = 1,
) -> int | list[int] | datemap[int]:
    """
    Returns the position of each date within a given frequency (e.g. 3 for the third
    day of the month).

    Parameters
    ----------
    frequency : {:code:`"Y"`, :code:`"H"`, :code:`"T"`, :code:`"Q"`, :code:`"M"`, :code:`"W"`, :code:`"W-MON"`, :code:`"W-TUE"`, :code:`"W-WED"`, :code:`"W-THU"`, :code:`"W-FRI"`, :code:`"W-SAT"`, :code:`"W-SUN"`}
        one of :code:`Y`, :code:`H`, :code:`T`, :code:`Q`, :code:`M`, :code:`W`, :code:`W-MON`, :code:`W-TUE`, :code:`W-WED`, :code:`W-THU`, :code:`W-FRI`, :code:`W-SAT`, :code:`W-SUN`
    dates : datetime, iterable, optional
        either a date or an iterable of dates
    calendar : iterable, optional
        custom calendar to use
    base : {:code:`0`, :code:`1`}, optional
        whether the first date of the frequency should have value :code:`0` or :code:`1`

    Returns
    -------
    int, list or datemap
        see notes below

    Raises
    ------
    ValueError
        if the frequency is not recognised, or neither dates nor a calendar is given
    KeyError
        if a date is not in the custom calendar

    Examples
    --------
    ::

        >>> dayof("M", datetime.date(2020,2,29))
        29
        >>> dayof("Q", datetime.date(2020,2,29))
        60
        >>> dayof("W-THU", datetime.date(2020,2,29)) #Saturday
        3

        >>> dates = [datetime.date(2020,1,1) + datetime.timedelta(i) for i in range(90) if i % 12 != 0]
        >>> for date, position in zip(dates, dayof("M", calendar=dates)):
        ...     print(date, position)
        2020-01-02 1
        2020-01-03 2
        ...
        2020-02-29 27
        2020-03-02 1
        ...
        2020-03-30 27

        >>> dayof("Q", calendar=dates)[datetime.date(2020,3,30)]
        82

    Notes
    -----
    .. warning::
        If given a calendar and no dates, the function returns a date-map, mapping each date
        of the custom calendar to its position within the frequency.

        If given a set of dates and no calendar, the function returns the number of days
        from the generic start of the frequency.

        If given a set of dates and a custom calendar, the function returns the number of days
        since the start of the frequency using the custom calendar as the reference.

    See Also
    --------
    :func:`~doubledate.daysfrom`
        days since the start of the period
    :func:`~doubledate.daysto`
        days to the end of the period
    :func:`~doubledate.weekdayof`
        occurrence of the weekday within the period
    :meth:`Calendar.dayof <doubledate.Calendar.dayof>`
        position of each date within its period
    :class:`~doubledate.datemap`
        mapping of dates to values
    """

    FREQUENCIES = [
        "Y",
        "H",
        "T",
        "Q",
        "M",
        "W",
        "W-MON",
        "W-TUE",
        "W-WED",
        "W-THU",
        "W-FRI",
        "W-SAT",
        "W-SUN",
    ]

    if frequency not in FREQUENCIES:
        raise ValueError(
            f"expected frequency to be one of {','.join(FREQUENCIES)}, "
            f"received {frequency}"
        )

    mapping: dict[datetime.date, int] = {}
    start: datetime.date  # set together with end
    end: datetime.date | None = None  # end of the current period, if any
    counter: int

    if calendar is None:
        if dates is None:
            raise ValueError("expected either dates or a calendar")
        if isinstance(dates, (datetime.date, datetime.datetime)):
            return (dates - floor(dates, frequency)).days + base
        for date in sorted(dates):
            if end is None or _calendar_day(date) > end:
                start, end = floor(date, frequency), _period_end(date, frequency)
            mapping[date] = (_calendar_day(date) - _calendar_day(start)).days + base
        return datemap(mapping)[dates]

    for date in sorted(calendar):
        if end is None or _calendar_day(date) > end:
            end, counter = _period_end(date, frequency), base
        else:
            counter += 1
        mapping[date] = counter

    if dates is not None:
        return datemap(mapping)[dates]

    return datemap(mapping)


@overload
def daysfrom(
    frequency: str,
    dates: datetime.date,
    *,
    calendar: Iterable[datetime.date] | None = ...,
) -> int: ...


@overload
def daysfrom(
    frequency: str,
    dates: Iterable[datetime.date],
    *,
    calendar: Iterable[datetime.date] | None = ...,
) -> list[int]: ...


@overload
def daysfrom(
    frequency: str,
    dates: None = ...,
    *,
    calendar: Iterable[datetime.date],
) -> datemap[int]: ...


def daysfrom(
    frequency: str,
    dates: None | datetime.date | Iterable[datetime.date] = None,
    *,
    calendar: Iterable[datetime.date] | None = None,
) -> int | list[int] | datemap[int]:
    """
    Returns the number of days since the start of a given frequency.

    Parameters
    ----------
    frequency : {:code:`"YS"`, :code:`"HS"`, :code:`"TS"`, :code:`"QS"`, :code:`"MS"`, :code:`"WS"`}
        one of :code:`YS`, :code:`HS`, :code:`TS`, :code:`QS`, :code:`MS`, :code:`WS`
    dates : datetime, iterable, optional
        either a date or an iterable of dates
    calendar : iterable, optional
        iterable of dates to use as custom calendar

    Raises
    ------
    ValueError
        if the frequency is not recognised, or neither dates nor a calendar is given
    KeyError
        if a date is not in the custom calendar

    Notes
    -----
    .. warning::
        If given a calendar and no dates, the function returns a date-map, mapping each date
        of the custom calendar to its position within the frequency.

        If given a set of dates and no calendar, the function returns the number of days
        from the generic start of the frequency.

        If given a set of dates and a custom calendar, the function returns the number of days
        since the start of the frequency using the custom calendar as the reference.

    Examples
    --------
    ::

        >>> daysfrom("MS", datetime.date(2020,2,29))
        28
        >>> daysfrom("QS", datetime.date(2020,2,29))
        59

        >>> dates = [datetime.date(2020,1,1) + datetime.timedelta(i) for i in range(90) if i % 12 != 0]
        >>> for date, position in zip(dates, daysfrom("MS", calendar=dates)):
        ...     print(date, position)
        2020-01-02 0
        2020-01-03 1
        ...
        2020-02-29 26
        2020-03-02 0
        ...
        2020-03-30 26

    See Also
    --------
    :func:`~doubledate.dayof`
        position of a date within its period
    :func:`~doubledate.daysto`
        days to the end of the period
    :func:`~doubledate.weekdayof`
        occurrence of the weekday within the period
    :meth:`Calendar.daysfrom <doubledate.Calendar.daysfrom>`
        open days since the start of the period
    :class:`~doubledate.datemap`
        mapping of dates to values
    """
    FREQUENCIES = {"YS": "Y", "HS": "H", "TS": "T", "QS": "Q", "MS": "M", "WS": "W"}

    if frequency not in FREQUENCIES:
        raise ValueError(
            f"expected frequency to be one of {','.join(FREQUENCIES)}, "
            f"received {frequency}"
        )
    return dayof(FREQUENCIES[frequency], cast(Any, dates), calendar=calendar, base=0)


@overload
def daysto(
    frequency: str,
    dates: datetime.date,
    *,
    calendar: Iterable[datetime.date] | None = ...,
) -> int: ...


@overload
def daysto(
    frequency: str,
    dates: Iterable[datetime.date],
    *,
    calendar: Iterable[datetime.date] | None = ...,
) -> list[int]: ...


@overload
def daysto(
    frequency: str,
    dates: None = ...,
    *,
    calendar: Iterable[datetime.date],
) -> datemap[int]: ...


def daysto(
    frequency: str,
    dates: None | datetime.date | Iterable[datetime.date] = None,
    *,
    calendar: Iterable[datetime.date] | None = None,
) -> int | list[int] | datemap[int]:
    """
    Returns the number of days to the end of a given frequency.

    Parameters
    ----------
    frequency : {:code:`"YE"`, :code:`"HE"`, :code:`"TE"`, :code:`"QE"`, :code:`"ME"`, :code:`"WE"`}
        one of :code:`YE`, :code:`HE`, :code:`TE`, :code:`QE`, :code:`ME`, :code:`WE`
    dates : datetime, iterable, optional
        either a date or an iterable of dates
    calendar : iterable, optional
        custom calendar to use

    Raises
    ------
    ValueError
        if the frequency is not recognised, or neither dates nor a calendar is given
    KeyError
        if a date is not in the custom calendar

    Examples
    --------
    ::

        >>> daysto("ME",datetime.date(2020,2,29))
        0
        >>> daysto("QE",datetime.date(2020,2,29))
        31

        >>> dates = [datetime.date(2020,1,1) + datetime.timedelta(i) for i in range(90) if i % 12 != 0]
        >>> for date, position in zip(dates, daysto("ME", calendar=dates)):
        ...     print(date, position)
        2020-01-02 27
        2020-01-03 26
        ...
        2020-02-29 0
        2020-03-02 26
        ...
        2020-03-30 0

    Notes
    -----
    .. warning::
        If given a date (rather than a list of dates), the function returns the number of days to the
        end of the calendar frequency.

    See Also
    --------
    :func:`~doubledate.dayof`
        position of a date within its period
    :func:`~doubledate.daysfrom`
        days since the start of the period
    :func:`~doubledate.weekdayof`
        occurrence of the weekday within the period
    :meth:`Calendar.daysto <doubledate.Calendar.daysto>`
        open days to the end of the period
    :class:`~doubledate.datemap`
        mapping of dates to values
    """

    FREQUENCIES = {"YE": "Y", "HE": "H", "TE": "T", "QE": "Q", "ME": "M", "WE": "W"}

    if frequency not in FREQUENCIES:
        raise ValueError(
            f"expected frequency to be one of {','.join(FREQUENCIES)}, "
            f"received {frequency}"
        )

    mapping: dict[datetime.date, int] = {}
    start: datetime.date | None = None  # start of the current period, if any
    end: datetime.date  # set together with start
    counter: int

    if calendar is None:
        if dates is None:
            raise ValueError("expected either dates or a calendar")
        if isinstance(dates, (datetime.date, datetime.datetime)):
            return (ceil(dates, FREQUENCIES[frequency]) - dates).days
        for date in sorted(dates, reverse=True):
            if start is None or _calendar_day(date) < _calendar_day(start):
                start, end = (
                    floor(date, FREQUENCIES[frequency]),
                    ceil(date, FREQUENCIES[frequency]),
                )
            mapping[date] = (_calendar_day(end) - _calendar_day(date)).days
        return datemap(mapping)[dates]

    for date in sorted(calendar, reverse=True):
        if start is None or _calendar_day(date) < _calendar_day(start):
            start, counter = floor(date, FREQUENCIES[frequency]), 0
        else:
            counter += 1
        mapping[date] = counter

    if dates is not None:
        return datemap(mapping)[dates]

    return datemap(mapping)


def weekdayof(frequency: str, date: datetime.date, *, base: int = 1) -> int:
    """
    Returns the occurrence of the date's weekday within the frequency (e.g. 3 for
    the third Monday of the month).

    Parameters
    ----------
    frequency : {:code:`"Y"`, :code:`"H"`, :code:`"T"`, :code:`"Q"`, :code:`"M"`}
        one of :code:`Y`, :code:`H`, :code:`T`, :code:`Q`, :code:`M`
    date : datetime-like
        the date
    base : {:code:`1`, :code:`0`}, optional
        whether to consider the first date as 0 or 1

    Raises
    ------
    ValueError
        if the frequency is not recognised

    Examples
    --------
    >>> weekdayof("Y", datetime.date(2020,1,27))
    4 #4th Monday of the year

    >>> weekdayof("Y", datetime.date(2020,6,17))
    25 #25th Wednesday of the year

    >>> weekdayof("M", datetime.date(2020,3,31))
    5 #5th Tuesday of March

    See Also
    --------
    :func:`~doubledate.dayof`
        position of a date within its period
    :func:`~doubledate.daysfrom`
        days since the start of the period
    :func:`~doubledate.daysto`
        days to the end of the period
    """
    if frequency not in ["Y", "H", "T", "Q", "M"]:
        raise ValueError(
            f"expected frequency to be one of 'YHTQM', received {frequency}"
        )

    freqstart = floor(date, frequency)

    return (
        int(
            (
                sow(date, weekday=freqstart.weekday())
                - eow(freqstart, weekday=freqstart.weekday())
            ).days
            / 7
        )
        + base
    )
