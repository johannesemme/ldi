"""Extract text from data/raw/ into data/raw_text/ (1:1, same path and stem, .txt).

Routing (ADR 0002): Marker for PDF/JPG/PNG, MinerU flash tier for HTML/DOC/DOCX.
Each tool runs in its own environment, one pass at a time:

    uv run --no-project --python 3.12 --with 'marker-pdf[full]==2.2.1' python src/extract_text.py marker
    uv run --no-project --python 3.12 --with 'mineru[all]==4.4.0' python src/extract_text.py mineru

MinerU needs its local server, with telemetry off and local parsing only:

    mineru server start
    mineru telemetry disable
    mineru config set parse_server.local.mode managed

Never pass --remote to MinerU: that uploads the document to mineru.net.
After the MinerU pass, clear its document library (mineru forget data/raw --no-dry-run).

Existing outputs are skipped unless --force is given. A log is written to
data/raw_text/extraction_log.tsv.
"""

import argparse
import subprocess
import tempfile
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "raw_text"
LOG = OUT / "extraction_log.tsv"

ROUTES = {
    "marker": {".pdf", ".jpg", ".jpeg", ".png"},
    "mineru": {".html", ".htm", ".doc", ".docx"},
}
SKIP = {"SOURCES.md", "README.md", "manifest.csv", "private_manifest.csv"}

# Per-file exceptions to the routing (see ADR 0002). Marker 2.2.1 crashes on this file
# (TypeError in its section-header processor, also with --force_ocr), so MinerU's
# standard tier extracts it instead.
OVERRIDES = {
    "employment/borgerdk_vejledning_lonseddel.pdf": "mineru",
}


def run_marker(src: Path) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            # --keep_headers_footers: by default Marker drops text it classifies as running
            # headers/footers, which in the spot-check included key amounts (property
            # valuation), ticket numbers and invoice bank details. See ADR 0002.
            ["marker_single", str(src), "--output_dir", tmp, "--output_format", "markdown",
             "--keep_headers_footers"],
            check=True, capture_output=True, text=True,
        )
        mds = list(Path(tmp).rglob("*.md"))
        if not mds:
            raise RuntimeError("marker produced no markdown")
        return mds[0].read_text()


def run_mineru(src: Path) -> str:
    # Flash tier (native parsing) for HTML/Word; standard tier for PDFs routed here by OVERRIDES.
    is_pdf = src.suffix.lower() == ".pdf"
    tier_args = ["--tier", "standard", "--pages", "all"] if is_pdf else ["--tier", "flash"]
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "out.md"
        subprocess.run(
            ["mineru", "parse", str(src), *tier_args, "--wait", "900", "--force",
             "-o", str(dst)],
            check=True, capture_output=True, text=True,
        )
        if not dst.exists():
            raise RuntimeError("mineru produced no markdown")
        return dst.read_text()


RUNNERS = {"marker": run_marker, "mineru": run_mineru}


def route(src: Path) -> str | None:
    rel = src.relative_to(RAW).as_posix()
    if rel in OVERRIDES:
        return OVERRIDES[rel]
    return next((tool for tool, exts in ROUTES.items() if src.suffix.lower() in exts), None)


def documents(tool: str):
    for src in sorted(RAW.rglob("*")):
        if src.is_file() and src.name not in SKIP and route(src) == tool:
            yield src


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tool", choices=RUNNERS)
    ap.add_argument("--force", action="store_true", help="re-extract existing outputs")
    args = ap.parse_args()

    if not LOG.exists():
        LOG.write_text("date\ttool\tfile\tstatus\tseconds\tchars\n")
    docs = list(documents(args.tool))
    print(f"{args.tool}: {len(docs)} documents")
    for i, src in enumerate(docs, 1):
        rel = src.relative_to(RAW)
        dst = (OUT / rel).with_suffix(".txt")
        if dst.exists() and not args.force:
            print(f"[{i}/{len(docs)}] skip  {rel}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        t = time.perf_counter()
        try:
            text = RUNNERS[args.tool](src)
            dst.write_text(text)
            status, chars = "ok", len(text)
        except Exception as e:
            err = getattr(e, "stderr", "") or str(e)
            status, chars = f"error: {err.strip().splitlines()[-1][:200] if err.strip() else type(e).__name__}", 0
        secs = time.perf_counter() - t
        with LOG.open("a") as fh:
            fh.write(f"{date.today()}\t{args.tool}\t{rel}\t{status}\t{secs:.1f}\t{chars}\n")
        print(f"[{i}/{len(docs)}] {status[:60]:5} {secs:6.1f}s  {rel}")


if __name__ == "__main__":
    main()
