from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from deep_translator import GoogleTranslator
from difflib import SequenceMatcher
from pathlib import Path
import json
import os
import re
import requests

_DATASET_CACHE = None


def _load_dataset():
    global _DATASET_CACHE
    if _DATASET_CACHE is not None:
        return _DATASET_CACHE
    dataset_path = Path(__file__).resolve().parents[3] / "dataset" / "Dataset.json"
    try:
        if dataset_path.exists():
            with open(dataset_path, "r", encoding="utf-8") as f:
                _DATASET_CACHE = json.load(f)
        else:
            _DATASET_CACHE = []
    except Exception:
        _DATASET_CACHE = []
    return _DATASET_CACHE


def _translate_text(text: str, source: str, target: str) -> str:
    if not text or not text.strip():
        return ""
    try:
        resp = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={
                "client": "gtx",
                "sl": source,
                "tl": target,
                "dt": "t",
                "q": text,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and data and isinstance(data[0], list):
                translated = "".join(
                    seg[0] for seg in data[0] if isinstance(seg, list) and seg and seg[0]
                )
                if translated:
                    return translated
    except Exception:
        pass

    return GoogleTranslator(source=source, target=target).translate(text)


_NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}


def _replace_number_words(text: str) -> str:
    # Don't replace inside quoted strings
    parts = re.split(r'(".*?"|\'.*?\')', text)
    for idx in range(0, len(parts), 2):
        # Handle compound tens + units like "twenty five" or "twenty-five"
        def _compound(m):
            return str(_NUM_WORDS[m.group(1)] + _NUM_WORDS[m.group(2)])

        parts[idx] = re.sub(
            r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[-\s]+(one|two|three|four|five|six|seven|eight|nine)\b",
            _compound,
            parts[idx],
        )
        parts[idx] = re.sub(
            r"\b(" + "|".join(_NUM_WORDS.keys()) + r")\b",
            lambda m: str(_NUM_WORDS[m.group(1)]),
            parts[idx],
        )
    return "".join(parts)


def _format_input_expr(var: str, hint: str = "") -> str:
    h = hint.lower()
    if "float" in h or "decimal" in h:
        return f'{var} = float(input("Enter {var}: "))'
    if any(tok in h for tok in ("integer", "int", "numeric", "number")):
        return f'{var} = int(input("Enter {var}: "))'
    return f'{var} = input("Enter {var}: ")'


def _is_user_input_phrase(val: str) -> bool:
    v = val.lower().strip()
    return bool(
        re.search(
            r"(?:user(?:'s)?\s+input|input\s+(?:from\s+(?:the\s+)?user|value)|(?:value|number)\s+(?:from|provided\s+by|given\s+by|entered\s+by)\s+(?:the\s+)?user)",
            v,
        )
    )


