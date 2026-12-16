#!/usr/bin/env python3
"""
Typed Output Contracts for `thinking-models` (scripts/contracts.py)
Replaces prose rules on recursion depth, MECE residual completeness, Top-1 pruning,
implicit vs. explicit model visibility, and 4-tuple closed-loop delivery with strict Python types.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

MAX_REASONING_DEPTH = 3
VALID_COMPLEXITY_LEVELS = {"standard", "high"}


@dataclass(frozen=True)
class FirstPrinciplesChain:
    reasoning_steps: List[str]
    stopping_basis: str  # Must be "identity" or "controllable_leaf"

    def __post_init__(self) -> None:
        if not (1 <= len(self.reasoning_steps) <= MAX_REASONING_DEPTH):
            raise ValueError(
                f"Invariant violated: reasoning_steps length {len(self.reasoning_steps)} not in [1, {MAX_REASONING_DEPTH}]"
            )
        if any(not step.strip() for step in self.reasoning_steps):
            raise ValueError("Invariant violated: reasoning_steps cannot contain blank entries")
        if self.stopping_basis not in {"identity", "controllable_leaf"}:
            raise ValueError(
                f"Invariant violated: stopping_basis='{self.stopping_basis}' must be 'identity' or 'controllable_leaf'"
            )


@dataclass(frozen=True)
class MECEPartition:
    axis: str
    branches: List[str]
    residual_bucket: str
    top_1_bottleneck: str
    folded_branches: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.axis.strip():
            raise ValueError("Invariant violated: MECE axis must be explicitly declared")
        if len(self.branches) < 2:
            raise ValueError("Invariant violated: MECE partition requires at least 2 branches")
        normalized = [b.strip() for b in self.branches]
        if len(set(normalized)) != len(normalized):
            raise ValueError("Invariant violated: MECE branches must be pairwise distinct (non-overlapping)")
        if not self.residual_bucket.strip():
            raise ValueError("Invariant violated: residual_bucket (Others) is required for completeness")
        if self.top_1_bottleneck not in self.branches:
            raise ValueError(f"Invariant violated: top_1_bottleneck '{self.top_1_bottleneck}' not in branches")
        expected_folded = [b for b in self.branches if b != self.top_1_bottleneck]
        if set(self.folded_branches) != set(expected_folded):
            raise ValueError(
                f"Invariant violated: non-Top-1 branches must be folded; expected {expected_folded}, got {self.folded_branches}"
            )


@dataclass(frozen=True)
class ClosedLoopDelivery:
    action: str
    leading_metric: str
    lagging_metric: str
    guardrail_metric: str

    def __post_init__(self) -> None:
        fields = {
            "action": self.action,
            "leading_metric": self.leading_metric,
            "lagging_metric": self.lagging_metric,
            "guardrail_metric": self.guardrail_metric,
        }
        for name, val in fields.items():
            if not val.strip():
                raise ValueError(f"Invariant violated: closed-loop '{name}' cannot be empty")
        metric_vals = [
            self.leading_metric.strip(),
            self.lagging_metric.strip(),
            self.guardrail_metric.strip(),
        ]
        if len(set(metric_vals)) != 3:
            raise ValueError(
                "Invariant violated: leading, lagging, and guardrail metrics must be distinct (anti-Goodhart)"
            )


@dataclass(frozen=True)
class AnalysisArtifact:
    first_principles: FirstPrinciplesChain
    mece: MECEPartition
    closed_loop: ClosedLoopDelivery
    complexity: str = "standard"  # "standard" (implicit thinking) or "high" (explicit model display)
    models_used: List[str] = field(default_factory=list)
    expose_models_in_output: bool = False

    def __post_init__(self) -> None:
        if self.complexity not in VALID_COMPLEXITY_LEVELS:
            raise ValueError(f"Invariant violated: complexity='{self.complexity}' must be in {VALID_COMPLEXITY_LEVELS}")
        if self.complexity == "standard" and self.expose_models_in_output:
            raise ValueError("Invariant violated: standard complexity must keep models implicit (expose_models_in_output=False)")
        if self.complexity == "high":
            if not self.expose_models_in_output:
                raise ValueError("Invariant violated: high complexity must expose models_used in final output")
            cleaned = [m.strip() for m in self.models_used if m.strip()]
            if not cleaned:
                raise ValueError("Invariant violated: high complexity requires non-empty models_used list")

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "AnalysisArtifact":
        return cls(
            first_principles=FirstPrinciplesChain(**payload["first_principles"]),
            mece=MECEPartition(**payload["mece"]),
            closed_loop=ClosedLoopDelivery(**payload["closed_loop"]),
            complexity=payload.get("complexity", "standard"),
            models_used=list(payload.get("models_used", [])),
            expose_models_in_output=bool(payload.get("expose_models_in_output", False)),
        )


def run_self_tests() -> None:
    base_payload = {
        "first_principles": {
            "reasoning_steps": ["容量刚性上限", "训练刺激间隔", "利润与LTV恒等式"],
            "stopping_basis": "identity",
        },
        "mece": {
            "axis": "利润恒等式因子",
            "branches": ["排班容量", "完课节奏", "续费乘数"],
            "residual_bucket": "外部竞品与季节扰动",
            "top_1_bottleneck": "续费乘数",
            "folded_branches": ["排班容量", "完课节奏"],
        },
        "closed_loop": {
            "action": "周中2次+周末1次配比并绑定课间居家视频打卡",
            "leading_metric": "周人均消课次数",
            "lagging_metric": "到期续费率",
            "guardrail_metric": "退费率与单班师生比上限",
        },
    }

    std = AnalysisArtifact.from_dict({**base_payload, "complexity": "standard", "expose_models_in_output": False})
    assert not std.expose_models_in_output
    high = AnalysisArtifact.from_dict({
        **base_payload,
        "complexity": "high",
        "models_used": ["第一性原理", "MECE", "二八法则"],
        "expose_models_in_output": True,
    })
    assert high.expose_models_in_output and len(high.models_used) == 3

    cases = [
        ("depth > 3", lambda: FirstPrinciplesChain(["a", "b", "c", "d"], "identity")),
        ("invalid stopping basis", lambda: FirstPrinciplesChain(["a"], "philosophy")),
        ("duplicate MECE branches", lambda: MECEPartition("axis", ["A", "A"], "other", "A", [])),
        ("missing residual bucket", lambda: MECEPartition("axis", ["A", "B"], "", "A", ["B"])),
        ("unfolded non-top1 branch", lambda: MECEPartition("axis", ["A", "B", "C"], "other", "A", ["B"])),
        ("identical leading/guardrail (Goodhart)", lambda: ClosedLoopDelivery("act", "打卡率", "续费率", "打卡率")),
        ("standard exposing models", lambda: AnalysisArtifact.from_dict({**base_payload, "complexity": "standard", "expose_models_in_output": True})),
        ("high without models_used", lambda: AnalysisArtifact.from_dict({**base_payload, "complexity": "high", "expose_models_in_output": True, "models_used": []})),
    ]
    for label, fn in cases:
        try:
            fn()
            raise AssertionError(f"Failed to reject invalid contract case: {label}")
        except ValueError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate structured thinking-models output contracts")
    parser.add_argument("--validate", type=Path, help="Path to JSON artifact matching AnalysisArtifact schema")
    parser.add_argument("--self-test", action="store_true", help="Run built-in contract invariant tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        print("SELF-TEST PASSED: All typed output contracts verified.")
        return 0
    if not args.validate:
        parser.print_help(sys.stderr)
        return 2

    payload = json.loads(args.validate.read_text(encoding="utf-8"))
    AnalysisArtifact.from_dict(payload)
    print("OK: Artifact satisfies all typed contracts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
