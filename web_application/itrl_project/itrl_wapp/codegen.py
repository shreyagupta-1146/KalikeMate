"""English algorithm sentence -> one Python statement.

Pipeline (see generate_code):
    1. rule-based parser (high precision, handles the common statement types)
    2. fine-tuned CodeT5 model, if its weights are available locally (see local_model.py)
    3. fuzzy match against dataset/Dataset.json
    4. fall back to a Python comment so the student sees what was understood

This module has no Django imports so it can be unit-tested and evaluated
on its own (see eval_codegen.py).
"""
from __future__ import annotations

import ast
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

DATASET_PATH = Path(__file__).resolve().parents[3] / "dataset" / "Dataset.json"
_DATASET_CACHE: list[dict] | None = None

IDENT = r"[a-zA-Z_][a-zA-Z0-9_]*"

# Words that are almost always used as variable names when a student says "print X"
COMMON_VAR_NAMES = {
    "result", "sum", "total", "count", "average", "avg", "area", "product", "difference",
    "diff", "quotient", "remainder", "answer", "ans", "num", "number", "value", "temp",
    "largest", "smallest", "max", "min", "big", "small", "fact", "factorial", "reverse",
    "perimeter", "circumference", "celsius", "fahrenheit", "interest", "marks", "age",
    "name", "radius", "square", "cube", "mean", "speed", "distance", "price", "length",
    "width", "height", "rem", "res", "output", "i", "j", "k", "n", "x", "y", "z",
}

_NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
}

_PY_KEYWORDS = {
    "if", "else", "elif", "for", "while", "in", "and", "or", "not", "is", "def", "return",
    "print", "input", "int", "float", "str", "import", "from", "true", "false", "none",
    "the", "of", "to", "by", "with", "it", "its", "their", "then", "than", "a", "an",
}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _split_quoted(text: str) -> list[str]:
    """Split text into [plain, quoted, plain, quoted, ...]."""
    return re.split(r'("[^"]*"?|\'[^\']*\'?|“[^”]*”?)', text)


def replace_number_words(text: str) -> str:
    parts = _split_quoted(text)
    for idx in range(0, len(parts), 2):
        seg = parts[idx]
        seg = re.sub(
            r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[-\s]+(one|two|three|four|five|six|seven|eight|nine)\b",
            lambda m: str(_NUM_WORDS[m.group(1).lower()] + _NUM_WORDS[m.group(2).lower()]),
            seg,
            flags=re.I,
        )
        seg = re.sub(
            r"\b(" + "|".join(_NUM_WORDS) + r")\b",
            lambda m: str(_NUM_WORDS[m.group(1).lower()]),
            seg,
            flags=re.I,
        )
        parts[idx] = seg
    return "".join(parts)


def _context_vars(context: str) -> set[str]:
    names: set[str] = set()
    for line in (context or "").splitlines():
        m = re.match(rf"^\s*({IDENT})\s*(?:[-+*/%]|//|\*\*)?=(?!=)", line)
        if m:
            names.add(m.group(1).lower())
        m = re.match(rf"^\s*for\s+({IDENT})\s+in\b", line)
        if m:
            names.add(m.group(1).lower())
        m = re.match(rf"^\s*def\s+{IDENT}\s*\(([^)]*)\)", line)
        if m:
            names.update(p.strip().lower() for p in m.group(1).split(",") if p.strip())
    return names


def _clean_ident(word: str) -> str:
    return word.strip().strip(".,;:").lower()


_NOT_NAMES = {
    "if", "else", "elif", "for", "while", "in", "and", "or", "not", "is", "def", "return",
    "print", "input", "import", "from", "the", "of", "to", "by", "with", "it", "its", "their",
    "then", "than", "true", "false", "none", "as", "an",
}


def _is_ident(word: str) -> bool:
    w = word.strip()
    return bool(re.fullmatch(IDENT, w)) and w.lower() not in _NOT_NAMES


def _is_number(word: str) -> bool:
    return bool(re.fullmatch(r"-?\d+(?:\.\d+)?", word.strip()))


def _quote(s: str) -> str:
    s = s.strip().strip("\"'“”").strip()
    return '"' + s.replace('"', '\\"') + '"'


def _strip_the(s: str) -> str:
    return re.sub(r"^(?:the|an)\s+(?=\w)", "", s.strip(), flags=re.I)


def _normalize_symbolic(expr: str) -> str:
    """Tidy an expression that is already written with symbols, e.g. 'a*b+ c'."""
    e = expr.strip().rstrip(".")
    e = e.replace("×", "*").replace("÷", "/").replace("^", "**")
    e = re.sub(r"(?<=\w)\s*x\s*(?=\()", " * ", e)  # 5/9 x (F-32)
    try:
        tree = ast.parse(e, mode="eval")
        e = ast.unparse(tree)
    except Exception:
        pass
    return _lower_idents(e)


def _lower_idents(code: str) -> str:
    """Lower-case identifiers but keep string literals and True/False/None as they are."""
    parts = _split_quoted(code)
    for idx in range(0, len(parts), 2):
        parts[idx] = re.sub(
            IDENT,
            lambda m: m.group(0) if m.group(0) in ("True", "False", "None") else m.group(0).lower(),
            parts[idx],
        )
    return "".join(parts)


def _looks_symbolic(s: str) -> bool:
    return bool(re.search(r"[-+*/%<>=()]", s)) and not re.search(r"\b(?:of|from|by|than)\b", s, flags=re.I)


# ---------------------------------------------------------------------------
# expressions and conditions
# ---------------------------------------------------------------------------

def _operand_list(s: str) -> list[str]:
    s = re.sub(r"\s*,\s*and\s+|\s*,\s*|\s+and\s+", ",", s.strip())
    out = []
    for p in (p.strip() for p in s.split(",") if p.strip()):
        words = p.split()
        if len(words) > 1 and all(re.fullmatch(r"[a-z_]\w?|\d+", w, flags=re.I) for w in words):
            out.extend(words)  # 'a b' -> a, b
        else:
            out.append(p)
    return out


