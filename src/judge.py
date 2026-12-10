"""Score candidate summaries against the reference (step 6 of the setup).

For each document, GPT-6.2 Astra (high) gets one new prompt with:

    the reference summary   src/target/                         (Astra on the original)
    candidate summaries     src/sonnet/, src/experiments/summarization/gemma/

The candidates are anonymised as A, B, ... in a per-document random order (seeded
by the file path, so a rerun shows the same order). The judge sees only the
summaries, never the document, and scores each candidate 1-5 for how close its
content is to the reference (rubric in src/judge_prompt.md). Word counts are not
shown to the judge; the 300-word limit is reported separately.

Output (git-ignored, the reasons quote document content):

    src/experiments/summarization/evaluation/<category>/<stem>.json
    src/experiments/summarization/evaluation/judge_log.tsv

    uv run python src/judge.py --limit 2      # judge two documents
    uv run python src/judge.py                # judge all; existing results are skipped
    uv run python src/judge.py --report       # aggregate scores, no API calls
"""

import argparse
import hashlib
import json
import random
import statistics
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from summarize import MODELS, ROOT, TEXT, load_env

JUDGE = {"model": "gpt-6.2-astra", "reasoning_effort": "high", "max_output_tokens": 32000}
REFERENCE = "gpt-6.2-astra-high"
CANDIDATES = ["claude-sonnet-5-5", "gemma4-12b"]
PROMPT_FILE = ROOT / "src" / "judge_prompt.md"
OUT = ROOT / "src" / "experiments" / "summarization" / "evaluation"
WORD_LIMIT = 300


def schema(labels: list[str]) -> dict:
    item = {
        "type": "object",
        "properties": {"begrundelse": {"type": "string"},
                       "score": {"type": "integer", "enum": [1, 2, 3, 4, 5]}},
        "required": ["begrundelse", "score"],
        "additionalProperties": False,
    }
    return {"type": "object", "properties": {l: item for l in labels},
            "required": labels, "additionalProperties": False}


def load_summary(model_key: str, rel: Path) -> dict:
    return json.loads((ROOT / MODELS[model_key]["out"] / rel.with_suffix(".json")).read_text())


def build_input(prompt: str, reference: str, cands: dict[str, str]) -> str:
    parts = [prompt, f"<reference>\n{reference.strip()}\n</reference>"]
    parts += [f'<kandidat id="{l}">\n{s.strip()}\n</kandidat>' for l, s in cands.items()]
    return "\n\n".join(parts)


