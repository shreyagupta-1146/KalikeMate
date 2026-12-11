"""Builds the 50-question quiz banks (src/data/quizBank.json).

Concept questions are written by hand. Code questions ("what does this print?",
"which error?") are generated from templates and the right answer is found by actually
running the code, so every answer key is checked by Python itself.

Run:  python tools/make_quiz_bank.py      (deterministic: fixed random seed)
"""
from __future__ import annotations

import contextlib
import io
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "src" / "data" / "quizBank.json"
rng = random.Random(2026)
OUTPUT_Q = "ಈ ಕೋಡ್‌ನ ಔಟ್‌ಪುಟ್ ಏನು?"
ERROR_Q = "ಈ ಕೋಡ್ ಚಲಾಯಿಸಿದಾಗ ಯಾವ ದೋಷ (error) ಬರುತ್ತದೆ?"


def run(code: str) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(code, {})
    return "\n".join(ln.rstrip() for ln in buf.getvalue().rstrip().split("\n"))


def error_of(code: str) -> str:
    try:
        compile(code, "<quiz>", "exec")
    except SyntaxError as e:
        return type(e).__name__
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(code, {})
    except Exception as e:  # noqa: BLE001
        return type(e).__name__
    return "ದೋಷ ಇಲ್ಲ"


def mcq(question: str, right: str, wrong: list[str], code: str | None = None) -> dict:
    opts, seen = [right], {right}
    for w in wrong:
        if w not in seen and len(opts) < 4:
            opts.append(w)
            seen.add(w)
    assert len(opts) == 4, (question, code, opts)
    rng.shuffle(opts)
    q = {"question": question, "options": [{"answerText": o, "isCorrect": o == right} for o in opts]}
    if code:
        q["code"] = code
    return q


def out_q(code: str, wrong: list[str]) -> dict:
    """Output question: the right answer is whatever Python prints."""
    right = run(code)
    wrong = [w for w in wrong if w != right] + ["ದೋಷ (Error)", "ಏನೂ ಮುದ್ರಿಸುವುದಿಲ್ಲ", "None"]
    return mcq(OUTPUT_Q, right, wrong, code)


def err_q(code: str) -> dict:
    right = error_of(code)
    pool = ["SyntaxError", "NameError", "TypeError", "ValueError", "ZeroDivisionError",
            "IndexError", "IndentationError", "KeyError", "AttributeError", "ದೋಷ ಇಲ್ಲ"]
    if right == "IndentationError":
        pool.remove("SyntaxError")  # IndentationError is a kind of SyntaxError: avoid two right answers
    wrong = [p for p in pool if p != right]
    rng.shuffle(wrong)
    return mcq(ERROR_Q, right, wrong, code)


def concept(q: str, right: str, *wrong: str) -> dict:
    return mcq(q, right, list(wrong))


def fill(bank: list[dict], gen, n: int = 50) -> list[dict]:
    seen = {(q["question"], q.get("code")) for q in bank}
    tries = 0
    while len(bank) < n:
        tries += 1
        assert tries < 5000, "generator ran out of variety"
        q = gen()
        key = (q["question"], q.get("code"))
        if key not in seen:
            seen.add(key)
            bank.append(q)
    return bank[:n]


