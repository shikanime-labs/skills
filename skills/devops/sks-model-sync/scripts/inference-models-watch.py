#!/usr/bin/env python3
"""Change-detector for the inference-model-watch cron.

Prints the sorted list of provider model IDs (OpenRouter catalog, families
routed by apps/inference) so the cron engine skips the agent run when the
catalog is unchanged. Deterministic output: no timestamps, no ordering drift.
"""
import json
import os
import sys
import urllib.request

URL = "https://openrouter.ai/api/v1/models"
FAMILIES = (
    "qwen/",
    "z-ai/",
    "google/gemini-",
    "openai/gpt-",
    "deepseek/",
    "mistralai/mistral-large",
)
STATE = os.path.expanduser("~/.hermes/cron/state/inference-watch/snapshot.txt")


def fetch():
    req = urllib.request.Request(
        URL, headers={"User-Agent": "automata-inference-watch/1.0"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)["data"]
    ids = sorted(
        {
            m["id"]
            for m in data
            if m["id"].startswith(FAMILIES) and ":" not in m["id"]
        }
    )
    if not ids:
        raise RuntimeError("catalog empty")
    return "\n".join(ids)


def main():
    try:
        out = fetch()
    except Exception:
        # Network blip: replay the last snapshot so a transient failure
        # never looks like the whole catalog vanished.
        try:
            with open(STATE) as f:
                print(f.read())
        except OSError:
            sys.exit(1)
        return
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        f.write(out)
    print(out)


if __name__ == "__main__":
    main()
