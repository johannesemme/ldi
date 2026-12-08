# Extraction pilot

Compare four text-extraction tools on a small set of hard documents before choosing one for the whole corpus. The result feeds ADR 0002.

## Tools

| Tool | Configuration |
|---|---|
| MarkItDown | `markitdown[all]`, defaults (no LLM/OCR plugin) |
| Docling | PDF/image pipeline with OCR on, EasyOCR with languages `da`, `en` |
| Marker | `marker_single`, defaults, Markdown output |
| MinerU | `mineru` CLI, defaults |

Each tool runs in its own throwaway `uv` environment, one at a time (16 GB RAM). Exact versions are recorded in the results.

## Files

Each file targets one known weakness. Paths are relative to `data/raw/`.

| # | File | Tests |
|---|---|---|
| 1 | `employment/dataloen_lonseddel_manedslonnede_guide.pdf` | Payslip that is mostly an image with numbered callouts (OCR) |
| 2 | `receipts_invoices/private_faktura_vvs.pdf` | Scanned invoice, no text layer (OCR). Private: results stay local |
| 3 | `utilities/bolius_hofor_vandregning_eksempel_1.jpg` | Low-resolution image of a bill (OCR) |
| 4 | `insurance/lb_indboforsikring_ipid.pdf` | Two-column insurance product sheet (reading order) |
| 5 | `utilities/aura_elregning_maanedsregning_forklaring.pdf` | Annotated bill with callouts (reading order) |
| 6 | `tax_public/skat_brev_restskat_2022_paamindelse.html` | Letter inside skat.dk site navigation (boilerplate) |
| 7 | `employment/medst_afskedigelsesbrev_skabelon.doc` | Legacy Word 97 (format support) |
| C | `bank_mortgage/kfst_standardforside_fastforrentet_boliglaan_prototype.pdf` | Control: born-digital PDF with tables |

## Running

```sh
cd src/experiments/extraction_pilot
uv run --no-project --python 3.12 --with 'markitdown[all]' python run.py markitdown
uv run --no-project --python 3.12 --with docling --with easyocr python run.py docling
uv run --no-project --python 3.12 --with 'marker-pdf[full]' python run.py marker
uv run --no-project --python 3.12 --with 'mineru[all]' python run.py mineru
```

Outputs are written to `outputs/<tool>/` (git-ignored, because they reproduce document content).

## How outputs are judged

By reading them, per file:

- **Completeness:** is all the document's text there?
- **Danish characters:** æ, ø, å correct?
- **Numbers:** amounts, dates and account numbers correct?
- **Structure:** tables kept, reading order sensible, no site boilerplate?
- **Failure:** error or empty output.

Plus time per file and peak memory.

## Results (2026-12-08)

Versions: MarkItDown 0.1.5, Docling 2.157.0 (EasyOCR 1.7.2), Marker 2.2.1 (Surya 0.24.1), MinerU 4.4.0 (standard tier for PDF/images, flash tier for HTML/DOC). Python 3.12, Mac mini M4, 16 GB.

✓ good · ~ usable with errors · ✗ failed or unusable

| # | File | MarkItDown | Docling | Marker | MinerU |
|---|---|---|---|---|---|
| 1 | Payslip image with callouts | ✗ only callout numbers | ✓ table, minor OCR slips | ✓ table + header | ✓ table + header, one row label lost |
| 2 | Scanned invoice (private) | ✗ empty | ~ readable; names, address and table garbled | ✓ best; Å read as A | ✗ can't open the (slightly malformed) PDF |
| 3 | Low-res JPG bill | ✗ empty | ✗ mostly garbage | ✓ near-perfect | ~ good content, but ø errors ("Kebenhavn", "∅vrige") |
| 4 | Two-column IPID | ✓ | ✓ | ✓ | ✓ |
| 5 | Annotated electricity bill | ~ explanations only, bill content missing | ✓ | ✓ | ✓ |
| 6 | SKAT HTML letter | ✗ full site navigation | ~ some navigation left | ✗ full site navigation | ✓ letter only, no navigation |
| 7 | Word 97 `.doc` | ✗ unsupported | ✗ needs LibreOffice | ✗ unsupported | ✓ |
| C | Born-digital PDF with tables | ~ table flattened | ✓ | ✓ | ✓ best table, page markers |
| | **Total time (8 files)** | 1 s | 104 s | 153 s | 71 s |
| | **Peak memory** | 0.2 GB | 2.0 GB | 1.5 GB | not measured (separate server process) |

### Observations

- **OCR quality decides it.** On the three OCR-heavy files (1–3), Marker was the only tool that was good on all three. Docling's OCR (EasyOCR) failed on the low-resolution image and garbled the scan; MinerU misreads ø and could not open the scanned invoice.
- **MinerU is strongest on everything except OCR:** cleanest HTML, the only tool that reads `.doc`, best tables. But its 4.x design (local server, document library, telemetry, a `--remote` option that uploads to mineru.net) needs care with private documents. Telemetry was disabled before parsing, parsing was local only, and the library was cleared after the run.
- **MarkItDown** confirms the research: fine for born-digital text, useless for scans and images.
- **HTML and `.doc` are a small problem:** 11 HTML files and 1 `.doc` in the corpus. They can be pre-processed (strip navigation from the HTML; convert `.doc` → `.docx` with macOS `textutil`) and then handled by any tool.

### Caveats

8 files, judged by reading by one reviewer, mostly light checks (the IPID and bill outputs were only spot-checked). Docling was tested with EasyOCR only; another OCR engine (Apple Vision via ocrmac, or Tesseract with Danish) might change its OCR results.

## Conclusion

No single tool won. Marker was clearly best at OCR; MinerU was best at HTML, Word and tables, but weak at Danish OCR.

**Decision:** route documents by file extension (recorded in ADR 0002):

| Formats | Tool | Documents |
|---|---|---:|
| PDF, JPG, PNG | Marker 2.2.1 (defaults) | 83 |
| HTML, DOC, DOCX | MinerU 4.4.0, flash tier (native parsing, no OCR) | 13 |

Each tool only gets the formats it handled best, and MinerU's weaknesses (Danish OCR, a malformed PDF) never come into play.
