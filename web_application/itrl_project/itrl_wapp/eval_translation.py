"""Translation quality, measured the way the project's MT is judged elsewhere:
chrF (character n-gram F-score, beta=2) against the hand-written English of each sentence,
plus how often a number is lost, plus the end result (is the generated code right?).

Variants (an ablation: each adds one protection step):
  google_plain        Google on the raw Kannada (what the original app did)
  google_protected    + variable names and quoted text masked as placeholders
  google_protected_names + Kannada nouns used as variable names forced to one English name
  offline             the offline glossary translator (no internet)

Reference caveat: the reference is ONE hand-written English sentence per item, and it was
written before the Kannada (the Kannada is a translation of it), so chrF here measures
closeness to that wording, not absolute quality.

Run from web_application/itrl_project:  python itrl_wapp/eval_translation.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from itrl_wapp import codegen, translation  # noqa: E402
from itrl_wapp.eval_codegen import normalize  # noqa: E402

DATA = Path(__file__).resolve().parents[3] / "dataset"


def chrf(hyps: list[str], refs: list[str], max_n: int = 6, beta: float = 2.0) -> float:
    """Corpus-level chrF (Popovic 2015), whitespace ignored, case-folded (code names are lower-case)."""
    def grams(s: str, n: int) -> Counter:
        s = "".join(s.lower().split())
        return Counter(s[i:i + n] for i in range(len(s) - n + 1))
    match, ht, rt = [0] * max_n, [0] * max_n, [0] * max_n
    for h, r in zip(hyps, refs):
        for n in range(1, max_n + 1):
            hg, rg = grams(h, n), grams(r, n)
            match[n - 1] += sum((hg & rg).values())
            ht[n - 1] += sum(hg.values())
            rt[n - 1] += sum(rg.values())
    p = sum(m / t if t else 0 for m, t in zip(match, ht)) / max_n
    r = sum(m / t if t else 0 for m, t in zip(match, rt)) / max_n
    return 0.0 if p + r == 0 else 100 * (1 + beta ** 2) * p * r / (beta ** 2 * p + r)


def translate(variant: str, kn: str, ctx_vars: set[str]) -> str:
    if variant == "google_plain":
        key = "kn>en-plain:" + kn
        cache = translation._load_cache()
        if key not in cache:
            out = translation._google(kn, "kn", "en")
            if not out:
                return ""
            cache[key] = out
            translation._save_cache()
        return cache[key]
    if variant == "offline":
        # straight to the offline translator: the cache would otherwise answer with Google's earlier output
        prot, mapping = translation.protect_variables(kn, ctx_vars)
        return translation.restore_variables(translation._offline(prot), mapping)
    force = variant == "google_protected_names"
    return translation.kannada_to_english(kn, context_vars=ctx_vars, force_names=force)[0]


def main() -> None:
    variants = ["google_plain", "google_protected", "google_protected_names", "offline"]
    report = {}
    for name in ("codegen_dev.json", "codegen_blind.json"):
        items = json.loads((DATA / name).read_text(encoding="utf-8"))
        report[name] = {}
        for v in variants:
            hyps, refs, ok, lost = [], [], 0, 0
            for it in items:
                ctx = it.get("context", "")
                en = translate(v, it["kn"], codegen._context_vars(ctx))
                hyps.append(en)
                refs.append(it["text"])
                lost += bool(translation.missing_numbers(it["kn"], en))
                en2 = translation.kannada_hints(it["kn"], en)
                code = codegen.generate_code(en2, ctx, use_model=False)["code"]
                ok += normalize(code) == normalize(it.get("code_kn", it["code"]))
            n = len(items)
            row = {"chrF": round(chrf(hyps, refs), 1), "code_exact": f"{ok}/{n} = {ok / n:.1%}",
                   "sentences_losing_a_number": lost}
            report[name][v] = row
            print(f"{name:20s} {v:24s} chrF {row['chrF']:5.1f}  code {row['code_exact']:>14s}  lost numbers {lost}")
    out = Path(__file__).resolve().parents[1] / "eval_results" / "translation_quality.json"
    out.write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
