# Upgrade to 1.1.4

- **Using `1.0.x`, `1.1.x`, or a 1.0 beta?** Follow [Upgrading from 1.0 or 1.1](#from-an-earlier-1-0-beta) for an in-place update without manual database migration.
- **Using [PaperSeek online](https://paperseek.app/)?** The hosted service updates separately.
- **Upgrading a local `0.2.x` installation?** Follow [Migrating from PaperSeek 0.2.x](#migrating-from-paperseek-0-2-x) below.

---

## Upgrading from 1.0 or 1.1 {#from-an-earlier-1-0-beta}

Versions `1.0.0`, `1.1.x`, and the 1.0 betas upgrade in place. SQLite schema updates run automatically on first startup.

### Pre-upgrade configuration checks

- **Model Base URL format:** Verify that `PAPERSEEK_LLM_BASE_URL` (and saved connections) contain a clean HTTP(S) URL without embedded `user:pass@` credentials, query parameters (`?...`), or fragments (`#...`). Supply API keys exclusively through `PAPERSEEK_LLM_API_KEY` or the connection key field.
- **Allowed host names:** PaperSeek validates the HTTP `Host` header and answers to `localhost` and IP addresses by default. When accessing the workspace through a custom domain or LAN hostname (such as `papers.example.org` or `workstation.local`), add that name to `PAPERSEEK_ALLOWED_HOSTS` (see [Network access](index.md#network-access)).
- **Docker host binding:** `compose.yaml` binds to `127.0.0.1:8765` by default. Set `PAPERSEEK_HOST=0.0.0.0` in `.env` (behind appropriate authentication or VPN access controls) if remote devices connect to the container.

### Upgrade procedure

1. **Stop processes and back up data:** Allow active searches and reviews to finish (or cancel them), stop `paperseek serve` / `worker` or the Docker container, and back up the entire data directory (`paperseek.db`, `artifacts/`, `credentials.master.key`, and `journal-metrics/`).
2. **Install version `1.1.4`:**
   - **Python (`pip`):**

     ```sh
     python -m pip install --upgrade "paperseek==1.1.4"
     ```

     *(If `paperseek-mcp` is installed, upgrade both packages together: `python -m pip install --upgrade "paperseek==1.1.4" "paperseek-mcp==1.1.4"`.)*
   - **Docker Compose:** Set `PAPERSEEK_VERSION` to `1.1.4` in `.env` (and update `compose.yaml` from the `1.1.4` repository if upgrading from `beta1`), then run:

     ```sh
     docker compose pull
     docker compose up -d
     ```

3. **Verify version:** Start the service and check `paperseek version`.

### Post-upgrade behavior notes

- **Search reference attachments (`1.1.4`):** Version `1.1.4` adds local attachment parsing (`LiteParse` with `PDFium` + `Tesseract` bindings) to ground search intent recognition, requiring no manual database migration. Digital PDFs, `.docx`, `.xlsx`, and text/bibliographic files work immediately; install optional [LibreOffice or Tesseract language data](index.md#attachment-tools) only if you need `.doc` / `.pptx` conversion or scanned-image OCR.
- **Settings layout & retired preset compatibility:** Version `1.1.3` consolidates local data management under **General** and organizes **Model service** defaults by task (Search, Verification, and Reviews) above a unified five-tab connection table. Previously saved connections — including presets retired from the new-connection list such as CSTCloud or Volcengine Embedding — remain usable and editable after upgrading.
- **Task concurrency:** Up to 4 searches and reviews execute concurrently by default (configurable via `PAPERSEEK_MAX_CONCURRENT_RUNS`).
- **Venue rankings & open-access links:** ShowJCR and PKU Core / CSSCI tables download automatically on the first search into `journal-metrics/` beside the database (honoring any configured [network proxy](../reference/configuration.md#network-proxy)). Searches completed prior to `beta5` retain their original records without venue labels — re-run a search to apply labels, and configure a contact email under **Settings → Data sources → Open-access links** to enable Unpaywall open-access PDF lookups.
- **Unwritten review drafts from pre-`beta4`:** Review projects that have no written sections yet re-extract abstract evidence the next time an outline is generated; reviews with written sections retain existing evidence unchanged.

---

## Migrating from PaperSeek 0.2.x {#migrating-from-paperseek-0-2-x}

Compared with `0.2.x`, PaperSeek `1.1.4` introduces a redesigned Python 3.12+ modular backend, Vue 3 workspace, `/api/v1` HTTP contract, and six-command CLI. Saved search history and `.env` configuration files migrate via dedicated `paperseek migrate` commands.

| Area | Requirement when migrating from `0.2.x` |
| --- | --- |
| **Python runtime** | Requires **Python 3.12 or newer** in a clean virtual environment |
| **CLI entry points** | Use `paperseek serve`, `worker`, `search`, `doctor`, `migrate`, and `version` (update scripts referencing retired `0.2` commands) |
| **API & MCP** | HTTP endpoints are served under `/api/v1`; install `"paperseek-mcp==1.1.4"` when MCP is required |
| **Environment variables** | Convert `0.2` `.env` files once via `paperseek migrate --legacy-env` |
| **SQLite database** | Migrate `0.2` databases explicitly via `paperseek migrate --from-v0.2` after stopping `0.2` processes |

### 1. Back up 0.2 data and install 1.1.4

1. Complete or cancel active `0.2` tasks, stop the `0.2` server, and copy your old database and `.env` file to a backup location outside the repository tree.
2. Create a new Python 3.12+ virtual environment and install `"paperseek==1.1.4"`.

### 2. Migrate the 0.2 SQLite database

Supply explicit source, destination, and backup paths so the original `0.2` database remains untouched during verification:

```sh
paperseek migrate \
  --from-v0.2 /backup/old-paperseek.db \
  --database /data/paperseek/paperseek.db \
  --backup /backup/old-paperseek.v02.db
```

Inspect the migration report before switching your production service to `/data/paperseek/paperseek.db`.

### 3. Convert the 0.2 environment file

Execute environment-variable conversion as a separate command (do not combine `--legacy-env` with `--from-v0.2` flags):

```sh
paperseek migrate --legacy-env /backup/old.env --output-env /private/paperseek.env
```

Review converted and `ignored_settings` entries in the report (variable names only; secret values are never printed). Export the resulting `PAPERSEEK_*` variables into your process environment or service manager (or pass `.env` to Docker Compose), and keep `.env` files and migration logs out of version control.

### 4. Verify the migrated installation

```sh
paperseek version
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db
```

Open `http://127.0.0.1:8765`, confirm migrated history records open and export as expected, and run a test `Fast` search with your configured LLM provider.

## Rollback procedure

To revert to an earlier release, stop all `1.1.4` processes first and restore **both** the pre-upgrade data directory backup and the previous Python environment or container image tag. Never point an older PaperSeek runtime at a SQLite database that has already been migrated forward.

### Read verification history temporarily with 1.1.2

To inspect `1.1.3` verification records temporarily with a `1.1.2` reader, stop all writers, back up the full data directory, and run the rollback utility on a **separate database copy** using the **`1.1.3` Python environment** (omit `--apply` for a dry run):

```sh
# 1. Project 1.1.2-compatible fields (preserving full 1.1.3 data in result_v113)
python -m paperseek_community.verification_rollback prepare /path/to/copy.db --apply

# 2. Stop the 1.1.2 process and restore full 1.1.3 records before restarting 1.1.3
python -m paperseek_community.verification_rollback restore /path/to/copy.db --apply
```

::: warning Read-only copy restriction
Treat the projected copy as **strictly read-only** while opened under `1.1.2` — do not edit, delete, or retry batches. If a projected row is modified, `restore` aborts and rolls back the transaction so differences can be reconciled against your backup. Model settings and other tables are outside this utility.
:::
