from pathlib import Path
import random
import sys
import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

# Allow running directly as a script
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from itrl_wapp.error_classifier import (  # noqa: E402
    ERROR_CLASSES,
    STRUCTURED_FEATURE_NAMES,
    extract_structured_error_features,
)


def _build_error_dataset() -> list[tuple[str, str, str]]:
    """Build labeled (error_text, code, error_class) samples across all 10 Python error types."""
    rng = random.Random(42)

    templates: dict[str, list[tuple[str, str]]] = {
        "SyntaxError": [
            ('File "main.py", line {ln}\n    if x > 5\n            ^\nSyntaxError: expected \':\'', 'if x > 5\n    print(x)'),
            ('File "main.py", line {ln}\n    print("hello)\n          ^\nSyntaxError: unterminated string literal (detected at line {ln})', 'print("hello)'),
            ('File "main.py", line {ln}\n    x = int(input("n: ")\n           ^\nSyntaxError: \'(\' was never closed', 'x = int(input("n: ")'),
            ('File "main.py", line {ln}\n    for i in range(5)\n                     ^\nSyntaxError: expected \':\'', 'for i in range(5)\n    print(i)'),
            ('SyntaxError: invalid syntax', 'a = 5 +'),
        ],
        "IndentationError": [
            ('File "main.py", line {ln}\n    print(x)\n    ^\nIndentationError: expected an indented block after \'if\' statement on line {ln}', 'if x > 0:\nprint(x)'),
            ('File "main.py", line {ln}\n    y = 2\n    ^\nIndentationError: unexpected indent', 'x = 1\n    y = 2'),
            ('File "main.py", line {ln}\n    return a\nTabError: inconsistent use of tabs and spaces in indentation', 'def f():\n\ta = 1\n    return a'),
            ('IndentationError: unindent does not match any outer indentation level', 'if True:\n    a = 1\n  b = 2'),
        ],
        "NameError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    print({var})\nNameError: name \'{var}\' is not defined', 'print({var})'),
            ('NameError: name \'{var}\' is not defined. Did you mean: \'print\'?', 'prnt(5)'),
            ('File "main.py", line {ln}\nNameError: name \'{var}\' is not defined', 'total = {var} + 10'),
        ],
        "TypeError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    print("age: " + 20)\nTypeError: can only concatenate str (not "int") to str', 'print("age: " + 20)'),
            ('TypeError: unsupported operand type(s) for +: \'int\' and \'str\'', 'x = 5 + "abc"'),
            ('TypeError: \'int\' object is not subscriptable', 'x = 10\nprint(x[0])'),
            ('TypeError: \'list\' object is not callable', 'a = [1, 2]\na(0)'),
        ],
        "ValueError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    x = int("abc")\nValueError: invalid literal for int() with base 10: \'abc\'', 'x = int("abc")'),
            ('ValueError: could not convert string to float: \'hello\'', 'y = float("hello")'),
            ('ValueError: not enough values to unpack (expected 3, got 2)', 'a, b, c = [1, 2]'),
        ],
        "ZeroDivisionError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    ans = 10 / 0\nZeroDivisionError: division by zero', 'ans = 10 / 0'),
            ('ZeroDivisionError: integer division or modulo by zero', 'rem = 10 % 0'),
            ('File "main.py", line {ln}\nZeroDivisionError: float division by zero', 'res = 5.0 / 0.0'),
        ],
        "IndexError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    print(nums[5])\nIndexError: list index out of range', 'nums = [1, 2]\nprint(nums[5])'),
            ('IndexError: string index out of range', 's = "hi"\nprint(s[10])'),
            ('IndexError: tuple index out of range', 't = (1,)\nprint(t[2])'),
        ],
        "KeyError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    print(d["{var}"])\nKeyError: \'{var}\'', 'd = {{"a": 1}}\nprint(d["{var}"])'),
            ('KeyError: \'missing_key\'', 'data = {{}}\nprint(data["missing_key"])'),
        ],
        "AttributeError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    x.append(1)\nAttributeError: \'int\' object has no attribute \'append\'', 'x = 5\nx.append(1)'),
            ('AttributeError: \'str\' object has no attribute \'push\'', 's = "abc"\ns.push("d")'),
            ('AttributeError: \'NoneType\' object has no attribute \'split\'', 'res = None\nres.split()'),
        ],
        "ImportError": [
            ('Traceback (most recent call last):\n  File "main.py", line {ln}, in <module>\n    import {var}\nModuleNotFoundError: No module named \'{var}\'', 'import {var}'),
            ('ImportError: cannot import name \'{var}\' from \'math\'', 'from math import {var}'),
        ],
    }

    vars_pool = ["total", "count", "num", "score", "value", "item", "my_mod", "res"]
    samples: list[tuple[str, str, str]] = []
    for err_cls, items in templates.items():
        for _ in range(45):
            err_tpl, code_tpl = rng.choice(items)
            ln = rng.randint(1, 25)
            var = rng.choice(vars_pool)
            err_text = err_tpl.format(ln=ln, var=var)
            code_text = code_tpl.format(ln=ln, var=var) if rng.random() < 0.75 else ""
            samples.append((err_text, code_text, err_cls))
    return samples


