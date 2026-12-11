"""Offline Kannada -> English for algorithm sentences (no internet needed).

It is not a general translator. It knows the vocabulary of the course (print, assign,
add, if, loop ...) and Kannada case endings (ಗೆ = to, ಅನ್ನು = object, ನಲ್ಲಿ = in,
ರಿಂದ = from/by, ವರೆಗೆ = until, ಗಿಂತ = than, ನ = of) and rebuilds the sentence in the
simple English that codegen.py understands. Variables arrive already protected as VAR_X
and quoted text as QSTR0, QSTR1 ...  Unknown Kannada words that are used as names
(ಬಡ್ಡಿ, ಕೆಲ್ವಿನ್) are transliterated to Latin letters (baddi, kelvin).
"""
from __future__ import annotations

import re
import unicodedata

NUMBERS = {
    "ಸೊನ್ನೆ": 0, "ಶೂನ್ಯ": 0, "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6,
    "ಏಳು": 7, "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10, "ಹನ್ನೊಂದು": 11, "ಹನ್ನೆರಡು": 12,
    "ಹದಿಮೂರು": 13, "ಹದಿನಾಲ್ಕು": 14, "ಹದಿನೈದು": 15, "ಹದಿನಾರು": 16, "ಹದಿನೇಳು": 17,
    "ಹದಿನೆಂಟು": 18, "ಹತ್ತೊಂಬತ್ತು": 19, "ಇಪ್ಪತ್ತು": 20, "ಮೂವತ್ತು": 30, "ನಲವತ್ತು": 40,
    "ಐವತ್ತು": 50, "ಅರವತ್ತು": 60, "ಎಪ್ಪತ್ತು": 70, "ಎಂಬತ್ತು": 80, "ತೊಂಬತ್ತು": 90, "ನೂರು": 100,
    "ಸಾವಿರ": 1000,
}
TENS_PREFIX = {"ಇಪ್ಪತ್ತ": 20, "ಮೂವತ್ತ": 30, "ನಲವತ್ತ": 40, "ಐವತ್ತ": 50, "ಅರವತ್ತ": 60,
               "ಎಪ್ಪತ್ತ": 70, "ಎಂಬತ್ತ": 80, "ತೊಂಬತ್ತ": 90}
UNITS_PREFIX = {"ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8,
                "ಒಂಬತ್ತು": 9, "ೊಂದು": 1, "ೆರಡು": 2, "ೈದು": 5, "ಾರು": 6, "ೇಳು": 7, "ೆಂಟು": 8, "ೊಂಬತ್ತು": 9}
KN_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")

AGGREGATES = {"sum", "total", "difference", "product", "quotient", "remainder", "average", "square",
              "cube", "square root", "length", "type", "data type", "largest", "smallest"}

