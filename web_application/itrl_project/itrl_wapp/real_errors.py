"""Real Python error messages for training and testing the error classifier.

The original training data (train_error_classifier.py) used ~3 hand-typed message templates
per class, and the reported accuracy came from a random split of those same templates.
Here every message is produced by actually running a buggy program, so the text is exactly
what a student sees. Two separate program families are used:

  TRAIN_PROGRAMS - generated from templates with random names/values
  TEST_PROGRAMS  - written separately by hand, in student style (never used for training)
"""
from __future__ import annotations

import random
import subprocess
import sys

CLASS_OF = {
    "ModuleNotFoundError": "ImportError",
    "TabError": "IndentationError",
}
CLASSES = ["SyntaxError", "IndentationError", "NameError", "TypeError", "ValueError",
           "ZeroDivisionError", "IndexError", "KeyError", "AttributeError", "ImportError"]


def run_and_capture(code: str) -> tuple[str, str] | None:
    """Run code in a fresh Python, return (traceback_text, class) or None if it did not fail."""
    proc = subprocess.run([sys.executable, "-I", "-c", code], input="5\n" * 5, capture_output=True,
                          text=True, timeout=20, encoding="utf-8")
    err = proc.stderr.strip()
    if proc.returncode == 0 or not err:
        return None
    last = err.splitlines()[-1]
    name = last.split(":")[0].strip()
    name = CLASS_OF.get(name, name)
    if name not in CLASSES:
        return None
    return err.replace('File "<string>"', 'File "main.py"'), name


def train_programs(seed: int = 7, per_class: int = 40) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    names = ["total", "count", "num", "score", "marks", "value", "item", "age", "price", "result", "x", "n"]
    mods = ["numpyy", "mathh", "my_mod", "pandass", "turtel", "randm"]

    def v():
        return rng.choice(names)

    def k():
        return rng.randint(1, 50)

    gens = {
        "SyntaxError": [
            lambda: f"if {v()} > {k()}\n    print('big')",
            lambda: f"print(\"{v()})",
            lambda: f"{v()} = int(input('n: ')\nprint({k()})",
            lambda: f"for i in range({k()})\n    print(i)",
            lambda: f"{v()} = {k()} +",
            lambda: f"while {v()} < {k()}\n    pass",
            lambda: f"def f({v()}):\nreturn {k()}" if False else f"print({k()} {k()})",
            lambda: f"{v()} == = {k()}",
        ],
        "IndentationError": [
            lambda: f"if True:\nprint({k()})",
            lambda: f"{v()} = {k()}\n    print({k()})",
            lambda: f"for i in range(3):\nprint(i)",
            lambda: f"if True:\n    a = {k()}\n  b = {k()}",
            lambda: f"def f():\nreturn {k()}",
        ],
        "NameError": [
            lambda: f"print({v()}_{k()})",
            lambda: f"prnt({k()})",
            lambda: f"{v()} = undefined_{k()} + 1",
            lambda: f"Print('hi')",
        ],
        "TypeError": [
            lambda: f"print('{v()}: ' + {k()})",
            lambda: f"x = {k()} + '{v()}'",
            lambda: f"x = {k()}\nprint(x[0])",
            lambda: f"a = [{k()}]\na(0)",
            lambda: f"print(len({k()}))",
            lambda: f"n = input()\nprint(n * 2 + {k()})",
        ],
        "ValueError": [
            lambda: f"x = int('{v()}')",
            lambda: f"y = float('{v()}')",
            lambda: f"a, b, c = [{k()}, {k()}]",
            lambda: f"int('{k()}.5')",
        ],
        "ZeroDivisionError": [
            lambda: f"print({k()} / 0)",
            lambda: f"print({k()} % 0)",
            lambda: f"{v()} = 0\nprint({k()} // {v()})" if False else f"z = 0\nprint({k()} // z)",
        ],
        "IndexError": [
            lambda: f"nums = [{k()}, {k()}]\nprint(nums[{rng.randint(2, 9)}])",
            lambda: f"s = '{v()}'\nprint(s[{rng.randint(20, 40)}])",
            lambda: f"t = ({k()},)\nprint(t[{rng.randint(1, 5)}])",
            lambda: f"a = []\na.pop()",
        ],
        "KeyError": [
            lambda: f"d = {{'a': {k()}}}\nprint(d['{v()}'])",
            lambda: f"marks = {{}}\nprint(marks['{v()}'])",
        ],
        "AttributeError": [
            lambda: f"x = {k()}\nx.append(1)",
            lambda: f"s = '{v()}'\ns.push('d')",
            lambda: f"r = None\nr.split()",
            lambda: f"'{v()}'.uppercase()",
        ],
        "ImportError": [
            lambda: f"import {rng.choice(mods)}",
            lambda: f"from math import {v()}_root",
        ],
    }
    out = []
    for cls, fs in gens.items():
        seen = set()
        tries = 0
        while len([1 for _, c in out if c == cls]) < per_class and tries < per_class * 10:
            tries += 1
            code = rng.choice(fs)()
            if code in seen:
                continue
            seen.add(code)
            got = run_and_capture(code)
            if got and got[1] == cls:
                out.append((got[0], cls))
    return out