def expr_to_py(phrase: str, known: set[str], prefer_var: bool = True) -> str:
    """Convert a value phrase into a Python expression."""
    s = phrase.strip().rstrip(".").strip()
    s = re.sub(r"\s+(?:on the screen|on screen|to the screen)$", "", s, flags=re.I)
    low = s.lower()

    if re.fullmatch(r'"[^"]*"|\'[^\']*\'|“[^”]*”', s):
        return _quote(s)
    if _is_number(s):
        return s
    if low in ("null", "zero"):
        return "0"
    m0 = re.match(r"^(?:the\s+)?(?:decimal|integer|float|whole|numeric|real)\s+(?:value|number)\s+(.+)$", s, flags=re.I)
    if m0:
        return expr_to_py(m0.group(1), known, prefer_var)
    if low in ("true", "yes"):
        return "True"
    if low in ("false", "no"):
        return "False"
    if re.fullmatch(r"(?:an?\s+)?empty list", low):
        return "[]"
    if re.fullmatch(r"(?:an?\s+)?empty (?:string|text)", low):
        return '""'

    m = re.match(r"^(?:the\s+)?(?:string|word|text|message|sentence)\s+(.+)$", s, flags=re.I)
    if m:
        return _quote(m.group(1))

    m = re.match(r"^(?:the\s+)?(?:value|contents?)\s+(?:of|in|stored in)\s+(?:the\s+)?(?:variable\s+)?(.+)$", s, flags=re.I)
    if m:
        return expr_to_py(m.group(1), known, prefer_var=True)
    m = re.match(rf"^(?:the\s+)?variable\s+(?:called\s+|named\s+)?({IDENT})$", s, flags=re.I)
    if m:
        return _clean_ident(m.group(1))

    ops = [
        (r"sum|addition|total", " + "),
        (r"difference", " - "),
        (r"product|multiplication", " * "),
        (r"quotient|division", " / "),
        (r"remainder|modulus|mod", " % "),
    ]
    for words, op in ops:
        m = re.match(rf"^(?:the\s+)?(?:{words})\s+(?:of\s+)?(.+)$", s, flags=re.I)
        if m:
            inner = m.group(1)
            if op == " % ":
                m2 = re.match(r"^(?:when\s+)?(.+?)\s+(?:is\s+)?divided by\s+(.+)$", inner, flags=re.I)
                if m2:
                    return f"{expr_to_py(m2.group(1), known)} % {expr_to_py(m2.group(2), known)}"
            items = _operand_list(inner)
            if len(items) >= 2:
                return op.join(expr_to_py(i, known) for i in items)

    for words, fmt in (
        (r"square root", "{} ** 0.5"),
        (r"square", "{} ** 2"),
        (r"cube", "{} ** 3"),
        (r"length|size", "len({})"),
        (r"(?:data\s+)?(?:type|class|kind)", "type({})"),
        (r"absolute value", "abs({})"),
    ):
        m = re.match(rf"^(?:the\s+)?(?:{words})\s+of\s+(.+)$", s, flags=re.I)
        if m:
            return fmt.format(expr_to_py(m.group(1), known))

    m = re.match(r"^(?:the\s+)?(largest|biggest|maximum|greatest|smallest|minimum|lowest)\s+(?:of|among|between|in|from)\s+(.+)$", s, flags=re.I)
    if m:
        fn = "min" if m.group(1).lower() in ("smallest", "minimum", "lowest") else "max"
        return f"{fn}({', '.join(expr_to_py(i, known) for i in _operand_list(m.group(2)))})"

    for word, op in ((r"plus", "+"), (r"minus", "-"), (r"times|multiplied by|into", "*"),
                     (r"divided by|by", "/"), (r"mod(?:ulo)?", "%"), (r"to the power(?: of)?|power", "**")):
        m = re.match(rf"^(.+?)\s+(?:{word})\s+(.+)$", s, flags=re.I)
        if m and not re.search(r"\b(?:sum|product|difference)\b", m.group(1), flags=re.I):
            return f"{expr_to_py(m.group(1), known)} {op} {expr_to_py(m.group(2), known)}"

    if _looks_symbolic(s):
        return _normalize_symbolic(s)

    word = _strip_the(s)
    if _is_ident(word):
        w = word.lower()
        if prefer_var or w in known or len(w) == 1 or w in COMMON_VAR_NAMES or "_" in w or re.search(r"\d", w):
            return w
    if _is_ident(word) and word.lower() in known:
        return word.lower()
    return _quote(s)


_CMP = [
    (r"(?:is )?(?:above|over) or equal to|(?:is )?(?:greater|more|bigger|larger|higher) than or equal to|(?:is )?equal to or (?:greater|more|bigger|larger|higher) than|is at least|is not less than|>=|=>", ">="),
    (r"(?:is )?(?:below|under) or equal to|(?:is )?(?:less|smaller|lower|fewer) than or equal to|(?:is )?equal to or (?:less|smaller|lower) than|is at most|is not greater than|is not more than|<=|=<", "<="),
    (r"is not equal to|is different from|not equal to|does not equal|!=|is not", "!="),
    (r"is greater than|is more than|is bigger than|is larger than|is higher than|exceeds|greater than|more than|bigger than|is above|>", ">"),
    (r"is less than|is smaller than|is lower than|is fewer than|less than|smaller than|is below|<", "<"),
    (r"is equal to|is equals to|equals|equal to|is same as|==|=|is", "=="),
]


_CMP = [(re.sub(r"\bis ", "(?:is|are) ", w), op) for w, op in _CMP]