# stem -> English
WORDS = {
    # verbs
    "ಮುದ್ರಿಸಿ": "@print", "ಮುದ್ರಿಸು": "@print", "ಮುದ್ರಣ": "@print", "ಪ್ರಿಂಟ್": "@print",
    "ತೋರಿಸಿ": "@print", "ತೋರಿಸು": "@print", "ಪ್ರದರ್ಶಿಸಿ": "@print", "ಪ್ರದರ್ಶಿಸು": "@print",
    "ನಿಯೋಜಿಸಿ": "@assign", "ನಿಯೋಜಿಸು": "@assign", "ನಿಯೋಜಿ": "@assign", "ಸಂಗ್ರಹಿಸಿ": "@assign",
    "ಸಂಗ್ರಹಿಸು": "@assign", "ನಿಗದಿಪಡಿಸಿ": "@assign", "ಇರಿಸಿ": "@assign", "ಇಡಿ": "@assign",
    "ಹಾಕಿ": "@assign", "ಉಳಿಸಿ": "@assign", "ಕೊಡಿ": "@assign", "ನೀಡಿ": "@assign", "ಅಸೈನ್": "@assign",
    "ನವೀಕರಿಸಿ": "@assign",
    "ಹೊಂದಿಸಿ": "@set", "ಮಾಡಿ": "", "ಮಾಡು": "",
    "ಸೇರಿಸಿ": "@add", "ಸೇರಿಸು": "@add", "ಕೂಡಿಸಿ": "@add", "ಕೂಡಿಸು": "@add", "ಕೂಡಿ": "@add",
    "ಕೂಡಿರುವ": "@sumof",
    "ಕಳೆಯಿರಿ": "@sub", "ಕಳೆ": "@sub", "ಕಳೆಯು": "@sub", "ಕಳೆದು": "@sub",
    "ಗುಣಿಸಿ": "@mul", "ಗುಣಿಸು": "@mul", "ಭಾಗಿಸಿ": "@div", "ಭಾಗಿಸು": "@div",
    "ತೆಗೆದುಕೊಳ್ಳಿ": "@take", "ತೆಗೆದುಕೊಳ್ಳು": "@take", "ಪಡೆಯಿರಿ": "@take", "ಪಡೆದುಕೊಳ್ಳಿ": "@take",
    "ಪಡೆದು": "@take", "ತೆಗೆದುಕೊಂಡು": "@take", "ಓದಿ": "@take", "ಸ್ವೀಕರಿಸಿ": "@take", "ಕೇಳಿ": "@take",
    "ನಮೂದಿಸಿ": "@take",
    "ಘೋಷಿಸಿ": "@declare", "ಘೋಷಿಸು": "@declare", "ರಚಿಸಿ": "@declare",
    "ಹೆಚ್ಚಿಸಿ": "@inc", "ಕಡಿಮೆಮಾಡಿ": "@dec", "ಪುನರಾವರ್ತಿಸಿ": "@repeat", "ಪುನರಾವರ್ತಿಸು": "@repeat",
    "ನಿಲ್ಲಿಸಿ": "@break", "ಮುರಿಯಿರಿ": "@break", "ಮುಂದುವರಿಸಿ": "@continue",
    "ಲೆಕ್ಕಹಾಕಿ": "@calc", "ಕಂಡುಹಿಡಿಯಿರಿ": "@calc", "ಕಂಡುಹಿಡಿ": "@calc", "ಕಂಡುಹಿಡಿದು": "@calc",
    "ಹುಡುಕಿ": "@calc",
    "ಜಾರಿ": "@loop", "ಜಾರಿಗೊಳಿಸಿ": "@loop", "ಕಾರ್ಯಗತಗೊಳಿಸಿ": "@loop", "ಪ್ರಾರಂಭಿಸಿ": "@loop", "ಶುರು": "@loop",
    # nouns
    "ವೇರಿಯಬಲ್": "variable", "ವೇರಿಯೇಬಲ್": "variable", "ಚರ": "variable", "ವೇರಿಯಬಲ್ಲು": "variable",
    "ಬಳಕೆದಾರ": "user", "ಬಳಕೆದಾರರ": "user", "ಬಳಕೆದಾರರು": "user", "ಯೂಸರ್": "user",
    "ಇನ್ಪುಟ್": "input", "ಆದಾನ": "input", "ಆಧಾನ": "input", "ಆಧನ": "input", "ಒಳಹರಿವು": "input",
    "ಸಂಖ್ಯೆ": "number", "ಸಂಖ್ಯಾ": "number", "ನಂಬರ್": "number", "ಅಂಕೆ": "number",
    "ಮೌಲ್ಯ": "value", "ಮೌಲ್ಯವು": "value", "ಬೆಲೆ": "price", "ಫ್ಲೋಟ್": "float", "ದಶಮಾಂಶ": "float",
    "ಪೂರ್ಣಾಂಕ": "integer", "ಇಂಟ್": "integer", "ಇಂಟಿಜರ್": "integer", "ಇಂಟೀಜರ್": "integer",
    "ಇನ್ಟೀಜರ್ರ್": "integer", "ಸ್ಟ್ರಿಂಗ್": "string", "ಪದ": "word", "ಅಕ್ಷರ": "character", "ಡೇಟಾ": "data",
    "ಮೊತ್ತ": "sum", "ಒಟ್ಟು": "total", "ವ್ಯತ್ಯಾಸ": "difference", "ಗುಣಲಬ್ಧ": "product",
    "ಗುಣಾಕಾರ": "product", "ಭಾಗಲಬ್ಧ": "quotient", "ಶೇಷ": "remainder", "ಸರಾಸರಿ": "average",
    "ವರ್ಗಮೂಲ": "square root", "ವರ್ಗ": "square", "ಘನ": "cube", "ಉದ್ದ": "length", "ಪ್ರಕಾರ": "type",
    "ಪಟ್ಟಿ": "list", "ಫಲಿತಾಂಶ": "result", "ಉತ್ತರ": "answer", "ವಿಸ್ತೀರ್ಣ": "area", "ವಿಸ್ತಾರ": "area",
    "ಸುತ್ತಳತೆ": "perimeter", "ತ್ರಿಜ್ಯ": "radius", "ಅಂಕಗಳು": "marks", "ಅಂಕ": "marks", "ವಯಸ್ಸು": "age",
    "ಹೆಸರು": "name", "ಸಂದೇಶ": "message", "ಎಣಿಕೆ": "count", "ವರ್ಷ": "year", "ಅಂಕಿ": "digit",
    "ಲೂಪ್": "loop", "ಲೂಪು": "loop", "ಫಾರ್": "for", "ವೈಲ್": "while", "ಬಾರಿ": "times", "ಸಲ": "times",
    "ಷರತ್ತು": "condition", "ಶರತ್ತು": "condition",
    # transliterated English words
    "ರಿಸಲ್ಟ್": "result", "ಸಮ್": "sum", "ಪ್ರಾಡಕ್ಟ್": "product", "ಏರಿಯಾ": "area", "ಪೈ": "pi",
    "ರೇಡಿಯಸ್": "radius", "ಸೆಲ್ಸಿಯಸ್": "celsius", "ಸೆಲ್ಷಿಯಸ್": "celsius", "ಫ್ಯಾರನ್ಹೀಟ್": "fahrenheit",
    "ಫ್ಯಾರನ್ಹಿಟ್": "fahrenheit", "ಟೋಟಲ್": "total", "ಕೌಂಟ್": "count", "ಆವರೇಜ್": "average",
    "ಡಿಫರೆನ್ಸ್": "difference", "ಹಲೋ": "hello", "ವರ್ಲ್ಡ್": "world", "ಫ್ಯಾಕ್ಟೋರಿಯಲ್": "factorial",
    "ಫ್ಯಾಕ್ಟ್": "fact", "ಟೆಂಪ್": "temp", "ಲಾರ್ಜೆಸ್ಟ್": "largest", "ಸ್ಮಾಲೆಸ್ಟ್": "smallest",
    "ರಿವರ್ಸ್": "reverse", "ಪಾಸಿಟಿವ್": "positive", "ನೆಗೆಟಿವ್": "negative", "ಈವನ್": "even", "ಆಡ್": "odd",
    "ಕೆಲ್ವಿನ್": "kelvin", "ಬಡ್ಡಿ": "interest",
    "ಪ್ಲಸ್": "+", "ಮೈನಸ್": "-", "ಲೆನ್": "len",
    # connectors / adjectives
    "ಮತ್ತು": "and", "ಹಾಗೂ": "and", "ಅಥವಾ": "or", "ಅಥವ": "or", "ಎಂಬ": "called", "ಎನ್ನುವ": "called",
    "ಎಂಬುವ": "called", "ಎನ್ನೋ": "called", "ಹೆಸರಿನ": "called", "ಹೊಸ": "new", "ಅದನ್ನು": "it",
    "ಅದರಲ್ಲಿ": "in it", "ಅದಕ್ಕೆ": "to it", "ಅವುಗಳ": "", "ಅದರ": "", "ಈಗ": "", "ನಂತರ": "",
    "ದೊಡ್ಡದು": ">", "ದೊಡ್ಡ": ">", "ಹೆಚ್ಚು": ">", "ಹೆಚ್ಚಾಗಿದೆ": ">", "ಹೆಚ್ಚಿನದು": ">",
    "ಚಿಕ್ಕದು": "<", "ಚಿಕ್ಕ": "<", "ಕಡಿಮೆ": "<", "ಕಡಿಮೆಯಾಗಿದೆ": "<", "ಸಣ್ಣ": "<", "ಸಣ್ಣದು": "<",
    "ಸಮ": "==", "ಸಮಾನ": "==", "ಸಮನಾಗಿದೆ": "==", "ಸಮಾನವಾಗಿದೆ": "==", "ಸಮವಲ್ಲ": "!=", "ಸಮಾನವಲ್ಲ": "!=",
    "ಸಮಸಂಖ್ಯೆ": "even", "ಬೆಸ": "odd", "ಬೆಸಸಂಖ್ಯೆ": "odd", "ಧನಾತ್ಮಕ": "positive", "ಋಣಾತ್ಮಕ": "negative",
    "ನಿಜ": "True", "ಸುಳ್ಳು": "False", "ಖಾಲಿ": "empty", "ಇರಬೇಕು": "", "ಆಗಿರಬೇಕು": "",
    "ಒಳಗೆ": "", "ಒಳಗಡೆ": "", "ಲೂಪಿನ": "", "ಮೊದಲು": "", "ದಯವಿಟ್ಟು": "", "ಆಗಿ": "",
    "ಅಂತ": "@saying", "ಎಂದು": "@saying", "ಎಂಬುದಾಗಿ": "@saying",
}

