from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class Note:
    """Structured representation of a markdown note."""

    path: Path
    title: str
    content: str
    topics: list[str]
    concepts: list[str]
    created_at: datetime
    updated_at: datetime

    @property
    def searchable_text(self) -> str:
        """Text blob used by embedding and search pipelines."""
        parts = [self.title, " ".join(self.topics), " ".join(self.concepts), self.content]
        return "\n".join(part for part in parts if part.strip())

    def as_record(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "title": self.title,
            "content": self.content,
            "topics": self.topics,
            "concepts": self.concepts,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
