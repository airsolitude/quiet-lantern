"""Displayed probabilities are estimates: never 0 % or 100 %."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from report_text import pct_en, pct_fa  # noqa: E402


def test_ends_never_read_as_certain():
    assert pct_en(100) == "over 99%" and pct_fa(100) == "بیش از ۹۹٪"
    assert pct_en(0) == "under 1%" and pct_fa(0) == "کمتر از ۱٪"
    assert pct_en(99) == "99%" and pct_en(1) == "1%" and pct_fa(57) == "۵۷٪"
