# MCP

Connect PaperSeek to Claude Desktop, Cursor, VS Code, Windsurf, or any assistant supporting the **Model Context Protocol (MCP)**. Your assistant gets structured tools to discover databases, run durable searches, read ranked papers and citation graphs, and export references.

## 1. Install `paperseek-mcp`

Install `paperseek-mcp` in a Python **3.12+** environment (it automatically pulls in the matching `"paperseek==1.0.0"` package):

```sh
python -m pip install "paperseek-mcp==1.0.0"
```

## 2. Configure your MCP client (`stdio`)

Add `paperseek` to your client's MCP configuration file. Because `paperseek-mcp` runs as its own subprocess (separate from browser form settings), pass your `PAPERSEEK_LLM_*` and optional data-source credentials in the `env` block:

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

- **Tip for virtual environments:** Desktop apps often don't inherit your shell's activated venv `PATH`. Use the full executable path in `"command"` — for example `"/Users/you/.local/share/paperseek/venv/bin/paperseek-mcp"` on macOS/Linux or `"C:/Users/you/AppData/Local/PaperSeek/venv/Scripts/paperseek-mcp.exe"` on Windows.
- **Pre-flight check:** Run `paperseek doctor --json` in the same environment first to verify your variables. *(Any network proxy saved in Web **Settings → General → Network proxy** is shared automatically through the local database.)*
- **Keep keys private:** Store real API keys only in your local private client config — never commit them to Git.

## 3. Available MCP tools

| Tool | What it does |
| --- | --- |
| `list_sources` | List all 11 scholarly databases and their current availability |
| `get_source_capabilities` | Inspect supported field filter IDs, citation expansion support, and options for a source |
| `start_search` | Submit a durable search (`question`, `source`, `search_budget`) and return `run_id` immediately |
| `get_search_status` | Poll current stage and run status (`queued`, `running`, `completed`, `completed_with_warnings`, `failed`, `cancelled`) |
| `get_search_events` | Paginate detailed execution events (`1–200` items per call) |
| `get_search_results` | Paginate ranked papers and metadata (`1–200` items per call; follow `next_cursor` until `null`) |
| `get_citation_graph` | Read nodes and edges of an OpenAlex citation map |
| `cancel_search` | Cancel a queued or running search |
| `export_results` | Export the full reading list as `json`, `csv`, `bibtex`, or `ris` |

### Typical tool workflow

1. Call `list_sources` (and `get_source_capabilities` if filtering by field) to confirm valid IDs.
2. Call `start_search` with your question, source, and budget (`fast`, `medium`, `high`, or `max`), and keep the returned `run_id`.
3. Poll `get_search_status` every few seconds until it reaches a terminal state (`completed`, `completed_with_warnings`, `failed`, or `cancelled`).
4. Read papers with `get_search_results` (following `next_cursor`), or call `export_results` to grab a complete BibTeX / RIS / CSV / JSON export.

Runs are stored in `~/.paperseek/paperseek.db` (override with `--database` or `PAPERSEEK_DATABASE`), so you can inspect any MCP-created search in the Web UI as well. Keep the MCP server running while its worker finishes active runs; disconnecting a client session leaves active runs executing unless `cancel_search` is called.

## 4. Running over Streamable HTTP (optional)

For clients that connect over HTTP instead of `stdio`:

```sh
paperseek-mcp --transport streamable-http --host 127.0.0.1 --port 8766 --path /mcp
```

*(Older clients that still require legacy SSE can pass `--transport sse-legacy`.)*

- **Session timeouts:** Idle Streamable HTTP sessions close after 30 minutes (returning `404` on the old session ID so the client opens a fresh session); active or saved searches remain accessible via their `run_id`.
- **Non-loopback private deployments:** Binding to a non-local interface requires `PAPERSEEK_MCP_SERVICE_TOKEN` (sent as `Authorization: Bearer <token>` on every request), an HTTPS `PAPERSEEK_MCP_PUBLIC_URL` behind a TLS-terminating reverse proxy, and explicit `PAPERSEEK_MCP_ALLOWED_HOSTS` and `PAPERSEEK_MCP_ALLOWED_ORIGINS` allowlists. Because all clients connected to one instance share its database and API keys, use `stdio` or a private authenticated endpoint rather than exposing it publicly.

## Troubleshooting

- **Client fails to spawn `paperseek-mcp`:** Replace `"paperseek-mcp"` with the full path to the binary inside your Python 3.12+ virtual environment, and inspect client stderr logs (`stdout` is reserved strictly for JSON-RPC messages on `stdio`).
- **Missing LLM configuration error:** Confirm `PAPERSEEK_LLM_API_TYPE`, `PAPERSEEK_LLM_BASE_URL`, `PAPERSEEK_LLM_MODEL`, and `PAPERSEEK_LLM_API_KEY` are present inside the MCP client's `env` block.
- **Prefer shell-based agent workflows?** Check out the [Agent Skill guide](skill.md), which works directly through the `paperseek` CLI without running an MCP server.