# ---------------------------------------------------------------- 1. print
def print_bank() -> list[dict]:
    b = [
        concept("ಪೈಥಾನ್‌ನಲ್ಲಿ ಪರದೆಯ ಮೇಲೆ ಏನನ್ನಾದರೂ ತೋರಿಸಲು ಯಾವ ಫಂಕ್ಷನ್ ಬಳಸುತ್ತೇವೆ?", "print()", "input()", "show()", "display()"),
        concept("print() ಪ್ರತಿ ಬಾರಿ ಕೊನೆಯಲ್ಲಿ ಏನನ್ನು ಸೇರಿಸುತ್ತದೆ (ಡೀಫಾಲ್ಟ್ ಆಗಿ)?", "ಹೊಸ ಸಾಲು (\\n)", "ಸ್ಪೇಸ್", "ಅಲ್ಪವಿರಾಮ", "ಏನೂ ಇಲ್ಲ"),
        concept("print('a', 'b') ಯಲ್ಲಿ ಎರಡು ಮೌಲ್ಯಗಳ ನಡುವೆ ಡೀಫಾಲ್ಟ್ ಆಗಿ ಏನು ಬರುತ್ತದೆ?", "ಒಂದು ಸ್ಪೇಸ್", "ಅಲ್ಪವಿರಾಮ", "ಹೊಸ ಸಾಲು", "ಏನೂ ಇಲ್ಲ"),
        concept("ಮೌಲ್ಯಗಳ ನಡುವಿನ ಗುರುತನ್ನು ಬದಲಾಯಿಸಲು print() ನಲ್ಲಿ ಯಾವ ಆಯ್ಕೆ ಬಳಸುತ್ತೇವೆ?", "sep", "end", "gap", "split"),
        concept("ಕೊನೆಯ ಹೊಸ ಸಾಲನ್ನು ಬದಲಾಯಿಸಲು print() ನಲ್ಲಿ ಯಾವ ಆಯ್ಕೆ ಬಳಸುತ್ತೇವೆ?", "end", "sep", "stop", "last"),
        concept("ಪಠ್ಯವನ್ನು (string) ಮುದ್ರಿಸಲು ಅದನ್ನು ಹೇಗೆ ಬರೆಯಬೇಕು?", "ಉದ್ಧರಣ ಚಿಹ್ನೆಗಳ ಒಳಗೆ (\" \" ಅಥವಾ ' ')", "ಆವರಣ [ ] ಒಳಗೆ", "ಏನೂ ಬೇಡ", "# ನಂತರ"),
        concept("ಕೆಳಗಿನವುಗಳಲ್ಲಿ ಯಾವುದು ಸರಿಯಾದ print ಹೇಳಿಕೆ?", "print(\"ನಮಸ್ಕಾರ\")", "print \"ನಮಸ್ಕಾರ\"", "Print(\"ನಮಸ್ಕಾರ\")", "print(ನಮಸ್ಕಾರ\")"),
        concept("f-string ಹೇಗೆ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ?", "f\"...\"", "s\"...\"", "#\"...\"", "%\"...\""),
        concept("print(\"ಹೆಸರು:\", name) ಯಲ್ಲಿ name ಏನು?", "ಒಂದು ವೇರಿಯಬಲ್", "ಒಂದು ಪಠ್ಯ", "ಒಂದು ದೋಷ", "ಒಂದು ಕಾಮೆಂಟ್"),
        concept("# ಚಿಹ್ನೆಯಿಂದ ಪ್ರಾರಂಭವಾಗುವ ಸಾಲು ಏನು?", "ಕಾಮೆಂಟ್ (ಪೈಥಾನ್ ಅದನ್ನು ಚಲಾಯಿಸುವುದಿಲ್ಲ)", "print ಹೇಳಿಕೆ", "ದೋಷ", "ವೇರಿಯಬಲ್"),
        concept("ಖಾಲಿ ಸಾಲನ್ನು ಮುದ್ರಿಸಲು ಯಾವುದು ಸರಿ?", "print()", "print(\" \"\"\")", "print[]", "empty()"),
        concept("ಪಠ್ಯದೊಳಗೆ ಹೊಸ ಸಾಲು ತರಲು ಯಾವ ಚಿಹ್ನೆ?", "\\n", "\\t", "//", "/n"),
        concept("ಪಠ್ಯದೊಳಗೆ ಟ್ಯಾಬ್ ಜಾಗ ತರಲು ಯಾವ ಚಿಹ್ನೆ?", "\\t", "\\n", "\\s", "/t"),
        concept("ಪೈಥಾನ್ ದೊಡ್ಡ/ಸಣ್ಣ ಅಕ್ಷರಗಳ ವ್ಯತ್ಯಾಸ ನೋಡುತ್ತದೆಯೇ (Print vs print)?", "ಹೌದು, Print ತಪ್ಪು", "ಇಲ್ಲ, ಎರಡೂ ಒಂದೇ", "ಕೆಲವೊಮ್ಮೆ ಮಾತ್ರ", "ಕೇವಲ ಸಂಖ್ಯೆಗಳಿಗೆ"),
    ]
    words = ["ನಮಸ್ಕಾರ", "Hi", "Python", "ಕನ್ನಡ", "OK"]

    def gen():
        k = rng.randrange(8)
        a, c = rng.randint(2, 20), rng.randint(2, 9)
        w1, w2 = rng.sample(words, 2)
        if k == 0:
            code = f'print("{w1}", "{w2}")'
            return out_q(code, [f"{w1}{w2}", f"{w1},{w2}", f'"{w1}" "{w2}"'])
        if k == 1:
            code = f'print("{w1}", "{w2}", sep="-")'
            return out_q(code, [f"{w1} {w2}", f"{w1}{w2}", f"{w1} - {w2}"])
        if k == 2:
            code = f'print("{w1}", end="")\nprint("{w2}")'
            return out_q(code, [f"{w1}\n{w2}", f"{w1} {w2}", f"{w2}{w1}"])
        if k == 3:
            code = f"print({a} + {c})"
            return out_q(code, [f"{a} + {c}", f"{a}{c}", str(a * c)])
        if k == 4:
            code = f'print("{a}" + "{c}")'
            return out_q(code, [str(a + c), f"{a} + {c}", f"{a} {c}"])
        if k == 5:
            code = f'x = {a}\nprint(f"x = {{x}}")'
            return out_q(code, ["x = {x}", f"x = x", f"{a} = {a}"])
        if k == 6:
            code = f'print("{w1}" * {c % 3 + 2})'
            return out_q(code, [w1, f"{w1} " * (c % 3 + 2), f"{w1}*{c % 3 + 2}"])
        code = f'print({a}, {c}, sep=", ")'
        return out_q(code, [f"{a} {c}", f"{a}{c}", f"({a}, {c})"])

    return fill(b, gen)


