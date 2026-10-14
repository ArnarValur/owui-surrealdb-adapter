# Pulse — owui-surrealdb-adapter

> **Updated:** 2026-10-14 (evening) — Saturn on v0.5.0; both machines on OWUI 0.12.1
> State only, cap ~60 lines. Rewritten from scratch at every checkpoint —
> if you are appending to this file, you are doing it wrong.

## 📍 Now — what runs where

- Canonical repo: `~/Projects/owui-surrealdb-adapter`, `main` (release/v0.5.0 merged). Tags `v0.1.0`, `v0.2.0`, `v0.5.0`. Dockerfile now builds on OWUI `0.12.1-cuda`.
- PlutoII bench: `owui-pluto` runs `owui-surrealdb:v0.5.0-owui0.12.1-cuda` (OWUI 0.12.1 + 2 Gemini hotpatches, both anchors still match) from `~/Saturn/docker/owui-pluto/docker-compose.yml`, port 3000. Pre-upgrade backup `~/backups/owui-pluto-2026-10-14-pre-0.12.1/`.
- Bench SurrealDB: `pluto-surrealdb` **3.2.4**, compose `~/Docker/pluto-compose.yml`, volume `docker_surrealdb-data`.
- Saturn: `open-webui` runs `owui-surrealdb:v0.5.0-owui0.12.1-cuda` from `/srv/saturn-docker/owui/docker-compose.yml` (needs `sudo docker compose`, `.env` is 600). Build source `/srv/saturn-docker/owui/adapter-v0.5.0/` (git archive of v0.5.0, FROM bumped to 0.12.1). Old `v0.4.1-cuda` image kept for rollback. Backup `/srv/saturn-docker/owui/backups/2026-10-14-pre-v0.5.0/` (OWUI 0.11.3 data).
- Smoke checks 2026-10-14 on both: KBs listed, `has_collection` true, insert→search→delete_collection round trip OK.
- Tests: 186 passed on SurrealDB 3.2.4. Bench acceptance a–f pass on OWUI 0.11.3 (not re-run on 0.12.1).

## 🚀 Active tracks

- None registered.

## ⚠️ Blockers

- None.

## 📋 Next queue

1. Re-run bench acceptance a–f on OWUI 0.12.1 (only smoke checks done so far).
2. Retire `~/Saturn/owui-surrealdb-adapter/` (deprecated copy; has uncommitted edits — look before deleting).
3. Once 0.12.1 has run a week cleanly: drop Saturn's `v0.4.1-cuda` / `v0.5.0-cuda` images and old backups.

## 📌 Parked

- OWUI's file delete (`DELETE /api/v1/files/{id}`) calls `delete(collection_name='file-{id}')` with no ids/filter, which the adapter treats as a no-op, so that path leaves the file table. Known since June (relay 2026-06-05). Deleting from inside a KB uses `delete_collection` and works.
- Upstream PR open-webui#22287 — refused (BSL licence); standalone overlay package instead. See `docs/brief.md`.
- `SURREALDB_CONNECT_TIMEOUT` is ignored (SDK hardcodes 10 s open timeout).
