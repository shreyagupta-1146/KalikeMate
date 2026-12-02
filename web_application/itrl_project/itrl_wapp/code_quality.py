import ast
from pathlib import Path
from typing import Any
import joblib
import numpy as np

QUALITY_LABELS = ["Poor", "Moderate", "Good"]

KANNADA_QUALITY_LABELS = {
    "Good": "ಉತ್ತಮ (Good)",
    "Moderate": "ಮಧ್ಯಮ (Moderate)",
    "Poor": "ಸುಧಾರಿಸಬೇಕು (Poor)",
}

FEATURE_NAMES = [
    "syntax_valid",
    "loc",
    "total_lines",
    "blank_lines",
    "comment_lines",
    "comment_ratio",
    "avg_line_length",
    "max_line_length",
    "num_functions",
    "num_branches",
    "num_loops",
    "max_nesting_depth",
    "cyclomatic_complexity",
    "num_variables",
    "avg_var_name_len",
    "unused_var_count",
    "bare_except_count",
    "trailing_ws_lines",
    "mixed_indent",
]

_MODEL_BUNDLE_CACHE: dict[str, Any] | None = None


def _max_nesting(node: ast.AST, depth: int = 0) -> int:
    nest_types = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.FunctionDef, ast.AsyncFunctionDef, ast.With, ast.Try)
    best = depth
    for child in ast.iter_child_nodes(node):
        next_depth = depth + 1 if isinstance(child, nest_types) else depth
        best = max(best, _max_nesting(child, next_depth))
    return best


def extract_code_features(code: str) -> dict[str, float]:
    """Extract static AST and style metrics from Python source code."""
    text = code or ""
    raw_lines = text.splitlines()
    total_lines = len(raw_lines)
    blank_lines = sum(1 for ln in raw_lines if not ln.strip())
    comment_lines = sum(1 for ln in raw_lines if ln.lstrip().startswith("#"))
    non_empty = [ln for ln in raw_lines if ln.strip()]
    loc = len(non_empty)
    comment_ratio = (comment_lines / loc) if loc > 0 else 0.0
    line_lengths = [len(ln) for ln in non_empty]
    avg_line_length = float(np.mean(line_lengths)) if line_lengths else 0.0
    max_line_length = max(line_lengths) if line_lengths else 0
    trailing_ws_lines = sum(1 for ln in raw_lines if ln != ln.rstrip(" \t"))

    has_tab_indent = any(ln.startswith("\t") for ln in non_empty)
    has_space_indent = any(ln.startswith(" ") for ln in non_empty)
    mixed_indent = 1.0 if (has_tab_indent and has_space_indent) else 0.0

    syntax_valid = 0.0
    num_functions = 0
    num_branches = 0
    num_loops = 0
    max_nesting_depth = 0
    cyclomatic_complexity = 1
    assigned_vars: set[str] = set()
    loaded_vars: set[str] = set()
    bare_except_count = 0

    try:
        tree = ast.parse(text)
        syntax_valid = 1.0
        max_nesting_depth = _max_nesting(tree, 0)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                num_functions += 1
            elif isinstance(node, ast.If):
                num_branches += 1
                cyclomatic_complexity += 1
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
                num_loops += 1
                cyclomatic_complexity += 1
            elif isinstance(node, ast.BoolOp):
                cyclomatic_complexity += max(0, len(node.values) - 1)
            elif isinstance(node, ast.ExceptHandler):
                cyclomatic_complexity += 1
                if node.type is None:
                    bare_except_count += 1
            elif isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Store):
                    assigned_vars.add(node.id)
                elif isinstance(node.ctx, ast.Load):
                    loaded_vars.add(node.id)
    except SyntaxError:
        syntax_valid = 0.0

    var_names = [v for v in assigned_vars if v != "_"]
    num_variables = len(var_names)
    avg_var_name_len = float(np.mean([len(v) for v in var_names])) if var_names else 0.0
    unused_var_count = sum(1 for v in var_names if v not in loaded_vars)

    return {
        "syntax_valid": float(syntax_valid),
        "loc": float(loc),
        "total_lines": float(total_lines),
        "blank_lines": float(blank_lines),
        "comment_lines": float(comment_lines),
        "comment_ratio": round(float(comment_ratio), 4),
        "avg_line_length": round(avg_line_length, 2),
        "max_line_length": float(max_line_length),
        "num_functions": float(num_functions),
        "num_branches": float(num_branches),
        "num_loops": float(num_loops),
        "max_nesting_depth": float(max_nesting_depth),
        "cyclomatic_complexity": float(cyclomatic_complexity),
        "num_variables": float(num_variables),
        "avg_var_name_len": round(avg_var_name_len, 2),
        "unused_var_count": float(unused_var_count),
        "bare_except_count": float(bare_except_count),
        "trailing_ws_lines": float(trailing_ws_lines),
        "mixed_indent": float(mixed_indent),
    }