# case endings, longest first: (suffix, marker)
SUFFIXES = [
    ("ರವರೆಗಿನ", "UNTIL"), ("ವರೆಗಿನ", "UNTIL"), ("ರವರೆಗೆ", "UNTIL"), ("ವರೆಗೆ", "UNTIL"), ("ರವರೆಗೂ", "UNTIL"),
    ("ವರೆಗೂ", "UNTIL"), ("ರ ತನಕ", "UNTIL"), ("ತನಕ", "UNTIL"), ("ರ", "GEN?"),
    ("ನೊಂದಿಗೆ", "WITH"), ("ದೊಂದಿಗೆ", "WITH"),
    ("ಕ್ಕಿಂತ", "THAN"), ("ಗಿಂತ", "THAN"), ("ಕಿಂತ", "THAN"), ("ಿಂತ", "THAN"),
    ("ಯನ್ನು", "ACC"), ("ವನ್ನು", "ACC"), ("ಅನ್ನು", "ACC"), ("ನ್ನು", "ACC"),
    ("ನಲ್ಲಿ", "LOC"), ("ದಲ್ಲಿ", "LOC"), ("ಯಲ್ಲಿ", "LOC"), ("ರಲ್ಲಿ", "LOC"), ("ಲ್ಲಿ", "LOC"), ("ನಲಿ", "LOC"),
    ("ರಿಂದ", "ABL"), ("ದಿಂದ", "ABL"), ("ಯಿಂದ", "ABL"), ("ನಿಂದ", "ABL"), ("ಇಂದ", "ABL"), ("ಿಂದ", "ABL"),
    ("ಕ್ಕೆ", "DAT"), ("ಗೆ", "DAT"),
    ("ದಾಗಿದ್ದರೆ", "IF"), ("ನಾಗಿದ್ದರೆ", "IF"), ("ಆಗಿದ್ದರೆ", "IF"), ("ಾಗಿದ್ದರೆ", "IF"), ("ವಾಗಿದ್ದರೆ", "IF"),
    ("ಆಗಿದ್ದಲ್ಲಿ", "IF"), ("ಾಗಿದ್ದಲ್ಲಿ", "IF"), ("ಇದ್ದರೆ", "IF"), ("ಿದ್ದರೆ", "IF"), ("ಿದ್ದಲ್ಲಿ", "IF"),
    ("ಾದರೆ", "IF"), ("ಆದರೆ", "IF"), ("ದರೆ", "IF"), ("ದ್ರೆ", "IF"),
    ("ಆಗಿರುವಾಗ", "WHILE"), ("ಾಗಿರುವಾಗ", "WHILE"), ("ಇರುವಾಗ", "WHILE"), ("ಿರುವಾಗ", "WHILE"),
    ("ದ", "GEN"), ("ನ", "GEN"), ("ಯ", "GEN"),
]
SUFFIXES = [(s, "GEN" if m == "GEN?" else m) for s, m in SUFFIXES if m != "GEN?"] + [("ರ", "GEN")]
STANDALONE = {"ಅನ್ನು": "ACC", "ಯನ್ನು": "ACC", "ಗೆ": "DAT", "ಕ್ಕೆ": "DAT", "ನ": "GEN", "ರ": "GEN", "ಇಂದ": "ABL",
              "ಗಿಂತ": "THAN", "ಕ್ಕಿಂತ": "THAN", "ನಲ್ಲಿ": "LOC", "ನಲಿ": "LOC", "ರಿಂದ": "ABL", "ವರೆಗೆ": "UNTIL",
              "ರವರೆಗೆ": "UNTIL", "ವರೆಗಿನ": "UNTIL", "ನೊಂದಿಗೆ": "WITH", "ಇದ್ದರೆ": "IF", "ಆಗಿದ್ದರೆ": "IF"}
