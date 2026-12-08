# Raw documents

Publicly available Danish documents representative of what an ordinary household encounters. Collected 2026-12-08. Files are unmodified as downloaded.

Each category folder has a `SOURCES.md` listing every file's publisher, source URL, access date, licence/terms and whether it is **populated** (filled in with fictitious or example data) or a **template**. Each also has a "Hard to find" section.

The documents themselves are git-ignored (see `.gitignore`): almost none carry an explicit licence permitting redistribution, and the repository is intended to become public. Only `SOURCES.md` and README files are committed, so the collection can be re-downloaded from the listed URLs.

## Selection criteria

A document is kept if:

1. An ordinary household would receive, fill in or keep it, and
2. It is at most 10 pages.

Removed: guides and how-to material, analysis reports, laws and rulings, documents aimed at professionals or businesses, B2B/B2G XML invoices, price lists, outdated material, duplicates, and anything over 10 pages. Blank templates are kept when they are the actual form a household fills in or receives (employment contract, claim form, tax form).

## Contents (55 files after review on 2026-12-08)

| Folder | Files | Contents |
|---|---:|---|
| `bank_mortgage/` | 5 | KFST sample mortgage offer front pages (fixed and adjustable rate), consumer-loan information form with a worked example, Danske Bank fee information document, Totalkredit price sheet |
| `employment/` | 10 | Five annotated payslips (Det Faglige Hus, Visma Dataløn ×2, Lønmodtagernes Garantifond, Lægeforeningen), blank contracts (3F, Djøf, HORESTA), dismissal letter template, holiday-pay application form |
| `health/` | 4 | Three bowel cancer screening letters (invitation, negative result, new sample), COVID-19 vaccine package leaflet |
| `insurance/` | 8 | Six insurance product information documents (IPIDs: contents ×3, car, travel, health), two blank claim forms |
| `other/` | 5 | Three vehicle inspection reports, FDM used-car sale form, YouSee mobile subscription terms |
| `property/` | 3 | BBR-meddelelse, ownership-change insurance offer, buyer's budget |
| `receipts_invoices/` | 0 | Empty: nothing relevant was found |
| `tax_public/` | 7 | Five SKAT letter templates (HTML), blank SKAT information form, Udbetaling Danmark boligstøtte insert |
| `utilities/` | 13 | Annotated electricity (AURA), district heating and waste (Albertslund), heating and water statement (Techem), six image crops of one HOFOR water bill |

## Gaps

Mostly because the real documents only exist behind MitID, netbank or e-Boks/Digital Post:

- **Receipts and invoices:** nothing usable at all
- **Property:** condition reports, electrical reports and energy labels all exceed 10 pages. Filled-in skøde, foreløbig vurdering and property tax bills weren't found.
- **Bank:** bank statements, payment notices, loan overviews, annual statements to SKAT
- **Pension statements:** none public
- **Tax:** populated årsopgørelse and forskudsopgørelse, real restskat and Udbetaling Danmark letters
- **Health:** lab results, discharge summaries, referrals, appointment letters, vaccination records, dentist invoices
- **Insurance:** populated policies, renewal notices, completed claim forms
- **Utilities and telecom:** household mobile, internet/TV and gas bills; bills from large electricity suppliers
- **Other:** rental contracts (the official A10 form exceeds 10 pages; populated ones online belong to real people), parking fines, registration certificates
