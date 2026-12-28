# Installation & Environment Management

## 1. Check for an existing installation

- Locate `paperseek` on `PATH` (`command -v paperseek` on macOS/Linux, `Get-Command paperseek -ErrorAction SilentlyContinue` in PowerShell) or in standard isolated virtual-environment paths (`~/.local/share/paperseek/venv` or `%LOCALAPPDATA%\PaperSeek\venv`), then run `paperseek version`.
- If an earlier version is installed, confirm with the user before upgrading or migrating data, following the [upgrade guide](https://docs.paperseek.app/self-hosting/upgrade).

## 2. Install into an isolated virtual environment

Requires **Python 3.12 or newer**. Reuse an existing dedicated virtual environment when available; otherwise create a new one. If the agent environment does not permit package installation, provide the commands below and resume once installation is complete.

macOS / Linux:

```sh
python3 -m venv "$HOME/.local/share/paperseek/venv"
"$HOME/.local/share/paperseek/venv/bin/python" -m pip install "paperseek==1.2.0rc1"
"$HOME/.local/share/paperseek/venv/bin/paperseek" version
"$HOME/.local/share/paperseek/venv/bin/paperseek" doctor --json
```

Windows PowerShell:

```powershell
$paperseekVenv = Join-Path $env:LOCALAPPDATA 'PaperSeek/venv'
py -3.12 -m venv $paperseekVenv
& "$paperseekVenv/Scripts/python.exe" -m pip install "paperseek==1.2.0rc1"
& "$paperseekVenv/Scripts/paperseek.exe" version
& "$paperseekVenv/Scripts/paperseek.exe" doctor --json
```

Invoke the virtual-environment executable directly by absolute path — global `PATH` changes and PowerShell execution-policy changes are not required. The published wheel includes the prebuilt Web UI (Node.js is required only when building frontend source; see `CONTRIBUTING.md`).

## 3. Optional MCP installation

When configuring an MCP client, install `paperseek-mcp==1.2.0rc1` in the same virtual environment and set the client command to the absolute path of `paperseek-mcp` (`Scripts/paperseek-mcp.exe` on Windows) with `--transport stdio` and the required `PAPERSEEK_*` `env` dictionary. Verify with `paperseek-mcp --help` and a `list_sources` call.

## 4. Environment variables

The CLI and MCP server read credentials and defaults from process environment variables:

- **Storage:** `PAPERSEEK_DATABASE` (defaults to `~/.paperseek/paperseek.db`)
- **Main LLM:** `PAPERSEEK_LLM_API_TYPE` (`openai_chat`, `openai_responses`, or `anthropic_messages`), `PAPERSEEK_LLM_BASE_URL`, `PAPERSEEK_LLM_MODEL`, `PAPERSEEK_LLM_API_KEY`
- **Data sources (optional / source-dependent):** `PAPERSEEK_OPENALEX_API_KEY`, `PAPERSEEK_SEMANTIC_SCHOLAR_API_KEY`, `PAPERSEEK_PUBMED_API_KEY`, `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY`, `PAPERSEEK_WOS_API_KEY`, `PAPERSEEK_WOS_DB`, `PAPERSEEK_WANFANG_API_KEY`
- **Polite pool & open-access lookup:** `PAPERSEEK_CONTACT_EMAIL`, `PAPERSEEK_UNPAYWALL_EMAIL`
- **Network & concurrency:** `PAPERSEEK_PROXY_URLS`, `PAPERSEEK_PROXY_SCOPE`, `PAPERSEEK_MAX_CONCURRENT_RUNS`, `PAPERSEEK_ALLOWED_HOSTS`

Never output secret values into chat, logs, or files. When migrating from `0.2.x`, convert legacy variable names once with:

```bash
paperseek migrate --legacy-env .env.v0.2 --output-env .env
```

## 5. Local Web server & diagnostics

```bash
paperseek serve --database paperseek.db --host 127.0.0.1 --port 8765
```

- Health endpoints: `/health` and `/ready`; REST + SSE API: `/api/v1`; OpenAPI schema: `/openapi.json`.
- Browser routes for a saved search: `/runs/{run_id}`, `/runs/{run_id}/results`, and `/runs/{run_id}/citation-map`.
- `paperseek doctor --json` separates non-blocking warnings (for example, an unset optional source key or polite-pool email) from configuration errors (such as missing LLM settings or an unwritable database path).
