"""Extraction pilot: run one tool on the pilot files and save its text output.

Each tool runs in its own throwaway environment, e.g.:

    uv run --no-project --python 3.12 --with 'markitdown[all]' python run.py markitdown

Outputs go to outputs/<tool>/<stem>.md (git-ignored), plus outputs/<tool>/_timings.tsv.
"""

import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[2] / "data" / "raw"

FILES = [
    "employment/dataloen_lonseddel_manedslonnede_guide.pdf",  # image-heavy annotated payslip
    "receipts_invoices/private_faktura_vvs.pdf",  # scanned, no text layer (private)
    "utilities/bolius_hofor_vandregning_eksempel_1.jpg",  # low-res image
    "insurance/lb_indboforsikring_ipid.pdf",  # two-column layout
    "utilities/aura_elregning_maanedsregning_forklaring.pdf",  # annotated bill with callouts
    "tax_public/skat_brev_restskat_2022_paamindelse.html",  # letter inside site navigation
    "employment/medst_afskedigelsesbrev_skabelon.doc",  # legacy Word 97
    "bank_mortgage/kfst_standardforside_fastforrentet_boliglaan_prototype.pdf",  # control
]


def markitdown_converter():
    from markitdown import MarkItDown

    md = MarkItDown()
    return lambda path: md.convert(str(path)).text_content


def docling_converter():
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import EasyOcrOptions, PdfPipelineOptions
    from docling.document_converter import (
        DocumentConverter,
        ImageFormatOption,
        PdfFormatOption,
    )

    opts = PdfPipelineOptions(do_ocr=True, ocr_options=EasyOcrOptions(lang=["da", "en"]))
    conv = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=opts),
            InputFormat.IMAGE: ImageFormatOption(pipeline_options=opts),
        }
    )
    return lambda path: conv.convert(str(path)).document.export_to_markdown()


def marker_converter():
    def convert(path):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run(
                ["marker_single", str(path), "--output_dir", out, "--output_format", "markdown"],
                check=True,
                capture_output=True,
                text=True,
            )
            mds = list(Path(out).rglob("*.md"))
            if not mds:
                raise RuntimeError("marker produced no markdown")
            return mds[0].read_text()

    return convert


def mineru_converter():
    # MinerU 4.x runs a local server. Requires (once):
    #   mineru server start
    #   mineru telemetry disable
    #   mineru-kit models download --tier standard
    #   mineru config set parse_server.local.mode managed
    # Never pass --remote: that uploads the document to mineru.net.
    # The standard tier (models) only handles PDFs and images; other formats use flash.
    def convert(path):
        suffix = path.suffix.lower()
        tier = "standard" if suffix in {".pdf", ".jpg", ".jpeg", ".png"} else "flash"
        with tempfile.TemporaryDirectory() as out:
            dst = Path(out) / "out.md"
            subprocess.run(
                ["mineru", "parse", str(path), "--tier", tier, "--wait", "900", "--force",
                 "-o", str(dst)]
                + (["--pages", "all"] if suffix == ".pdf" else []),
                check=True,
                capture_output=True,
                text=True,
            )
            if not dst.exists():
                raise RuntimeError("mineru produced no markdown")
            return dst.read_text()

    return convert


TOOLS = {
    "markitdown": markitdown_converter,
    "docling": docling_converter,
    "marker": marker_converter,
    "mineru": mineru_converter,
}


def main(tool: str) -> None:
    out_dir = HERE / "outputs" / tool
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    convert = TOOLS[tool]()
    print(f"{tool}: setup {time.perf_counter() - t0:.1f}s")
    timings = ["file\tstatus\tseconds\tchars"]
    for rel in FILES:
        src = RAW / rel
        dst = out_dir / (Path(rel).stem + ".md")
        t = time.perf_counter()
        try:
            text = convert(src)
            status = "ok"
        except Exception as e:  # record failures; they are results too
            text = f"ERROR: {type(e).__name__}: {e}\n\n{traceback.format_exc()}"
            if isinstance(e, subprocess.CalledProcessError):
                text += f"\nSTDERR:\n{e.stderr[-3000:]}"
            status = "error"
        secs = time.perf_counter() - t
        dst.write_text(text)
        timings.append(f"{rel}\t{status}\t{secs:.1f}\t{len(text) if status == 'ok' else 0}")
        print(f"  {status:5} {secs:6.1f}s  {rel}")
    (out_dir / "_timings.tsv").write_text("\n".join(timings) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TOOLS:
        sys.exit(f"usage: run.py {{{'|'.join(TOOLS)}}}")
    main(sys.argv[1])
