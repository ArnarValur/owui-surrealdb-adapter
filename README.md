# owui-surrealdb-adapter

**SurrealDB as the vector database for [Open WebUI](https://github.com/open-webui/open-webui).**
Upload a document to a knowledge base, and its chunks are embedded, stored and searched in SurrealDB 3.x with an HNSW (or DiskANN) index. No fork of Open WebUI: the adapter rides on top of the official image.

Part of the **SurrealDB workshop** at [Merkurial Studio](https://github.com/Merkurial-Studio): small, careful tools built by a human and an AI working as a pair.

```mermaid
flowchart LR
  U[You chat with a<br/>knowledge base] --> O[Open WebUI]
  O -->|VectorDBBase| A[SurrealDBClient<br/>this adapter]
  A -->|KNN search| S[(SurrealDB 3.x<br/>HNSW index)]
  S -->|top matches| A --> O --> C[Answer with citations]
```

## Why we built it

We run Open WebUI as a home AI lab, and we already liked SurrealDB for everything else: one database that does documents, graphs, live queries and vectors. Open WebUI had no SurrealDB backend, so we wrote one. We offered it upstream (open-webui PR #22287); it was declined because of SurrealDB's BSL licence. So it lives here as a standalone overlay that anyone can build.

## What it does

- Implements all 9 methods of Open WebUI's `VectorDBBase`: `has_collection`, `insert`, `upsert`, `search`, `query`, `get`, `delete`, `delete_collection`, `reset`.
- One SurrealDB table per knowledge-base file (`owui_file-<uuid>`), each with its own vector index.
- **Cascade delete:** deleting a knowledge base also drops the file tables only it used. `purge_orphans` cleans up leftovers.
- **Hardened:** strict name and filter validation (no query injection), thread-safe client, automatic reconnect with exponential backoff.
- **Gemini streaming fixes** for Open WebUI, applied at build time from `hotpatches/` (separate from the adapter API).

## How it plugs in

```mermaid
flowchart TB
  subgraph Image["docker build"]
    B[Official Open WebUI image] --> P[pip install adapter]
    P --> T["patch type.py<br/>+ SURREALDB enum"]
    P --> F["patch factory.py<br/>+ SurrealDB branch"]
    P --> H[apply hotpatches]
  end
  T & F --> R[VECTOR_DB=surrealdb at runtime]
```

The patch step edits exactly two Open WebUI files and keeps `.bak` copies. Every patch looks for exact anchor text and **fails the build** if it is missing, so an upstream change shows up at `docker build`, never at runtime.

## Quick start

### Docker (recommended)

```bash
git clone https://github.com/Merkurial-Studio/owui-surrealdb-adapter.git
cd owui-surrealdb-adapter
cp .env.example .env        # set your own SurrealDB credentials
docker compose up -d        # Open WebUI + SurrealDB
```

Open WebUI is then on **http://localhost:3001**, with SurrealDB as the vector store. The image builds on `ghcr.io/open-webui/open-webui:0.13.5-cuda`.

### Into an existing Open WebUI (pip)

```bash
pip install -e .
python -m owui_surrealdb_adapter.patch --owui-root /path/to/open_webui
```

Then set `VECTOR_DB=surrealdb`.

## Configuration

| Variable | Default | What it does |
|---|---|---|
| `SURREALDB_URI` | `ws://localhost:8000/rpc` | WebSocket or HTTP address |
| `SURREALDB_NS` / `SURREALDB_DB` | `owui` / `vectors` | Namespace and database |
| `SURREALDB_USER` / `SURREALDB_PASS` | `root` / `root` | Login (change it) |
| `SURREALDB_TABLE_PREFIX` | `owui_` | Prefix for every vector table |
| `SURREALDB_INDEX_TYPE` | `hnsw` | `hnsw` or `diskann` |
| `SURREALDB_EF_SEARCH` | `40` | KNN effort: higher is more accurate, slower |
| `SURREALDB_MAX_RETRIES` | `3` | Reconnect attempts on a transport error |
| `SURREALDB_RETRY_BACKOFF` | `1.0` | First backoff in seconds, doubles each retry |
| `SURREALDB_CASCADE_DELETE` | `true` | Drop a knowledge base's file tables with it |
| `SURREALDB_CONNECT_TIMEOUT` | `10` | Ignored for now: the SDK fixes a 10 s open timeout |

## Tests

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest tests/ --ignore=tests/test_live_integration.py \
  --ignore=tests/test_cascade_delete.py --ignore=tests/test_metadata_collections.py   # no database needed
pytest tests/                                                                         # needs SurrealDB on :8000
```

186 tests (unit, hardening, live integration) pass on SurrealDB 3.2.4. The full RAG path is checked end to end: upload, embed, index, KNN search, cited answer.

## Upgrading Open WebUI

See [docs/UPGRADING.md](docs/UPGRADING.md): where the adapter hooks in, what to check in each release, and the backup and test order.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `table does not exist` on the first query | Tables are made on first insert | Upload a file first |
| Connection drops after idle | WebSocket timeout | Handled: auto-reconnect with backoff |
| Dimension mismatch after changing the embedding model | Old vectors have another size | Delete and re-upload those knowledge bases |

## Known limits

- Open WebUI's single-file delete endpoint calls `delete()` with no ids or filter, which the adapter treats as a no-op, so that path leaves the file's table. Deleting from inside a knowledge base works.

## How this was built

Versions follow SemVer 0.x until stable ([ADR-0001](conductor/adr/0001-semver-zero-x-until-stable.md)). The `conductor/` folder is the pair's shared logbook: the current state (`pulse.md`), session handoffs (`relay.md`), tracks and decisions.

## License

MIT
