import collections
import collections.abc
import datetime
import numbers
import warnings
from collections.abc import Callable, Hashable, Iterable, Iterator
from typing import Any, Self, TypeAlias, TypeVar, cast, overload

import dateutil.rrule
import sortedcontainers

import doubledate.constants as constants
import doubledate.utils as utils

T = TypeVar("T")

#: error-handling policy: one of 'raise', 'skip', 'drop', 'first', 'last', or a
#: callable receiving the period's calendar and returning a date
OnError: TypeAlias = str | Callable[["Calendar"], Any]


class BD:
    """
    Business day.

    Parameters
    ----------
    index : int
        day of the frequency
    frequency : {:code:`"M"`, :code:`"D"`, :code:`"W"`, :code:`"Q"`, :code:`"H"`, :code:`"Y"`}, optional
        one of :code:`"D"`, :code:`"W"`, :code:`"M"`, :code:`"Q"`, :code:`"H"` or :code:`"Y"`
    base : {:code:`0`, :code:`1`}, optional
        whether to consider the index 1-based or 0-based

    See Also
    --------
    :class:`~doubledate.Calendar`
        immutable set of dates
    :class:`~doubledate.calendar.Collection`
        calendars by period
    """

    def __init__(self, index: int, frequency: str = "M", *, base: int = 0) -> None:
        if not isinstance(index, numbers.Integral):
            raise TypeError(
                f"Expected index to be an integer, received {type(index).__name__}"
            )
        self.index: int = index

        if frequency not in ["D", "W", "M", "Q", "H", "Y"]:
            raise ValueError(
                f"Expected frequency to be one of 'D','W','M','Q','H' or 'Y', received '{frequency}'"
            )
        self.frequency: str = frequency

        if base not in (0, 1):
            raise ValueError(f"Expected base to be one of 0 or 1, received {base}")
        self.base: int = base

    def resolve(self, calendar: "Calendar", onerror: OnError = "skip") -> "Calendar":
        """
        Returns a new Calendar containing only the nth business day each frequency.

        Allowed values for the onerror parameter:
            - :code:`"skip"` (default, or :code:`"drop"`) to skip periods where the nth business day is not defined
            - :code:`"first"` to fall back to the first date in the period when the nth
              business day is not defined
            - :code:`"last"` to fall back to the last date in the period when the nth
              business day is not defined
            - :code:`"raise"` to raise an error if the nth business day is not defined
            - a callable, which receives the period's calendar and returns a date

        Parameters
        ----------
        calendar : Calendar
            the calendar from which to compute the nth business day
        onerror : {:code:`"raise"`, :code:`"skip"`, :code:`"drop"`, :code:`"first"`, :code:`"last"`} or callable, optional
            handling policy for periods the nth business day is not defined

        Returns
        -------
        Calendar
            Calendar containing the nth business day each frequency

        Raises
        ------
        IndexError
            if :code:`onerror` is :code:`"raise"` and a period has no such business day
        ValueError
            if :code:`onerror` is not recognised and a period has no such business day

        See Also
        --------
        :meth:`Calendar.split <doubledate.Calendar.split>`
            split on a business day
        :meth:`Collection.nth <doubledate.calendar.Collection.nth>`
            nth date of each period
        """
        if self.frequency == "D":
            return calendar

        dates = []
        for subcal in calendar.resample(self.frequency):
            try:
                dates.append(subcal[self.index - self.base])
            except Exception as e:
                if onerror == constants.RAISE:
                    raise e
                elif onerror == "drop" or onerror == "skip":
                    pass
                elif onerror == "last":
                    dates.append(subcal[-1])
                elif onerror == "first":
                    dates.append(subcal[0])
                elif callable(onerror):
                    dates.append(onerror(subcal))
                else:
                    raise ValueError(
                        f"expected onerror to be one of 'raise', 'skip', 'last', 'first' or a callable, received {onerror}"
                    ) from e
        return Calendar(dates)


