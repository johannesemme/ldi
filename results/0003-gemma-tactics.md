# 0003: Tactics for Gemma on the hardest documents, and a second local model

Date: 2026-12-12 · Status: done · Issues: #27, #9

## Question

With identical input, Gemma is about 1.9 points behind Sonnet ([0002](0002-extracted-text-controls.md)). Can a general change to how Gemma is used (prompt, facts first, reading in sections) close part of that gap on the documents where Gemma does worst? And does another local model that fits the same machine do better?

## Setup

- **Test set:** five public documents from five categories where Gemma scored 4 to 6 and Sonnet 7 to 10 on the same extracted text. This is a stress test on hard cases, not a sample of the 96.
- **Rule for tactics:** general only. No prompt or step may be written for the test documents.
- **Model and judge:** `gemma4:12b` with the baseline settings, one run per document (seed 42), scored by the same judge as in 0001.
- **Tactics tested:**
  1. **Detailed prompt:** the baseline prompt plus an instruction to include every amount, date and deadline and to use the room up to 300 words.
  2. **Facts first:** Gemma lists the facts under fixed headings, then writes the summary from the document plus the list (two calls).
  3. **General prompt:** a target of 12 to 15 sentences and four rules (concrete facts, keep conditions, check number-to-label links in tables, say what kind of document it is).
  4. **Section reading:** the text is split into overlapping sections of about 400 words. Gemma takes notes on one section at a time with the whole document as context, then writes the summary from the notes only.
- **Diagnostic:** Sonnet writes the summary from Gemma's section notes, with the same prompt as Gemma got.
- **Second local model:** `qwen3:14b` (Q4_K_M), in one pass and as the writer on Gemma's notes. It ran with an 8k context window, because with Gemma's 32k window it needed 14 GB, ran partly on the CPU and did not finish a summary in an hour.
- Tactics 1 and 2 were tested earlier on three hard documents (closed PR #28). The other tests used the five documents above. The test scripts were exploratory and are not in the repository.

## Results

Mean judge score on the five documents:

| Approach | Mean score | Mean words |
|---|---|---|
| Gemma, one pass (baseline) | 5.4 | 223 |
| Gemma, general prompt | 5.4 | 244 |
| Gemma, section reading | 5.4 | 236 |
| Qwen3 14B, one pass | 4.4 | 165 |
| Qwen3 14B, writing from Gemma's notes | 5.2 | 157 |
| Sonnet, writing from Gemma's notes | 7.2 | 289 |
| Sonnet, one pass on the same text | 8.6 | 352 |

Per document, each Gemma tactic is within one point of the baseline, up on some documents and down on others.

On the three documents used for tactics 1 and 2, the scores stayed at 4 to 5 for both. The detailed prompt did not make the summaries longer.

Section reading, checked on 21 facts that the judge reported as missing from Gemma's summaries: 20 are in Gemma's notes, and 13 of those did not reach the summary. The check is a plain text search, so a few matches may be false.

Section reading took 23 Gemma calls and 90 minutes for the five documents, against about 2 minutes per document for the baseline.

## Findings

1. **No general tactic improved Gemma on the hard documents.** A better prompt, facts first and section reading all left the mean at 5.4.
2. **Gemma reads the facts when given small sections, and loses them when it shortens.** Its notes contain nearly all the facts the judge missed, but two thirds of those are dropped when it writes 300 words from the notes.
3. **The writing step is the weak part.** Sonnet reaches 7.2 from the same notes that give Gemma 5.4. The notes are good enough for a score of 8 on three of the five documents.
4. **The notes also have gaps.** On the two documents where Sonnet stayed at 6, the notes do not say that the document is a blank template or a guide with an example, and some conditions are missing.
5. **Qwen3 14B is not better than Gemma 4 12B.** It scores a point lower in one pass and about the same as a writer on Gemma's notes, and it only fits the machine with a much smaller context window.
6. **Gemma 4 12B in one pass is the best result on this machine so far.** Section reading cost about nine times the runtime for no gain.

## Caveats

- Five documents, chosen because Gemma does badly on them, and one run each. A one-point difference on a single document is within the noise; the means and the pattern across tactics are the signal.
- Qwen ran with an 8k context window, Gemma with 32k. All five documents fit in 8k.
- The judge is strict about omissions and cannot see the document. A reading of the five documents against the summaries put Gemma about one point higher than the judge did, while confirming real errors in four of Gemma's five baseline summaries. An audit of all the existing judgements is summarised in #29.
- Sonnet does not keep to the 300-word limit (352 words on average here in one pass), which helps its coverage.

## Next

| Idea | Why, from the findings | Priority |
|---|---|---|
| **Fairer scoring** (#29) | The single score mixes omissions with errors and penalises facts the judge cannot verify (caveat 3). A checklist judged against the document separates the two. | First |
| **A harness around Gemma's writing step** | Gemma has the facts in its notes and loses them when writing (findings 2 and 3). Code could hold the facts and check the summary against them. Needs the fairer scoring to measure errors. | After #29 |
| **Larger models on other hardware** | Nothing that fits in 16 GB beat Gemma 4 12B (findings 5 and 6). A test on rented hardware would show how much memory it takes to reach Sonnet. | Open |
| **Other small local models** (#9) | Qwen3.5 9B and a Danish 2B model are untested, but both are smaller than Gemma 4 12B. | Low |
