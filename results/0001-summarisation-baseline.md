# 0001: Summarisation baseline, Gemma 4 12B vs Claude Sonnet 5.5

Date: 2026-12-10 · Status: done · Issues: #6, #7, #8, #20

## Question

How close does a local model (Gemma 4 12B on a Mac mini M4, 16 GB) get to Claude Sonnet 5.5 when summarising Danish household documents, with no extra tricks?

## Setup

- **Documents:** 96 Danish household documents in 9 categories. 76 are PDF, 11 HTML web pages, 7 images (JPG/PNG) and 2 Word files.
- **Prompt:** the same for all models, in Danish ([`src/summarization_prompt.md`](../src/summarization_prompt.md)). It asks for at most 300 words and says to keep the key facts, dates, amounts, obligations and conditions.
- **Ground truth:** GPT-6.2 Astra (reasoning effort high) summarising the original files.
- **Sonnet:** `claude-sonnet-5-5` with adaptive thinking and effort high, reading the original files. HTML and Word files are sent as PDF renderings.
- **Gemma:** `gemma4:12b` (Q4_K_M) in Ollama with thinking on and a 32k context, reading the text extracted locally (Marker / MinerU).
- **Scoring:** GPT-6.2 Astra (high) scores each summary 1–10 for how close its content is to the ground truth ([`src/judge.py`](../src/judge.py), rubric in [`src/judge_prompt.md`](../src/judge_prompt.md)).
  - There is one prompt per summary, so the judge never sees Sonnet and Gemma side by side.
  - The judge sees only the summaries, not the document.
- **Analysis:** [`notebooks/analysis.ipynb`](../notebooks/analysis.ipynb).

## Results

| | Sonnet 5.5 | Gemma 4 12B |
|---|---|---|
| Mean score (1–10) | **8.77** | **6.27** |
| Median | 9 | 6 |
| Range | 5–10 | 4–10 |
| Mean words | 280 | 177 |
| Over the 300-word limit | 36 of 96 | 0 |
| Mean time per document | ~8 s (API) | ~122 s (local) |

Head to head, per document: Sonnet higher on 91, tie on 5, Gemma higher on 0. Mean gap −2.5.

Score distribution:

| Score | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3–1 |
|---|---|---|---|---|---|---|---|---|
| Sonnet | 42 | 18 | 15 | 15 | 5 | 1 | 0 | 0 |
| Gemma | 3 | 6 | 12 | 18 | 25 | 18 | 14 | 0 |

Mean score by length of the extracted text (thirds of the corpus):

| Length | Median words | Sonnet | Gemma | Gap |
|---|---|---|---|---|
| Short | 217 | 9.69 | 7.41 | −2.28 |
| Medium | 537 | 9.31 | 6.31 | −3.00 |
| Long | 1054 | 7.31 | 5.09 | −2.22 |

What the judge's reasons mention: the number of documents per model, counted by keyword, so treat these as approximate.

| Problem | Sonnet | Gemma |
|---|---|---|
| Missing amounts | 18 | 41 |
| Missing conditions | 12 | 25 |
| Missing dates | 5 | 20 |
| Missing deadlines | 4 | 13 |
| Missing parties | 4 | 10 |
| Wrong amounts | 6 | 11 |
| Wrong conditions | 3 | 8 |
| Any error mentioned | 15 | 34 |

## Findings

1. **Gemma is clearly behind, on every type of document.** It is 2.5 points behind on average and never beats Sonnet. The gap is 2–3 points in every category.
2. **Gemma mostly leaves things out rather than gets them wrong.** Missing amounts, dates and conditions dominate. Gemma's summaries are also shorter: 177 words on average against Sonnet's 280, with room left under the 300-word limit.
3. **Length doesn't explain the gap.** Both models drop on long documents, but the gap stays at about 2–3 points whatever the length. The gap is largest on medium-length documents.
4. **Some of Gemma's errors look like misread tables or layout.** Examples include two subsidy rates swapped in a pharmacy receipt guide, a vaccination schedule shifted, and an ID number taken from the wrong field on an invoice. Short photographed documents also score low for Gemma. These errors may come from the text extraction rather than from Gemma itself.
5. **Longer isn't better for Sonnet.** Its 36 summaries over 300 words average 8.0, against 9.2 for the ones within the limit.

## Caveats

- The ground truth is one model's summary, so the score measures agreement with Astra, not truth. Astra also wrote the ground truth that it judges against.
- Sonnet read the original files and Gemma read the extracted text, so the gap mixes model quality with extraction quality.
- Each summary was judged once. The judgements have not been checked by hand (#5 is on hold).
- The problem counts come from a keyword heuristic over the judge's reasons.
- Gemma's peak memory is not reported yet. The measured value (~20 GB) exceeds the machine's 16 GB and is being checked (#7).

## Next

| Idea | Why, from the findings | Priority |
|---|---|---|
| **Sonnet on the extracted text** | Separates extraction errors from model errors (findings 4 and caveat 2). Do this before trying to fix Gemma. | First |
| **Facts first, then summarise** | Have Gemma first list the amounts, dates, deadlines, parties and conditions, then write the summary from that list (finding 2) | High |
| **Check step** | A second pass where the model compares its summary with the document and adds missing facts (finding 2) | High |
| **Prompt: use the room** | Gemma stops well short of 300 words; ask it to include every amount and date (finding 2) | Cheap test |
| **Ensembling** | Merge several summaries (from several samples or models) so fewer facts are dropped | Medium |
| **Another model** (#9) | Larger or other local models, e.g. Qwen | Medium |
| **Chunking** | Length doesn't explain the gap (finding 3); try it only on the longest third | Low |
| **Translation** (da → en → summary → da) | Hypothesis: Gemma reads and extracts facts more reliably from English text. The baseline can't confirm or reject this. Test first with a strong translator, to see the upper bound. | Medium |
