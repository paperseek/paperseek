# Command line

The `paperseek` CLI uses the same application services and local SQLite database as the Web UI — searches executed from the terminal are stored in local **Search history** and can be opened in the browser.

## Subcommands

| Command | Description |
| --- | --- |
| `paperseek serve` | Start the local Web UI and HTTP API server (with an embedded worker by default) |
| `paperseek worker` | Run a standalone background worker process against a SQLite database |
| `paperseek search` | Execute a literature search from the terminal and print structured JSON |
| `paperseek doctor` | Validate Python runtime, database path, and `PAPERSEEK_*` configuration offline |
| `paperseek migrate` | Apply database schema updates or migrate `0.2.x` databases and `.env` files |
| `paperseek version` | Display the installed PaperSeek version |

Run `paperseek <command> --help` to inspect all flags supported by the installed version.

## 1. Configure environment credentials {#environment-credentials}

CLI commands read model and data-source API keys from process environment variables so secrets are not recorded in command-line arguments or shell history:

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

See the [Configuration reference](../reference/configuration.md) for the complete list of `PAPERSEEK_*` variables.

## 2. Execute a search

```sh
paperseek search "How does open-source funding affect maintenance?" \
  --source openalex \
  --search-budget medium \
  --output json
```

Common `paperseek search` options:

- **`--source`:** `openalex`, `arxiv`, `crossref`, `datacite`, `semanticscholar`, `pubmed`, `googlescholar`, `paperhub`, `wos`, `wanfang`, `nssd`, or `yiigle`.
- **`--search-budget`:** `fast`, `medium`, `high`, or `max`.
- **Discipline filters & hints:**
  - Repeatable `--field-id` for sources with native category trees (`openalex`, `arxiv`, `wos`):

    ```sh
    paperseek search "Efficient long-context language models" --source arxiv --field-id cs.CL --search-budget fast --output json
    ```

  - `--field-hint "topic"` for free-text scope guidance on other sources.
- **Citation expansion (`openalex` only):** `--citation-enabled` (default) or `--no-citation-enabled`.
- **Per-run model overrides:** `--llm-provider`, `--llm-api-type`, `--llm-model`, and `--llm-base-url`.

::: info JSON encoding when redirected
Interactive terminal output prints Unicode text directly. When output is piped or redirected to a file (`> results.json`), JSON strings use ASCII `\uXXXX` escapes so non-ASCII text parses consistently across Windows code pages and POSIX shells.
:::

## 3. Specify a shared database path

By default, commands read and write `~/.paperseek/paperseek.db`. Pass `--database` (or set `PAPERSEEK_DATABASE`) when configuring a custom location shared across the Web UI, CLI, and MCP server:

```sh
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db --port 8765
```

For running `serve --no-worker` alongside a dedicated `paperseek worker`, see [Self-hosting](../self-hosting/index.md); for `0.2.x` migration commands, see [Upgrade to 1.2.0-rc1](../self-hosting/upgrade.md).
