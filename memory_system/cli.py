from __future__ import annotations

import argparse
from pathlib import Path

from .search import MemoryEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memory-cli",
        description="Local trans-project memory system for markdown notes.",
    )
    parser.add_argument("--notes-dir", default="/notes", help="Path to notes folder (default: /notes)")
    parser.add_argument(
        "--db-path",
        default="./data/memory.db",
        help="Path to SQLite database file (default: ./data/memory.db)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    search_parser = subparsers.add_parser("search", help="Run keyword + semantic search")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--limit", type=int, default=10, help="Number of results")

    add_parser = subparsers.add_parser("add", help="Create a note and reindex")
    add_parser.add_argument("title", help="Note title")
    add_parser.add_argument("--content", required=True, help="Note body markdown text")
    add_parser.add_argument("--topics", nargs="*", default=[], help="Optional topics as hashtags")

    related_parser = subparsers.add_parser("show-related", help="Show related notes for a note")
    related_parser.add_argument("note", help="Note id, title, or path")
    related_parser.add_argument("--limit", type=int, default=8, help="Number of related notes")

    subparsers.add_parser("index", help="Rebuild index from notes folder")

    return parser


def _print_results(results: list, label: str) -> None:
    print(f"\n{label} ({len(results)} results)")
    print("-" * 60)
    for result in results:
        print(f"[{result.note_id}] {result.title}")
        print(f"  path: {result.path}")
        print(f"  score: {result.score:.4f} ({result.source})")


def _slugify(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value).strip("-")
    return "-".join(part for part in cleaned.split("-") if part)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    notes_dir = Path(args.notes_dir)
    db_path = Path(args.db_path)
    notes_dir.mkdir(parents=True, exist_ok=True)

    engine = MemoryEngine(notes_dir=notes_dir, db_path=db_path)

    try:
        if args.command == "index":
            count = engine.rebuild_index()
            print(f"Indexed {count} notes from {notes_dir}")

        elif args.command == "search":
            engine.rebuild_index()
            results = engine.hybrid_search(args.query, limit=args.limit)
            _print_results(results, "Search results")

        elif args.command == "add":
            tags = " ".join(f"#{topic.lstrip('#')}" for topic in args.topics)
            title = args.title.strip()
            slug = _slugify(title)
            file_path = notes_dir / f"{slug or 'untitled-note'}.md"
            markdown = f"# {title}\n\n{tags}\n\n{args.content}\n"
            file_path.write_text(markdown, encoding="utf-8")
            count = engine.rebuild_index()
            print(f"Added note: {file_path}")
            print(f"Indexed {count} total notes")

        elif args.command == "show-related":
            engine.rebuild_index()
            related = engine.show_related(args.note, limit=args.limit)
            _print_results(related, f"Related notes for '{args.note}'")
    finally:
        engine.close()


if __name__ == "__main__":
    main()
