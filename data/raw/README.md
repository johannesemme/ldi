# Raw documents

Publicly available Danish documents representative of what an ordinary household encounters. Collected 2026-12-08. Files are unmodified as downloaded.

Each category folder has a `SOURCES.md` listing every file's publisher, source URL, access date, licence/terms and whether it is **populated** (filled in with fictitious or example data) or a **template**. Each also has a "Hard to find" section.

The documents themselves are git-ignored (see `.gitignore`): almost none carry an explicit licence permitting redistribution, and the repository is intended to become public. Only `SOURCES.md` and README files are committed, so the collection can be re-downloaded from the listed URLs.

## Private documents

The corpus also contains the project owner's own household documents, used to fill gaps the public sources couldn't. They contain personal data, so they are never committed or published and are not listed in `SOURCES.md` or `manifest.csv`. Their filenames start with `private_` (git-ignored by pattern) and they are recorded in a local, git-ignored `private_manifest.csv`.

Results on private documents can't be reproduced by others; report them separately from the public subset.

## Selection criteria

A document is kept if:

1. An ordinary household would receive, fill in or keep it, and
2. It is at most 10 pages.

Removed: guides and how-to material, analysis reports, laws and rulings, documents aimed at professionals or businesses, B2B/B2G XML invoices, price lists, outdated material, duplicates, and anything over 10 pages. Blank templates are kept when they are the actual form a household fills in or receives (employment contract, claim form, tax form).

## Contents (frozen 2026-12-08)

72 public documents (listed in `manifest.csv`) plus 24 private documents (not listed). Formats: 76 PDF, 11 HTML, 6 JPG, 1 PNG, 1 DOCX, 1 DOC.

| Folder | Public | Contents of the public subset |
|---|---:|---|
| `bank_mortgage/` | 6 | KFST sample mortgage offer front pages (fixed and adjustable rate), consumer-loan information form with a worked example, Danske Bank fee information document, Totalkredit price sheet, ATP Livslang Pension annual letter (template) |
| `employment/` | 10 | Five annotated payslips (Det Faglige Hus, Visma Dataløn ×2, Lønmodtagernes Garantifond, Lægeforeningen), blank contracts (3F, Djøf, HORESTA), dismissal letter template, holiday-pay application form |
| `health/` | 10 | Four bowel cancer screening letters, Rigshospitalet appointment letter (fictitious patient), child vaccination reminder, HPV screening invitation, covid-19/influenza vaccination invitation, pharmacy receipt example, COVID-19 vaccine package leaflet |
| `insurance/` | 8 | Six insurance product information documents (IPIDs: contents ×3, car, travel, health), two blank claim forms |
| `other/` | 5 | Three vehicle inspection reports, FDM used-car sale form, YouSee mobile subscription terms |
| `property/` | 3 | BBR-meddelelse, ownership-change insurance offer, buyer's budget |
| `receipts_invoices/` | 0 | Public samples not found; covered by private documents only |
| `tax_public/` | 17 | Eleven SKAT letter templates (HTML), two versions of a SKAT wage-garnishment notice, blank SKAT information form, Udbetaling Danmark boligstøtte insert and folkepension letter overview, photo of a fictitious årsopgørelse |
| `utilities/` | 13 | Annotated electricity (AURA), district heating and waste (Albertslund), heating and water statement (Techem), six image crops of one HOFOR water bill |

## Gaps

Mostly because the real documents only exist behind MitID, netbank or e-Boks/Digital Post:

- **Bank and pension:** bank statements, credit card statements, payment notices, mortgage payment notices, annual statements to SKAT, populated pension statements
- **Tax:** populated årsopgørelse and forskudsopgørelse (only a blurry photo), real Udbetaling Danmark decisions, Gældsstyrelsen letters
- **Health:** lab results, discharge summaries, referrals, medication lists, Danish mammography letters, dentist invoices
- **Insurance:** populated policies (one private), renewal notices, completed claim forms
- **Property (public):** condition reports, electrical reports and energy labels exceed 10 pages; filled-in skøde
- **Receipts and invoices (public):** none found
- **Utilities and telecom:** household mobile, internet/TV and gas bills; bills from large electricity suppliers
- **Other:** rental contracts (the official A10 form exceeds 10 pages), parking fines, registration certificates
- **Templates:** many public documents are templates or annotated samples rather than filled-in documents. Fine for summarisation, weaker for information extraction.
