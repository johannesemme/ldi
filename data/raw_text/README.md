# Extracted text

Text extracted from the documents in `data/raw/`. The files contain Markdown (headings, tables) but use the `.txt` extension.

## Convention: 1:1 with `data/raw/`

Every raw document has exactly one text file at the same relative path, with the same filename stem and a `.txt` extension:

```
data/raw/property/coopbank_salgsopstilling_budget_eksempel.pdf
data/raw_text/property/coopbank_salgsopstilling_budget_eksempel.txt
```

- Folder structure mirrors `data/raw/` exactly.
- No text file without a raw document, and no raw document without a text file once extraction has run. `SOURCES.md`, `README.md` and the manifests are not documents and have no counterpart.
- Text files are derived data and can be regenerated. Don't edit them by hand.

## Method

Decided in ADR 0002, based on the pilot in `src/experiments/extraction_pilot/`. Each document is routed by file extension:

| Formats | Tool |
|---|---|
| PDF, JPG, PNG | Marker 2.2.1, defaults plus `--keep_headers_footers` |
| HTML, DOC, DOCX | MinerU 4.4.0, flash tier (local only) |
| One PDF that crashes Marker | MinerU 4.4.0, standard tier |

Run with `src/extract_text.py` (see its docstring). Each run appends to `extraction_log.tsv` in this folder: date, tool, file, status, seconds, characters.

Like the raw documents, the extracted text is git-ignored, because it reproduces content that may not be licensed for redistribution.
