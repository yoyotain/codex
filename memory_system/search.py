from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .embeddings import EmbeddingModel, cosine_similarity
from .parser import parse_notes_folder
from .storage import Storage


@dataclass
class SearchResult:
    note_id: int
    title: str
    path: str
    score: float
    source: str


class MemoryEngine:
    """Coordinates parsing, indexing, linking, and searching notes."""

    def __init__(self, notes_dir: Path, db_path: Path) -> None:
        self.notes_dir = notes_dir
        self.storage = Storage(db_path)
        self.embedder = EmbeddingModel()

    def rebuild_index(self, similarity_threshold: float = 0.05, top_k: int = 5) -> int:
        notes = parse_notes_folder(self.notes_dir)
        embeddings = self.embedder.embed_texts([note.searchable_text for note in notes])

        note_ids: list[int] = []
        for note, embedding in zip(notes, embeddings):
            note_ids.append(self.storage.upsert_note(note, embedding))

        self.storage.clear_links()
        for i, note_id in enumerate(note_ids):
            sims: list[tuple[int, float]] = []
            for j, related_id in enumerate(note_ids):
                if i == j:
                    continue
                score = cosine_similarity(embeddings[i], embeddings[j])
                if score >= similarity_threshold:
                    sims.append((related_id, score))
            sims.sort(key=lambda item: item[1], reverse=True)
            for related_id, score in sims[:top_k]:
                self.storage.add_link(note_id, related_id, score)

        self.storage.commit()
        return len(notes)

    def semantic_search(self, query: str, limit: int = 10) -> list[SearchResult]:
        query_embedding = self.embedder.embed_texts([query])[0]
        rows = self.storage.list_notes_with_embeddings()

        scored: list[SearchResult] = []
        for row in rows:
            score = cosine_similarity(query_embedding, json.loads(row["vector_json"]))
            scored.append(
                SearchResult(
                    note_id=int(row["id"]),
                    title=row["title"],
                    path=row["path"],
                    score=score,
                    source="semantic",
                )
            )

        scored.sort(key=lambda result: result.score, reverse=True)
        return scored[:limit]

    def keyword_search(self, query: str, limit: int = 10) -> list[SearchResult]:
        rows = self.storage.keyword_search(query, limit)
        return [
            SearchResult(
                note_id=int(row["id"]),
                title=row["title"],
                path=row["path"],
                score=float(-row["rank"]),
                source="keyword",
            )
            for row in rows
        ]

    def hybrid_search(self, query: str, limit: int = 10) -> list[SearchResult]:
        keyword_results = self.keyword_search(query, limit=limit)
        semantic_results = self.semantic_search(query, limit=limit)

        combined: dict[int, SearchResult] = {}
        for result in semantic_results:
            combined[result.note_id] = result

        for rank, result in enumerate(keyword_results):
            if result.note_id in combined:
                combined[result.note_id].score += 1.0 / (rank + 1)
                combined[result.note_id].source = "hybrid"
            else:
                bonus = 1.0 / (rank + 1)
                combined[result.note_id] = SearchResult(
                    note_id=result.note_id,
                    title=result.title,
                    path=result.path,
                    score=result.score + bonus,
                    source="hybrid",
                )

        ranked = sorted(combined.values(), key=lambda item: item.score, reverse=True)
        return ranked[:limit]

    def show_related(self, note_identifier: str, limit: int = 8) -> list[SearchResult]:
        rows = self.storage.related_notes(note_identifier, limit)
        return [
            SearchResult(
                note_id=int(row["id"]),
                title=row["title"],
                path=row["path"],
                score=float(row["score"]),
                source="related",
            )
            for row in rows
        ]

    def close(self) -> None:
        self.storage.close()
