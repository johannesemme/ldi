# 0002: Sonnet and Astra on the extracted text

Date: 2026-12-10 · Status: done · Issues: #24

## Question

In the baseline ([0001](0001-summarisation-baseline.md)), Sonnet read the original files and Gemma read the extracted text. How much of Gemma's 2.5-point gap comes from the text extraction, and how much from Gemma itself?

## Setup

- Same 96 documents, prompt, settings and judge as in 0001.
- **Sonnet on extracted text:** `claude-sonnet-5-5` reading `data/raw_text/`, formatted exactly as Gemma gets it.
- **Astra on extracted text:** `gpt-6.2-astra` (high) reading the same text. It is judged against its own summary of the original file, so the difference comes from the input plus run-to-run variation.
- Scripts: [`src/summarize.py`](../src/summarize.py) (keys `claude-sonnet-5-5-extracted`, `gpt-6.2-astra-high-extracted`) and [`src/judge.py`](../src/judge.py).
- All 96 documents completed for both runs, with no errors.

## Results

| Model | Input | Mean score | Median | Mean words |
|---|---|---|---|---|
| Sonnet 5.5 | original files | 8.77 | 9 | 280 |
| Astra | extracted text | 8.32 | 8 | 184 |
| Sonnet 5.5 | extracted text | 8.20 | 8 | 270 |
| Gemma 4 12B | extracted text | 6.27 | 6 | 177 |

Mean score by original file type:

| Type | n | Sonnet, original | Sonnet, extracted | Astra, extracted | Gemma, extracted |
|---|---|---|---|---|---|
| PDF | 76 | 8.63 | 8.12 | 8.24 | 6.08 |
| HTML | 11 | 9.27 | 9.09 | 9.00 | 7.36 |
| Image | 7 | 9.86 | 8.00 | 8.43 | 7.14 |
| Word | 2 | 7.50 | 7.00 | 7.50 | 4.50 |

Sonnet per document, original minus extracted: unchanged on 47, down 1 point on 23, down 2 or more on 14 (of which 8 are down 3 or more), and up on 12.

Gemma against the other models on the same extracted text: 1.9 points behind Sonnet and 2.1 behind Astra on average. Gemma scores higher than Sonnet on 4 documents and ties on 9.

On the 15 documents where Sonnet or Astra scores 6 or lower on the extracted text, Gemma averages 4.6. On the other 81 it averages 6.6.

## Findings

1. **The extraction costs about half a point, not the whole gap.** Sonnet drops from 8.77 to 8.20 when it reads the extracted text. That accounts for roughly 0.6 of Gemma's 2.5-point gap. About 1.9 points remain with the same input.
2. **About 8.3 is the practical ceiling on the extracted text.** Astra scores 8.32 against its own summaries, and Sonnet 8.20. Gemma's 6.27 should be read against this ceiling, not against 10.
3. **Images lose the most in extraction.** Sonnet drops 1.9 points on the 7 images, against 0.5 on PDFs and 0.2 on HTML.
4. **A small group of documents is hurt badly by extraction.** 8 documents lose 3 or more points for Sonnet, and Gemma is also weakest on the documents where the strong models struggle (4.6 against 6.6).
5. **Most of the gap is Gemma's own.** With identical input, Sonnet and Astra are about 2 points ahead of Gemma.

## Caveats

- The same caveats as in 0001 about the ground truth and the judge.
- Astra's 8.32 includes run-to-run variation; a repeat of Astra on the original files would show how much.
- The file-type groups are small (7 images, 2 Word files).

## Next

| Idea | Why, from the findings | Priority |
|---|---|---|
| **Facts first, then summarise** (Gemma) | 1.9 of the 2.5 points remain with identical input (findings 1 and 5), and 0001 shows that Gemma mostly omits facts | First |
| **Fix extraction for the worst documents** | 8 documents lose 3+ points and images lose 1.9 on average (findings 3 and 4). Check what the extractor produced for them, or give Gemma the image directly. | High |
| **Judge local models against the ceiling** | Report Gemma against ~8.3 as well as against Sonnet on originals (finding 2) | Reporting |
| **Translation upper bound, another model, ensembling** | Unchanged from 0001 | After facts-first |