class Calendar:
    """
    Immutable, sorted set of dates.

    Parameters
    ----------
    dates : iterable
        list of datetime objects

    Examples
    --------

    .. code-block::

        >>> import datetime
        >>> import doubledate as dtwo

        >>> holidays = [
        ...     datetime.date(2022, 1, 17),
        ...     datetime.date(2022, 5, 30),
        ...     datetime.date(2022, 6, 4),
        ...     datetime.date(2022, 9, 5),
        ...     datetime.date(2022, 11, 11),
        ...     datetime.date(2022, 12, 24),
        ...     datetime.date(2022, 12, 26)
        ... ]

        >>> dtwo.Calendar(holidays)
        <Calendar: 7 dates from 2022-01-17 to 2022-12-26>

    Calendars can be sliced by position or by date (both dates included), and
    combined with a date or an iterable of dates: :code:`+` or :code:`|` (union),
    :code:`-` (difference) and :code:`&` (intersection).

    .. code-block::

        >>> calendar = dtwo.Calendar(
        ...     [dtwo.date(2020, 1, day) for day in (2, 3, 6, 7)]
        ... )
        >>> calendar[0]
        datetime.date(2020, 1, 2)
        >>> calendar[dtwo.date(2020, 1, 3) : dtwo.date(2020, 1, 6)].dates
        [datetime.date(2020, 1, 3), datetime.date(2020, 1, 6)]
        >>> (calendar + dtwo.date(2020, 1, 8))[-1]
        datetime.date(2020, 1, 8)
        >>> (calendar - dtwo.date(2020, 1, 3)).dates
        [datetime.date(2020, 1, 2), datetime.date(2020, 1, 6), datetime.date(2020, 1, 7)]
        >>> (calendar & [dtwo.date(2020, 1, 3), dtwo.date(2020, 1, 4)]).dates
        [datetime.date(2020, 1, 3)]
        >>> dtwo.date(2020, 1, 4) in calendar
        False

    Notes
    -----
    For performance, the dates are not type-checked: passing objects other than
    :code:`datetime.date` (or subclasses) is unsupported and may fail later, or
    produce unexpected results. Mixing :code:`datetime.date` and
    :code:`datetime.datetime` objects raises a :code:`TypeError`, as they cannot
    be compared.

    See Also
    --------
    :class:`~doubledate.BD`
        business day of each period
    :class:`~doubledate.calendar.Collection`
        calendars by period
    """

    #: maximum number of date-bounded slices cached per calendar (see __getitem__)
    SLICE_CACHE_SIZE = 256

    def __init__(self, dates: Iterable[datetime.date]) -> None:
        self.__dates__ = sortedcontainers.SortedSet(dates)
        self.__datemaps__: dict[tuple[Any, ...], utils.datemap[int]] = {}
        self.__slices__: collections.OrderedDict[
            tuple[datetime.date, datetime.date], Calendar
        ] = collections.OrderedDict()

    def __repr__(self) -> str:
        """
        Returns repr(self): the number of dates, and the first and last ones.
        """
        if not self.__dates__:
            return "<Calendar: empty>"
        if len(self) == 1:
            return f"<Calendar: 1 date, {self[0]}>"
        return f"<Calendar: {len(self)} dates from {self[0]} to {self[-1]}>"

    def __hash__(self) -> int:
        """
        Returns the hash of the Calendar.
        """
        return hash(tuple(self.__dates__))

    @classmethod
    def create(
        cls,
        freq: str | int = "D",
        *,
        starting: datetime.date | None = None,
        ending: datetime.date | None = None,
        rrule: None | str | dateutil.rrule.rrule | dateutil.rrule.rruleset = None,
        dtype: Callable[[datetime.datetime], datetime.date] | None = None,
        **kwargs: Any,
    ) -> Self:
        """
        Create a new calendar, wrapping :code:`dateutil.rrule`

        Parameters
        ----------
        freq : str, int
            The calendar frequency; one of:

            - :code:`Y`   for yearly
            - :code:`M`   for monthly
            - :code:`W`   for weekly (or any weekday variant, e.g. :code:`W-MON`)
            - :code:`D`   for daily
            - :code:`B`   for daily except for Saturday and Sunday
            - :code:`h`   for hourly
            - :code:`min` for minutely
            - :code:`s`   for secondly

            or any :code:`dateutil.rrule` constant (e.g. :code:`dateutil.rrule.MONTHLY`)
        starting : datetime
            The starting date in the calendar.
            Alias for :code:`dtstart` in :code:`dateutil.rrule.rrule`.
        ending : datetime
            The last date in the calendar.
            Alias for :code:`until` in :code:`dateutil.rrule.rrule`.
        rrule : str, dateutil.rrule.rrule
            A recurrence rule.
            If given a :code:`str`, this will be evaluated as a
            :code:`dateutil.rrule.rrulestr` with the :code:`dtstart`
        dtype : :code:`None`, type
            The datetime type (e.g. :code:`pd.Timestamp`).
            If :code:`None` is provided, defaults to :code:`datetime.datetime`, which
            is the default of the :code:`dateutil.rrule` library.
        **kwargs : dict
            additional arguments to pass to :code:`dateutil.rrule.rrule`

        Raises
        ------
        ValueError
            if the frequency is not recognised

        Examples
        --------
        ::

            >>> import doubledate as dtwo

            # every day in 2023
            >>> dtwo.Calendar.create(
            ...     "D",
            ...     starting=dtwo.date(2023, 1, 1),
            ...     ending=dtwo.date(2023, 12, 31)
            ... )
            <Calendar: 365 dates from 2023-01-01 00:00:00 to 2023-12-31 00:00:00>

            # the first day each month in 2018-2023
            >>> dtwo.Calendar.create(
            ...     "M",
            ...     starting=dtwo.date(2018, 1, 1),
            ...     ending=dtwo.date(2023, 12, 31)
            ... )
            <Calendar: 72 dates from 2018-01-01 00:00:00 to 2023-12-01 00:00:00>

            # the first Monday each month in 2018-2023
            >>> dtwo.Calendar.create(
            ...     "M",
            ...     starting=dtwo.date(2018, 1, 1),
            ...     ending=dtwo.date(2023, 12, 31),
            ...     byweekday=dtwo.MON,
            ...     bysetpos=1,
            ... )
            <Calendar: 72 dates from 2018-01-01 00:00:00 to 2023-12-04 00:00:00>

        See Also
        --------
        :meth:`Calendar.generate <doubledate.Calendar.generate>`
            every day between two dates (deprecated)
        """
        if rrule is not None:
            if isinstance(rrule, str):
                rrule = dateutil.rrule.rrulestr(rrule, dtstart=starting)
            return cls([d if dtype is None else dtype(d) for d in rrule])

        frequencies = {
            "Y": dateutil.rrule.YEARLY,
            "M": dateutil.rrule.MONTHLY,
            "W": dateutil.rrule.WEEKLY,
            "D": dateutil.rrule.DAILY,
            "h": dateutil.rrule.HOURLY,
            "min": dateutil.rrule.MINUTELY,
            "s": dateutil.rrule.SECONDLY,
        }

        weekdays = {
            "MON": dateutil.rrule.MO,
            "MO": dateutil.rrule.MO,
            0: dateutil.rrule.MO,
            "TUE": dateutil.rrule.TU,
            "TU": dateutil.rrule.TU,
            1: dateutil.rrule.TU,
            "WED": dateutil.rrule.WE,
            "WE": dateutil.rrule.WE,
            2: dateutil.rrule.WE,
            "THU": dateutil.rrule.TH,
            "TH": dateutil.rrule.TH,
            3: dateutil.rrule.TH,
            "FRI": dateutil.rrule.FR,
            "FR": dateutil.rrule.FR,
            4: dateutil.rrule.FR,
            "SAT": dateutil.rrule.SA,
            "SA": dateutil.rrule.SA,
            5: dateutil.rrule.SA,
            "SUN": dateutil.rrule.SU,
            "SU": dateutil.rrule.SU,
            6: dateutil.rrule.SU,
        }

        if freq == "B":
            freq, kwargs["byweekday"] = "D", dateutil.rrule.weekdays[:-2]

        if freq in ["W-MON", "W-TUE", "W-WED", "W-THU", "W-FRI", "W-SAT", "W-SUN"]:
            freq, kwargs["byweekday"] = "D", [freq[-3:]]

        if kwargs.get("byweekday") is not None:
            byweekday = kwargs["byweekday"]
            if isinstance(byweekday, (str, int, dateutil.rrule.weekday)):
                byweekday = [byweekday]
            kwargs["byweekday"] = [weekdays.get(d, d) for d in byweekday]

        if isinstance(freq, str):
            if freq not in frequencies:
                raise ValueError(
                    f"Expected freq to be one of {', '.join(frequencies)}, 'B', "
                    f"'W-MON', ..., 'W-SUN' or a dateutil.rrule frequency; "
                    f"received '{freq}'"
                )
            freq = frequencies[freq]

        return cls.create(
            rrule=dateutil.rrule.rrule(
                cast(Any, freq),
                **{"dtstart": starting, "until": ending, **kwargs},
            ),
            dtype=dtype,
        )

    @classmethod
    def generate(cls, starting: datetime.date, ending: datetime.date) -> Self:
        """
        Creates a new calendar with all the calendar days between the starting and
        ending dates, with both bounds included.

        Parameters
        ----------
        starting : datetime.date
            the starting date
        ending : datetime.date
            the ending date

        Returns
        -------
        Calendar
            the calendar

        Raises
        ------
        TypeError
            if starting or ending is not a date

        Examples
        --------

        .. code-block::

            >>> import datetime
            >>> import doubledate as dtwo

            >>> calendar = dtwo.Calendar.generate(
            ...     starting=datetime.date(2021,1,1),
            ...     ending=datetime.date(2021,12,31)
            ... )
            >>> len(calendar)
            365

            >>> calendar[0]
            datetime.date(2021, 1, 1)

            >>> calendar[-1]
            datetime.date(2021, 12, 31)

        See Also
        --------
        :meth:`Calendar.create <doubledate.Calendar.create>`
            build from a recurrence rule
        """
        warnings.warn(
            "Calendar.generate is marked for deprecation and may be removed in future versions. Use Calendar.create instead",
            DeprecationWarning,
            stacklevel=2,
        )

        if not all(isinstance(d, datetime.date) for d in (starting, ending)):
            raise TypeError("Expected starting and ending dates to be datetime objects")

        return cls(
            [
                starting + datetime.timedelta(days=i)
                for i in range((ending - starting).days + 1)
            ]
        )

    @property
    def last(self) -> datetime.date:
        """
        Returns the last date in the calendar.

        Returns
        -------
        datetime.date
            The last date in the calendar

        Raises
        ------
        IndexError
            if the calendar is empty

        See Also
        --------
        :attr:`Calendar.first <doubledate.Calendar.first>`
            first date
        :attr:`Calendar.start <doubledate.Calendar.start>`
            first date
        :attr:`Calendar.end <doubledate.Calendar.end>`
            last date
        """
        return self[-1]

    @property
    def end(self) -> datetime.date:
        """
        Returns the last date in the calendar.

        Returns
        -------
        datetime.date
            The last date in the calendar

        Raises
        ------
        IndexError
            if the calendar is empty

        See Also
        --------
        :attr:`Calendar.first <doubledate.Calendar.first>`
            first date
        :attr:`Calendar.start <doubledate.Calendar.start>`
            first date
        :attr:`Calendar.last <doubledate.Calendar.last>`
            last date
        """
        return self.last

    @property
    def first(self) -> datetime.date:
        """
        Returns the first date in the calendar.

        Returns
        -------
        datetime.date
            The first date in the calendar

        Raises
        ------
        IndexError
            if the calendar is empty

        See Also
        --------
        :attr:`Calendar.start <doubledate.Calendar.start>`
            first date
        :attr:`Calendar.last <doubledate.Calendar.last>`
            last date
        :attr:`Calendar.end <doubledate.Calendar.end>`
            last date
        """
        return self[0]

    @property
    def start(self) -> datetime.date:
        """
        Returns the first date in the calendar.

        Returns
        -------
        datetime.date
            The first date in the calendar

        Raises
        ------
        IndexError
            if the calendar is empty

        See Also
        --------
        :attr:`Calendar.first <doubledate.Calendar.first>`
            first date
        :attr:`Calendar.last <doubledate.Calendar.last>`
            last date
        :attr:`Calendar.end <doubledate.Calendar.end>`
            last date
        """
        return self.first

    @property
    def dates(self) -> list[datetime.date]:
        """
        Returns the dates as a list.

        Returns
        -------
        list
            List of dates
        """
        return list(self.__dates__)

    def __len__(self) -> int:
        """
        Returns the length of the calendar.

        Returns
        -------
        int
            Number of days in the calendar
        """
        return len(self.__dates__)

    def __contains__(self, date: object) -> bool:
        """
        Returns :code:`True` if the date is in the calendar.

        Returns
        -------
        bool
            :code:`True` if date is in the calendar
        """
        return date in self.__dates__

    @overload
    def index(self, date: datetime.date) -> int: ...

    @overload
    def index(self, date: Iterable[datetime.date]) -> list[int]: ...

    def index(self, date: datetime.date | Iterable[datetime.date]) -> int | list[int]:
        """
        Returns the index (0-based position) of the date.

        Parameters
        ----------
        date : datetime
            the date whose index is searched

        Raises
        ------
        ValueError
            If date is not in calendar

        Returns
        -------
        int
            Position (0-based) of the date

        See Also
        --------
        :meth:`Calendar.offset <doubledate.Calendar.offset>`
            offset by a number of open days
        :meth:`Calendar.daysbetween <doubledate.Calendar.daysbetween>`
            number of open days between two dates
        """
        if isinstance(date, collections.abc.Iterable):
            return [self.index(d) for d in date]
        return self.__dates__.index(date)

    def __iter__(self) -> Iterator[datetime.date]:
        """
        Returns the iterator of the dates.
        """
        return iter(self.__dates__)

    @overload
    def __getitem__(self, value: int) -> datetime.date: ...

    @overload
    def __getitem__(self, value: slice) -> "Calendar": ...

    def __getitem__(self, value: int | slice) -> "datetime.date | Calendar":
        """
        Retrieves a date by index or slices a calendar.

        If :code:`value` is a slice, the start and stop values can be
        either integers or datetime.date objects.

        Notes
        -----
        As the Calendar is immutable, slices with two date bounds (e.g.
        :code:`calendar[date1:date2]`) are cached: repeating the same slice
        returns the same Calendar object without recomputing it. The cache keeps
        the :code:`Calendar.SLICE_CACHE_SIZE` most recently used slices.

        Returns
        -------
        datetime.date
            if passed an index
        Calendar
            if passed a slice

        Raises
        ------
        TypeError
            if value is neither an integer nor a slice
        IndexError
            if the index is out of range
        """
        if isinstance(value, slice):
            if (
                isinstance(value.start, datetime.date)
                and isinstance(value.stop, datetime.date)
                and value.step is None
            ):
                key = (value.start, value.stop)
                try:
                    self.__slices__.move_to_end(key)
                    return self.__slices__[key]
                except KeyError:
                    sliced = Calendar(self.__dates__.irange(value.start, value.stop))
                    self.__slices__[key] = sliced
                    if len(self.__slices__) > self.SLICE_CACHE_SIZE:
                        self.__slices__.popitem(last=False)
                    return sliced
            # maintain step component when translating date boundaries
            start, stop, step = value.start, value.stop, value.step
            if isinstance(start, datetime.date):
                start = self.__dates__.bisect_left(start)
            if isinstance(stop, datetime.date):
                stop = self.__dates__.bisect_right(stop)
            return Calendar(self.__dates__.__getitem__(slice(start, stop, step)))
        return self.__dates__.__getitem__(value)

    def __add__(self, other: datetime.date | Iterable[datetime.date]) -> "Calendar":
        """
        Alias for union.

        Parameters
        ----------
        other : iterable
            An iterable of datetime.date objects

        Returns
        -------
        Calendar
        """
        if isinstance(other, datetime.date):
            return self.union([other])
        return self.union(other)

    def __or__(self, other: datetime.date | Iterable[datetime.date]) -> "Calendar":
        """
        Returns self | other: dates in either. Alias for union.

        Parameters
        ----------
        other : date or iterable
            A date, or an iterable of datetime.date objects

        Returns
        -------
        Calendar
        """
        if isinstance(other, datetime.date):
            return self.union([other])
        return self.union(other)

    def __sub__(self, other: datetime.date | Iterable[datetime.date]) -> "Calendar":
        """
        Returns self - other: dates in self and not in other. Alias for difference.

        Parameters
        ----------
        other : date or iterable
            A date, or an iterable of datetime.date objects

        Returns
        -------
        Calendar
        """
        if isinstance(other, datetime.date):
            return self.difference([other])
        return self.difference(other)

    def __and__(self, other: datetime.date | Iterable[datetime.date]) -> "Calendar":
        """
        Returns self & other: dates in both. Alias for intersection.

        Parameters
        ----------
        other : date or iterable
            A date, or an iterable of datetime.date objects

        Returns
        -------
        Calendar
        """
        if isinstance(other, datetime.date):
            return self.intersection([other])
        return self.intersection(other)

    def __eq__(self, other: object) -> bool:
        """
        Returns :code:`True` if all dates are in other, and all dates of other are in self.

        Parameters
        ----------
        other : iterable
            the compared calendar

        Returns
        -------
        bool
        """
        if not isinstance(other, collections.abc.Iterable):
            return False
        try:
            for date in self:
                if date not in other:
                    return False
            for date in other:
                if date not in self:
                    return False
            return True
        except Exception:
            return False

    def union(self, *others: Iterable[datetime.date]) -> "Calendar":
        """
        Combines two calendars by combining dates in self and other.

        Parameters
        ----------
        others : iterables

        Returns
        -------
        Calendar
            The union of self with others

        See Also
        --------
        :meth:`Calendar.difference <doubledate.Calendar.difference>`
            dates not in the others
        :meth:`Calendar.intersection <doubledate.Calendar.intersection>`
            dates in all calendars
        :meth:`Calendar.join <doubledate.Calendar.join>`
            switch from one calendar to another
        :meth:`Calendar.inverse <doubledate.Calendar.inverse>`
            dates not in the calendar
        """
        return Calendar(self.__dates__.union(*others))

    def difference(self, *others: Iterable[datetime.date]) -> "Calendar":
        """
        Returns a calendar containing dates in self and not in others.

        Parameters
        ----------
        others : iterables
            Iterables of datetime.date objects

        Returns
        -------
        Calendar
            The difference of this calendar with others

        See Also
        --------
        :meth:`Calendar.union <doubledate.Calendar.union>`
            dates in any calendar
        :meth:`Calendar.intersection <doubledate.Calendar.intersection>`
            dates in all calendars
        :meth:`Calendar.join <doubledate.Calendar.join>`
            switch from one calendar to another
        :meth:`Calendar.inverse <doubledate.Calendar.inverse>`
            dates not in the calendar
        """
        return Calendar(self.__dates__.difference(*others))

    def intersection(self, *others: Iterable[datetime.date]) -> "Calendar":
        """
        Returns a calendar containing dates from self which are also in all the others.

        Parameters
        ----------
        others : iterables
            Iterables of datetime.date objects

        Returns
        -------
        Calendar

        See Also
        --------
        :meth:`Calendar.union <doubledate.Calendar.union>`
            dates in any calendar
        :meth:`Calendar.difference <doubledate.Calendar.difference>`
            dates not in the others
        :meth:`Calendar.join <doubledate.Calendar.join>`
            switch from one calendar to another
        :meth:`Calendar.inverse <doubledate.Calendar.inverse>`
            dates not in the calendar
        """
        return Calendar(self.__dates__.intersection(*others))

    def join(
        self, other: Iterable[datetime.date], *, on: datetime.date | None = None
    ) -> "Calendar":
        """
        Returns a new :code:`Calendar` containing dates in *self* (to and including the
        given :code:`on` date) and dates in other (from and including the :code:`on`
        date).

        If :code:`on` is not provided, defaults to the last date
        in *self*.

        Parameters
        ----------
        other : iterable
            Other calendar
        on : datetime.date
            date from which to join the two calendars together

        Returns
        -------
        Calendar

        Examples
        --------
        ::

            >>> import doubledate as dtwo

            >>> this = dtwo.Calendar(
            ...     [
            ...         dtwo.date(2023,1,1),
            ...         dtwo.date(2023,2,1),
            ...         dtwo.date(2023,3,1),
            ...     ]
            ... )

            >>> that = dtwo.Calendar(
            ...     [
            ...         dtwo.date(2023,1,15),
            ...         dtwo.date(2023,2,15),
            ...         dtwo.date(2023,3,15),
            ...     ]
            ... )

            >>> this.join(that)
            <Calendar: 4 dates from 2023-01-01 to 2023-03-15>

            >>> this.join(that).dates
            [datetime.date(2023, 1, 1), datetime.date(2023, 2, 1),
             datetime.date(2023, 3, 1), datetime.date(2023, 3, 15)]

            >>> this.join(that, on=dtwo.date(2023,2,15)).dates
            [datetime.date(2023, 1, 1), datetime.date(2023, 2, 1),
             datetime.date(2023, 2, 15), datetime.date(2023, 3, 15)]

        See Also
        --------
        :meth:`Calendar.union <doubledate.Calendar.union>`
            dates in any calendar
        :meth:`Calendar.difference <doubledate.Calendar.difference>`
            dates not in the others
        :meth:`Calendar.intersection <doubledate.Calendar.intersection>`
            dates in all calendars
        :meth:`Calendar.inverse <doubledate.Calendar.inverse>`
            dates not in the calendar
        """
        if on is None:
            return self.union(Calendar(other)[self.end :])
        return self[:on].union(Calendar(other)[on:])

    def filter(
        self,
        func: Callable[[datetime.date], Any] | None = None,
        *,
        year: int | None = None,
        semester: int | None = None,
        quarter: int | None = None,
        month: int | None = None,
        week: int | None = None,
        weekday: int | None = None,
    ) -> "Calendar":
        """
        Filters and returns a new calendar from this calendar based on a criteria.

        Allowed criteria are:
        - either a filtering function (lambda)
        - one or several filtering frequencies as named arguments

        Parameters
        ----------
        func : function, optional
            a filtering function (receives each date as argument)
        year : int, optional
            pass a value to filter dates of the given year only
        semester : {:code:`1`, :code:`2`}, optional
            pass a value to filter dates of the given semester only
        quarter : {:code:`1`, :code:`2`, :code:`3`, :code:`4`}, optional
            pass a value to filter dates of the given quarter only
        month : int, optional
            pass a value (1 to 12) to filter dates of the given month only
        week : int, optional
            pass a value (1 to 53) to filter dates of the given ISO week number only
        weekday : int, optional
            pass a value to filter dates of the given weekday only
            Monday = :code:`0`, Tuesday = :code:`1`... Sunday = :code:`6`

        Returns
        -------
        Calendar

        Raises
        ------
        ValueError
            if no criterion is given, or func is not callable

        Examples
        --------
        Filter dates from 3Q 2021

        >>> calendar = Calendar(dates) #assume dates is every day of 2021
        >>> len(calendar.filter(year=2021, quarter=3))
        92

        Filter Mondays

        >>> len(calendar.filter(lambda date: date.weekday() == 0))
        52

        See Also
        --------
        :meth:`Calendar.weekdays <doubledate.Calendar.weekdays>`
            Monday to Friday
        :meth:`Calendar.weekends <doubledate.Calendar.weekends>`
            Saturdays and Sundays
        """
        if func is not None:
            if not callable(func):
                raise ValueError(
                    "Filter accepts either a function, or one or several named arguments"
                )
            return Calendar([date for date in self if func(date)])
        if all(
            [arg is None for arg in [year, semester, quarter, month, week, weekday]]
        ):
            raise ValueError(
                "You need to provide one of year, semester, quarter, month, week, weekday"
            )
        dates = list(self.__dates__)
        if year is not None:
            dates = list(filter(lambda date: date.year == year, dates))
        if semester is not None:
            dates = list(filter(lambda date: utils.semester(date) == semester, dates))
        if quarter is not None:
            dates = list(filter(lambda date: utils.quarter(date) == quarter, dates))
        if month is not None:
            dates = list(filter(lambda date: date.month == month, dates))
        if week is not None:
            dates = list(filter(lambda date: date.isocalendar()[1] == week, dates))
        if weekday is not None:
            dates = list(filter(lambda date: date.weekday() == weekday, dates))
        return Calendar(dates)

    def weekdays(self) -> "Calendar":
        """
        Filters out all the weekends (Saturdays and Sundays)

        Returns
        -------
        Calendar
            Calendar excluding any weekends (Sat and Sun)

        See Also
        --------
        :meth:`Calendar.filter <doubledate.Calendar.filter>`
            dates matching a criterion
        :meth:`Calendar.weekends <doubledate.Calendar.weekends>`
            Saturdays and Sundays
        """
        return self.filter(lambda date: date.weekday() not in [5, 6])

    def weekends(self) -> "Calendar":
        """
        Filters out all the weekdays (Mon, ..., Fri)

        Returns
        -------
        Calendar
            Calendar excluding any weekdays (Mon, ..., Fri)

        See Also
        --------
        :meth:`Calendar.filter <doubledate.Calendar.filter>`
            dates matching a criterion
        :meth:`Calendar.weekdays <doubledate.Calendar.weekdays>`
            Monday to Friday
        """
        return self.filter(lambda date: date.weekday() in [5, 6])

    def inverse(
        self,
        starting: datetime.date | None = None,
        ending: datetime.date | None = None,
    ) -> "Calendar":
        """
        Returns a calendar with all dates between :code:`starting` and :code:`ending`,
        excluding any days in this calendar.

        Parameters
        ----------
        starting : datetime.date
            the starting date of the new calendar (defaults to :code:`calendar[0]`)
        ending : datetime.date
            the ending date of the new calendar (defaults to :code:`calendar[-1]`)

        Returns
        -------
        Calendar
            Inverse of this calendar

        Examples
        --------
        Compute the open weekdays in 2022 from a list of holidays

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
        >>> calendar = dtwo.Calendar(holidays).inverse(
        ...    datetime.date(2022,1,1), datetime.date(2022, 12, 31)
        ... ).weekdays()

        See Also
        --------
        :meth:`Calendar.union <doubledate.Calendar.union>`
            dates in any calendar
        :meth:`Calendar.difference <doubledate.Calendar.difference>`
            dates not in the others
        :meth:`Calendar.intersection <doubledate.Calendar.intersection>`
            dates in all calendars
        :meth:`Calendar.join <doubledate.Calendar.join>`
            switch from one calendar to another
        """
        if starting is None:
            starting = self[0]

        if ending is None:
            ending = self[-1]

        dates = []
        for i in range((ending - starting).days + 1):
            if starting + datetime.timedelta(i) not in self:
                dates.append(starting + datetime.timedelta(i))
        return Calendar(dates)

    def dayof(self, frequency: str, *, base: int = 1) -> utils.datemap[int]:
        """
        Returns a :code:`datemap` mapping dates to their index in the given frequency.

        The frequency can be one of:
            - :code:`W` for day of week (assumes week starts on Monday)
            - :code:`W-MON` for day of week (assumes week starts on Monday)
            - :code:`W-TUE` for day of week (assumes week starts on Tuesday)
            - :code:`W-WED` for day of week (assumes week starts on Wednesday)
            - :code:`W-THU` for day of week (assumes week starts on Thursday)
            - :code:`W-FRI` for day of week (assumes week starts on Friday)
            - :code:`W-SAT` for day of week (assumes week starts on Saturday)
            - :code:`W-SUN` for day of week (assumes week starts on Sunday)
            - :code:`M` for day of month
            - :code:`Q` for day of quarter
            - :code:`T` for day of trimester
            - :code:`H` for day of semester (half year)
            - :code:`Y` for day of year

        Parameters
        ----------
        frequency : {:code:`"Y"`, :code:`"H"`, :code:`"T"`, :code:`"Q"`, :code:`"M"`, :code:`"W"`, :code:`"W-MON"`, :code:`"W-TUE"`, :code:`"W-WED"`, :code:`"W-THU"`, :code:`"W-FRI"`, :code:`"W-SAT"`, :code:`"W-SUN"`}
            the frequency
        base : {:code:`1`, :code:`0`}, optional
            the index of the first day each frequency

        Returns
        -------
        datemap
            The datemap

        Raises
        ------
        ValueError
            if the frequency is not recognised

        Notes
        -----
        The default base is 1.

        As the Calendar is immutable, the :code:`datemap`
        is cached for efficiency. Repeatedly calling :code:`calendar.dayof("M")`
        should be of complexity O(1) after the first call.

        Examples
        --------
        >>> calendar = Calendar([datetime.date(2021, 1, 3), datetime.date(2021, 1, 4)])
        >>> calendar.dayof("M")[datetime.date(2021,1,3)]
        1

        See Also
        --------
        :meth:`Calendar.daysfrom <doubledate.Calendar.daysfrom>`
            open days since the start of the period
        :meth:`Calendar.daysto <doubledate.Calendar.daysto>`
            open days to the end of the period
        :func:`doubledate.dayof`
            position of a date within its period
        """
        if ("dayof", frequency, base) not in self.__datemaps__:
            self.__datemaps__[("dayof", frequency, base)] = utils.dayof(
                frequency, calendar=self, base=base
            )
        return self.__datemaps__[("dayof", frequency, base)]

    def daysfrom(self, frequency: str) -> utils.datemap[int]:
        """
        Returns a :code:`datemap` mapping dates to the number of dates since the start
        of the given frequency.

        Parameters
        ----------
        frequency : {:code:`"YS"`, :code:`"HS"`, :code:`"TS"`, :code:`"QS"`, :code:`"MS"`, :code:`"WS"`}
            the period at whose start the count is zero: year, semester,
            trimester, quarter, month or week

        Returns
        -------
        datemap

        Raises
        ------
        ValueError
            if the frequency is not recognised

        See Also
        --------
        :meth:`Calendar.dayof <doubledate.Calendar.dayof>`
            position of each date within its period
        :meth:`Calendar.daysto <doubledate.Calendar.daysto>`
            open days to the end of the period
        :func:`doubledate.daysfrom`
            days since the start of the period
        """
        if ("daysfrom", frequency) not in self.__datemaps__:
            self.__datemaps__[("daysfrom", frequency)] = utils.daysfrom(
                frequency, calendar=self
            )
        return self.__datemaps__[("daysfrom", frequency)]

    def daysto(self, frequency: str) -> utils.datemap[int]:
        """
        Returns a :code:`datemap` mapping dates to the number of dates to the end of the
        given frequency.

        Parameters
        ----------
        frequency : {:code:`"YE"`, :code:`"HE"`, :code:`"TE"`, :code:`"QE"`, :code:`"ME"`, :code:`"WE"`}
            the period at whose end the count is zero: year, semester,
            trimester, quarter, month or week

        Returns
        -------
        datemap

        Raises
        ------
        ValueError
            if the frequency is not recognised

        See Also
        --------
        :meth:`Calendar.dayof <doubledate.Calendar.dayof>`
            position of each date within its period
        :meth:`Calendar.daysfrom <doubledate.Calendar.daysfrom>`
            open days since the start of the period
        :func:`doubledate.daysto`
            days to the end of the period
        """
        if ("daysto", frequency) not in self.__datemaps__:
            self.__datemaps__[("daysto", frequency)] = utils.daysto(
                frequency, calendar=self
            )
        return self.__datemaps__[("daysto", frequency)]

    def daysbetween(
        self, this: datetime.date, that: datetime.date, bounds: str | None = "left"
    ) -> int:
        """
        Returns the number of open days between two dates.

        Parameters
        ----------
        this : datetime.date
            the left-bound of the calendar
        that : datetime.date
            the right-bound of the calendar
        bounds : {:code:`"left"`, :code:`"both"`, :code:`"right"`} or :code:`None`, optional
            which of the two dates to count if in the calendar: the earlier one
            (:code:`"left"`), the later one (:code:`"right"`), both, or neither (:code:`None`)

        Returns
        --------
        int
            The number of dates between this and that

        Raises
        ------
        ValueError
            if bounds is not recognised

        Examples
        --------
        >>> calendar = Calendar(
        ...     [datetime.date(2020, 1, day) for day in (2, 3, 6, 7)]
        ... )
        >>> calendar.daysbetween(datetime.date(2020, 1, 2), datetime.date(2020, 1, 7))
        3
        >>> calendar.daysbetween(
        ...     datetime.date(2020, 1, 2), datetime.date(2020, 1, 7), bounds="both"
        ... )
        4

        See Also
        --------
        :meth:`Calendar.offset <doubledate.Calendar.offset>`
            offset by a number of open days
        :meth:`Calendar.index <doubledate.Calendar.index>`
            position of a date
        """
        if bounds == "both":
            return len(
                self.filter(lambda date: min(this, that) <= date <= max(this, that))
            )
        if bounds == "left":
            return len(
                self.filter(lambda date: min(this, that) <= date < max(this, that))
            )
        if bounds == "right":
            return len(
                self.filter(lambda date: min(this, that) < date <= max(this, that))
            )
        if bounds is None:
            return len(
                self.filter(lambda date: min(this, that) < date < max(this, that))
            )
        raise ValueError(
            f"bounds should be one of 'both', 'left', 'right' or None, {bounds} given"
        )

    @overload
    def offset(
        self, date: datetime.date, days: int, *, roll: str | None = ...
    ) -> datetime.date: ...

    @overload
    def offset(
        self, date: Iterable[datetime.date], days: int, *, roll: str | None = ...
    ) -> list[datetime.date]: ...

    def offset(
        self,
        date: datetime.date | Iterable[datetime.date],
        days: int,
        *,
        roll: str | None = None,
    ) -> datetime.date | list[datetime.date]:
        """
        Returns the date in the calendar offset by n days.

        Parameters
        ----------
        date : datetime.date
            the reference date
        days : int
            the offset
        roll : {:code:`"forward"`, :code:`"back"`} or :code:`None`, optional
            what to do if the date is not in the calendar: first move to the next
            (:code:`"forward"`) or previous (:code:`"back"`) date in the calendar, then
            offset from there. By default (:code:`None`), raise an error

        Returns
        -------
        datetime.date
            the date in the calendar days-away from the given date

        Raises
        ------
        ValueError
            if the date is not in the calendar and roll is :code:`None`, or if roll is
            not recognised
        IndexError
            if the rolled date or the result falls outside the calendar

        Examples
        --------
        >>> calendar = Calendar(
        ...     [datetime.date(2020, 1, day) for day in (2, 3, 6, 7)]
        ... )
        >>> calendar.offset(datetime.date(2020, 1, 3), 1)
        datetime.date(2020, 1, 6)

        Saturday 4 January is not in the calendar

        >>> calendar.offset(datetime.date(2020, 1, 4), 1, roll="forward")
        datetime.date(2020, 1, 7)

        >>> calendar.offset(datetime.date(2020, 1, 4), 1, roll="back")
        datetime.date(2020, 1, 6)

        See Also
        --------
        :meth:`Calendar.index <doubledate.Calendar.index>`
            position of a date
        :meth:`Calendar.daysbetween <doubledate.Calendar.daysbetween>`
            number of open days between two dates
        :func:`doubledate.offset`
            offset a date
        """
        if roll not in (None, "forward", "back"):
            raise ValueError(
                f"roll should be one of 'forward', 'back' or None, {roll} given"
            )
        if isinstance(date, collections.abc.Iterable):
            return [self.offset(date=d, days=days, roll=roll) for d in date]
        if date in self:
            position = self.index(date)
        elif roll == "forward":
            position = self.__dates__.bisect_right(date)
        elif roll == "back":
            position = self.__dates__.bisect_left(date) - 1
        else:
            raise ValueError(f"{date} is not in the calendar")
        if not (0 <= position < len(self) and 0 <= position + days < len(self)):
            raise IndexError("Out of bounds")
        return self[position + days]

    def groupby(
        self,
        grouper: str | Callable[[datetime.date], Hashable] | Iterable[Hashable],
    ) -> "Collection":
        """
        Group dates by the grouper parameter.

        Allowed values for the grouper:
            - callable - the callable will receive the date and must return a hashable value
            - frequency criterion - a string representing a frequency
            - iterable - one key per date of the calendar

        Frequency criteria include:
            - :code:`W`: group by week number each year (same as :code:`W-SUN`)
            - :code:`W-MON`: to :code:`W-SUN` group week ending on a particular weekday
            - :code:`M`: group by month each year
            - :code:`Q`: group by quarter each year
            - :code:`T`: group by trimester each year
            - :code:`H`: group by semester each year
            - :code:`Y`: group by year

        Parameters
        ----------
        grouper : str, callable or iterable
            the criterion to group dates by

        Returns
        -------
        :class:`doubledate.calendar.Collection`
            Collection of calendars

        Raises
        ------
        ValueError
            if the frequency is not recognised, or the iterable's length differs from the
            calendar's

        Examples
        --------
        Group dates by month

        >>> calendar = Calendar(dates)
        >>> calendar.groupby("M")
        <Collection: 12 calendars>

        Group dates in half months

        >>> calendar = Calendar(dates)
        >>> calendar.groupby(lambda date: (date.year, date.month, date.day < 15))
        <Collection: 24 calendars>

        See Also
        --------
        :meth:`Calendar.resample <doubledate.Calendar.resample>`
            alias of groupby
        :meth:`Calendar.split <doubledate.Calendar.split>`
            split on a business day
        :class:`~doubledate.calendar.Collection`
            calendars by period
        """
        if isinstance(grouper, str):
            if grouper == "W":
                return self.groupby(lambda date: tuple(date.isocalendar()[:2]))
            elif grouper in [
                "W-MON",
                "W-TUE",
                "W-WED",
                "W-THU",
                "W-FRI",
                "W-SAT",
                "W-SUN",
            ]:
                weekday = grouper[-3:]
                return self.groupby(lambda date: utils.eow(date, weekday=weekday))
            elif grouper == "M":
                return self.groupby(lambda date: (date.year, date.month))
            elif grouper == "Q":
                return self.groupby(lambda date: (date.year, utils.quarter(date)))
            elif grouper == "T":
                return self.groupby(lambda date: (date.year, utils.trimester(date)))
            elif grouper == "H":
                return self.groupby(lambda date: (date.year, date.month > 6))
            elif grouper == "Y":
                return self.groupby(lambda date: date.year)
            raise ValueError(
                f"Expected one of 'W', 'W-MON', 'W-TUE', ..., 'M', 'Q', 'T', 'H' or 'Y'; '{grouper}' given"
            )

        if callable(grouper):
            calendars = collections.defaultdict(lambda: [])
            for date in self:
                calendars[grouper(date)].append(date)
            return Collection([Calendar(dates) for dates in calendars.values()])

        if isinstance(grouper, collections.abc.Iterable):
            grouper = list(grouper)
            if len(grouper) != len(self):
                raise ValueError(
                    f"Expected grouper length ({len(grouper)}) to be equal to the length of the calling calendar ({len(self)})"
                )

            calendars = collections.defaultdict(lambda: [])
            for key, date in zip(grouper, self, strict=True):
                calendars[key].append(date)
            return Collection([Calendar(dates) for dates in calendars.values()])

        raise ValueError(f"Expected string, iterable or function, received '{grouper}'")

    def resample(
        self,
        grouper: str | Callable[[datetime.date], Hashable] | Iterable[Hashable],
    ) -> "Collection":
        """
        Alias for :meth:`doubledate.Calendar.groupby`

        Parameters
        ----------
        grouper : str, callable, iterable
            the criterion to group dates by (see :meth:`doubledate.Calendar.groupby`)

        Returns
        -------
        Collection
            Collection of calendars

        See Also
        --------
        :meth:`Calendar.groupby <doubledate.Calendar.groupby>`
            split by period or criterion
        :meth:`Calendar.split <doubledate.Calendar.split>`
            split on a business day
        """
        return self.groupby(grouper)

    def split(
        self,
        on: BD | None = None,
        side: str = "left",
        starting: BD | None = None,
        ending: BD | None = None,
    ) -> "Collection":
        """
        Splits the calendar at the given business day, assuming that the passed index is
        the first (or last) date of each period.

        Parameters
        ----------
        on : BD
            the business day on which to split
        side : {:code:`"left"`, :code:`"right"`}, optional
            whether to start or end each period on the split
        starting : BD
            the business day on which to split (with side :code:`"left"`)
        ending : BD
            the business day on which to split (with side :code:`"right"`)

        Returns
        -------
        Collection
            The collection of calendars each starting or ending
            on the given business day

        Raises
        ------
        ValueError
            unless exactly one of on, starting or ending is given
        TypeError
            if the given value is not a BD

        Examples
        --------
        Split the calendar on the 10th business day each month

        >>> from doubledate import BD
        >>> calendar = Calendar(dates)
        >>> calendar.split(BD(10, "M", base=1))
        <Collection: 12 calendars>

        Split the calendar on the penultimate day each quarter

        >>> calendar.split(BD(-2, "Q"))
        <Collection: 4 calendars>

        See Also
        --------
        :meth:`Calendar.groupby <doubledate.Calendar.groupby>`
            split by period or criterion
        :meth:`Calendar.resample <doubledate.Calendar.resample>`
            alias of groupby
        :class:`~doubledate.BD`
            business day of each period
        """
        if sum(0 if arg is None else 1 for arg in [on, starting, ending]) != 1:
            raise ValueError("Expected one of on, starting or ending")

        if starting is not None:
            on, side = starting, "left"

        if ending is not None:
            on, side = ending, "right"

        if not isinstance(on, BD):
            raise TypeError("expected cutoff to be an instance of BD")

        splitdays = on.resolve(self, onerror="drop")

        calendars = collections.defaultdict(lambda: [])
        for date in self:
            try:
                calendars[splitdays.asof(date, side)].append(date)
            except KeyError:
                pass

        return Collection([Calendar(calendar) for calendar in calendars.values()])

    @overload
    def fa(self, date: datetime.date) -> datetime.date: ...

    @overload
    def fa(self, date: datetime.date, default: T) -> datetime.date | T: ...

    @overload
    def fa(self, date: Iterable[datetime.date]) -> list[datetime.date]: ...

    @overload
    def fa(
        self, date: Iterable[datetime.date], default: T
    ) -> list[datetime.date | T]: ...

    def fa(
        self,
        date: datetime.date | Iterable[datetime.date],
        default: Any = constants.RAISE,
    ) -> Any:
        """
        Returns the first date strictly after ("first-after", or "fa")

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the first date strictly after in the calendar
        default : optional
            the default value if the given date is on or after the last date in the calendar
            if no default value is given, it will raise a KeyError

        Returns
        -------
        datetime.date
            The first date strictly after the given date

        Raises
        ------
        KeyError
            if there is no date strictly after the given one, and no default is given

        Examples
        --------
        >>> calendar = Calendar(
        ...     [datetime.date(2020, 1, day) for day in (2, 3, 6, 7)]
        ... )
        >>> calendar.fa(datetime.date(2020, 1, 3))
        datetime.date(2020, 1, 6)

        See Also
        --------
        :meth:`Calendar.asof <doubledate.Calendar.asof>`
            date on or before (after) another
        :meth:`Calendar.lb <doubledate.Calendar.lb>`
            date strictly before another
        :meth:`Calendar.snap <doubledate.Calendar.snap>`
            align on another calendar
        """
        if isinstance(date, collections.abc.Iterable):
            return [self.fa(d, default=default) for d in date]

        if len(self) == 0 or date >= self[-1]:
            if default == constants.RAISE:
                raise KeyError(
                    f"Out-of-range error: {date} is on or after the last date in the calendar"
                )
            return default
        return self[self.__dates__.bisect_right(date)]

    @overload
    def lb(self, date: datetime.date) -> datetime.date: ...

    @overload
    def lb(self, date: datetime.date, default: T) -> datetime.date | T: ...

    @overload
    def lb(self, date: Iterable[datetime.date]) -> list[datetime.date]: ...

    @overload
    def lb(
        self, date: Iterable[datetime.date], default: T
    ) -> list[datetime.date | T]: ...

    def lb(
        self,
        date: datetime.date | Iterable[datetime.date],
        default: Any = constants.RAISE,
    ) -> Any:
        """
        Returns the most recent date strictly before ("last-before", or "lb")

        Parameters
        ----------
        date : datetime.date
            the lookup date
        default : optional
            default value if the given date is on or before the first date in the calendar

        Returns
        -------
        datetime.date
            the most recent date strictly before date

        Raises
        ------
        KeyError
            if there is no date strictly before the given one, and no default is given

        Examples
        --------
        >>> calendar = Calendar(
        ...     [datetime.date(2020, 1, day) for day in (2, 3, 6, 7)]
        ... )
        >>> calendar.lb(datetime.date(2020, 1, 6))
        datetime.date(2020, 1, 3)

        See Also
        --------
        :meth:`Calendar.asof <doubledate.Calendar.asof>`
            date on or before (after) another
        :meth:`Calendar.fa <doubledate.Calendar.fa>`
            date strictly after another
        :meth:`Calendar.snap <doubledate.Calendar.snap>`
            align on another calendar
        """
        if isinstance(date, collections.abc.Iterable):
            return [self.lb(d, default=default) for d in date]

        if len(self) == 0 or date <= self[0]:
            if default == constants.RAISE:
                raise KeyError(
                    f"Out-of-range error: {date} is on or before the first date in the calendar"
                )
            return default
        return self[self.__dates__.bisect_left(date) - 1]

    @overload
    def asof(self, date: datetime.date, side: str = ...) -> datetime.date: ...

    @overload
    def asof(self, date: datetime.date, side: str, default: T) -> datetime.date | T: ...

    @overload
    def asof(
        self, date: datetime.date, side: str = ..., *, default: T
    ) -> datetime.date | T: ...

    @overload
    def asof(
        self, date: Iterable[datetime.date], side: str = ...
    ) -> list[datetime.date]: ...

    @overload
    def asof(
        self, date: Iterable[datetime.date], side: str, default: T
    ) -> list[datetime.date | T]: ...

    @overload
    def asof(
        self, date: Iterable[datetime.date], side: str = ..., *, default: T
    ) -> list[datetime.date | T]: ...

    def asof(
        self,
        date: datetime.date | Iterable[datetime.date],
        side: str = "left",
        default: Any = constants.RAISE,
    ) -> Any:
        """
        Returns the date if the date is in the calendar, or the last (first) date before
        (after) that.

        Parameters
        ----------
        date : datetime.date
            the lookup date
        side : {:code:`"left"`, :code:`"right"`}, optional
            direction to search if date is not in calendar
        default : optional
            default value if the given date is strictly before (after)
            the first (last) date in the calendar

        Returns
        -------
        datetime.date
            the last (first) date on or before (after) date

        Raises
        ------
        KeyError
            if date is before (after) the first (last) date
            in the calendar, and no default is provided
        ValueError
            if side is not recognised and the date is not in the calendar

        Examples
        --------

        .. code-block::

            >>> import datetime

            >>> calendar = Calendar([
            ...     datetime.date(2020, 1, 20),
            ...     datetime.date(2020, 4, 28)
            ... ])

            >>> calendar.asof(datetime.date(2020, 1, 20))
            datetime.date(2020, 1, 20)

            >>> calendar.asof(datetime.date(2020, 2, 15))
            datetime.date(2020, 1, 20)

            >>> calendar.asof(datetime.date(2020, 2, 15), side="right")
            datetime.date(2020, 4, 28)

            >>> calendar.asof(datetime.date(2020, 1, 1))
            Traceback (most recent call last):
            ...
            KeyError: 'Out-of-range error: 2020-01-01 is on or before the first date in the calendar'

            >>> calendar.asof(datetime.date(2020, 1, 1), default=None) is None
            True

        See Also
        --------
        :meth:`Calendar.lb <doubledate.Calendar.lb>`
            date strictly before another
        :meth:`Calendar.fa <doubledate.Calendar.fa>`
            date strictly after another
        :meth:`Calendar.snap <doubledate.Calendar.snap>`
            align on another calendar
        """
        if isinstance(date, collections.abc.Iterable):
            return [self.asof(d, side=side, default=default) for d in date]

        if date in self:
            return date
        if side == "left":
            return self.lb(date, default=default)
        if side == "right":
            return self.fa(date, default=default)
        raise ValueError(f"side should be one of 'left' or 'right', {side} given")

    def snap(
        self, other: Iterable[datetime.date], fallback: str = "drop"
    ) -> "Calendar":
        """
        Combines this calendar with other, such as:

            - Dates in both calendars are kept
            - Dates in this calendar but not in other are either dropped or
              replaced with either the first previous or following date in other

        Parameters
        ------------
        other : iterable
            other calendar
        fallback : {:code:`"drop"`, :code:`"previous"`, :code:`"ffill"`, :code:`"last"`, :code:`"next"`, :code:`"bfill"`, :code:`"following"`}, optional
            what to do with a date which is not in other: :code:`"drop"` it (default), or replace
            it with the previous (:code:`"previous"`, :code:`"ffill"` or :code:`"last"`) or following (:code:`"next"`,
            :code:`"bfill"` or :code:`"following"`) date in other

        Returns
        -------
        Calendar

        Raises
        ------
        ValueError
            if fallback is not recognised
        KeyError
            if other has no previous (following) date to fall back to

        Examples
        --------
        >>> calendar = Calendar(
        ...     [datetime.date(2020, 1, day) for day in (2, 3, 6, 7)]
        ... )
        >>> other = [datetime.date(2020, 1, 1), datetime.date(2020, 1, 6)]
        >>> calendar.snap(other).dates
        [datetime.date(2020, 1, 6)]
        >>> calendar.snap(other, fallback="previous").dates
        [datetime.date(2020, 1, 1), datetime.date(2020, 1, 6)]

        See Also
        --------
        :meth:`Calendar.asof <doubledate.Calendar.asof>`
            date on or before (after) another
        :meth:`Calendar.lb <doubledate.Calendar.lb>`
            date strictly before another
        :meth:`Calendar.fa <doubledate.Calendar.fa>`
            date strictly after another
        """
        if fallback not in [
            "drop",
            "last",
            "previous",
            "ffill",
            "next",
            "bfill",
            "following",
        ]:
            raise ValueError("fallback should be one of 'drop', 'previous' or 'next'")
        filtered, other = [], Calendar(other)
        for date in self:
            if date in other:
                filtered.append(date)
            else:
                if fallback == "drop":
                    pass
                elif fallback in ["last", "previous", "ffill"]:
                    filtered.append(other.lb(date))
                else:  # "next", "bfill" or "following"
                    filtered.append(other.fa(date))
        return Calendar(filtered)

    @overload
    def apply(self, func: Callable[[datetime.date], datetime.date]) -> "Calendar": ...

    @overload
    def apply(self, func: Callable[[datetime.date], T]) -> "Calendar | list[T]": ...

    def apply(self, func: Callable[[datetime.date], Any]) -> "Calendar | list[Any]":
        """
        Passes all the dates in the calendar to the function. If all mapped values are
        datetime.date objects, the function returns a new calendar; else it returns a
        new list.

        Parameters
        ----------
        func : callable
            callback function

        Returns
        ------------
        mapped : Calendar | List
            the mapped values

        See Also
        --------
        :meth:`Calendar.pipe <doubledate.Calendar.pipe>`
            apply a function to the calendar
        :meth:`Collection.apply <doubledate.calendar.Collection.apply>`
            apply a function to each period
        """
        if not callable(func):
            raise ValueError("Expected func to be a callable function")
        mapped = [func(date) for date in self]
        if all([isinstance(m, datetime.date) for m in mapped]):
            return Calendar(mapped)
        return mapped

    def som(self, date: datetime.date) -> datetime.date:
        """
        Returns the first open day of the month given the date.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the start of the month

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.eom <doubledate.Calendar.eom>`
            last open day of the month
        :func:`doubledate.som`
            start of the month
        """
        for i in range(self.index(date), -1, -1):
            if self[i].month == date.month and self[i].year == date.year:
                continue
            return self[i + 1]
        return self[i]

    def eom(self, date: datetime.date) -> datetime.date:
        """
        Returns the last open day of the month given the date.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the end of the month

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.som <doubledate.Calendar.som>`
            first open day of the month
        :func:`doubledate.eom`
            end of the month
        """
        for i in range(self.index(date), len(self)):
            if self[i].month == date.month and self[i].year == date.year:
                continue
            return self[i - 1]
        return self[i]

    def soq(self, date: datetime.date) -> datetime.date:
        """
        Returns the first open day of the quarter given the date.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the start of the quarter

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.eoq <doubledate.Calendar.eoq>`
            last open day of the quarter
        :func:`doubledate.soq`
            start of the quarter
        """
        for i in range(self.index(date), -1, -1):
            if (
                utils.quarter(self[i]) == utils.quarter(date)
                and self[i].year == date.year
            ):
                continue
            return self[i + 1]
        return self[i]

    def eoq(self, date: datetime.date) -> datetime.date:
        """
        Returns the last open date of the quarter.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the end of quarter

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.soq <doubledate.Calendar.soq>`
            first open day of the quarter
        :func:`doubledate.eoq`
            end of the quarter
        """
        for i in range(self.index(date), len(self)):
            if (
                utils.quarter(self[i]) == utils.quarter(date)
                and self[i].year == date.year
            ):
                continue
            return self[i - 1]
        return self[i]

    def sot(self, date: datetime.date) -> datetime.date:
        """
        Returns the first open day of the trimester given the date.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the start of trimester

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.eot <doubledate.Calendar.eot>`
            last open day of the trimester
        :func:`doubledate.sot`
            start of the trimester
        """
        for i in range(self.index(date), -1, -1):
            if (
                utils.trimester(self[i]) == utils.trimester(date)
                and self[i].year == date.year
            ):
                continue
            return self[i + 1]
        return self[i]

    def eot(self, date: datetime.date) -> datetime.date:
        """
        Returns the last open date of the trimester.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the end of trimester

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.sot <doubledate.Calendar.sot>`
            first open day of the trimester
        :func:`doubledate.eot`
            end of the trimester
        """
        for i in range(self.index(date), len(self)):
            if (
                utils.trimester(self[i]) == utils.trimester(date)
                and self[i].year == date.year
            ):
                continue
            return self[i - 1]
        return self[i]

    def sos(self, date: datetime.date) -> datetime.date:
        """
        Returns the first open day of the semester given the date.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the start of semester

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.eos <doubledate.Calendar.eos>`
            last open day of the semester
        :func:`doubledate.sos`
            start of the semester
        """
        for i in range(self.index(date), -1, -1):
            if (
                utils.semester(self[i]) == utils.semester(date)
                and self[i].year == date.year
            ):
                continue
            return self[i + 1]
        return self[i]

    def eos(self, date: datetime.date) -> datetime.date:
        """
        Returns the last open date of the semester.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the end of semester

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.sos <doubledate.Calendar.sos>`
            first open day of the semester
        :func:`doubledate.eos`
            end of the semester
        """
        for i in range(self.index(date), len(self)):
            if (
                utils.semester(self[i]) == utils.semester(date)
                and self[i].year == date.year
            ):
                continue
            return self[i - 1]
        return self[i]

    def soy(self, date: datetime.date) -> datetime.date:
        """
        Returns the first open day of the year given the date.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the start of year

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.eoy <doubledate.Calendar.eoy>`
            last open day of the year
        :func:`doubledate.soy`
            start of the year
        """
        for i in range(self.index(date), -1, -1):
            if self[i].year == date.year:
                continue
            return self[i + 1]
        return self[i]

    def eoy(self, date: datetime.date) -> datetime.date:
        """
        Returns the last open date of the year.

        Parameters
        ----------
        date : datetime.date
            the date from which to compute the end of year

        Returns
        -------
        datetime.date

        Raises
        ------
        ValueError
            if the date is not in the calendar

        See Also
        --------
        :meth:`Calendar.soy <doubledate.Calendar.soy>`
            first open day of the year
        :func:`doubledate.eoy`
            end of the year
        """
        for i in range(self.index(date), len(self)):
            if self[i].year == date.year:
                continue
            return self[i - 1]
        return self[i]

    def pipe(self, callable: Callable[["Calendar"], T]) -> T:
        """
        Returns the result from the callable on self.

        Parameters
        ----------
        callable : callable
            a function or callable that accepts a Calendar object
            as unique argument

        Returns
        -------
        object
            whatever the callable returns

        Examples
        --------
        >>> calendar = dtwo.Calendar([dtwo.date(2020, 1, 1), dtwo.date(2020, 1, 2)])
        >>> calendar.pipe(len)
        2

        See Also
        --------
        :meth:`Calendar.apply <doubledate.Calendar.apply>`
            apply a function to each date
        :meth:`Collection.apply <doubledate.calendar.Collection.apply>`
            apply a function to each period
        """
        return callable(self)