def _rule_based_python(text: str):
    s = text.strip().rstrip(".")
    low = _replace_number_words(s.lower())

    # Print statements
    m = re.match(r"^(?:print|display|show|output)\s+(?:the\s+)?(?:value\s+of\s+)?(.+)$", low)
    if m:
        arg = m.group(1).strip()
        if (arg.startswith('"') and arg.endswith('"')) or (arg.startswith("'") and arg.endswith("'")):
            return f"print({arg})"
        if re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", arg) or re.match(r"^\d+(?:\.\d+)?$", arg):
            return f"print({arg})"
        if arg.startswith("variable "):
            var = arg.replace("variable ", "", 1).strip()
            return f"print({var})"
        return f'print("{arg}")'

    # Input statements
    m = re.match(
        r"^(?:take|get|read|accept|input)\s+(?:an?\s+)?(?:(integer|int|float|string|str)\s+)?(?:input\s+)?(?:for\s+|value\s+of\s+|variable\s+)?([a-zA-Z_][a-zA-Z0-9_]*)(?:\s+from\s+(?:the\s+)?user)?$",
        low,
    )
    if m:
        kind, var = m.group(1), m.group(2)
        return _format_input_expr(var, kind or "")

    # Assignment: "assign 5 to x", "store 10 in variable a", "set x to 5", "assign user input numeric value to a"
    m = re.match(
        r"^(?:assign|store|put|set)\s+(?:the\s+)?(?:number\s+|value\s+)?(.+?)\s+(?:to|in|into)\s+(?:(?:a|the)\s+)?(?:variable\s+(?:called\s+|named\s+)?)?([a-zA-Z_][a-zA-Z0-9_]*)$",
        low,
    )
    if m:
        val, var = m.group(1).strip(), m.group(2).strip()
        if _is_user_input_phrase(val):
            return _format_input_expr(var, val)
        # Check for "store the sum/product/difference of a and b in [variable] result"
        op_m = re.match(
            r"^(?:the\s+)?(sum|addition|difference|product|multiplication|quotient|division)\s+of\s+([a-zA-Z0-9_]+)\s+and\s+([a-zA-Z0-9_]+)$",
            val,
        )
        if op_m:
            kind, a, b = op_m.group(1), op_m.group(2), op_m.group(3)
            op_map = {
                "sum": "+",
                "addition": "+",
                "difference": "-",
                "product": "*",
                "multiplication": "*",
                "quotient": "/",
                "division": "/",
            }
            return f"{var} = {a} {op_map[kind]} {b}"
        return f"{var} = {val}"

    m = re.match(
        r"^add\s+(\d+(?:\.\d+)?)\s+(?:to|in|into)\s+(?:the\s+)?(?:variable\s+)?([a-zA-Z_][a-zA-Z0-9_]*)$",
        low,
    )
    if m:
        val, var = m.group(1).strip(), m.group(2).strip()
        return f"{var} += {val}"

    m = re.match(
        r"^declare\s+(?:a\s+|an\s+|the\s+)?(?:(integer|int|float|string|str)\s+)?variable\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+and\s+(?:store|assign|put|collect)\s+(?:the\s+)?(?:number\s+|value\s+)?(.+?)(?:\s+(?:in\s+it|to\s+[a-zA-Z_][a-zA-Z0-9_]*))?$",
        low,
    )
    if m:
        kind, var, val = m.group(1), m.group(2).strip(), m.group(3).strip()
        if _is_user_input_phrase(val):
            return _format_input_expr(var, f"{kind or ''} {val}")
        return f"{var} = {val}"

    # Arithmetic: "add 2 and 5" / "add the numbers 2 and 5" / "add a and b and store in result" / "sum of a and b"
    arith_low = re.sub(r"\b(?:the\s+)?(?:numbers?|values?)\s+", "", low)
    ops = [
        (r"^(?:add|sum(?:\s+of)?)\s+([a-zA-Z0-9_]+)\s+and\s+([a-zA-Z0-9_]+)(?:\s+and\s+(?:assign|store|put|collect)\s+(?:(?:it|their\s+\w+)\s+)?(?:to|in|into)\s+(?:a\s+variable\s+(?:called\s+|named\s+)?|variable\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?$", "+"),
        (r"^subtract\s+([a-zA-Z0-9_]+)\s+from\s+([a-zA-Z0-9_]+)(?:\s+and\s+(?:assign|store|put|collect)\s+(?:(?:it|their\s+\w+)\s+)?(?:to|in|into)\s+(?:a\s+variable\s+(?:called\s+|named\s+)?|variable\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?$", "-_rev"),
        (r"^multiply\s+([a-zA-Z0-9_]+)\s+(?:and|by)\s+([a-zA-Z0-9_]+)(?:\s+and\s+(?:assign|store|put|collect)\s+(?:(?:it|their\s+\w+)\s+)?(?:to|in|into)\s+(?:a\s+variable\s+(?:called\s+|named\s+)?|variable\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?$", "*"),
        (r"^divide\s+([a-zA-Z0-9_]+)\s+by\s+([a-zA-Z0-9_]+)(?:\s+and\s+(?:assign|store|put|collect)\s+(?:(?:it|their\s+\w+)\s+)?(?:to|in|into)\s+(?:a\s+variable\s+(?:called\s+|named\s+)?|variable\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?$", "/"),
    ]
    for pattern, op in ops:
        m = re.match(pattern, arith_low)
        if m:
            a, b, target = m.group(1), m.group(2), m.group(3) or "result"
            if op == "-_rev":
                return f"{target} = {b} - {a}"
            return f"{target} = {a} {op} {b}"

    # Conditionals
    if low in ("else", "otherwise", "if not", "else:"):
        return "else:"

    m = re.match(r"^(if|else if|elif)\s+(.+)$", low)
    if m:
        kw = "elif" if m.group(1) in ("else if", "elif") else "if"
        cond = m.group(2).strip().rstrip(":")
        cond = (
            cond.replace(" is greater than or equal to ", " >= ")
            .replace(" is less than or equal to ", " <= ")
            .replace(" is greater than ", " > ")
            .replace(" is less than ", " < ")
            .replace(" is equal to ", " == ")
            .replace(" is not equal to ", " != ")
            .replace(" greater than ", " > ")
            .replace(" less than ", " < ")
            .replace(" equal to ", " == ")
        )
        return f"{kw} {cond}:"

    # Loops
    m = re.match(r"^for\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+from\s+(\d+)\s+to\s+(\d+)$", low)
    if m:
        var, start, end = m.group(1), int(m.group(2)), int(m.group(3))
        return f"for {var} in range({start}, {end + 1}):"

    m = re.match(r"^(?:repeat|loop)\s+(\d+)\s+times$", low)
    if m:
        return f"for i in range({m.group(1)}):"

    m = re.match(r"^while\s+(.+)$", low)
    if m:
        cond = m.group(1).strip().rstrip(":")
        return f"while {cond}:"

    return None


