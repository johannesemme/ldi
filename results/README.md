# Experiment log

One file per experiment: `NNNN-<short-name>.md`, numbered in the order they were run. Decisions on how the project is set up go in ADRs. This log records what each experiment measured and what was learned from it.

**Public:** aggregate numbers only. No document content, no judge reasons quoted, and no details from private documents. The raw outputs and judge results stay git-ignored.

## Entries

| # | Experiment | Date | Headline |
|---|---|---|---|
| [0001](0001-summarisation-baseline.md) | Summarisation baseline: Gemma 4 12B vs Claude Sonnet 5.5 | 2026-12-10 | Gemma scores 6.3/10, Sonnet 8.8/10; Gemma mostly leaves facts out |
| [0002](0002-extracted-text-controls.md) | Sonnet and Astra on the extracted text | 2026-12-10 | Extraction costs about 0.6 points; about 1.9 of Gemma's 2.5-point gap is the model itself |
| [0003](0003-gemma-tactics.md) | Tactics for Gemma on the hardest documents, and a second local model | 2026-12-12 | No general tactic or second model beat Gemma in one pass; Gemma reads the facts but loses them when shortening |

## Template

```markdown
# NNNN: <title>

Date: YYYY-MM-DD · Status: done | running | planned · Issues: #N

## Question
What are we trying to find out?

## Setup
Models, inputs, prompt, settings, how it was scored. Link scripts and the commit.

## Results
Tables of aggregate numbers.

## Findings
What the numbers show, each with its evidence.

## Caveats
What could make the results misleading.

## Next
Experiments the findings point to.
```
