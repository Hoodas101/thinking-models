#!/usr/bin/env python3
"""
Blinded Context-Window Ablation Harness (scripts/ablation_harness.py)
Part of the `thinking-models` skill.

Runs isolated replicates across conditions (A: full, B: domain-only, C: minimal root) on detached
Git worktrees, audits transcript file-open leaks, strips identifying metadata, and evaluates
pre-registered prune rules.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
from typing import Any, Dict, List

PRUNE_DELTA_THRESHOLD = 2.0


@dataclass
class TaskSpec:
    task_id: str
    prompt: str
    rubric: List[str]
    probe_cmd: List[str]


def strip_identifying_metadata(diff_text: str) -> str:
    """Strip commit SHAs, branch names, timestamps, and condition labels before judge grading."""
    cleaned = re.sub(r"index [0-9a-f]{7,40}\.\.[0-9a-f]{7,40}", "index <REDACTED>..<REDACTED>", diff_text)
    cleaned = re.sub(r"\bcommit\s+[0-9a-f]{7,40}\b", "commit <REDACTED>", cleaned, flags=re.I)
    cleaned = re.sub(r"(?im)^(?:commit|branch|author|date):.*$", "", cleaned)
    cleaned = re.sub(
        r"\b(?:condition_[abc]|full_instructions|domain_only|minimal_root)\b",
        "<CONDITION>",
        cleaned,
        flags=re.I,
    )
    return cleaned.strip()


def audit_transcript_leaks(
    injected_files: List[str],
    transcript_events: List[Dict[str, Any]],
) -> Dict[str, List[str]]:
    """Verify which injected docs/skills were actually opened vs sitting idle in the system prompt."""
    opened: set[str] = set()
    for ev in transcript_events:
        tool = str(ev.get("tool", ""))
        args = json.dumps(ev.get("args", {}), ensure_ascii=False)
        for f in injected_files:
            p = Path(f)
            token = p.parent.name if p.name == "SKILL.md" and p.parent.name else p.stem
            if f in args or (token and token in args and tool in {"read_file", "open", "expand_skills", "bash", "python"}):
                opened.add(f)
    return {
        "opened_files": sorted(opened),
        "unopened_idle_files": sorted(set(injected_files) - opened),
    }


def spawn_isolated_worktree(repo_root: Path, commit_sha: str, work_dir: Path) -> Path:
    wt = work_dir / f"wt_{commit_sha[:8]}"
    subprocess.run(
        ["git", "-C", str(repo_root), "worktree", "add", "--detach", str(wt), commit_sha],
        check=True,
        capture_output=True,
        text=True,
    )
    return wt


def cleanup_worktree(repo_root: Path, wt: Path) -> None:
    subprocess.run(
        ["git", "-C", str(repo_root), "worktree", "remove", "--force", str(wt)],
        check=False,
        capture_output=True,
        text=True,
    )


def evaluate_prune_rule(
    scores_by_condition: Dict[str, List[float]],
    probe_pass_by_condition: Dict[str, List[bool]],
    byte_size_by_condition: Dict[str, int],
) -> Dict[str, Any]:
    medians = {c: round(statistics.median(vals), 3) for c, vals in scores_by_condition.items()}
    pass_rates = {
        c: round(sum(1 for p in flags if p) / len(flags) * 100.0, 1)
        for c, flags in probe_pass_by_condition.items()
    }

    verdicts: List[Dict[str, Any]] = []
    for larger, smaller in [("A", "B"), ("B", "C"), ("A", "C")]:
        delta = round(medians[larger] - medians[smaller], 3)
        byte_overhead = byte_size_by_condition[larger] - byte_size_by_condition[smaller]
        earns_context = (delta >= PRUNE_DELTA_THRESHOLD) and (pass_rates[larger] == 100.0)
        verdicts.append({
            "pair": f"{larger}_vs_{smaller}",
            "comparison": f"{larger} ({byte_size_by_condition[larger]}B) vs {smaller} ({byte_size_by_condition[smaller]}B)",
            "byte_overhead": byte_overhead,
            "median_delta": delta,
            "larger_probe_pass_pct": pass_rates[larger],
            "decision": "KEEP" if earns_context else f"PRUNE_{larger}_TO_{smaller}",
        })

    return {
        "pre_registered_rule": f"Keep larger text iff median(larger) - median(smaller) >= {PRUNE_DELTA_THRESHOLD} AND probe_pass == 100%",
        "medians": medians,
        "probe_pass_rates_pct": pass_rates,
        "verdicts": verdicts,
    }


def run_self_tests() -> None:
    """Verify metadata blinding, leak auditing, and prune rule evaluation (<1ms)."""
    raw_diff = "\n".join([
        "commit 9f8e7d6c5b4a",
        "Author: test",
        "index 1234567..89abcde 100644",
        "+condition_a",
    ])
    blinded = strip_identifying_metadata(raw_diff)
    assert "9f8e7d6c5b4a" not in blinded and "1234567" not in blinded and "condition_a" not in blinded

    leaks = audit_transcript_leaks(
        injected_files=["AGENTS.md", "skills/thinking-models/SKILL.md", "skills/focus-my-energy/SKILL.md"],
        transcript_events=[{"tool": "expand_skills", "args": {"name": "thinking-models"}}],
    )
    assert leaks["opened_files"] == ["skills/thinking-models/SKILL.md"]
    assert len(leaks["unopened_idle_files"]) == 2

    res = evaluate_prune_rule(
        scores_by_condition={"A": [8.0, 8.0, 8.5], "B": [8.0, 8.5, 8.0], "C": [5.5, 6.0, 5.5]},
        probe_pass_by_condition={"A": [True, True, True], "B": [True, True, True], "C": [False, False, True]},
        byte_size_by_condition={"A": 4396, "B": 591, "C": 180},
    )
    decisions = {v["pair"]: v["decision"] for v in res["verdicts"]}
    assert decisions["A_vs_B"] == "PRUNE_A_TO_B"
    assert decisions["B_vs_C"] == "KEEP"


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate blinded ablation scores against pre-registered prune rule")
    parser.add_argument("--results", type=Path, help="JSON with scores, probe_passes, and byte_sizes")
    parser.add_argument("--self-test", action="store_true", help="Run built-in ablation harness tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        print("SELF-TEST PASSED: All blinding, leak-audit, and prune-rule invariants verified.")
        return 0

    if not args.results:
        parser.print_help(sys.stderr)
        return 2

    data = json.loads(args.results.read_text(encoding="utf-8"))
    print(
        json.dumps(
            evaluate_prune_rule(data["scores"], data["probe_passes"], data["byte_sizes"]),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
