"""Scores the fine-tuned CodeT5 model ON ITS OWN (no rules) on the dev and blind English sets.

Run from web_application/itrl_project:  python itrl_wapp/eval_model_only.py
"""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import local_model  # noqa: E402
from eval_codegen import normalize, structure  # noqa: E402

DATA = Path(__file__).resolve().parents[3] / "dataset"
if not local_model.load():
    sys.exit("model not available: " + local_model.status())
report = {}
for name in ("codegen_dev.json", "codegen_blind.json"):
    items = json.loads((DATA / name).read_text(encoding="utf-8"))
    ok = ok_s = parses = 0
    t0 = time.time()
    fails = []
    for it in items:
        out = local_model.model_generate(it["text"]) or ""
        try:
            compile(out + ("\n    pass" if out.rstrip().endswith(":") else ""), "<m>", "exec")
            parses += 1
        except SyntaxError:
            pass
        g = normalize(out) == normalize(it["code"])
        ok += g
        ok_s += g or structure(out) == structure(it["code"])
        if not g:
            fails.append((it["text"], out, it["code"]))
    n = len(items)
    secs = (time.time() - t0) / n
    print(f"== {name}: exact {ok}/{n} = {ok/n:.1%}, ignoring names {ok_s}/{n} = {ok_s/n:.1%}, "
          f"valid Python {parses}/{n}, {secs:.2f}s per sentence")
    for f in fails[:8]:
        print("   ", f)
    report[name] = {"exact": ok, "struct": ok_s, "valid": parses, "n": n, "sec_per_item": round(secs, 2)}
(Path(__file__).resolve().parents[1] / "eval_results" / "codet5_model_only.json").write_text(json.dumps(report, indent=1))
