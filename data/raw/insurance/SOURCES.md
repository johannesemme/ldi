# Insurance – sources

All files downloaded unmodified via `curl` on 2026-12-08 from publicly accessible URLs (no login).

| File | Document type | Publisher | Source URL | Accessed (2026-12-08) | Populated or template | License / terms | Notes |
|---|---|---|---|---|---|---|---|
| if_indboforsikring_ipid.pdf | IPID (produktark), contents insurance | If Skadeforsikring | https://www.if.dk/globalassets/dk/files/privat/ipid/ipid-indbo.pdf | 2026-12-08 | Populated product sheet (no customer data) | No explicit license | 2 pages. The PDF is AES-encrypted (owner password only); it opens without a password, but some extractors need the `cryptography` package. |
| lb_indboforsikring_ipid.pdf | IPID, contents insurance | LB Forsikring | https://lb.dk:443/-/media/files/vilkaar-inkl-pid/indbo/indbo-pid.pdf | 2026-12-08 | Populated product sheet | No explicit license | 2 pages. |
| hedvig_indboforsikring_ipid.pdf | IPID, contents insurance | Hedvig (Danish-market product, Swedish-owned insurer) | https://cdn.hedvig.com/info/dk/Indbo_IPID.pdf | 2026-12-08 | Populated product sheet | No explicit license | 2 pages, more graphic layout. |
| if_bilforsikring_ipid.pdf | IPID, car insurance | If Skadeforsikring | https://www.if.dk/globalassets/dk/files/privat/ipid/ipid-bil.pdf | 2026-12-08 | Populated product sheet | No explicit license | 2 pages. |
| europaeiske_aarsrejseforsikring_ipid.pdf | IPID, annual travel insurance | Europæiske ERV (ERGO Forsikring A/S) | https://www.europaeiske.dk/globalassets/gemensamt/danmark/pdf/ipids/aarsrejseforsikring-basis-og-plus-ipid.pdf | 2026-12-08 | Populated product sheet | No explicit license | Terms no. 61002, valid from 1 Apr 2022. |
| danica_sundhedssikring_ipid.pdf | IPID, health insurance (sundhedsforsikring) | Danica Pension | https://Danicapension.dk/-/media/pdf/danica-pension/dk/ipid-sundhedssikring-latest.pdf | 2026-12-08 | Populated product sheet | No explicit license | January 2024. |
| europaeiske_bagage_skadeanmeldelse.pdf | Claim form (skadeanmeldelse), contents/baggage, incl. theft | Europæiske ERV (ERGO Forsikring A/S) | https://www.europaeiske.dk/globalassets/gemensamt/danmark/pdf/skadeanmeldelser/bagage-udstationering_skadeanmeldelse_dk.pdf | 2026-12-08 | **Blank form** | No explicit license | 3 pages, for expat (udstationering) policies. |
| europaeiske_teknisk_udstyr_skadeanmeldelse.pdf | Claim form, technical equipment | Europæiske ERV (ERGO Forsikring A/S) | https://europaeiske.dk/globalassets/gemensamt/danmark/pdf/skadeanmeldelser/teknisk-udstyr-skadeanmeldelse.pdf | 2026-12-08 | **Blank form** | No explicit license | 3 pages. |

## Hard to find

- **Filled-in policy (forsikringspolice) with fictitious data:** Insurers only issue policies through customer logins (MitID / e-Boks). I found no public sample policy or annotated "sådan læser du din police" example in PDF.
- **Annual renewal notice (præmieopkrævning/fornyelse):** No public examples. These are personal documents sent to customers.
- **Filled-in claim forms:** Only blank forms are public.
- **Accident insurance IPID:** If's adult accident IPID (`ipid_voksen.pdf`) and Tryg/FDM's product sheets returned HTML instead of PDF, so I removed them. Accident insurance is covered by the F&P guide instead.
- **Forsikring & Pension guides on forsikringogpension.dk:** I couldn't find current guides as direct PDFs. The copies used are hosted on fogp.dk (Forsikringsoplysningen).
- Skipped: a Dott/TIER scooter liability IPID and policy terms (Danish text, but the insurer is Dutch) and a fourth contents IPID (KF), which added little variety.