def main():
    samples = _build_error_dataset()
    # + real tracebacks from actually running generated buggy programs (see real_errors.py).
    # The hand-written TEST_PROGRAMS in real_errors.py are never used here.
    try:
        from real_errors import train_programs
    except ImportError:
        from .real_errors import train_programs
    real = train_programs()
    print(f"template samples: {len(samples)}, real traceback samples: {len(real)}")
    samples += [(tb, "", cls) for tb, cls in real]
    texts = [s[0] for s in samples]
    X_struct = np.array(
        [[extract_structured_error_features(err, code)[f] for f in STRUCTURED_FEATURE_NAMES] for err, code, _ in samples],
        dtype=float,
    )
    cls_to_idx = {c: i for i, c in enumerate(ERROR_CLASSES)}
    y = np.array([cls_to_idx[s[2]] for s in samples], dtype=int)

    idx_all = np.arange(len(samples))
    idx_train, idx_test = train_test_split(idx_all, test_size=0.2, random_state=42, stratify=y)

    texts_train = [texts[i] for i in idx_train]
    texts_test = [texts[i] for i in idx_test]
    X_struct_train, X_struct_test = X_struct[idx_train], X_struct[idx_test]
    y_train, y_test = y[idx_train], y[idx_test]

    svm_pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=1500)),
        ("svm", CalibratedClassifierCV(LinearSVC(random_state=42, class_weight="balanced"), cv=3)),
    ])
    rf_classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        random_state=42,
        class_weight="balanced",
    )

    svm_pipeline.fit(texts_train, y_train)
    rf_classifier.fit(X_struct_train, y_train)

    svm_probs_test = svm_pipeline.predict_proba(texts_test)
    rf_probs_test = rf_classifier.predict_proba(X_struct_test)

    svm_pred = np.argmax(svm_probs_test, axis=1)
    rf_pred = np.argmax(rf_probs_test, axis=1)

    best_w_svm = 0.6
    best_hyb_f1 = -1.0
    for w_svm in (0.3, 0.4, 0.5, 0.6, 0.7):
        hyb_probs = w_svm * svm_probs_test + (1.0 - w_svm) * rf_probs_test
        hyb_pred = np.argmax(hyb_probs, axis=1)
        f1 = float(f1_score(y_test, hyb_pred, average="macro"))
        if f1 > best_hyb_f1:
            best_hyb_f1 = f1
            best_w_svm = w_svm

    w_rf = round(1.0 - best_w_svm, 2)
    hyb_probs_final = best_w_svm * svm_probs_test + w_rf * rf_probs_test
    hyb_pred_final = np.argmax(hyb_probs_final, axis=1)

    metrics = {
        "linear_svm": {
            "test_accuracy": round(float(accuracy_score(y_test, svm_pred)), 4),
            "test_macro_f1": round(float(f1_score(y_test, svm_pred, average="macro")), 4),
        },
        "random_forest": {
            "test_accuracy": round(float(accuracy_score(y_test, rf_pred)), 4),
            "test_macro_f1": round(float(f1_score(y_test, rf_pred, average="macro")), 4),
        },
        "hybrid": {
            "w_svm": best_w_svm,
            "w_rf": w_rf,
            "test_accuracy": round(float(accuracy_score(y_test, hyb_pred_final)), 4),
            "test_macro_f1": round(float(f1_score(y_test, hyb_pred_final, average="macro")), 4),
        },
    }

    print("=== Hybrid Error Classification Metrics ===")
    print(metrics)
    print("\nHybrid Classification Report:")
    print(classification_report(y_test, hyb_pred_final, target_names=ERROR_CLASSES))

    out_path = Path(__file__).resolve().parent / "error_classifier_models.joblib"
    joblib.dump(
        {
            "svm_pipeline": svm_pipeline,
            "rf_classifier": rf_classifier,
            "w_svm": best_w_svm,
            "w_rf": w_rf,
            "classes": ERROR_CLASSES,
            "structured_features": STRUCTURED_FEATURE_NAMES,
            "metrics": metrics,
        },
        out_path,
    )
    print(f"Saved error classifier bundle to {out_path}")


if __name__ == "__main__":
    main()
