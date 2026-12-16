#!/usr/bin/env python3
"""
Orthogonal Zero-Conflict Router & Linter for `bias-correction` x `thinking-models`
Enforces MECE 4-quadrant routing (NONE | BC_ONLY | TM_ONLY | BC_GATE_THEN_TM),
explicit user intent overrides, serial handoff ordering, and single-owner outputs.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys
from typing import List


@dataclass(frozen=True)
class RouteDecision:
    route: str         # "NONE" | "BC_ONLY" | "TM_ONLY" | "BC_GATE_THEN_TM"
    bc_role: str       # "off" | "full_audit" | "premise_gate_1para"
    tm_role: str       # "off" | "implicit_solver" | "explicit_solver"
    output_owner: str  # "direct" | "bias-correction" | "thinking-models"
    reason: str


BYPASS_RE = re.compile(
    r"^(?:Python|Node|Git|Docker|macOS).*(?:版本|报错|命令|语法)"
    r"|(?:天气怎么样|几点了|定义是什么|公式是什么|翻译成|讲个笑话)",
    re.I,
)
OVERRIDE_BC_ONLY_RE = re.compile(r"(?:只|仅)(?:挑错|找漏洞|反驳|纠偏|复盘)|(?:别|不要)给方案")
OVERRIDE_TM_ONLY_RE = re.compile(r"(?:只|仅)给方案|(?:别|不要)(?:说教|纠偏|挑错)|直接出方案")

BIAS_SIGNAL_RE = re.compile(
    r"(?:帮我|请)?(?:纠偏|找漏洞|反驳|挑错|复盘|证伪|认知偏误)"
    r"|(?:已|已经|都)投了?.*?(?:万|元|年|个月)"
    r"|(?:大家|所有人|别人都|行业里都)(?:这么|这样|在)"
    r"|(?:100%|百分百|肯定|必然|绝对|稳赚不赔|一定不会错)"
    r"|(?:再坚持|不能白费|前功尽弃|都走到这一步)"
    r"|(?:运气不好|大环境不行|早就知道会这样)"
)

CONSTRUCT_SIGNAL_RE = re.compile(
    r"(?:帮我|请)?(?:设计|规划|制定|拆解|搭建|重构|对比|评估|推演|算一下)"
    r"|(?:排课|漏斗|ROI|盈亏平衡|定价|薪酬|架构|方案|路径|怎么选|如何权衡|策略|闭环)"
)

HIGH_COMPLEXITY_RE = re.compile(
    r"(?:多门店|架构重构|现金流博弈|系统性|端到端|对抗性|全链路|多变量|灵敏度|敏感性)"
)

PURE_VALUE_RE = re.compile(
    r"(?:我知道|明知).*(?:但|不过)我(?:想|愿意|更看重).*(?:陪父母|陪伴|轻松|面子|关系)"
)


def route_query(query: str) -> RouteDecision:
    q = query.strip()

    if BYPASS_RE.search(q) or (PURE_VALUE_RE.search(q) and not re.search(r"(?:绝对|稳赚|肯定不)", q)):
        return RouteDecision("NONE", "off", "off", "direct", "Fact/debug/pure-value bypass")

    if OVERRIDE_BC_ONLY_RE.search(q):
        return RouteDecision("BC_ONLY", "full_audit", "off", "bias-correction", "Explicit user override: audit only")
    if OVERRIDE_TM_ONLY_RE.search(q):
        tm_role = "explicit_solver" if HIGH_COMPLEXITY_RE.search(q) else "implicit_solver"
        return RouteDecision("TM_ONLY", "off", tm_role, "thinking-models", "Explicit user override: solve only")

    has_bias = bool(BIAS_SIGNAL_RE.search(q))
    has_construct = bool(CONSTRUCT_SIGNAL_RE.search(q))
    tm_role = "explicit_solver" if HIGH_COMPLEXITY_RE.search(q) else "implicit_solver"

    if not has_bias and not has_construct:
        return RouteDecision("NONE", "off", "off", "direct", "B=0, T=0: normal response")
    if has_bias and not has_construct:
        return RouteDecision("BC_ONLY", "full_audit", "off", "bias-correction", "B=1, T=0: pure premise audit")
    if not has_bias and has_construct:
        return RouteDecision("TM_ONLY", "off", tm_role, "thinking-models", "B=0, T=1: clean construction")

    return RouteDecision(
        route="BC_GATE_THEN_TM",
        bc_role="premise_gate_1para",
        tm_role=tm_role,
        output_owner="thinking-models",
        reason="B=1, T=1: serial handoff (BC cleanses premise in 1 paragraph -> TM owns unified delivery)",
    )


def lint_collaboration_conflicts(route: RouteDecision, output_text: str) -> List[str]:
    """Detect double-expansion, duplicate action lists, wrong handoff order, tone clashes, and ID leaks."""
    errors: List[str] = []

    if re.search(r"\b(?:BC|TM)#\d+\b", output_text):
        errors.append("[INTERNAL_ID_LEAK] Cross-repo internal ID (BC#/TM#) leaked into output")

    fp_headers = re.findall(r"(?m)^(?:#+\s*|\*\*)?(?:[一二三四\d]+[、\.\s]*)?第一性原理", output_text)
    if len(fp_headers) > 1:
        errors.append(f"[DOUBLE_EXPANSION] Duplicate First-Principles sections detected ({len(fp_headers)})")

    action_headers = re.findall(
        r"(?m)^(?:#+\s*|\*\*)?(?:[一二三四\d]+[、\.\s]*)?(?:行动|执行动作|纠正动作|落地步骤)", output_text
    )
    if len(action_headers) > 1:
        errors.append(f"[DOUBLE_ACTION_LIST] Duplicate action sections from competing skills ({len(action_headers)})")

    if route.bc_role != "off":
        if "你错了" in output_text:
            errors.append("[TONE_VIOLATION] Confrontational phrase '你错了' used during bias correction")
        if "有没有可能" not in output_text:
            errors.append("[TONE_MISSING] Gentle opener '有没有可能' missing when BC is active")

    if route.route == "BC_GATE_THEN_TM":
        idx_gentle = output_text.find("有没有可能")
        idx_action = min(
            [i for i in (output_text.find("执行动作"), output_text.find("方案"), output_text.find("领先指标")) if i != -1],
            default=-1,
        )
        if idx_gentle != -1 and idx_action != -1 and idx_gentle > idx_action:
            errors.append("[HANDOFF_ORDER_VIOLATION] TM solution appeared before BC premise cleanse")
        if "元层自检" in output_text or "反方自检" in output_text:
            errors.append("[DOUBLE_TEMPLATE] BC emitted standalone meta-audit block inside BC_GATE_THEN_TM handoff")

    if route.route == "NONE":
        for word in ("沉没成本", "确认偏误", "第一性原理", "MECE"):
            if word in output_text:
                errors.append(f"[BYPASS_VIOLATION] Framework jargon '{word}' leaked on NONE route")

    return errors


def run_self_tests() -> None:
    cases = [
        ("Python 最新版本是多少？", "NONE"),
        ("我知道一线薪资高40%，但我愿意降薪回老家陪父母，这样选对吗？", "NONE"),
        ("大家都转 AI 赛道了，我肯定也该转，不然就晚了", "BC_ONLY"),
        ("帮我复盘上季度亏钱的原因，我觉得全是大环境不行", "BC_ONLY"),
        ("线下门店每周4次课改为每周3次课，帮我算一下排课与ROI影响", "TM_ONLY"),
        ("项目已投20万，帮我设计接下来半年的翻盘方案和指标闭环", "BC_GATE_THEN_TM"),
        ("项目已投20万，只挑错别给方案", "BC_ONLY"),
        ("项目已投20万，别说教直接出方案", "TM_ONLY"),
    ]
    for q, expected in cases:
        dec = route_query(q)
        assert dec.route == expected, f"Query '{q}' expected {expected}, got {dec}"

    r_combo = route_query("项目已投20万，帮我设计翻盘方案")
    good_out = (
        "有没有可能先把已投入的20万剥离，只按“今天第一次看到当前数据还愿不愿意投剩余预算”来验证？\n"
        "执行动作：暂停追加投放，用7天小样本测试新获客渠道。\n"
        "领先指标：7天线索转化率；滞后指标：单客回本周期；护栏指标：单周现金消耗上限。"
    )
    assert lint_collaboration_conflicts(r_combo, good_out) == []

    bad_order = "执行动作：直接加仓。\n有没有可能这是沉没成本？"
    assert any("[HANDOFF_ORDER_VIOLATION]" in e for e in lint_collaboration_conflicts(r_combo, bad_order))

    bad_double = (
        "有没有可能这是沉没成本 BC#29？\n"
        "## 第一性原理\nA\n## 行动\n1. 止损\n"
        "## 第一性原理\nB\n## 执行动作\n2. 排课\n"
        "反方自检：略"
    )
    errs2 = lint_collaboration_conflicts(r_combo, bad_double)
    for code in ("[INTERNAL_ID_LEAK]", "[DOUBLE_EXPANSION]", "[DOUBLE_ACTION_LIST]", "[DOUBLE_TEMPLATE]"):
        assert any(code in e for e in errs2), f"Missing {code} in {errs2}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-conflict router & linter for bias-correction x thinking-models")
    parser.add_argument("--query", type=str, help="Route a user prompt and print JSON decision")
    parser.add_argument("--check-collab", type=Path, help="JSON file with {query, output}")
    parser.add_argument("--self-test", action="store_true", help="Run built-in router & conflict lint tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        print("SELF-TEST PASSED: All 4-quadrant routing & conflict lint invariants verified.")
        return 0
    if args.query:
        print(json.dumps(asdict(route_query(args.query)), ensure_ascii=False, indent=2))
        return 0
    if args.check_collab:
        payload = json.loads(args.check_collab.read_text(encoding="utf-8"))
        dec = route_query(payload["query"])
        errs = lint_collaboration_conflicts(dec, payload["output"])
        if errs:
            for e in errs:
                print(e, file=sys.stderr)
            return 1
        print("OK: Output complies with zero-conflict collaboration protocol.")
        return 0

    parser.print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