def judge_one(client, prompt: str, rel: Path, candidates: list[str]) -> dict:
    ref = load_summary(REFERENCE, rel)
    order = candidates[:]
    random.Random(rel.as_posix()).shuffle(order)
    labels = [chr(ord("A") + i) for i in range(len(order))]
    summaries = {m: load_summary(m, rel) for m in order}
    text = build_input(prompt, ref["summary"], {l: summaries[m]["summary"] for l, m in zip(labels, order)})

    r = client.responses.create(
        model=JUDGE["model"],
        reasoning={"effort": JUDGE["reasoning_effort"]},
        max_output_tokens=JUDGE["max_output_tokens"],
        input=[{"role": "user", "content": [{"type": "input_text", "text": text}]}],
        text={"format": {"type": "json_schema", "name": "scores", "strict": True,
                         "schema": schema(labels)}},
    )
    if r.status != "completed":
        raise RuntimeError(f"status {r.status}: {getattr(r, 'incomplete_details', None)}")
    verdict = json.loads(r.output_text)
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:12]
    return {
        "file": rel.as_posix(),
        "judge": JUDGE,
        "model_returned": r.model,
        "prompt_sha256_12": sha(prompt),
        "reference": {"model": REFERENCE, "summary_sha256_12": sha(ref["summary"])},
        "candidates": {
            l: {"model": m, "summary_sha256_12": sha(summaries[m]["summary"]),
                "word_count": summaries[m]["word_count"], **verdict[l]}
            for l, m in zip(labels, order)
        },
        "input_tokens": r.usage.input_tokens,
        "output_tokens": r.usage.output_tokens,
        "reasoning_tokens": getattr(r.usage.output_tokens_details, "reasoning_tokens", None),
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def report() -> None:
    results = [json.loads(p.read_text()) for p in sorted(OUT.rglob("*.json"))]
    if not results:
        print(f"no results in {OUT.relative_to(ROOT)}")
        return
    scores, words, by_cat = defaultdict(list), defaultdict(list), defaultdict(lambda: defaultdict(list))
    for res in results:
        cat = res["file"].split("/")[0]
        for c in res["candidates"].values():
            scores[c["model"]].append(c["score"])
            words[c["model"]].append(c["word_count"])
            by_cat[cat][c["model"]].append(c["score"])
    models = sorted(scores)
    print(f"{len(results)} documents judged by {JUDGE['model']} ({JUDGE['reasoning_effort']})\n")
    print("| model | mean score | median | " + " | ".join(f"{s}s" for s in range(1, 6))
          + f" | mean words | over {WORD_LIMIT} words |")
    print("|---|---|---|" + "---|" * 5 + "---|---|")
    for m in models:
        s, w = scores[m], words[m]
        dist = " | ".join(str(s.count(k)) for k in range(1, 6))
        print(f"| {m} | {statistics.mean(s):.2f} | {statistics.median(s):g} | {dist} | "
              f"{statistics.mean(w):.0f} | {sum(x > WORD_LIMIT for x in w)} |")
    print("\n| category | n | " + " | ".join(models) + " |")
    print("|---|---|" + "---|" * len(models))
    for cat in sorted(by_cat):
        n = len(next(iter(by_cat[cat].values())))
        print(f"| {cat} | {n} | " + " | ".join(f"{statistics.mean(by_cat[cat][m]):.2f}" for m in models) + " |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="only files whose path (relative to raw_text) starts with this")
    ap.add_argument("--limit", type=int, help="stop after this many documents")
    ap.add_argument("--force", action="store_true", help="overwrite existing results")
    ap.add_argument("--report", action="store_true", help="print aggregate scores and exit")
    args = ap.parse_args()
    if args.report:
        report()
        return

    load_env()
    from openai import OpenAI
    client = OpenAI(max_retries=5, timeout=1800)
    prompt = PROMPT_FILE.read_text().strip()

    docs = [p.relative_to(TEXT).with_suffix("") for p in sorted(TEXT.rglob("*.txt"))
            if not args.only or p.relative_to(TEXT).as_posix().startswith(args.only)]
    if args.limit:
        docs = docs[: args.limit]

    log = OUT / "judge_log.tsv"
    OUT.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text("utc\tfile\tstatus\tseconds\t" + "\t".join(CANDIDATES) + "\n")
    print(f"judging {len(docs)} documents: {', '.join(CANDIDATES)} vs {REFERENCE}")

    for i, rel in enumerate(docs, 1):
        dst = OUT / rel.with_suffix(".json")
        if dst.exists() and not args.force:
            print(f"[{i}/{len(docs)}] skip  {rel}")
            continue
        t = time.perf_counter()
        try:
            res = judge_one(client, prompt, rel, CANDIDATES)
            status = "ok"
        except Exception as e:
            res, status = {}, f"error: {type(e).__name__}: {str(e)[:200]}"
        secs = time.perf_counter() - t
        by_model = {c["model"]: c["score"] for c in res.get("candidates", {}).values()}
        if status == "ok":
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps({**res, "wall_seconds": round(secs, 2)}, ensure_ascii=False, indent=2))
        with log.open("a") as fh:
            fh.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}\t{rel}\t{status}\t"
                     f"{secs:.1f}\t" + "\t".join(str(by_model.get(m, "")) for m in CANDIDATES) + "\n")
        shown = "  ".join(f"{m}={by_model.get(m, '-')}" for m in CANDIDATES)
        print(f"[{i}/{len(docs)}] {status[:70]:5} {secs:6.1f}s  {shown}  {rel}")


if __name__ == "__main__":
    main()
