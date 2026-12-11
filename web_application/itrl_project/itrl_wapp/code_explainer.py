import ast
import re
from typing import Any


_BINOP_KANNADA = {
    ast.Add: "ಮೊತ್ತ (+)",
    ast.Sub: "ವ್ಯತ್ಯಾಸ (-)",
    ast.Mult: "ಗುಣಲಬ್ಧ (*)",
    ast.Div: "ಭಾಗಾಕಾರ (/)",
    ast.FloorDiv: "ಪೂರ್ಣಾಂಕ ಭಾಗಾಕಾರ (//)",
    ast.Mod: "ಶೇಷ (%)",
    ast.Pow: "ಘಾತ (**)",
}

_AUGOP_KANNADA = {
    ast.Add: "ಹೆಚ್ಚಿಸುತ್ತದೆ (+=)",
    ast.Sub: "ಕಡಿಮೆ ಮಾಡುತ್ತದೆ (-=)",
    ast.Mult: "ಗುಣಿಸುತ್ತದೆ (*=)",
    ast.Div: "ಭಾಗಿಸುತ್ತದೆ (/=)",
}


def _unparse_safe(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _explain_input_call(call: ast.Call, target: str) -> str | None:
    if not isinstance(call, ast.Call):
        return None
    func_name = _unparse_safe(call.func)
    if func_name == "input":
        return f"ಬಳಕೆದಾರರಿಂದ ಇನ್‌ಪುಟ್ ಪಡೆದು '{target}' ವೇರಿಯಬಲ್‌ನಲ್ಲಿ ಸಂಗ್ರಹಿಸುತ್ತದೆ."
    if func_name in ("int", "float", "str") and call.args:
        inner = call.args[0]
        if isinstance(inner, ast.Call) and _unparse_safe(inner.func) == "input":
            kind_kn = {
                "int": "ಪೂರ್ಣಾಂಕ (int)",
                "float": "ದಶಮಾಂಶ (float)",
                "str": "ಪದ (str)",
            }[func_name]
            return f"ಬಳಕೆದಾರರಿಂದ {kind_kn} ಇನ್‌ಪುಟ್ ಪಡೆದು '{target}' ವೇರಿಯಬಲ್‌ನಲ್ಲಿ ಸಂಗ್ರಹಿಸುತ್ತದೆ."
    return None


def _explain_stmt(node: ast.AST, raw_line: str) -> str:
    stripped = raw_line.strip()

    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = [a.arg for a in node.args.args]
        if args:
            return f"'{node.name}' ಎಂಬ ಹೊಸ ಫಂಕ್ಷನ್ ಅನ್ನು ({', '.join(args)}) ಪ್ಯಾರಾಮೀಟರ್‌ಗಳೊಂದಿಗೆ ವ್ಯಾಖ್ಯಾನಿಸುತ್ತದೆ."
        return f"'{node.name}' ಎಂಬ ಹೊಸ ಫಂಕ್ಷನ್ ಅನ್ನು ವ್ಯಾಖ್ಯಾನಿಸುತ್ತದೆ."

    if isinstance(node, ast.Return):
        val = _unparse_safe(node.value) if node.value else "None"
        return f"'{val}' ಮೌಲ್ಯವನ್ನು ಫಂಕ್ಷನ್‌ನಿಂದ ಹಿಂತಿರುಗಿಸುತ್ತದೆ."

    if isinstance(node, ast.If):
        cond = _unparse_safe(node.test)
        if stripped.startswith("elif "):
            return f"ಇಲ್ಲದಿದ್ದರೆ, '{cond}' ಷರತ್ತು ನಿಜವಾಗಿದ್ದರೆ ಈ ಭಾಗ ಚಲಿಸುತ್ತದೆ."
        return f"'{cond}' ಷರತ್ತು ನಿಜವಾಗಿದ್ದರೆ ಕೆಳಗಿನ ಕೋಡ್ ಚಲಿಸುತ್ತದೆ."

    if isinstance(node, ast.For):
        target = _unparse_safe(node.target)
        if isinstance(node.iter, ast.Call) and _unparse_safe(node.iter.func) == "range":
            r_args = [_unparse_safe(a) for a in node.iter.args]
            # range's end is NOT included: range(3) is 0, 1, 2
            def _last(end: str) -> str:
                return str(int(end) - 1) if re.fullmatch(r"-?\d+", end) else f"{end} - 1"
            if len(r_args) == 1:
                return f"ಲೂಪ್: '{target}' ಅನ್ನು 0 ದಿಂದ {_last(r_args[0])} ರವರೆಗೆ ({r_args[0]} ಬಾರಿ) ಪುನರಾವರ್ತಿಸುತ್ತದೆ."
            if len(r_args) == 2:
                return f"ಲೂಪ್: '{target}' ಅನ್ನು {r_args[0]} ದಿಂದ {_last(r_args[1])} ರವರೆಗೆ ಪುನರಾವರ್ತಿಸುತ್ತದೆ ({r_args[1]} ಸೇರುವುದಿಲ್ಲ)."
            if len(r_args) >= 3:
                return f"ಲೂಪ್: '{target}' ಅನ್ನು {r_args[0]} ದಿಂದ ಶುರುಮಾಡಿ ಪ್ರತಿ ಬಾರಿ {r_args[2]} ಬದಲಿಸುತ್ತಾ, {r_args[1]} ತಲುಪುವ ಮೊದಲು ನಿಲ್ಲುತ್ತದೆ."
        it = _unparse_safe(node.iter)
        return f"ಲೂಪ್: '{it}' ನಲ್ಲಿರುವ ಪ್ರತಿಯೊಂದು ಅಂಶಕ್ಕೆ '{target}' ಮೂಲಕ ಪುನರಾವರ್ತನೆ ನಡೆಸುತ್ತದೆ."

    if isinstance(node, ast.While):
        cond = _unparse_safe(node.test)
        return f"'{cond}' ಷರತ್ತು ನಿಜವಿರುವವರೆಗೆ ಲೂಪ್ ಪುನರಾವರ್ತನೆಯಾಗುತ್ತದೆ."

    if isinstance(node, ast.Assign):
        targets = ", ".join(_unparse_safe(t) for t in node.targets)
        if isinstance(node.value, ast.Call):
            inp_msg = _explain_input_call(node.value, targets)
            if inp_msg:
                return inp_msg
        if isinstance(node.value, ast.BinOp) and type(node.value.op) in _BINOP_KANNADA:
            left = _unparse_safe(node.value.left)
            right = _unparse_safe(node.value.right)
            op_kn = _BINOP_KANNADA[type(node.value.op)]
            return f"'{left}' ಮತ್ತು '{right}' ಗಳ {op_kn} ಅನ್ನು '{targets}' ವೇರಿಯಬಲ್‌ನಲ್ಲಿ ಸಂಗ್ರಹಿಸುತ್ತದೆ."
        val = _unparse_safe(node.value)
        return f"'{targets}' ವೇರಿಯಬಲ್‌ಗೆ {val} ಮೌಲ್ಯವನ್ನು ನಿಯೋಜಿಸುತ್ತದೆ."

    if isinstance(node, ast.AugAssign):
        target = _unparse_safe(node.target)
        val = _unparse_safe(node.value)
        op_kn = _AUGOP_KANNADA.get(type(node.op), "ಬದಲಾಯಿಸುತ್ತದೆ")
        return f"'{target}' ವೇರಿಯಬಲ್‌ನ ಮೌಲ್ಯವನ್ನು {val} ನಿಂದ {op_kn}."

    if isinstance(node, ast.Expr):
        if isinstance(node.value, ast.Call):
            fn = _unparse_safe(node.value.func)
            if fn == "print":
                args = ", ".join(_unparse_safe(a) for a in node.value.args)
                return f"{args} ಮೌಲ್ಯವನ್ನು ಪರದೆಯ ಮೇಲೆ ಮುದ್ರಿಸುತ್ತದೆ." if args else "ಖಾಲಿ ಸಾಲನ್ನು ಮುದ್ರಿಸುತ್ತದೆ."
            return f"'{_unparse_safe(node.value)}' ಫಂಕ್ಷನ್ ಅನ್ನು ಕರೆಯುತ್ತದೆ."
        return f"'{_unparse_safe(node.value)}' ಅಭಿವ್ಯಕ್ತಿಯನ್ನು ಮೌಲ್ಯಮಾಪನ ಮಾಡುತ್ತದೆ."

    if isinstance(node, ast.Import):
        names = ", ".join(alias.name for alias in node.names)
        return f"'{names}' ಮಾಡ್ಯೂಲ್ ಅನ್ನು ಆಮದು (import) ಮಾಡಿಕೊಳ್ಳುತ್ತದೆ."

    if isinstance(node, ast.ImportFrom):
        names = ", ".join(alias.name for alias in node.names)
        return f"'{node.module}' ಮಾಡ್ಯೂಲ್‌ನಿಂದ '{names}' ಅನ್ನು ಆಮದು ಮಾಡಿಕೊಳ್ಳುತ್ತದೆ."

    if isinstance(node, ast.Try):
        return "ದೋಷಗಳನ್ನು (exceptions) ಪರೀಕ್ಷಿಸಲು try ಬ್ಲಾಕ್ ಪ್ರಾರಂಭಿಸುತ್ತದೆ."

    if isinstance(node, ast.ExceptHandler):
        err_type = _unparse_safe(node.type) if node.type else "ಯಾವುದೇ ದೋಷ"
        return f"'{err_type}' ಸಂಭವಿಸಿದರೆ ಅದನ್ನು ನಿರ್ವಹಿಸುತ್ತದೆ."

    if isinstance(node, ast.Break):
        return "ಲೂಪ್ ಅನ್ನು ತಕ್ಷಣವೇ ನಿಲ್ಲಿಸಿ ಹೊರಬರುತ್ತದೆ (break)."

    if isinstance(node, ast.Continue):
        return "ಪ್ರಸ್ತುತ ಹಂತವನ್ನು ಬಿಟ್ಟು ಲೂಪ್‌ನ ಮುಂದಿನ ಹಂತಕ್ಕೆ ಹೋಗುತ್ತದೆ (continue)."

    if isinstance(node, ast.Pass):
        return "ಯಾವುದೇ ಕ್ರಿಯೆ ಇಲ್ಲದೆ ಮುಂದುವರಿಯುತ್ತದೆ (pass)."

    return f"ಪೈಥಾನ್ ಹೇಳಿಕೆ: {stripped}"


def _fallback_line_explain(raw_line: str) -> str:
    s = raw_line.strip()
    if s.startswith("#"):
        return f"ಟಿಪ್ಪಣಿ (Comment): {s.lstrip('#').strip()}"
    if re.match(r"^else\s*:$", s):
        return "ಮೇಲಿನ ಯಾವ ಷರತ್ತೂ ನಿಜವಾಗದಿದ್ದರೆ ಈ ಭಾಗ ಚಲಿಸುತ್ತದೆ (else)."
    if re.match(r"^elif\s+", s):
        return "ಹಿಂದಿನ ಷರತ್ತು ತಪ್ಪಾಗಿದ್ದು ಈ ಷರತ್ತು ನಿಜವಾಗಿದ್ದರೆ ಚಲಿಸುತ್ತದೆ (elif)."
    if re.match(r"^if\s+", s):
        return "ಷರತ್ತನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ (if)."
    if re.match(r"^for\s+", s):
        return "ಪುನರಾವರ್ತನೆ ಲೂಪ್ ಪ್ರಾರಂಭಿಸುತ್ತದೆ (for)."
    if re.match(r"^while\s+", s):
        return "ಷರತ್ತು ಆಧಾರಿತ ಲೂಪ್ ಪ್ರಾರಂಭಿಸುತ್ತದೆ (while)."
    if s.startswith("print("):
        return "ಪರದೆಯ ಮೇಲೆ ಫಲಿತಾಂಶವನ್ನು ಮುದ್ರಿಸುತ್ತದೆ."
    if "=" in s and not s.startswith(("if ", "elif ", "while ")):
        lhs = s.split("=", 1)[0].strip()
        return f"'{lhs}' ವೇರಿಯಬಲ್‌ಗೆ ಮೌಲ್ಯವನ್ನು ನಿಯೋಜಿಸುತ್ತದೆ."
    return "ಪೈಥಾನ್ ಕೋಡ್ ಸಾಲು."


def explain_code_line_by_line(code: str) -> dict[str, Any]:
    """Return side-by-side line-by-line Kannada explanations for Python code."""
    text = code or ""
    raw_lines = text.splitlines()
    if not text.strip():
        return {
            "lines": [],
            "has_syntax_error": False,
            "error_message": "ಕೋಡ್ ಖಾಲಿಯಾಗಿದೆ. ದಯವಿಟ್ಟು ಪೈಥಾನ್ ಕೋಡ್ ಬರೆಯಿರಿ.",
        }

    line_map: dict[int, ast.AST] = {}
    has_syntax_error = False
    syntax_err_line: int | None = None
    syntax_err_msg = ""

    try:
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, (ast.stmt, ast.ExceptHandler)) and hasattr(node, "lineno"):
                line_map.setdefault(node.lineno, node)
    except SyntaxError as exc:
        has_syntax_error = True
        syntax_err_line = exc.lineno
        syntax_err_msg = exc.msg or "invalid syntax"

    results: list[dict[str, Any]] = []
    for idx, raw_line in enumerate(raw_lines, start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue

        if has_syntax_error and syntax_err_line == idx:
            explanation = f"ಸಿಂಟ್ಯಾಕ್ಸ್ ದೋಷ (SyntaxError): {syntax_err_msg}. ಈ ಸಾಲನ್ನು ಪರಿಶೀಲಿಸಿ."
        elif stripped.startswith("#"):
            explanation = f"ಟಿಪ್ಪಣಿ (Comment): {stripped.lstrip('#').strip()}"
        elif re.match(r"^else\s*:$", stripped):
            explanation = "ಮೇಲಿನ ಯಾವ ಷರತ್ತೂ ನಿಜವಾಗದಿದ್ದರೆ ಈ ಭಾಗ ಚಲಿಸುತ್ತದೆ (else)."
        elif idx in line_map:
            explanation = _explain_stmt(line_map[idx], raw_line)
        else:
            explanation = _fallback_line_explain(raw_line)

        results.append(
            {
                "line_no": idx,
                "code": raw_line,
                "kannada_explanation": explanation,
                "is_error": bool(has_syntax_error and syntax_err_line == idx),
            }
        )

    return {
        "lines": results,
        "has_syntax_error": has_syntax_error,
        "error_message": f"ಸಾಲು {syntax_err_line} ರಲ್ಲಿ ಸಿಂಟ್ಯಾಕ್ಸ್ ದೋಷವಿದೆ." if has_syntax_error and syntax_err_line else "",
    }
