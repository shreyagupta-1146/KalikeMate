r"""Rebuild public/tutorials_pdf/*.pdf from the tutorial, so the PDF notes match the lessons.

Needs the dev server running (npm run dev, port 5173) and Microsoft Edge.
It prints http://localhost:5173/print/<chapter> for every chapter that has a "pdf" name.
The old hand-made PDFs are kept in old_pdfs/ for reference.
    python tools/make_pdfs.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
BASE = "http://localhost:5173"

course = json.loads((ROOT / "src" / "data" / "course.json").read_text(encoding="utf-8"))
out_dir = ROOT / "public" / "tutorials_pdf"
bad = 0
profile = tempfile.mkdtemp(prefix="kalikemate-edge-")  # a separate profile, so an open Edge window does not swallow the job
for ch in course["chapters"]:
    if not ch.get("pdf"):
        continue
    out = out_dir / ch["pdf"]
    out.unlink(missing_ok=True)
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=15000", f"--user-data-dir={profile}",
                    f"--print-to-pdf={out}", f"{BASE}/print/{ch['id']}"], check=False, capture_output=True, timeout=180)
    size = out.stat().st_size if out.exists() else 0
    print(f"{ch['pdf']:<22} {size // 1024:>5} KB")
    bad += size < 20_000
sys.exit(1 if bad else 0)
