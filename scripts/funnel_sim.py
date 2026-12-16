#!/usr/bin/env python3
"""
Deterministic Business Funnel Sensitivity & ROI Simulator (scripts/funnel_sim.py)
Part of the `thinking-models` skill.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from dataclasses import dataclass
import json
import math
import sys
from typing import Any, Dict, List


@dataclass
class FunnelStage:
    name: str
    conversion_rate: float
    unit_cost: float = 0.0


@dataclass
class FunnelConfig:
    initial_volume: float
    stages: List[FunnelStage]
    unit_price: float
    gross_margin: float = 1.0
    ltv_multiplier: float = 1.0
    fixed_cost: float = 0.0
    perturbation_pct: float = 0.10
    label: str = "Baseline"


def validate_config(cfg: FunnelConfig) -> None:
    if cfg.initial_volume < 0 or math.isnan(cfg.initial_volume) or math.isinf(cfg.initial_volume):
        raise ValueError(f"Invariant violated: initial_volume={cfg.initial_volume} must be finite and >= 0")
    if cfg.unit_price <= 0 or math.isnan(cfg.unit_price) or math.isinf(cfg.unit_price):
        raise ValueError(f"Invariant violated: unit_price={cfg.unit_price} must be finite and > 0")
    if not (0.0 < cfg.gross_margin <= 1.0) or math.isnan(cfg.gross_margin):
        raise ValueError(f"Invariant violated: gross_margin={cfg.gross_margin} must be in (0, 1]")
    if cfg.ltv_multiplier < 1.0 or math.isnan(cfg.ltv_multiplier) or math.isinf(cfg.ltv_multiplier):
        raise ValueError(f"Invariant violated: ltv_multiplier={cfg.ltv_multiplier} must be finite and >= 1.0")
    if cfg.fixed_cost < 0 or math.isnan(cfg.fixed_cost) or math.isinf(cfg.fixed_cost):
        raise ValueError(f"Invariant violated: fixed_cost={cfg.fixed_cost} must be finite and >= 0")
    if not cfg.stages:
        raise ValueError("Invariant violated: at least one funnel stage is required")
    if not (0.0 < cfg.perturbation_pct <= 1.0) or math.isnan(cfg.perturbation_pct):
        raise ValueError(f"Invariant violated: perturbation_pct={cfg.perturbation_pct} must be in (0, 1]")

    for idx, s in enumerate(cfg.stages):
        if not (0.0 <= s.conversion_rate <= 1.0) or math.isnan(s.conversion_rate):
            raise ValueError(
                f"Invariant violated at stage[{idx}] '{s.name}': conversion_rate={s.conversion_rate} not in [0, 1]"
            )
        if s.unit_cost < 0 or math.isnan(s.unit_cost) or math.isinf(s.unit_cost):
            raise ValueError(
                f"Invariant violated at stage[{idx}] '{s.name}': unit_cost={s.unit_cost} must be finite and >= 0"
            )


def parse_config(data: Dict[str, Any]) -> FunnelConfig:
    raw_stages = data.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise ValueError("Input JSON must contain a non-empty 'stages' list")

    stages = [
        FunnelStage(
            name=str(item["name"]),
            conversion_rate=float(item["conversion_rate"]),
            unit_cost=float(item.get("unit_cost", 0.0)),
        )
        for item in raw_stages
    ]

    cfg = FunnelConfig(
        initial_volume=float(data["initial_volume"]),
        stages=stages,
        unit_price=float(data["unit_price"]),
        gross_margin=float(data.get("gross_margin", 1.0)),
        ltv_multiplier=float(data.get("ltv_multiplier", 1.0)),
        fixed_cost=float(data.get("fixed_cost", 0.0)),
        perturbation_pct=float(data.get("perturbation_pct", 0.10)),
        label=str(data.get("label", "Baseline")),
    )
    validate_config(cfg)
    return cfg


def evaluate_core(cfg: FunnelConfig) -> Dict[str, Any]:
    v = cfg.initial_volume
    stage_breakdown: List[Dict[str, Any]] = []
    total_var_cost = 0.0
    cum_rate = 1.0

    for s in cfg.stages:
        entering = v
        stage_cost = entering * s.unit_cost
        exiting = entering * s.conversion_rate
        total_var_cost += stage_cost
        cum_rate *= s.conversion_rate
        stage_breakdown.append({
            "stage": s.name,
            "entering_volume": round(entering, 4),
            "conversion_rate": round(s.conversion_rate, 6),
            "exiting_volume": round(exiting, 4),
            "unit_cost": round(s.unit_cost, 4),
            "stage_cost": round(stage_cost, 2),
        })
        v = exiting

    converted = v
    ltv_revenue = cfg.unit_price * cfg.ltv_multiplier
    ltv_gp = ltv_revenue * cfg.gross_margin
    total_revenue = converted * ltv_revenue
    total_gp = converted * ltv_gp
    total_cost = cfg.fixed_cost + total_var_cost
    net_profit = total_gp - total_cost

    assert 0.0 <= converted <= cfg.initial_volume + 1e-9, "Conservation violated: converted > initial_volume"
    assert total_cost >= cfg.fixed_cost - 1e-9, "Conservation violated: total_cost < fixed_cost"

    roi = (net_profit / total_cost) if total_cost > 0 else None
    cac = (total_cost / converted) if converted > 0 else None
    ltv_to_cac = (ltv_gp / cac) if (cac is not None and cac > 0) else None

    return {
        "label": cfg.label,
        "initial_volume": round(cfg.initial_volume, 4),
        "converted_customers": round(converted, 4),
        "overall_conversion_rate": round(cum_rate, 6),
        "ltv_revenue_per_customer": round(ltv_revenue, 2),
        "ltv_gross_profit_per_customer": round(ltv_gp, 2),
        "total_revenue": round(total_revenue, 2),
        "total_gross_profit": round(total_gp, 2),
        "fixed_cost": round(cfg.fixed_cost, 2),
        "total_variable_cost": round(total_var_cost, 2),
        "total_cost": round(total_cost, 2),
        "net_profit": round(net_profit, 2),
        "roi": round(roi, 4) if roi is not None else None,
        "roi_pct": f"{roi * 100:.2f}%" if roi is not None else "N/A",
        "cac": round(cac, 2) if cac is not None else None,
        "ltv_to_cac": round(ltv_to_cac, 2) if ltv_to_cac is not None else None,
        "stage_breakdown": stage_breakdown,
        "_raw": {
            "converted": converted,
            "cum_rate": cum_rate,
            "ltv_gp": ltv_gp,
            "total_cost": total_cost,
            "net_profit": net_profit,
        },
    }


def solve_breakevens(cfg: FunnelConfig, base_eval: Dict[str, Any]) -> Dict[str, Any]:
    raw = base_eval["_raw"]
    ltv_gp = raw["ltv_gp"]
    cum_rate = raw["cum_rate"]
    converted = raw["converted"]
    total_cost = raw["total_cost"]
    base_profit = raw["net_profit"]

    var_cost_per_lead = 0.0
    prefix_rate = 1.0
    for s in cfg.stages:
        var_cost_per_lead += prefix_rate * s.unit_cost
        prefix_rate *= s.conversion_rate
    unit_contrib_per_lead = ltv_gp * cum_rate - var_cost_per_lead

    if unit_contrib_per_lead > 1e-12:
        be_volume = cfg.fixed_cost / unit_contrib_per_lead
        safety_vol = ((cfg.initial_volume - be_volume) / cfg.initial_volume * 100.0) if cfg.initial_volume > 0 else None
        be_volume_out: Dict[str, Any] = {
            "value": round(be_volume, 4),
            "feasible": True,
            "safety_margin_pct": round(safety_vol, 2) if safety_vol is not None else None,
        }
    else:
        be_volume_out = {
            "value": None,
            "feasible": False,
            "reason": "单线索边际贡献 <= 0，单纯扩大流量无法实现盈亏平衡",
        }

    denom_price = converted * cfg.gross_margin * cfg.ltv_multiplier
    if denom_price > 1e-12:
        be_price = total_cost / denom_price
        safety_price = (cfg.unit_price - be_price) / cfg.unit_price * 100.0
        be_price_out: Dict[str, Any] = {
            "value": round(be_price, 4),
            "feasible": True,
            "safety_margin_pct": round(safety_price, 2),
        }
    else:
        be_price_out = {
            "value": None,
            "feasible": False,
            "reason": "有效转化客户数或毛利率为 0，无法通过提价实现盈亏平衡",
        }

    stage_breakevens: List[Dict[str, Any]] = []
    n = len(cfg.stages)
    for s_idx in range(n):
        v_enter = cfg.initial_volume
        for j in range(s_idx):
            v_enter *= cfg.stages[j].conversion_rate

        downstream_ltv_rate = 1.0
        downstream_var_cost = 0.0
        for i in range(s_idx + 1, n):
            downstream_var_cost += downstream_ltv_rate * cfg.stages[i].unit_cost
            downstream_ltv_rate *= cfg.stages[i].conversion_rate

        marginal_profit_per_unit_rs = v_enter * (ltv_gp * downstream_ltv_rate - downstream_var_cost)
        if abs(marginal_profit_per_unit_rs) > 1e-12:
            r_star = cfg.stages[s_idx].conversion_rate - (base_profit / marginal_profit_per_unit_rs)
            feasible = 0.0 <= r_star <= 1.0
            if feasible:
                note = "可行"
            elif r_star < 0.0:
                note = "该环节转化率即使降至 0% 整体仍盈利"
            else:
                note = "所需转化率超过 100%，单靠优化该环节无法盈亏平衡"
            stage_breakevens.append({
                "stage": cfg.stages[s_idx].name,
                "current_rate": round(cfg.stages[s_idx].conversion_rate, 6),
                "breakeven_rate": round(r_star, 8),
                "feasible_in_unit_interval": feasible,
                "note": note,
            })
        else:
            stage_breakevens.append({
                "stage": cfg.stages[s_idx].name,
                "current_rate": round(cfg.stages[s_idx].conversion_rate, 6),
                "breakeven_rate": None,
                "feasible_in_unit_interval": False,
                "note": "该环节对净利润的边际影响为 0",
            })

    return {
        "breakeven_initial_volume": be_volume_out,
        "breakeven_unit_price": be_price_out,
        "stage_breakeven_rates": stage_breakevens,
    }


def run_sensitivity(cfg: FunnelConfig, base_eval: Dict[str, Any]) -> Dict[str, Any]:
    pct = cfg.perturbation_pct
    base_profit = base_eval["_raw"]["net_profit"]
    base_roi = base_eval["roi"]
    levers: List[Dict[str, Any]] = []

    def record_lever(
        name: str,
        category: str,
        base_val: float,
        new_val: float,
        mod_cfg: FunnelConfig,
        direction_hint: str,
    ) -> None:
        if abs(new_val - base_val) <= 1e-12:
            return
        sim = evaluate_core(mod_cfg)
        new_profit = sim["_raw"]["net_profit"]
        delta_profit = new_profit - base_profit
        actual_rel_delta = (new_val - base_val) / base_val if abs(base_val) > 1e-12 else 0.0
        elasticity = (
            (delta_profit / abs(base_profit)) / actual_rel_delta
            if (abs(base_profit) > 1e-9 and abs(actual_rel_delta) > 1e-12)
            else None
        )
        new_roi = sim["roi"]
        delta_roi_pp = round((new_roi - base_roi) * 100.0, 2) if (new_roi is not None and base_roi is not None) else None

        levers.append({
            "lever": name,
            "category": category,
            "direction": direction_hint,
            "base_value": round(base_val, 4),
            "perturbed_value": round(new_val, 4),
            "actual_change_pct": round(actual_rel_delta * 100.0, 2),
            "new_net_profit": round(new_profit, 2),
            "delta_net_profit": round(delta_profit, 2),
            "delta_roi_pp": delta_roi_pp,
            "profit_elasticity": round(elasticity, 3) if elasticity is not None else None,
        })

    if cfg.initial_volume > 0:
        c = deepcopy(cfg)
        c.initial_volume = cfg.initial_volume * (1.0 + pct)
        record_lever("初始流量规模 (initial_volume)", "获客规模", cfg.initial_volume, c.initial_volume, c, f"+{pct*100:.0f}%")

    for idx, s in enumerate(cfg.stages):
        if 0.0 < s.conversion_rate < 1.0:
            c = deepcopy(cfg)
            new_r = min(1.0, s.conversion_rate * (1.0 + pct))
            c.stages[idx].conversion_rate = new_r
            record_lever(
                f"环节转化率: {s.name}",
                "漏斗转化",
                s.conversion_rate,
                new_r,
                c,
                f"+{pct*100:.0f}% (上限100%)",
            )

    c = deepcopy(cfg)
    c.unit_price = cfg.unit_price * (1.0 + pct)
    record_lever("客单价 (unit_price)", "定价与LTV", cfg.unit_price, c.unit_price, c, f"+{pct*100:.0f}%")

    if cfg.gross_margin < 1.0:
        c = deepcopy(cfg)
        new_m = min(1.0, cfg.gross_margin * (1.0 + pct))
        c.gross_margin = new_m
        record_lever("毛利率 (gross_margin)", "定价与LTV", cfg.gross_margin, new_m, c, f"+{pct*100:.0f}% (上限100%)")

    c = deepcopy(cfg)
    c.ltv_multiplier = cfg.ltv_multiplier * (1.0 + pct)
    record_lever("复购/续费乘数 (ltv_multiplier)", "定价与LTV", cfg.ltv_multiplier, c.ltv_multiplier, c, f"+{pct*100:.0f}%")

    if cfg.fixed_cost > 0:
        c = deepcopy(cfg)
        c.fixed_cost = max(0.0, cfg.fixed_cost * (1.0 - pct))
        record_lever("固定成本 (fixed_cost)", "成本压缩", cfg.fixed_cost, c.fixed_cost, c, f"-{pct*100:.0f}%")

    for idx, s in enumerate(cfg.stages):
        if s.unit_cost > 0:
            c = deepcopy(cfg)
            c.stages[idx].unit_cost = max(0.0, s.unit_cost * (1.0 - pct))
            record_lever(f"环节单客成本: {s.name}", "成本压缩", s.unit_cost, c.stages[idx].unit_cost, c, f"-{pct*100:.0f}%")

    levers.sort(key=lambda x: x["delta_net_profit"], reverse=True)
    for rank, item in enumerate(levers, start=1):
        item["rank"] = rank

    return {
        "perturbation_step_pct": round(pct * 100.0, 2),
        "top_1_pareto_lever": levers[0] if levers else None,
        "ranked_levers": levers,
    }


def simulate_funnel(cfg: FunnelConfig) -> Dict[str, Any]:
    validate_config(cfg)
    core = evaluate_core(cfg)
    breakevens = solve_breakevens(cfg, core)
    sensitivity = run_sensitivity(cfg, core)
    public_core = {k: v for k, v in core.items() if k != "_raw"}
    return {
        "metrics": public_core,
        "breakevens": breakevens,
        "sensitivity": sensitivity,
    }


def format_markdown(result: Dict[str, Any]) -> str:
    m = result["metrics"]
    be = result["breakevens"]
    sens = result["sensitivity"]
    top = sens["top_1_pareto_lever"]

    lines = [
        f"### 确定性漏斗与 ROI 推演报告 ({m['label']})",
        "",
        "#### 1. 核心财务与转化基石",
        f"- **总转化客户数**: `{m['converted_customers']}` (总转化率 `{m['overall_conversion_rate']*100:.2f}%`)",
        f"- **LTV 总营收 / LTV 毛利**: `{m['total_revenue']}` / `{m['total_gross_profit']}` (单客 LTV 毛利 `{m['ltv_gross_profit_per_customer']}`)",
        f"- **总成本**: `{m['total_cost']}` (固定 `{m['fixed_cost']}` + 变动 `{m['total_variable_cost']}`)",
        f"- **净利润 / ROI**: **`{m['net_profit']}`** / **`{m['roi_pct']}`**",
        f"- **获客成本 (CAC) / LTV:CAC**: `{m['cac']}` / `{m['ltv_to_cac']}`",
        "",
        "#### 2. 帕累托 Top 1 最高杠杆瓶颈",
    ]
    if top:
        lines.append(
            f"- **首选破局点**: `{top['lever']}` ({top['direction']}) -> 净利润提升 **`+{top['delta_net_profit']}`** "
            f"(ROI 变动 `{top['delta_roi_pp']} pp`, 利润弹性 `{top['profit_elasticity']}`)"
        )
    lines.extend([
        "",
        "#### 3. 盈亏平衡点与安全边际",
        f"- **盈亏平衡流量**: `{be['breakeven_initial_volume']['value']}` "
        f"(安全边际: `{be['breakeven_initial_volume'].get('safety_margin_pct', 'N/A')}%`)",
        f"- **盈亏平衡客单价**: `{be['breakeven_unit_price']['value']}` "
        f"(安全边际: `{be['breakeven_unit_price'].get('safety_margin_pct', 'N/A')}%`)",
        "",
        "| 漏斗环节 | 当前转化率 | 盈亏平衡转化率 | 判定 |",
        "| :--- | :--- | :--- | :--- |",
    ])
    for sb in be["stage_breakeven_rates"]:
        be_r = f"{sb['breakeven_rate']*100:.2f}%" if sb["breakeven_rate"] is not None else "N/A"
        lines.append(f"| {sb['stage']} | {sb['current_rate']*100:.2f}% | {be_r} | {sb['note']} |")

    lines.extend([
        "",
        f"#### 4. 全变量敏感性排序 (步长 {sens['perturbation_step_pct']}%)",
        "| 排名 | 杠杆变量 | 所属维度 | 变动方向 | 净利润增量 | 利润弹性 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for lv in sens["ranked_levers"]:
        lines.append(
            f"| #{lv['rank']} | {lv['lever']} | {lv['category']} | {lv['direction']} | "
            f"{lv['delta_net_profit']:+.2f} | {lv['profit_elasticity']} |"
        )
    return "\n".join(lines)


def run_self_tests() -> None:
    demo_cfg = FunnelConfig(
        initial_volume=1000.0,
        stages=[
            FunnelStage("线索->到店", 0.30, 15.0),
            FunnelStage("到店->体验", 0.80, 30.0),
            FunnelStage("体验->成交", 0.25, 10.0),
        ],
        unit_price=2980.0,
        gross_margin=0.65,
        ltv_multiplier=1.6,
        fixed_cost=25000.0,
    )
    out = simulate_funnel(demo_cfg)

    for idx, sb in enumerate(out["breakevens"]["stage_breakeven_rates"]):
        r_star = sb["breakeven_rate"]
        if r_star is not None and 0.0 <= r_star <= 1.0:
            test_cfg = deepcopy(demo_cfg)
            test_cfg.stages[idx].conversion_rate = r_star
            at_root = evaluate_core(test_cfg)
            assert abs(at_root["_raw"]["net_profit"]) < 1e-2, f"Root verification failed at stage {idx}: {at_root}"

    be_v = out["breakevens"]["breakeven_initial_volume"]["value"]
    if be_v is not None:
        v_cfg = deepcopy(demo_cfg)
        v_cfg.initial_volume = be_v
        assert abs(evaluate_core(v_cfg)["_raw"]["net_profit"]) < 1e-2

    deltas = [x["delta_net_profit"] for x in out["sensitivity"]["ranked_levers"]]
    assert deltas == sorted(deltas, reverse=True), "Sensitivity ranking order invariant violated"

    try:
        bad = deepcopy(demo_cfg)
        bad.stages[0].conversion_rate = 1.25
        validate_config(bad)
        raise AssertionError("Failed to reject conversion_rate > 1.0")
    except ValueError:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic Funnel Sensitivity & ROI Simulator")
    parser.add_argument("--input", type=str, help="Path to JSON config file")
    parser.add_argument("--json", type=str, help="Inline JSON config string")
    parser.add_argument("--demo", action="store_true", help="Run built-in demo funnel scenario")
    parser.add_argument("--format", choices=["json", "md"], default="json", help="Output format (default: json)")
    parser.add_argument("--self-test", action="store_true", help="Run built-in mathematical invariant tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        print("SELF-TEST PASSED: All analytical break-even & conservation invariants verified.")
        return 0

    if args.demo:
        payload: Dict[str, Any] = {
            "label": "线下体验课转化漏斗示例",
            "initial_volume": 1000,
            "stages": [
                {"name": "线索触达->预约到店", "conversion_rate": 0.30, "unit_cost": 15.0},
                {"name": "到店->体验课完课", "conversion_rate": 0.80, "unit_cost": 30.0},
                {"name": "体验课->正价课成交", "conversion_rate": 0.25, "unit_cost": 10.0},
            ],
            "unit_price": 2980.0,
            "gross_margin": 0.65,
            "ltv_multiplier": 1.6,
            "fixed_cost": 25000.0,
            "perturbation_pct": 0.10,
        }
    elif args.json:
        payload = json.loads(args.json)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            payload = json.load(f)
    else:
        parser.print_help(sys.stderr)
        return 2

    if "scenarios" in payload and isinstance(payload["scenarios"], list):
        results = [simulate_funnel(parse_config(item)) for item in payload["scenarios"]]
        if args.format == "md":
            print("\n\n---\n\n".join(format_markdown(r) for r in results))
        else:
            print(json.dumps({"scenarios": results}, ensure_ascii=False, indent=2))
    else:
        result = simulate_funnel(parse_config(payload))
        if args.format == "md":
            print(format_markdown(result))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
