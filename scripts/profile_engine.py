#!/usr/bin/env python3
"""
AI 环游 (AI Voyage) · 通用四源融合画像引擎 (profile_engine.py) — 0 Token 本地运行
完全配置驱动：动态读取 config/voyage_config.json（岛屿）与 config/concept_taxonomy.json（概念词典），
严格隐私脱敏，绝不将私人原文、客户名称或对话标题落盘到 profile/interest_graph.json。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
VOYAGE_CONFIG_JSON = ROOT_DIR / "config" / "voyage_config.json"
TAXONOMY_JSON = ROOT_DIR / "config" / "concept_taxonomy.json"
PROFILE_YAML = ROOT_DIR / "profile" / "explorer_profile.yaml"
INTEREST_GRAPH_JSON = ROOT_DIR / "profile" / "interest_graph.json"
LEDGER_PATH = ROOT_DIR / "data" / "ledger.json"
FEEDBACK_PATH = ROOT_DIR / "data" / "feedback.json"

ALLOWED_TEXT_EXTS = {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".ts", ".js", ".go", ".rs", ".sql"}
SIGNAL_FILENAME_EXTS = {".pptx", ".ppt", ".docx", ".doc", ".pdf", ".xlsx", ".csv"}
SKIP_DIR_NAMES = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
    "vendor", "sandbox", "obj", "bin", ".vs", ".vscode", ".idea", ROOT_DIR.name,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def parse_scalar(val: str) -> Any:
    v = val.strip()
    if v == "[]":
        return []
    if v == "{}":
        return {}
    if v.startswith('"') and v.endswith('"'):
        return v[1:-1].replace("\\\\", "\\")
    if v.startswith("'") and v.endswith("'"):
        return v[1:-1]
    low = v.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none", "~"):
        return None
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """零依赖轻量 YAML 解析器，支持注释、嵌套字典与列表。"""
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        cleaned = re.sub(r'\s+#(?=(?:[^"]*"[^"]*")*[^"]*$).*$', "", stripped)
        lines.append((indent, cleaned))

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(lines):
            return {}, idx
        indent, content = lines[idx]
        if content.startswith("- "):
            arr: list[Any] = []
            while idx < len(lines) and lines[idx][0] == indent and lines[idx][1].startswith("- "):
                arr.append(parse_scalar(lines[idx][1][2:].strip()))
                idx += 1
            return arr, idx

        obj: dict[str, Any] = {}
        while idx < len(lines):
            cur_indent, cur_line = lines[idx]
            if cur_indent < min_indent or cur_indent > indent or cur_line.startswith("- "):
                break
            if ":" not in cur_line:
                idx += 1
                continue
            key, rest = cur_line.split(":", 1)
            key, rest = key.strip(), rest.strip()
            idx += 1
            if rest == "":
                if idx < len(lines) and lines[idx][0] > cur_indent:
                    child, idx = parse_block(idx, lines[idx][0])
                    obj[key] = child
                else:
                    obj[key] = {}
            else:
                obj[key] = parse_scalar(rest)
        return obj, idx

    result, _ = parse_block(0, 0)
    return result if isinstance(result, dict) else {}


def load_profile_config() -> dict[str, Any]:
    if not PROFILE_YAML.exists():
        return {}
    return parse_simple_yaml(PROFILE_YAML.read_text(encoding="utf-8"))


def match_concepts(text: str, concepts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    low = text.lower()
    hits = []
    for c in concepts:
        count = sum(1 for p in c.get("patterns", []) if p.lower() in low)
        if count > 0:
            hits.append({"concept": c, "hits": count})
    return hits


def days_since_iso(iso_str: str | None) -> float:
    if not iso_str:
        return 30.0
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return max(0.0, (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).total_seconds() / 86400.0)
    except Exception:
        return 30.0


def fetch_sanitized_conversation_signals(
    concepts: list[dict[str, Any]],
    domain_ids: list[str],
    max_items: int = 40,
) -> tuple[dict[str, float], dict[str, float], dict[str, Any]]:
    """可选：若运行在支持本地 ConversationService 的 Agent 环境中且用户显式启用，仅提炼脱敏主题统计。"""
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS")
    tok = os.environ.get("ANTIGRAVITY_CSRF_TOKEN")
    concept_heat: dict[str, float] = {}
    domain_heat: dict[str, float] = {k: 0.0 for k in domain_ids}
    audit = {"status": "skipped_no_env", "conversations_analyzed": 0, "privacy_mode": "sanitized_buckets_only"}

    if not addr or not tok:
        return concept_heat, domain_heat, audit

    try:
        req = urllib.request.Request(
            f"http://{addr}/product.v1.ConversationService/ListConversations",
            data=json.dumps({"pageSize": min(max_items, 100), "includeArchived": False}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": tok,
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        analyzed = 0
        for conv in data.get("conversations", []):
            title = (conv.get("annotations") or {}).get("title") or (conv.get("state") or {}).get("summary") or ""
            updated = (conv.get("state") or {}).get("updateTime") or (conv.get("metadata") or {}).get("createTime")
            if not title:
                continue
            analyzed += 1
            decay = math.exp(-days_since_iso(updated) / 14.0)
            for hit in match_concepts(title, concepts):
                cid = hit["concept"]["id"]
                dom = hit["concept"]["domain"]
                score = min(2.0, hit["hits"]) * decay
                concept_heat[cid] = concept_heat.get(cid, 0.0) + score
                if dom in domain_heat:
                    domain_heat[dom] += score * 0.85

        audit = {"status": "synced", "conversations_analyzed": analyzed, "privacy_mode": "sanitized_buckets_only"}
    except Exception as e:
        audit = {"status": f"unavailable ({str(e)[:60]})", "conversations_analyzed": 0, "privacy_mode": "sanitized_buckets_only"}

    return concept_heat, domain_heat, audit


def scan_authorized_folders(
    folders: list[str],
    concepts: list[dict[str, Any]],
    domain_ids: list[str],
    max_files_per_folder: int = 250,
) -> tuple[dict[str, float], dict[str, float], dict[str, Any]]:
    concept_score: dict[str, float] = {}
    domain_score: dict[str, float] = {k: 0.0 for k in domain_ids}
    total_scanned = 0
    valid_dirs = 0

    for raw_dir in folders:
        p = Path(raw_dir)
        if not p.exists() or not p.is_dir():
            continue
        valid_dirs += 1
        dir_scanned = 0
        for cur_root, dirnames, filenames in os.walk(p):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES and not d.startswith(".")]
            for hit in match_concepts(Path(cur_root).name, concepts):
                cid, dom = hit["concept"]["id"], hit["concept"]["domain"]
                concept_score[cid] = concept_score.get(cid, 0.0) + 0.12
                if dom in domain_score:
                    domain_score[dom] += 0.08

            for fname in filenames:
                if dir_scanned >= max_files_per_folder:
                    break
                fp = Path(cur_root) / fname
                ext = fp.suffix.lower()
                if ext not in ALLOWED_TEXT_EXTS and ext not in SIGNAL_FILENAME_EXTS:
                    continue
                snippet = fname
                if ext in ALLOWED_TEXT_EXTS:
                    try:
                        snippet = fname + "\n" + fp.read_text(encoding="utf-8", errors="ignore")[:3000]
                    except Exception:
                        pass
                dir_scanned += 1
                total_scanned += 1
                for hit in match_concepts(snippet, concepts):
                    cid, dom = hit["concept"]["id"], hit["concept"]["domain"]
                    val = min(1.0, hit["hits"] * 0.25)
                    concept_score[cid] = concept_score.get(cid, 0.0) + val
                    if dom in domain_score:
                        domain_score[dom] += val * 0.35
            if dir_scanned >= max_files_per_folder:
                break

    norm_concepts = {cid: round(math.log1p(v) * 1.35, 3) for cid, v in concept_score.items()}
    norm_domains = {dom: round(math.log1p(v) * 1.15, 3) for dom, v in domain_score.items()}
    return norm_concepts, norm_domains, {
        "authorized_folders_configured": len(folders),
        "authorized_folders_accessible": valid_dirs,
        "files_scanned_sanitized": total_scanned,
        "privacy_mode": "sanitized_buckets_only",
    }


def compute_ledger_and_feedback(domain_ids: list[str], cooldown_days: int) -> tuple[dict[str, float], dict[str, float], dict[str, Any]]:
    domain_feedback = {k: 0.0 for k in domain_ids}
    domain_cooldown = {k: 0.0 for k in domain_ids}

    ledger = load_json(LEDGER_PATH, {"items": {}})
    feedback = load_json(FEEDBACK_PATH, {"votes": []})
    items = ledger.get("items") or {}

    for item in items.values():
        dom = item.get("domain_id")
        if dom not in domain_feedback:
            continue
        status = item.get("status", "candidate")
        age = days_since_iso(item.get("discovered_at"))
        if status == "deep_dived":
            domain_feedback[dom] += 1.5
        elif status == "selected":
            domain_feedback[dom] += 0.9
        elif status == "skipped":
            domain_feedback[dom] -= 0.8
            if age < cooldown_days:
                domain_cooldown[dom] += 0.35
        if age < max(3, cooldown_days / 2):
            domain_cooldown[dom] += 0.12

    for vote in feedback.get("votes", []):
        dom = vote.get("domain_id") or (items.get(vote.get("item_id")) or {}).get("domain_id")
        if dom in domain_feedback:
            domain_feedback[dom] += 1.0 if vote.get("vote") == "up" else -0.9

    return domain_feedback, domain_cooldown, {
        "ledger_items_evaluated": len(items),
        "explicit_votes": len(feedback.get("votes", [])),
    }


def build_interest_graph() -> dict[str, Any]:
    voyage_cfg = load_json(VOYAGE_CONFIG_JSON, {})
    domains_cfg = voyage_cfg.get("domains") or []
    domain_meta = {d["id"]: d["name"] for d in domains_cfg}
    domain_ids = list(domain_meta.keys())

    taxonomy_cfg = load_json(TAXONOMY_JSON, {})
    concepts = taxonomy_cfg.get("concepts") or []

    cfg = load_profile_config()
    sources_cfg = cfg.get("sources") or {}
    algo_cfg = cfg.get("exploration_algorithm") or {}
    base_weights = cfg.get("domain_base_weights") or {d["id"]: d.get("weight", 1.0) for d in domains_cfg}

    concept_totals: dict[str, float] = {c["id"]: 0.0 for c in concepts}
    domain_static: dict[str, float] = {k: 0.0 for k in domain_ids}

    static_files_loaded = []
    for key, weight in [("org_dossier_path", 0.35), ("personal_bio_path", 0.50)]:
        rel = sources_cfg.get(key)
        if not rel:
            continue
        fp = ROOT_DIR / str(rel)
        if fp.exists():
            text = fp.read_text(encoding="utf-8", errors="ignore")
            static_files_loaded.append(str(rel))
            for hit in match_concepts(text, concepts):
                cid, dom = hit["concept"]["id"], hit["concept"]["domain"]
                val = min(3.0, hit["hits"] * 0.55) * weight
                concept_totals[cid] += val
                if dom in domain_static:
                    domain_static[dom] += val * 0.45

    auth_folders = sources_cfg.get("authorized_folders") or []
    folder_concepts, folder_domains, folder_audit = scan_authorized_folders(auth_folders, concepts, domain_ids)
    for cid, v in folder_concepts.items():
        concept_totals[cid] = concept_totals.get(cid, 0.0) + v * 0.75

    conv_concepts: dict[str, float] = {}
    conv_domains: dict[str, float] = {k: 0.0 for k in domain_ids}
    conv_audit: dict[str, Any] = {"status": "disabled_by_default", "conversations_analyzed": 0}
    if sources_cfg.get("enable_conversation_sync", False):
        conv_concepts, conv_domains, conv_audit = fetch_sanitized_conversation_signals(
            concepts, domain_ids, int(sources_cfg.get("conversation_max_items") or 40)
        )
        for cid, v in conv_concepts.items():
            concept_totals[cid] = concept_totals.get(cid, 0.0) + v * 1.15

    cooldown_days = int(algo_cfg.get("cooldown_days") or 14)
    fb_domains, cd_domains, fb_audit = compute_ledger_and_feedback(domain_ids, cooldown_days)

    domain_scores: dict[str, dict[str, Any]] = {}
    max_recent = max([conv_domains[d] + folder_domains[d] for d in domain_ids] + [0.1])

    for d_id, d_name in domain_meta.items():
        base_w = float(base_weights.get(d_id, 1.0))
        recent_heat = round(conv_domains[d_id] + folder_domains[d_id], 3)
        static_sig = round(domain_static[d_id], 3)
        fb_delta = round(fb_domains[d_id], 3)
        cd_pen = round(min(0.8, cd_domains[d_id]), 3)

        recency_ratio = recent_heat / max_recent if max_recent > 0 else 0.0
        exploit_raw = base_w * 3.8 + recency_ratio * 3.2 + min(2.0, static_sig) + fb_delta * 0.6 - cd_pen
        exploit_score = round(max(1.0, min(10.0, exploit_raw)), 2)

        blindspot_raw = base_w * 4.2 + (1.0 - recency_ratio) * 4.2 - cd_pen * 1.2
        blindspot_score = round(max(1.0, min(10.0, blindspot_raw)), 2)

        domain_scores[d_id] = {
            "id": d_id,
            "name": d_name,
            "base_weight": base_w,
            "recent_heat": recent_heat,
            "dossier_signal": static_sig,
            "feedback_delta": fb_delta,
            "cooldown_penalty": cd_pen,
            "exploit_score": exploit_score,
            "blindspot_score": blindspot_score,
        }

    concept_lookup = {c["id"]: c for c in concepts}
    ranked_concepts = []
    for cid, total in sorted(concept_totals.items(), key=lambda kv: kv[1], reverse=True):
        c = concept_lookup[cid]
        ranked_concepts.append({
            "id": cid,
            "label": c["label"],
            "domain": c["domain"],
            "score": round(total, 2),
            "recent_conv_heat": round(conv_concepts.get(cid, 0.0), 2),
            "search_terms": c.get("search_terms", []),
        })

    ranked_blindspots = sorted(domain_scores.values(), key=lambda x: x["blindspot_score"], reverse=True)

    graph = {
        "generated_at": now_iso(),
        "owner": cfg.get("owner") or {},
        "algorithm": {
            "exploit_ratio": float(algo_cfg.get("exploit_ratio") or 0.70),
            "adjacent_explore_ratio": float(algo_cfg.get("adjacent_explore_ratio") or 0.20),
            "serendipity_ratio": float(algo_cfg.get("serendipity_ratio") or 0.10),
            "cooldown_days": cooldown_days,
        },
        "token_budgets": cfg.get("token_budgets") or {},
        "domain_scores": domain_scores,
        "top_hot_concepts": ranked_concepts,
        "blindspot_ranking": [{"id": d["id"], "name": d["name"], "blindspot_score": d["blindspot_score"]} for d in ranked_blindspots],
        "source_audit": {
            "static_files_loaded": static_files_loaded,
            "conversation_sync": conv_audit,
            "authorized_folders": folder_audit,
            "feedback_loop": fb_audit,
        },
    }

    INTEREST_GRAPH_JSON.parent.mkdir(parents=True, exist_ok=True)
    INTEREST_GRAPH_JSON.write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
    return graph


def record_feedback(item_id: str, vote: str, note: str = "") -> None:
    data = load_json(FEEDBACK_PATH, {"votes": []})
    data.setdefault("votes", []).append({
        "timestamp": now_iso(),
        "item_id": item_id,
        "vote": vote,
        "note": note,
    })
    FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    FEEDBACK_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Recorded feedback ({vote}) for '{item_id}'. Rebuilding interest graph...")
    build_interest_graph()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI 环游 (AI Voyage) · 四源融合画像引擎（0-Token 脱敏计算）")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("build", help="重新聚合已启用数据源并生成 profile/interest_graph.json")

    p_fb = sub.add_parser("feedback", help="录入对某个宝藏的正负反馈以训练兴趣图谱")
    p_fb.add_argument("--id", required=True)
    p_fb.add_argument("--vote", choices=["up", "down"], required=True)
    p_fb.add_argument("--note", default="")

    args = parser.parse_args()
    if args.cmd == "feedback":
        record_feedback(args.id, args.vote, args.note)
        return 0

    graph = build_interest_graph()
    print(f"\n=== AI 环游 · 个人意图画像图谱已刷新 ({graph['generated_at']}) ===")
    for d in sorted(graph["domain_scores"].values(), key=lambda x: x["exploit_score"], reverse=True):
        print(f"  - {d['name']:18s} | Exploit: {d['exploit_score']:4.2f} | Blindspot: {d['blindspot_score']:4.2f}")
    print(f"[OK] Saved: {INTEREST_GRAPH_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
