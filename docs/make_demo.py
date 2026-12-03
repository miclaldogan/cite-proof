"""Builds the README demo from invented text (no copyrighted pages). uv run --with pymupdf docs/make_demo.py"""
import json, pathlib, subprocess, sys, tempfile, pymupdf
root = pathlib.Path(__file__).resolve().parent.parent; d = pathlib.Path(tempfile.mkdtemp())
def pdf(n, t):
    x = pymupdf.open(); p = x.new_page(width=440, height=330); assert p.insert_textbox((34, 40, 410, 310), t, fontsize=11, lineheight=1.5) > 0; x.save(d / n)
pdf("paper.pdf", "2. Related work\n\nCalibration has been studied for low-cost arms. Doe (2021) showed that calibration reduces joint error by 12% in real-world use. The study covered 42 robots (Doe, 2021).\n\nOur work looks at drift over several months, which earlier studies left open.")
pdf("doe2021.pdf", "Abstract (invented demo source)\n\nWe measured 42 low-cost robot arms. Careful calibration reduced the mean joint error by 12% under laboratory conditions. Field trials were not performed, so the effect in everyday use is unknown.")
(d / "audit.json").write_text(json.dumps({"manuscript": "paper.pdf", "sources": {"Doe2021": {"file": "doe2021.pdf"}}, "units": [
 {"id": "C01", "start": "Doe (2021) showed", "end": "real-world use", "verdict": "PARTIAL", "note": "12% is right, but the source measured in the laboratory and says field trials were not performed. 'Real-world use' goes beyond it.",
  "evidence": [{"source": "Doe2021", "page": 1, "start": "Careful calibration reduced", "end": "laboratory conditions"}, {"source": "Doe2021", "page": 1, "start": "Field trials were not performed", "end": "is unknown"}]},
 {"id": "C02", "start": "The study covered", "end": "42 robots", "verdict": "SUPPORTED", "note": "Sample size matches.", "evidence": [{"source": "Doe2021", "page": 1, "start": "We measured 42 low-cost", "end": "robot arms"}]}]}))
subprocess.run([sys.executable, root / "scripts/citeproof.py", "report", d / "audit.json", "--out", d / "r.pdf"], check=True)
r = pymupdf.open(d / "r.pdf"); out = pymupdf.open(); W = sum(p.rect.width for p in r) + 20; H = max(p.rect.height for p in r)
pg = out.new_page(width=W, height=H); x = 0
for p in r: pg.show_pdf_page(pymupdf.Rect(x, 0, x + p.rect.width, p.rect.height), r, p.number); x += p.rect.width + 20
pg.get_pixmap(dpi=130).save(root / "docs/demo.png")