IF_WORDS = {"ಒಂದುವೇಳೆ", "ಒಂದೂವೇಳೆ"}
ELSE_WORDS = {"ಇಲ್ಲದಿದ್ದರೆ", "ಇಲ್ಲವಾದರೆ", "ಬೇರೆ", "ಇಲ್ಲದಿದ್ದಲ್ಲಿ", "ಇಲ್ಲದ್ದಿದ್ದರೆ"}
CMP = (">", "<", "==", "!=")

# ---------------------------------------------------------------------------
# Kannada -> Latin transliteration for names (ಬಡ್ಡಿ -> baddi)
# ---------------------------------------------------------------------------
_V = {"ಅ": "a", "ಆ": "aa", "ಇ": "i", "ಈ": "ee", "ಉ": "u", "ಊ": "oo", "ಋ": "ru", "ಎ": "e", "ಏ": "e",
      "ಐ": "ai", "ಒ": "o", "ಓ": "o", "ಔ": "au"}
_C = {"ಕ": "k", "ಖ": "kh", "ಗ": "g", "ಘ": "gh", "ಙ": "n", "ಚ": "ch", "ಛ": "chh", "ಜ": "j", "ಝ": "jh",
      "ಞ": "n", "ಟ": "t", "ಠ": "th", "ಡ": "d", "ಢ": "dh", "ಣ": "n", "ತ": "t", "ಥ": "th", "ದ": "d",
      "ಧ": "dh", "ನ": "n", "ಪ": "p", "ಫ": "ph", "ಬ": "b", "ಭ": "bh", "ಮ": "m", "ಯ": "y", "ರ": "r",
      "ಲ": "l", "ವ": "v", "ಶ": "sh", "ಷ": "sh", "ಸ": "s", "ಹ": "h", "ಳ": "l", "ೞ": "l"}
_M = {"ಾ": "a", "ಿ": "i", "ೀ": "ee", "ು": "u", "ೂ": "oo", "ೃ": "ru", "ೆ": "e", "ೇ": "e", "ೈ": "ai",
      "ೊ": "o", "ೋ": "o", "ೌ": "au"}


def transliterate(word: str) -> str:
    out, i = [], 0
    word = unicodedata.normalize("NFC", word).translate(KN_DIGITS)
    while i < len(word):
        ch = word[i]
        nxt = word[i + 1] if i + 1 < len(word) else ""
        if ch in _C:
            out.append(_C[ch])
            if nxt == "್":
                i += 2
                continue
            if nxt in _M:
                out.append(_M[nxt])
                i += 2
                continue
            if i + 1 < len(word):
                out.append("a")
        elif ch in _V:
            out.append(_V[ch])
        elif ch == "ಂ":
            out.append("m")
        elif ch.isascii():
            out.append(ch)
        i += 1
    return re.sub(r"[^A-Za-z0-9_]", "", "".join(out)).lower() or "x"


def _number(stem: str) -> str | None:
    s = stem.replace("’", "").replace("'", "")
    for cand in (s, s + "ು", s.rstrip("್") + "ು"):
        if cand in NUMBERS:
            return str(NUMBERS[cand])
    for tens, tv in TENS_PREFIX.items():  # ಇಪ್ಪತ್ತೈದು, ಇಪ್ಪತ್ತ್ನಾಲ್ಕು
        if s.startswith(tens):
            rest = s[len(tens):].lstrip("್")
            for cand in (rest, rest + "ು"):
                if cand in UNITS_PREFIX:
                    return str(tv + UNITS_PREFIX[cand])
    return None


