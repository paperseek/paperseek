# Command line

The `paperseek` CLI runs on the same search engine and local SQLite database as the Web UI — runs started in the terminal appear in Web **Search history**, and vice versa.

## Available subcommands

| Command | What it does |
| --- | --- |
| `paperseek serve` | Start the local Web UI & HTTP API server (with an embedded worker by default) |
| `paperseek worker` | Run a standalone background worker process against a SQLite database |
| `paperseek search` | Execute a literature search from the terminal and output structured JSON |
| `paperseek doctor` | Check Python environment, database path, and `PAPERSEEK_*` configuration offline |
| `paperseek migrate` | Apply database schema updates or migrate `0.2.x` databases and `.env` files |
| `paperseek version` | Print the installed PaperSeek version |

Run `paperseek <command> --help` anytime to see every flag supported by your installed version.

## 1. Set environment credentials

Terminal commands read model and data-source API keys from your shell's environment variables (so secrets never appear in command-line arguments or shell history):

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_LLM_API_TYPE="openai_chat"
export PAPERSEEK_LLM_BASE_URL="https://api.deepseek.com"
export PAPERSEEK_LLM_MODEL="deepseek-chat"
export PAPERSEEK_LLM_API_KEY="<your-api-key>"
# Optional: free OpenAlex key to avoid shared anonymous rate limits
export PAPERSEEK_OPENALEX_API_KEY="<your-openalex-key>"

paperseek doctor --json
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_LLM_API_TYPE = "openai_chat"
$env:PAPERSEEK_LLM_BASE_URL = "https://api.deepseek.com"
$env:PAPERSEEK_LLM_MODEL = "deepseek-chat"
$env:PAPERSEEK_LLM_API_KEY = "<your-api-key>"
# Optional: free OpenAlex key to avoid shared anonymous rate limits
$env:PAPERSEEK_OPENALEX_API_KEY = "<your-openalex-key>"

paperseek doctor --json
```
:::

See the [Configuration reference](../reference/configuration.md) for the full list of `PAPERSEEK_*` variables (including proxies and all data-source keys).

## 2. Run a search from the terminal

```sh
paperseek search "How does open-source funding affect maintenance?" \
  --source openalex \
  --search-budget medium \
  --output json
```

Common options for `paperseek search`:

- **`--source`:** `openalex`, `arxiv`, `crossref`, `semanticscholar`, `pubmed`, `googlescholar`, `paperhub`, `wos`, `wanfang`, `nssd`, or `yiigle`.
- **`--search-budget`:** `fast`, `medium`, `high`, or `max`.
- **Field filters & hints:**
  - Repeatable `--field-id` for sources with native categories (`openalex`, `arxiv`, `wos`):

    ```sh
    paperseek search "Efficient long-context language models" --source arxiv --field-id cs.CL --search-budget fast --output json
    ```

  - `--field-hint "topic"` for free-text scope guidance on other sources.
- **Citation expansion (`openalex` only):** `--citation-enabled` (default) or `--no-citation-enabled`.
- **Per-run model overrides:** `--llm-provider`, `--llm-api-type`, `--llm-model`, and `--llm-base-url`.

> **Redirecting JSON output safely:** When you print to an interactive terminal, Unicode titles and Chinese abstracts render directly; when piped to `jq` or redirected to a `.json` file (`> results.json`), output automatically uses ASCII `\uXXXX` escapes so Windows code pages and POSIX pipes never corrupt non-ASCII text.

## 3. Share a custom database path

By default, every command uses `~/.paperseek/paperseek.db`. Pass `--database` (or set `PAPERSEEK_DATABASE`) whenever you want the Web UI, CLI, and MCP server to read and write a custom location:

```sh
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db --port 8765
```

For splitting `serve --no-worker` and `paperseek worker`, see [Self-hosting](../self-hosting/index.md); for `0.2.x` migration flags, see [Upgrade to 1.0.0](../self-hosting/upgrade.md).
