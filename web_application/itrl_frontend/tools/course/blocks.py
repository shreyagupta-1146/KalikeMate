"""Small helpers for writing the course content as Python data (see make_course.py)."""


def P(text):
    """A paragraph."""
    return {"type": "p", "text": text}


def H(text):
    """A sub-heading inside a page."""
    return {"type": "h", "text": text}


def EX(title, code, inputs=None, algo=None):
    """A worked example. It is RUN by the builder; the output shown is the real output.

    inputs: what the student types for input() calls (in order).
    algo:   [(kannada step, the code line(s) it must become)]. Each step is sent through
            KalikeMate's own translator + code generator; the build fails if the code differs.
    """
    return {"type": "example", "title": title, "code": code, "inputs": inputs or [], "algo": algo or []}


def NOTE(text):
    return {"type": "note", "kind": "note", "text": text}


def TIP(text):
    return {"type": "note", "kind": "tip", "text": text}


def WARN(text):
    return {"type": "note", "kind": "warning", "text": text}


def LIST(*items):
    return {"type": "list", "items": list(items)}


def TABLE(head, *rows):
    return {"type": "table", "head": head, "rows": [list(r) for r in rows]}


def EXR(question, code, answers, inputs=None):
    """A W3Schools-style fill-in exercise: `code` contains ____ ; any of `answers` is accepted.
    The builder runs the code with answers[0] filled in, so the exercise is known to work."""
    return {"type": "exercise", "question": question, "code": code, "answers": answers, "inputs": inputs or []}


def MIST(title, code, fix, fixed_code):
    """A common mistake: the wrong code is RUN to get the real error, the fixed code must run."""
    return {"type": "mistake", "title": title, "code": code, "fix": fix, "fixedCode": fixed_code}


def PAGE(pid, title, english, *blocks):
    return {"id": pid, "title": title, "english": english, "blocks": list(blocks)}
