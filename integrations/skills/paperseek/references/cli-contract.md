# PaperSeek CLI Reference

PaperSeek Community `1.2.0rc1` provides six subcommands:

```text
paperseek search
paperseek serve
paperseek worker
paperseek doctor
paperseek migrate
paperseek version
```

Run `paperseek <command> --help` to inspect all flags on the installed binary.

## `paperseek search`

```bash
paperseek search "QUESTION" \
  --database paperseek.db \
  --source openalex \
  --search-budget medium \
  --output json
```

- **`--source`:** `openalex`, `arxiv`, `semanticscholar`, `pubmed`, `googlescholar`, `paperhub`, `crossref`, `datacite`, `wos`, `wanfang`, `nssd`, or `yiigle`.
- **`--search-budget`:** `fast`, `medium`, `high`, or `max`.
- **Scope & citations:** `--field-id` (repeatable; supported by `openalex`, `arxiv`, and `wos`), `--field-hint "TEXT"` (for all other sources), `--wos-db`, and `--citation-enabled` / `--no-citation-enabled` (`openalex` only).
- **Model overrides:** `--llm-provider`, `--llm-api-type`, `--llm-model`, `--llm-base-url`. API keys are always read from `PAPERSEEK_*` environment variables so secrets stay out of shell history.
- **JSON output:** Contains `run_id`, `status`, `source`, `result_count`, `error_code`, `warnings`, and normalized `results`. When piped or redirected to a file, output uses ASCII `\uXXXX` escapes so Unicode titles and Chinese abstracts parse reliably across Windows and POSIX shells.

## `paperseek serve` and `paperseek worker`

```bash
# Default single-process local server (runs API + embedded worker)
paperseek serve --database paperseek.db --host 127.0.0.1 --port 8765

# Split API and worker processes sharing one SQLite database
paperseek serve --database paperseek.db --no-worker
paperseek worker --database paperseek.db
```

Pass `--no-worker` to `serve` whenever an external `paperseek worker` process manages execution on the same database (`--once` runs a single claim cycle and exits).

## `paperseek doctor`

```bash
paperseek doctor --database paperseek.db --source openalex --json
```

Checks Python runtime, SQLite storage, and environment configuration offline without making paid API calls. Outputs structured status and setting names without secret values.

## `paperseek migrate`

```bash
# Apply current Alembic schema migrations
paperseek migrate --database paperseek.db

# Migrate a v0.2 SQLite database
paperseek migrate --from-v0.2 old.db --database paperseek.db --backup old.db.v0.2.backup

# Convert a v0.2 .env file to 1.0 PAPERSEEK_* variable names
paperseek migrate --legacy-env .env.v0.2 --output-env .env
```

Database migration and `.env` conversion run as separate commands and refuse to overwrite existing target files silently. Reports list variable names only, never secret values.

## `paperseek version`

```bash
paperseek version
```

Prints the installed version. When `paperseek-mcp` is used, install the matching version (`paperseek-mcp==1.2.0rc1`).
