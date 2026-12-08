# Extracted text

Plain text extracted from the documents in `data/raw/`.

## Convention: 1:1 with `data/raw/`

Every raw document has exactly one text file at the same relative path, with the same filename stem and a `.txt` extension:

```
data/raw/property/sikkerhedsstyrelsen_tilstandsrapport_eksempel.pdf
data/raw_text/property/sikkerhedsstyrelsen_tilstandsrapport_eksempel.txt
```

- Folder structure mirrors `data/raw/` exactly.
- No text file without a raw document, and no raw document without a text file once extraction has run. `SOURCES.md` and `README.md` files are not documents and have no counterpart.
- Text files are derived data and can be regenerated. Don't edit them by hand.

The extraction method has not been decided yet.

Like the raw documents, the extracted text is git-ignored, because it reproduces content that may not be licensed for redistribution.
