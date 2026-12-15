"""Fill in the checklist form for every document with one model.

The form (src/checklist_prompt.md, src/checklist_schema.json) is the same for
every document and every model. Step 2 of the evaluation restart (#29):

    gpt-6.2-astra-high  -> src/ground_truth/   reads the ORIGINAL document;
                           its filled-in form is the ground truth

Later steps add the models under test to MODELS. Outputs are git-ignored: a
filled-in form reproduces document content. Each JSON holds the form plus model
ID, settings, prompt and schema hashes, date, tokens and time.

    uv run python src/fill_checklist.py gpt-6.2-astra-high --limit 3
    uv run python src/fill_checklist.py gpt-6.2-astra-high

Existing outputs are skipped unless --force is given. A run log is appended to
checklist_log.tsv in the output folder.
"""

import argparse
import base64
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from summarize import NATIVE, ROOT, TEXT, file_bytes, load_env, original_file

PROMPT_FILE = ROOT / "src" / "checklist_prompt.md"
SCHEMA_FILE = ROOT / "src" / "checklist_schema.json"
LISTS = ["handlinger", "muligheder", "beloeb", "datoer", "konsekvenser", "kontakt", "andet"]

MODELS = {
    "gpt-6.2-astra-high": {
        "backend": "openai", "model": "gpt-6.2-astra", "out": "src/ground_truth",
        "input": "original", "reasoning_effort": "high", "max_output_tokens": 32000,
    },
}


def run_openai(cfg: dict, prompt: str, schema: dict, doc: Path) -> dict:
    from openai import OpenAI
    client = OpenAI(max_retries=5, timeout=1800)
    media = NATIVE[doc.suffix.lower()]
    b64 = base64.b64encode(file_bytes(doc)).decode()
    if media == "application/pdf":
        part = {"type": "input_file", "filename": doc.name,
                "file_data": f"data:{media};base64,{b64}"}
    else:
        part = {"type": "input_image", "image_url": f"data:{media};base64,{b64}",
                "detail": "high"}
    r = client.responses.create(
        model=cfg["model"],
        reasoning={"effort": cfg["reasoning_effort"]},
        max_output_tokens=cfg["max_output_tokens"],
        input=[{"role": "user", "content": [part, {"type": "input_text", "text": prompt}]}],
        text={"format": {"type": "json_schema", "name": "tjekliste", "strict": True,
                         "schema": schema}},
    )
    if r.status != "completed":
        raise RuntimeError(f"status {r.status}: {getattr(r, 'incomplete_details', None)}")
    u = r.usage
    return {
        "checklist": json.loads(r.output_text),
        "model_returned": r.model,
        "input_tokens": u.input_tokens,
        "output_tokens": u.output_tokens,
        "reasoning_tokens": getattr(u.output_tokens_details, "reasoning_tokens", None),
        "stop_reason": r.status,
    }


RUNNERS = {"openai": run_openai}


def counts(form: dict) -> dict:
    """Items per list, and how many are marked essential (afgørende)."""
    items = [x for k in LISTS for x in form[k]]
    return {
        "items": len(items),
        "essential": sum(x["vigtighed"] == "afgørende" for x in items),
        "andet": len(form["andet"]),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", choices=MODELS)
    ap.add_argument("--only", help="only files whose path (relative to raw_text) starts with this")
    ap.add_argument("--limit", type=int, help="stop after this many documents")
    ap.add_argument("--force", action="store_true", help="overwrite existing outputs")
    args = ap.parse_args()

    load_env()
    cfg = MODELS[args.model]
    prompt = PROMPT_FILE.read_text().strip()
    schema = json.loads(SCHEMA_FILE.read_text())
    prompt_sha = hashlib.sha256(prompt.encode()).hexdigest()[:12]
    schema_sha = hashlib.sha256(SCHEMA_FILE.read_bytes()).hexdigest()[:12]

    docs = [p for p in sorted(TEXT.rglob("*.txt"))
            if not args.only or p.relative_to(TEXT).as_posix().startswith(args.only)]
    if args.limit:
        docs = docs[: args.limit]

    out = ROOT / cfg["out"]
    log = out / "checklist_log.tsv"
    out.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text("utc\tmodel\tfile\tstatus\tseconds\tin_tok\tout_tok\titems\tessential\tandet\n")
    print(f"{args.model}: {len(docs)} documents -> {cfg['out']}, "
          f"prompt {prompt_sha}, schema {schema_sha}")

    for i, src in enumerate(docs, 1):
        rel = src.relative_to(TEXT)
        dst = out / rel.with_suffix(".json")
        if dst.exists() and not args.force:
            print(f"[{i}/{len(docs)}] skip  {rel}")
            continue
        t = time.perf_counter()
        doc, n = None, {}
        try:
            doc = src if cfg["input"] == "extracted" else original_file(rel)
            res = RUNNERS[cfg["backend"]](cfg, prompt, schema, doc)
            n = counts(res["checklist"])
            status = "ok"
        except Exception as e:
            res, status = {}, f"error: {type(e).__name__}: {str(e)[:200]}"
        secs = time.perf_counter() - t
        if status == "ok":
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps({
                "file": rel.as_posix(),
                "model_key": args.model,
                "settings": cfg,
                "prompt_sha256_12": prompt_sha,
                "schema_sha256_12": schema_sha,
                "input_file": doc.relative_to(ROOT).as_posix(),
                "input_sha256_12": hashlib.sha256(doc.read_bytes()).hexdigest()[:12],
                "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "wall_seconds": round(secs, 2),
                "counts": n,
                **res,
            }, ensure_ascii=False, indent=2))
        with log.open("a") as fh:
            fh.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}\t{args.model}\t"
                     f"{rel}\t{status}\t{secs:.1f}\t{res.get('input_tokens', '')}\t"
                     f"{res.get('output_tokens', '')}\t{n.get('items', '')}\t"
                     f"{n.get('essential', '')}\t{n.get('andet', '')}\n")
        print(f"[{i}/{len(docs)}] {status[:70]:5} {secs:7.1f}s "
              f"{n.get('items', 0):3} items, {n.get('essential', 0):2} essential  {rel}")


if __name__ == "__main__":
    main()