def _lookup(stem: str) -> str | None:
    n = _number(stem)
    if n is not None:
        return n
    for cand in (stem, stem + "ು", stem + "ೆ", stem + "ಿ", stem.rstrip("ವ"), stem.rstrip("ಯ")):
        if cand in WORDS:
            return WORDS[cand]
    return None


def _is_kannada(s: str) -> bool:
    return bool(re.search(r"[ಀ-೿]", s))


def _token(tok: str) -> tuple[str, str]:
    """Return (english_or_original, marker)."""
    t = tok.strip(".,;:!?").translate(KN_DIGITS)
    if not t:
        return "", ""
    if not _is_kannada(t):
        return t, ""
    if t in ELSE_WORDS:
        return "@else", ""
    if "ಬಳಕೆದಾರ" in t and re.search(r"ಇನ್ಪುಟ್|ಆದಾನ|ಆಧಾನ|ಆದನ|ಆಧನ|ರಾದನ", t):
        return "user input", ("ACC" if t.endswith("ನ್ನು") else "")
    if t.startswith("ಬಳಕೆದಾರ"):
        return "user", ("ABL" if "ರಿಂದ" in t or "ಯಿಂದ" in t else "")
    if re.search(r"(?:ವಲ್ಲ|ಅಲ್ಲ|ಿಲ್ಲ|ಇಲ್ಲ)(?:ದಿದ್ದರೆ)?$", t):
        stem = re.sub(r"(?:ವಲ್ಲ|ಅಲ್ಲ|ವಾಗಿಲ್ಲ|ನಾಗಿಲ್ಲ|ಾಗಿಲ್ಲ|ಿಲ್ಲ|ಇಲ್ಲ)(?:ದಿದ್ದರೆ)?$", "", t)
        mark = "IF" if t.endswith("ದರೆ") else ""
        num = _number(stem)
        if num is not None:
            return f"!= {num}", mark
        if stem.startswith(("ಸಮ", "ಸಮಾನ")):
            return "!=", mark
    hit = _lookup(t)
    if hit is not None:
        return hit, ""
    for suf, mark in SUFFIXES:
        if t.endswith(suf) and len(t) > len(suf):
            stem = t[: -len(suf)]
            hit = _lookup(stem)
            if hit is not None:
                return hit, mark
            if not _is_kannada(stem):
                return stem, mark
    # comparison words glued to 'if' / 'while' endings: ದೊಡ್ಡದಾಗಿದ್ದರೆ, ಸಮನಾಗಿದ್ದರೆ, ಹೆಚ್ಚಿರುವವರೆಗೂ ...
    for stem, sym in (("ದೊಡ್ಡ", ">"), ("ಹೆಚ್ಚ", ">"), ("ಚಿಕ್ಕ", "<"), ("ಕಡಿಮೆ", "<"), ("ಸಣ್ಣ", "<"),
                      ("ಸಮವಲ್ಲ", "!="), ("ಸಮನ", "=="), ("ಸಮಾನ", "=="), ("ಸಮವ", "=="), ("ನಿಜ", ""),
                      ("ಸಮ", "even"), ("ಬೆಸ", "odd"), ("ಧನಾತ್ಮಕ", "positive"), ("ಋಣಾತ್ಮಕ", "negative")):
        if t.startswith(stem):
            if re.search(r"ರುವಾಗ|ರುವವರೆಗ", t):
                mark = "WHILE"
            elif re.search(r"ದರೆ|ದಲ್ಲಿ|ದ್ರೆ", t):
                mark = "IF"
            elif t.endswith("ನ್ನು"):
                mark = "ACC"
            else:
                mark = ""
            return sym, mark
    # unknown word: strip a case ending, keep the Kannada stem
    for suf, mark in SUFFIXES:
        if mark in ("ACC", "DAT", "LOC", "ABL", "THAN", "UNTIL", "WITH") and t.endswith(suf) and len(t) > len(suf) + 1:
            return t[: -len(suf)], mark
    return t, ""


def _join(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(p for p in parts if p)).strip()


def _name(w: str) -> str:
    """A word used as a variable name: Kannada -> transliteration."""
    return transliterate(w) if _is_kannada(w) else w


def _phrase(items: list[tuple[str, str]]) -> str:
    """'ಎ ಮತ್ತು ಬಿ ನ ಮೊತ್ತ' -> 'sum of a and b'; Kannada names are transliterated."""
    for i, (w, mark) in enumerate(items):
        if mark == "GEN" and i + 1 < len(items):
            left = _phrase(items[:i] + [(w, "")])
            right = _phrase(items[i + 1:])
            if right:
                return f"{right} of {left}"
    words = [_name(w) for w, _ in items if w and not w.startswith("@")]
    text = _join(words)
    text = re.sub(r"\bvariable\s+(\S+)\s+called\b", r"\1", text)
    text = re.sub(r"^(\S+)\s+called\s+variable$", r"\1", text)
    text = re.sub(r"\bcalled\s+variable\b", "", text).strip()
    text = re.sub(r"^variable\s+(?=\S+$)", "", text)
    ws = text.split()
    if len(ws) > 1 and ws[-1] in AGGREGATES and ws[-2] != "of":
        text = f"{ws[-1]} of {' '.join(ws[:-1])}"
    return text


