"""Summarise every document in the corpus with one model.

Inputs (setup decided 2026-12-09):

    Astra and Sonnet  -> the ORIGINAL document: PDF and images as files; HTML and
                         Word as their PDF rendering from src/render_pdf.py
    Gemma (local)     -> the extracted text in data/raw_text/ (src/extract_text.py)

Output folders (1:1 with data/raw_text/: <folder>/<category>/<stem>.json):

    gpt-6.2-astra-high  -> src/target/                         reference ("source truth")
    claude-sonnet-5-5   -> src/sonnet/                         target to beat
    gemma4-12b          -> src/experiments/summarization/gemma/  local model under test
    claude-sonnet-5-5-extracted -> src/experiments/summarization/sonnet_extracted/
                           control: Sonnet on the extracted text instead of the original
    gpt-6.2-astra-high-extracted -> src/experiments/summarization/astra_extracted/
                           control: the reference model on the extracted text

The outputs are git-ignored: summaries reproduce document content. Each JSON holds
the summary plus model ID, settings, prompt, date, tokens, time and word count.

All models get the same prompt, except the tactic variants (gemma4-12b-detailed,
gemma4-12b-facts), which name their own prompt files in MODELS. Documents are listed from data/raw_text/, which
is 1:1 with data/raw/.

    uv run python src/summarize.py gemma4-12b --limit 3
    uv run python src/summarize.py claude-sonnet-5-5 --only health/
    uv run python src/summarize.py gpt-6.2-astra-high

API keys are read from .env (OPENAI_API_KEY, ANTHROPIC_API_KEY). Existing
outputs are skipped unless --force is given. A run log is appended to
summary_log.tsv in the model's output folder.
"""

import argparse
import base64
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
RAW = ROOT / "data" / "raw"
RAW_PDF = ROOT / "data" / "raw_pdf"
NATIVE = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
          ".png": "image/png"}
PROMPT_FILE = ROOT / "src" / "summarization_prompt.md"
OLLAMA = "http://localhost:11434"

