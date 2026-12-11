"""API views for KalikeMate.

Code generation lives in codegen.py (rules -> local fine-tuned CodeT5 -> dataset match),
Kannada -> English in translation.py (Google with a disk cache, offline glossary fallback).
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import re

from . import codegen, translation


def _bad_method():
    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def translate_algorithm(request):
    """Kannada (or English) algorithm sentence -> one Python statement.

    Body: {"text": "...", "context": "<code already in the editor>", "offline": false}
    Reply: {"generatedText", "english", "source" (rules/model/dataset/fallback), "translator"}
    """
    if request.method != "POST":
        return _bad_method()
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)
    text = (data.get("text") or "").strip()
    if not text:
        return JsonResponse({"error": "Empty text"}, status=400)
    context = data.get("context") or ""
    if isinstance(context, list):
        context = "\n".join(str(c) for c in context)
    try:
        english, method = translation.kannada_to_english(
            text, offline_only=bool(data.get("offline")), context_vars=codegen._context_vars(context)
        )
        english = translation.kannada_hints(text, english)
        result = codegen.generate_code(english, context)
        return JsonResponse({
            "generatedText": result["code"],
            "english": english,
            "source": result["source"],
            "translator": method,
            # numbers in the Kannada that are missing from the code: the UI warns instead of hiding it
            "missingNumbers": sorted(translation.numbers(text) - translation.numbers(result["code"])),
        })
    except Exception as e:  # never send the student a stack trace
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def translate_batch(request):
    """UI 'Translate to English' button: {"texts": [...], "source": "kn", "target": "en"} -> {"translations": [...]}"""
    if request.method != "POST":
        return _bad_method()
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)
    texts = data.get("texts") or []
    if not isinstance(texts, list) or len(texts) > 400:
        return JsonResponse({"error": "texts must be a list of at most 400 strings"}, status=400)
    src, tgt = data.get("source", "kn"), data.get("target", "en")
    # uncached strings go to Google in parallel (one by one took ~1 s each)
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda t: translation.translate(str(t), src, tgt)[0], texts))
    out = [r or str(t) for r, t in zip(results, texts)]
    return JsonResponse({"translations": out, "online": translation.is_online()})


def _template_kannada_error(error_message: str) -> str | None:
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

    return None


def _simple_kannada_error(error_message: str) -> tuple[str, str]:
    """-> (Kannada text, method): 'template' = hand-written explanation, 'machine' = Google, 'none' = untranslated."""
    msg = (error_message or "").strip()
    if not msg:
        return "", "none"
    text = _template_kannada_error(msg)
    if text:
        return text, "template"
    last_line = [l.strip() for l in msg.splitlines() if l.strip()][-1]
    # keep the exception name in English (students search for it), translate only the message part
    name, _, rest = last_line.partition(":")
    if rest.strip() and re.fullmatch(r"[A-Za-z]+(?:Error|Exception|Warning)", name.strip()):
        tr = translation.translate(rest.strip(), "en", "kn")[0]
        return (f"{name.strip()}: {tr}", "machine") if tr else (last_line, "none")
    tr = translation.translate(last_line, "en", "kn")[0]
    return (tr, "machine") if tr else (last_line, "none")


@csrf_exempt
def translate_error_message(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            error_message = data.get("text", "")
            translated_error, method = _simple_kannada_error(error_message)
            # 'machine' means Google translated it: the UI labels it as machine translation
            return JsonResponse({"translatedText": translated_error, "method": method})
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
            src = data.get("source", "kn")
            tgt = data.get("target", "en")
            translated_text = translation.translate(text, src, tgt)[0] or text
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
            loaded = codegen.warm_up()
            return JsonResponse({"message": "Model activated successfully", "model": loaded})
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
            error_text = (data.get("text") or "").strip()
            code = data.get("code", "")
            if not error_text:
                return JsonResponse({"error": "Empty error message"}, status=400)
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
