"""Summarise every document in data/raw_text/ with one model.

Output folders (1:1 with data/raw_text/: <folder>/<category>/<stem>.json):

    gpt-6.2-astra-high  -> src/target/                         reference ("source truth")
    claude-sonnet-5-5   -> src/sonnet/                         target to beat
    gemma4-12b          -> src/experiments/summarization/gemma/  local model under test

The outputs are git-ignored: summaries reproduce document content. Each JSON holds
the summary plus model ID, settings, prompt, date, tokens, time and word count.

All models get the same prompt and the same extracted text (ADR 0001).

    uv run python src/summarize.py gemma4-12b --limit 3
    uv run python src/summarize.py claude-sonnet-5-5 --only health/
    uv run python src/summarize.py gpt-6.2-astra-high

API keys are read from .env (OPENAI_API_KEY, ANTHROPIC_API_KEY). Existing
outputs are skipped unless --force is given. A run log is appended to
summary_log.tsv in the model's output folder.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "data" / "raw_text"
PROMPT_FILE = ROOT / "src" / "summarization_prompt.md"
OLLAMA = "http://localhost:11434"

# Settings decided 2026-12-09: provider default temperature, reasoning/thinking on
# for every model, output limits high enough that reasoning never truncates the summary.
MODELS = {
    "gpt-6.2-astra-high": {
        "backend": "openai", "model": "gpt-6.2-astra", "out": "src/target",
        "reasoning_effort": "high", "max_output_tokens": 32000,
    },
    "claude-sonnet-5-5": {
        # Adaptive thinking is on by default on Sonnet 5.5; sent explicitly for the record.
        # No server-side refusal fallback: a refusal is logged, never answered by another model.
        "backend": "anthropic", "model": "claude-sonnet-5-5", "out": "src/sonnet",
        "thinking": "adaptive", "effort": "high", "max_tokens": 32000,
    },
    "gemma4-12b": {
        "backend": "ollama", "model": "gemma4:12b", "out": "src/experiments/summarization/gemma",
        "think": True, "num_ctx": 32768, "num_predict": 16384, "seed": 42,
    },
}


def load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def build_input(prompt: str, text: str) -> str:
    return f"{prompt}\n\n<dokument>\n{text}\n</dokument>"


def run_openai(cfg: dict, content: str) -> dict:
    from openai import OpenAI
    client = OpenAI(max_retries=5, timeout=1800)
    r = client.responses.create(
        model=cfg["model"],
        reasoning={"effort": cfg["reasoning_effort"]},
        max_output_tokens=cfg["max_output_tokens"],
        input=[{"role": "user", "content": content}],
    )
    if r.status != "completed":
        raise RuntimeError(f"status {r.status}: {getattr(r, 'incomplete_details', None)}")
    u = r.usage
    return {
        "summary": r.output_text,
        "model_returned": r.model,
        "input_tokens": u.input_tokens,
        "output_tokens": u.output_tokens,
        "reasoning_tokens": getattr(u.output_tokens_details, "reasoning_tokens", None),
        "stop_reason": r.status,
    }


def run_anthropic(cfg: dict, content: str) -> dict:
    import anthropic
    client = anthropic.Anthropic(max_retries=5)
    with client.messages.stream(
        model=cfg["model"],
        max_tokens=cfg["max_tokens"],
        thinking={"type": cfg["thinking"]},
        output_config={"effort": cfg["effort"]},
        messages=[{"role": "user", "content": content}],
    ) as stream:
        m = stream.get_final_message()
    if m.stop_reason != "end_turn":
        detail = getattr(m, "stop_details", None)
        raise RuntimeError(f"stop_reason {m.stop_reason}: {detail}")
    return {
        "summary": "".join(b.text for b in m.content if b.type == "text"),
        "model_returned": m.model,
        "input_tokens": m.usage.input_tokens,
        "output_tokens": m.usage.output_tokens,  # includes thinking tokens
        "reasoning_tokens": None,
        "stop_reason": m.stop_reason,
    }


def _ollama(path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(
        OLLAMA + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=3600) as resp:
        return json.load(resp)


def _runner_pids() -> list[int]:
    # Ollama loads the model in a child process (llama-server, or "ollama runner"
    # on older builds). That process holds the weights, KV cache and compute buffers.
    r = subprocess.run(["pgrep", "-f", "llama-server|ollama runner"],
                       capture_output=True, text=True)
    return [int(x) for x in r.stdout.split()]


def _footprint_bytes(pid: int) -> int:
    # macOS physical footprint (what Activity Monitor shows as "Memory"), incl. GPU memory.
    r = subprocess.run(["footprint", "-f", "bytes", "--noCategories", "-p", str(pid)],
                       capture_output=True, text=True)
    m = re.search(r"phys_footprint:\s+(\d+) B", r.stdout)
    return int(m.group(1)) if m else 0


class MemorySampler(threading.Thread):
    """Samples the Ollama model process's memory while a request runs; keeps the peak.

    Ollama's own /api/ps under-reports memory (1.1 GB for gemma4:12b, see issue #7),
    so memory is measured from the outside with macOS `footprint`.
    """

    def __init__(self, interval: float = 2.0):
        super().__init__(daemon=True)
        self.interval, self.peak, self._halt = interval, 0, threading.Event()

    def run(self) -> None:
        while not self._halt.is_set():
            self.peak = max(self.peak, sum(_footprint_bytes(p) for p in _runner_pids()))
            self._halt.wait(self.interval)

    def stop(self) -> int | None:
        self._halt.set()
        self.join()
        self.peak = max(self.peak, sum(_footprint_bytes(p) for p in _runner_pids()))
        return self.peak or None


def run_ollama(cfg: dict, content: str) -> dict:
    sampler = MemorySampler()
    sampler.start()
    try:
        r = _ollama("/api/chat", {
            "model": cfg["model"],
            "messages": [{"role": "user", "content": content}],
            "think": cfg["think"],
            "stream": False,
            "options": {"num_ctx": cfg["num_ctx"], "num_predict": cfg["num_predict"],
                        "seed": cfg["seed"]},
        })
    finally:
        peak = sampler.stop()
    if r.get("done_reason") != "stop":
        raise RuntimeError(f"done_reason {r.get('done_reason')}")
    if r.get("prompt_eval_count", 0) >= cfg["num_ctx"]:
        raise RuntimeError("input filled the context window (possible truncation)")
    loaded = next((m for m in _ollama("/api/ps").get("models", [])
                   if m.get("name") == cfg["model"]), {})
    return {
        "summary": r["message"]["content"],
        "thinking": r["message"].get("thinking"),
        "model_returned": r.get("model"),
        "model_digest": loaded.get("digest"),
        "input_tokens": r.get("prompt_eval_count"),
        "output_tokens": r.get("eval_count"),  # includes thinking tokens
        "reasoning_tokens": None,
        "stop_reason": r.get("done_reason"),
        "ollama_total_seconds": r.get("total_duration", 0) / 1e9,
        "peak_memory_bytes": peak,
        "memory_method": "max macOS phys_footprint of the Ollama model process, sampled every 2 s",
    }


RUNNERS = {"openai": run_openai, "anthropic": run_anthropic, "ollama": run_ollama}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", choices=MODELS)
    ap.add_argument("--only", help="only files whose path (relative to raw_text) starts with this")
    ap.add_argument("--limit", type=int, help="stop after this many documents")
    ap.add_argument("--force", action="store_true", help="overwrite existing summaries")
    args = ap.parse_args()

    load_env()
    cfg = MODELS[args.model]
    prompt = PROMPT_FILE.read_text().strip()
    prompt_sha = hashlib.sha256(prompt.encode()).hexdigest()[:12]

    docs = [p for p in sorted(TEXT.rglob("*.txt"))
            if not args.only or p.relative_to(TEXT).as_posix().startswith(args.only)]
    if args.limit:
        docs = docs[: args.limit]

    out = ROOT / cfg["out"]
    log = out / "summary_log.tsv"
    out.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text("utc\tmodel\tfile\tstatus\tseconds\tin_tok\tout_tok\twords\n")
    print(f"{args.model}: {len(docs)} documents -> {cfg['out']}, prompt {prompt_sha}")

    for i, src in enumerate(docs, 1):
        rel = src.relative_to(TEXT)
        dst = out / rel.with_suffix(".json")
        if dst.exists() and not args.force:
            print(f"[{i}/{len(docs)}] skip  {rel}")
            continue
        text = src.read_text()
        t = time.perf_counter()
        try:
            res = RUNNERS[cfg["backend"]](cfg, build_input(prompt, text))
            status = "ok"
        except Exception as e:
            res, status = {}, f"error: {type(e).__name__}: {str(e)[:200]}"
        secs = time.perf_counter() - t
        words = len(res.get("summary", "").split())
        if status == "ok":
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps({
                "file": rel.as_posix(),
                "model_key": args.model,
                "settings": cfg,
                "prompt": prompt,
                "prompt_sha256_12": prompt_sha,
                "input_sha256_12": hashlib.sha256(text.encode()).hexdigest()[:12],
                "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "wall_seconds": round(secs, 2),
                "word_count": words,
                **res,
            }, ensure_ascii=False, indent=2))
        with log.open("a") as fh:
            fh.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}\t{args.model}\t"
                     f"{rel}\t{status}\t{secs:.1f}\t{res.get('input_tokens', '')}\t"
                     f"{res.get('output_tokens', '')}\t{words}\n")
        print(f"[{i}/{len(docs)}] {status[:70]:5} {secs:7.1f}s {words:4}w  {rel}")


if __name__ == "__main__":
    main()