# Hand-written, student-style buggy programs. Expected class is checked by really running them.
TEST_PROGRAMS: list[str] = [
    # SyntaxError
    'name = input("ಹೆಸರು: ")\nprint("ನಮಸ್ಕಾರ" name)',
    'a = 10\nb = 20\nif a < b\n    print("b ದೊಡ್ಡದು")',
    'marks = [50, 60, 70\nprint(marks)',
    'print("total is", total))',
    'def area(l, b)\n    return l * b',
    'x = 5\nif x = 5:\n    print("five")',
    'print("ಫಲಿತಾಂಶ)',
    'for i in range(1, 11)\n    print(i * 5)',
    'else:\n    print("no")',
    'n = int(input("n: "))\nwhile n > 0\n    n -= 1',
    'num = 7\nprint(num +* 2)',
    'class = 5\nprint(class)',
    # IndentationError
    'n = 4\nif n % 2 == 0:\nprint("even")',
    'for i in range(3):\n    print(i)\n      print("done")',
    'def greet():\nprint("hi")\ngreet()',
    'total = 0\nfor m in [1, 2]:\n    total += m\n  print(total)',
    'while True:\nbreak',
    'x = 1\n  y = 2\nprint(x + y)',
    'if True:\n\tprint("tab")\n        print("spaces")',
    'try:\nprint(1)\nexcept:\n    pass',
    # NameError
    'a = 5\nprint(A)',
    'radius = 3\nprint(3.14 * radious * radius)',
    'pritn("hello")',
    'for i in range(3):\n    totl = i\nprint(total)',
    'print(ಮೊತ್ತ)',
    'n = int(input())\nif n > 0:\n    print(postive)',
    'def sq(x):\n    return x * x\nprint(square(4))',
    'print(math.sqrt(16))',
    'count += 1',
    # TypeError
    'age = input("age: ")\nprint(age + 1)',
    'print("ನಿಮ್ಮ ವಯಸ್ಸು " + 15)',
    'nums = [1, 2, 3]\nprint(sum(nums) / len)',
    'x = None\nprint(x + 1)',
    'def add(a, b):\n    return a + b\nprint(add(1))',
    'n = 5\nfor i in n:\n    print(i)',
    'print(int([1, 2]))',
    'marks = 90\nprint(marks[0])',
    'value = "5" * "2"',
    'items = (1, 2)\nitems[0] = 5',
    # ValueError
    'n = int(input("number: "))\nm = int("ten")',
    'price = float("12,50")',
    'a, b = 1, 2, 3',
    'x = int("3.7")',
    'import math\nprint(math.sqrt(-4))',
    'nums = [1, 2, 3]\nnums.remove(9)',
    'print("abc".index("z"))',
    # ZeroDivisionError
    'a = 10\nb = 0\nprint(a / b)',
    'total = 0\ncount = 0\nprint("avg", total / count)',
    'n = 25\nprint(n % (5 - 5))',
    'x = 3.0\nprint(x / 0)',
    'for d in range(3):\n    print(12 // d)',
    # IndexError
    'marks = [80, 90]\nprint(marks[2])',
    'word = "python"\nprint(word[6])',
    'nums = []\nprint(nums[0])',
    'rows = [[1, 2], [3, 4]]\nprint(rows[1][2])',
    'a = [1, 2, 3]\nfor i in range(4):\n    print(a[i])',
    'names = ["ravi"]\nnames.pop()\nnames.pop()',
    # KeyError
    'student = {"name": "Asha", "age": 15}\nprint(student["marks"])',
    'price = {"pen": 10}\nprint(price["Pen"])',
    'd = {1: "one"}\nprint(d["1"])',
    'counts = {}\ncounts["a"] += 1',
    'info = dict(city="Mysuru")\ndel info["state"]',
    # AttributeError
    'nums = [3, 1, 2]\nnums.sorted()',
    'name = "ravi"\nprint(name.Upper())',
    'x = 10\nprint(x.length)',
    'items = (1, 2)\nitems.append(3)',
    'd = {"a": 1}\nd.push("b", 2)',
    'text = "a,b"\nprint(text.splitt(","))',
    # ImportError
    'import maths\nprint(maths.pi)',
    'import Math',
    'from math import square_root',
    'import numpyy as np',
    'from random import randomint',
]


def test_set() -> list[tuple[str, str]]:
    out = []
    for code in TEST_PROGRAMS:
        got = run_and_capture(code)
        if got:
            out.append(got)
    return out