# ---------------------------------------------------------------- 2. data types
def datatype_bank() -> list[dict]:
    b = [
        concept("7.5 ರ ಡೇಟಾ ಪ್ರಕಾರ ಯಾವುದು?", "float", "int", "str", "bool"),
        concept("\"ಪೈಥಾನ್\" ನ ಡೇಟಾ ಪ್ರಕಾರ ಯಾವುದು?", "str", "int", "list", "char"),
        concept("True ಮತ್ತು False ಯಾವ ಡೇಟಾ ಪ್ರಕಾರ?", "bool", "str", "int", "float"),
        concept("[1, 2, 3] ಯಾವ ಡೇಟಾ ಪ್ರಕಾರ?", "list", "tuple", "dict", "set"),
        concept("(1, 2, 3) ಯಾವ ಡೇಟಾ ಪ್ರಕಾರ?", "tuple", "list", "set", "dict"),
        concept("{\"a\": 1} ಯಾವ ಡೇಟಾ ಪ್ರಕಾರ?", "dict", "set", "list", "tuple"),
        concept("ಯಾವ ಡೇಟಾ ಪ್ರಕಾರವನ್ನು ಬದಲಾಯಿಸಲು ಆಗುವುದಿಲ್ಲ (immutable)?", "tuple", "list", "dict", "set"),
        concept("ಒಂದು ಮೌಲ್ಯದ ಡೇಟಾ ಪ್ರಕಾರ ತಿಳಿಯಲು ಯಾವ ಫಂಕ್ಷನ್?", "type()", "kind()", "data()", "class()"),
        concept("\"25\" ಅನ್ನು ಪೂರ್ಣಾಂಕವಾಗಿ ಬದಲಾಯಿಸಲು ಯಾವುದು?", "int(\"25\")", "str(25)", "float[25]", "number(\"25\")"),
        concept("input() ಯಾವಾಗಲೂ ಯಾವ ಡೇಟಾ ಪ್ರಕಾರವನ್ನು ಕೊಡುತ್ತದೆ?", "str", "int", "float", "bool"),
        concept("ಯಾವ ಡೇಟಾ ಪ್ರಕಾರದಲ್ಲಿ ಪುನರಾವರ್ತಿತ ಮೌಲ್ಯಗಳು ಇರುವುದಿಲ್ಲ?", "set", "list", "tuple", "str"),
        concept("ಪಟ್ಟಿಯ (list) ಮೊದಲ ಅಂಶದ ಸೂಚ್ಯಂಕ (index) ಎಷ್ಟು?", "0", "1", "-1", "ಯಾವುದೂ ಅಲ್ಲ"),
        concept("None ಎಂದರೆ ಏನು?", "ಯಾವುದೇ ಮೌಲ್ಯ ಇಲ್ಲ ಎಂಬ ವಿಶೇಷ ಮೌಲ್ಯ", "ಸೊನ್ನೆ", "ಖಾಲಿ ಪಠ್ಯ", "False ನ ಇನ್ನೊಂದು ಹೆಸರು"),
        concept("ಕೆಳಗಿನವುಗಳಲ್ಲಿ ಯಾವುದು ಅನುಕ್ರಮ (sequence) ಡೇಟಾ ಪ್ರಕಾರ?", "str", "int", "float", "bool"),
        concept("3 + 4j ಯಾವ ಡೇಟಾ ಪ್ರಕಾರ?", "complex", "float", "int", "str"),
    ]
    vals = ["7", "7.0", "'7'", "True", "[7]", "(7,)", "{7}", "{'k': 7}", "None", "3 + 4j", "'True'", "7 / 7", "7 // 7"]

    def gen():
        k = rng.randrange(7)
        if k == 0:
            v = rng.choice(vals)
            code = f"print(type({v}).__name__)"
            return out_q(code, ["int", "float", "str", "bool", "list", "tuple"])
        a, c = rng.randint(2, 30), rng.randint(2, 9)
        if k == 1:
            code = f'print(int("{a}") + {c})'
            return out_q(code, [f"{a}{c}", f"{a} + {c}", "TypeError"])
        if k == 2:
            code = f"print(float({a}))"
            return out_q(code, [str(a), f"{a}.00", f"{a},0"])
        if k == 3:
            code = f"print(int({a}.{c}))"
            return out_q(code, [f"{a}.{c}", str(a + 1), f"{a}.0"])
        if k == 4:
            items = rng.sample(range(1, 20), 4)
            i = rng.randrange(-2, 4)
            code = f"nums = {items}\nprint(nums[{i}])"
            return out_q(code, [str(x) for x in items] + ["IndexError"])
        if k == 5:
            s = rng.choice(["Python", "Kannada", "Bengaluru", "Mysuru"])
            code = f'print(len("{s}"))'
            n = len(s)
            return out_q(code, [str(n - 1), str(n + 1), s])
        s = rng.choice(["Python", "Kannada", "Mysuru"])
        i = rng.randrange(0, 4)
        code = f'word = "{s}"\nprint(word[{i}])'
        return out_q(code, [s[i + 1], s[i - 1] if i else s[-1], str(i)])

    return fill(b, gen)


