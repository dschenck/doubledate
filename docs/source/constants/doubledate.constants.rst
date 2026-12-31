Constants
=====================================

doubledate exposes a few constants for frequencies and weekdays, which can be used
instead of the equivalent strings and integers.

Frequencies
-------------------------
Accepted by functions such as :code:`floor`, :code:`ceil` and :code:`dayof`, and by
:code:`Calendar.groupby` / :code:`Calendar.resample`.

==========  =======  =======================
Constant    Value    Frequency
==========  =======  =======================
``dtwo.Y``  ``"Y"``  year
``dtwo.H``  ``"H"``  semester (half year)
``dtwo.T``  ``"T"``  trimester (four months)
``dtwo.Q``  ``"Q"``  quarter
``dtwo.M``  ``"M"``  month
``dtwo.W``  ``"W"``  week
==========  =======  =======================

.. warning::

    :code:`Calendar.create` is the exception: there ``"H"`` (``dtwo.H``) means
    **hourly**.

Weekdays
-------------------------
Weekdays follow Python's :code:`datetime.date.weekday` convention: Monday is 0 and
Sunday is 6.

============  =====
Constant      Value
============  =====
``dtwo.MON``  ``0``
``dtwo.TUE``  ``1``
``dtwo.WED``  ``2``
``dtwo.THU``  ``3``
``dtwo.FRI``  ``4``
``dtwo.SAT``  ``5``
``dtwo.SUN``  ``6``
============  =====

``dtwo.WEEKDAYS`` maps the weekday names to these integers:

.. code-block::

    >>> import doubledate as dtwo

    >>> dtwo.WEEKDAYS
    {'MON': 0, 'TUE': 1, 'WED': 2, 'THU': 3, 'FRI': 4, 'SAT': 5, 'SUN': 6}

    >>> dtwo.last(dtwo.FRI, asof=dtwo.date(2020, 1, 15))
    datetime.date(2020, 1, 10)

Date limits
-------------------------
``dtwo.MINYEAR`` (1) and ``dtwo.MAXYEAR`` (9999) are aliases for
:code:`datetime.MINYEAR` and :code:`datetime.MAXYEAR`.
