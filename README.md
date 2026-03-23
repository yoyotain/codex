# Trans-Project Memory System

A local-first personal memory system that indexes markdown notes, generates embeddings, links related notes, and provides CLI search.

## Features

- Reads `.md` notes from a folder (`/notes` by default)
- Parses notes into structured data:
  - title
  - topics (hashtags like `#math`)
  - concepts (wiki-links like `[[Category Theory]]` and markdown headers)
- Generates embeddings for semantic search:
  - optional: `sentence-transformers` (`all-MiniLM-L6-v2`)
  - fallback: local hashed bag-of-words embedding (no extra dependencies)
- Stores notes + embeddings + links in SQLite
- Supports:
  - keyword search (SQLite FTS5)
  - semantic similarity search
  - hybrid ranked search
- Automatically links related notes based on cosine similarity
- CLI commands for indexing, searching, adding notes, and showing related notes

## Project Structure

```text
memory_system/
  __init__.py
  cli.py         # command-line interface
  embeddings.py  # embedding backends + cosine similarity
  models.py      # Note dataclass
  parser.py      # markdown parsing
  search.py      # indexing, linking, retrieval engine
  storage.py     # SQLite schema + data access
pyproject.toml
README.md
```

## Quickstart

### 1) Prepare notes folder

Create markdown notes in `/notes` (or pass a custom folder with `--notes-dir`).

Example note:

```md
# Bayesian Thinking

#math #ai

Bayesian updating appears in [[Decision Theory]] and project planning.
```

### 2) Run the CLI

You can run directly with Python:

```bash
python -m memory_system.cli --notes-dir /notes --db-path ./data/memory.db index
python -m memory_system.cli --notes-dir /notes --db-path ./data/memory.db search "bayesian decision making"
python -m memory_system.cli --notes-dir /notes --db-path ./data/memory.db add "Gradient Descent" --topics ai math --content "Optimization with iterative updates."
python -m memory_system.cli --notes-dir /notes --db-path ./data/memory.db show-related "Bayesian Thinking"
```

Or install as a local package and use `memory-cli`:

```bash
pip install -e .
memory-cli --notes-dir /notes --db-path ./data/memory.db search "epistemology"
```

## CLI Commands

- `search <query>`
  - Runs hybrid search (keyword + semantic)
- `add <title> --content "..." [--topics ...]`
  - Creates a markdown note in the notes folder and reindexes
- `show-related <note>`
  - Shows automatically linked related notes by title/path/id
- `index`
  - Rebuilds index from notes folder

## Notes on Local-First Design

- Everything runs locally.
- Data stays in:
  - markdown files in your notes folder
  - SQLite file (default: `./data/memory.db`)
- No cloud services required.
- `sentence-transformers` is optional and local if installed.

## Extending the System

- Replace or augment `EmbeddingModel` in `embeddings.py`
- Add richer metadata extraction in `parser.py`
- Add new ranking policies in `search.py`
- Add export/import utilities around `storage.py`