# ---------------------------------------------------------------- 3. variables
def variable_bank() -> list[dict]:
    b = [
        concept("ವೇರಿಯೇಬಲ್ ಎಂದರೇನು?", "ಮೆಮೊರಿಯಲ್ಲಿ ಸಂಗ್ರಹವಾಗಿರುವ ಮೌಲ್ಯವನ್ನು ಸೂಚಿಸುವ ಹೆಸರು", "ಯಾವಾಗಲೂ ಒಂದೇ ಮೌಲ್ಯ", "ಒಂದು ಕಾಮೆಂಟ್", "ಒಂದು ದೋಷ"),
        concept("ವೇರಿಯೇಬಲ್ ಘೋಷಿಸಲು ಯಾವುದು ತಪ್ಪು ಹೆಸರು?", "1_var", "var_1", "var1", "_var"),
        concept("ಕೆಳಗಿನವುಗಳಲ್ಲಿ ಯಾವುದು ಸರಿಯಾದ ವೇರಿಯಬಲ್ ಹೆಸರು?", "var_1", "var@1", "if", "my var"),
        concept("ಕೆಳಗಿನವುಗಳಲ್ಲಿ ಯಾವುದು ಸರಿಯಾದ ನಿಯೋಜನೆ (assignment)?", "a = 1", "a == 1", "1 = a", "a -> 1"),
        concept("ಪೈಥಾನ್ ಕೀವರ್ಡ್ (if, for, while) ಅನ್ನು ವೇರಿಯಬಲ್ ಹೆಸರಾಗಿ ಬಳಸಬಹುದೇ?", "ಇಲ್ಲ", "ಹೌದು", "ಕೇವಲ ದೊಡ್ಡ ಅಕ್ಷರದಲ್ಲಿ", "ಕೇವಲ ಲೂಪ್ ಒಳಗೆ"),
        concept("age ಮತ್ತು Age ಒಂದೇ ವೇರಿಯಬಲ್‌ಗಳೇ?", "ಇಲ್ಲ, ಬೇರೆ ಬೇರೆ", "ಹೌದು, ಒಂದೇ", "ದೋಷ ಬರುತ್ತದೆ", "ಕೇವಲ ಸಂಖ್ಯೆಗಳಿಗೆ ಒಂದೇ"),
        concept("ಬಳಕೆದಾರರಿಂದ ಮೌಲ್ಯ ಪಡೆಯಲು ಯಾವ ಫಂಕ್ಷನ್?", "input()", "print()", "get()", "read()"),
        concept("ಬಳಕೆದಾರರಿಂದ ಪೂರ್ಣಾಂಕ ಪಡೆಯಲು ಸರಿಯಾದ ಸಾಲು ಯಾವುದು?", "n = int(input())", "n = input(int)", "int n = input()", "n = integer(input)"),
        concept("ವೇರಿಯಬಲ್ ಹೆಸರಿನಲ್ಲಿ ಸ್ಪೇಸ್ ಇರಬಹುದೇ?", "ಇಲ್ಲ, _ ಬಳಸಿ (my_age)", "ಹೌದು", "ಕೇವಲ ಕೊನೆಯಲ್ಲಿ", "ಕೇವಲ ಮೊದಲಲ್ಲಿ"),
        concept("x, y = 1, 2 ಸಾಲು ಏನು ಮಾಡುತ್ತದೆ?", "x ಗೆ 1, y ಗೆ 2 ನಿಯೋಜಿಸುತ್ತದೆ", "ದೋಷ", "x ಗೆ (1,2)", "y ಗೆ 1"),
        concept("ಒಂದೇ ವೇರಿಯಬಲ್‌ಗೆ ಎರಡನೇ ಬಾರಿ ಮೌಲ್ಯ ನಿಯೋಜಿಸಿದರೆ ಏನಾಗುತ್ತದೆ?", "ಹಳೆಯ ಮೌಲ್ಯ ಬದಲಾಗುತ್ತದೆ", "ದೋಷ ಬರುತ್ತದೆ", "ಎರಡೂ ಉಳಿಯುತ್ತವೆ", "ಹೊಸ ಮೌಲ್ಯ ತಿರಸ್ಕರಿಸಲ್ಪಡುತ್ತದೆ"),
        concept("count += 1 ಯಾವುದಕ್ಕೆ ಸಮ?", "count = count + 1", "count = 1", "count == count + 1", "count + 1 = count"),
        concept("ಪೈಥಾನ್‌ನಲ್ಲಿ ವೇರಿಯಬಲ್‌ನ ಡೇಟಾ ಪ್ರಕಾರ ಮೊದಲೇ ಹೇಳಬೇಕೇ?", "ಇಲ್ಲ, ಪೈಥಾನ್ ತಾನೇ ಕಂಡುಕೊಳ್ಳುತ್ತದೆ", "ಹೌದು, ಯಾವಾಗಲೂ", "ಕೇವಲ int ಗೆ", "ಕೇವಲ str ಗೆ"),
    ]

    def gen():
        k = rng.randrange(6)
        a, c, d = rng.randint(1, 20), rng.randint(1, 9), rng.randint(2, 5)
        if k == 0:
            code = f"a = {a}\na = a + {c}\nprint(a)"
            return out_q(code, [str(a), str(c), f"{a}{c}"])
        if k == 1:
            code = f"x = {a}\ny = x\nx = {c}\nprint(y)"
            return out_q(code, [str(c), "x", str(a + c)])
        if k == 2:
            code = f"a = {a}\nb = {c}\na, b = b, a\nprint(a, b)"
            return out_q(code, [f"{a} {c}", f"{a} {a}", f"{c} {c}"])
        if k == 3:
            code = f"n = {a}\nn += {c}\nn *= {d}\nprint(n)"
            return out_q(code, [str(a + c * d), str(a * d + c), str(a + c)])
        if k == 4:
            code = f"x = y = {a}\ny = y - {c}\nprint(x, y)"
            return out_q(code, [f"{a - c} {a - c}", f"{a} {a}", f"{a - c} {a}"])
        name = rng.choice(["ರವಿ", "Asha", "Kiran"])
        code = f'name = "{name}"\nmsg = "Hi " + name\nprint(msg)'
        return out_q(code, ["Hi name", f"Hi+{name}", "msg"])

    return fill(b, gen)