class Collection:
    """
    Collection of calendars.

    Collections are normally generated from splitting a Calendar in several periods
    via resampling or grouping.

    Examples
    --------
    .. code-block::

        >>> import datetime
        >>> import doubledate as dtwo

        >>> holidays = [
        ...     datetime.date(2022, 1, 17),
        ...     datetime.date(2022, 5, 30),
        ...     datetime.date(2022, 6, 4),
        ...     datetime.date(2022, 9, 5),
        ...     datetime.date(2022, 11, 11),
        ...     datetime.date(2022, 12, 24),
        ...     datetime.date(2022, 12, 26)
        ... ]

        >>> calendar = dtwo.Calendar(holidays).inverse().weekdays()
        >>> calendar
        <Calendar: 241 dates from 2022-01-18 to 2022-12-23>

        >>> calendar.resample("M") #split the calendar by month
        <Collection: 12 calendars>

        >>> calendar.resample("M").nth(10, base=1) #get the 10th business day each month
        <Calendar: 12 dates from 2022-01-31 to 2022-12-14>

    See Also
    --------
    :class:`~doubledate.Calendar`
        immutable set of dates
    :class:`~doubledate.BD`
        business day of each period
    """

    def __init__(self, calendars: Iterable[Calendar]) -> None:
        """
        Parameters
        ----------
        calendars : iterable
            list of Calendar instances
        """
        calendars = list(calendars)
        if not all([isinstance(calendar, Calendar) for calendar in calendars]):
            raise TypeError("Expected a list of calendar objects")
        self.calendars: list[Calendar] = calendars

    def first(self, onerror: OnError = constants.RAISE) -> Calendar:
        """
        Returns a calendar with the first date each period in the collection.

        Allowed values for the onerror parameter:
            - :code:`"skip"` to skip empty calendars
            - :code:`"raise"` (default) to raise an error
            - :code:`"drop"`, same as :code:`"skip"`
            - :code:`"first"` or :code:`"last"` to fall back to the period's first or last date
            - a callable, which receives the period's calendar and returns a date

        Parameters
        ----------
        onerror : {:code:`"raise"`, :code:`"skip"`, :code:`"drop"`, :code:`"first"`, :code:`"last"`} or callable, optional
            handling policy for empty calendars

        Returns
        -------
        Calendar

        Raises
        ------
        IndexError
            if :code:`onerror` is :code:`"raise"` (default) and a period has no such date

        See Also
        --------
        :meth:`Collection.last <doubledate.calendar.Collection.last>`
            last date of each period
        :meth:`Collection.nth <doubledate.calendar.Collection.nth>`
            nth date of each period
        """
        return self.apply(lambda period: period[0], onerror=onerror).combine()

    def last(self, onerror: OnError = constants.RAISE) -> Calendar:
        """
        Returns a calendar with the last date each period in the collection.

        Allowed values for the onerror parameter:
            - :code:`"skip"` to skip empty calendars
            - :code:`"raise"` (default) to raise an error
            - :code:`"drop"`, same as :code:`"skip"`
            - :code:`"first"` or :code:`"last"` to fall back to the period's first or last date
            - a callable, which receives the period's calendar and returns a date

        Parameters
        ----------
        onerror : {:code:`"raise"`, :code:`"skip"`, :code:`"drop"`, :code:`"first"`, :code:`"last"`} or callable, optional
            handling policy for empty calendars

        Returns
        -------
        Calendar

        Raises
        ------
        IndexError
            if :code:`onerror` is :code:`"raise"` (default) and a period has no such date

        See Also
        --------
        :meth:`Collection.first <doubledate.calendar.Collection.first>`
            first date of each period
        :meth:`Collection.nth <doubledate.calendar.Collection.nth>`
            nth date of each period
        """
        return self.apply(lambda period: period[-1], onerror=onerror).combine()

    def nth(
        self,
        index: int | slice,
        *,
        base: int = 0,
        onerror: OnError = constants.RAISE,
    ) -> Calendar:
        """
        Returns a calendar with the nth date each period from the collection.

        Allowed values for the onerror parameter:
            - :code:`"skip"` to skip periods where the nth business day is not defined
            - :code:`"first"` to fall back to the first date in the period when the nth
              business day is not defined
            - :code:`"last"` to fall back to the last date in the period when the nth
              business day is not defined
            - :code:`"raise"` (default) to raise an error if the nth business day is not defined
            - :code:`"drop"`, same as :code:`"skip"`
            - a callable, which receives the period's calendar and returns a date

        Parameters
        ----------
        index : int, slice
            the index or range of indices
        base : {:code:`0`, :code:`1`}, optional
            whether indices are 0 or 1 based
        onerror : {:code:`"raise"`, :code:`"skip"`, :code:`"drop"`, :code:`"first"`, :code:`"last"`} or callable, optional
            handling policy for periods the nth business day is not defined

        Returns
        -------
        Calendar

        Raises
        ------
        IndexError
            if :code:`onerror` is :code:`"raise"` (default) and a period has no such date

        See Also
        --------
        :meth:`Collection.first <doubledate.calendar.Collection.first>`
            first date of each period
        :meth:`Collection.last <doubledate.calendar.Collection.last>`
            last date of each period
        """
        if isinstance(index, slice):
            if isinstance(index.start, numbers.Integral):
                index = slice(index.start - base, index.stop, index.step)
            if isinstance(index.stop, numbers.Integral):
                index = slice(index.start, index.stop - base, index.step)
            return self.apply(
                lambda calendar: calendar[index], onerror=onerror
            ).combine()

        return self.apply(
            lambda period: period[index - base], onerror=onerror
        ).combine()

    def __repr__(self) -> str:
        """
        Returns repr(self): the number of calendars.
        """
        noun = "calendar" if len(self) == 1 else "calendars"
        return f"<Collection: {len(self)} {noun}>"

    @overload
    def __getitem__(self, value: int) -> Calendar: ...

    @overload
    def __getitem__(self, value: slice) -> list[Calendar]: ...

    def __getitem__(self, value: int | slice) -> Calendar | list[Calendar]:
        """
        Get calendar by index.

        Returns
        -------
        Calendar
        """
        return self.calendars[value]

    def index(self, value: datetime.date | Calendar) -> int:
        """
        Returns the 0-based index of the calendar, or 0-based index of the calendar
        containing the date.

        Parameters
        ----------
        value : datetime.date, Calendar
            the calendar to look up, or a date contained in one of the calendars

        Raises
        ------
        IndexError
            if the date is not in any of the calendars
        ValueError
            if the calendar is not in the collection

        Returns
        -------
        int

        See Also
        --------
        :meth:`Calendar.index <doubledate.Calendar.index>`
            position of a date
        """
        if isinstance(value, datetime.date):
            for i, calendar in enumerate(self.calendars):
                if value in calendar:
                    return i
            raise IndexError(f"{value} is not in any of the calendars")

        if isinstance(value, Calendar):
            return self.calendars.index(value)

        raise ValueError(
            f"Expected value to be datetime.date or Calendar, received {type(value).__name__}"
        )

    def __contains__(self, value: object) -> bool:
        """
        Returns :code:`True` if one of the calendars contains the given date.

        Returns
        -------
        bool
        """
        if isinstance(value, Calendar):
            return value in self.calendars

        if isinstance(value, datetime.date):
            for calendar in self.calendars:
                if value in calendar:
                    return True
            return False

        raise ValueError(
            f"Expected value to be datetime.date or Calendar, received {type(value).__name__}"
        )

    def apply(
        self, func: Callable[[Calendar], Any], onerror: OnError = constants.RAISE
    ) -> "Collection":
        """
        Applies a function to each calendar.

        Parameters
        ----------
        func : callable
            function receiving each calendar and returning a date, a list of dates
            or a Calendar
        onerror : {:code:`"raise"`, :code:`"skip"`, :code:`"drop"`, :code:`"first"`, :code:`"last"`} or callable, optional
            handling policy when :code:`func` raises: :code:`"raise"` (default), :code:`"skip"`
            (or :code:`"drop"`), :code:`"first"`, :code:`"last"`, or a callable receiving the calendar and
            returning a date

        Returns
        -------
        Collection

        Raises
        ------
        ValueError
            if func is not callable, or returns something else than a date, a list of
            dates or a Calendar

        See Also
        --------
        :meth:`Calendar.apply <doubledate.Calendar.apply>`
            apply a function to each date
        :meth:`Calendar.pipe <doubledate.Calendar.pipe>`
            apply a function to the calendar
        :meth:`Collection.filter <doubledate.calendar.Collection.filter>`
            keep the periods matching a criterion
        :meth:`Collection.combine <doubledate.calendar.Collection.combine>`
            merge into one calendar
        """
        if not callable(func):
            raise ValueError("Expected func to be a callable function")

        dates = []
        for calendar in self.calendars:
            try:
                dates.append(func(calendar))
            except Exception as e:
                if onerror == constants.RAISE:
                    raise e
                elif onerror == "skip" or onerror == "drop":
                    pass
                elif onerror == "first":
                    dates.append(calendar[0])
                elif onerror == "last":
                    dates.append(calendar[-1])
                elif callable(onerror):
                    dates.append(onerror(calendar))
                else:
                    raise ValueError(
                        "Expected onerror to be one of 'raise', 'skip', 'first', 'last' or a callable"
                    ) from e

        for i, value in enumerate(dates):
            if isinstance(value, datetime.date):
                dates[i] = Calendar([value])
            elif isinstance(value, (list, tuple)):
                dates[i] = Calendar(value)
            elif isinstance(value, Calendar):
                pass
            else:
                raise ValueError(
                    "mapped values must be a datetime, a list thereof or a Calendar"
                )

        return Collection(dates)

    def combine(self) -> Calendar:
        """
        Combines the calendars of the collection back into a single Calendar object.

        Returns
        -------
        Calendar

        See Also
        --------
        :meth:`Collection.apply <doubledate.calendar.Collection.apply>`
            apply a function to each period
        :meth:`Collection.filter <doubledate.calendar.Collection.filter>`
            keep the periods matching a criterion
        """
        return Calendar([]).union(*self.calendars)

    def filter(self, func: Callable[[Calendar], Any]) -> "Collection":
        """
        Filters out calendars from the collection.

        Parameters
        ----------
        func : callable
            filtering function

        Returns
        -------
        Collection

        See Also
        --------
        :meth:`Collection.apply <doubledate.calendar.Collection.apply>`
            apply a function to each period
        :meth:`Collection.combine <doubledate.calendar.Collection.combine>`
            merge into one calendar
        """
        if not callable(func):
            raise ValueError("Expected func to be a callable function")
        return Collection([cal for cal in self.calendars if func(cal)])

    def __len__(self) -> int:
        """
        Returns the number of calendars.

        Returns
        -------
        int
        """
        return len(self.calendars)

    def __iter__(self) -> Iterator[Calendar]:
        """
        Iterate over each calendar in the collection.
        """
        return iter(self.calendars)
