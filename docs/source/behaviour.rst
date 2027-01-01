Behaviour to know
=================

A few behaviours are worth knowing about before relying on them.

Parsing strings
---------------

:code:`parse` reads dates written year first as year, month, day, and other
numeric dates as day first:

::

    >>> import datetime
    >>> import doubledate as dtwo

    >>> dtwo.parse("2020-03-04")
    datetime.date(2020, 3, 4)

    >>> dtwo.parse("04/03/2020")
    datetime.date(2020, 3, 4)

With two-digit years, :code:`"10-11-12"` is read as year, day, month:

::

    >>> dtwo.parse("10-11-12")
    datetime.date(2010, 12, 11)

Strings containing other text are rejected. Pass :code:`fuzzy=True` to ignore the
text around a date:

::

    >>> dtwo.parse("traded on 2020-03-04", fuzzy=True)
    datetime.date(2020, 3, 4)

Missing parts of a date are taken from today's date: :code:`parse("May")` is today's
day of May of the current year.

Weekly frequencies
------------------

The meaning of :code:`"W-THU"` depends on the function. When grouping or
resampling a calendar, weeks *end* on Thursday:

::

    >>> january = dtwo.Calendar(
    ...     [datetime.date(2020, 1, day) for day in range(1, 32)]
    ... )
    >>> [week.last for week in january.groupby("W-THU")][:2]
    [datetime.date(2020, 1, 2), datetime.date(2020, 1, 9)]

When counting with :code:`dayof`, weeks *start* on Thursday:

::

    >>> dtwo.dayof("W-THU", datetime.date(2020, 1, 16))
    1

:code:`floor` returns the latest Thursday on or before a date, and :code:`ceil`
the first Thursday on or after it:

::

    >>> wednesday = datetime.date(2020, 1, 15)
    >>> dtwo.floor(wednesday, "W-THU"), dtwo.ceil(wednesday, "W-THU")
    (datetime.date(2020, 1, 9), datetime.date(2020, 1, 16))

Times of day
------------

Functions returning the start or end of a period keep the time of day of a
:code:`datetime`, so :code:`ceil` is not the last instant of the period:

::

    >>> trade = datetime.datetime(2020, 5, 15, 10, 30)
    >>> dtwo.eom(trade)
    datetime.datetime(2020, 5, 31, 10, 30)
    >>> dtwo.ceil(trade, "M")
    datetime.datetime(2020, 5, 31, 10, 30)

:code:`dayof`, :code:`daysfrom` and :code:`daysto` count calendar days, whatever
the time of day.

Mixing date types
-----------------

Use the same type of date in a calendar and in the values passed to it.
:code:`datetime.datetime` and :code:`pandas.Timestamp` work with each other, but
neither mixes with a plain :code:`datetime.date`. A date on an open day is not
found in a calendar of datetimes, even at midnight:

::

    >>> opens = dtwo.Calendar([datetime.datetime(2020, 1, 15)])
    >>> datetime.date(2020, 1, 15) in opens
    False

For the same reason, :code:`difference` removes nothing and :code:`intersection`
is empty, without raising an error (the same goes for the :code:`-` and :code:`&`
operators):

::

    >>> len(opens.difference([datetime.date(2020, 1, 15)]))
    1
    >>> len(opens.intersection([datetime.date(2020, 1, 15)]))
    0

Lookups such as :code:`asof`, :code:`lb` and :code:`fa`, as well as
:code:`union`, raise a :code:`TypeError`. Convert values to the calendar's type
before passing them in.

Calendar bounds
---------------

When a period runs past the calendar, :code:`som`, :code:`eom` and similar methods
return the calendar's first or last date:

::

    >>> calendar = dtwo.Calendar(
    ...     [datetime.date(2020, 1, 15), datetime.date(2020, 1, 16)]
    ... )
    >>> calendar.som(datetime.date(2020, 1, 16))
    datetime.date(2020, 1, 15)
