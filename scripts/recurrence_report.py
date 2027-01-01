#!/usr/bin/env python3
"""Recurrence / bad-case report over exported snapshots or Langfuse traces.

Offline mode consumes flywheel/regression exports (JSON). `--langfuse` reads the
Langfuse public API traces/scores over a date window (requires LANGFUSE_* keys).
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


def _parse_ts(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _in_window(ts: str, since: str | None, until: str | None) -> bool:
    parsed = _parse_ts(ts)
    if parsed is None:
        return since is None and until is None
    if since and parsed.date().isoformat() < since:
        return False
    if until and parsed.date().isoformat() > until:
        return False
    return True


def _load_export(path: str, since: str | None, until: str | None) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ts = data.get("timestamp") or datetime.now(timezone.utc).isoformat()
    rows = []
    for item in data.get("scenarios", []):
        judge = item.get("judge") or {}
        passed = item.get("passed") if "passed" in item else judge.get("passed")
        attribution = item.get("attribution") or {}
        cause = attribution.get("root_cause") if attribution else item.get("root_cause")
        rows.append(
            {
                "id": item.get("id"),
                "passed": bool(passed),
                "root_cause": cause if cause not in (None, "none") else None,
            }
        )
    return {
        "source": path,
        "timestamp": ts,
        "in_window": _in_window(ts, since, until),
        "rows": rows,
    }


def _load_langfuse(since: str | None, until: str | None) -> dict:
    from flywheel.config import get_settings

    settings = get_settings()
    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        raise RuntimeError("LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY required for --langfuse")
    if not since or not until:
        raise RuntimeError("--since and --until (YYYY-MM-DD) are required for --langfuse")
    token = base64.b64encode(
        f"{settings.langfuse_public_key}:{settings.langfuse_secret_key}".encode()
    ).decode()
    rows = []
    page = 1
    while page <= 50:
        query = urllib.parse.urlencode(
            {
                "fromTimestamp": f"{since}T00:00:00Z",
                "toTimestamp": f"{until}T23:59:59Z",
                "limit": 100,
                "page": page,
            }
        )
        request = urllib.request.Request(
            f"{settings.langfuse_base_url.rstrip('/')}/api/public/traces?{query}",
            headers={"Authorization": f"Basic {token}"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        traces = payload.get("data", [])
        for trace in traces:
            scores = {score.get("name"): score.get("value") for score in trace.get("scores", [])}
            passed = scores.get("pass")
            if passed is None:
                faith = scores.get("faithfulness")
                intent = scores.get("intent_accuracy")
                passed = bool(faith is not None and intent is not None and faith >= 4 and intent >= 4)
            metadata = trace.get("metadata") or {}
            cause = metadata.get("root_cause") if isinstance(metadata, dict) else None
            rows.append(
                {
                    "id": trace.get("id"),
                    "passed": bool(passed and float(passed) >= 1),
                    "root_cause": cause if cause not in (None, "none") else None,
                }
            )
        if len(traces) < 100:
            break
        page += 1
    return {
        "source": "langfuse",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "in_window": True,
        "rows": rows,
    }


def _snapshot_metrics(snapshot: dict) -> dict:
    rows = snapshot["rows"]
    total = len(rows)
    passed = sum(1 for row in rows if row["passed"])
    failed = total - passed
    causes: dict[str, int] = {}
    for row in rows:
        if not row["passed"] and row["root_cause"]:
            causes[row["root_cause"]] = causes.get(row["root_cause"], 0) + 1
    return {
        "source": snapshot["source"],
        "timestamp": snapshot["timestamp"],
        "total": total,
        "passed": passed,
        "failed": failed,
        "bad_case_rate": round(failed / total, 4) if total else None,
        "root_cause_counts": causes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Recurrence / bad-case report.")
    parser.add_argument("--from-export", nargs="*", default=[], help="Flywheel/regression export JSONs")
    parser.add_argument("--langfuse", action="store_true", help="Read traces/scores from Langfuse API")
    parser.add_argument("--since", default=None, help="YYYY-MM-DD inclusive")
    parser.add_argument("--until", default=None, help="YYYY-MM-DD inclusive")
    parser.add_argument("--out", default="results/recurrence/report.json")
    args = parser.parse_args()

    if not args.from_export and not args.langfuse:
        parser.error("provide --from-export and/or --langfuse")

    snapshots = []
    for path in args.from_export:
        snapshot = _load_export(path, args.since, args.until)
        if snapshot["in_window"]:
            snapshots.append(snapshot)
    if args.langfuse:
        snapshots.append(_load_langfuse(args.since, args.until))
    snapshots.sort(key=lambda s: _parse_ts(s["timestamp"]) or datetime.min.replace(tzinfo=timezone.utc))

    per_snapshot = [_snapshot_metrics(s) for s in snapshots]
    totals = {
        "snapshots": len(per_snapshot),
        "total": sum(m["total"] for m in per_snapshot),
        "passed": sum(m["passed"] for m in per_snapshot),
        "failed": sum(m["failed"] for m in per_snapshot),
    }
    totals["bad_case_rate"] = round(totals["failed"] / totals["total"], 4) if totals["total"] else None

    recurrence = None
    recurrence_note = "needs at least two snapshots (before/after fix)"
    if len(per_snapshot) >= 2:
        first_causes = per_snapshot[0]["root_cause_counts"]
        last = per_snapshot[-1]
        first_failed = per_snapshot[0]["failed"]
        recurring = 0
        for cause, count in first_causes.items():
            recurring += min(count, last["root_cause_counts"].get(cause, 0))
        recurrence = round(recurring / first_failed, 4) if first_failed else 0.0
        recurrence_note = "bad cases in the last snapshot whose root cause appeared in the first snapshot / first-snapshot bad cases"

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window": {"since": args.since, "until": args.until},
        "definitions": {
            "bad_case_rate": "failed scenarios / total scenarios in the window",
            "recurrence_rate": recurrence_note,
            "root_cause_source": "attribution.root_cause (or trace metadata root_cause for --langfuse)",
        },
        "totals": totals,
        "recurrence_rate": recurrence,
        "snapshots": per_snapshot,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("window", "totals", "recurrence_rate")}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