def _verbs(items: list[tuple[str, str]]) -> list[int]:
    return [i for i, (w, _) in enumerate(items) if w.startswith("@") and w not in ("@saying", "@else", "@sumof")]


def offline_translate(text: str) -> str:
    s = unicodedata.normalize("NFC", text).replace("‌", "").replace("‍", "").strip().rstrip(".")
    s = s.replace("ಒಂದು ವೇಳೆ", "ಒಂದುವೇಳೆ").replace("ಒಂದೂ ವೇಳೆ", "ಒಂದುವೇಳೆ").replace("ಪ್ರಿಂಟ್ ಮಾಡಿ", "ಮುದ್ರಿಸಿ")
    s = s.replace("ಕಡಿಮೆ ಮಾಡಿ", "ಕಡಿಮೆಮಾಡಿ").replace("ಸಮ ಸಂಖ್ಯೆ", "ಸಮಸಂಖ್ಯೆ").replace("ಬೆಸ ಸಂಖ್ಯೆ", "ಬೆಸಸಂಖ್ಯೆ")
    s = re.sub(r"ಎಂಬ\s+ಷರತ್ತಿನೊಂದಿಗೆ|ಎಂಬ\s+ಷರತ್ತು|ಷರತ್ತಿನೊಂದಿಗೆ", " ", s)
    s = re.sub(r"(==|!=|>=|<=|\*\*|//|[=*/+%()<>-])", r" \1 ", s)
    s = re.sub(r"\s*,\s*", " , ", s)
    toks = s.split()

    # symbolic statement: 'ಬಡ್ಡಿ = ( p * t * r ) / 100' -> transliterate the names
    if "=" in toks and not any((_lookup(t) or "").startswith("@") for t in toks if _is_kannada(t)):
        out = []
        for t in toks:
            if _is_kannada(t):
                hit = _lookup(t)
                out.append(hit if hit and re.fullmatch(r"[A-Za-z_]\w*", hit) else transliterate(t))
            else:
                out.append(t)
        return re.sub(r"\s+", " ", " ".join(out)).replace("( ", "(").replace(" )", ")")

    else_prefix = False
    if toks and toks[0] in ELSE_WORDS:
        else_prefix = True
        toks = toks[1:]
        if toks and toks[0] == ",":
            toks = toks[1:]
    is_if = False
    if toks and toks[0] in IF_WORDS:
        is_if = True
        toks = toks[1:]
    if toks and toks[0] == "ಒಂದು" and len(toks) > 1 and _number(toks[1]) is None:
        toks = toks[1:]  # 'ಒಂದು ಫ್ಲೋಟ್ ವೇರಿಯಬಲ್' = 'a float variable'

    items: list[tuple[str, str]] = []
    for t in toks:
        if t == ",":
            continue
        bare = t.strip(".,;:!?")
        if bare in STANDALONE and items:
            items[-1] = (items[-1][0], STANDALONE[bare])
            continue
        w, m = _token(t)
        if w or m:
            items.append((w, m))
    return _sentence(items, is_if, else_prefix)


def _sentence(items: list[tuple[str, str]], is_if: bool, else_prefix: bool) -> str:
    words = [w for w, _ in items]

    # ---- while loops: '<condition> ವೈಲ್ ಲೂಪ್ ...' or '<condition> ಆಗಿರುವಾಗ'
    if "while" in words or any(m == "WHILE" for _, m in items):
        cond_items = [(w, m) for w, m in items
                      if w not in ("while", "loop", "condition", "variable", "called") and not w.startswith("@")]
        return "while " + _condition(cond_items)

    # ---- for loops: 'i 1 ರಿಂದ 10 ರವರೆಗೆ' / '26 ವರೆಗಿನ j ನೊಂದಿಗೆ for ಲೂಪ್'
    until = next((i for i, (_, m) in enumerate(items) if m == "UNTIL"), None)
    if until is not None and ("for" in words or "loop" in words or any(m == "ABL" for _, m in items)):
        abl = next((i for i, (_, m) in enumerate(items) if m == "ABL"), None)
        start = items[abl][0] if abl is not None and abl < until else None
        end = _name(items[until][0])
        var = next((w for w, m in items if m == "WITH"), None) or next(
            (w for i, (w, m) in enumerate(items) if i not in (abl, until) and re.fullmatch(r"VAR_\w+", w)), None) or "i"
        if end and re.fullmatch(r"VAR_\w+|\d+|[a-z_]\w*", end):
            if start is None:
                return f"for {var} from 0 to {end}"
            return f"for {var} from {start} to {end}"
    if any(w == "times" for w in words):
        n = next((w for w in words if re.fullmatch(r"\d+|VAR_\w+", w)), None)
        if n:
            return f"repeat {n} times"

    # ---- conditions ('... ಆಗಿದ್ದರೆ'), optionally followed by an action
    cond_end = next((i for i, (_, m) in enumerate(items) if m == "IF"), None)
    if cond_end is not None or is_if:
        if cond_end is None:
            verbs = _verbs(items)
            cond_end = (verbs[0] - 1) if verbs else len(items) - 1
        cond = _condition(items[: cond_end + 1])
        rest = items[cond_end + 1:]
        head = ("else if " if else_prefix else "if ") + cond
        if rest:
            action = _action(rest)
            if action and not action.startswith(("if ", "while ")):
                return f"{head}, {action}"
        return head

    if else_prefix:
        return ("otherwise " + _action(items)) if items else "otherwise"

    # two actions joined by 'and': 'add a and b and store it in result'
    verbs = _verbs(items)
    if len(verbs) >= 2:
        first, second = items[: verbs[0] + 1], items[verbs[0] + 1:]
        has_input = any(w in ("user", "user input", "input") for w in words)
        if not has_input and items[verbs[-1]][0] in ("@assign", "@print") and \
                items[verbs[0]][0] in ("@add", "@sub", "@mul", "@div", "@calc"):
            a1 = _action(first)
            if items[verbs[-1]][0] == "@print":
                return a1
            target = next((w for w, mk in second if mk in ("LOC", "DAT") and w not in ("it", "in it", "to it", "variable")), None)
            if target is None:
                target = next((w for w, mk in reversed(second) if w not in ("it", "variable", "called", "and", "sum")
                               and not w.startswith("@") and mk != "ACC"), None)
            if target:
                return f"{a1} and store it in {_name(target)}"
            return a1
    return _action(items)


