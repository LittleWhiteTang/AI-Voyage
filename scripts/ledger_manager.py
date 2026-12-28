#!/usr/bin/env python3
"""
AI 环游 (AI Voyage) · 历史去重与状态账本管理工具 (ledger_manager.py)
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
LEDGER_PATH = ROOT_DIR / "data" / "ledger.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_ledger() -> dict[str, Any]:
    if not LEDGER_PATH.exists():
        return {"schema_version": "1.0", "updated_at": now_iso(), "voyages": [], "items": {}}
    return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))


def save_ledger(ledger: dict[str, Any]) -> None:
    ledger["updated_at"] = now_iso()
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def ingest_scout(scout_json_path: Path) -> None:
    scout = json.loads(scout_json_path.read_text(encoding="utf-8"))
    ledger = load_ledger()

    voyage_id = scout["voyage_id"]
    voyages = [v for v in ledger.get("voyages", []) if v.get("voyage_id") != voyage_id]
    voyages.append({
        "voyage_id": voyage_id,
        "voyage_no": scout.get("voyage_no"),
        "date": scout.get("date"),
        "title": scout.get("title"),
        "pain_point": scout.get("pain_point"),
        "target_domains": scout.get("target_domains", []),
        "brief_path": scout.get("brief_path"),
        "scout_json_path": str(scout_json_path.relative_to(ROOT_DIR)).replace("\\", "/"),
        "candidate_ids": [c["id"] for c in scout.get("candidates", [])],
    })
    voyages.sort(key=lambda x: x.get("voyage_id", ""), reverse=True)
    ledger["voyages"] = voyages

    items = ledger.setdefault("items", {})
    added, updated = 0, 0
    for c in scout.get("candidates", []):
        cid = c["id"]
        existing = items.get(cid)
        record = {
            "id": cid,
            "name": c["name"],
            "subtitle": c.get("subtitle", ""),
            "url": c["url"],
            "domain_id": c["domain_id"],
            "domain_name": c["domain_name"],
            "category": c.get("category", "Open Source"),
            "stars_snapshot": c.get("stars_snapshot", ""),
            "praise_summary": c.get("praise_summary", ""),
            "story_hook": c.get("story_hook", ""),
            "verification_level": c.get("verification_level", "Level B"),
            "score": c.get("score", 8.5),
            "license": c.get("license", "Unknown"),
            "last_updated": c.get("last_updated", ""),
            "fit": c.get("fit", {}),
            "risks": c.get("risks", ""),
            "voyage_id": voyage_id,
            "discovered_at": scout.get("date"),
            "status": existing.get("status", "candidate") if existing else "candidate",
            "episode": existing.get("episode") if existing else None,
            "expedition_path": existing.get("expedition_path") if existing else None,
        }
        if existing:
            updated += 1
        else:
            added += 1
        items[cid] = record

    save_ledger(ledger)
    print(f"[OK] Ingested voyage '{voyage_id}': +{added} added, ~{updated} updated. Total items: {len(items)}")


def mark_deep_dived(item_id: str, episode: str, exp_path: str) -> None:
    ledger = load_ledger()
    items = ledger.get("items", {})
    if item_id not in items:
        raise KeyError(f"Item ID not found in ledger: {item_id}")
    items[item_id]["status"] = "deep_dived"
    items[item_id]["episode"] = episode
    items[item_id]["expedition_path"] = exp_path.replace("\\", "/")
    save_ledger(ledger)
    print(f"[OK] Marked '{item_id}' as deep_dived ({episode}) -> {exp_path}")


def set_status(item_id: str, status: str) -> None:
    ledger = load_ledger()
    items = ledger.get("items", {})
    if item_id not in items:
        raise KeyError(f"Item ID not found in ledger: {item_id}")
    items[item_id]["status"] = status
    save_ledger(ledger)
    print(f"[OK] Updated '{item_id}' status -> {status}")


def reset_ledger() -> None:
    save_ledger({"schema_version": "1.0", "updated_at": now_iso(), "voyages": [], "items": {}})
    print("[OK] Ledger reset to empty state. Run `python scripts/build_atlas.py` to refresh the 3D Atlas.")


def list_items() -> None:
    ledger = load_ledger()
    print(f"Ledger updated: {ledger.get('updated_at')} | Voyages: {len(ledger.get('voyages', []))} | Items: {len(ledger.get('items', {}))}")
    for cid, item in ledger.get("items", {}).items():
        ep = f" [{item['episode']}]" if item.get("episode") else ""
        print(f" - {cid:30s} | {item['status']:10s}{ep} | {item['domain_name']} | {item['name']}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI 环游 (AI Voyage) · 账本管理工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("ingest", help="登记侦察 JSON 到账本")
    p_in.add_argument("--scout-json", required=True)

    p_dd = sub.add_parser("mark-deep-dived", help="标记宝藏已完成深潜")
    p_dd.add_argument("--id", required=True)
    p_dd.add_argument("--episode", required=True)
    p_dd.add_argument("--path", required=True)

    p_st = sub.add_parser("set-status", help="调整宝藏状态")
    p_st.add_argument("--id", required=True)
    p_st.add_argument("--status", choices=["candidate", "selected", "deep_dived", "skipped", "archived"], required=True)

    sub.add_parser("reset", help="清空开箱示例或历史账本")
    sub.add_parser("list", help="列出当前账本记录")

    args = parser.parse_args()
    if args.cmd == "ingest":
        ingest_scout(Path(args.scout_json).resolve())
    elif args.cmd == "mark-deep-dived":
        mark_deep_dived(args.id, args.episode, args.path)
    elif args.cmd == "set-status":
        set_status(args.id, args.status)
    elif args.cmd == "reset":
        reset_ledger()
    elif args.cmd == "list":
        list_items()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
