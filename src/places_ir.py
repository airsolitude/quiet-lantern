"""Iranian cities with approximate centroids, used to place short reports that name only a city.

(en, fa, lat, lon, province). Persian names are written as escapes. Extra spellings in ALIASES.
Centroids are city centres to about 1-2 km; a report is never placed more precisely than its city.
"""

def _u(s):
    return s.encode("ascii").decode("unicode_escape")


CITIES = [
    ("Tehran", r"\u062a\u0647\u0631\u0627\u0646", 35.6892, 51.3890, "Tehran"),
    ("Karaj", r"\u06a9\u0631\u062c", 35.8400, 50.9391, "Alborz"),
    ("Mashhad", r"\u0645\u0634\u0647\u062f", 36.2970, 59.6062, "Razavi Khorasan"),
    ("Neyshabur", r"\u0646\u06cc\u0634\u0627\u0628\u0648\u0631", 36.2133, 58.7958, "Razavi Khorasan"),
    ("Sabzevar", r"\u0633\u0628\u0632\u0648\u0627\u0631", 36.2126, 57.6819, "Razavi Khorasan"),
    ("Torbat-e Heydarieh", r"\u062a\u0631\u0628\u062a \u062d\u06cc\u062f\u0631\u06cc\u0647", 35.2740, 59.2195, "Razavi Khorasan"),
    ("Quchan", r"\u0642\u0648\u0686\u0627\u0646", 37.1060, 58.5095, "Razavi Khorasan"),
    ("Isfahan", r"\u0627\u0635\u0641\u0647\u0627\u0646", 32.6546, 51.6680, "Isfahan"),
    ("Kashan", r"\u06a9\u0627\u0634\u0627\u0646", 33.9850, 51.4100, "Isfahan"),
    ("Najafabad", r"\u0646\u062c\u0641\u200c\u0622\u0628\u0627\u062f", 32.6342, 51.3668, "Isfahan"),
    ("Shahin Shahr", r"\u0634\u0627\u0647\u06cc\u0646\u200c\u0634\u0647\u0631", 32.8628, 51.5530, "Isfahan"),
    ("Natanz", r"\u0646\u0637\u0646\u0632", 33.5133, 51.9160, "Isfahan"),
    ("Shiraz", r"\u0634\u06cc\u0631\u0627\u0632", 29.5918, 52.5837, "Fars"),
    ("Marvdasht", r"\u0645\u0631\u0648\u062f\u0634\u062a", 29.8742, 52.8025, "Fars"),
    ("Tabriz", r"\u062a\u0628\u0631\u06cc\u0632", 38.0800, 46.2919, "East Azerbaijan"),
    ("Maragheh", r"\u0645\u0631\u0627\u063a\u0647", 37.3917, 46.2397, "East Azerbaijan"),
    ("Urmia", r"\u0627\u0631\u0648\u0645\u06cc\u0647", 37.5527, 45.0761, "West Azerbaijan"),
    ("Khoy", r"\u062e\u0648\u06cc", 38.5503, 44.9521, "West Azerbaijan"),
    ("Mahabad", r"\u0645\u0647\u0627\u0628\u0627\u062f", 36.7631, 45.7222, "West Azerbaijan"),
    ("Piranshahr", r"\u067e\u06cc\u0631\u0627\u0646\u0634\u0647\u0631", 36.6941, 45.1413, "West Azerbaijan"),
    ("Ardabil", r"\u0627\u0631\u062f\u0628\u06cc\u0644", 38.2498, 48.2933, "Ardabil"),
    ("Zanjan", r"\u0632\u0646\u062c\u0627\u0646", 36.6736, 48.4787, "Zanjan"),
    ("Abhar", r"\u0627\u0628\u0647\u0631", 36.1468, 49.2180, "Zanjan"),
    ("Qazvin", r"\u0642\u0632\u0648\u06cc\u0646", 36.2688, 50.0041, "Qazvin"),
    ("Takestan", r"\u062a\u0627\u06a9\u0633\u062a\u0627\u0646", 36.0696, 49.6959, "Qazvin"),
    ("Rasht", r"\u0631\u0634\u062a", 37.2808, 49.5832, "Gilan"),
    ("Bandar Anzali", r"\u0627\u0646\u0632\u0644\u06cc", 37.4727, 49.4622, "Gilan"),
    ("Sari", r"\u0633\u0627\u0631\u06cc", 36.5633, 53.0601, "Mazandaran"),
    ("Babol", r"\u0628\u0627\u0628\u0644", 36.5513, 52.6790, "Mazandaran"),
    ("Amol", r"\u0622\u0645\u0644", 36.4696, 52.3507, "Mazandaran"),
    ("Gorgan", r"\u06af\u0631\u06af\u0627\u0646", 36.8427, 54.4439, "Golestan"),
    ("Bojnurd", r"\u0628\u062c\u0646\u0648\u0631\u062f", 37.4747, 57.3290, "North Khorasan"),
    ("Birjand", r"\u0628\u06cc\u0631\u062c\u0646\u062f", 32.8663, 59.2211, "South Khorasan"),
    ("Semnan", r"\u0633\u0645\u0646\u0627\u0646", 35.5729, 53.3971, "Semnan"),
    ("Shahrud", r"\u0634\u0627\u0647\u0631\u0648\u062f", 36.4182, 54.9763, "Semnan"),
    ("Qom", r"\u0642\u0645", 34.6416, 50.8746, "Qom"),
    ("Arak", r"\u0627\u0631\u0627\u06a9", 34.0954, 49.7013, "Markazi"),
    ("Saveh", r"\u0633\u0627\u0648\u0647", 35.0213, 50.3566, "Markazi"),
    ("Hamadan", r"\u0647\u0645\u062f\u0627\u0646", 34.7992, 48.5146, "Hamadan"),
    ("Kermanshah", r"\u06a9\u0631\u0645\u0627\u0646\u0634\u0627\u0647", 34.3142, 47.0650, "Kermanshah"),
    ("Sanandaj", r"\u0633\u0646\u0646\u062f\u062c", 35.3219, 46.9862, "Kurdistan"),
    ("Ilam", r"\u0627\u06cc\u0644\u0627\u0645", 33.6374, 46.4227, "Ilam"),
    ("Khorramabad", r"\u062e\u0631\u0645\u200c\u0622\u0628\u0627\u062f", 33.4878, 48.3558, "Lorestan"),
    ("Borujerd", r"\u0628\u0631\u0648\u062c\u0631\u062f", 33.8973, 48.7516, "Lorestan"),
    ("Ahvaz", r"\u0627\u0647\u0648\u0627\u0632", 31.3183, 48.6706, "Khuzestan"),
    ("Abadan", r"\u0622\u0628\u0627\u062f\u0627\u0646", 30.3473, 48.2934, "Khuzestan"),
    ("Khorramshahr", r"\u062e\u0631\u0645\u0634\u0647\u0631", 30.4397, 48.1664, "Khuzestan"),
    ("Dezful", r"\u062f\u0632\u0641\u0648\u0644", 32.3811, 48.4058, "Khuzestan"),
    ("Andimeshk", r"\u0627\u0646\u062f\u06cc\u0645\u0634\u06a9", 32.4600, 48.3592, "Khuzestan"),
    ("Mahshahr", r"\u0645\u0627\u0647\u0634\u0647\u0631", 30.5589, 49.1981, "Khuzestan"),
    ("Bushehr", r"\u0628\u0648\u0634\u0647\u0631", 28.9234, 50.8203, "Bushehr"),
    ("Asaluyeh", r"\u0639\u0633\u0644\u0648\u06cc\u0647", 27.4761, 52.6075, "Bushehr"),
    ("Kangan", r"\u06a9\u0646\u06af\u0627\u0646", 27.8370, 52.0620, "Bushehr"),
    ("Bandar Abbas", r"\u0628\u0646\u062f\u0631\u0639\u0628\u0627\u0633", 27.1832, 56.2666, "Hormozgan"),
    ("Qeshm", r"\u0642\u0634\u0645", 26.9581, 56.2719, "Hormozgan"),
    ("Kish", r"\u06a9\u06cc\u0634", 26.5578, 54.0194, "Hormozgan"),
    ("Jask", r"\u062c\u0627\u0633\u06a9", 25.6440, 57.7746, "Hormozgan"),
    ("Minab", r"\u0645\u06cc\u0646\u0627\u0628", 27.1467, 57.0801, "Hormozgan"),
    ("Bandar Lengeh", r"\u0644\u0646\u06af\u0647", 26.5579, 54.8807, "Hormozgan"),
    ("Kerman", r"\u06a9\u0631\u0645\u0627\u0646", 30.2839, 57.0834, "Kerman"),
    ("Sirjan", r"\u0633\u06cc\u0631\u062c\u0627\u0646", 29.4520, 55.6814, "Kerman"),
    ("Rafsanjan", r"\u0631\u0641\u0633\u0646\u062c\u0627\u0646", 30.4067, 55.9939, "Kerman"),
    ("Jiroft", r"\u062c\u06cc\u0631\u0641\u062a", 28.6751, 57.7372, "Kerman"),
    ("Yazd", r"\u06cc\u0632\u062f", 31.8974, 54.3569, "Yazd"),
    ("Zahedan", r"\u0632\u0627\u0647\u062f\u0627\u0646", 29.4963, 60.8629, "Sistan and Baluchestan"),
    ("Chabahar", r"\u0686\u0627\u0628\u0647\u0627\u0631", 25.2919, 60.6430, "Sistan and Baluchestan"),
    ("Iranshahr", r"\u0627\u06cc\u0631\u0627\u0646\u0634\u0647\u0631", 27.2025, 60.6848, "Sistan and Baluchestan"),
    ("Shahrekord", r"\u0634\u0647\u0631\u06a9\u0631\u062f", 32.3256, 50.8644, "Chaharmahal and Bakhtiari"),
    ("Yasuj", r"\u06cc\u0627\u0633\u0648\u062c", 30.6682, 51.5880, "Kohgiluyeh and Boyer-Ahmad"),
    ("Eslamshahr", r"\u0627\u0633\u0644\u0627\u0645\u0634\u0647\u0631", 35.5522, 51.2350, "Tehran"),
    ("Shahriar", r"\u0634\u0647\u0631\u06cc\u0627\u0631", 35.6597, 51.0592, "Tehran"),
    ("Varamin", r"\u0648\u0631\u0627\u0645\u06cc\u0646", 35.3242, 51.6457, "Tehran"),
    ("Pakdasht", r"\u067e\u0627\u06a9\u062f\u0634\u062a", 35.4669, 51.6861, "Tehran"),
    ("Damavand", r"\u062f\u0645\u0627\u0648\u0646\u062f", 35.7186, 52.0650, "Tehran"),
    ("Parand", r"\u067e\u0631\u0646\u062f", 35.4780, 50.9400, "Tehran"),
    ("Fardis", r"\u0641\u0631\u062f\u06cc\u0633", 35.7240, 50.9870, "Alborz"),
    ("Hashtgerd", r"\u0647\u0634\u062a\u06af\u0631\u062f", 35.9619, 50.6800, "Alborz"),
]
CITIES = [(en, _u(fa), lat, lon, prov) for en, fa, lat, lon, prov in CITIES]

