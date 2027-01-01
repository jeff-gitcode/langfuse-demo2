#!/usr/bin/env python3
"""Turn flywheel bad cases + attribution into concrete, reviewable fix proposals."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.scenarios import all_scenarios  # noqa: E402

SUGGESTIONS = {
    "routing_error": [
        "在 `src/flywheel/router.py` 的固定路由规则中补充 few-shot 示例 / 正则（无关键词问法也要归到正确意图）。",
        "把下面的用户原话加入 few-shot 集合并重跑回归。",
    ],
    "retrieval_miss": [
        "更新 `data/knowledge/` 到最新版本，确认归档目录不进入线上索引。",
        "在 `src/flywheel/tools.py::ALIASES` 补充别名映射；必要时调大 `RETRIEVAL_TOP_K`。",
        "核对检索结果是否包含期望事实、是否混入过时事实。",
    ],
    "slot_stuck": [
        "在 `src/flywheel/slots.py::merge_slots` 中把用户已提供的槽位写回会话，已填槽位不再重复询问。",
        "多轮测试：同一槽位只问一次。",
    ],
    "prompt_ambiguity": [
        "改写系统提示/生成分支：信息不全先澄清类型与用途；咨询类问题只回答政策，不直接提交申请。",
    ],
    "answer_mismatch": [
        "人工复核该 case：补充到评测集并检查生成模板。",
    ],
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate fix proposals from flywheel baseline report.")
    parser.add_argument("--report", default="results/final/flywheel/baseline.json")
    parser.add_argument("--out", default="results/final/flywheel/fix_proposals.md")
    parser.add_argument("--candidates-out", default="results/final/flywheel/regression_candidates.json")
    args = parser.parse_args()

    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    known_ids = {scenario.id for scenario in all_scenarios()}
    grouped: dict[str, list[dict]] = defaultdict(list)
    candidates: list[dict] = []

    for row in report["scenarios"]:
        if row["judge"]["passed"]:
            continue
        attribution = row["attribution"]
        cause = attribution["root_cause"]
        grouped[cause].append(row)
        if row["id"] not in known_ids:
            candidates.append(
                {
                    "id": row["id"],
                    "turns": row["turns"],
                    "expected_output": row["expected_output"],
                    "expected_intent": row["expected_intent"],
                    "required_facts": [],
                    "forbidden_facts": [],
                    "expected_behavior": "answer",
                    "requirement_ids": [],
                    "metadata": {"source": "regression_candidate", "root_cause": cause},
                }
            )

    lines = [
        "# Fix proposals",
        "",
        f"- Source report: `{args.report}`",
        f"- Variant: `{report.get('variant')}` · judge: `{report.get('judge_mode')}`",
        f"- Bad cases: {sum(len(v) for v in grouped.values())} / {report['summary']['total']}",
        "",
    ]
    for cause in ("routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity", "answer_mismatch"):
        rows = grouped.get(cause)
        if not rows:
            continue
        lines += [f"## {cause} ({len(rows)} case(s))", "", "**Suggested changes**", ""]
        lines += [f"- {line}" for line in SUGGESTIONS[cause]]
        lines += ["", "**Cases and evidence**", "", "| ID | Input | Evidence |", "|---|---|---|"]
        for row in rows:
            lines.append(f"| {row['id']} | {' / '.join(row['turns'])} | {row['attribution']['evidence']} |")
        lines += ["", "**Concrete regression inputs to keep**", ""]
        for row in rows:
            lines.append(f"- `{row['id']}`: {row['turns']} → expected `{row['expected_output']}`")
        lines.append("")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(args.candidates_out).write_text(
        json.dumps(candidates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "bad_cases": sum(len(v) for v in grouped.values()),
        "root_causes": {k: len(v) for k, v in grouped.items()},
        "proposals": str(out_path),
        "regression_candidates": len(candidates),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
