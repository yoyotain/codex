from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import Note


class Storage:
    """SQLite-backed storage for notes, embeddings, and relationships."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self._create_schema()

    def _create_schema(self) -> None:
        cursor = self.connection.cursor()
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                topics_json TEXT NOT NULL,
                concepts_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS embeddings (
                note_id INTEGER PRIMARY KEY,
                vector_json TEXT NOT NULL,
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS links (
                note_id INTEGER NOT NULL,
                related_note_id INTEGER NOT NULL,
                score REAL NOT NULL,
                PRIMARY KEY (note_id, related_note_id),
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
                FOREIGN KEY (related_note_id) REFERENCES notes(id) ON DELETE CASCADE
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
                title,
                content,
                topics,
                concepts,
                path UNINDEXED,
                content=''
            );
            """
        )
        self.connection.commit()

    def upsert_note(self, note: Note, embedding: list[float]) -> int:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO notes(path, title, content, topics_json, concepts_json, created_at, updated_at)
            VALUES(?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
              title = excluded.title,
              content = excluded.content,
              topics_json = excluded.topics_json,
              concepts_json = excluded.concepts_json,
              created_at = excluded.created_at,
              updated_at = excluded.updated_at
            """,
            (
                str(note.path),
                note.title,
                note.content,
                json.dumps(note.topics),
                json.dumps(note.concepts),
                note.created_at.isoformat(),
                note.updated_at.isoformat(),
            ),
        )
        cursor.execute("SELECT id FROM notes WHERE path = ?", (str(note.path),))
        note_id = int(cursor.fetchone()["id"])

        cursor.execute(
            """
            INSERT INTO embeddings(note_id, vector_json)
            VALUES(?, ?)
            ON CONFLICT(note_id) DO UPDATE SET vector_json = excluded.vector_json
            """,
            (note_id, json.dumps(embedding)),
        )

        cursor.execute("DELETE FROM notes_fts WHERE path = ?", (str(note.path),))
        cursor.execute(
            """
            INSERT INTO notes_fts(rowid, title, content, topics, concepts, path)
            VALUES(?, ?, ?, ?, ?, ?)
            """,
            (
                note_id,
                note.title,
                note.content,
                " ".join(note.topics),
                " ".join(note.concepts),
                str(note.path),
            ),
        )

        self.connection.commit()
        return note_id

    def clear_links(self) -> None:
        self.connection.execute("DELETE FROM links")
        self.connection.commit()

    def add_link(self, note_id: int, related_note_id: int, score: float) -> None:
        if note_id == related_note_id:
            return
        self.connection.execute(
            """
            INSERT INTO links(note_id, related_note_id, score)
            VALUES(?, ?, ?)
            ON CONFLICT(note_id, related_note_id) DO UPDATE SET score = excluded.score
            """,
            (note_id, related_note_id, score),
        )

    def commit(self) -> None:
        self.connection.commit()

    def list_notes_with_embeddings(self) -> list[sqlite3.Row]:
        return self.connection.execute(
            """
            SELECT n.id, n.path, n.title, n.content, n.topics_json, n.concepts_json, e.vector_json
            FROM notes n
            JOIN embeddings e ON e.note_id = n.id
            ORDER BY n.title
            """
        ).fetchall()

    def keyword_search(self, query: str, limit: int = 10) -> list[sqlite3.Row]:
        return self.connection.execute(
            """
            SELECT n.id, n.title, n.path, bm25(notes_fts) AS rank
            FROM notes_fts
            JOIN notes n ON n.id = notes_fts.rowid
            WHERE notes_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (query, limit),
        ).fetchall()

    def related_notes(self, note_identifier: str, limit: int = 8) -> list[sqlite3.Row]:
        row = self.connection.execute(
            """
            SELECT id FROM notes
            WHERE path = ? OR title = ? OR CAST(id AS TEXT) = ?
            LIMIT 1
            """,
            (note_identifier, note_identifier, note_identifier),
        ).fetchone()
        if row is None:
            return []

        note_id = int(row["id"])
        return self.connection.execute(
            """
            SELECT n.id, n.title, n.path, l.score
            FROM links l
            JOIN notes n ON n.id = l.related_note_id
            WHERE l.note_id = ?
            ORDER BY l.score DESC
            LIMIT ?
            """,
            (note_id, limit),
        ).fetchall()

    def close(self) -> None:
        self.connection.close()
