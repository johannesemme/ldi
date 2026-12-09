"""Render the originals the model APIs can't read directly (HTML, DOC, DOCX) to PDF.

Astra and Claude get the original documents (PDF and images natively). For the 13
web pages and Word files, they get this PDF rendering instead: the document as
a browser or word processor shows it, with no text extraction.

    HTML      -> headless Chrome "print to PDF"
    DOC/DOCX  -> macOS textutil to HTML, then headless Chrome

Output: data/raw_pdf/<category>/<stem>.pdf (git-ignored, derived from the documents).

    uv run python src/render_pdf.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "raw_pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
RENDER = {".html", ".htm", ".doc", ".docx"}


def chrome_pdf(html: Path, dst: Path) -> None:
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={dst}", html.resolve().as_uri()],
        check=True, capture_output=True, text=True,
    )


def main() -> None:
    force = "--force" in sys.argv
    srcs = [p for p in sorted(RAW.rglob("*")) if p.is_file() and p.suffix.lower() in RENDER]
    for src in srcs:
        rel = src.relative_to(RAW)
        dst = (OUT / rel).with_suffix(".pdf")
        if dst.exists() and not force:
            print(f"skip  {rel}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() in {".doc", ".docx"}:
            with tempfile.TemporaryDirectory() as tmp:
                html = Path(tmp) / "doc.html"
                subprocess.run(["textutil", "-convert", "html", "-output", str(html), str(src)],
                               check=True, capture_output=True)
                chrome_pdf(html, dst)
        else:
            chrome_pdf(src, dst)
        print(f"ok    {rel} -> {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
