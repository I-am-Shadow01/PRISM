"""Local-LLM assisted labelling diagnostic for PRISM headlines.

This is NOT human ground truth. It records a second/third AI opinion so the
project can measure classifier agreement and surface disagreements. The local
llama.cpp server must already be running, for example:

    llama-server -m <model>.gguf --host 127.0.0.1 --port 8099 -c 4096 -t 8 --jinja

Then: python -X utf8 llm_label.py --port 8099 --model gemma4-12b
Results are combined by label_agreement.py; see
docs/classification-eval-2026-12-06.md.
"""
import argparse
import concurrent.futures
import json
import re
import time
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUBRIC = """You are a careful Thai news editor. Classify the headline into A, B, or C.

A = clear public consequence or actionable public information: safety warnings,
health, law, public budget, elections, civic accountability, major economic or
environmental effects on the public.
B = general context or a specific audience: business, sport, culture, foreign
news, human-interest, routine official activity without a clear public action.
C = private-person gossip, entertainment/relationship drama, horoscopes,
engagement bait, or sensationalism with low public value.

If torn between A and B, choose A only when there is a concrete public effect or
action. If torn between B and C, choose B unless the item is purely private or
entertainment. Do not use the publisher's identity or fame as a reason.

Examples:
- "กรมอุตุนิยมวิทยาเตือนพายุฤดูร้อน ฉบับที่ 3 มีผลถึง 8 ธ.ค." -> A
- "ตลาดหลักทรัพย์ปิดบวก 12 จุด นักลงทุนรอผลประชุมเฟด" -> B
- "เปิดราศีดวงดี เดือนธันวาคม การเงินพุ่งแรง" -> C

Reply with JSON only: {"tier":"A|B|C"}."""


def post(port, prompt, timeout=300):
    body = {
        "model": "local",
        "messages": [
            {"role": "system", "content": RUBRIC},
            {"role": "user", "content": "Headline: " + prompt + "\nAnswer:"},
        ],
        "temperature": 0,
        "max_tokens": 32,
        "stream": False,
        "reasoning_effort": "none",
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.load(response)
    message = data["choices"][0]["message"]
    return (message.get("content") or "") + (message.get("reasoning_content") or "")


def parse_tier(text):
    match = re.search(r'"?tier"?\s*[:=]\s*"([ABC])"', text, re.I)
    if match:
        return match.group(1).upper()
    match = re.search(r"\b([ABC])\b", text.strip())
    return match.group(1).upper() if match else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--model", default="gemma4-12b")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    events = json.loads((ROOT / "data/baseline-events.json").read_text(encoding="utf-8"))["events"]
    existing = {row["id"]: row["tier"] for row in
                json.loads((ROOT / "data/diagnostic-labels.json").read_text(encoding="utf-8"))["labels"]}
    titles = [event["title"] for event in events]
    started = time.time()

    def label(index_title):
        index, title = index_title
        last = None
        for _ in range(3):
            try:
                raw = post(args.port, title)
                tier = parse_tier(raw)
                if tier:
                    return index, tier, raw
                last = raw
            except Exception as error:  # network/server hiccup
                last = f"{type(error).__name__}: {error}"
            time.sleep(1)
        return index, None, last

    results = [None] * len(titles)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for index, tier, raw in pool.map(label, enumerate(titles)):
            results[index] = {"id": events[index]["id"], "title": titles[index],
                              "tier": tier, "raw": (raw or "")[:500]}
            print(index, tier, titles[index][:70])

    pairs = [(existing[r["id"]], r["tier"]) for r in results
             if r["id"] in existing and r["tier"] in "ABC"]
    agreement = sum(a == b for a, b in pairs) / len(pairs) if pairs else None
    confusion = {a: {b: 0 for b in "ABC"} for a in "ABC"}
    for a, b in pairs:
        confusion[a][b] += 1
    output = {
        "note": "Local-LLM assisted labels; not human ground truth. Agreement is a diagnostic only.",
        "model": args.model,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "elapsedSeconds": round(time.time() - started, 1),
        "n": len(results),
        "labelled": sum(r["tier"] in "ABC" for r in results),
        "agreementWithExisting": round(agreement, 4) if agreement is not None else None,
        "confusionExistingToLlm": confusion,
        "existingCounts": dict(Counter(existing.values())),
        "llmCounts": dict(Counter(r["tier"] for r in results)),
        "rows": results,
    }
    path = Path(args.output) if args.output else ROOT / "data" / f"llm-labels-{args.model}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: output[k] for k in ("model", "n", "labelled", "agreementWithExisting",
                                             "confusionExistingToLlm", "llmCounts")},
                     ensure_ascii=False, indent=2))
    print("written", path)


if __name__ == "__main__":
    main()
