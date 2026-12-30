Working with calendars
======================

A :code:`Calendar` is an immutable, sorted set of dates, typically the open days of a
market or a team. The usual workflow is to build one, group it by period, then pick
dates from each period.

Build a calendar
----------------

Start from a list of dates, or generate every weekday (:code:`"B"`) and remove the
holidays. :code:`Calendar.create` returns datetimes unless you pass :code:`dtype`:

::

    >>> import doubledate as dtwo

    >>> calendar = dtwo.Calendar.create(
    ...     "B",
    ...     starting=dtwo.date(2024, 1, 1),
    ...     ending=dtwo.date(2024, 3, 31),
    ...     dtype=lambda d: d.date(),
    ... ).difference([dtwo.date(2024, 1, 1), dtwo.date(2024, 3, 29)])

    >>> calendar.start, calendar.end
    (datetime.date(2024, 1, 2), datetime.date(2024, 3, 28))

Group by period
---------------

:code:`groupby` (or its alias :code:`resample`) splits a calendar into a
:code:`Collection` of calendars, one per period:

::

    >>> months = calendar.groupby("M")
    >>> len(months)
    3

Pick dates from each period
---------------------------

:code:`first`, :code:`last` and :code:`nth` return a new calendar with one date per
period. :code:`nth` counts from 0, unless you pass :code:`base=1`, and negative
positions count from the end:

::

    >>> months.first().dates
    [datetime.date(2024, 1, 2), datetime.date(2024, 2, 1), datetime.date(2024, 3, 1)]

    >>> months.last().dates
    [datetime.date(2024, 1, 31), datetime.date(2024, 2, 29), datetime.date(2024, 3, 28)]

    >>> months.nth(3, base=1).dates
    [datetime.date(2024, 1, 4), datetime.date(2024, 2, 5), datetime.date(2024, 3, 5)]

Look dates up
-------------

::

    >>> good_friday = dtwo.date(2024, 3, 29)
    >>> good_friday in calendar
    False

    >>> calendar.asof(good_friday)  # on or before
    datetime.date(2024, 3, 28)

    >>> calendar.offset(dtwo.date(2024, 1, 31), 2)  # two open days later
    datetime.date(2024, 2, 2)
