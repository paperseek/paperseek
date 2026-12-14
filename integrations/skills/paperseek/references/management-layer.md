# Installation & Environment Management

## 1. Check for an existing installation

- Look for `paperseek` on `PATH` (`command -v paperseek` on macOS/Linux, `Get-Command paperseek -ErrorAction SilentlyContinue` in PowerShell) and check standard isolated venv locations (`~/.local/share/paperseek/venv` or `%LOCALAPPDATA%\PaperSeek\venv`), then run `paperseek version`.
- If an older version is already installed, ask the user before upgrading or migrating data, and follow the [upgrade guide](https://docs.paperseek.app/self-hosting/upgrade).

## 2. Install into an isolated virtual environment

Requires **Python 3.12+**. Reuse an existing dedicated virtual environment if one already exists; otherwise create one. If the agent lacks permission to install packages, print the commands for the user and continue once installed.

macOS / Linux:

```sh
python3 -m venv "$HOME/.local/share/paperseek/venv"
"$HOME/.local/share/paperseek/venv/bin/python" -m pip install "paperseek==1.0.0"
"$HOME/.local/share/paperseek/venv/bin/paperseek" version
"$HOME/.local/share/paperseek/venv/bin/paperseek" doctor --json
```

Windows PowerShell:

```powershell
$paperseekVenv = Join-Path $env:LOCALAPPDATA 'PaperSeek/venv'
py -3.12 -m venv $paperseekVenv
& "$paperseekVenv/Scripts/python.exe" -m pip install "paperseek==1.0.0"
& "$paperseekVenv/Scripts/paperseek.exe" version
& "$paperseekVenv/Scripts/paperseek.exe" doctor --json
```

Call the venv binary directly by path — no global `PATH` edits or PowerShell execution-policy changes are needed. The wheel already bundles the Web UI (Node.js is only needed when editing frontend source; see `CONTRIBUTING.md`).

## 3. Optional MCP installation

When setting up an MCP client, install `paperseek-mcp==1.0.0` in the same virtual environment and configure the client with the absolute path to `paperseek-mcp` (`Scripts/paperseek-mcp.exe` on Windows) plus `--transport stdio` and the required `PAPERSEEK_*` `env` block. Verify with `paperseek-mcp --help` and a `list_sources` tool call.

## 4. Environment variables

The CLI and MCP server read configuration from process environment variables:

- **Storage:** `PAPERSEEK_DATABASE` (defaults to `~/.paperseek/paperseek.db`)
- **Main LLM:** `PAPERSEEK_LLM_API_TYPE` (`openai_chat`, `openai_responses`, or `anthropic_messages`), `PAPERSEEK_LLM_BASE_URL`, `PAPERSEEK_LLM_MODEL`, `PAPERSEEK_LLM_API_KEY`
- **Data sources (optional / source-dependent):** `PAPERSEEK_OPENALEX_API_KEY`, `PAPERSEEK_SEMANTIC_SCHOLAR_API_KEY`, `PAPERSEEK_PUBMED_API_KEY`, `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY`, `PAPERSEEK_WOS_API_KEY`, `PAPERSEEK_WOS_DB`, `PAPERSEEK_WANFANG_API_KEY`
- **Polite pool & OA lookup:** `PAPERSEEK_CONTACT_EMAIL`, `PAPERSEEK_UNPAYWALL_EMAIL`
- **Network & concurrency:** `PAPERSEEK_PROXY_URLS`, `PAPERSEEK_PROXY_SCOPE`, `PAPERSEEK_MAX_CONCURRENT_RUNS`, `PAPERSEEK_ALLOWED_HOSTS`

Never echo secret values into chat, logs, or files. If migrating from `0.2.x`, convert old variable names once with:

```bash
paperseek migrate --legacy-env .env.v0.2 --output-env .env
```

## 5. Local Web server & diagnostics

```bash
paperseek serve --database paperseek.db --host 127.0.0.1 --port 8765
```

- Health checks: `/health` and `/ready`; REST + SSE API: `/api/v1`; OpenAPI schema: `/openapi.json`.
- Browser routes for a saved search: `/runs/{run_id}`, `/runs/{run_id}/results`, and `/runs/{run_id}/citation-map`.
- `paperseek doctor --json` distinguishes warnings (e.g., an optional API key or polite-pool email isn't set) from blocking errors (e.g., missing LLM settings or unwritable database path).
