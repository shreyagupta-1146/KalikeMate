"""Try Kannada steps against the app pipeline:  python tools/try_steps.py "<context code>" "step1" "step2" ..."""
import sys
sys.path.insert(0, "tools")
import make_course as mc
ctx = sys.argv[1].replace("\\n", "\n")
for kn in sys.argv[2:]:
    code, en = mc.kannada_to_code(kn, ctx)
    print(f"{kn}\n   -> {en!r}\n   -> {code!r}")