# Other spellings readers use -> English key
ALIASES = {
    _u(r"\u0628\u0646\u062f\u0631 \u0639\u0628\u0627\u0633"): "Bandar Abbas",
    _u(r"\u0646\u06cc\u0634\u0627\u0628\u0648\u0631"): "Neyshabur",
    _u(r"\u0646\u062c\u0641 \u0622\u0628\u0627\u062f"): "Najafabad",
    _u(r"\u0634\u0627\u0647\u06cc\u0646 \u0634\u0647\u0631"): "Shahin Shahr",
    _u(r"\u062e\u0631\u0645 \u0622\u0628\u0627\u062f"): "Khorramabad",
    _u(r"\u0627\u0635\u0641\u0647\u0648\u0646"): "Isfahan",
    _u(r"\u0627\u0644\u0628\u0631\u0632"): "Karaj",  # Alborz province, placed at its capital
    "Esfahan": "Isfahan", "Ahwaz": "Ahvaz", "Nishapur": "Neyshabur", "Orumiyeh": "Urmia",
}
BY_EN = {c[0]: c for c in CITIES}


def names():
    """(spelling, english key) pairs, longest spelling first so "Bandar Abbas" wins over shorter names."""
    out = [(c[1], c[0]) for c in CITIES] + [(c[0], c[0]) for c in CITIES] + list(ALIASES.items())
    return sorted(out, key=lambda x: -len(x[0]))
