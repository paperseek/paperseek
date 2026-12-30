# MCP

Integrate PaperSeek with Claude Desktop, Cursor, VS Code, Windsurf, or any client supporting the **Model Context Protocol (MCP)** to expose structured tools for database discovery, durable search execution, result and citation-graph queries, and reference exports.

## 1. Install `paperseek-mcp`

Install `paperseek-mcp` in a **Python 3.12+** environment (installing `paperseek-mcp` automatically installs the matching `"paperseek==1.2.0rc2"` package):

```sh
python -m pip install "paperseek-mcp==1.2.0rc2"
```

## 2. Configure the MCP client (`stdio`)

Add `paperseek` to your client's MCP configuration file. Because `paperseek-mcp` runs as a standalone subprocess separate from Web UI session forms, supply `PAPERSEEK_LLM_*` and optional data-source credentials in the `env` block:

```json
{
  "mcpServers": {
    "paperseek": {
      "command": "paperseek-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "PAPERSEEK_LLM_API_TYPE": "openai_chat",
        "PAPERSEEK_LLM_BASE_URL": "https://api.deepseek.com",
        "PAPERSEEK_LLM_MODEL": "deepseek-chat",
        "PAPERSEEK_LLM_API_KEY": "YOUR_LLM_API_KEY",
        "PAPERSEEK_OPENALEX_API_KEY": "YOUR_OPTIONAL_OPENALEX_KEY"
      }
    }
  }
}
```

- **Virtual-environment executable path:** Desktop applications frequently do not inherit your shell's activated virtual-environment `PATH`. Specify the absolute executable path in `"command"` — for example `"/Users/username/.local/share/paperseek/venv/bin/paperseek-mcp"` on macOS/Linux or `"C:/Users/username/AppData/Local/PaperSeek/venv/Scripts/paperseek-mcp.exe"` on Windows.
- **Configuration check:** Run `paperseek doctor --json` in the same environment prior to connecting. *(Any network proxy saved under Web **Settings → General → Network proxy** is automatically shared via the local database.)*
- **Credential protection:** Keep real API keys in local private client settings only; never commit them to version control.

## 3. Exposed MCP tools

| Tool | Description |
| --- | --- |
| `list_sources` | List all 12 scholarly databases and their current availability |
| `get_source_capabilities` | Inspect supported discipline filter IDs, citation expansion capability, and source options |
| `start_search` | Submit a persistent search (`question`, `source`, `search_budget`) and return `run_id` immediately |
| `get_search_status` | Query current stage and status (`queued`, `running`, `completed`, `completed_with_warnings`, `failed`, `cancelled`) |
| `get_search_events` | Paginate execution events (`1–200` items per page) |
| `get_search_results` | Paginate ranked papers and metadata (`1–200` items per page; iterate `next_cursor` until `null`) |
| `get_citation_graph` | Retrieve nodes and edges of an OpenAlex citation graph |
| `cancel_search` | Request cancellation of a queued or running search |
| `export_results` | Export complete results as `json`, `csv`, `bibtex`, or `ris` |

### Tool invocation workflow

1. Call `list_sources` (and `get_source_capabilities` when applying field filters) to verify valid identifiers.
2. Call `start_search` with your question, source, and budget (`fast`, `medium`, `high`, or `max`), and store the returned `run_id`.
3. Poll `get_search_status` at short intervals until it reaches a terminal status (`completed`, `completed_with_warnings`, `failed`, or `cancelled`).
4. Read ranked papers via `get_search_results` (following `next_cursor`), or call `export_results` to obtain complete BibTeX, RIS, CSV, or JSON output.

Runs persist to `~/.paperseek/paperseek.db` by default (override via `--database` or `PAPERSEEK_DATABASE`), allowing MCP-initiated searches to be opened in the Web UI as well. Keep the MCP server process running while active searches execute; closing a client session does not cancel active tasks unless `cancel_search` is invoked.

## 4. Streamable HTTP transport (optional) {#streamable-http}

For clients connecting over HTTP rather than `stdio`:

```sh
paperseek-mcp --transport streamable-http --host 127.0.0.1 --port 8766 --path /mcp
```

*(Clients requiring legacy SSE can pass `--transport sse-legacy`.)*

- **Idle session expiration:** Streamable HTTP sessions close after 30 minutes of inactivity (subsequent requests with the expired session ID receive HTTP `404` so the client establishes a new session); running or completed searches remain accessible via their `run_id`.
- **Non-loopback deployments:** Listening on non-local addresses requires `PAPERSEEK_MCP_SERVICE_TOKEN` (sent via `Authorization: Bearer <token>` on every request), an HTTPS `PAPERSEEK_MCP_PUBLIC_URL` behind a TLS-terminating reverse proxy, and explicit `PAPERSEEK_MCP_ALLOWED_HOSTS` and `PAPERSEEK_MCP_ALLOWED_ORIGINS` allowlists. Because all connected clients share the instance's database and configured provider keys, restrict HTTP deployments to private authenticated environments.

## Troubleshooting

- **Client fails to start `paperseek-mcp`:** Set `"command"` to the full binary path inside your Python 3.12+ virtual environment, and inspect stderr logs (`stdout` is reserved exclusively for MCP JSON-RPC frames under `stdio`).
- **Missing LLM settings error:** Verify that `PAPERSEEK_LLM_API_TYPE`, `PAPERSEEK_LLM_BASE_URL`, `PAPERSEEK_LLM_MODEL`, and `PAPERSEEK_LLM_API_KEY` are defined in the client's `env` configuration.
- **Shell-capable coding agents:** See the [Agent Skill guide](skill.md) to operate PaperSeek directly through the `paperseek` CLI without running an MCP server.
