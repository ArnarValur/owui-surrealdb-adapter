# Upgrading Open WebUI with this adapter

The adapter is a thin layer on top of the official Open WebUI image. An OWUI
upgrade means: change one `FROM` line, rebuild, test on PlutoII, then Saturn.

## Where the adapter touches Open WebUI

| What | File inside OWUI | Breaks when |
|------|------------------|-------------|
| `SURREALDB` enum value | `retrieval/vector/type.py` | `VectorType` enum is renamed or moved |
| Factory branch | `retrieval/vector/factory.py` | the `match vector_type:` block changes shape |
| `SurrealDBClient(VectorDBBase)` | `retrieval/vector/main.py` (interface) | a method is added to or changed in `VectorDBBase` |
| Gemini tool-call `index` hotpatch | `utils/middleware.py` | the streaming tool-call loop is rewritten |
| Gemini `thought_signature` hotpatch | `utils/middleware.py`, `utils/misc.py` | same |
| Gemini synthetic-call signature hotpatch | `routers/openai.py` (`generate_chat_completion`) | the send path is rewritten |

Every patch step looks for exact text and **fails the build** if it is missing,
so a broken anchor shows up at `docker build`, never at runtime.

## Upgrade checklist

1. **Read the diff that matters.** Compare the current and target tags:

   ```bash
   gh api repos/open-webui/open-webui/compare/vOLD...vNEW \
     --jq '.files[].filename' | grep -E 'retrieval/vector/(main|factory|type)\.py|utils/middleware\.py|migrations/versions'
   ```

   - `main.py` / `factory.py` / `type.py` changed: read the patch, update `client.py` or `patch.py`.
   - `migrations/versions/*` added: the upgrade changes the chat database **one way**. Backup is mandatory.
   - Check whether upstream fixed the Gemini bugs. If so, drop the hotpatch.

2. **Bump the base image** in `Dockerfile` (`FROM ghcr.io/open-webui/open-webui:X.Y.Z-cuda`).

3. **Build** (tag carries both versions), then run `hotpatches/check_in_image.py` inside the image (command in its header). Every line must end in `True`:

   ```bash
   docker build -t owui-surrealdb:v<adapter>-owui<X.Y.Z>-cuda .
   ```

4. **Back up PlutoII**, OWUI stopped:

   ```bash
   B=~/backups/owui-pluto-$(date +%F)-pre-X.Y.Z; mkdir -p $B
   docker stop owui-pluto
   docker run --rm -v zerogravity_owui-dev-data:/d:ro -v $B:/b alpine tar czf /b/owui-dev-data.tgz -C /d .
   docker run --rm -v docker_surrealdb-data:/d:ro  -v $B:/b alpine tar czf /b/surrealdb-data.tgz  -C /d .
   ```

5. **Swap the image on PlutoII** (`~/Saturn/docker/owui-pluto/docker-compose.yml`), `docker compose up -d`,
   then walk `E2E_CHECKLIST.md`: log in, old chats open, knowledge-base search returns cited chunks,
   upload a new file, channels work.

6. **Saturn** (arm64, build there): same backup with `open-webui` and `owui_owui-surrealdb-data`
   volumes, build the image on Saturn, swap the tag in `~/Saturn/docker/owui/docker-compose.yml`.

7. **Rollback:** put the old image tag back and restore both tarballs into the volumes.
   Restore is required after a migration, an old image cannot read a migrated database.

## Version log

| Date | OWUI | Adapter | Notes |
|------|------|---------|-------|
| 2026-07-29 | 0.9.6 → 0.11.0 | 0.4.0 | moved to official image, no code change |
| 2026-09-08 | 0.11.3 | 0.4.x | Gemini hotpatches added |
| 2026-10-14 | 0.12.1 | 0.5.0 | |
| 2026-11-29 | 0.13.5 | 0.5.2 | Gemini: placeholder signature on OWUI's own hidden memory-recall call |
| 2026-11-28 | 0.13.5 | 0.5.0 | vector interface unchanged; chat history moves to a new `chat_message` table (one-way) |
