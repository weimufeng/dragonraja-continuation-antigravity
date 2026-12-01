#!/usr/bin/env python3
"""
Report continuation progress: chapter counts, word counts toward 1,000,000+ target,
and foreshadowing ledger status.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "state" / "chapter_registry.json"
LEDGER_PATH = ROOT / "wiki" / "04_foreshadowing_ledger.md"
TARGET_CHARS = 1_000_000


def non_ws_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def main():
    print("=== 《龙族》续写项目进度统计 ===")
    total_final = 0
    total_draft = 0
    status_counts = {}

    if REGISTRY_PATH.exists():
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        target = reg.get("target_total_chars", TARGET_CHARS)
        for ch in reg.get("chapters", []):
            st = ch.get("status", "unknown")
            status_counts[st] = status_counts.get(st, 0) + 1
            p = ROOT / ch["path"] if ch.get("path") else None
            chars = non_ws_len(p.read_text(encoding="utf-8")) if (p and p.exists()) else 0
            if st == "final":
                total_final += chars
            elif st in ("drafting", "reviewing"):
                total_draft += chars
        print(f"已登记章节: {len(reg.get('chapters', []))} ({status_counts})")
        print(f"已定稿字数: {total_final:,} / {target:,} ({total_final / target * 100:.2f}%)")
        print(f"草稿/审阅中字数: {total_draft:,}")
    else:
        print("state/chapter_registry.json 尚未初始化。")

    if LEDGER_PATH.exists():
        txt = LEDGER_PATH.read_text(encoding="utf-8")
        open_cnt = len(re.findall(r"\|\s*`OPEN`\s*\|", txt))
        adv_cnt = len(re.findall(r"\|\s*`ADVANCING`\s*\|", txt))
        res_cnt = len(re.findall(r"\|\s*`RESOLVED`\s*\|", txt))
        print(f"伏笔账本状态: OPEN={open_cnt}, ADVANCING={adv_cnt}, RESOLVED={res_cnt}")
    else:
        print("wiki/04_foreshadowing_ledger.md 尚未初始化。")


if __name__ == "__main__":
    main()
