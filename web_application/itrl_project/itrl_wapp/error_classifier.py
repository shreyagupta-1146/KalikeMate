import re
from pathlib import Path
from typing import Any
import joblib
import numpy as np

from .code_quality import extract_code_features

ERROR_CLASSES = [
    "SyntaxError",
    "IndentationError",
    "NameError",
    "TypeError",
    "ValueError",
    "ZeroDivisionError",
    "IndexError",
    "KeyError",
    "AttributeError",
    "ImportError",
]

KANNADA_ERROR_GUIDE: dict[str, dict[str, str]] = {
    "SyntaxError": {
        "title": "ಸಿಂಟ್ಯಾಕ್ಸ್ ದೋಷ (SyntaxError)",
        "explanation": "ಕೋಡ್ ಬರೆಯುವ ನಿಯಮದಲ್ಲಿ ತಪ್ಪಾಗಿದೆ (ಉದಾ: ':' ಮರೆತಿರುವುದು, ಆವರಣ ಅಥವಾ ಉದ್ಧರಣ ಚಿಹ್ನೆ ಮುಚ್ಚದಿರುವುದು).",
        "fix": "ಸಾಲಿನ ಕೊನೆಯಲ್ಲಿ ':' ಇದೆಯೇ, ಮತ್ತು ಎಲ್ಲಾ ( ), [ ], \" \" ಸರಿಯಾಗಿ ಮುಚ್ಚಿವೆಯೇ ಪರಿಶೀಲಿಸಿ.",
    },
    "IndentationError": {
        "title": "ಇಂಡೆಂಟೇಶನ್ ದೋಷ (IndentationError)",
        "explanation": "ಸಾಲಿನ ಮುಂದೆ ಕೊಟ್ಟಿರುವ ಸ್ಪೇಸ್ (Indentation) ಸರಿಯಾಗಿಲ್ಲ.",
        "fix": "if, for, while, def ನಂತರದ ಸಾಲುಗಳಿಗೆ ಒಂದೇ ರೀತಿಯ 4 ಸ್ಪೇಸ್‌ಗಳನ್ನು ಬಳಸಿ.",
    },
    "NameError": {
        "title": "ಹೆಸರಿನ ದೋಷ (NameError)",
        "explanation": "ವ್ಯಾಖ್ಯಾನಿಸದ ವೇರಿಯಬಲ್ ಅಥವಾ ಫಂಕ್ಷನ್ ಹೆಸರನ್ನು ಬಳಸಲಾಗಿದೆ.",
        "fix": "ವೇರಿಯಬಲ್ ಬಳಸುವ ಮೊದಲು ಅದಕ್ಕೆ ಮೌಲ್ಯ ನೀಡಿ ಮತ್ತು ಹೆಸರಿನ ಅಕ್ಷರದೋಷ (spelling) ಪರಿಶೀಲಿಸಿ.",
    },
    "TypeError": {
        "title": "ಡೇಟಾ ಪ್ರಕಾರದ ದೋಷ (TypeError)",
        "explanation": "ಹೊಂದಿಕೆಯಾಗದ ಡೇಟಾ ಪ್ರಕಾರಗಳ ಮೇಲೆ ಕ್ರಿಯೆ ನಡೆಸಲಾಗಿದೆ (ಉದಾ: ಪದ ಮತ್ತು ಸಂಖ್ಯೆಯನ್ನು ಕೂಡಿಸುವುದು).",
        "fix": "int(), float(), ಅಥವಾ str() ಬಳಸಿ ಡೇಟಾ ಪ್ರಕಾರವನ್ನು ಸರಿಯಾಗಿ ಬದಲಾಯಿಸಿ.",
    },
    "ValueError": {
        "title": "ಮೌಲ್ಯದ ದೋಷ (ValueError)",
        "explanation": "ಫಂಕ್ಷನ್‌ಗೆ ಸರಿಯಾದ ಪ್ರಕಾರದ ಆದರೆ ತಪ್ಪಾದ ಮೌಲ್ಯವನ್ನು ನೀಡಲಾಗಿದೆ.",
        "fix": "ಇನ್‌ಪುಟ್ ಮೌಲ್ಯವು ನಿರೀಕ್ಷಿತ ರೂಪದಲ್ಲಿದೆಯೇ (ಉದಾ: int() ಗೆ ಅಕ್ಷರಗಳ ಬದಲು ಸಂಖ್ಯೆ) ಪರಿಶೀಲಿಸಿ.",
    },
    "ZeroDivisionError": {
        "title": "ಶೂನ್ಯದಿಂದ ಭಾಗಿಸುವ ದೋಷ (ZeroDivisionError)",
        "explanation": "ಯಾವುದೇ ಸಂಖ್ಯೆಯನ್ನು 0 ಯಿಂದ ಭಾಗಿಸಲು ಪ್ರಯತ್ನಿಸಲಾಗಿದೆ.",
        "fix": "ಭಾಗಿಸುವ ಮೊದಲು ಭಾಜಕವು (divisor) 0 ಅಲ್ಲ ಎಂದು if ಷರತ್ತಿನಿಂದ ಪರಿಶೀಲಿಸಿ.",
    },
    "IndexError": {
        "title": "ಇಂಡೆಕ್ಸ್ ದೋಷ (IndexError)",
        "explanation": "ಪಟ್ಟಿಯಲ್ಲಿ (list) ಇಲ್ಲದ ಸ್ಥಾನವನ್ನು (index) ಪ್ರವೇಶಿಸಲು ಪ್ರಯತ್ನಿಸಲಾಗಿದೆ.",
        "fix": "ಪಟ್ಟಿಯ ಉದ್ದವನ್ನು len() ನಿಂದ ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಮಾನ್ಯವಾದ ಇಂಡೆಕ್ಸ್ ಬಳಸಿ.",
    },
    "KeyError": {
        "title": "ಕೀ ದೋಷ (KeyError)",
        "explanation": "ನಿಘಂಟಿನಲ್ಲಿ (dictionary) ಇಲ್ಲದ ಕೀ (key) ಅನ್ನು ಹುಡುಕಲಾಗಿದೆ.",
        "fix": "dict.get(key) ಬಳಸಿ ಅಥವಾ ಕೀ ನಿಘಂಟಿನಲ್ಲಿ ಇದೆಯೇ ಎಂದು 'in' ನಿಂದ ಪರಿಶೀಲಿಸಿ.",
    },
    "AttributeError": {
        "title": "ಗುಣಲಕ್ಷಣ ದೋಷ (AttributeError)",
        "explanation": "ಈ ವಸ್ತುವಿಗೆ (object) ಅಂತಹ ಗುಣ ಅಥವಾ ಮೆಥಡ್ (method) ಇಲ್ಲ.",
        "fix": "ವಸ್ತುವಿನ ಡೇಟಾ ಪ್ರಕಾರ ಮತ್ತು ಮೆಥಡ್ ಹೆಸರನ್ನು ಪರಿಶೀಲಿಸಿ.",
    },
    "ImportError": {
        "title": "ಇಂಪೋರ್ಟ್ ದೋಷ (ImportError)",
        "explanation": "ನೀವು import ಮಾಡಲು ಪ್ರಯತ್ನಿಸಿದ ಮಾಡ್ಯೂಲ್ ಅಥವಾ ಹೆಸರು ಸಿಗಲಿಲ್ಲ.",
        "fix": "ಮಾಡ್ಯೂಲ್ ಹೆಸರು ಸರಿಯಾಗಿದೆಯೇ ಮತ್ತು ಅದು ಇನ್‌ಸ್ಟಾಲ್ ಆಗಿದೆಯೇ ಪರಿಶೀಲಿಸಿ.",
    },
}

