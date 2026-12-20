"""Command line: ask, eval, serve."""

from __future__ import annotations

import argparse

from .llm import llm_available


def main() -> None:
    p = argparse.ArgumentParser(prog="policy-assistant")
    sub = p.add_subparsers(dest="cmd", required=True)
    ask = sub.add_parser("ask", help="Ask a question")
    ask.add_argument("question")
    ask.add_argument("--role", choices=["employee", "manager", "hr"], default="employee")
    ask.add_argument("--offline", action="store_true", help="Do not call Claude")
    ev = sub.add_parser("eval", help="Measure retrieval and answers; writes evals/report.json")
    ev.add_argument("--llm", action="store_true", help="Also evaluate the Claude agent (uses the API)")
    srv = sub.add_parser("serve", help="Start the API and web app")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8000)
    args = p.parse_args()

    if args.cmd == "ask":
        from .agent import answer
        from .index import PolicyIndex

        a = answer(args.question, args.role, PolicyIndex(), use_llm=llm_available() and not args.offline)
        print(f"[{a.engine}] {a.text}\n")
        for c in a.citations:
            print(f"  [{c.n}] {c.heading} ({c.chunk_id})")
        for s in a.trace:
            print(f"  - {s.action}: {s.detail}")
    elif args.cmd == "eval":
        from .evals import REPORT, run

        report = run(use_llm=args.llm)
        print(f"{'mode':<15}{'recall@1':>10}{'recall@5':>10}{'mrr':>8}")
        for mode, m in report["retrieval"].items():
            print(f"{mode:<15}{m['recall@1']:>10}{m['recall@5']:>10}{m['mrr']:>8}")
        for engine, m in report["answers"].items():
            print(f"\n{engine}: cited correct source {m['cited_correct_source']:.0%}, "
                  f"declined out-of-scope {m['declined_out_of_scope']:.0%}, access leaks {m['access_leaks']}, "
                  f"median {m['median_latency_ms']} ms")
        print(f"\nWrote {REPORT}")
    elif args.cmd == "serve":
        import uvicorn

        uvicorn.run("policy_assistant.api:app_factory", factory=True, host=args.host, port=args.port)
