#!/usr/bin/env python3
"""
Compile finalized continuation chapters from state/chapter_registry.json
into a single Markdown manuscript and a valid EPUB under dist/.
"""

import html
import json
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "state" / "chapter_registry.json"
DIST_DIR = ROOT / "dist"


def md_to_xhtml(title: str, md_text: str) -> str:
    lines = md_text.splitlines()
    body_parts = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith("# "):
            body_parts.append(f"<h1>{html.escape(s[2:].strip())}</h1>")
        elif s.startswith("## "):
            body_parts.append(f"<h2>{html.escape(s[3:].strip())}</h2>")
        elif s.startswith("---"):
            body_parts.append("<hr/>")
        else:
            body_parts.append(f"<p>{html.escape(s)}</p>")
    body = "\n".join(body_parts)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="zh-CN">\n'
        f"<head><title>{html.escape(title)}</title></head>\n"
        f"<body>\n{body}\n</body>\n</html>\n"
    )


def build():
    if not REGISTRY_PATH.exists():
        raise SystemExit("state/chapter_registry.json not found.")
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    finals = [c for c in reg.get("chapters", []) if c.get("status") == "final"]
    if not finals:
        print("No finalized chapters yet. Nothing to build.")
        return

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    book_title = reg.get("project_title", "龙族续写（龙族V下 - 龙族VI）")
    md_out = DIST_DIR / "dragonraja_continuation.md"
    epub_out = DIST_DIR / "dragonraja_continuation.epub"

    md_chunks = [f"# {book_title}\n"]
    xhtml_items = []
    for idx, ch in enumerate(finals, 1):
        p = ROOT / ch["path"]
        text = p.read_text(encoding="utf-8").strip()
        title = ch.get("title", f"第{idx}章")
        md_chunks.append(f"\n---\n\n{text}\n")
        xhtml_items.append((f"ch_{idx:04d}.xhtml", title, md_to_xhtml(title, text)))

    md_out.write_text("\n".join(md_chunks), encoding="utf-8")

    book_uid = f"urn:uuid:{uuid.uuid4()}"
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_lines = ['    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>']
    spine_lines = []
    nav_points = []
    for i, (fname, title, _) in enumerate(xhtml_items, 1):
        cid = f"ch{i:04d}"
        manifest_lines.append(f'    <item id="{cid}" href="{fname}" media-type="application/xhtml+xml"/>')
        spine_lines.append(f'    <itemref idref="{cid}"/>')
        nav_points.append(
            f'    <navPoint id="nav{i:04d}" playOrder="{i}">'
            f"<navLabel><text>{html.escape(title)}</text></navLabel>"
            f'<content src="{fname}"/></navPoint>'
        )

    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="BookId">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f"    <dc:title>{html.escape(book_title)}</dc:title>\n"
        "    <dc:language>zh-CN</dc:language>\n"
        f'    <dc:identifier id="BookId">{book_uid}</dc:identifier>\n'
        f"    <dc:date>{modified}</dc:date>\n"
        "  </metadata>\n"
        "  <manifest>\n" + "\n".join(manifest_lines) + "\n  </manifest>\n"
        '  <spine toc="ncx">\n' + "\n".join(spine_lines) + "\n  </spine>\n"
        "</package>\n"
    )
    ncx = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        f'  <head><meta name="dtb:uid" content="{book_uid}"/></head>\n'
        f"  <docTitle><text>{html.escape(book_title)}</text></docTitle>\n"
        "  <navMap>\n" + "\n".join(nav_points) + "\n  </navMap>\n"
        "</ncx>\n"
    )
    container = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>\n'
        "</container>\n"
    )

    with zipfile.ZipFile(epub_out, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
        for fname, _, content in xhtml_items:
            z.writestr(f"OEBPS/{fname}", content, compress_type=zipfile.ZIP_DEFLATED)

    print(f"Built {len(finals)} chapters -> {md_out} & {epub_out}")


if __name__ == "__main__":
    build()
