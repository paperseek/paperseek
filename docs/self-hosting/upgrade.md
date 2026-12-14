# Upgrade to 1.0.0

- **Upgrading from an earlier `1.0.0-beta*` release?** Jump straight to [Upgrading from a 1.0 beta](#from-an-earlier-1-0-beta) — you can upgrade in place without manual data migration.
- **Using [PaperSeek online](https://paperseek.app/)?** No action needed — online accounts update automatically.
- **Upgrading a local `0.2.x` installation?** Follow the `0.2` → `1.0.0` migration steps below.

---

## Upgrading from an earlier 1.0 beta {#from-an-earlier-1-0-beta}

All earlier `1.0` beta installations upgrade in place; SQLite schema updates run automatically on first startup.

### Quick checklist before restarting

- **Clean model Base URLs:** Make sure `PAPERSEEK_LLM_BASE_URL` (and saved connections) contain a clean HTTP(S) URL without embedded `user:pass@` credentials, query parameters (`?...`), or fragments (`#...`). Pass API keys solely via `PAPERSEEK_LLM_API_KEY` or the API key field.
- **Custom host names / reverse proxies:** PaperSeek now validates the `Host` header and answers to `localhost` and IP addresses by default. If you access it via a domain name or LAN hostname (e.g. `papers.example.org` or `my-mac.local`), add that name to `PAPERSEEK_ALLOWED_HOSTS` (see [Network access](index.md#network-access)).
- **Docker port binding:** The current `compose.yaml` binds to `127.0.0.1:8765` by default. Set `PAPERSEEK_HOST=0.0.0.0` in `.env` (behind proper auth/VPN) if other devices connect to your container.

### Step-by-step upgrade

1. **Stop and back up:** Let active searches/reviews finish (or cancel them), stop `paperseek serve` / `worker` or your Docker container, and copy your entire data directory (`paperseek.db`, `artifacts/`, `credentials.master.key`, and `journal-metrics/`).
2. **Install `1.0.0`:**
   - **Python (`pip`):**

     ```sh
     python -m pip install --upgrade "paperseek==1.0.0"
     ```

     *(If you also use MCP, upgrade both together: `python -m pip install --upgrade "paperseek==1.0.0" "paperseek-mcp==1.0.0"`.)*
   - **Docker Compose:** Set `PAPERSEEK_VERSION` to `1.0.0` in `.env` (and update `compose.yaml` from the `1.0.0` repo if coming from `beta1`), then run:

     ```sh
     docker compose pull
     docker compose up -d
     ```

3. **Verify:** Start the service and run `paperseek version`.

### Good to know after upgrading from earlier betas

- **Concurrency:** Up to 4 searches and reviews now run concurrently by default (configurable via `PAPERSEEK_MAX_CONCURRENT_RUNS`).
- **Venue rankings & open-access links:** ShowJCR and PKU Core / CSSCI tables download automatically on your first search into `journal-metrics/` next to the database (using your [network proxy](../reference/configuration.md#network-proxy) if configured). Searches saved before `beta5` keep their original records without venue badges — re-run a search to label it, and add a contact email under **Settings → Data sources → Open-access links** if you want Unpaywall OA PDF lookups.
- **Unwritten review drafts from pre-`beta4`:** Reviews that had no written sections yet will re-extract abstract evidence the next time you generate their outline; reviews with written sections keep their existing evidence untouched.

---

## Migrating from PaperSeek 0.2.x

Compared with `0.2.x`, PaperSeek `1.0.0` is a complete architectural rewrite (new Python 3.12+ modular backend, Vue 3 workspace, `/api/v1` endpoints, and six-command CLI). User search history and `.env` settings have dedicated one-time `paperseek migrate` commands.

| Area | What changes from `0.2.x` to `1.0.0` |
| --- | --- |
| **Python runtime** | Requires **Python 3.12+** in a fresh virtual environment |
| **CLI commands** | Use `paperseek serve`, `worker`, `search`, `doctor`, `migrate`, and `version` (update any scripts calling retired `0.2` commands) |
| **API & MCP** | HTTP endpoints live under `/api/v1`; install `"paperseek-mcp==1.0.0"` if you use MCP |
| **Environment variables** | Convert your `0.2` `.env` file once with `paperseek migrate --legacy-env` |
| **SQLite history** | Migrate your `0.2` database once with `paperseek migrate --from-v0.2` after stopping `0.2` tasks |

### 1. Back up and install 1.0.0 in a clean environment

1. Finish or stop any active `0.2` runs, shut down the `0.2` process, and back up your old database and `.env` file outside the repo directory.
2. Create a fresh Python 3.12+ virtual environment and install `"paperseek==1.0.0"`.

### 2. Migrate your 0.2 SQLite database

Run `paperseek migrate` with explicit source, destination, and backup paths so your original `0.2` file stays untouched while you verify the result:

```sh
paperseek migrate \
  --from-v0.2 /backup/old-paperseek.db \
  --database /data/paperseek/paperseek.db \
  --backup /backup/old-paperseek.v02.db
```

Review the printed JSON/summary report before pointing your live service at `/data/paperseek/paperseek.db`.

### 3. Convert your 0.2 `.env` file

Run environment conversion as a separate command (do not combine `--legacy-env` with `--from-v0.2` in the same invocation):

```sh
paperseek migrate --legacy-env /backup/old.env --output-env /private/paperseek.env
```

Check any `ignored_settings` listed in the report (The report prints variable names only, never secret values). Remember to export the new `PAPERSEEK_*` variables into your shell or service manager (or pass `.env` to Docker Compose), and keep `.env` files and migration reports out of Git.

### 4. Verify the migrated workspace

```sh
paperseek version
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db
```

Open `http://127.0.0.1:8765`, confirm your migrated history items open and export properly, and run a short `Fast` search to verify your model connection.

## Rolling back

If you ever need to revert to an earlier release, stop all `1.0.0` processes first and restore **both** the pre-upgrade data directory backup and the older Python environment / container tag — never point an older PaperSeek version at a SQLite file that has already been migrated forward.
