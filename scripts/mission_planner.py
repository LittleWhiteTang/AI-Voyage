#!/usr/bin/env python3
"""
AI 环游 (AI Voyage) · 通用 70/20/10 探索决策器与 Token 预算护栏生成器 (mission_planner.py)
支持四态派遣：
1. 默认静默（无参数 / --unattended）：按 70/20/10 算法 + 经济夜巡档(40k)生成任务书
2. 指定岛屿（--domains frontier,harbor）
3. 临时脑洞专题（--ideate / --pick-idea 1..3）：按当前热点×盲区动态交叉合成
4. 自由输入方向（--custom "任意想探索的主题"）
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
VOYAGE_CONFIG_JSON = ROOT_DIR / "config" / "voyage_config.json"
INTEREST_GRAPH_JSON = ROOT_DIR / "profile" / "interest_graph.json"
MISSIONS_DIR = ROOT_DIR / "data" / "missions"
LATEST_JSON = MISSIONS_DIR / "latest_mission_plan.json"
LATEST_MD = MISSIONS_DIR / "latest_mission_plan.md"

SERENDIPITY_QUERIES = [
    "open source tool framework stars:>500 pushed:>2026-10-01",
    "developer workflow automation stars:>400 pushed:>2026-10-01",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def ensure_interest_graph() -> dict[str, Any]:
    if not INTEREST_GRAPH_JSON.exists():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import profile_engine  # type: ignore
        return profile_engine.build_interest_graph()
    return load_json(INTEREST_GRAPH_JSON, {})


def generate_temporary_ideas(graph: dict[str, Any], voyage_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    domains = voyage_cfg.get("domains") or []
    dom_map = {d["id"]: d for d in domains}
    hot = graph.get("top_hot_concepts") or []
    blind = graph.get("blindspot_ranking") or []

    h1 = hot[0] if len(hot) > 0 else {"label": "前沿自动化工作流", "domain": domains[0]["id"], "search_terms": ["open source workflow automation"]}
    h2 = hot[1] if len(hot) > 1 else {"label": "效率工具与演示表达", "domain": domains[1]["id"], "search_terms": ["developer productivity cli"]}
    cross_blinds = [b for b in blind if b["id"] != h1.get("domain")]
    b1 = (cross_blinds or blind)[0] if (cross_blinds or blind) else {"id": domains[-1]["id"], "name": domains[-1]["name"]}

    d_all_ids = [d["id"] for d in domains]
    return [
        {
            "id": 1,
            "title": f"跨界融合：将「{h1['label']}」接入「{b1['name']}」底座",
            "why_now": f"交叉组合当前最高权重主题与近期补盲重点「{b1['name']}」，兼顾实用性与破圈故事感。",
            "domains": [h1.get("domain", d_all_ids[0]), b1["id"]],
            "queries": (h1.get("search_terms") or ["open source automation"])[:1] + (dom_map.get(b1["id"], {}).get("queries") or [])[:1],
            "hn_queries": [h1["label"], b1["name"]],
        },
        {
            "id": 2,
            "title": f"5 分钟高燃 Demo 专题：聚焦「{h2['label']}」的轻量开源利器",
            "why_now": "挑选可本地隔离实测（Level A）的工具，快速产出带演示脚本的实战卡片。",
            "domains": [h2.get("domain", d_all_ids[min(1, len(d_all_ids)-1)])],
            "queries": (h2.get("search_terms") or ["developer cli tool"])[:2],
            "hn_queries": ["Show HN cli", "developer productivity"],
        },
        {
            "id": 3,
            "title": f"补盲深潜：{b1['name']} 高赞开源最佳实践与避坑指南",
            "why_now": f"系统检测到「{b1['name']}」近期触达偏低，定向补盲防止视野单一。",
            "domains": [b1["id"]],
            "queries": (dom_map.get(b1["id"], {}).get("queries") or ["self-hosted open source stars:>400"])[:2],
            "hn_queries": ["self-hosted", "open source architecture"],
        },
    ]


def resolve_budget(graph: dict[str, Any], tier: str | None, max_tokens_override: int | None, unattended: bool) -> dict[str, Any]:
    budgets_cfg = graph.get("token_budgets") or {}
    tiers = budgets_cfg.get("tiers") or {}
    default_tier = budgets_cfg.get("default_night_tier" if unattended else "default_day_tier") or "eco"
    chosen_tier = tier if tier in tiers else default_tier
    t_cfg = tiers.get(chosen_tier) or {
        "label": "经济夜巡档（默认）",
        "max_tokens": 40000,
        "max_web_searches": 4,
        "max_readme_reads": 0,
        "target_candidates": 4,
        "auto_pre_deep_dive": False,
        "description": "0-Token 本地粗排 + 4 次精准口碑核查",
    }
    soft_ratio = float(budgets_cfg.get("soft_stop_ratio") or 0.80)
    max_tok = int(max_tokens_override) if max_tokens_override else int(t_cfg.get("max_tokens") or 40000)
    soft_tok = int(max_tok * soft_ratio)
    return {
        "tier": chosen_tier,
        "label": t_cfg.get("label", chosen_tier),
        "max_tokens": max_tok,
        "soft_stop_tokens": soft_tok,
        "soft_stop_ratio": soft_ratio,
        "max_web_searches": int(t_cfg.get("max_web_searches") or 4),
        "max_readme_reads": int(t_cfg.get("max_readme_reads") or 0),
        "target_candidates": int(t_cfg.get("target_candidates") or 4),
        "auto_pre_deep_dive": bool(t_cfg.get("auto_pre_deep_dive", False)),
        "description": t_cfg.get("description", ""),
        "stop_loss_rule": (
            f"硬上限 {max_tok:,} Tokens；达到 80%（{soft_tok:,} Tokens）或用尽 "
            f"{int(t_cfg.get('max_web_searches') or 4)} 次联网核查后，立即收敛落盘。"
        ),
    }


def plan_mission(
    graph: dict[str, Any],
    voyage_cfg: dict[str, Any],
    domains_arg: list[str] | None,
    custom_topic: str | None,
    pick_idea: int | None,
    budget_tier: str | None,
    max_tokens_override: int | None,
    unattended: bool,
) -> dict[str, Any]:
    domains_cfg = voyage_cfg.get("domains") or []
    dom_map = {d["id"]: d for d in domains_cfg}
    all_dom_ids = list(dom_map.keys())
    ideas = generate_temporary_ideas(graph, voyage_cfg)
    budget = resolve_budget(graph, budget_tier, max_tokens_override, unattended)
    domain_scores = graph.get("domain_scores") or {}
    hot_concepts = graph.get("top_hot_concepts") or []
    blindspots = graph.get("blindspot_ranking") or []

    ranked_exploit = sorted(domain_scores.values(), key=lambda x: x["exploit_score"], reverse=True)
    primary_domains = [d["id"] for d in ranked_exploit[:2]] if ranked_exploit else all_dom_ids[:2]
    blindspot_domain = blindspots[0]["id"] if blindspots else all_dom_ids[-1]

    slots: list[dict[str, Any]] = []
    mode = "default_70_20_10"
    mission_title = "默认智能巡航 · 70% 精准狙击 + 20% 盲区补齐 + 10% 黑马破圈"

    if custom_topic:
        mode = "custom_input"
        mission_title = f"自由定向探索：{custom_topic}"
        slots.append({
            "slot": "exploit_70",
            "label": "🎯 70% 自由定向狙击",
            "ratio": 0.70,
            "domains": domains_arg or primary_domains,
            "queries": [f"{custom_topic} stars:>40", f"{custom_topic} open source stars:>20"],
            "hn_queries": [custom_topic],
            "rationale": f"严格围绕用户输入的探索方向「{custom_topic}」展开定向寻宝。",
        })
        slots.append({
            "slot": "adjacent_20",
            "label": "🧭 20% 互补岛屿扩展",
            "ratio": 0.20,
            "domains": [blindspot_domain],
            "queries": (dom_map.get(blindspot_domain, {}).get("queries") or [])[:1],
            "hn_queries": voyage_cfg.get("hn_queries", ["open source"])[:2],
            "rationale": f"同步补充「{dom_map.get(blindspot_domain, {}).get('name', blindspot_domain)}」的互补视角。",
        })
        slots.append({
            "slot": "serendipity_10",
            "label": "⚡ 10% 黑马破圈雷达",
            "ratio": 0.10,
            "domains": [all_dom_ids[0]],
            "queries": SERENDIPITY_QUERIES[:1],
            "hn_queries": ["Show HN"],
            "rationale": "保留 10% 带宽发现跨领域高赞黑马。",
        })
    elif pick_idea is not None:
        chosen = next((i for i in ideas if i["id"] == pick_idea), ideas[0])
        mode = "temporary_idea"
        mission_title = f"临时脑洞专题 #{chosen['id']}：{chosen['title']}"
        slots.append({
            "slot": "exploit_70",
            "label": "🎯 70% 临时专题主攻",
            "ratio": 0.70,
            "domains": chosen["domains"],
            "queries": chosen["queries"],
            "hn_queries": chosen["hn_queries"],
            "rationale": chosen["why_now"],
        })
        slots.append({
            "slot": "adjacent_20",
            "label": "🧭 20% 盲区互补",
            "ratio": 0.20,
            "domains": [blindspot_domain],
            "queries": (dom_map.get(blindspot_domain, {}).get("queries") or [])[:1],
            "hn_queries": ["open source"],
            "rationale": "同步观察近期低频互补领域。",
        })
        slots.append({
            "slot": "serendipity_10",
            "label": "⚡ 10% 黑马破圈",
            "ratio": 0.10,
            "domains": [all_dom_ids[0]],
            "queries": SERENDIPITY_QUERIES[:1],
            "hn_queries": ["Show HN"],
            "rationale": "防止视野过窄。",
        })
    elif domains_arg:
        mode = "selected_domains"
        dom_names = [dom_map.get(d, {}).get("name", d) for d in domains_arg]
        mission_title = f"指定岛屿巡航：{' / '.join(dom_names)}"
        q_list = []
        for d in domains_arg:
            q_list.extend((dom_map.get(d, {}).get("queries") or [])[:2])
        slots.append({
            "slot": "exploit_70",
            "label": "🎯 80% 指定岛屿精探",
            "ratio": 0.80,
            "domains": domains_arg,
            "queries": q_list[:4],
            "hn_queries": [d for d in domains_arg],
            "rationale": f"严格限定在用户选定的探索版块（{'、'.join(dom_names)}）内巡航。",
        })
        slots.append({
            "slot": "serendipity_10",
            "label": "⚡ 20% 跨界灵感补充",
            "ratio": 0.20,
            "domains": [blindspot_domain],
            "queries": SERENDIPITY_QUERIES[:1],
            "hn_queries": ["Show HN"],
            "rationale": "附带 1 个跨界灵感便于横向对比。",
        })
    else:
        exploit_queries: list[str] = []
        for d in primary_domains:
            exploit_queries.extend((dom_map.get(d, {}).get("queries") or [])[:1])
        if hot_concepts and hot_concepts[0].get("search_terms"):
            exploit_queries.append(hot_concepts[0]["search_terms"][0] + " stars:>200")
        slots.append({
            "slot": "exploit_70",
            "label": "🎯 70% 画像精准狙击",
            "ratio": 0.70,
            "domains": primary_domains,
            "queries": exploit_queries[:3],
            "hn_queries": voyage_cfg.get("hn_queries", ["Show HN"])[:3],
            "rationale": (
                f"基于当前兴趣图谱，主攻权重最高的 "
                f"{' & '.join(dom_map.get(d, {}).get('name', d) for d in primary_domains)}。"
            ),
        })
        slots.append({
            "slot": "adjacent_20",
            "label": "🧭 20% 30天盲区补齐",
            "ratio": 0.20,
            "domains": [blindspot_domain],
            "queries": (dom_map.get(blindspot_domain, {}).get("queries") or [])[:2],
            "hn_queries": ["self-hosted", "open source"],
            "rationale": f"「{dom_map.get(blindspot_domain, {}).get('name', blindspot_domain)}」近期触达偏低，自动留出 20% 补盲防茧房。",
        })
        slots.append({
            "slot": "serendipity_10",
            "label": "⚡ 10% 全网黑马破圈",
            "ratio": 0.10,
            "domains": [all_dom_ids[0]],
            "queries": SERENDIPITY_QUERIES[:1],
            "hn_queries": ["Show HN open source"],
            "rationale": "留出 10% 惊喜席位发现近期破圈新星。",
        })

    plan = {
        "generated_at": now_iso(),
        "mission_id": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d-%H%M"),
        "mode": mode,
        "unattended": unattended,
        "mission_title": mission_title,
        "budget_guardrail": budget,
        "slots": slots,
        "temporary_ideas": ideas,
        "profile_snapshot": {
            "top_hot_concepts": [c["label"] for c in hot_concepts[:4]],
            "blindspot_top": dom_map.get(blindspot_domain, {}).get("name", blindspot_domain),
        },
    }

    MISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    LATEST_JSON.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    LATEST_MD.write_text(render_plan_markdown(plan), encoding="utf-8")
    return plan


def render_plan_markdown(plan: dict[str, Any]) -> str:
    b = plan["budget_guardrail"]
    lines = [
        f"# AI 环游 · 探索任务书（`{plan['mission_id']}`）",
        "",
        f"- **任务主题**：{plan['mission_title']}",
        f"- **Token 预算档位**：**{b['label']}**（硬上限 `{b['max_tokens']:,}` ｜ 80% 软熔断 `{b['soft_stop_tokens']:,}`）",
        f"- **熔断规则**：{b['stop_loss_rule']}",
        "",
        "## 70 / 20 / 10 探索槽位分配",
        "",
    ]
    for s in plan["slots"]:
        lines.append(f"### {s['label']}（占比 {int(s['ratio']*100)}%）")
        lines.append(f"- **目标岛屿**：`{', '.join(s['domains'])}`")
        lines.append(f"- **依据**：{s['rationale']}")
        lines.append(f"- **检索词**：`{'` ; `'.join(s['queries'])}`")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI 环游 (AI Voyage) · 70/20/10 探索决策器与 Token 护栏")
    parser.add_argument("--domains", help="逗号分隔的岛屿 ID（留空则按默认 70/20/10）")
    parser.add_argument("--custom", help="自由输入临时探索方向")
    parser.add_argument("--ideate", action="store_true", help="展示动态生成的临时脑洞专题")
    parser.add_argument("--pick-idea", type=int, choices=[1, 2, 3], help="选用指定临时专题")
    parser.add_argument("--budget", choices=["eco", "standard", "flagship"], help="Token 预算档位")
    parser.add_argument("--max-tokens", type=int, help="自定义 Token 硬上限")
    parser.add_argument("--unattended", action="store_true", help="无人值守默认模式")
    args = parser.parse_args()

    voyage_cfg = load_json(VOYAGE_CONFIG_JSON, {})
    graph = ensure_interest_graph()

    if args.ideate:
        for idea in generate_temporary_ideas(graph, voyage_cfg):
            print(f"{idea['id']}. {idea['title']}\n   依据：{idea['why_now']}")
        return 0

    domains_list = [x.strip() for x in args.domains.split(",") if x.strip()] if args.domains else None
    plan = plan_mission(graph, voyage_cfg, domains_list, args.custom, args.pick_idea, args.budget, args.max_tokens, args.unattended)
    b = plan["budget_guardrail"]
    print(f"[OK] Mission plan '{plan['mission_id']}' -> {plan['mission_title']} | Budget: {b['label']} ({b['max_tokens']:,} Tokens)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