STRUCTURED_FEATURE_NAMES = [
    "has_line_number",
    "err_line_count",
    "err_char_len",
    "has_traceback",
    "has_caret",
    "mentions_colon",
    "mentions_unterminated_str",
    "mentions_never_closed",
    "mentions_indent",
    "mentions_not_defined",
    "mentions_division_zero",
    "mentions_operand_type",
    "mentions_invalid_literal",
    "mentions_out_of_range",
    "mentions_no_attribute",
    "mentions_no_module",
    "mentions_key_missing",
    "has_code",
    "code_syntax_valid",
    "code_mixed_indent",
    "code_num_branches",
    "code_num_loops",
]

_ERROR_BUNDLE_CACHE: dict[str, Any] | None = None


def extract_structured_error_features(error_text: str, code: str = "") -> dict[str, float]:
    """Extract structured features from an error message/traceback and optional Python code."""
    msg = error_text or ""
    low = msg.lower()
    lines = [ln for ln in msg.splitlines() if ln.strip()]

    code_text = code or ""
    has_code = 1.0 if code_text.strip() else 0.0
    code_feats = extract_code_features(code_text) if has_code else {
        "syntax_valid": 0.0,
        "mixed_indent": 0.0,
        "num_branches": 0.0,
        "num_loops": 0.0,
    }

    return {
        "has_line_number": 1.0 if re.search(r"\bline\s+\d+", low) else 0.0,
        "err_line_count": float(len(lines)),
        "err_char_len": float(len(msg)),
        "has_traceback": 1.0 if "traceback" in low else 0.0,
        "has_caret": 1.0 if "^" in msg else 0.0,
        "mentions_colon": 1.0 if ("expected ':'" in low or "invalid syntax" in low) else 0.0,
        "mentions_unterminated_str": 1.0 if ("unterminated string" in low or "eol while scanning" in low) else 0.0,
        "mentions_never_closed": 1.0 if ("was never closed" in low or "unexpected eof" in low) else 0.0,
        "mentions_indent": 1.0 if ("indent" in low) else 0.0,
        "mentions_not_defined": 1.0 if ("is not defined" in low) else 0.0,
        "mentions_division_zero": 1.0 if ("division by zero" in low or "modulo by zero" in low) else 0.0,
        "mentions_operand_type": 1.0 if ("unsupported operand" in low or "can only concatenate" in low or "not callable" in low or "argument" in low) else 0.0,
        "mentions_invalid_literal": 1.0 if ("invalid literal" in low or "could not convert" in low or "unpack" in low) else 0.0,
        "mentions_out_of_range": 1.0 if ("out of range" in low) else 0.0,
        "mentions_no_attribute": 1.0 if ("has no attribute" in low) else 0.0,
        "mentions_no_module": 1.0 if ("no module named" in low or "cannot import name" in low) else 0.0,
        "mentions_key_missing": 1.0 if ("keyerror" in low or re.search(r"^\s*keyerror\b", low, re.M)) else 0.0,
        "has_code": has_code,
        "code_syntax_valid": float(code_feats["syntax_valid"]),
        "code_mixed_indent": float(code_feats["mixed_indent"]),
        "code_num_branches": float(code_feats["num_branches"]),
        "code_num_loops": float(code_feats["num_loops"]),
    }


