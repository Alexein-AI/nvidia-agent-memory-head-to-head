#!/usr/bin/env python3
"""Checks every published figure from the files in this repository.

    python3 scripts/check.py                          # accuracy, paired tests and token totals, offline
    python3 scripts/check.py --nvidia PATH            # also grades every answer again with NVIDIA's grader

PATH is NVIDIA's examples/tools/agent-memory-benchmark folder at revision d21c6813. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RESULTS = json.loads((HERE / "results.json").read_text())

# The paired comparisons the blog post reports: (one run, the other run).
PAIRS = [
    ("runs/corpus-a/alexein_nemotron-3-ultra", "runs/corpus-a/nvidia-agentic-rag_nemotron-3-ultra"),
    ("runs/corpus-a/alexein_gpt-4o", "runs/corpus-a/nvidia-agentic-rag_gpt-4o"),
    ("runs/corpus-a/alexein_nemotron-3-ultra", "nvidia-published/corpus-a/nvidia-agentic-rag_nemotron-3-ultra"),
    ("runs/corpus-a/alexein_nemotron-3-ultra", "nvidia-published/corpus-a/nvidia-self-model_nemotron-3-ultra"),
    ("runs/corpus-a/alexein_gpt-4o", "nvidia-published/corpus-a/nvidia-self-model_nemotron-3-ultra"),
    ("runs/corpus-b/alexein_nemotron-3-ultra", "runs/corpus-b/nvidia-agentic-rag_nemotron-3-ultra"),
    ("runs/corpus-b/alexein_gpt-4o", "runs/corpus-b/nvidia-agentic-rag_gpt-4o"),
]


def jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def verdicts(run: str) -> dict[str, bool]:
    return {v["question_id"]: bool(v["correct"]) for v in jsonl(HERE / run / "verdicts.jsonl")}


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> tuple[int, int, float]:
    """Exact two-sided McNemar test on the questions where the two runs disagree."""
    only_a = sum(1 for q in a if a[q] and not b[q])
    only_b = sum(1 for q in a if b[q] and not a[q])
    n = only_a + only_b
    if n == 0:
        return 0, 0, 1.0
    tail = sum(math.comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2**n
    return only_a, only_b, min(1.0, 2 * tail)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nvidia", type=Path, help="NVIDIA's agent-memory-benchmark folder, to grade every answer again")
    args = ap.parse_args()
    bad = 0

    print("Accuracy and tokens, recomputed from each run's files")
    for r in RESULTS:
        v = jsonl(HERE / r["path"] / "verdicts.jsonl")
        t = json.loads((HERE / r["path"] / "tokens.json").read_text())
        right = sum(1 for x in v if x["correct"])
        ing = sum(p["tokens"] for p in t["ingestion"])
        ans = sum(p["tokens"] for p in t["answering"])
        ok = (right, len(v), ing, ans) == (r["right"], r["questions"], r["ingestion_tokens"], r["answering_tokens"])
        bad += not ok
        print(f"  {'ok ' if ok else 'BAD'} {r['path']:<62} {right}/{len(v)} = {100 * right / len(v):.1f}%  "
              f"ingestion {ing:,}  answering {ans:,} ({ans / len(v):,.0f} a question)")

    print("\nPaired tests (exact McNemar)")
    for a, b in PAIRS:
        only_a, only_b, p = mcnemar(verdicts(a), verdicts(b))
        print(f"  {a.split('/')[-1]} vs {b.split('/')[-1]} ({a.split('/')[-2]}): only the first right {only_a}, "
              f"only the second {only_b}, p = {p:.2g}")

    if args.nvidia:
        sys.path.insert(0, str(args.nvidia))
        from bench.grader import grade, is_answered  # NVIDIA's grader, unmodified

        print("\nEvery answer graded again with NVIDIA's grader")
        for r in RESULTS:
            corpus = r["corpus"].lower()
            gold = {g["id"]: g for g in jsonl(args.nvidia / f"corpus_{corpus}/questions/answers.jsonl")}
            answers = {a["id"]: a for a in jsonl(HERE / r["path"] / "answers.jsonl")}
            ours = verdicts(r["path"])
            differ = 0
            for qid, was in ours.items():
                row = answers.get(qid)
                v = grade(qid, str((row or {}).get("answer", "")), (row or {}).get("source_ids"), gold[qid],
                          answered=is_answered(row))
                differ += bool(v.correct) != was
            bad += differ > 0
            print(f"  {'ok ' if not differ else 'BAD'} {r['path']:<62} {len(ours)} graded, {differ} differ")

    print("\nall checks passed" if not bad else f"\n{bad} checks failed")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
