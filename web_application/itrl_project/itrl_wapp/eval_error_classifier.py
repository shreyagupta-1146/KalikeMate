"""Honest test of the error classifier on REAL tracebacks from hand-written buggy programs.

Run from web_application/itrl_project:  python itrl_wapp/eval_error_classifier.py
"""
import json, sys
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from itrl_wapp import error_classifier as ec  # noqa: E402
from itrl_wapp.real_errors import test_set  # noqa: E402


def evaluate(bundle_path: Path, label: str) -> dict:
    ec._ERROR_BUNDLE_CACHE = None
    import joblib
    ec._ERROR_BUNDLE_CACHE = joblib.load(bundle_path)
    data = test_set()
    classes = ec._ERROR_BUNDLE_CACHE["classes"]
    y = [classes.index(c) for _, c in data]
    preds = {"linear_svm": [], "random_forest": [], "hybrid": []}
    wrong = []
    for (tb, cls) in data:
        r = ec.classify_error_hybrid(tb, "")
        for key in preds:
            preds[key].append(classes.index(r["models"][key]["label"]))
        if r["error_type"] != cls:
            wrong.append((cls, r["error_type"], tb.splitlines()[-1][:80]))
    out = {"n": len(data)}
    for k, p in preds.items():
        out[k] = {"accuracy": round(accuracy_score(y, p), 4), "macro_f1": round(f1_score(y, p, average="macro"), 4)}
    print(f"== {label}: {len(data)} real tracebacks", json.dumps(out))
    for w in wrong[:12]:
        print("   expected", w[0], "got", w[1], "|", w[2])
    return out


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "error_classifier_models.joblib"
    res = evaluate(p, sys.argv[2] if len(sys.argv) > 2 else p.name)
    out = Path(__file__).resolve().parents[1] / "eval_results" / "error_classifier_real_test.json"
    old = json.loads(out.read_text()) if out.exists() else {}
    old[sys.argv[2] if len(sys.argv) > 2 else "current"] = res
    out.write_text(json.dumps(old, indent=1))
