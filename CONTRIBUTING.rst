Contributing
============

Bug reports and pull requests are welcome on
`GitHub <https://github.com/dschenck/doubledate>`_.

Setup
-----

With `uv <https://docs.astral.sh/uv/>`_, this creates a ``.venv`` with doubledate
(editable) and the development tools pinned in ``uv.lock``:

::

    $ uv sync

With pip (25.1 or later), install the ``dev`` dependency group instead:

::

    $ python -m pip install -e . --group dev

The commands below assume the environment is active; with uv, you can also prefix
them with ``uv run``.

Tests
-----

::

    $ coverage run -m pytest
    $ coverage report

Every line and branch must be covered. The examples in the docstrings and in the
documentation run as tests (``tests/test_docs.py``). Name a test file after the
module it tests, for example ``tests/test_utils.py``.

Formatting, linting and typing
------------------------------

::

    $ ruff format
    $ ruff check
    $ mypy

Public functions are fully annotated.

Docstrings
----------

Docstrings follow the NumPy convention (``Parameters``, ``Returns``, ``Examples``,
underlined with dashes), with no blank line between parameter entries.

Documentation
-------------

::

    $ python -m pip install -r docs/requirements.txt .
    $ sphinx-build -W -b html docs docs/_build/html

The documentation is built with Python 3.13, and warnings fail the build.

Changes
-------

Describe any change users can notice in ``docs/source/changelog.rst``, under
"Unreleased".
