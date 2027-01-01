"""Telegram news source: only city, kind and time are taken; withheld subjects drop the whole message.
Run: python tests/test_tg_news.py (or pytest). Non-ASCII written as escapes."""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from tg_news import city_of, clusters, extract  # noqa: E402

MASHHAD = "\u0645\u0634\u0647\u062f"
BOOM = "\u0635\u062f\u0627\u06cc \u0627\u0646\u0641\u062c\u0627\u0631"           # sound of an explosion
FORCES = "\u0633\u067e\u0627\u0647"                                       # a withheld word
ABHAR_ZANJAN = "\u0646\u0632\u062f\u06cc\u06a9 \u0627\u0628\u0647\u0631 (\u0632\u0646\u062c\u0627\u0646) " + BOOM


def test_city_and_hint():
    assert city_of(MASHHAD + " " + BOOM) == ["Mashhad"]
    assert city_of(ABHAR_ZANJAN) == ["Abhar"]
    assert city_of("\u0631\u0642\u0645 " + BOOM) == []  # "Qom" inside another word is not a city


def test_extract_and_filter():
    now = datetime(2027, 1, 1, 22, 10, tzinfo=timezone.utc)
    posts = [(1, now, MASHHAD + " " + BOOM + " \u06f1:\u06f3\u06f2\n\n" + MASHHAD + " " + BOOM + " " + FORCES)]
    reps = extract(posts, now - timedelta(hours=24))
    assert len(reps) == 1 and reps[0]["city"] == "Mashhad" and reps[0]["cat"] == "explosion"
    assert reps[0]["t"].startswith("2027-01-01T22:02")  # 01:32 Tehran
    c = clusters(reps)
    assert c[0]["n"] == 1 and "text" not in c[0]


if __name__ == "__main__":
    test_city_and_hint()
    test_extract_and_filter()
    print("ok")