def generate_kannada_suggestions(features: dict[str, float]) -> list[str]:
    """Return actionable code quality suggestions in Kannada."""
    tips: list[str] = []
    if features["syntax_valid"] == 0.0:
        tips.append("ಕೋಡ್‌ನಲ್ಲಿ ಸಿಂಟ್ಯಾಕ್ಸ್ ದೋಷ (SyntaxError) ಇದೆ. ಮೊದಲು ಅದನ್ನು ಸರಿಪಡಿಸಿ.")
        return tips
    if features["loc"] == 0.0:
        tips.append("ಕೋಡ್ ಖಾಲಿಯಾಗಿದೆ. ದಯವಿಟ್ಟು ಪೈಥಾನ್ ಕೋಡ್ ಬರೆಯಿರಿ.")
        return tips
    if features["unused_var_count"] > 0:
        tips.append("ಬಳಸದ ವೇರಿಯಬಲ್‌ಗಳಿವೆ (unused variables); ಅನಗತ್ಯ ವೇರಿಯಬಲ್‌ಗಳನ್ನು ತೆಗೆದುಹಾಕಿ.")
    if features["comment_lines"] == 0 and features["loc"] >= 4:
        tips.append("ಕೋಡ್ ಅರ್ಥವಾಗಲು ಕಾಮೆಂಟ್‌ಗಳನ್ನು (#) ಸೇರಿಸಿ.")
    if features["max_line_length"] > 79:
        tips.append("ಕೆಲವು ಸಾಲುಗಳು ತುಂಬಾ ಉದ್ದವಾಗಿವೆ (79 ಅಕ್ಷರಗಳಿಗಿಂತ ಹೆಚ್ಚು); ಚಿಕ್ಕ ಸಾಲುಗಳಾಗಿ ಬರೆಯಿರಿ.")
    if features["max_nesting_depth"] >= 3:
        tips.append("ಹೆಚ್ಚು ಆಳವಾದ ನೆೆಸ್ಟಿಂಗ್ (nesting) ಇದೆ; ಫಂಕ್ಷನ್‌ಗಳನ್ನು ಬಳಸಿ ಕೋಡ್ ಸರಳಗೊಳಿಸಿ.")
    if features["bare_except_count"] > 0:
        tips.append("ಬೇರ್ 'except:' ಬದಲಿಗೆ ನಿರ್ದಿಷ್ಟ ದೋಷದ ಹೆಸರನ್ನು (ಉದಾ: except ValueError:) ಬಳಸಿ.")
    if features["mixed_indent"] > 0:
        tips.append("ಟ್ಯಾಬ್ (Tab) ಮತ್ತು ಸ್ಪೇಸ್ (Space) ಎರಡನ್ನೂ ಮಿಶ್ರಣ ಮಾಡಬೇಡಿ.")
    if features["num_variables"] > 0 and features["avg_var_name_len"] < 2.0 and features["loc"] >= 4:
        tips.append("ಅರ್ಥಪೂರ್ಣ ವೇರಿಯಬಲ್ ಹೆಸರುಗಳನ್ನು ಬಳಸಿ (ಉದಾ: a, b ಬದಲಿಗೆ total, count).")
    if not tips:
        tips.append("ಕೋಡ್ ಸ್ವಚ್ಛವಾಗಿದೆ ಮತ್ತು ಉತ್ತಮ ರಚನೆಯನ್ನು ಹೊಂದಿದೆ!")
    return tips


def _load_model_bundle() -> dict[str, Any]:
    global _MODEL_BUNDLE_CACHE
    if _MODEL_BUNDLE_CACHE is not None:
        return _MODEL_BUNDLE_CACHE
    bundle_path = Path(__file__).resolve().parent / "code_quality_models.joblib"
    if not bundle_path.exists():
        raise FileNotFoundError(f"Trained model bundle not found at {bundle_path}")
    _MODEL_BUNDLE_CACHE = joblib.load(bundle_path)
    return _MODEL_BUNDLE_CACHE


def predict_code_quality(code: str) -> dict[str, Any]:
    """Predict code quality (Good, Moderate, Poor) using Random Forest and XGBoost."""
    features = extract_code_features(code)
    if features["loc"] == 0.0:
        return {
            "quality": "Poor",
            "kannada_label": KANNADA_QUALITY_LABELS["Poor"],
            "confidence": 100.0,
            "best_model": "Validation Guard",
            "models": {
                "random_forest": {
                    "name": "Random Forest",
                    "label": "Poor",
                    "kannada_label": KANNADA_QUALITY_LABELS["Poor"],
                    "confidence": 100.0,
                },
                "xgboost": {
                    "name": "XGBoost",
                    "label": "Poor",
                    "kannada_label": KANNADA_QUALITY_LABELS["Poor"],
                    "confidence": 100.0,
                },
            },
            "metrics": {},
            "features": features,
            "suggestions": generate_kannada_suggestions(features),
        }

    bundle = _load_model_bundle()

    feature_vector = np.array([[features[name] for name in FEATURE_NAMES]], dtype=float)
    labels: list[str] = bundle["labels"]
    best_model_key: str = bundle["best_model"]

    model_results: dict[str, dict[str, Any]] = {}
    for key, display_name in (("random_forest", "Random Forest"), ("xgboost", "XGBoost")):
        clf = bundle[key]
        probs = clf.predict_proba(feature_vector)[0]
        pred_idx = int(np.argmax(probs))
        pred_label = labels[pred_idx]
        model_results[key] = {
            "name": display_name,
            "label": pred_label,
            "kannada_label": KANNADA_QUALITY_LABELS.get(pred_label, pred_label),
            "confidence": round(float(probs[pred_idx]) * 100, 1),
            "probabilities": {
                labels[i]: round(float(probs[i]) * 100, 1) for i in range(len(labels))
            },
        }

    primary = model_results[best_model_key]
    return {
        "quality": primary["label"],
        "kannada_label": primary["kannada_label"],
        "confidence": primary["confidence"],
        "best_model": primary["name"],
        "models": model_results,
        "metrics": bundle.get("metrics", {}),
        "features": features,
        "suggestions": generate_kannada_suggestions(features),
    }
