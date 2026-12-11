"""Sanity test of the code-quality model on code it was never trained on.

Code quality has no single right answer, so this is not an 'accuracy'. It checks two things
that should hold for any sensible model:
  A. code that does not even parse (real student mistakes) must be rated Poor
  B. clean, working example programs (from the app's lessons) should not be rated Poor
Run from web_application/itrl_project:  python itrl_wapp/eval_code_quality.py
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from itrl_wapp.code_quality import predict_code_quality  # noqa: E402
from itrl_wapp.real_errors import TEST_PROGRAMS  # noqa: E402

lessons_ts = Path(__file__).resolve().parents[2] / "itrl_frontend" / "src" / "data" / "lessons.ts"
clean = [json.loads(m) for m in re.findall(r'code:\s*("(?:[^"\\]|\\.)*")', lessons_ts.read_text(encoding="utf-8"))]
broken = []
for code in TEST_PROGRAMS:
    try:
        compile(code, "x", "exec")
    except SyntaxError:
        broken.append(code)

def rate(codes):
    labels = [predict_code_quality(c)["quality"] for c in codes]
    return {k: labels.count(k) for k in ("Good", "Moderate", "Poor")}

a, b = rate(broken), rate(clean)
res = {"A_broken_code": {"n": len(broken), **a, "poor_rate": round(a["Poor"] / len(broken), 3)},
       "B_clean_lessons": {"n": len(clean), **b, "not_poor_rate": round(1 - b["Poor"] / len(clean), 3)}}
print(json.dumps(res, indent=1))
(Path(__file__).resolve().parents[1] / "eval_results" / "code_quality_sanity.json").write_text(json.dumps(res, indent=1))
