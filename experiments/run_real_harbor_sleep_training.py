"""Run Theorem 80 Empirical-Bayes Offline Sleep Training over all real PLE Harbor runs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from ple_coder.sleep.harbor_trace_miner import mine_harbor_runs_with_analytics
from ple_coder.tree.registry import SkillTreeRegistry

RUNS_ROOT = REPO_ROOT.parent / "ple" / "runs"
TREE_CLEAN = REPO_ROOT / "ple_coder" / "leaves" / "tree.json"
TREE_EVOLVED = REPO_ROOT / "ple_coder" / "leaves" / "tree_sleep_evolved.json"
REPORT_OUT = REPO_ROOT / "experiments" / "results" / "harbor_sleep_report.json"


def main() -> None:
    tree = SkillTreeRegistry.from_file(TREE_CLEAN).tree
    evolved, report, traces, analytics = mine_harbor_runs_with_analytics(tree, RUNS_ROOT)

    TREE_EVOLVED.write_text(json.dumps(evolved.to_dict(), indent=2), encoding="utf-8")
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(json.dumps(analytics, indent=2), encoding="utf-8")

    print("=== PLE-Coder Real Harbor Empirical-Bayes Offline Sleep Training (Theorem 80) ===")
    print(f"Total real Harbor trials mined: {analytics['total_trials']} across {len(analytics['unique_tasks'])} unique dev tasks")
    print(f"Sleep distilled guardrails: {analytics['sleep_distilled_guardrails']}")
    print("Failure-tag distribution:")
    for tag, cnt in analytics["failure_tag_counts"].items():
        print(f"  - {tag:32s}: {cnt}")
    print("Discipline branch Empirical-Bayes calibration:")
    for branch, bs in sorted(analytics["discipline_branch_stats"].items()):
        print(
            f"  - {branch:20s}: n={bs['trials']:2d} ok={bs['ok']:2d} pos={bs['pos_score']:2d} "
            f"mean_raw={bs['mean_score']:.3f} mean_shaped={bs['mean_shaped']:.3f} eb_post={bs['eb_posterior_mean']:.3f} max={bs['max_score']:.3f}"
        )
    print(f"Evolved Skill Tree saved -> {TREE_EVOLVED}")
    print(f"Analytics report saved   -> {REPORT_OUT}")


if __name__ == "__main__":
    main()
