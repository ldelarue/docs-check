from __future__ import annotations

import re
from pathlib import Path

LINK = re.compile(r"\]\(([^)\s]*?\.md)?(?:#([^)\s]+))?\)")

# Zensical anchors: lower-case, punctuation dropped, spaces to hyphens. The
# exporter keeps letters, digits, hyphen and underscore, so an escaped
# underscore in a heading still produces a stable anchor.
PUNCTUATION = re.compile(r"[^\w\s-]", re.UNICODE)
SLUG_STRIP = re.compile(r"^-+|-+$")


def slugify(heading: str) -> str:
    """Return the anchor Zensical generates for a heading."""
    text = heading.strip().lower()
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = PUNCTUATION.sub("", text)
    text = re.sub(r"\s+", "-", text)
    return SLUG_STRIP.sub("", text)


def anchors(path: Path) -> set[str]:
    """Collect the anchors generated for the headings of one page."""
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4 :]
    # Headings inside fenced code blocks are not rendered as headings.
    lines = []
    fence = None
    for line in text.splitlines():
        marker = re.match(r"^(```+|~~~+)", line)
        if marker:
            if fence is None:
                fence = marker.group(1)[0]
            elif line.startswith(fence * 3):
                fence = None
            continue
        if fence is None:
            lines.append(line)
    found: set[str] = set()
    for match in re.finditer(r"^#{1,6}\s+(.*)$", "\n".join(lines), re.MULTILINE):
        found.add(slugify(match.group(1)))
    return found


def check(root: Path, docs: Path) -> list[str]:
    errors: list[str] = []
    for page in sorted(docs.rglob("*.md")):
        text = page.read_text(encoding="utf-8")
        for target, fragment in LINK.findall(text):
            if target.startswith(("http://", "https://")):
                continue
            resolved = (page.parent / target).resolve() if target else page
            if target and not resolved.is_file():
                errors.append(f"{page.relative_to(root)}: broken link -> {target}")
                continue
            if fragment and fragment not in anchors(resolved):
                label = f"{target}#{fragment}" if target else f"#{fragment}"
                errors.append(f"{page.relative_to(root)}: broken anchor -> {label}")
    return errors


def run(root: Path, docs: Path) -> int:
    errors = check(root, docs)
    for error in errors:
        print(error)
    if errors:
        print(f"\n{len(errors)} broken local link(s).")
        return 1
    print("local links: OK")
    return 0