@csrf_exempt
def translate_algorithm(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            kannada_algorithm = data.get("text", "")
            translated_text = _translate_text(kannada_algorithm, "kn", "en")
            lowercase_text = translated_text.lower().strip()
            python_code = model_inference(lowercase_text)
            return JsonResponse({"generatedText": python_code})
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)


def model_inference(english_algorithm: str) -> str:
    # 1. Try Hugging Face Inference Router if HF_TOKEN is configured
    hf_token = os.environ.get("HF_TOKEN")
    if hf_token:
        try:
            api_url = "https://router.huggingface.co/hf-inference/models/AshArya/ITRLTrained"
            headers = {"Authorization": f"Bearer {hf_token}"}
            response = requests.post(
                api_url, headers=headers, json={"inputs": english_algorithm}, timeout=10
            )
            if response.status_code == 200:
                result = response.json()
                if isinstance(result, list) and len(result) > 0:
                    generated_text = result[0].get("generated_text", "")
                    if generated_text:
                        return generated_text
        except Exception:
            pass

    # 2. Rule-based Python generator
    rule_code = _rule_based_python(english_algorithm)
    if rule_code:
        return rule_code

    # 3. Fuzzy match against Dataset.json
    dataset = _load_dataset()
    best_score = 0.0
    best_code = None
    query = english_algorithm.lower().strip()
    for item in dataset:
        item_text = str(item.get("text", "")).lower().strip()
        if not item_text:
            continue
        score = SequenceMatcher(None, query, item_text).ratio()
        if score > best_score:
            best_score = score
            best_code = item.get("code", "")

    if best_code and best_score >= 0.78:
        return best_code

    return f"# {english_algorithm}"