# Settings decided 2026-12-09: provider default temperature, reasoning/thinking on
# for every model, output limits high enough that reasoning never truncates the summary.
MODELS = {
    "gpt-6.2-astra-high": {
        "backend": "openai", "model": "gpt-6.2-astra", "out": "src/target", "input": "original",
        "reasoning_effort": "high", "max_output_tokens": 32000,
    },
    "claude-sonnet-5-5": {
        # Adaptive thinking is on by default on Sonnet 5.5; sent explicitly for the record.
        # No server-side refusal fallback: a refusal is logged, never answered by another model.
        "backend": "anthropic", "model": "claude-sonnet-5-5", "out": "src/sonnet",
        "input": "original",
        "thinking": "adaptive", "effort": "high", "max_tokens": 32000,
    },
    "gpt-6.2-astra-high-extracted": {
        # Control (#24): the reference model itself on the extracted text. Judged against its
        # own summary of the original, so the difference is the input (plus run-to-run variation).
        "backend": "openai", "model": "gpt-6.2-astra",
        "out": "src/experiments/summarization/astra_extracted", "input": "extracted",
        "reasoning_effort": "high", "max_output_tokens": 32000,
    },
    "claude-sonnet-5-5-extracted": {
        # Control (#24): Sonnet with the same settings, but on the extracted text that the
        # local models read. Separates extraction errors from model errors.
        "backend": "anthropic", "model": "claude-sonnet-5-5",
        "out": "src/experiments/summarization/sonnet_extracted", "input": "extracted",
        "thinking": "adaptive", "effort": "high", "max_tokens": 32000,
    },
    "gemma4-12b": {
        "backend": "ollama", "model": "gemma4:12b", "out": "src/experiments/summarization/gemma",
        "input": "extracted",
        "think": True, "num_ctx": 32768, "num_predict": 16384, "seed": 42,
    },
    # Tactics on Gemma (#27). Same model and settings as the baseline above.
    "gemma4-12b-detailed": {
        # One call. The baseline prompt plus: include every amount, date and deadline, use the room.
        "backend": "ollama", "model": "gemma4:12b",
        "out": "src/experiments/summarization/gemma_detailed", "input": "extracted",
        "prompt_file": "src/summarization_prompt_detailed.md",
        "think": True, "num_ctx": 32768, "num_predict": 16384, "seed": 42,
    },
    "gemma4-12b-facts": {
        # Two calls. First a list of the facts in the document, then the summary from the
        # document plus that list.
        "backend": "ollama", "model": "gemma4:12b",
        "out": "src/experiments/summarization/gemma_facts", "input": "extracted",
        "facts_prompt_file": "src/facts_prompt.md",
        "prompt_file": "src/summarization_prompt_with_facts.md",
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


def original_file(rel_txt: Path) -> Path:
    """The original document for a raw_text file, or its PDF rendering for HTML/Word."""
    stem = (RAW / rel_txt).with_suffix("")
    matches = [p for p in stem.parent.glob(stem.name + ".*") if p.suffix.lower() != ".md"]
    if len(matches) != 1:
        raise RuntimeError(f"expected one original for {rel_txt}, found {matches}")
    src = matches[0]
    if src.suffix.lower() in NATIVE:
        return src
    pdf = (RAW_PDF / rel_txt).with_suffix(".pdf")
    if not pdf.exists():
        raise RuntimeError(f"no PDF rendering for {src.name}: run src/render_pdf.py")
    return pdf


def file_bytes(doc: Path) -> bytes:
    """The document's bytes, with anything before the %PDF header dropped.

    Some PDFs start with a UTF-8 byte-order mark before %PDF. PDF viewers ignore it,
    but the Anthropic API rejects the file. The original on disk is not changed.
    """
    data = doc.read_bytes()
    if doc.suffix.lower() == ".pdf":
        start = data.find(b"%PDF", 0, 1024)
        if start > 0:
            data = data[start:]
    return data


def run_openai(cfg: dict, prompt: str, doc: Path) -> dict:
    from openai import OpenAI
    client = OpenAI(max_retries=5, timeout=1800)
    if cfg["input"] == "extracted":
        # Same text and layout as the local models get (see run_ollama).
        content = [{"type": "input_text", "text": f"<dokument>\n{doc.read_text()}\n</dokument>\n\n{prompt}"}]
    else:
        media = NATIVE[doc.suffix.lower()]
        b64 = base64.b64encode(file_bytes(doc)).decode()
        if media == "application/pdf":
            part = {"type": "input_file", "filename": doc.name,
                    "file_data": f"data:{media};base64,{b64}"}
        else:
            part = {"type": "input_image", "image_url": f"data:{media};base64,{b64}",
                    "detail": "high"}
        content = [part, {"type": "input_text", "text": prompt}]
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


def run_anthropic(cfg: dict, prompt: str, doc: Path) -> dict:
    import anthropic
    client = anthropic.Anthropic(max_retries=5)
    if cfg["input"] == "extracted":
        # Same text and layout as the local models get (see run_ollama).
        content = [{"type": "text", "text": f"<dokument>\n{doc.read_text()}\n</dokument>\n\n{prompt}"}]
    else:
        media = NATIVE[doc.suffix.lower()]
        source = {"type": "base64", "media_type": media,
                  "data": base64.b64encode(file_bytes(doc)).decode()}
        block = {"type": "document" if media == "application/pdf" else "image", "source": source}
        content = [block, {"type": "text", "text": prompt}]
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


def _ollama_chat(cfg: dict, content: str) -> dict:
    r = _ollama("/api/chat", {
        "model": cfg["model"],
        "messages": [{"role": "user", "content": content}],
        "think": cfg["think"],
        "stream": False,
        "options": {"num_ctx": cfg["num_ctx"], "num_predict": cfg["num_predict"],
                    "seed": cfg["seed"]},
    })
    if r.get("done_reason") != "stop":
        raise RuntimeError(f"done_reason {r.get('done_reason')}")
    if r.get("prompt_eval_count", 0) >= cfg["num_ctx"]:
        raise RuntimeError("input filled the context window (possible truncation)")
    return r


def run_ollama(cfg: dict, prompt: str, doc: Path) -> dict:
    # Same order as for the APIs: document first, then the instruction.
    document = f"<dokument>\n{doc.read_text()}\n</dokument>"
    facts = None
    sampler = MemorySampler()
    sampler.start()
    try:
        if cfg.get("facts_prompt_file"):
            # Step 1: list the facts. Step 2 gets the document, the list and the prompt.
            facts_prompt = (ROOT / cfg["facts_prompt_file"]).read_text().strip()
            facts = _ollama_chat(cfg, f"{document}\n\n{facts_prompt}")
            content = (f"{document}\n\n<fakta>\n{facts['message']['content'].strip()}\n</fakta>"
                       f"\n\n{prompt}")
        else:
            content = f"{document}\n\n{prompt}"
        r = _ollama_chat(cfg, content)
    finally:
        peak = sampler.stop()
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
        **({"facts": facts["message"]["content"],
            "facts_prompt": (ROOT / cfg["facts_prompt_file"]).read_text().strip(),
            "facts_input_tokens": facts.get("prompt_eval_count"),
            "facts_output_tokens": facts.get("eval_count"),
            "facts_seconds": facts.get("total_duration", 0) / 1e9} if facts else {}),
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
    prompt = (ROOT / cfg["prompt_file"] if cfg.get("prompt_file") else PROMPT_FILE).read_text().strip()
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
        t = time.perf_counter()
        doc = None
        try:
            doc = src if cfg["input"] == "extracted" else original_file(rel)
            res = RUNNERS[cfg["backend"]](cfg, prompt, doc)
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
                "input_file": doc.relative_to(ROOT).as_posix(),
                "input_sha256_12": hashlib.sha256(doc.read_bytes()).hexdigest()[:12],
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
