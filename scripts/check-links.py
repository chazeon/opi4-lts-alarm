#!/usr/bin/env python3
"""Check relative links and anchors in every Markdown file of the repository.

Only local targets are checked: external URLs are skipped, so no network is used.
Anchors are matched against GitHub-style heading slugs. Standard library only.
"""

from __future__ import annotations

import re
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git"}
LINK = re.compile(r"!?\[(?:[^\]]*)\]\(\s*<?([^)\s>]*)>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"<a\s+[^>]*?(?:id|name)=[\"']([^\"']+)[\"']", re.IGNORECASE)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def markdown_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*.md"):
        if not SKIP_DIRS.intersection(path.relative_to(ROOT).parts):
            files.append(path)
    return sorted(files)


def prose_lines(text: str):
    """Yield (line number, line) outside fenced code blocks, with inline code blanked."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence is None and match:
            fence = match.group(1)[0] * len(match.group(1))
            continue
        if fence is not None:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            continue
        yield number, INLINE_CODE.sub(lambda m: " " * len(m.group(0)), line)


def slugify(heading: str) -> str:
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = text.replace("`", "").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


_anchor_cache: dict[Path, set[str]] = {}


def anchors(path: Path) -> set[str]:
    if path not in _anchor_cache:
        found: set[str] = set()
        counts: dict[str, int] = {}
        text = path.read_text(encoding="utf-8")
        for _, line in prose_lines(text):
            match = HEADING.match(line)
            if match:
                slug = slugify(match.group(1))
                n = counts.get(slug, 0)
                found.add(slug if n == 0 else f"{slug}-{n}")
                counts[slug] = n + 1
            found.update(HTML_ANCHOR.findall(line))
        _anchor_cache[path] = found
    return _anchor_cache[path]


def check_target(source: Path, number: int, dest: str) -> str | None:
    if not dest or dest.startswith("//") or SCHEME.match(dest):
        return None
    path_part, _, fragment = dest.partition("#")
    path_part = urllib.parse.unquote(path_part)
    fragment = urllib.parse.unquote(fragment)
    if path_part:
        base = ROOT if path_part.startswith("/") else source.parent
        target = (base / path_part.lstrip("/")).resolve()
    else:
        target = source
    where = f"{source.relative_to(ROOT)}:{number}"
    try:
        target.relative_to(ROOT)
    except ValueError:
        return f"{where}: link leaves the repository: {dest}"
    if not target.exists():
        return f"{where}: missing target: {dest}"
    is_markdown = target.is_file() and target.suffix.lower() == ".md"
    if fragment and is_markdown and fragment not in anchors(target):
        return f"{where}: missing anchor: {dest}"
    return None


def main() -> int:
    errors = []
    files = markdown_files()
    for source in files:
        for number, line in prose_lines(source.read_text(encoding="utf-8")):
            for match in LINK.finditer(line):
                error = check_target(source, number, match.group(1))
                if error:
                    errors.append(error)
    for error in errors:
        print(error)
    print(f"checked {len(files)} Markdown files: {len(errors)} broken link(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
