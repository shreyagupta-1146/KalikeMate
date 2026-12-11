r"""Try candidate Kannada steps for whole examples:  python tools/try_algo.py <file.py with CANDIDATES = {exId: [(kn, code), ...]}>
Prints, per step, what the app's pipeline makes of it (context = the expected lines before it)."""
import runpy
import sys
sys.path.insert(0, "tools")
import make_course as mc

cands = runpy.run_path(sys.argv[1])["CANDIDATES"]
for ex, steps in cands.items():
    ctx, bad = "", []
    for kn, code in steps:
        got, en = mc.kannada_to_code(kn, ctx)
        if not mc.same_code(got, code):
            bad.append(f"   ✗ {kn}\n       en: {en}\n       got {got!r}  want {code!r}")
        ctx = (ctx + "\n" + code).strip()
    print(("OK  " if not bad else "BAD ") + ex)
    for b in bad:
        print(b)
