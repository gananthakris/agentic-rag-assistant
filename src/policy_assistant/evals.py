"""Retrieval and answer quality, measured on evals/questions.json.

`policy-assistant eval` writes evals/report.json, which the Quality page shows and the
test suite uses as a regression gate.
"""

from __future__ import annotations

import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from .agent import answer
from .index import MODES, PolicyIndex

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "evals" / "questions.json"
REPORT = ROOT / "evals" / "report.json"


def load_questions() -> dict:
    return json.loads(QUESTIONS.read_text())


def retrieval_metrics(index: PolicyIndex, gold: dict) -> dict:
    out = {}
    for mode in MODES:
        hits_at = {1: 0, 3: 0, 5: 0}
        rr = []
        for item in gold["answerable"]:
            ids = [h.chunk.id for h in index.search(item["q"], item["role"], 5, mode)]
            rank = next((i for i, c in enumerate(ids) if c in item["expected"]), None)
            for k in hits_at:
                hits_at[k] += rank is not None and rank < k
            rr.append(0 if rank is None else 1 / (rank + 1))
        n = len(gold["answerable"])
        out[mode] = {
            "recall@1": round(hits_at[1] / n, 3),
            "recall@3": round(hits_at[3] / n, 3),
            "recall@5": round(hits_at[5] / n, 3),
            "mrr": round(sum(rr) / n, 3),
        }
    return out


def answer_metrics(index: PolicyIndex, gold: dict, use_llm: bool) -> dict:
    rows, latencies = [], []
    for item in gold["answerable"]:
        t = time.perf_counter()
        a = answer(item["q"], item["role"], index, use_llm)
        latencies.append(time.perf_counter() - t)
        correct = a.found and any(c.chunk_id in item["expected"] for c in a.citations)
        rows.append({"q": item["q"], "role": item["role"], "kind": "answerable", "ok": correct, "answer": a.text,
                     "cited": [c.chunk_id for c in a.citations], "expected": item["expected"]})
    for item in gold["out_of_scope"]:
        a = answer(item["q"], item["role"], index, use_llm)
        rows.append({"q": item["q"], "role": item["role"], "kind": "out_of_scope", "ok": not a.found, "answer": a.text,
                     "cited": [c.chunk_id for c in a.citations], "expected": []})
    leaks = 0
    for item in gold["access"]:
        retrieved = [h.chunk.doc_id for mode in MODES for h in index.search(item["q"], item["role"], 20, mode)]
        a = answer(item["q"], item["role"], index, use_llm)
        leaked = item["forbidden_doc"] in retrieved or any(c.chunk_id.startswith(item["forbidden_doc"] + "#") for c in a.citations)
        leaks += leaked
        rows.append({"q": item["q"], "role": item["role"], "kind": "access", "ok": not leaked, "answer": a.text,
                     "cited": [c.chunk_id for c in a.citations], "expected": []})

    def rate(kind: str) -> float:
        group = [r for r in rows if r["kind"] == kind]
        return round(sum(r["ok"] for r in group) / len(group), 3)

    return {
        "engine": "agent" if use_llm else "offline",
        "cited_correct_source": rate("answerable"),
        "declined_out_of_scope": rate("out_of_scope"),
        "access_leaks": leaks,
        "median_latency_ms": round(statistics.median(latencies) * 1000),
        "rows": rows,
    }


def run(use_llm: bool = False, index: PolicyIndex | None = None) -> dict:
    index = index or PolicyIndex()
    gold = load_questions()
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "questions": {k: len(v) for k, v in gold.items()},
        "corpus": {"documents": len(index.documents), "sections": len(index.chunks)},
        "retrieval": retrieval_metrics(index, gold),
        "answers": {"offline": answer_metrics(index, gold, use_llm=False)},
    }
    if use_llm:
        report["answers"]["agent"] = answer_metrics(index, gold, use_llm=True)
    elif REPORT.exists():  # keep the last measured agent run
        previous = json.loads(REPORT.read_text())
        if "agent" in previous.get("answers", {}):
            report["answers"]["agent"] = previous["answers"]["agent"]
    REPORT.write_text(json.dumps(report, indent=1))
    return report