def _condition(items: list[tuple[str, str]]) -> str:
    words: list[str] = []
    for w, m in items:
        if w in ("True", "", "variable", "value", "condition", "called") or w.startswith("@"):
            continue
        w = _name(w)
        if m == "GEN" and words == []:
            m = ""
        words.append(f"__THAN__{w}" if m == "THAN" else w)
    out: list[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        if w.startswith("__THAN__"):
            other = w[len("__THAN__"):]
            ops = []
            j = i + 1
            while j < len(words) and (words[j] in CMP or words[j] == "or"):
                ops.append(words[j])
                j += 1
            op = next((x for x in ops if x in CMP), ">")
            if "or" in ops and "==" in ops and op in (">", "<"):
                op += "="
            out.append(f"{op} {other}")
            i = j
            continue
        out.append(w)
        i += 1
    text = _join(out)
    text = re.sub(r"\s+or\s+==\b", "=", text)  # '> 35 or ==' -> '>= 35'
    text = re.sub(r"([<>])\s+(\S+)=", r"\1= \2", text)
    parts = re.split(r"\s+(and|or)\s+", text)
    fixed = []
    for p in parts:
        if p in ("and", "or"):
            fixed.append(p)
            continue
        p = re.sub(r"^(\S+)\s+(\S+(?:\s*[+-]\s*\S+)?)\s+([<>]=?|==|!=)$", r"\1 \3 \2", p)  # 'x 1 >' -> 'x > 1'
        p = re.sub(r"^(\S+)\s+(?:number\s+)?(even|odd|positive|negative)(?:\s+number)?$", r"\1 is \2", p)
        p = re.sub(r"^(\S+)\s+(\d+|VAR_\w+)$", r"\1 == \2", p)  # 'n 1' (ಎನ್ ಒಂದಾಗಿದ್ದರೆ) -> n == 1
        fixed.append(p)
    return " ".join(fixed)


def _action(items: list[tuple[str, str]]) -> str:
    vs = _verbs(items)
    verb = items[vs[-1]][0] if vs else ""
    sumof = any(w == "@sumof" for w, _ in items)
    body = [(w, m) for w, m in items if not (w.startswith("@") and w != "@saying")]
    # '<name> called variable ನಲ್ಲಿ' / 'variable <name> ಗೆ' -> the target is <name>
    cleaned: list[tuple[str, str]] = []
    for w, m in body:
        if m in ("DAT", "LOC") and w == "variable":
            while cleaned and cleaned[-1][0] in ("called", "new"):
                cleaned.pop()
            if cleaned:
                name, _ = cleaned.pop()
                cleaned.append((name, m))
                continue
        if m in ("DAT", "LOC") and cleaned and cleaned[-1][0] == "variable":
            cleaned.pop()
        cleaned.append((w, m))
    body = [(w, m) for i, (w, m) in enumerate(cleaned)
            if not (w in ("number", "value", "variable", "float", "integer") and i + 1 < len(cleaned)
                    and re.fullmatch(r"\d+(?:\.\d+)?|VAR_\w+|QSTR\d+", cleaned[i + 1][0]))]
    if sumof:  # 'ಎ ಮತ್ತು ಬಿ ಯನ್ನು ಕೂಡಿರುವ ಮೊತ್ತ' -> 'sum of a and b'
        ops = [w for w, m in body if m not in ("DAT", "LOC") and w not in ("and", "sum", "total", "variable", "called")]
        tgt = [w for w, m in body if m in ("DAT", "LOC")]
        expr = "sum of " + ", ".join(_name(o) for o in ops[:-1]) + (" and " if len(ops) > 1 else "") + _name(ops[-1]) if ops else "sum"
        return f"store {expr} in {_name(tgt[-1])}" if tgt else expr
    dat = [w for w, m in body if m == "DAT"]
    loc = [w for w, m in body if m == "LOC"]
    abl = [w for w, m in body if m == "ABL"]
    obj_items = [(w, m) for w, m in body if m not in ("DAT", "LOC", "ABL")]

    def target_of(lst: list[str]) -> str | None:
        lst = [x for x in lst if x not in ("it", "in it", "to it", "")]
        return _name(lst[-1]) if lst else None

    if verb == "@print":
        saying = any(w == "@saying" for w, _ in body)
        phrase_items = [(w, m) for w, m in body if w not in ("@saying",)]
        raw = [w for w, _ in phrase_items if w]
        if len(raw) == 1 and re.fullmatch(r"QSTR\d+", raw[0]):
            return f"print {raw[0]}"
        if saying:
            plain = re.sub(r"\s+called\s+(?:message|word|text)$", "", _join(raw))
            return f'print "{plain}"'
        if len(raw) > 1 and all(_is_kannada(w) for w in raw):
            return f'print "{_join(raw)}"'
        phrase = _phrase(phrase_items)
        phrase = re.sub(r"^(\S+)\s+called\s+(?:message|word|text)$", r'"\1"', phrase)
        phrase = re.sub(r"^(\S+) data type$|^data type of (\S+)$|^type of (\S+)$", lambda m: f"type of {m.group(1) or m.group(2) or m.group(3)}", phrase)
        return f"print {phrase}" if phrase else "print"

    obj = _phrase(obj_items)
    obj_l = obj.lower()
    all_l = " ".join(w for w, _ in body).lower()
    user_input = "user" in all_l or "input" in obj_l

    def kind() -> str:
        if "float" in all_l:
            return "float "
        if "number" in all_l or "integer" in all_l:
            return "integer "
        return ""

    stop = {"variable", "user", "user input", "input", "number", "value", "float", "integer", "and", "it",
            "in it", "to it", "string", "character", "called", "data", ""}
    if verb in ("@assign", "@declare", "@take", "@set") and user_input:
        var = target_of([w for w in dat if w not in stop]) or target_of([w for w in loc if w not in stop]) or next(
            (w for w, _ in body if re.fullmatch(r"VAR_\w+", w)), None
        ) or next((_name(w) for w, _ in body if w not in stop and not w.startswith("@")), "x")
        return f"take {kind()}input for {var} from the user"
    if verb == "@take":
        var = next((_name(w) for w, _ in body if w not in stop), "x")
        return f"take {kind()}input for {var} from the user"
    if verb == "@set":
        var = _phrase([(w, "") for w, m in body if m == "ACC"]) or obj
        val = target_of(dat)
        return f"set {var} to {val}" if val else f"set {var}"
    if verb in ("@assign", "@declare"):
        target = target_of(dat) or target_of(loc)
        if target is None:
            ws = obj.split()
            if len(ws) >= 2 and re.fullmatch(r"VAR_\w+|[a-z_]\w*", ws[0]):
                return f"set {ws[0]} to {' '.join(ws[1:])}"
            return f"assign {obj}"
        return f"store {obj} in {target}"
    if verb == "@add":
        if dat and dat[-1] == "list":
            item = [w for w, m in body if m == "ACC"] or [w for w, _ in obj_items]
            lst = [w for w, m in obj_items if w not in item]
            return f"add {_name(item[-1])} to the list {_name(lst[-1]) if lst else 'items'}"
        if dat and obj:
            return f"add {obj} to {target_of(dat)}"
        tgt = target_of(loc)
        return f"add {obj}" + (f" and store it in {tgt}" if tgt else "")
    if verb == "@sub":
        src = target_of(abl) or target_of(dat)
        return f"subtract {obj} from {src}" if src else f"subtract {obj}"
    if verb == "@mul":
        by = target_of(abl) or target_of(dat)
        return f"multiply {obj} by {by}" if by else f"multiply {obj}"
    if verb == "@div":
        by = target_of(abl) or target_of(dat)
        return f"divide {obj} by {by}" if by else f"divide {obj}"
    if verb == "@inc":
        by = target_of(abl)
        return f"increase {obj}" + (f" by {by}" if by else "")
    if verb == "@dec":
        by = target_of(abl)
        return f"decrease {obj}" + (f" by {by}" if by else "")
    if verb == "@break":
        return "stop the loop"
    if verb == "@continue":
        return "continue"
    if verb == "@calc":
        if any(w in (">", "<") for w, _ in body):
            which = "smallest" if any(w == "<" for w, _ in body) else "largest"
            ops = [w for w, _ in body if re.fullmatch(r"VAR_\w+", w)]
            tgt = target_of([w for w in loc if w not in ops]) if loc else None
            s = f"find the {which} of {', '.join(ops)}"
            return s + (f" and store it in {tgt}" if tgt else "")
        tgt = target_of(loc)
        return f"find {obj}" + (f" and store it in {tgt}" if tgt else "")
    return obj
