#!/usr/bin/env python3
"""
Extract original Dragon Raja EPUBs under 原著/ into structured plain-text files under extracted/,
and generate extracted/index.json for fast lookup and verification.
"""

import html
import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "原著"
OUT_DIR = ROOT / "extracted"

BOOK_MARKERS = [
    ("龙族Ⅰ", "01_龙族I_火之晨曦"),
    ("龙族Ⅱ", "02_龙族II_悼亡者之瞳"),
    ("龙族Ⅲ·黑月之潮（上）", "03_龙族III_黑月之潮_上"),
    ("龙族Ⅲ·黑月之潮（中）", "04_龙族III_黑月之潮_中"),
    ("龙族Ⅲ·黑月之潮（下）", "05_龙族III_黑月之潮_下"),
    ("龙族 IV", "06_龙族IV_奥丁之渊"),
    ("龙族Ⅳ", "06_龙族IV_奥丁之渊"),
    ("龙族前传", "00_龙族前传_哀悼之翼"),
]


def html_to_text(raw_bytes: bytes) -> str:
    text = raw_bytes.decode("utf-8", errors="ignore")
    text = re.sub(r"<head.*?</head>", "", text, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.S | re.I)
    text = re.sub(r"<script.*?</script>", "", text, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</(?:p|div|h[1-6]|li|tr|blockquote)>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    lines = [re.sub(r"[ \t\u3000]+", " ", line).strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n\n".join(lines) + ("\n" if lines else "")


def non_ws_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def safe_filename(name: str, max_len: int = 50) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\s]+", "_", name.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned[:max_len] or "untitled"


def parse_epub_ncx(z: zipfile.ZipFile):
    ncx_candidates = [n for n in z.namelist() if n.endswith(".ncx")]
    if not ncx_candidates:
        raise RuntimeError("No .ncx file found in epub")
    ncx_path = ncx_candidates[0]
    ncx_dir = os.path.dirname(ncx_path)
    root = ET.fromstring(z.read(ncx_path))
    ns = {"n": "http://www.daisy.org/z3986/2005/ncx/"}
    entries = []
    for pt in root.findall(".//n:navPoint", ns):
        lbl_el = pt.find("n:navLabel/n:text", ns)
        cnt_el = pt.find("n:content", ns)
        if lbl_el is None or cnt_el is None:
            continue
        title = (lbl_el.text or "").strip()
        src = cnt_el.attrib.get("src", "").split("#")[0]
        full_src = os.path.normpath(os.path.join(ncx_dir, src)) if ncx_dir else src
        entries.append((title, full_src))
    return entries


def extract_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    epubs = sorted(p for p in SRC_DIR.iterdir() if p.suffix.lower() == ".epub")
    if not epubs:
        raise RuntimeError(f"No .epub files found in {SRC_DIR}")

    index = {"books": {}, "total_chars": 0, "total_files": 0}

    for epub_path in epubs:
        is_vol5 = "龙族V" in epub_path.name
        with zipfile.ZipFile(epub_path) as z:
            entries = parse_epub_ncx(z)
            namelist_set = set(z.namelist())
            seen_srcs = set()
            current_book = "07_龙族V_悼亡者的归来" if is_vol5 else "01_龙族I_火之晨曦"
            book_counters = {}

            for title, full_src in entries:
                if not is_vol5:
                    for marker, bdir in BOOK_MARKERS:
                        if marker in title:
                            current_book = bdir
                            break

                if full_src not in namelist_set:
                    continue
                if full_src in seen_srcs:
                    continue
                seen_srcs.add(full_src)

                text = html_to_text(z.read(full_src))
                chars = non_ws_len(text)
                book_counters[current_book] = book_counters.get(current_book, 0) + 1
                seq = book_counters[current_book]

                book_out_dir = OUT_DIR / current_book
                book_out_dir.mkdir(parents=True, exist_ok=True)
                fname = f"{seq:03d}_{safe_filename(title)}.txt"
                fpath = book_out_dir / fname
                fpath.write_text(text, encoding="utf-8")

                rel_path = str(fpath.relative_to(ROOT))
                if current_book not in index["books"]:
                    index["books"][current_book] = {
                        "source_epub": epub_path.name,
                        "total_chars": 0,
                        "file_count": 0,
                        "chapters": [],
                    }
                binfo = index["books"][current_book]
                binfo["chapters"].append(
                    {
                        "seq": seq,
                        "title": title,
                        "path": rel_path,
                        "chars": chars,
                        "epub_src": full_src,
                    }
                )
                binfo["total_chars"] += chars
                binfo["file_count"] += 1
                index["total_chars"] += chars
                index["total_files"] += 1

    # Sort books by folder name
    index["books"] = dict(sorted(index["books"].items()))
    idx_path = OUT_DIR / "index.json"
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Extraction complete -> {OUT_DIR}")
    for bname, binfo in index["books"].items():
        print(f"  {bname}: {binfo['file_count']} files, {binfo['total_chars']:,} chars")
    print(f"TOTAL: {index['total_files']} files, {index['total_chars']:,} chars")


if __name__ == "__main__":
    extract_all()
