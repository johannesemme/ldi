# Local Document Intelligence (LDI)

A research project exploring how close locally hosted language models can get to Claude Sonnet's performance when processing Danish household documents.

## Motivation

Household documents (bills, contracts, letters from public authorities, insurance policies and similar) often contain personal information. Processing them with locally hosted models keeps that data on your own hardware. The open question is how much output quality that costs, and how much of the gap can be closed.

## Research question

How close can locally hosted language models get to Claude Sonnet's output quality on Danish household documents, and which inference strategies narrow the gap the most?

## Approach

The project focuses on improving output quality through different inference strategies rather than through training. Strategies to explore include:

- **Translation**: e.g. translating Danish documents before processing
- **Task decomposition**: splitting a task into smaller, simpler steps
- **Verification**: having models check and correct outputs
- **Combining models**: using several models together

Claude Sonnet serves as the reference point for comparison.

## Initial scope

The initial focus is:

- Document summarisation
- Information extraction

## Experiment setup: summarisation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/setup-dark.svg">
  <img alt="Diagram of the experiment: 96 original Danish documents go two ways. Cloud: the original file (web pages and Word converted to PDF) is read by GPT-6.2 Astra, which writes the ground-truth summary, and by Claude Sonnet 5.5. Local, on a Mac mini with 16 GB: a text extractor (Marker, MinerU) feeds Gemma 4 12B. All three models get the same Danish prompt, at most 300 words. Astra then judges the Sonnet and Gemma summaries without knowing which is which, scoring each 1 to 5 for closeness to the ground truth." src="assets/setup-light.svg" width="100%">
</picture>

Every model works from the same 96 documents and the same prompt, and each gets the document in the form it can read:

- **GPT-6.2 Astra** reads the original document and writes the **ground-truth summary**.
- **Claude Sonnet** reads the original document too. It is the **target** the local model tries to match.
- **Gemma** runs locally on the Mac. It can't read PDFs or images, so a local text extractor turns each document into text first. Its summary is the **experiment**.
- Finally, **Astra acts as judge**. For each document it compares the Sonnet and Gemma summaries with the ground truth, without being told which is which, and gives each a score from 1 to 5.

## Hardware and runtime

Experiments will primarily run on a Mac mini M4 with 16 GB RAM, using [Ollama](https://ollama.com) to host the local models.

## Repository layout

```
ldi/
├── data/raw/<category>/       # Danish household documents (not committed) + SOURCES.md per category
├── data/raw/manifest.csv      # Every document: source URL, publisher, licence, SHA-256
├── data/raw_text/<category>/  # Extracted text, 1:1 with data/raw (not committed)
└── pyproject.toml
```

The documents and their extracted text are not committed, because most have no licence that allows redistribution. To replicate the dataset, download each file from the URL in `data/raw/manifest.csv` and check it against the SHA-256 checksum. Publishers sometimes move or update files, so a link may break or serve a newer version.

## Setup

```sh
uv sync
```

## Status

Early stage. Architecture and implementation have not been decided yet.
