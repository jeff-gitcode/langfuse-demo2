"""Small CLI wrapper around the HR admin assistant."""

from __future__ import annotations

import argparse
import json

from .app import run_target
from .run_context import SessionState


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a deterministic HR admin assistant query.")
    parser.add_argument("query", nargs="?", help="Query text, for example: What time is the shuttle from R&D Park to Headquarters tomorrow?")
    parser.add_argument("--turns", help="Multiple turns separated by '||' for multi-turn demos")
    parser.add_argument("--variant", choices=("fixed", "baseline"), default=None)
    parser.add_argument("--fault", default=None, help="Optional demo fault name")
    parser.add_argument("--json", action="store_true", help="Print the full trace as JSON")
    args = parser.parse_args(argv)

    turns = [t.strip() for t in args.turns.split("||")] if args.turns else [args.query or ""]
    session = SessionState()
    outputs = [run_target(turn, fault=args.fault, session=session, variant=args.variant) for turn in turns]
    output = outputs[-1]
    if args.json:
        print(json.dumps({
            "answer": output.answer,
            "intent": output.intent,
            "slots": output.slots,
            "tools_called": list(output.tools_called),
            "run_id": output.run_id,
            "trace_id": output.trace_id,
            "trace": [
                {"name": step.name, "input": step.input, "output": step.output, "metadata": step.metadata}
                for step in output.trace
            ],
        }, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({
            "answer": output.answer,
            "tools_called": list(output.tools_called),
            "run_id": output.run_id,
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