# ---------------------------------------------------------------- 4. operators
def operator_bank() -> list[dict]:
    b = [
        concept("% ನಿರ್ವಾಹಕ (operator) ಏನು ಕೊಡುತ್ತದೆ?", "ಭಾಗಾಕಾರದ ಶೇಷ", "ಶೇಕಡಾ", "ಭಾಗಲಬ್ಧ", "ಘಾತ"),
        concept("// ನಿರ್ವಾಹಕ ಏನು ಮಾಡುತ್ತದೆ?", "ಪೂರ್ಣಾಂಕ ಭಾಗಾಕಾರ (ದಶಮಾಂಶ ಬಿಡುತ್ತದೆ)", "ಕಾಮೆಂಟ್", "ಸಾಮಾನ್ಯ ಭಾಗಾಕಾರ", "ವರ್ಗಮೂಲ"),
        concept("** ನಿರ್ವಾಹಕ ಏನು?", "ಘಾತ (power)", "ಗುಣಾಕಾರ ಎರಡು ಬಾರಿ", "ಕಾಮೆಂಟ್", "ಭಾಗಾಕಾರ"),
        concept("== ಮತ್ತು = ನಡುವಿನ ವ್ಯತ್ಯಾಸವೇನು?", "== ಹೋಲಿಸುತ್ತದೆ, = ನಿಯೋಜಿಸುತ್ತದೆ", "ಎರಡೂ ಒಂದೇ", "= ಹೋಲಿಸುತ್ತದೆ", "== ನಿಯೋಜಿಸುತ್ತದೆ"),
        concept("'ಸಮವಲ್ಲ' ಎಂದು ಹೋಲಿಸಲು ಯಾವ ನಿರ್ವಾಹಕ?", "!=", "<>", "=!", "not="),
        concept("and ನಿರ್ವಾಹಕ ಯಾವಾಗ True ಕೊಡುತ್ತದೆ?", "ಎರಡೂ ಷರತ್ತುಗಳು True ಆದಾಗ", "ಒಂದು True ಆದರೆ ಸಾಕು", "ಎರಡೂ False ಆದಾಗ", "ಯಾವಾಗಲೂ"),
        concept("or ನಿರ್ವಾಹಕ ಯಾವಾಗ True ಕೊಡುತ್ತದೆ?", "ಕನಿಷ್ಠ ಒಂದು ಷರತ್ತು True ಆದಾಗ", "ಎರಡೂ True ಆದಾಗ ಮಾತ್ರ", "ಎರಡೂ False ಆದಾಗ", "ಎಂದಿಗೂ ಇಲ್ಲ"),
        concept("ಪೈಥಾನ್‌ನಲ್ಲಿ ಮೊದಲು ಯಾವುದು ಲೆಕ್ಕವಾಗುತ್ತದೆ: + ಅಥವಾ * ?", "*", "+", "ಎಡದಿಂದ ಬಲಕ್ಕೆ ಯಾವುದು ಮೊದಲು ಬಂದರೂ", "ಎರಡೂ ಒಟ್ಟಿಗೆ"),
        concept("/ ನಿರ್ವಾಹಕ ಯಾವಾಗಲೂ ಯಾವ ಪ್ರಕಾರ ಕೊಡುತ್ತದೆ?", "float", "int", "str", "bool"),
        concept("in ನಿರ್ವಾಹಕ ಏನು ಪರಿಶೀಲಿಸುತ್ತದೆ?", "ಒಂದು ಅಂಶ ಸಂಗ್ರಹದಲ್ಲಿ ಇದೆಯೇ", "ಎರಡು ಸಂಖ್ಯೆಗಳ ಮೊತ್ತ", "ಇನ್‌ಪುಟ್ ಬಂದಿದೆಯೇ", "ವೇರಿಯಬಲ್ ಹೆಸರು"),
        concept("x += 3 ಎಂದರೇನು?", "x = x + 3", "x = 3", "x == x + 3", "x = +3"),
    ]
    ops = ["+", "-", "*", "//", "%", "**"]

    def gen():
        k = rng.randrange(6)
        a, c = rng.randint(2, 20), rng.randint(2, 6)
        if k == 0:
            op = rng.choice(ops)
            if op == "**":
                a = rng.randint(2, 5)
            code = f"print({a} {op} {c})"
            r = eval(f"{a} {op} {c}")
            return out_q(code, [str(r + 1), str(r - 1), str(eval(f"{a} {'*' if op != '*' else '+'} {c}")), f"{a}{op}{c}"])
        if k == 1:
            d = rng.randint(2, 5)
            code = f"print({a} + {c} * {d})"
            return out_q(code, [str((a + c) * d), str(a + c + d), str(a * c * d)])
        if k == 2:
            code = f"print({a * c} / {c})"
            return out_q(code, [str(a), f"{a}.00", str(a * c)])
        if k == 3:
            code = f"print({a} > {c} and {c} > {a})"
            return out_q(code, ["True", "False", "None", "1"])
        if k == 4:
            code = f"print({a} % 2 == 0)"
            return out_q(code, ["True", "False", "0", "1"])
        code = f"x = {a}\nx -= {c}\nx *= 2\nprint(x)"
        return out_q(code, [str(a - c * 2), str((a - c)), str(a * 2 - c)])

    return fill(b, gen)


