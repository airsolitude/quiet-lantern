"""The republishing policy (src/policy.py), tested through its two questions.
Run: python tests/test_policy.py (or pytest). Non-ASCII terms are written as escapes."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from policy import withheld_report, withheld_story  # noqa: E402

EXPLOSION_FA = "\u0627\u0646\u0641\u062c\u0627\u0631 \u0634\u0646\u06cc\u062f\u0647 \u0634\u062f"   # an explosion was heard
SHIP_OFF_RADAR_FA = "\u06a9\u0634\u062a\u06cc \u0627\u0632 \u0631\u0627\u062f\u0627\u0631 \u062e\u0627\u0631\u062c \u0634\u062f"  # a ship went off radar
RADAR_FA = "\u0631\u0627\u062f\u0627\u0631"


def test_reports():
    assert not withheld_report("Explosion heard in the east of the city", EXPLOSION_FA)
    assert not withheld_report("Earthquake of magnitude 4.1", None, "")
    assert withheld_report("Convoy seen on the highway")
    assert withheld_report("Air defence active over the city")
    assert withheld_report(None, RADAR_FA)
    # Shipping: a harmless phrase is set aside, other terms still apply
    assert not withheld_report("Tanker went off radar near the port")
    assert not withheld_report(SHIP_OFF_RADAR_FA)
    assert withheld_report("Tanker went off radar near the naval base")


def test_stories():
    assert not withheld_story("Talks on the nuclear file resume in Oman", "")
    assert not withheld_story(None, "")
    assert withheld_story("Ceasefire holds", "Troops moved to the border")
    assert withheld_story("Rally planned in the capital") is False  # rallies are a report rule only
    assert withheld_story("Several people detained")


if __name__ == "__main__":
    test_reports()
    test_stories()
    print("policy: all checks passed")
