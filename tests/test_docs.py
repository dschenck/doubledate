"""
Runs the examples of the README, the documentation index and the docstrings.
"""

import doctest
import importlib
import pathlib
import re

import pytest

import doubledate as dtwo

ROOT = pathlib.Path(__file__).parent.parent
ADDRESS = re.compile(r"0x[0-9a-fA-F]+")  # upper case on Windows


class Checker(doctest.OutputChecker):
    """
    Ignores trailing comments in the expected output and memory addresses.
    """

    def check_output(self, want, got, optionflags):
        want = re.sub(r"[ \t]+#.*", "", want)
        return super().check_output(
            ADDRESS.sub("0x", want), ADDRESS.sub("0x", got), optionflags
        )


def namespace():
    return {
        **vars(dtwo.utils),
        "dtwo": dtwo,
        "BD": dtwo.BD,
        "Calendar": dtwo.Calendar,
        "diem": dtwo.diem,
        "dates": [dtwo.date(2021, 1, 1) + dtwo.timedelta(i) for i in range(365)],
    }


def examples():
    finder = doctest.DocTestFinder()
    for name in ("utils", "calendar", "diem"):
        module = importlib.import_module(f"doubledate.{name}")
        for test in finder.find(module):
            if test.examples:
                yield pytest.param(test.docstring, id=test.name)
    for path in (
        "README.md",
        "docs/index.rst",
        "docs/source/guide.rst",
        "docs/source/behaviour.rst",
    ):
        text = (ROOT / path).read_text(encoding="utf-8")
        if ">>>" in text:
            yield pytest.param(text, id=path)


@pytest.mark.parametrize("text", examples())
def test_examples(text):
    test = doctest.DocTestParser().get_doctest(text, namespace(), "doc", None, 0)
    report = []
    runner = doctest.DocTestRunner(
        checker=Checker(),
        optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE,
    )
    runner.run(test, out=report.append)
    assert not report, "".join(report)
