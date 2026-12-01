#!/usr/bin/env python3
"""
Fast full-text search across extracted Dragon Raja canon texts under extracted/.
Usage:
  python3 scripts/search_canon.py --query "西伯利亚" --book 07_龙族V --limit 15
  python3 scripts/search_canon.py --query "德州拂晓" --context 2
"""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT / "extracted" / "index.json"


def main():
    parser = argparse.ArgumentParser(description="Search extracted Dragon Raja canon texts.")
    parser.add_argument("--query", "-q", required=True, help="Keyword or regex pattern")
    parser.add_argument("--book", "-b", default="", help="Substring filter for book directory name")
    parser.add_argument("--context", "-c", type=int, default=1, help="Number of surrounding paragraphs")
    parser.add_argument("--limit", "-l", type=int, default=20, help="Max matches to display")
    parser.add_argument("--ignore-case", "-i", action="store_true", help="Case-insensitive regex")
    args = parser.parse_args()

    if not INDEX_PATH.exists():
        raise SystemExit("extracted/index.json not found. Run scripts/extract_epub.py first.")

    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    flags = re.IGNORECASE if args.ignore_case else 0
    pattern = re.compile(args.query, flags)

    hits = 0
    total_hits = 0

    for bname, binfo in index["books"].items():
        if args.book and args.book not in bname:
            continue
        for ch in binfo["chapters"]:
            fpath = ROOT / ch["path"]
            paras = [p for p in fpath.read_text(encoding="utf-8").split("\n\n") if p.strip()]
            for idx, para in enumerate(paras):
                if pattern.search(para):
                    total_hits += 1
                    if hits < args.limit:
                        hits += 1
                        start = max(0, idx - args.context)
                        end = min(len(paras), idx + args.context + 1)
                        print(f"=== [{bname}] {ch['title']} ({ch['path']}#P{idx+1}) ===")
                        for j in range(start, end):
                            prefix = ">> " if j == idx else "   "
                            print(f"{prefix}{paras[j]}")
                        print()

    print(f"Total matches: {total_hits} (displayed: {hits})")


if __name__ == "__main__":
    main()
