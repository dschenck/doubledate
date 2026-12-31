Contributing
============

Contributions are welcome on `GitHub <https://github.com/dschenck/doubledate>`_:
bug reports, fixes, documentation and tests. For anything that adds or changes
functionality, please open an issue first so that it can be discussed. To report a
security vulnerability, do not open an issue: follow the
`security policy <https://github.com/dschenck/doubledate/blob/main/SECURITY.md>`_.

Setup
-----

With `uv <https://docs.astral.sh/uv/>`_, this creates a :code:`.venv` with doubledate
(editable) and the development tools pinned in :code:`uv.lock`:

::

    $ uv sync

With pip (25.1 or later), install the :code:`dev` dependency group instead:

::

    $ python -m pip install -e . --group dev

The commands below assume the environment is active; with uv, you can also prefix
them with :code:`uv run`.

Please run the checks below before opening a pull request: continuous integration
runs them all. Tool versions are pinned (in :code:`pyproject.toml`, and in
:code:`docs/requirements.txt` for the documentation), so that a new release cannot break
unrelated pull requests. To upgrade a tool, change its pin and fix what it reports in
the same pull request.

Tests
-----

::

    $ coverage run -m pytest
    $ coverage report

New behaviour needs tests, and so does a bug fix. Every line and branch must be covered. The examples in the docstrings and in the
documentation run as tests (:code:`tests/test_docs.py`). Name a test file after the
module it tests, for example :code:`tests/test_utils.py`.

Formatting, linting and typing
------------------------------

::

    $ ruff format
    $ ruff check
    $ mypy

Public functions are fully annotated.

Code
----

- The package supports Python 3.11 to 3.15: do not use syntax or standard library
  features newer than 3.11.
- The only runtime dependencies are :code:`python-dateutil` and :code:`sortedcontainers`.
  Please discuss a new one in an issue first.

Docstrings
----------

Docstrings follow the NumPy convention (:code:`Parameters`, :code:`Returns`, :code:`Examples`,
underlined with dashes), with no blank line between parameter entries.
Write constants and other inline code with the :code:`:code:` role, not backticks alone,
for example :code:`"MON"` or :code:`None`.

Documentation
-------------

::

    $ python -m pip install -r docs/requirements.txt .
    $ sphinx-build -W -b html docs docs/_build/html

The documentation is built with Python 3.13, and warnings fail the build.

Changes
-------

Describe any change users can notice in :code:`docs/source/changelog.rst`, under
"Unreleased". Documentation, test and tooling changes do not need an entry.

Releasing
---------

For maintainers.

1. In a pull request, bump :code:`__version__` in :code:`doubledate/__init__.py` and turn the
   "Unreleased" section of the changelog into a dated section for that version. While the version is below 1.0, new functionality
   and breaking changes bump the minor version, and fixes bump the patch version.
2. Once it is merged, publish a GitHub release with the tag :code:`vX.Y.Z` and the title
   :code:`Version X.Y.Z`, using the changelog entries as notes. The publishing workflow builds, tests and uploads the package
   to PyPI through trusted publishing.
3. Check that the workflow succeeded and that PyPI shows both the wheel and the sdist.
