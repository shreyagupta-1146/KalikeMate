"""Evaluate the English -> Python generator on held-out sentences.

Usage (from web_application/itrl_project):
    python itrl_wapp/eval_codegen.py                 # rules + dataset (no model)
    python itrl_wapp/eval_codegen.py --model         # also use the local CodeT5 model
    python itrl_wapp/eval_codegen.py --show-fails

Test sets (all in dataset/):
    heldout_test.json          English sentences written for this test, never used in training
    heldout_test_kannada.json  the same sentences machine-translated to Kannada and back
                               (kn_back_en = what the app's translator actually returns)
    practice_lines_test.json   Kannada algorithm lines from the app's own practice questions
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codegen  # noqa: E402
import translation  # noqa: E402

BUILTINS = {"print", "input", "int", "float", "str", "len", "type", "range", "max", "min", "abs",
            "if", "elif", "else", "for", "while", "in", "and", "or", "not", "def", "return", "import",
            "break", "continue", "pass", "true", "false", "none", "append", "math", "sqrt"}


def structure(code: str) -> str:
    """normalize() and also rename variables in order of appearance (v0, v1, ...)."""
    c = normalize(code)
    names: dict[str, str] = {}

    def ren(m: re.Match) -> str:
        w = m.group(0)
        if w in BUILTINS:
            return w
        names.setdefault(w, f"v{len(names)}")
        return names[w]

    parts = re.split(r'("[^"]*")', c)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"[a-z_][a-z0-9_]*", ren, parts[i])
    return "".join(parts)

DATA = Path(__file__).resolve().parents[3] / "dataset"


def parses(code: str) -> bool:
    """Is this valid Python on its own? (normalize() deletes spaces, so '> =' would otherwise look right.)"""
    c = (code or "").rstrip()
    if re.match(r"\s*(elif|else)\b", c):
        c = "if True:\n    pass\n" + c
    if c.endswith(":"):
        c += "\n    pass"
    try:
        ast.parse(c)
        return True
    except SyntaxError:
        return False


def normalize(code: str) -> str:
    c = (code or "").strip().lower()
    c = re.sub(r'input\((?:"[^"]*"|\'[^\']*\')?\)', "input()", c)
    c = c.replace("'", '"')
    try:
        c = "\n".join(
            ast.unparse(ast.parse(part + ("\n    pass" if part.rstrip().endswith(":") else ""))).replace("\n    pass", "")
            for part in [c]
        )
    except Exception:
        pass
    c = re.sub(r"range\(0,\s*", "range(", c)
    c = re.sub(r"\s+", "", c)
    c = re.sub(r"^(if|while|elif)\((.*)\):", r"\1\2:", c)
    return c


def english_for(it: dict, text_key: str, offline: bool, context: str = "") -> str:
    if text_key != "kn":
        return it.get(text_key) or ""
    en, _method = translation.kannada_to_english(it["kn"], offline_only=offline,
                                                 context_vars=codegen._context_vars(context))
    return translation.kannada_hints(it["kn"], en)


def run(items: list[dict], text_key: str, use_model: bool, show: bool, title: str, offline: bool = False) -> dict:
    ok = 0
    ok_struct = 0
    by_kind: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    sources: Counter = Counter()
    fails = []
    for it in items:
        context = it.get("context", "")
        if "line" in it:  # practice lines: earlier lines of the same answer are the editor's code
            context = "\n".join(x["code"] for x in items if it["line"] - 12 <= x.get("line", -99) < it["line"])
        text = english_for(it, text_key, offline, context)
        res = codegen.generate_code(text, context, use_model=use_model)
        sources[res["source"]] += 1
        expected = it.get("code_kn", it["code"]) if text_key == "kn" else it["code"]
        good = normalize(res["code"]) == normalize(expected) and parses(res["code"])
        ok += good
        ok_struct += good or structure(res["code"]) == structure(expected)
        k = it.get("kind", "all")
        by_kind[k][0] += good
        by_kind[k][1] += 1
        if not good:
            fails.append((text, res["code"], expected, res["source"]))
    n = len(items)
    print(f"\n== {title}: {ok}/{n} = {100 * ok / n:.1f}% exact match, "
          f"{ok_struct}/{n} = {100 * ok_struct / n:.1f}% same code apart from variable names")
    print("   by kind: " + ", ".join(f"{k} {a}/{b}" for k, (a, b) in sorted(by_kind.items())))
    print("   answered by: " + ", ".join(f"{k} {v}" for k, v in sources.most_common()))
    if show:
        for t, got, exp, src in fails:
            print(f"   FAIL [{src}] {t!r}\n        got: {got!r}\n        exp: {exp!r}")
    return {"title": title, "correct": ok, "total": n, "pct": round(100 * ok / n, 1),
            "same_structure": ok_struct, "pct_structure": round(100 * ok_struct / n, 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", action="store_true", help="also use the local CodeT5 model")
    ap.add_argument("--show-fails", action="store_true")
    ap.add_argument("--offline", action="store_true", help="translate Kannada without internet or cache")
    ap.add_argument("--set", choices=["dev", "blind", "all"], default="all")
    ap.add_argument("--json", help="write a summary JSON here")
    args = ap.parse_args()

    if args.offline:
        translation._cache = {}  # ignore the saved cache so the offline translator is really tested
        translation._save_cache = lambda: None
    results = []
    sets = []
    if args.set in ("dev", "all"):
        sets += [("codegen_dev.json", "text", "DEV English sentences (used while writing the rules)"),
                 ("codegen_dev.json", "kn", "DEV sentences typed in Kannada")]
    if args.set in ("blind", "all"):
        sets += [("codegen_blind.json", "text", "BLIND English sentences (never used for tuning)"),
                 ("codegen_blind.json", "kn", "BLIND sentences typed in Kannada"),
                 ("practice_lines_test.json", "kn", "BLIND app practice-question lines (real Kannada)")]
    for fname, key, title in sets:
        path = DATA / fname
        if not path.exists():
            continue
        items = [x for x in json.loads(path.read_text(encoding="utf-8")) if key in x]
        if items:
            results.append(run(items, key, args.model, args.show_fails, title + (" [offline]" if args.offline and key == "kn" else ""), args.offline))

    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