def _single_cond(s: str, known: set[str]) -> str:
    s = s.strip().strip(",").strip()
    s = re.sub(r"\s+(?:is\s+)?(?:true|correct)$", "", s, flags=re.I)
    s = re.sub(r"^(?:the\s+)?(?:value of\s+)?(?:the\s+)?(?:variable\s+)?", "", s, flags=re.I)
    s = re.sub(r"\s+(?:are|is)\s+(?=[<>=!])", " ", s)
    s = re.sub(r"\bthe\s+(?=[a-z_])", "", s, flags=re.I)
    low = s.lower()

    m = re.match(rf"^({IDENT})\s+(?:is|==)\s+(?:an?\s+)?(even|odd|positive|negative|zero)(?:\s+number)?$", low)
    if m:
        v, kind = m.group(1), m.group(2)
        return {"even": f"{v} % 2 == 0", "odd": f"{v} % 2 != 0", "positive": f"{v} > 0",
                "negative": f"{v} < 0", "zero": f"{v} == 0"}[kind]
    m = re.match(rf"^(.+?)\s+is\s+(?:not\s+)?(?:exactly\s+)?divisible\s+by\s+(.+)$", low)
    if m:
        neg = " not " in f" {low} " and "divisible" in low and re.search(r"\bis not\b", low)
        return f"{expr_to_py(m.group(1), known)} % {expr_to_py(m.group(2), known)} {'!=' if neg else '=='} 0"
    m = re.match(rf"^(.+?)\s+(?:is|are)\s+(?:completely\s+|exactly\s+|evenly\s+)?divided\s+by\s+({IDENT}|\d+)$", low)
    if m:
        return f"{expr_to_py(m.group(1), known)} % {expr_to_py(m.group(2), known)} == 0"
    m = re.match(rf"^(.+?)\s+(?:is\s+)?divided\s+by\s+(.+?)\s+(?:and\s+)?(?:gives?|leaves?|with|has)\s+(?:a\s+)?(?:remainder|reminder)\s+(?:of\s+)?(.+)$", low)
    if m:
        return f"{expr_to_py(m.group(1), known)} % {expr_to_py(m.group(2), known)} == {expr_to_py(m.group(3), known)}"

    m = re.fullmatch(rf'({IDENT}|"[^"]*")\s+(NOTIN__|IN__)\s+({IDENT}|"[^"]*")', s)
    if m:
        side = lambda t: t if t.startswith('"') else t.lower()  # noqa: E731
        return f"{side(m.group(1))} {'not in' if m.group(2) == 'NOTIN__' else 'in'} {side(m.group(3))}"
    s = s.replace("NOTIN__", "not in").replace("IN__", "in")

    mm = re.fullmatch(r"(.+?)\s*(==|!=|>=|<=|>|<)\s*(.+)", s)
    if mm:
        return f"{expr_to_py(mm.group(1), known)} {mm.group(2)} {expr_to_py(mm.group(3), known)}"

    for words, op in _CMP:
        m = re.match(rf"^(.+?)\s*(?:{words})\s*(.+)$", s, flags=re.I)
        if m and m.group(1).strip() and m.group(2).strip():
            left = expr_to_py(m.group(1), known, prefer_var=True)
            right = expr_to_py(m.group(2), known, prefer_var=True)
            return f"{left} {op} {right}"

    if _looks_symbolic(s):
        return _normalize_symbolic(s)
    return expr_to_py(s, known)