# ---------------------------------------------------------------- 5. conditionals
def conditional_bank() -> list[dict]:
    b = [
        concept("ಷರತ್ತು ನಿಜವಾಗಿದ್ದರೆ ಮಾತ್ರ ಕೋಡ್ ಚಲಾಯಿಸಲು ಯಾವ ಹೇಳಿಕೆ?", "if", "for", "while", "print"),
        concept("if ಷರತ್ತು ಸುಳ್ಳಾದರೆ ಚಲಾಯಿಸಬೇಕಾದ ಭಾಗ ಯಾವುದು?", "else", "elif", "then", "otherwise"),
        concept("ಅನೇಕ ಷರತ್ತುಗಳನ್ನು ಒಂದರ ನಂತರ ಒಂದು ಪರಿಶೀಲಿಸಲು ಯಾವುದು?", "elif", "else if", "elseif", "ifelse"),
        concept("if ಸಾಲಿನ ಕೊನೆಯಲ್ಲಿ ಯಾವ ಚಿಹ್ನೆ ಬೇಕು?", ":", ";", ".", "{"),
        concept("ಪೈಥಾನ್‌ನಲ್ಲಿ ಇಂಡೆಂಟೇಶನ್ ಏನನ್ನು ಸೂಚಿಸುತ್ತದೆ?", "ಕೋಡ್‌ನ ಬ್ಲಾಕ್ (ಯಾವ ಸಾಲುಗಳು if ಒಳಗಿವೆ)", "ಕಾಮೆಂಟ್", "ಸುಂದರವಾಗಿ ಕಾಣಲು ಮಾತ್ರ", "ಏನೂ ಇಲ್ಲ"),
        concept("if ಷರತ್ತು ಪೂರೈಸದಿದ್ದರೆ ಮತ್ತು else ಇಲ್ಲದಿದ್ದರೆ ಏನಾಗುತ್ತದೆ?", "if ಬ್ಲಾಕ್ ಬಿಟ್ಟು ಮುಂದಿನ ಸಾಲು ಚಲಿಸುತ್ತದೆ", "ದೋಷ", "ಪ್ರೋಗ್ರಾಂ ನಿಲ್ಲುತ್ತದೆ", "if ಬ್ಲಾಕ್ ಚಲಿಸುತ್ತದೆ"),
        concept("ಒಂದು if ಗೆ ಎಷ್ಟು elif ಇರಬಹುದು?", "ಎಷ್ಟಾದರೂ", "ಒಂದು ಮಾತ್ರ", "ಎರಡು", "ಯಾವುದೂ ಇಲ್ಲ"),
        concept("ಒಂದು if ಗೆ ಎಷ್ಟು else ಇರಬಹುದು?", "ಗರಿಷ್ಠ ಒಂದು", "ಎಷ್ಟಾದರೂ", "ಕನಿಷ್ಠ ಎರಡು", "ಯಾವಾಗಲೂ ಒಂದು ಬೇಕು"),
        concept("ಸಂಖ್ಯೆ ಸಮ (even) ಎಂದು ಪರಿಶೀಲಿಸಲು ಯಾವ ಷರತ್ತು?", "n % 2 == 0", "n / 2 == 0", "n // 2 == 1", "n % 2 == 1"),
        concept("if ಒಳಗೆ ಇನ್ನೊಂದು if ಬರೆಯುವುದನ್ನು ಏನೆನ್ನುತ್ತಾರೆ?", "ನೆಸ್ಟೆಡ್ if", "ಲೂಪ್", "ಫಂಕ್ಷನ್", "ದೋಷ"),
    ]

    def gen():
        k = rng.randrange(5)
        a, c = rng.randint(-10, 30), rng.randint(0, 20)
        if k == 0:
            code = f"x = {a}\nif x > {c}:\n    print(\"ದೊಡ್ಡದು\")\nelse:\n    print(\"ಚಿಕ್ಕದು\")"
            return out_q(code, ["ದೊಡ್ಡದು", "ಚಿಕ್ಕದು", "ದೊಡ್ಡದು\nಚಿಕ್ಕದು", "ಏನೂ ಮುದ್ರಿಸುವುದಿಲ್ಲ"])
        if k == 1:
            code = f"n = {a}\nif n > 0:\n    print(\"ಧನ\")\nelif n < 0:\n    print(\"ಋಣ\")\nelse:\n    print(\"ಸೊನ್ನೆ\")"
            return out_q(code, ["ಧನ", "ಋಣ", "ಸೊನ್ನೆ", "ಧನ\nಸೊನ್ನೆ"])
        if k == 2:
            m = rng.randint(20, 100)
            code = (f"marks = {m}\nif marks >= 85:\n    print(\"A\")\nelif marks >= 60:\n    print(\"B\")\n"
                    f"elif marks >= 35:\n    print(\"C\")\nelse:\n    print(\"Fail\")")
            return out_q(code, ["A", "B", "C", "Fail"])
        if k == 3:
            code = f"n = {abs(a)}\nif n % 2 == 0:\n    print(\"ಸಮ\")\nelse:\n    print(\"ಬೆಸ\")"
            return out_q(code, ["ಸಮ", "ಬೆಸ", "0", "1"])
        code = f"a = {a}\nb = {c}\nif a > b and a > 0:\n    print(a)\nelse:\n    print(b)"
        return out_q(code, [str(a), str(c), "True", "False"])

    return fill(b, gen)


