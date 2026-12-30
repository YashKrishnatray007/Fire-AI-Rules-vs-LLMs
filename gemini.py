"""Opt-in only. Preserve raw evidence and resume completed requests."""

import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from project_b.quality import KINDS

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
CACHE = Path("evidence")
SNAPSHOT = None


def ask(prompt, tag, live):
    if not re.fullmatch("[a-zA-Z0-9.-]+", MODEL):
        raise ValueError("Invalid model")
    path = CACHE / (
        hashlib.sha256((MODEL + tag + prompt).encode()).hexdigest() + ".json"
    )
    if SNAPSHOT is not None and not live:
        return SNAPSHOT.get(path.stem)
    if tag != "cli" and path.exists():
        return json.loads(path.read_text())
    if not live:
        return None
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Set GEMINI_API_KEY locally before --live")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    body = dict(
        contents=[dict(parts=[dict(text=prompt)])],
        generationConfig=dict(responseMimeType="application/json", temperature=0),
    )
    req = Request(
        url,
        json.dumps(body).encode(),
        {"x-goog-api-key": key, "Content-Type": "application/json"},
    )
    time.sleep(float(os.getenv("GEMINI_INTERVAL", "15")))
    start = time.perf_counter()
    for attempt in range(4):
        try:
            with urlopen(req, timeout=120) as response:
                raw = json.load(response)
            break
        except HTTPError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(10 * 2**attempt)
    elapsed = time.perf_counter() - start
    try:
        answer = json.loads(raw["candidates"][0]["content"]["parts"][-1]["text"])
    except (KeyError, IndexError, ValueError, TypeError):
        answer = None
    result = dict(
        model=MODEL,
        tag=tag,
        seconds=elapsed,
        retries=attempt,
        usage=raw.get("usageMetadata"),
        answer=answer,
    )
    # Only retain indices and reason presence from 311 reviews. Avoid caching quotations.
    if (tag.startswith("group") or tag == "clean") and isinstance(answer, dict):
        result["answer"] = {
            str(index): {
                **{
                    k: v
                    for k, v in entry.items()
                    if k in KINDS
                    and isinstance(v, list)
                    and all(type(i) == int for i in v)
                },
                "reasons": bool(entry.get("reasons")),
            }
            for index, entry in answer.items()
            if index in ("0", "1", "2") and isinstance(entry, dict)
        }
    if tag == "cli":
        return result
    CACHE.mkdir(exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2))
    temp.replace(path)
    return result


if __name__ == "__main__":
    from project_a.llm import compile_policy

    compile_policy()