_ALIASES = {"ModuleNotFoundError": "ImportError", "TabError": "IndentationError"}


def _named_exception(error_text: str, classes: list[str]) -> str | None:
    """'...\nIndexError: pop from empty list' -> 'IndexError' (only for the 10 known classes)."""
    for line in reversed((error_text or "").strip().splitlines()):
        m = re.match(r"^\s*([A-Za-z]+(?:Error|Exception))\b", line)
        if m:
            return _ALIASES.get(m.group(1), m.group(1))  # may be outside the 10 trained classes
    return None


def _load_error_bundle() -> dict[str, Any]:
    global _ERROR_BUNDLE_CACHE
    if _ERROR_BUNDLE_CACHE is not None:
        return _ERROR_BUNDLE_CACHE
    bundle_path = Path(__file__).resolve().parent / "error_classifier_models.joblib"
    if not bundle_path.exists():
        raise FileNotFoundError(f"Trained error classifier bundle not found at {bundle_path}")
    _ERROR_BUNDLE_CACHE = joblib.load(bundle_path)
    return _ERROR_BUNDLE_CACHE


def classify_error_hybrid(error_text: str, code: str = "") -> dict[str, Any]:
    """Classify Python error using TF-IDF + Linear SVM, Random Forest, and hybrid soft-voting."""
    bundle = _load_error_bundle()
    classes: list[str] = bundle["classes"]
    svm_pipe = bundle["svm_pipeline"]
    rf_clf = bundle["rf_classifier"]
    w_svm: float = float(bundle["w_svm"])
    w_rf: float = float(bundle["w_rf"])

    text_input = [error_text or ""]
    struct_dict = extract_structured_error_features(error_text, code)
    struct_vec = np.array([[struct_dict[name] for name in STRUCTURED_FEATURE_NAMES]], dtype=float)

    svm_probs = svm_pipe.predict_proba(text_input)[0]
    rf_probs = rf_clf.predict_proba(struct_vec)[0]
    hybrid_probs = (w_svm * svm_probs) + (w_rf * rf_probs)

    svm_idx = int(np.argmax(svm_probs))
    rf_idx = int(np.argmax(rf_probs))
    hyb_idx = int(np.argmax(hybrid_probs))

    hyb_label = classes[hyb_idx]
    named = _named_exception(error_text, classes)
    if named is not None and named not in classes:
        # e.g. RecursionError: the models only know 10 classes, so do not force one of them on it
        return {
            "error_type": named,
            "decided_by": "exception_name",
            "known_class": False,
            "uncertain": False,
            "confidence": 100.0,
            "kannada_title": f"{named}",
            "kannada_explanation": "ಈ ದೋಷದ ಪ್ರಕಾರವನ್ನು ನಮ್ಮ ಮಾದರಿಗಳಿಗೆ ಕಲಿಸಿಲ್ಲ. ಕೊನೆಯ ಸಾಲಿನ ಸಂದೇಶವನ್ನು ಓದಿ, ಸೂಚಿಸಿದ ಸಾಲನ್ನು ಪರಿಶೀಲಿಸಿ.",
            "kannada_fix": "",
            "models": {k: {"name": k, "label": named, "confidence": 0.0, "weight": 0} for k in ("linear_svm", "random_forest", "hybrid")},
            "metrics": bundle.get("metrics", {}),
        }
    # When Python's own last line names the exception, trust it: the models are a fallback for
    # partial or unusual messages. 'decided_by' tells the UI which one answered.
    decided_by = "hybrid_model"
    if named is not None and named != hyb_label:
        hyb_label = named
        decided_by = "exception_name"
    elif named is not None:
        decided_by = "exception_name+model"
    guide = KANNADA_ERROR_GUIDE.get(hyb_label, {})
    line_match = re.search(r"line\s+(\d+)", error_text or "", re.IGNORECASE)
    line_prefix = f"ಸಾಲು {line_match.group(1)} ರಲ್ಲಿ — " if line_match else ""

    return {
        "error_type": hyb_label,
        "decided_by": decided_by,
        "known_class": True,
        # the models alone, under 50%: say so instead of sounding sure
        "uncertain": decided_by == "hybrid_model" and float(hybrid_probs[hyb_idx]) < 0.5,
        "confidence": round(float(hybrid_probs[classes.index(hyb_label)]) * 100, 1) if decided_by == "hybrid_model" else 100.0,
        "kannada_title": guide.get("title", hyb_label),
        "kannada_explanation": f"{line_prefix}{guide.get('explanation', '')}",
        "kannada_fix": guide.get("fix", ""),
        "models": {
            "linear_svm": {
                "name": "TF-IDF + Linear SVM",
                "label": classes[svm_idx],
                "confidence": round(float(svm_probs[svm_idx]) * 100, 1),
                "weight": w_svm,
            },
            "random_forest": {
                "name": "Random Forest (Structured)",
                "label": classes[rf_idx],
                "confidence": round(float(rf_probs[rf_idx]) * 100, 1),
                "weight": w_rf,
            },
            "hybrid": {
                "name": "Hybrid (SVM + RF)",
                "label": hyb_label,
                "confidence": round(float(hybrid_probs[hyb_idx]) * 100, 1),
            },
        },
        "metrics": bundle.get("metrics", {}),
    }
