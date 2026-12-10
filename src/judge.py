"""Score one model's summaries against the reference (step 6 of the setup).

For each document, GPT-6.2 Astra (high) gets one new prompt with two summaries:

    the reference summary   src/target/                       (Astra on the original)
    the candidate summary   the output folder of the model being judged

Each candidate is judged on its own, one model per run, so the judge never sees
two candidates side by side. The prompt doesn't say which model wrote the
candidate. The judge sees only the summaries, never the document, and scores the
candidate 1-10 for how close its content is to the reference (rubric in
src/judge_prompt.md). Word counts are not shown; the 300-word limit is reported
separately.

Output (git-ignored, the reasons quote document content):

    src/experiments/summarization/evaluation/<model>/<category>/<stem>.json
    src/experiments/summarization/evaluation/<model>/judge_log.tsv

    uv run python src/judge.py claude-sonnet-5-5 --limit 2
    uv run python src/judge.py gemma4-12b          # existing results are skipped
    uv run python src/judge.py --report            # aggregate scores, no API calls
"""

import argparse
import hashlib
import json
import statistics
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from summarize import MODELS, ROOT, TEXT, load_env

JUDGE = {"model": "gpt-6.2-astra", "reasoning_effort": "high", "max_output_tokens": 32000}
REFERENCE = "gpt-6.2-astra-high"
CANDIDATES = [m for m in MODELS if m != REFERENCE]
PROMPT_FILE = ROOT / "src" / "judge_prompt.md"
OUT = ROOT / "src" / "experiments" / "summarization" / "evaluation"
WORD_LIMIT = 300
SCHEMA = {
    "type": "object",
    "properties": {"begrundelse": {"type": "string"},
                   "score": {"type": "integer", "enum": list(range(1, 11))}},
    "required": ["begrundelse", "score"],
    "additionalProperties": False,
}


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def load_summary(model_key: str, rel: Path) -> dict:
    return json.loads((ROOT / MODELS[model_key]["out"] / rel.with_suffix(".json")).read_text())


def judge_one(client, prompt: str, rel: Path, model_key: str) -> dict:
    ref = load_summary(REFERENCE, rel)
    cand = load_summary(model_key, rel)
    text = (f"{prompt}\n\n<reference>\n{ref['summary'].strip()}\n</reference>\n\n"
            f"<kandidat>\n{cand['summary'].strip()}\n</kandidat>")
    r = client.responses.create(
        model=JUDGE["model"],
        reasoning={"effort": JUDGE["reasoning_effort"]},
        max_output_tokens=JUDGE["max_output_tokens"],
        input=[{"role": "user", "content": [{"type": "input_text", "text": text}]}],
        text={"format": {"type": "json_schema", "name": "score", "strict": True, "schema": SCHEMA}},
    )
    if r.status != "completed":
        raise RuntimeError(f"status {r.status}: {getattr(r, 'incomplete_details', None)}")
    verdict = json.loads(r.output_text)
    return {
        "file": rel.as_posix(),
        "model": model_key,
        "score": verdict["score"],
        "begrundelse": verdict["begrundelse"],
        "word_count": cand["word_count"],
        "judge": JUDGE,
        "judge_model_returned": r.model,
        "prompt_sha256_12": sha(prompt),
        "reference_sha256_12": sha(ref["summary"]),
        "candidate_sha256_12": sha(cand["summary"]),
        "input_tokens": r.usage.input_tokens,
        "output_tokens": r.usage.output_tokens,
        "reasoning_tokens": getattr(r.usage.output_tokens_details, "reasoning_tokens", None),
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def report() -> None:
    scores, words = defaultdict(list), defaultdict(list)
    by_cat = defaultdict(lambda: defaultdict(list))
    for p in sorted(OUT.glob("*/*/*.json")):
        res = json.loads(p.read_text())
        scores[res["model"]].append(res["score"])
        words[res["model"]].append(res["word_count"])
        by_cat[res["file"].split("/")[0]][res["model"]].append(res["score"])
    if not scores:
        print(f"no results in {OUT.relative_to(ROOT)}")
        return
    models = sorted(scores)
    print(f"Judge: {JUDGE['model']} ({JUDGE['reasoning_effort']}), reference: {REFERENCE}\n")
    print("| model | n | mean score | median | " + " | ".join(f"{s}s" for s in range(1, 11))
          + f" | mean words | over {WORD_LIMIT} words |")
    print("|---|---|---|---|" + "---|" * 10 + "---|---|")
    for m in models:
        s, w = scores[m], words[m]
        dist = " | ".join(str(s.count(k)) for k in range(1, 11))
        print(f"| {m} | {len(s)} | {statistics.mean(s):.2f} | {statistics.median(s):g} | {dist} | "
              f"{statistics.mean(w):.0f} | {sum(x > WORD_LIMIT for x in w)} |")
    print("\n| category | " + " | ".join(models) + " |")
    print("|---|" + "---|" * len(models))
    for cat in sorted(by_cat):
        cells = [f"{statistics.mean(v):.2f} (n={len(v)})" if (v := by_cat[cat].get(m)) else "-"
                 for m in models]
        print(f"| {cat} | " + " | ".join(cells) + " |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", nargs="?", choices=CANDIDATES, help="model whose summaries to judge")
    ap.add_argument("--only", help="only files whose path (relative to raw_text) starts with this")
    ap.add_argument("--limit", type=int, help="stop after this many documents")
    ap.add_argument("--force", action="store_true", help="overwrite existing results")
    ap.add_argument("--report", action="store_true", help="print aggregate scores and exit")
    args = ap.parse_args()
    if args.report:
        report()
        return
    if not args.model:
        ap.error("give a model to judge, or --report")

    load_env()
    from openai import OpenAI
    client = OpenAI(max_retries=5, timeout=1800)
    prompt = PROMPT_FILE.read_text().strip()

    docs = [p.relative_to(TEXT).with_suffix("") for p in sorted(TEXT.rglob("*.txt"))
            if not args.only or p.relative_to(TEXT).as_posix().startswith(args.only)]
    if args.limit:
        docs = docs[: args.limit]

    out = OUT / args.model
    log = out / "judge_log.tsv"
    out.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text("utc\tfile\tstatus\tseconds\tscore\twords\n")
    print(f"judging {args.model} on {len(docs)} documents against {REFERENCE}")

    for i, rel in enumerate(docs, 1):
        dst = out / rel.with_suffix(".json")
        if dst.exists() and not args.force:
            print(f"[{i}/{len(docs)}] skip  {rel}")
            continue
        t = time.perf_counter()
        try:
            res = judge_one(client, prompt, rel, args.model)
            status = "ok"
        except Exception as e:
            res, status = {}, f"error: {type(e).__name__}: {str(e)[:200]}"
        secs = time.perf_counter() - t
        if status == "ok":
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps({**res, "wall_seconds": round(secs, 2)}, ensure_ascii=False, indent=2))
        with log.open("a") as fh:
            fh.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}\t{rel}\t{status}\t"
                     f"{secs:.1f}\t{res.get('score', '')}\t{res.get('word_count', '')}\n")
        print(f"[{i}/{len(docs)}] {status[:70]:5} {secs:6.1f}s  score={res.get('score', '-')}  {rel}")


if __name__ == "__main__":
    main()
