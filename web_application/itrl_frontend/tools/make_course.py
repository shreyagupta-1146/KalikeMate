r"""Builds src/data/course.json — the W3Schools-style tutorial (/learn/<chapter>/<page>).

The content is in tools/course/*.py. Before anything is written, this script checks it:
  * every example is RUN (Python 3.12, the editor's version); the output shown is the real output;
  * every "common mistake" is run and must fail; its real error message is stored;
  * every exercise is run with its answer filled in and must work;
  * every Kannada-algorithm step is sent through KalikeMate's own pipeline
    (translation.kannada_to_english -> kannada_hints -> codegen.generate_code, model off)
    and must give exactly the code line it is shown next to.
If any check fails the build stops and nothing is written.

Run from web_application/itrl_frontend:
    ..\itrl_project\.venv\Scripts\python tools\make_course.py
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT.parent / "itrl_project"))
os.environ.setdefault("ITRL_DISABLE_MODEL", "1")  # verify against the rules, the part that always runs

from course import basics, flow, data  # noqa: E402
from course.sources import SOURCES  # noqa: E402
from course.algo_steps import ALGO  # noqa: E402

OUT = ROOT / "src" / "data" / "course.json"
CHAPTERS = basics.CHAPTERS + flow.CHAPTERS + data.CHAPTERS


# ------------------------------------------------------------------------------------------ running
def run(code: str, inputs: list[str] | None = None) -> str:
    answers = iter(inputs or [])

    def fake_input(prompt=""):
        v = next(answers)
        print(f"{prompt}{v}")  # what the student sees on screen
        return v

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, "<lesson>", "exec"), {"input": fake_input, "__name__": "__main__"})
    return "\n".join(l.rstrip() for l in buf.getvalue().rstrip("\n").split("\n"))


def run_error(code: str) -> str:
    try:
        run(code)
    except SyntaxError as e:
        return f"{type(e).__name__}: {e.msg}"
    except Exception as e:  # noqa: BLE001
        return traceback.format_exception_only(type(e), e)[-1].strip()
    raise AssertionError("mistake example did not fail:\n" + code)


# ------------------------------------------------------------------------- the app's own pipeline
_pipeline = None


def kannada_to_code(kn: str, context: str) -> tuple[str, str]:
    global _pipeline
    if _pipeline is None:
        from itrl_wapp import codegen, translation
        from itrl_wapp.eval_codegen import normalize
        _pipeline = (codegen, translation, normalize)
    codegen, translation, _ = _pipeline
    en, _m = translation.kannada_to_english(kn, context_vars=codegen._context_vars(context))
    en = translation.kannada_hints(kn, en)
    return codegen.generate_code(en, context, use_model=False)["code"], en


def same_code(a: str, b: str) -> bool:
    return _pipeline[2](a) == _pipeline[2](b)


# ------------------------------------------------------------------------------------------- build
def build() -> None:
    assert sys.version_info[:2] == (3, 12), "use Python 3.12 so error messages match the browser editor (Pyodide)"
    problems: list[str] = []
    stats = dict(pages=0, examples=0, algo_steps=0, mistakes=0, exercises=0)
    out_chapters = []
    seen = set()
    used_algo: set[str] = set()
    for ch in CHAPTERS:
        assert ch["id"] not in seen, ch["id"]
        seen.add(ch["id"])
        pages = []
        for pg in ch["pages"]:
            stats["pages"] += 1
            blocks = []
            n_ex = 0
            for b in pg["blocks"]:
                b = dict(b)
                where = f"{ch['id']}/{pg['id']}"
                if b["type"] == "example":
                    n_ex += 1
                    b["exId"] = f"{ch['id']}.{pg['id']}.{n_ex}"
                    try:
                        b["output"] = run(b["code"], b["inputs"])
                    except Exception as e:  # noqa: BLE001
                        problems.append(f"{where} example '{b['title']}' crashed: {e!r}")
                    stats["examples"] += 1
                    if not b["algo"] and b["exId"] in ALGO:
                        b["algo"] = ALGO[b["exId"]]
                    used_algo.add(b["exId"])
                    steps, ctx = [], ""
                    for kn, expected in b["algo"]:
                        got, en = kannada_to_code(kn, ctx)
                        if not same_code(got, expected):
                            problems.append(f"{where} algo step\n    {kn}\n    english: {en}\n    got:      {got!r}\n    expected: {expected!r}")
                        # the step's code must really be in the example shown next to it
                        code_lines = {re.sub(r"\s+#.*$", "", ln).strip() for ln in b["code"].splitlines()}
                        if any(ln.strip() not in code_lines for ln in expected.splitlines()):
                            problems.append(f"{where} algo step code not in the example '{b['title']}': {expected!r}")
                        steps.append({"kn": kn, "code": expected})
                        ctx = (ctx + "\n" + expected).strip()
                        stats["algo_steps"] += 1
                    b["algo"] = steps
                elif b["type"] == "mistake":
                    try:
                        b["error"] = run_error(b["code"])
                        b["fixedOutput"] = run(b["fixedCode"])
                    except Exception as e:  # noqa: BLE001
                        problems.append(f"{where} mistake '{b['title']}': {e!r}")
                    stats["mistakes"] += 1
                elif b["type"] == "exercise":
                    assert b["code"].count("____") == 1, where
                    try:
                        b["solutionOutput"] = run(b["code"].replace("____", b["answers"][0]), b["inputs"])
                    except Exception as e:  # noqa: BLE001
                        problems.append(f"{where} exercise does not work with its answer: {e!r}")
                    stats["exercises"] += 1
                blocks.append(b)
            pages.append({**pg, "blocks": blocks})
        for sid, _ in ch["sources"]:
            if sid not in SOURCES:
                problems.append(f"{ch['id']}: unknown source {sid}")
        out_chapters.append({**ch, "pages": pages, "sources": [{"id": s, "where": w} for s, w in ch["sources"]]})

    problems += [f"algo_steps.py: no example with id {k}" for k in sorted(set(ALGO) - used_algo)]
    if problems:
        print(f"{len(problems)} PROBLEM(S) — nothing written:\n")
        print("\n".join(problems))
        sys.exit(1)
    OUT.write_text(json.dumps({"checked": "2026-12-11", "sources": SOURCES, "chapters": out_chapters}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(out_chapters)} chapters, {stats['pages']} pages, {stats['examples']} examples run, "
          f"{stats['algo_steps']} Kannada steps verified, {stats['mistakes']} mistakes, {stats['exercises']} exercises -> {OUT.name}")


if __name__ == "__main__":
    build()