def _symbolize_cmp(s: str) -> str:
    for words, op in _CMP[:-1]:
        s = re.sub(rf"\s*(?:{words})\s*", f" {op} ", s, flags=re.I)
    s = re.sub(r"\s+(?:is equal to|is equals to|equals|equal to|is same as|is the same as)\s+", " == ", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


def cond_to_py(text: str, known: set[str]) -> str:
    s = text.strip().rstrip(":").strip()
    # membership ('ch is in "aeiou"') must not be read as 'is' = '=='
    s = re.sub(r"\s+(?:is|are)\s+not\s+(?:present\s+)?in\s+(?:the\s+)?(?:list\s+|string\s+|word\s+)?", " NOTIN__ ", s, flags=re.I)
    s = re.sub(r"\s+(?:is|are)\s+(?:present\s+)?in\s+(?:the\s+)?(?:list\s+|string\s+|word\s+)?", " IN__ ", s, flags=re.I)
    s = _symbolize_cmp(s)
    s = re.sub(r"^(?:the\s+)?condition\s+(?:that\s+)?", "", s, flags=re.I)
    s = re.sub(r"\s+then$", "", s, flags=re.I)
    pieces = re.split(r"\s+(and|or)\s+", s, flags=re.I)
    # only treat and/or as boolean connectives if every piece is a condition on its own
    if len(pieces) > 1:
        conds = pieces[0::2]
        if all(re.search(r"(?:\bis\b|[<>=!]|\bequals?\b|\bthan\b|\bdivisible\b)", c, flags=re.I) for c in conds):
            out = []
            for i, piece in enumerate(pieces):
                piece = re.sub(r"^(?:if|whether)\s+", "", piece.strip(), flags=re.I)
                out.append(piece.lower() if i % 2 else _single_cond(piece, known))
            return " ".join(out)
    return _single_cond(s, known)


# ---------------------------------------------------------------------------
# statement rules
# ---------------------------------------------------------------------------

def _input_stmt(var: str, kind: str) -> str:
    var = _clean_ident(var)
    if kind == "float":
        return f'{var} = float(input("Enter {var}: "))'
    if kind == "int":
        return f'{var} = int(input("Enter {var}: "))'
    return f'{var} = input("Enter {var}: ")'


def _input_kind(text: str) -> str:
    t = text.lower()
    if re.search(r"\b(?:float|decimal|real|fraction(?:al)?)\b", t):
        return "float"
    if re.search(r"\b(?:int|integer|numeric|number|numbers|whole|digit)\b", t):
        return "int"
    return "str"


_INPUT_INTENT = re.compile(
    r"\b(?:from (?:the )?user|by (?:the )?user|user(?:'s)? input|user input|the user|input|read|accept|enter(?:ed)?|ask|supplied)\b",
    re.I,
)


def _rule_input(s: str, known: set[str]) -> str | None:
    low = s.lower()
    if not (_INPUT_INTENT.search(low) or re.match(r"^(?:take|get|read)\b", low)):
        return None
    if re.match(r"^(?:print|display|show)\b", low):
        return None
    kind = _input_kind(low)
    filler = r"(?:(?:the|a|an|their|his|her)\s+)?"
    patterns = [
        rf"\b(?:in|into|to|inside)\s+(?:the\s+)?(?:a\s+)?(?:variable\s+)?(?:called\s+|named\s+)?({IDENT})(?:\s+(?:as|inside)\b.*)?$",
        rf"\bvariable\s+({IDENT})\b",
        rf"\b(?:for|of)\s+{filler}(?:value of\s+)?({IDENT})(?:\s+(?:from|as)\b.*)?$",
        rf"^(?:take|get|read|accept|input|enter)\s+{filler}(?:(?:integer|int|float|decimal|string|text|number|numeric|value)\s+)*(?:value\s+of\s+)?({IDENT})\b",
        rf"\buser\s+for\s+{filler}({IDENT})$",
        rf"^input\s+{filler}({IDENT})$",
        rf"^read\s+{filler}({IDENT})\s+as\b",
    ]
    stop = {"user", "the", "an", "value", "number", "integer", "float", "string", "input", "it",
            "them", "variable", "from", "decimal", "numeric", "int", "str", "text", "users", "given"}
    for pat in patterns:
        for m in re.finditer(pat, low):
            var = m.group(1)
            if var not in stop:
                return _input_stmt(var, kind)
    return None


_TARGET_RE = (
    r"\s*,?\s*\b(?:and\s+)?(?:store|assign|put|save|keep|collect|place|call)\s+"
    r"(?:(?:it|them|this|that|(?:the|their|its)\s+(?:result|answer|value|output|sum|total|product|difference))\s+)?"
    r"(?:(?:in|into|to|as|inside|on)\s+)?(?:the\s+|a\s+)?(?:new\s+)?(?:variable\s+)?(?:called\s+|named\s+)?"
    rf"({IDENT})\s*$"
)


def _target(s: str) -> str | None:
    if not re.search(r"\b(?:and|,)\s*(?:then\s+)?(?:store|assign|put|save|keep|collect|place|call)\b", s, flags=re.I):
        return None
    m = re.search(_TARGET_RE, s, flags=re.I)
    if m and m.group(1).lower() not in ({"it", "them"} | _NOT_NAMES):
        return m.group(1).lower()
    return None


def _strip_target(s: str) -> str:
    if not re.search(r"\b(?:and|,)\s*(?:then\s+)?(?:store|assign|put|save|keep|collect|place|call)\b", s, flags=re.I):
        return s
    return re.sub(_TARGET_RE, "", s, flags=re.I)


def _rule_arith(s: str, known: set[str]) -> str | None:
    target = _target(s)
    body = _strip_target(s).strip()
    low = body.lower()
    low = re.sub(r"^(?:find|calculate|compute|get|work out)\s+(?:out\s+)?", "", low)
    low = re.sub(r"\b(?:the\s+)?(?:numbers?|values?)\s+(?=\w)", "", low)

    # augmented forms: increase / decrease / add N to X / multiply X by N ...
    m = re.match(rf"^(?:increase|increment)\s+(?:the\s+)?(?:value of\s+)?(?:variable\s+)?({IDENT})(?:\s+by\s+(.+))?$", low)
    if m:
        return f"{m.group(1)} += {expr_to_py(m.group(2) or '1', known)}"
    m = re.match(rf"^(?:decrease|decrement|reduce)\s+(?:the\s+)?(?:value of\s+)?(?:variable\s+)?({IDENT})(?:\s+by\s+(.+))?$", low)
    if m:
        return f"{m.group(1)} -= {expr_to_py(m.group(2) or '1', known)}"
    m = re.match(rf"^(?:add|append|attach|insert|put)\s+(.+?)\s+(?:to|into|in)\s+(?:the\s+)?({IDENT})\s+list$", low)
    if m:
        return f"{m.group(2)}.append({expr_to_py(m.group(1), known)})"
    m = re.match(rf"^(?:add|append|attach|insert|put)\s+(.+?)\s+(?:to|into|in)\s+(?:the\s+)?list\s+({IDENT})$", low) or \
        re.match(rf"^append\s+(.+?)\s+(?:to|into)\s+(?:the\s+)?(?:list\s+)?({IDENT})$", low)
    if m:
        return f"{m.group(2)}.append({expr_to_py(m.group(1), known)})"
    if not target:
        m = re.match(rf"^(?:add|attach)\s+(.+?)\s+to\s+(?:the\s+)?(?:variable\s+)?({IDENT})$", low)
        if m:
            return f"{m.group(2)} += {expr_to_py(m.group(1), known)}"
        m = re.match(rf"^subtract\s+(.+?)\s+from\s+(?:the\s+)?(?:variable\s+)?({IDENT})$", low)
        if m:
            return f"{m.group(2)} -= {expr_to_py(m.group(1), known)}"
        m = re.match(rf"^multiply\s+(?:the\s+)?(?:variable\s+)?({IDENT})\s+by\s+(.+)$", low)
        if m:
            return f"{m.group(1)} *= {expr_to_py(m.group(2), known)}"
        m = re.match(rf"^(integer\s+|floor\s+)?divide\s+(?:the\s+)?(?:variable\s+)?({IDENT})\s+by\s+(.+)$", low) or \
            re.match(rf"^(integer\s+|floor\s+)?division\s+of\s+({IDENT})\s+by\s+(.+)$", low)
        if m:
            return f"{m.group(2)} {'//=' if m.group(1) else '/='} {expr_to_py(m.group(3), known)}"

    tgt = target or "result"
    m = re.match(r"^(?:add|sum(?:\s+up)?)\s+(?!of\b)(.+)$", low)
    if m and len(_operand_list(m.group(1))) >= 2:
        return f"{tgt} = " + " + ".join(expr_to_py(x, known) for x in _operand_list(m.group(1)))
    m = re.match(r"^subtract\s+(.+?)\s+from\s+(.+)$", low)
    if m:
        return f"{tgt} = {expr_to_py(m.group(2), known)} - {expr_to_py(m.group(1), known)}"
    m = re.match(r"^multiply\s+(.+?)(?:\s+by\s+(.+))?$", low)
    if m:
        items = _operand_list(m.group(1)) + ([m.group(2)] if m.group(2) else [])
        if len(items) >= 2:
            return f"{tgt} = " + " * ".join(expr_to_py(x, known) for x in items)
    m = re.match(r"^(integer\s+|floor\s+)?divide\s+(.+?)\s+by\s+(.+)$", low)
    if m:
        return f"{tgt} = {expr_to_py(m.group(2), known)} {'//' if m.group(1) else '/'} {expr_to_py(m.group(3), known)}"
    m = re.match(r"^(?:the\s+)?(?:remainder|reminder)\s+(?:when|of)\s+(.+?)\s+(?:is\s+)?divided by\s+(.+)$", low)
    if m:
        return f"{tgt} = {expr_to_py(m.group(1), known)} % {expr_to_py(m.group(2), known)}"
    m = re.match(r"^(?:the\s+)?(sum|difference|product|quotient|square root|square|cube|length|largest|biggest|maximum|greatest|smallest|minimum|lowest|average|mean)\s+(?:of|among|between|in|from)\s+(.+)$", low)
    if m:
        kind, rest = m.group(1), m.group(2)
        if kind in ("average", "mean"):
            items = _operand_list(rest)
            return f"{tgt} = ({' + '.join(expr_to_py(x, known) for x in items)}) / {len(items)}"
        return f"{tgt} = {expr_to_py(kind + ' of ' + rest, known)}"
    m = re.match(rf"^(?:the\s+)?length\s+of\s+(.+)$", low)
    if m:
        return f"{tgt} = len({expr_to_py(m.group(1), known)})"
    m = re.match(rf"^convert\s+({IDENT})\s+(?:in)?to\s+(?:an?\s+)?(integer|int|float|decimal|string|str|text)$", low)
    if m:
        fn = {"integer": "int", "int": "int", "float": "float", "decimal": "float"}.get(m.group(2), "str")
        return f"{m.group(1)} = {fn}({m.group(1)})"
    m = re.match(rf"^reverse\s+(?:the\s+)?(?:string\s+|list\s+|word\s+)?({IDENT})$", low)
    if m:
        return f"{m.group(1)} = {m.group(1)}[::-1]"
    return None


def _rule_assign(s: str, known: set[str]) -> str | None:
    low_full = s.strip()
    # x = expr  (already code)
    m = re.match(rf"^({IDENT})\s*(\+|-|\*|/|//|%|\*\*)?=(?!=)\s*(.+)$", low_full)
    if m:
        op = (m.group(2) or "")
        return f"{m.group(1).lower()} {op}= {_normalize_symbolic(m.group(3))}"

    pats = [
        # value first, variable last
        (rf"^(?:assign|store|put|set|save|keep|give|collect|allocate|allot|place)\s+(?:the\s+)?(?:number\s+|value\s+(?!of\b))?(.+?)\s+(?:to|in|into|inside|for)\s+(?:the\s+|a\s+)?(?:variable\s+)?(?:called\s+|named\s+)?({IDENT})$", "vx"),
        # variable first
        (rf"^(?:set|make|initiali[sz]e|update|change)\s+(?:the\s+)?(?:variable\s+)?({IDENT})\s+(?:to|as|equal to|=)\s+(.+)$", "xv"),
        (rf"^let\s+(?:the\s+)?(?:variable\s+)?({IDENT})\s+(?:be|=|equal)\s+(.+)$", "xv"),
        (rf"^({IDENT})\s+(?:equals|is equal to|becomes|is assigned)\s+(.+)$", "xv"),
        (rf"^(?:create|declare|define|make)\s+(?:a\s+|an\s+)?(?:new\s+)?(?:(?:integer|int|float|string|str)\s+)?variable\s+(?:called\s+|named\s+)?({IDENT})\s+(?:with|having|and\s+(?:assign|store|give|set)(?:\s+it)?)\s+(?:the\s+)?(?:value\s+|number\s+)?(?:of\s+)?(.+?)(?:\s+(?:in it|to it))?$", "xv"),
        (rf"^(?:create|declare|define|make)\s+(?:an?\s+)?(empty list|empty string)\s+(?:called|named)\s+({IDENT})$", "vx"),
        (rf"^(?:assign|give)\s+(?:the\s+)?(?:variable\s+)?({IDENT})\s+(?:the\s+)?(?:value\s+)(.+)$", "xv"),
        (rf"^(?:declare|create)\s+(?:a\s+|an\s+)?(?:variable\s+)?({IDENT})\s+(?:=|as)\s+(.+)$", "xv"),
    ]
    for pat, order in pats:
        m = re.match(pat, low_full, flags=re.I)
        if not m:
            continue
        if order == "vx":
            val, var = m.group(1), m.group(2)
        else:
            var, val = m.group(1), m.group(2)
        var = _clean_ident(var)
        if var in _NOT_NAMES or var == "it":
            continue
        if _INPUT_INTENT.search(val) and re.search(r"\buser\b|\binput\b", val, flags=re.I):
            return _input_stmt(var, _input_kind(val))
        val = val.strip()
        # "the sum of a and b" etc.
        arith = _rule_arith(val, known)
        if arith and arith.startswith("result = "):
            return f"{var} = {arith[len('result = '):]}"
        return f"{var} = {expr_to_py(val, known, prefer_var=False)}"
    return None


def _rule_print(s: str, known: set[str]) -> str | None:
    m = re.match(r"^(?:print(?:ing)?|display|show|output|write|say)(?:\s+out)?\s+(.+)$", s.strip(), flags=re.I)
    if not m:
        return None
    arg = m.group(1).strip()
    arg = re.sub(r"\s+(?:on|to)\s+(?:the\s+)?(?:screen|console|output)$", "", arg, flags=re.I)
    # "print X if COND" -> if COND:\n    print(X)
    mq = re.match(r'^("[^"]*")\s+if\s+(.+)$', arg)
    if mq:
        return f"if {cond_to_py(mq.group(2), known)}:\n    print({mq.group(1)})"
    mc = re.match(r"^(.+?)\s+if\s+(.+)$", arg, flags=re.I)
    if mc and not re.match(r"^[\"'“]", arg):
        return f"if {cond_to_py(mc.group(2), known)}:\n    {_print_arg(mc.group(1), known)}"
    return _print_arg(arg, known)


def _print_item(item: str, known: set[str]) -> str | None:
    """One thing inside print(...), or None if it is not clearly a value."""
    t = _strip_the(item.strip())
    if re.fullmatch(r'"[^"]*"', t) or _is_number(t):
        return t
    if _is_ident(t) and t.lower() in known:
        return t.lower()
    return None


def _print_arg(arg: str, known: set[str]) -> str:
    a = arg.strip().rstrip(".").strip()
    low = a.lower()
    if re.fullmatch(r"(?:an?\s+)?(?:blank|empty|new)\s+line|(?:a\s+)?newline", low):
        return "print()"
    m = re.fullmatch(r"(?:the\s+)?number\s+(-?\d+(?:\.\d+)?)", low)
    if m:
        return f"print({m.group(1)})"
    # '"=" 20 times' -> print("=" * 20)
    m = re.fullmatch(r'("[^"]*")\s+(\d+|' + IDENT + r')\s+times', a, flags=re.I)
    if m:
        return f"print({m.group(1)} * {m.group(2).lower()})"
    # several values: '"My name is" and name', 'a and b', 'a, b and c'
    parts = [x for x in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", a) if x.strip()]
    if len(parts) > 1:
        items = [_print_item(x, known) for x in parts]
        if all(items):
            return f"print({', '.join(items)})"
    if re.fullmatch(r'["“\'].*', a):
        return f"print({_quote(a)})"
    if re.match(r"^(?:the\s+)?(?:sum|difference|product|quotient|remainder|square|cube|length|size|type|class|kind|data type|square root|largest|smallest|maximum|minimum)\s+(?:of|among)\b", low):
        return f"print({expr_to_py(a, known)})"
    m = re.match(r"^(?:the\s+)?(?:word|message|text|string|sentence|line|greeting)s?\s+(?:that\s+)?(?:says\s+)?(.+)$", a, flags=re.I)
    if m:
        return f"print({_quote(m.group(1))})"
    m = re.match(r"^(?:the\s+)?(.+?)\s+(?:word|message|text|string|sentence)$", a, flags=re.I)
    if m:
        return f"print({_quote(m.group(1))})"
    m = re.match(rf"^(?:the\s+)?(?:value of\s+)?(?:the\s+)?variable\s+({IDENT})$", a, flags=re.I) or \
        re.match(rf"^(?:the\s+)?value of\s+(?:the\s+)?({IDENT})$", a, flags=re.I)
    if m:
        return f"print({m.group(1).lower()})"
    if _is_number(a):
        return f"print({a})"
    word = _strip_the(a)
    if _is_ident(word):
        w = word.lower()
        if w in known or len(w) == 1 or w in COMMON_VAR_NAMES or "_" in w or re.search(r"\d", w):
            return f"print({w})"
        return f"print({_quote(a)})"
    if re.match(r"^an?\s+\w+\s+\w+", a, flags=re.I) and not re.search(r"\b(?:of|plus|minus|times)\b", a, flags=re.I):
        a = re.sub(r"^an?\s+", "", a, flags=re.I)
    if re.search(r"\b(?:plus|minus|times|divided by|multiplied by)\b", low):
        return f"print({expr_to_py(a, known)})"
    if _looks_symbolic(a) and re.fullmatch(r"[\w\s.%*+\-/()]+", a):
        return f"print({_normalize_symbolic(a)})"
    return f"print({_quote(a)})"


def _rule_control(s: str, known: set[str]) -> str | None:
    low = s.lower().strip().rstrip(":").strip()
    if re.fullmatch(r"(?:else|otherwise|if not|or else|in all other cases|if not then|other ?wise)[,.]?", low):
        return "else:"
    if re.fullmatch(r"(?:stop|end|exit|break)(?: out of)?(?: the)?(?: loop)?|break", low):
        return "break"
    if re.fullmatch(r"(?:skip(?: to)?(?: the)? next(?: iteration| step)?|continue(?: the loop| with the next iteration)?|go to the next (?:iteration|round|step)|skip this (?:iteration|round))", low):
        return "continue"

    m = re.match(r"^(?:return)\s+(.+)$", s.strip(), flags=re.I)
    if m:
        return f"return {expr_to_py(m.group(1), known)}"
    m = re.match(rf"^(?:define|create|make|write)\s+(?:a\s+)?function\s+(?:called\s+|named\s+)?({IDENT})(?:\s+(?:with|that takes|taking)\s+(?:the\s+)?(?:parameters?|arguments?|inputs?)?\s*(.+))?$", s.strip(), flags=re.I)
    if m:
        plist = re.sub(r"\s+(?:parameters?|arguments?|inputs?)$", "", (m.group(2) or "").strip(), flags=re.I)
        plist = re.sub(r"^(?:an?|the)\s+(?=\S+$)", "", plist, flags=re.I)  # "with a n parameter" -> n
        params = ", ".join(_clean_ident(p) for p in _operand_list(plist))
        return f"def {m.group(1).lower()}({params}):"
    m = re.fullmatch(rf"(?:swap|exchange|interchange)\s+(?:the\s+values\s+of\s+)?({IDENT})\s+and\s+({IDENT})", s.strip(), flags=re.I)
    if m:
        a, b = m.group(1).lower(), m.group(2).lower()
        return f"{a}, {b} = {b}, {a}"
    m = re.fullmatch(rf"(?:call|run|use)\s+(?:the\s+)?(?:function\s+)?({IDENT})(?:\s+function)?(?:\s+with\s+(.+))?", s.strip(), flags=re.I)
    if m and (m.group(1).lower() in known or "function" in s.lower()):
        args = ", ".join(expr_to_py(x, known) for x in _operand_list(m.group(2) or ""))
        return f"{m.group(1).lower()}({args})"
    m = re.fullmatch(rf"(?:create|make|declare)\s+(?:an?\s+)?empty\s+(dictionary|dict|list)\s+(?:called|named)\s+({IDENT})", s.strip(), flags=re.I)
    if m:
        return f"{_clean_ident(m.group(2))} = " + ("[]" if m.group(1).lower() == "list" else "{}")
    m = re.match(rf"^import\s+(?:the\s+)?({IDENT})(?:\s+(?:module|library|package))?$", s.strip(), flags=re.I)
    if m:
        return f"import {m.group(1).lower()}"

    # else-if with an action: 'otherwise, if n<0 is true, print negative'
    m = re.match(r"^(?:else\s*,?\s*if|elif|otherwise\s*,?\s*if|if not\s*,?\s*(?:then\s+)?if)\s+(.+?)(?:\s*,\s*|\s+then\s+)(print|display|show)\s+(.+)$", s.strip(), flags=re.I)
    if m:
        return f"elif {cond_to_py(m.group(1), known)}:\n    {_print_arg(m.group(3), known)}"
    # 'otherwise print X' / 'otherwise add one to y'
    m = re.match(r"^(?:otherwise|else|if not|or else)\s*,?\s*(?:then\s+)?(?!if\b)(.+)$", s.strip(), flags=re.I)
    if m and not re.match(r"^\s*,?\s*(?:if|when)\b", m.group(1), flags=re.I):
        inner = rule_based_python(m.group(1), "\n".join(known and [f"{k} = 0" for k in known]))
        if inner and not inner.startswith(("else", "elif", "#")):
            return "else:\n" + "\n".join("    " + ln for ln in inner.split("\n"))
    # else-if
    m = re.match(r"^(?:else\s*,?\s*if|elif|otherwise\s*,?\s*if|if not\s*,?\s*(?:then\s+)?if|or else if|if not then)\s+(.+)$", low)
    if m:
        return f"elif {cond_to_py(m.group(1), known)}:"
    m = re.match(r"^(?:if not|otherwise|else)\s*,?\s*(?:then\s+)?(print|display|show)\s+(.+?)\s+if\s+(.+)$", s.strip(), flags=re.I)
    if m:
        return f"elif {cond_to_py(m.group(3), known)}:\n    {_print_arg(m.group(2), known)}"
    m = re.match(r"^(?:if|check if|check whether|when|in case)\s+(.+?)(?:\s*,\s*|\s+then\s+)(print|display|show)\s+(.+)$", s.strip(), flags=re.I)
    if m:
        return f"if {cond_to_py(m.group(1), known)}:\n    {_print_arg(m.group(3), known)}"
    m = re.match(r"^(?:if|check if|check whether|when|in case)\s+(.+)$", low)
    if m:
        return f"if {cond_to_py(m.group(1), known)}:"

    # loops
    m = re.match(r"^(?:repeat|loop|run(?: a| the)? loop|iterate|do this)\s+(\d+|" + IDENT + r")\s+times$", low)
    if m:
        return f"for i in range({m.group(1)}):"
    m = re.match(rf"^(?:start\s+|execute\s+|run\s+|use\s+|write\s+)?(?:a\s+|the\s+)?(?:for\s+)?(?:loop\s+)?(?:with\s+)?(?:for\s+)?(?:each|every)\s+(?:\w+\s+)?({IDENT})\s+in\s+(?:the\s+)?(?:list\s+|string\s+|word\s+)?({IDENT})$", low)
    if m:
        return f"for {m.group(1)} in {m.group(2)}:"
    m = re.match(rf"^(?:for\s+)?(?:each|every)\s+(?:\w+\s+)?({IDENT})\s+in\s+(?:the\s+)?({IDENT})\s+(?:list|string|word)$", low)
    if m:
        return f"for {m.group(1)} in {m.group(2)}:"
    m = re.match(rf"^(?:for\s+)?(?:each|every)\s+(?:\w+\s+)?({IDENT})\s+in\s+(?:the\s+)?list\s+of\s+({IDENT})$", low)
    if m:
        return f"for {m.group(1)} in {m.group(2)}:"
    m = re.match(rf"^(?:start\s+|execute\s+|run\s+|begin\s+)?(?:a\s+|the\s+)?for\s+loop\s*,?\s+from\s+({IDENT})\s+(\d+|{IDENT})\s+(?:to|till)\s+(\d+|{IDENT})$", low)
    if m:
        b = m.group(3)
        return f"for {m.group(1)} in range({m.group(2)}, {str(int(b) + 1) if _is_number(b) else b + ' + 1'}):"
    m = re.match(rf"^(?:start\s+|execute\s+|run\s+|begin\s+)?(?:a\s+|the\s+)?for\s+loop\s*,?\s+from\s+(\d+|{IDENT})\s+(?:to|till|until)\s+(\d+|{IDENT})$", low)
    if m:
        b = m.group(2)
        return f"for i in range({m.group(1)}, {str(int(b) + 1) if _is_number(b) else b + ' + 1'}):"
    m = re.match(rf"^(?:for\s+)?(?:each|every)\s+({IDENT})\s+from\s+(\d+|{IDENT})\s+(?:to|till|until)\s+(\d+|{IDENT})$", low)
    if m:
        b = m.group(3)
        return f"for {m.group(1)} in range({m.group(2)}, {str(int(b) + 1) if _is_number(b) else b + ' + 1'}):"
    m = re.match(rf"^(?:loop|for)\s+({IDENT})\s+(\d+|{IDENT})\s+(?:to|till)\s+(\d+|{IDENT})$", low)
    if m and m.group(1) not in ("from", "range"):
        a, b = m.group(2), m.group(3)
        b_expr = str(int(b) + 1) if _is_number(b) else f"{b} + 1"
        return f"for {m.group(1)} in range({a}, {b_expr}):"
    m = re.match(rf"^for\s+({IDENT})\s+in\s+(?:the\s+)?(?:list\s+|string\s+)?({IDENT})$", low)
    if m and m.group(2) != "range":
        return f"for {m.group(1)} in {m.group(2)}:"
    m = re.match(rf"^(?:count|go)\s+(?:from\s+)?(.+?)\s+down\s+to\s+(.+?)(?:\s+(?:using|with)\s+({IDENT}))?$", low) or \
        re.match(rf"^(?:count|go)\s+(?:from\s+)?(\d+)\s+to\s+(\d+)(?:\s+(?:using|with)\s+({IDENT}))?$", low)
    if m and not ("down" in low or int(m.group(1)) > int(m.group(2))):
        m = None
    if m:
        v = m.group(3) or "i"
        end = m.group(2)
        end_expr = str(int(end) - 1) if _is_number(end) else f"{expr_to_py(end, known)} - 1"
        return f"for {v} in range({expr_to_py(m.group(1), known)}, {end_expr}, -1):"
    m = re.match(
        rf"^(?:start\s+|execute\s+|run\s+|use\s+|begin\s+|write\s+)?(?:a\s+|the\s+)?(?:for\s+)?(?:loop\s+)?(?:with\s+|using\s+)?(?:for\s+)?(?:the\s+)?(?:variable\s+)?({IDENT})\s+(?:from|in range|in the range|ranging from|in range from|=|starting from|going from)\s+(?:of\s+)?(.+?)\s+(?:to|till|until|upto|up to|through)\s+(.+?)(?:\s+inclusive)?$",
        low,
    )
    if m and (low.startswith(("for", "loop", "start", "execute", "run", "use", "begin", "write", "repeat")) or " loop " in f" {low} "):
        v, a, b = m.group(1), m.group(2), m.group(3)
        if v in ("loop", "for", "a", "the"):
            return None
        if _is_number(a) and _is_number(b) and "." not in a + b and int(a) > int(b):
            return f"for {v} in range({a}, {int(b) - 1}, -1):"
        b_expr = str(int(b) + 1) if _is_number(b) and "." not in b else f"{expr_to_py(b, known)} + 1"
        return f"for {v} in range({expr_to_py(a, known)}, {b_expr}):"
    m = re.match(r"^(?:now\s+)?(?:start\s+|execute\s+|run\s+|use\s+|begin\s+)?(?:a\s+|the\s+)?(?:while\s+loop|loop)\s+(?:with\s+)?(?:the\s+|a\s+)?(?:condition\s+)?(?:that\s+|where\s+|if\s+|while\s+)?(.+)$", low)
    if m and not re.match(r"^\d+\s+times", m.group(1)):
        return f"while {cond_to_py(m.group(1), known)}:"
    m = re.match(r"^(?:repeat\s+|loop\s+|keep\s+\w+ing\s+)?(?:while|as long as)\s+(.+)$", low)
    if m:
        return f"while {cond_to_py(m.group(1), known)}:"
    m = re.match(r"^(?:repeat|loop)\s+until\s+(.+)$", low)
    if m:
        return f"while not ({cond_to_py(m.group(1), known)}):"
    return None


def _preclean(text: str) -> str:
    s = (text or "").strip()
    s = s.replace("‌", "").replace("‍", "")
    s = re.sub(r"\s+", " ", s)
    s = s.strip().rstrip(".!;").strip()
    s = re.sub(r"^(?:please\s+|now\s+|then\s+|next\s+|first\s+|finally\s+|step\s*\d+\s*[:.)-]?\s*)+", "", s, flags=re.I)
    s = re.sub(r"\s+(?:inside|in)\s+(?:the\s+)?(?:loop|if block|function)$", "", s, flags=re.I)
    s = re.sub(r"^(?:inside|in)\s+(?:the\s+)?(?:loop|if block|function)\s*,?\s*", "", s, flags=re.I)
    s = re.sub(r"\b(?:must|should|has to|needs to|will)\s+be\b", "is", s, flags=re.I)
    s = re.sub(r"\buser[- ](?:supplied|given|provided|entered)\b", "user input", s, flags=re.I)
    s = re.sub(r"\ba variable (called|named)\b", r"variable \1", s, flags=re.I)
    s = re.sub(r"(\d)\s*,\s*(\d{3})\b", r"\1\2", s)  # 19,235 -> 19235
    # straighten fancy quotes, close an unterminated quote
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    if s.count('"') % 2 == 1:
        s += '"'
    return replace_number_words(s)


def rule_based_python(text: str, context: str = "") -> str | None:
    known = _context_vars(context)
    s = _preclean(text)
    if not s:
        return None
    # fix the case of identifiers outside strings but keep quoted text as typed
    m = re.match(r"^(.+?)\s*,?\s+and\s+(?:then\s+)?(?:print|display|show)(?:\s+(?:it|the result|the answer))?$", s, flags=re.I)
    if m:
        inner = _rule_arith(m.group(1), known)
        if inner and "\n" not in inner:
            mr = re.fullmatch(r"result = (.+)", inner)
            return _finalize(f"print({mr.group(1)})" if mr else inner + "\nprint(" + inner.split(" ")[0] + ")")
    for rule in (_rule_control, _rule_print, _rule_input, _rule_arith, _rule_assign):
        code = rule(s, known)
        if code:
            return _finalize(code)
    return None


def _finalize(code: str) -> str:
    lines = []
    for line in code.split("\n"):
        indent = re.match(r"^\s*", line).group(0)
        lines.append(indent + _lower_idents(line.strip()))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# dataset fuzzy match + full pipeline
# ---------------------------------------------------------------------------

def load_dataset() -> list[dict]:
    global _DATASET_CACHE
    if _DATASET_CACHE is None:
        try:
            with open(DATASET_PATH, "r", encoding="utf-8") as f:
                _DATASET_CACHE = json.load(f)
        except Exception:
            _DATASET_CACHE = []
    return _DATASET_CACHE


def dataset_match(english: str, threshold: float = 0.85) -> tuple[str | None, float]:
    query = english.lower().strip()
    best_score, best_code = 0.0, None
    for item in load_dataset():
        item_text = str(item.get("text", "")).lower().strip()
        if not item_text:
            continue
        score = SequenceMatcher(None, query, item_text).ratio()
        if score > best_score:
            best_score, best_code = score, item.get("code", "")
    if best_code and best_score >= threshold:
        return _tidy_dataset_code(best_code), best_score
    return None, best_score


def _tidy_dataset_code(code: str) -> str:
    lines = [ln.rstrip() for ln in code.replace("\r", "").split("\n") if ln.strip()]
    if not lines:
        return code
    first = lines[0].strip()
    rest = ["    " + ln.strip() for ln in lines[1:]]
    return _lower_idents("\n".join([first] + rest))


def generate_code(english: str, context: str = "", use_model: bool = True) -> dict:
    """Return {"code", "source"} for one English algorithm sentence."""
    english = (english or "").strip()
    if not english:
        return {"code": "", "source": "empty"}

    code = rule_based_python(english, context)
    if code:
        # safety net: an operator split by a space ("> =") is a SyntaxError in Python
        # (only outside quoted text: the student's own strings are never changed)
        code = "".join(part if part[:1] in "\"'" else re.sub(r"([<>!=]) =(?=\s)", r"\1=", part)
                       for part in re.split(r"(\"[^\"]*\"|'[^']*')", code))
        return {"code": code, "source": "rules"}

    if use_model:
        try:
            from .local_model import model_generate  # type: ignore
        except ImportError:  # when run as a plain script
            try:
                from local_model import model_generate  # type: ignore
            except ImportError:
                model_generate = None  # type: ignore
        if model_generate is not None:
            out = model_generate(english)
            if out and _valid_python_line(out):
                return {"code": _tidy_dataset_code(out), "source": "codet5"}

    match, _score = dataset_match(english)
    if match:
        return {"code": match, "source": "dataset"}

    return {"code": f"# {english}", "source": "fallback"}


def _valid_python_line(code: str) -> bool:
    """Accept a model output if it parses on its own, or as a block header."""
    c = code.strip()
    if not c:
        return False
    for candidate in (c, c + "\n    pass"):
        try:
            ast.parse(candidate.replace("\n", "\n"))
            return True
        except SyntaxError:
            continue
    return False


def warm_up() -> str:
    """Load the dataset and, if present, the local CodeT5 model. Returns the model status."""
    dataset_match("print a")
    try:
        try:
            from .local_model import load, status  # type: ignore
        except ImportError:
            from local_model import load, status  # type: ignore
        load()
        return status()
    except Exception as e:  # pragma: no cover
        return f"unavailable ({e})"
