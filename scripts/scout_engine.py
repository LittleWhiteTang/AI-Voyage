#!/usr/bin/env python3
"""
AI 环游 (AI Voyage) · 通用 0-Token 全网侦察引擎 (scout_engine.py)
零外部依赖（纯 Python 标准库）：
- GitHub Repositories API + Hacker News Algolia API 实时抓取
- 基于 data/ledger.json 自动去重
- 联动 mission_plan.json 与 profile/interest_graph.json 执行 70/20/10 分层保底配额取样
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config" / "voyage_config.json"
LEDGER_PATH = ROOT_DIR / "data" / "ledger.json"
INTEREST_GRAPH_PATH = ROOT_DIR / "profile" / "interest_graph.json"

GENERAL_PRACTICAL_KEYWORDS = [
    "open-source", "cli", "sdk", "plugin", "workflow", "automation",
    "demo", "template", "example", "tutorial", "self-hosted", "local-first", "framework"
]


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def http_get_json(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> tuple[dict[str, Any] | None, str | None]:
    req_headers = {"User-Agent": "AI-Voyage-OpenSource/1.0", "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace")), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return None, str(e)


def canonical_url(url: str) -> str:
    return url.strip().rstrip("/").lower()


def days_since(iso_str: str | None) -> int:
    if not iso_str:
        return 365
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return max(0, (datetime.now(timezone.utc) - dt).days)
    except Exception:
        return 180


def score_github_repo(
    repo: dict[str, Any],
    domain_cfg: dict[str, Any],
    interest_graph: dict[str, Any],
    slot_type: str = "exploit_70",
) -> tuple[float, dict[str, float]]:
    stars = int(repo.get("stargazers_count") or 0)
    forks = int(repo.get("forks_count") or 0)
    pushed_days = days_since(repo.get("pushed_at"))
    text_blob = " ".join([
        str(repo.get("full_name") or ""),
        str(repo.get("description") or ""),
        " ".join(repo.get("topics") or []),
    ]).lower()

    pop_score = min(10.0, math.log10(max(stars, 1) + 1) * 1.65 + math.log10(max(forks, 1) + 1) * 0.45)
    fresh_score = 9.8 if pushed_days <= 7 else (8.8 if pushed_days <= 30 else (7.4 if pushed_days <= 90 else (5.5 if pushed_days <= 180 else 3.0)))

    domain_hits = sum(1 for kw in domain_cfg.get("keywords", []) if kw.lower() in text_blob)
    practical_hits = sum(1 for kw in GENERAL_PRACTICAL_KEYWORDS if kw in text_blob)
    fit_score = min(9.8, 3.6 + domain_hits * 1.2 + practical_hits * 0.45)

    profile_score = 5.5
    d_scores = (interest_graph.get("domain_scores") or {}).get(domain_cfg["id"]) or {}
    if d_scores:
        if slot_type == "adjacent_20":
            profile_score = float(d_scores.get("blindspot_score") or 6.5)
        elif slot_type == "serendipity_10":
            profile_score = 7.0 + (1.2 if pushed_days <= 14 else 0.0)
        else:
            profile_score = float(d_scores.get("exploit_score") or 6.5)

    for c in (interest_graph.get("top_hot_concepts") or [])[:4]:
        terms = " ".join(c.get("search_terms") or []).lower().split()
        if any(len(t) > 3 and t in text_blob for t in terms):
            profile_score = min(9.8, profile_score + 0.5)

    license_bonus = 0.25 if bool((repo.get("license") or {}).get("spdx_id")) else 0.0
    total = round(min(9.9, pop_score * 0.28 + fresh_score * 0.22 + fit_score * 0.28 + profile_score * 0.22 + license_bonus), 2)
    return total, {
        "popularity": round(pop_score, 2),
        "freshness": round(fresh_score, 2),
        "domain_fit": round(fit_score, 2),
        "profile_match": round(profile_score, 2),
    }


def fetch_github_by_plan(
    query_tasks: list[dict[str, Any]],
    domain_map: dict[str, dict[str, Any]],
    interest_graph: dict[str, Any],
    per_query: int,
    seen_urls: set[str],
) -> tuple[list[dict[str, Any]], list[str]]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    results: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []

    for task in query_tasks:
        q = task["query"]
        domain_cfg = domain_map.get(task["domain_id"]) or next(iter(domain_map.values()))
        slot_type = task.get("slot", "exploit_70")
        slot_label = task.get("slot_label", "🎯 70% 精准狙击")

        params = urllib.parse.urlencode({
            "q": q,
            "sort": "updated" if "stars:>" in q else "stars",
            "order": "desc",
            "per_page": per_query,
        })
        data, err = http_get_json(f"https://api.github.com/search/repositories?{params}", headers=headers)
        if err:
            warnings.append(f"GitHub query failed [{q}]: {err}")
            time.sleep(0.8)
            continue

        for repo in (data or {}).get("items", []):
            if repo.get("archived") or repo.get("disabled"):
                continue
            html_url = repo.get("html_url") or ""
            c_url = canonical_url(html_url)
            if not c_url or c_url in seen_urls:
                continue
            score, breakdown = score_github_repo(repo, domain_cfg, interest_graph, slot_type)
            if c_url in results and results[c_url]["score"] >= score:
                continue
            results[c_url] = {
                "source": "github",
                "name": repo.get("full_name"),
                "short_name": repo.get("name"),
                "url": html_url,
                "domain_id": domain_cfg["id"],
                "domain_name": domain_cfg["name"],
                "slot": slot_type,
                "slot_label": slot_label,
                "description": (repo.get("description") or "").strip(),
                "stars": int(repo.get("stargazers_count") or 0),
                "forks": int(repo.get("forks_count") or 0),
                "language": repo.get("language") or "Multi",
                "license": (repo.get("license") or {}).get("spdx_id") or "Unknown",
                "topics": repo.get("topics") or [],
                "pushed_at": (repo.get("pushed_at") or "")[:10],
                "days_since_push": days_since(repo.get("pushed_at")),
                "score": score,
                "score_breakdown": breakdown,
                "query_matched": q,
            }
        time.sleep(0.6 if not token else 0.2)

    return sorted(results.values(), key=lambda x: (x["score"], x["stars"]), reverse=True), warnings


def fetch_hn_signals(queries: list[str], seen_urls: set[str], limit_per_query: int = 5) -> tuple[list[dict[str, Any]], list[str]]:
    results: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []
    for q in list(dict.fromkeys([x for x in queries if x]))[:6]:
        params = urllib.parse.urlencode({"query": q, "tags": "story", "numericFilters": "points>40", "hitsPerPage": limit_per_query})
        data, err = http_get_json(f"https://hn.algolia.com/api/v1/search?{params}")
        if err:
            warnings.append(f"HN query failed [{q}]: {err}")
            continue
        for hit in (data or {}).get("hits", []):
            story_url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
            c_url = canonical_url(story_url)
            if c_url in seen_urls or c_url in results:
                continue
            results[c_url] = {
                "source": "hacker_news",
                "title": hit.get("title"),
                "url": story_url,
                "hn_url": f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                "points": int(hit.get("points") or 0),
                "num_comments": int(hit.get("num_comments") or 0),
                "created_at": (hit.get("created_at") or "")[:10],
                "query_matched": q,
            }
        time.sleep(0.22)
    return sorted(results.values(), key=lambda x: (x["points"], x["num_comments"]), reverse=True), warnings


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI 环游 (AI Voyage) · 0-Token 全网侦察引擎")
    parser.add_argument("--mission", help="传入 mission_planner.py 生成的任务书 JSON")
    parser.add_argument("--domain", help="限定单个岛屿 ID")
    parser.add_argument("--topic", help="可选：自定义主题关键词")
    parser.add_argument("--per-query", type=int, default=8)
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--output", help="保存原始侦察 JSON 路径")
    parser.add_argument("--include-seen", action="store_true")
    args = parser.parse_args()

    cfg = load_json(CONFIG_PATH)
    ledger = load_json(LEDGER_PATH)
    interest_graph = load_json(INTEREST_GRAPH_PATH)
    domain_map = {d["id"]: d for d in cfg.get("domains", [])}

    seen_urls: set[str] = set()
    if not args.include_seen:
        for item in (ledger.get("items") or {}).values():
            if item.get("url"):
                seen_urls.add(canonical_url(item["url"]))

    query_tasks: list[dict[str, Any]] = []
    hn_queries: list[str] = []
    mission_obj: dict[str, Any] = {}

    if args.mission:
        mission_obj = load_json(Path(args.mission))
        for slot in mission_obj.get("slots", []):
            slot_doms = slot.get("domains") or list(domain_map.keys())[:1]
            for idx, q in enumerate(slot.get("queries", [])):
                query_tasks.append({
                    "query": q,
                    "domain_id": slot_doms[idx % len(slot_doms)],
                    "slot": slot.get("slot", "exploit_70"),
                    "slot_label": slot.get("label", "🎯 70% 精准狙击"),
                })
            hn_queries.extend(slot.get("hn_queries", []))
    else:
        domains = cfg.get("domains", [])
        if args.domain:
            domains = [d for d in domains if d["id"] == args.domain]
        for d in domains:
            qs = [f"{args.topic} {d['keywords'][0]} stars:>30"] if args.topic else d.get("queries", [])[:2]
            for q in qs:
                query_tasks.append({"query": q, "domain_id": d["id"], "slot": "exploit_70", "slot_label": "常规巡航"})
        hn_queries = [args.topic] if args.topic else cfg.get("hn_queries", [])

    gh_items, gh_warnings = fetch_github_by_plan(query_tasks, domain_map, interest_graph, args.per_query, seen_urls)
    hn_items, hn_warnings = fetch_hn_signals(hn_queries, seen_urls)

    if args.mission and mission_obj:
        picked: list[dict[str, Any]] = []
        picked_urls: set[str] = set()
        for slot in mission_obj.get("slots", []):
            s_id = slot.get("slot")
            quota = max(1, round(args.limit * float(slot.get("ratio") or 0.2)))
            for it in [x for x in gh_items if x.get("slot") == s_id and x["url"] not in picked_urls][:quota]:
                picked.append(it)
                picked_urls.add(it["url"])
        for it in gh_items:
            if len(picked) >= args.limit:
                break
            if it["url"] not in picked_urls:
                picked.append(it)
                picked_urls.add(it["url"])
        compact_top = picked[: args.limit]
    else:
        compact_top = gh_items[: args.limit]

    est_tokens = max(300, int(len(json.dumps(compact_top, ensure_ascii=False)) / 3.2))
    payload = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "mission": {"mission_id": mission_obj.get("mission_id"), "mission_title": mission_obj.get("mission_title")} if mission_obj else {},
        "dedup_ledger_count": len(seen_urls),
        "est_llm_handoff_tokens": est_tokens,
        "warnings": gh_warnings + hn_warnings,
        "github_candidates": compact_top,
        "hn_signals": hn_items[:10],
    }

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Saved raw scout payload: {out}")

    print(f"=== AI 环游 · 0-Token 侦察粗排完成 ({len(compact_top)} 条，移交 LLM 约 {est_tokens:,} Tokens) ===")
    for idx, item in enumerate(compact_top[:10], start=1):
        print(f"{idx:2d}. [{item['score']:4.2f}] {item['slot_label']} ({item['domain_name']}) {item['name']} | ★{item['stars']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
