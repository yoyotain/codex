from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from .models import Note

TOPIC_PATTERN = re.compile(r"(?:^|\s)#([A-Za-z][\w\-/]+)")
CONCEPT_PATTERN = re.compile(r"\[\[([^\]]+)\]\]")
HEADER_PATTERN = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)


def _extract_title(path: Path, content: str) -> str:
    first_header = HEADER_PATTERN.search(content)
    if first_header:
        return first_header.group(1).strip()
    for line in content.splitlines():
        if line.strip():
            return line.strip()[:120]
    return path.stem


def _unique_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        normalized = value.strip()
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        ordered.append(normalized)
    return ordered


def parse_markdown_note(path: Path) -> Note:
    """Parse a markdown file into a structured Note object."""
    content = path.read_text(encoding="utf-8")
    stat = path.stat()

    title = _extract_title(path, content)
    topics = _unique_preserve_order(TOPIC_PATTERN.findall(content))

    concept_candidates = CONCEPT_PATTERN.findall(content)
    concept_candidates.extend(HEADER_PATTERN.findall(content))
    concepts = _unique_preserve_order(concept_candidates)

    return Note(
        path=path,
        title=title,
        content=content,
        topics=topics,
        concepts=concepts,
        created_at=datetime.fromtimestamp(stat.st_ctime),
        updated_at=datetime.fromtimestamp(stat.st_mtime),
    )


def parse_notes_folder(notes_dir: Path) -> list[Note]:
    """Read and parse all markdown notes in a directory recursively."""
    notes: list[Note] = []
    for path in sorted(notes_dir.rglob("*.md")):
        notes.append(parse_markdown_note(path))
    return notes