# ---------------------------------------------------------------- 6. loops
def loop_bank() -> list[dict]:
    b = [
        concept("ನಿರ್ದಿಷ್ಟ ಸಂಖ್ಯೆಯ ಬಾರಿ ಕೋಡ್ ಪುನರಾವರ್ತಿಸಲು ಹೆಚ್ಚಾಗಿ ಯಾವ ಲೂಪ್?", "for", "while", "if", "loop"),
        concept("ಷರತ್ತು ನಿಜವಾಗಿರುವವರೆಗೆ ಪುನರಾವರ್ತಿಸಲು ಯಾವ ಲೂಪ್?", "while", "for", "if", "repeat"),
        concept("range(5) ಯಾವ ಸಂಖ್ಯೆಗಳನ್ನು ಕೊಡುತ್ತದೆ?", "0, 1, 2, 3, 4", "1, 2, 3, 4, 5", "0 ರಿಂದ 5", "5 ಮಾತ್ರ"),
        concept("range(2, 6) ಯಾವ ಸಂಖ್ಯೆಗಳನ್ನು ಕೊಡುತ್ತದೆ?", "2, 3, 4, 5", "2, 3, 4, 5, 6", "3, 4, 5, 6", "2, 6"),
        concept("ಲೂಪ್ ಅನ್ನು ತಕ್ಷಣ ನಿಲ್ಲಿಸಲು ಯಾವ ಕೀವರ್ಡ್?", "break", "continue", "stop", "exit"),
        concept("ಈ ಸುತ್ತು ಬಿಟ್ಟು ಮುಂದಿನ ಸುತ್ತಿಗೆ ಹೋಗಲು ಯಾವ ಕೀವರ್ಡ್?", "continue", "break", "pass", "next"),
        concept("while ಲೂಪ್‌ನ ಷರತ್ತು ಎಂದಿಗೂ False ಆಗದಿದ್ದರೆ ಏನಾಗುತ್ತದೆ?", "ಅನಂತ ಲೂಪ್ (infinite loop)", "ಒಮ್ಮೆ ಮಾತ್ರ ಚಲಿಸುತ್ತದೆ", "ದೋಷ", "ಚಲಿಸುವುದೇ ಇಲ್ಲ"),
        concept("range(10, 0, -2) ಏನು ಕೊಡುತ್ತದೆ?", "10, 8, 6, 4, 2", "10, 8, 6, 4, 2, 0", "0, 2, 4, 6, 8", "ಏನೂ ಇಲ್ಲ"),
        concept("ಪಟ್ಟಿಯ ಪ್ರತಿ ಅಂಶದ ಮೇಲೆ ಹೋಗಲು ಸರಿಯಾದ ಸಾಲು?", "for x in nums:", "for nums in x:", "for x = nums:", "while x in nums"),
        concept("ಲೂಪ್ ಒಳಗೆ ಇನ್ನೊಂದು ಲೂಪ್ ಅನ್ನು ಏನೆನ್ನುತ್ತಾರೆ?", "ನೆಸ್ಟೆಡ್ ಲೂಪ್", "ಡಬಲ್ ಲೂಪ್ ದೋಷ", "ಎಲಿಫ್", "ಫಂಕ್ಷನ್"),
    ]

    def gen():
        k = rng.randrange(7)
        a, c = rng.randint(1, 5), rng.randint(3, 7)
        if k == 0:
            code = f"for i in range({a}, {c}):\n    print(i, end=\" \")"
            r = run(code)
            return out_q(code, [" ".join(str(i) for i in range(a, c + 1)), " ".join(str(i) for i in range(a + 1, c + 1)), r.replace(" ", "")])
        if k == 1:
            code = f"total = 0\nfor i in range(1, {c}):\n    total += i\nprint(total)"
            r = int(run(code))
            return out_q(code, [str(r + c), str(r - 1), str(c)])
        if k == 2:
            code = f"n = {c}\nwhile n > {a}:\n    n -= 1\nprint(n)"
            return out_q(code, [str(a - 1), str(c), str(a + 1)])
        if k == 3:
            code = f"for i in range({c}):\n    if i == {a}:\n        break\n    print(i, end=\" \")"
            r = run(code)
            return out_q(code, [" ".join(str(i) for i in range(a + 1)), " ".join(str(i) for i in range(c)), str(a)])
        if k == 4:
            code = f"for i in range({c}):\n    if i % 2 == 0:\n        continue\n    print(i, end=\" \")"
            return out_q(code, [" ".join(str(i) for i in range(0, c, 2)), " ".join(str(i) for i in range(c)), "0"])
        if k == 5:
            code = f"count = 0\nfor ch in \"{'ab' * a}\":\n    count += 1\nprint(count)"
            return out_q(code, [str(a), str(2 * a + 1), "ab"])
        code = f"fact = 1\nfor i in range(1, {c}):\n    fact *= i\nprint(fact)"
        r = int(run(code))
        return out_q(code, [str(r * c), str(sum(range(1, c))), str(c)])

    return fill(b, gen)


