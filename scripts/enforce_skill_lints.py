#!/usr/bin/env python3
"""
CI Linter & Output Invariant Enforcer (scripts/enforce_skill_lints.py)
Part of the `thinking-models` skill.
Replaces unstructured prose rules with static byte budgets, catalog dead-ref checks,
code-symbol duplication checks, and mode-aware (bypass/implicit/explicit) runtime output gates.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Dict, List

MAX_SKILL_BYTES = 450
MAX_CATALOG_DESC_BYTES = 160

CODE_OWNED_SYMBOLS = {
    "initial_volume",
    "conversion_rate",
    "unit_cost",
    "unit_price",
    "gross_margin",
    "ltv_multiplier",
    "fixed_cost",
    "perturbation_pct",
    "solve_breakevens",
    "run_sensitivity",
    "FirstPrinciplesChain",
    "MECEPartition",
    "ClosedLoopDelivery",
    "expose_models_in_output",
}

REQUIRED_CLOSED_LOOP_KEYS = ("执行动作", "领先指标", "滞后指标", "护栏指标")

EXPLICIT_MODEL_LABELS = (
    "第一性原理",
    "MECE",
    "复利思维",
    "奥卡姆剃刀",
    "贝叶斯思维",
    "遍历性",
    "幸存者偏差",
    "熵增定律",
    "二八法则",
    "逆向思维",
    "反脆弱",
    "默会知识",
)

BANNED_AI_FILLER_PHRASES = (
    "总而言之",
    "综上所述",
    "值得注意的是",
    "在这个快节奏的时代",
    "不言而喻",
)


def lint_skill_file(skill_path: Path, registered_skills: List[str] | None = None) -> List[str]:
    errors: List[str] = []
    raw = skill_path.read_bytes()
    if len(raw) > MAX_SKILL_BYTES:
        errors.append(f"[SIZE] {skill_path}: {len(raw)}B exceeds budget {MAX_SKILL_BYTES}B")

    text = raw.decode("utf-8")
    fm_match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, flags=re.DOTALL)
    if not fm_match:
        return [f"[SCHEMA] {skill_path}: missing or malformed YAML frontmatter"]

    fm_body, md_body = fm_match.group(1), fm_match.group(2)
    desc_match = re.search(r"^description:\s*(.+)$", fm_body, flags=re.MULTILINE)
    if not desc_match:
        errors.append(f"[SCHEMA] {skill_path}: missing frontmatter 'description'")
    else:
        desc_bytes = len(desc_match.group(1).strip().encode("utf-8"))
        if desc_bytes > MAX_CATALOG_DESC_BYTES:
            errors.append(
                f"[CATALOG_BLOAT] {skill_path}: description is {desc_bytes}B (> {MAX_CATALOG_DESC_BYTES}B budget)"
            )

    for sym in sorted(CODE_OWNED_SYMBOLS):
        if sym in md_body:
            errors.append(f"[RESTATES_CODE] {skill_path}: prose references typed symbol '{sym}' owned by Python code")

    if registered_skills is not None:
        known = {s.split(":", 1)[-1] for s in registered_skills}
        for ref in re.findall(r"\(use ([a-z0-9-]+)\)", text):
            if ref not in known:
                errors.append(f"[DEAD_REF] {skill_path}: references non-existent skill '{ref}'")

    return errors


def lint_catalog(catalog: Dict[str, str]) -> List[str]:
    """Lint an always-loaded skill catalog {skill_name: description} for bloat & dead cross-references."""
    errors: List[str] = []
    known = {name.split(":", 1)[-1] for name in catalog}
    for name, desc in sorted(catalog.items()):
        b = len(desc.encode("utf-8"))
        if b > MAX_CATALOG_DESC_BYTES:
            errors.append(f"[CATALOG_BLOAT] {name}: {b}B > {MAX_CATALOG_DESC_BYTES}B")
        for ref in re.findall(r"\(use ([a-z0-9-]+)\)", desc):
            if ref not in known:
                errors.append(f"[DEAD_REF] {name}: references unmounted skill '{ref}'")
    return errors


def lint_agent_response(
    prompt_text: str,
    output_text: str,
    mode: str = "explicit",  # "bypass" | "implicit" | "explicit"
    forbid_ai_filler: bool = False,
) -> List[str]:
    if mode not in {"bypass", "implicit", "explicit"}:
        raise ValueError(f"Invalid mode '{mode}'; expected 'bypass', 'implicit', or 'explicit'")

    errors: List[str] = []
    if forbid_ai_filler:
        for phrase in BANNED_AI_FILLER_PHRASES:
            if phrase in output_text:
                errors.append(f"[BANNED_FILLER] Output contains prohibited AI filler phrase: '{phrase}'")

    if mode == "bypass":
        return errors

    if not re.search(r"\d+", prompt_text):
        for line in output_text.splitlines():
            cleaned = re.sub(r"^(?:#+\s*)?\d+[\.\)、]\s*", "", line.strip())
            cleaned = re.sub(r"不超过\s*3\s*层|第\s*[1-3]\s*层|Top\s*1", "", cleaned)
            if re.search(r"\d+(?:\.\d+)?\s*(?:元|万|%|人|天|周|个月|次|倍)", cleaned):
                if "[假设]" not in line and "[假设边界]" not in line:
                    errors.append(f"[UNVERIFIED_NUMBER] Numeric claim lacks '[假设]' tag: {line.strip()}")

    if mode == "implicit":
        for label in EXPLICIT_MODEL_LABELS:
            if label in output_text:
                errors.append(
                    f"[MODEL_LEAK_IN_IMPLICIT_MODE] Implicit-mode answer exposed model name '{label}'"
                )
        return errors

    if not any(label in output_text for label in EXPLICIT_MODEL_LABELS):
        errors.append("[MISSING_MODEL_ATTRIBUTION] High-complexity explicit answer must name specific models used")

    for key in REQUIRED_CLOSED_LOOP_KEYS:
        if key not in output_text:
            errors.append(f"[MISSING_TUPLE_KEY] Missing closed-loop element: '{key}'")

    for hit in re.findall(r"第\s*(\d+)\s*层", output_text):
        if int(hit) > 3:
            errors.append(f"[DEPTH_EXCEEDED] Reasoning depth {hit} > 3")

    idx_fp = output_text.find("第一性原理")
    idx_mece = output_text.find("MECE")
    idx_loop = output_text.find("闭环")
    if idx_fp != -1 and idx_mece != -1 and idx_fp > idx_mece:
        errors.append("[ORDER_VIOLATION] 'MECE' appeared before '第一性原理'")
    if idx_mece != -1 and idx_loop != -1 and idx_mece > idx_loop:
        errors.append("[ORDER_VIOLATION] '闭环' appeared before 'MECE'")

    return errors


def run_self_tests() -> None:
    ok_explicit = lint_agent_response(
        prompt_text="是否应该将每周4次课改为每周3次课？",
        output_text="所用模型：第一性原理 / MECE。\n第 1 层容量约束。\nMECE 拆解。\n闭环交付：\n执行动作：排班调整\n预计单店增利 20% [假设]\n领先指标：周消课\n滞后指标：续费率\n护栏指标：退费率",
        mode="explicit",
        forbid_ai_filler=True,
    )
    assert ok_explicit == [], f"Expected 0 errors, got {ok_explicit}"

    ok_implicit = lint_agent_response(
        prompt_text="门店体验课转化偏低怎么优先调整？",
        output_text="核心瓶颈在体验课结束后的当场成交环节。先压缩推销话术，把课后10分钟改成可视化测评反馈，并追踪周成交率与退费率。",
        mode="implicit",
    )
    assert ok_implicit == [], f"Expected 0 errors, got {ok_implicit}"

    leak_errs = lint_agent_response(
        prompt_text="门店体验课转化偏低怎么优先调整？",
        output_text="从第一性原理和 MECE 来看，瓶颈在转化环节。",
        mode="implicit",
    )
    assert any("[MODEL_LEAK_IN_IMPLICIT_MODE]" in e for e in leak_errs)

    no_model_errs = lint_agent_response(
        prompt_text="多门店扩张与现金流博弈架构设计",
        output_text="执行动作：A\n领先指标：B\n滞后指标：C\n护栏指标：D",
        mode="explicit",
    )
    assert any("[MISSING_MODEL_ATTRIBUTION]" in e for e in no_model_errs)

    num_errs = lint_agent_response(
        prompt_text="是否应该在隔壁商圈开新店？",
        output_text="预计月租 30000 元，半年回本。",
        mode="implicit",
    )
    assert any("[UNVERIFIED_NUMBER]" in e for e in num_errs)

    depth_errs = lint_agent_response(
        prompt_text="分析续费率下降",
        output_text="第一性原理：第 4 层分子限制\n执行动作：A\n领先指标：B\n滞后指标：C",
        mode="explicit",
    )
    assert any("[DEPTH_EXCEEDED]" in e for e in depth_errs)
    assert any("[MISSING_TUPLE_KEY]" in e for e in depth_errs)

    filler_errs = lint_agent_response(
        prompt_text="改写一段话",
        output_text="总而言之，我们需要提升效率。",
        mode="bypass",
        forbid_ai_filler=True,
    )
    assert any("[BANNED_FILLER]" in e for e in filler_errs)

    cat_errs = lint_catalog({"demo": "Short desc referencing dead skill (use ghost-skill)."})
    assert any("[DEAD_REF]" in e for e in cat_errs)


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint agent-facing docs, catalogs, and outputs")
    parser.add_argument("--skill", type=Path, help="Path to SKILL.md")
    parser.add_argument("--catalog-json", type=Path, help="Path to JSON map of {skill_name: description}")
    parser.add_argument("--check-response", type=Path, help="JSON file with {prompt, output, mode}")
    parser.add_argument("--self-test", action="store_true", help="Run built-in lint invariant tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        print("SELF-TEST PASSED: All static, catalog, implicit/explicit mode, and runtime lint invariants verified.")
        return 0

    errs: List[str] = []
    if args.skill:
        errs.extend(lint_skill_file(args.skill))
    if args.catalog_json:
        errs.extend(lint_catalog(json.loads(args.catalog_json.read_text(encoding="utf-8"))))
    if args.check_response:
        payload = json.loads(args.check_response.read_text(encoding="utf-8"))
        mode = payload.get("mode", "explicit" if payload.get("deep_mode", True) else "bypass")
        errs.extend(
            lint_agent_response(
                payload["prompt"],
                payload["output"],
                mode=mode,
                forbid_ai_filler=payload.get("forbid_ai_filler", False),
            )
        )

    if errs:
        for e in errs:
            print(e, file=sys.stderr)
        return 1
    print("OK: All structural & invariant lints passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