def _simple_kannada_error(error_message: str) -> str:
    msg = (error_message or "").strip()
    if not msg:
        return ""

    # If a full traceback is pasted, focus on the final error line and line number
    lines = [l.strip() for l in msg.splitlines() if l.strip()]
    last_line = lines[-1] if lines else msg
    low = last_line.lower()

    line_match = re.search(r"line\s+(\d+)", msg, re.IGNORECASE)
    line_prefix = f"ಸಾಲು {line_match.group(1)} ರಲ್ಲಿ ದೋಷ: " if line_match else "ದೋಷ: "

    if "unterminated string literal" in low or "eol while scanning string literal" in low:
        return f'{line_prefix}ಪದದ ಮುಂದೆ ಅಥವಾ ಹಿಂದೆ ಉದ್ಧರಣ ಚಿಹ್ನೆ (" " ಅಥವಾ \' \') ಹಾಕುವುದನ್ನು ಮರೆತಿದ್ದೀರಿ.'

    if "expected ':'" in low:
        return f"{line_prefix}ಸಾಲಿನ ಕೊನೆಯಲ್ಲಿ ':' ಚಿಹ್ನೆ ಹಾಕುವುದನ್ನು ಮರೆತಿದ್ದೀರಿ."

    if "was never closed" in low or "unexpected eof" in low:
        return f"{line_prefix}ಆವರಣ ( ) ಅಥವಾ [ ] ಮುಚ್ಚುವುದನ್ನು ಮರೆತಿದ್ದೀರಿ."

    if "indentationerror" in low or "expected an indented block" in low or "unexpected indent" in low:
        return f"{line_prefix}ಸಾಲಿನ ಮುಂದೆ ಕೊಟ್ಟಿರುವ ಸ್ಪೇಸ್ (Indentation) ತಪ್ಪಾಗಿದೆ."

    if "syntaxerror" in low:
        return f"{line_prefix}ಕೋಡ್ ಬರೆಯುವ ರೀತಿ ತಪ್ಪಾಗಿದೆ. ಚಿಹ್ನೆಗಳು ಮತ್ತು ಪದಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."

    name_match = re.search(r"name '([^']+)' is not defined", last_line)
    if name_match:
        var_name = name_match.group(1)
        return f"{line_prefix}'{var_name}' ಎಂಬುದನ್ನು ಮೊದಲು ವ್ಯಾಖ್ಯಾನಿಸಿಲ್ಲ (define ಮಾಡಿಲ್ಲ). ಹೆಸರನ್ನು ಸರಿಯಾಗಿ ಬರೆದಿದ್ದೀರಾ ನೋಡಿ."

    if "zerodivisionerror" in low or "division by zero" in low:
        return f"{line_prefix}ಯಾವುದೇ ಸಂಖ್ಯೆಯನ್ನು 0 ಯಿಂದ ಭಾಗಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ."

    if "valueerror" in low:
        return f"{line_prefix}ನೀಡಿದ ಮೌಲ್ಯ ತಪ್ಪಾಗಿದೆ (ಉದಾಹರಣೆಗೆ: ಅಕ್ಷರವನ್ನು ಸಂಖ್ಯೆಯಾಗಿ ಬದಲಾಯಿಸಲು ಆಗುವುದಿಲ್ಲ)."

    if "typeerror" in low:
        return f"{line_prefix}ತಪ್ಪಾದ ಡೇಟಾ ಪ್ರಕಾರ ಬಳಸಲಾಗಿದೆ (ಉದಾಹರಣೆಗೆ: ಸಂಖ್ಯೆ ಮತ್ತು ಪದವನ್ನು ಒಟ್ಟಿಗೆ ಸೇರಿಸಲು ಆಗುವುದಿಲ್ಲ)."

    if "indexerror" in low:
        return f"{line_prefix}ಪಟ್ಟಿಯಲ್ಲಿ (list) ಇಲ್ಲದ ಸ್ಥಾನವನ್ನು ಕೇಳಲಾಗಿದೆ."

    if "keyerror" in low:
        return f"{line_prefix}ನಿಘಂಟಿನಲ್ಲಿ (dictionary) ಇಲ್ಲದ ಕೀ ಬಳಸಲಾಗಿದೆ."

    if "attributeerror" in low:
        return f"{line_prefix}ಈ ವಸ್ತುವಿಗೆ ಅಂತಹ ಗುಣ ಅಥವಾ ಕ್ರಿಯೆ ಇಲ್ಲ."

    if "modulenotfounderror" in low or "importerror" in low:
        return f"{line_prefix}ನೀವು ಬಳಸಿದ ಮಾಡ್ಯೂಲ್ (module) ಸಿಗಲಿಲ್ಲ."

    return _translate_text(last_line, "en", "kn")


@csrf_exempt
def translate_error_message(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            error_message = data.get("text", "")
            translated_error = _simple_kannada_error(error_message)
            return JsonResponse({"translatedText": translated_error})
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def translate_about(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            text = data.get("text", "")
            translated_text = _translate_text(text, "kn", "en")
            return JsonResponse({"translatedText": translated_text})
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def activate_model(request):
    if request.method == "POST":
        try:
            _load_dataset()
            return JsonResponse({"message": "Model activated successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=400)


@csrf_exempt
def predict_quality(request):
    if request.method == "POST":
        try:
            from .code_quality import predict_code_quality

            data = json.loads(request.body)
            code = data.get("code", "")
            result = predict_code_quality(code)
            return JsonResponse(result)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def classify_error(request):
    if request.method == "POST":
        try:
            from .error_classifier import classify_error_hybrid

            data = json.loads(request.body)
            error_text = data.get("text", "")
            code = data.get("code", "")
            result = classify_error_hybrid(error_text, code)
            return JsonResponse(result)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def explain_code(request):
    if request.method == "POST":
        try:
            from .code_explainer import explain_code_line_by_line

            data = json.loads(request.body)
            code = data.get("code", "")
            result = explain_code_line_by_line(code)
            return JsonResponse(result)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)