# ---------------------------------------------------------------- 7. errors
def error_bank() -> list[dict]:
    b = [
        concept("ಕೋಡ್ ಬರೆಯುವ ನಿಯಮ ತಪ್ಪಿದರೆ (ಉದಾ: : ಮರೆತರೆ) ಯಾವ ದೋಷ?", "SyntaxError", "NameError", "TypeError", "ValueError"),
        concept("ವ್ಯಾಖ್ಯಾನಿಸದ ವೇರಿಯಬಲ್ ಬಳಸಿದರೆ ಯಾವ ದೋಷ?", "NameError", "SyntaxError", "KeyError", "IndexError"),
        concept("ಸಂಖ್ಯೆಯನ್ನು 0 ಯಿಂದ ಭಾಗಿಸಿದರೆ ಯಾವ ದೋಷ?", "ZeroDivisionError", "ValueError", "MathError", "TypeError"),
        concept("ದೋಷ ಬಂದರೂ ಪ್ರೋಗ್ರಾಂ ನಿಲ್ಲದಂತೆ ಮಾಡಲು ಯಾವ ರಚನೆ?", "try / except", "if / else", "for / in", "while / break"),
        concept("finally ಬ್ಲಾಕ್ ಯಾವಾಗ ಚಲಿಸುತ್ತದೆ?", "ಯಾವಾಗಲೂ (ದೋಷ ಬಂದರೂ ಬರದಿದ್ದರೂ)", "ದೋಷ ಬಂದಾಗ ಮಾತ್ರ", "ದೋಷ ಬರದಿದ್ದಾಗ ಮಾತ್ರ", "ಎಂದಿಗೂ ಇಲ್ಲ"),
        concept("int(\"abc\") ಯಾವ ದೋಷ ಕೊಡುತ್ತದೆ?", "ValueError", "TypeError", "NameError", "SyntaxError"),
        concept("\"5\" + 5 ಯಾವ ದೋಷ ಕೊಡುತ್ತದೆ?", "TypeError", "ValueError", "SyntaxError", "ದೋಷ ಇಲ್ಲ, 10"),
        concept("ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲದ ಸ್ಥಾನ ಕೇಳಿದರೆ ಯಾವ ದೋಷ?", "IndexError", "KeyError", "ValueError", "NameError"),
        concept("ಡಿಕ್ಷನರಿಯಲ್ಲಿ ಇಲ್ಲದ ಕೀ ಕೇಳಿದರೆ ಯಾವ ದೋಷ?", "KeyError", "IndexError", "NameError", "TypeError"),
        concept("ತಪ್ಪಾದ ಸ್ಪೇಸ್ (ಇಂಡೆಂಟೇಶನ್) ಇದ್ದರೆ ಯಾವ ದೋಷ?", "IndentationError", "SpaceError", "TypeError", "NameError"),
        concept("ಸಿಂಟ್ಯಾಕ್ಸ್ ದೋಷ ಯಾವಾಗ ಪತ್ತೆಯಾಗುತ್ತದೆ?", "ಕೋಡ್ ಚಲಿಸುವ ಮೊದಲೇ", "ಕೊನೆಯ ಸಾಲು ಚಲಿಸಿದ ನಂತರ", "ಎಂದಿಗೂ ಇಲ್ಲ", "ಇನ್‌ಪುಟ್ ಕೊಟ್ಟಾಗ ಮಾತ್ರ"),
        concept("ಒಂದು ನಿರ್ದಿಷ್ಟ ದೋಷ ಹಿಡಿಯಲು ಸರಿಯಾದ ಸಾಲು?", "except ZeroDivisionError:", "catch ZeroDivisionError:", "except: ZeroDivisionError", "error ZeroDivisionError:"),
    ]
    a = lambda: rng.randint(1, 9)  # noqa: E731
    templates = [
        lambda: f"x = {a()}\nprint(x / 0)",
        lambda: f"print(\"total\" + {a()})",
        lambda: f"nums = [{a()}, {a()}, {a()}]\nprint(nums[{rng.randint(3, 6)}])",
        lambda: f"print(value{a()})",
        lambda: f"n = int(\"{rng.choice(['abc', 'ten', '5.5', 'x1'])}\")",
        lambda: f"if {a()} > {a()}\n    print(\"ok\")",
        lambda: f"if True:\nprint({a()})",
        lambda: f"d = {{\"a\": {a()}}}\nprint(d[\"{rng.choice('bcz')}\"])",
        lambda: f"print(\"{rng.choice(['ok', 'hi'])}\".upperr())",
        lambda: f"print(({a()} + {a()})",
        lambda: f"x = {a()}\nprint(x * {a()})",
        lambda: f"print(len({a()}))",
        lambda: f"nums = [{a()}, {a()}]\nprint(nums[-1])",
        lambda: f"print({a()} // {a()})",
        lambda: f"word = \"python\"\nword[0] = \"P\"",
        lambda: f"try:\n    print({a()} / 0)\nexcept ZeroDivisionError:\n    print(\"ತಪ್ಪು\")",
    ]

    def gen():
        return err_q(rng.choice(templates)())

    return fill(b, gen)


def main() -> None:
    bank = {
        "1": {"title": "ಮುದ್ರಿಸಿ ಹೇಳಿಕೆ (print)", "questions": print_bank()},
        "2": {"title": "ಡೇಟಾಟೈಪ್ (data types)", "questions": datatype_bank()},
        "3": {"title": "ವೇರಿಯಬಲ್ (variables)", "questions": variable_bank()},
        "4": {"title": "ನಿರ್ವಾಹಕಗಳು (operators)", "questions": operator_bank()},
        "5": {"title": "ಷರತ್ತುಬದ್ಧ ಹೇಳಿಕೆಗಳು (if / else)", "questions": conditional_bank()},
        "6": {"title": "ಲೂಪ್ ಹೇಳಿಕೆಗಳು (loops)", "questions": loop_bank()},
        "7": {"title": "ದೋಷ ಪ್ರಕಾರಗಳು (errors)", "questions": error_bank()},
    }
    for k, v in bank.items():
        qs = v["questions"]
        assert len(qs) == 50, (k, len(qs))
        for q in qs:
            assert sum(o["isCorrect"] for o in q["options"]) == 1, q
            assert len({o["answerText"] for o in q["options"]}) == 4, q
        for i, q in enumerate(qs):
            q["id"] = f"q{k}-{i + 1}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT, {k: len(v["questions"]) for k, v in bank.items()})


if __name__ == "__main__":
    main()
