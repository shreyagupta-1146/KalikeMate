import json
from pathlib import Path
import random
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from xgboost import XGBClassifier

from code_quality import FEATURE_NAMES, QUALITY_LABELS, extract_code_features


def _build_training_samples() -> list[tuple[str, str]]:
    """Build a labeled dataset of Good, Moderate, and Poor Python code snippets."""
    rng = random.Random(42)
    samples: list[tuple[str, str]] = []

    # 1. Load unique snippets from Dataset.json as base programs
    dataset_path = Path(__file__).resolve().parents[3] / "dataset" / "Dataset.json"
    base_snippets: list[str] = []
    if dataset_path.exists():
        with open(dataset_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        seen = set()
        for item in raw:
            code = str(item.get("code", "")).strip()
            if code and code not in seen:
                seen.add(code)
                base_snippets.append(code)

    # Good: Clean, readable, commented or well-named Python programs
    good_templates = [
        '# Add two numbers\nfirst_num = int(input("Enter first number: "))\nsecond_num = int(input("Enter second number: "))\ntotal = first_num + second_num\nprint(total)',
        '# Check if a number is even or odd\ndef is_even(number):\n    return number % 2 == 0\n\nuser_num = int(input("Enter number: "))\nif is_even(user_num):\n    print("Even")\nelse:\n    print("Odd")',
        '# Compute factorial iteratively\ndef factorial(limit):\n    result = 1\n    for idx in range(1, limit + 1):\n        result *= idx\n    return result\n\nprint(factorial(5))',
        '# Calculate circle area\ndef circle_area(radius):\n    pi_val = 3.14159\n    return pi_val * radius * radius\n\nradius_val = float(input("Enter radius: "))\nprint(circle_area(radius_val))',
        '# Find largest of three numbers\ndef max_of_three(num_a, num_b, num_c):\n    return max(num_a, num_b, num_c)\n\nprint(max_of_three(10, 25, 15))',
        '# Print multiplication table\ndef print_table(number):\n    for step in range(1, 11):\n        print(number * step)\n\nprint_table(7)',
        '# Sum of list elements\nnumbers = [10, 20, 30, 40]\ntotal_sum = sum(numbers)\nprint(total_sum)',
        '# Count vowels in text\ndef count_vowels(text):\n    vowels = "aeiouAEIOU"\n    count = 0\n    for char in text:\n        if char in vowels:\n            count += 1\n    return count\n\nprint(count_vowels("kannada"))',
        '# Simple interest calculation\nprincipal = float(input("Enter principal: "))\nrate = float(input("Enter rate: "))\ntime = float(input("Enter time: "))\ninterest = (principal * rate * time) / 100\nprint(interest)',
        '# Reverse a string safely\ndef reverse_text(word):\n    return word[::-1]\n\nprint(reverse_text("python"))',
        '# Add two numbers\ndef add(x, y):\n    return x + y\nprint(add(1, 2))',
    ]

    # Moderate: Working code with minor style issues (no comments, short names, unused var, or long line)
    moderate_templates = [
        'a = int(input("Enter a: "))\nb = int(input("Enter b: "))\nc = a + b\nprint(c)',
        'x = int(input("Enter x: "))\nif x > 0:\n    print("Positive")\nelse:\n    print("Non-positive")',
        'n = 10\ns = 0\nfor i in range(1, n + 1):\n    s = s + i\nprint(s)',
        'a = 5\nb = 10\ntemp = 0\nres = a * b\nprint(res)',
        'p = float(input("p: "))\nr = float(input("r: "))\nt = float(input("t: "))\nsi = (p * r * t) / 100\nprint(si)',
        'x = "hello world this is a very long string literal that exceeds the standard seventy nine character line limit"\nprint(x)',
        'a = 12\nb = 15\nc = 20\nif a > b:\n    if a > c:\n        print(a)\n    else:\n        print(c)\nelse:\n    print(b)',
        'lst = [1, 2, 3, 4, 5]\ni = 0\nwhile i < len(lst):\n    print(lst[i])\n    i += 1',
    ]

    # Poor: Syntax errors, bare excepts, many unused variables, mixed indentation, or deeply nested messy code
    poor_templates = [
        'a = user input numeric value\nb = user input numeric value\nprint(a + b)',
        'x = int(input("Enter x: ")\nprint(x)',
        'if a > 5\n    print(a)',
        'for i in range(5)\nprint(i)',
        'a = 1\nb = 2\nc = 3\nd = 4\ne = 5\nprint(a)',
        'try:\n    x = int(input("Enter: "))\nexcept:\n    print("err")',
        'def f(x):\n\tif x > 0:\n\t    print(x)\n\telse:\n\t    print(0)',
        'a = 10\nif a > 0:\n    if a > 2:\n        if a > 4:\n            if a > 6:\n                print(a)',
        'print("hello)',
        'x = 10\ny = 20\nz = 30\nprint("done")',
    ]

    # Add base snippets from Dataset.json with heuristic weak-supervision labels
    for snippet in base_snippets:
        feats = extract_code_features(snippet)
        if feats["syntax_valid"] == 0.0:
            samples.append((snippet, "Poor"))
        elif feats["loc"] >= 2 and feats["comment_lines"] >= 1 and feats["unused_var_count"] == 0:
            samples.append((snippet, "Good"))
        else:
            samples.append((snippet, "Moderate"))

    # Generate diverse augmented examples for all 3 classes
    for _ in range(120):
        # Good variations
        tpl = rng.choice(good_templates)
        if rng.random() < 0.5:
            samples.append((f"# Step {rng.randint(1, 99)}\n" + tpl, "Good"))
        else:
            samples.append((tpl, "Good"))

        # Moderate variations
        mtpl = rng.choice(moderate_templates)
        if rng.random() < 0.5:
            mtpl = mtpl + f"\nunused_{rng.randint(1, 9)} = {rng.randint(1, 50)}"
        samples.append((mtpl, "Moderate"))

        # Poor variations
        ptpl = rng.choice(poor_templates)
        if rng.random() < 0.4:
            ptpl = ptpl + f"\nunused_a = {rng.randint(1, 9)}\nunused_b = {rng.randint(1, 9)}"
        samples.append((ptpl, "Poor"))

    samples += _real_short_programs(rng)
    return samples


def _real_short_programs(rng: random.Random) -> list[tuple[str, str]]:
    """Short, real, beginner programs (the verified quiz snippets) so the model stops
    calling any clean 3-line program 'Poor'. Rubric:
      parses, no problems             -> Moderate
      same + a comment saying its job -> Good
      broken copy that does not parse -> Poor
    The lesson examples are NOT used here: eval_code_quality.py tests on them."""
    bank = Path(__file__).resolve().parents[2] / "itrl_frontend" / "src" / "data" / "quizBank.json"
    if not bank.exists():
        return []
    codes = []
    for topic in json.loads(bank.read_text(encoding="utf-8")).values():
        for q in topic["questions"]:
            c = q.get("code")
            if c and c not in codes:
                codes.append(c)
    funcs = [
        "def square(n):\n    return n * n\n\nprint(square({k}))",
        "def add(a, b):\n    return a + b\n\nprint(add({k}, 2))",
        "def is_even(n):\n    return n % 2 == 0\n\nprint(is_even({k}))",
        "def area(l, b):\n    return l * b\n\nprint(area({k}, 3))",
    ]
    codes += [f.format(k=k) for f in funcs for k in range(2, 7)]
    out: list[tuple[str, str]] = []
    for c in codes:
        try:
            compile(c, "x", "exec")
        except SyntaxError:
            out.append((c, "Poor"))
            continue
        out.append((c, "Moderate"))
        out.append((f"# {rng.choice(['program', 'step', 'calculate', 'check'])} {rng.randint(1, 99)}\n" + c, "Good"))
        broken = c.replace(":", "", 1) if ":" in c else c.replace(")", "", 1)
        try:
            compile(broken, "x", "exec")
        except SyntaxError:
            out.append((broken, "Poor"))
    return out


def main():
    samples = _build_training_samples()
    X = np.array([[extract_code_features(code)[f] for f in FEATURE_NAMES] for code, _ in samples], dtype=float)
    label_to_idx = {lbl: idx for idx, lbl in enumerate(QUALITY_LABELS)}
    y = np.array([label_to_idx[lbl] for _, lbl in samples], dtype=int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
        class_weight="balanced",
    )
    xgb = XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.08,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=42,
        eval_metric="mlogloss",
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    models = {"random_forest": rf, "xgboost": xgb}
    metrics = {}

    for key, clf in models.items():
        cv_scores = cross_val_score(clf, X_train, y_train, cv=cv, scoring="f1_macro")
        clf.fit(X_train, y_train)
        y_pred = clf.predict(X_test)
        acc = float(accuracy_score(y_test, y_pred))
        f1 = float(f1_score(y_test, y_pred, average="macro"))
        cm = confusion_matrix(y_test, y_pred).tolist()
        metrics[key] = {
            "cv_macro_f1": round(float(np.mean(cv_scores)), 4),
            "test_accuracy": round(acc, 4),
            "test_macro_f1": round(f1, 4),
            "confusion_matrix": cm,
        }
        print(f"\n=== {key} ===")
        print(f"CV Macro F1: {metrics[key]['cv_macro_f1']} | Test Acc: {acc:.4f} | Test Macro F1: {f1:.4f}")
        print(classification_report(y_test, y_pred, target_names=QUALITY_LABELS))
        print("Confusion Matrix:", cm)

    best_model = max(
        metrics.keys(),
        key=lambda k: (metrics[k]["test_macro_f1"], metrics[k]["cv_macro_f1"]),
    )
    print(f"\nSelected best model: {best_model}")

    bundle = {
        "random_forest": rf,
        "xgboost": xgb,
        "best_model": best_model,
        "labels": QUALITY_LABELS,
        "feature_names": FEATURE_NAMES,
        "metrics": metrics,
        "dataset_size": len(samples),
    }
    out_path = Path(__file__).resolve().parent / "code_quality_models.joblib"
    joblib.dump(bundle, out_path)
    print(f"Saved model bundle to {out_path}")


if __name__ == "__main__":
    main()
