"""Kannada <-> English translation for the code generator.

* Variable names are protected before translation: Latin names such as `i`, `n`, `x1`
  and Kannada letter-names such as ಎ (a), ಬಿ (b), ಎನ್ (n) become VAR_A, VAR_N ... so
  Google cannot turn `i` into the pronoun "I" or ಎ into "it".
* Every successful translation is stored in translation_cache.json, so sentences that
  were translated once (all practice-question lines are pre-filled) also work offline.
* Without internet, offline_kannada.py turns common Kannada algorithm sentences into
  English with a small grammar + glossary.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

import requests

CACHE_PATH = Path(__file__).resolve().parent / "translation_cache.json"
_cache: dict[str, str] | None = None
_lock = threading.Lock()
_online_ok: bool | None = None  # remembered after a failure to avoid slow timeouts
_offline_since = 0.0
RETRY_AFTER = 60.0  # seconds before trying the internet again

KANNADA_RE = re.compile(r"[ಀ-೿]")

# Kannada spellings of English letter names, used for single-letter variables
LETTER_NAMES = {
    "ಎಕ್ಸ್": "x", "ಡಬ್ಲ್ಯೂ": "w", "ಡಬ್ಲ್ಯು": "w", "ಕ್ಯೂ": "q", "ಕ್ಯು": "q", "ಝಡ್": "z", "ಜೆಡ್": "z",
    "ಎಫ್": "f", "ಎಚ್": "h", "ಹೆಚ್": "h", "ಎಲ್": "l", "ಎಮ್": "m", "ಎಂ": "m", "ಎನ್": "n", "ಆರ್": "r",
    "ಎಸ್": "s", "ಬಿ": "b", "ಸಿ": "c", "ಡಿ": "d", "ಜಿ": "g", "ಜೆ": "j", "ಕೆ": "k", "ಪಿ": "p",
    "ಟಿ": "t", "ಯು": "u", "ವಿ": "v", "ವೈ": "y", "ಎ": "a", "ಇ": "e", "ಐ": "i", "ಓ": "o",
}
# case endings that may be glued to a letter name (ಬಿಗೆ = to b, ಎನ್‌ನ = of n ...)
SUFFIXES = ["ಯನ್ನು", "ಅನ್ನು", "ನ್ನು", "ನಲ್ಲಿ", "ಯಲ್ಲಿ", "ಯಿಂದ", "ರಿಂದ", "ಇಂದ", "ಗಿಂತ", "ಕ್ಕೆ", "ಗೆ", "ಯ", "ನ"]


def has_kannada(text: str) -> bool:
    return bool(KANNADA_RE.search(text or ""))


# Kannada nouns that students use as variable NAMES. When one is used as a name ("ಫಲಿತಾಂಶ ಎಂಬ
# ವೇರಿಯಬಲ್", "ವೇರಿಯಬಲ್ ಅಂಕಗಳು") or the editor already has that variable, it is forced to one fixed
# English name instead of letting the translator choose (it said "points" for ಅಂಕಗಳು and
# "Variance" for ವ್ಯತ್ಯಾಸ, which breaks the program). Same idea as forced legal terms in MT.
NAME_TERMS = {
    "ಫಲಿತಾಂಶ": "result", "ರಿಸಲ್ಟ್": "result", "ಮೊತ್ತ": "sum", "ಸಮ್": "sum", "ಒಟ್ಟು": "total", "ಟೋಟಲ್": "total",
    "ವ್ಯತ್ಯಾಸ": "difference", "ಗುಣಲಬ್ಧ": "product", "ಪ್ರಾಡಕ್ಟ್": "product", "ಭಾಗಲಬ್ಧ": "quotient",
    "ಶೇಷ": "remainder", "ಸರಾಸರಿ": "average", "ವರ್ಗ": "square", "ಘನ": "cube", "ಉದ್ದ": "length",
    "ಅಗಲ": "width", "ವಿಸ್ತೀರ್ಣ": "area", "ಸುತ್ತಳತೆ": "perimeter", "ತ್ರಿಜ್ಯ": "radius",
    "ಅಂಕಗಳು": "marks", "ಅಂಕ": "marks", "ವಯಸ್ಸು": "age", "ಹೆಸರು": "name", "ಬೆಲೆ": "price",
    "ಎಣಿಕೆ": "count", "ಕೌಂಟ್": "count", "ಉತ್ತರ": "answer", "ಸಂದೇಶ": "message", "ಪಟ್ಟಿ": "items",
    "ಬಡ್ಡಿ": "interest", "ಸೆಲ್ಸಿಯಸ್": "celsius", "ಫ್ಯಾರನ್ಹೀಟ್": "fahrenheit", "ಕೆಲ್ವಿನ್": "kelvin",
    "ಸಂಖ್ಯೆ": "number", "ಅಂಶ": "factor", "ಧ್ವಜ": "flag", "ಪದ": "word", "ಅಕ್ಷರ": "char",
}
NAME_SUFFIXES = ["ವನ್ನು", "ಯನ್ನು", "ಅನ್ನು", "ನ್ನು", "ದಲ್ಲಿ", "ನಲ್ಲಿ", "ಯಲ್ಲಿ", "ಕ್ಕೆ", "ಗೆ", "ದ", "ವು", "ನ", "ವ", ""]
VAR_WORD = r"(?:ವೇರಿಯಬಲ್|ವೇರಿಯೇಬಲ್|ವೇರಿಯಬಲ್ಲು|ಚರ)"
CALLED = r"(?:ಎಂಬ|ಎನ್ನುವ|ಎಂಬುವ|ಹೆಸರಿನ)"
FORCE_NAMES = False  # experiment only: measured no gain (eval_results/translation_quality.json), so off by default


def _force_names(text: str, mapping: dict[str, str], context_vars: set[str]) -> str:
    stems = sorted(NAME_TERMS, key=len, reverse=True)
    sufs = "|".join(sorted(map(re.escape, NAME_SUFFIXES), key=len, reverse=True))
    word = re.compile(r"(?<![ಀ-೿])(" + "|".join(stems) + r")(" + sufs + r")(?![ಀ-೿])")

    def used_as_name(m: re.Match) -> bool:
        before = text[: m.start()].rstrip()
        after = text[m.end():].lstrip()
        name = NAME_TERMS[m.group(1)]
        return (re.search(VAR_WORD + r"$", before) is not None
                or re.match(CALLED + r"\s+" + VAR_WORD, after) is not None
                or re.match(VAR_WORD, after) is not None and m.group(2) == ""
                or name in context_vars)

    def sub(m: re.Match) -> str:
        if not used_as_name(m):
            return m.group(0)
        name = NAME_TERMS[m.group(1)]
        key = "VAR_" + name.upper()
        mapping[key] = name
        return key + (" " + m.group(2) if m.group(2) else "")

    return word.sub(sub, text)


def protect_variables(text: str, context_vars: set[str] | None = None, force_names: bool | None = None) -> tuple[str, dict[str, str]]:
    """Replace variable names with VAR_X placeholders. Returns (text, placeholder->name)."""
    mapping: dict[str, str] = {}

    # quoted text is printed exactly as typed, so it must not be translated
    def qstr(m: re.Match) -> str:
        key = f"QSTR{len([k for k in mapping if k.startswith('QSTR')])}"
        mapping[key] = '"' + m.group(0)[1:-1] + '"'
        return key

    text = re.sub(r'"[^"]*"|“[^”]*”|\'[^\']*\'', qstr, text)

    def ph(name: str) -> str:
        key = "VAR_" + re.sub(r"[^A-Za-z0-9]", "", name).upper()
        mapping[key] = name.lower()
        return key

    # Latin tokens inside Kannada text: short names or ones with digits/underscores
    def latin(m: re.Match) -> str:
        tok = m.group(0)
        if len(tok) <= 2 or re.search(r"[\d_]", tok):
            return ph(tok)
        return tok

    out = re.sub(r"(?<![A-Za-z0-9_\"'])(?!QSTR\d)[A-Za-z][A-Za-z0-9_]*(?![A-Za-z0-9_\"'])", latin, text)

    # Kannada letter names standing alone (optionally with a case ending)
    names = sorted(LETTER_NAMES, key=len, reverse=True)
    suf = "|".join(sorted(SUFFIXES, key=len, reverse=True))
    pat = re.compile(
        r"(?<![ಀ-೿])(" + "|".join(map(re.escape, names)) + r")(?:‌)?(" + suf + r")?(?![ಀ-೿])"
    )

    def kn(m: re.Match) -> str:
        letter = LETTER_NAMES[m.group(1)]
        ending = m.group(2) or ""
        return ph(letter) + (" " + ending if ending else "")

    out = pat.sub(kn, out)
    if FORCE_NAMES if force_names is None else force_names:
        out = _force_names(out, mapping, context_vars or set())
    return out, mapping


def restore_variables(text: str, mapping: dict[str, str]) -> str:
    def back(m: re.Match) -> str:
        return mapping.get(m.group(0).upper(), m.group(0)[4:].lower())

    text = re.sub(r"\bVAR_[A-Za-z0-9]+\b", back, text, flags=re.I)
    return re.sub(r"[\"']?\b(QSTR\d+)\b[\"']?", lambda m: mapping.get(m.group(1).upper(), m.group(0)), text, flags=re.I)


def _load_cache() -> dict[str, str]:
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            _cache = {}
    return _cache


def _save_cache() -> None:
    try:
        tmp = CACHE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(_cache, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        tmp.replace(CACHE_PATH)
    except Exception:
        pass


def _google(text: str, source: str, target: str, timeout: float = 8) -> str | None:
    global _online_ok, _offline_since
    import time

    if _online_ok is False and time.time() - _offline_since < RETRY_AFTER:
        return None
    try:
        resp = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text},
            timeout=timeout,
        )
        if resp.status_code == 200:
            data = resp.json()
            out = "".join(seg[0] for seg in data[0] if isinstance(seg, list) and seg and seg[0])
            _online_ok = True
            return out or None
    except requests.exceptions.ConnectionError:
        _online_ok = False  # offline: skip the network for RETRY_AFTER seconds
        _offline_since = time.time()
        return None
    except Exception:
        pass
    try:
        from deep_translator import GoogleTranslator

        return GoogleTranslator(source=source, target=target).translate(text)
    except Exception:
        return None


def is_online() -> bool:
    return _online_ok is not False


def reset_online() -> None:
    global _online_ok
    _online_ok = None


def translate(text: str, source: str, target: str) -> tuple[str, str]:
    """Generic translation with cache. Returns (translation, method)."""
    text = (text or "").strip()
    if not text:
        return "", "empty"
    key = f"{source}>{target}:{text}"
    cache = _load_cache()
    if key in cache:
        return cache[key], "cache"
    out = _google(text, source, target)
    if out:
        with _lock:
            cache[key] = out
            _save_cache()
        return out, "google"
    return "", "unavailable"


_KN_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")


def numbers(text: str) -> set[str]:
    """Digit numbers in a text (Kannada digits folded to ASCII)."""
    return set(re.findall(r"\d+(?:\.\d+)?", (text or "").translate(_KN_DIGITS)))


def missing_numbers(source: str, english: str) -> list[str]:
    """Numbers written in digits in the Kannada that are not in the English (number words count)."""
    try:
        from .codegen import replace_number_words
    except ImportError:
        from codegen import replace_number_words  # type: ignore
    return sorted(numbers(source) - numbers(replace_number_words(english)))


def _offline(protected: str) -> str:
    try:
        from .offline_kannada import offline_translate
    except ImportError:
        from offline_kannada import offline_translate  # type: ignore
    return offline_translate(protected)


def kannada_to_english(text: str, offline_only: bool = False, context_vars: set[str] | None = None,
                       force_names: bool | None = None) -> tuple[str, str]:
    """Translate one Kannada algorithm sentence. Returns (english, method).

    method: english-input | cache | google | offline | google+offline-numbers (numeral guard fired)."""
    text = re.sub(r"\s+", " ", (text or "").replace("‍", "")).strip()
    if not text:
        return "", "empty"
    if not has_kannada(text):
        return text, "english-input"

    protected, mapping = protect_variables(text, context_vars, force_names)
    key = "kn>en:" + protected
    cache = _load_cache()
    out, method = None, ""
    if key in cache:
        out, method = cache[key], "cache"
    elif not offline_only:
        out = _google(protected, "kn", "en")
        if out:
            method = "google"
            with _lock:
                cache[key] = out
                _save_cache()
    if out is None:
        english = restore_variables(_offline(protected), mapping)
        return english, "offline" + ("+lost-numbers" if missing_numbers(text, english) else "")

    english = restore_variables(out, mapping)
    # numeral guard: a machine translation must never change a number in the student's sentence
    lost = missing_numbers(text, english)
    if lost:
        alt = restore_variables(_offline(protected), mapping)
        if not missing_numbers(text, alt):
            return alt, method + "+offline-numbers"
        return english, method + "+lost-numbers"
    return english, method


def kannada_hints(kannada: str, english: str) -> str:
    """Use words in the Kannada sentence to fix common translation slips."""
    kn = kannada or ""
    en = english.strip()
    low = en.lower()
    if not kn:
        return en
    otherwise = re.search(r"ಇಲ್ಲದಿದ್ದರೆ|ಇಲ್ಲವಾದರೆ|ಇಲ್ಲದೆ ಹೋದರೆ|ಬೇರೆ", kn)
    while_word = re.search(r"ರುವಾಗ|ರುವವರೆಗ[ೊು]|ಗುವವರೆಗ[ೊು]|ವರೆಗೂ ಪುನರಾವರ್ತಿಸಿ|ವೈಲ್", kn)
    loop_word = re.search(r"ಲೂಪ್|ಪುನರಾವರ್ತಿಸಿ|ಪುನರಾವರ್ತನೆ|ಫಾರ್", kn)
    from_to = re.search(r"ರಿಂದ|ಇಂದ", kn) and re.search(r"ವರೆಗೆ|ತನಕ|ವರೆಗು", kn)

    if otherwise and not re.search(r"ಒಂದು ವೇಳೆ|ಆಗಿದ್ದರೆ|ಇದ್ದರೆ|ಆದರೆ", kn.split(otherwise.group(0), 1)[1] if otherwise else ""):
        if re.fullmatch(r"(?:different|other|else|otherwise|another|if not|no|not|apart|separately)\.?", low):
            return "otherwise"
    if otherwise and re.match(r"^(?:if|when)\b", low):
        return "else if " + re.sub(r"^(?:if|when)\s+", "", en, flags=re.I)
    if otherwise and re.search(r"\s+(?:otherwise|else)$", low):
        return "else if " + re.sub(r"^(?:if|when)\s+|\s+(?:otherwise|else)$", "", en, flags=re.I)
    if while_word and re.search(r"\buntil\b", low) and not re.search(r"ತನಕ", kn):
        en = re.sub(r"\buntil\b", "while", en, flags=re.I)
        low = en.lower()
    if while_word and re.match(r"^(?:when|if|as long as|until|repeat when|repeat if)\b", low):
        return "while " + re.sub(r"^(?:when|if|as long as|until|repeat when|repeat if)\s+", "", en, flags=re.I)
    if (from_to or loop_word) and not re.match(r"^(?:for|loop|repeat|start|run|execute|while)\b", low):
        m = re.match(r"^([A-Za-z_]\w*)\s+(?:is\s+|am\s+|from\s+|ranges?\s+from\s+|range\s+|goes\s+from\s+)*(.+?)\s+(?:to|till|until|up to)\s+(.+?)(?:\s+loop)?$", en)
        if m and (len(m.group(1)) <= 2 or m.group(1).lower() in {"i", "j", "k"}):
            name = "i" if m.group(1) == "I" else m.group(1)
            return f"for {name} from {m.group(2)} to {m.group(3)}"
    return en
