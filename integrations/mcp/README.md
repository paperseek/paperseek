# PaperSeek MCP (`paperseek-mcp`)

`paperseek-mcp` exposes your local PaperSeek Community installation over the Model Context Protocol (MCP), so assistants such as Claude Desktop, Cursor, VS Code, and Windsurf can run literature searches, inspect results and citation graphs, and export references.

<!-- mcp-name: io.github.paperseek/paperseek -->

## Install

Requires **Python 3.12+**. Installing `paperseek-mcp` automatically pulls in the matching `paperseek` release:

```sh
python -m pip install "paperseek-mcp==1.0.0"
```

## Quick configuration (stdio)

Point your MCP client at `paperseek-mcp` (use the full path inside your virtual environment if it isn't on the desktop app's `PATH`) and pass your model credentials via `env`:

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
        "PAPERSEEK_LLM_API_KEY": "YOUR_LLM_API_KEY"
      }
    }
  }
}
```

You can verify your environment before connecting an MCP client by running `paperseek doctor --json` with the same environment variables.

## Transports and storage

Stdio is recommended for local desktop and IDE agents:

```sh
paperseek-mcp --transport stdio
```

For clients that connect over HTTP on localhost:

```sh
paperseek-mcp --transport streamable-http --host 127.0.0.1 --port 8766 --path /mcp
paperseek-mcp --transport sse-legacy --host 127.0.0.1 --port 8766
```

- **Durable runs:** `start_search` returns a `run_id` stored in SQLite (default `~/.paperseek/paperseek.db`, configurable via `--database` or `PAPERSEEK_DATABASE`). Follow progress and read results with that `run_id` even if the client reconnects.
- **Private HTTP security:** Exposing HTTP beyond `127.0.0.1` requires `PAPERSEEK_MCP_SERVICE_TOKEN` (`Authorization: Bearer <token>`), an HTTPS `PAPERSEEK_MCP_PUBLIC_URL`, and explicit `PAPERSEEK_MCP_ALLOWED_HOSTS` / `PAPERSEEK_MCP_ALLOWED_ORIGINS` allowlists. All clients connected to one instance share its local database and configured API keys.

Full tool reference, pagination examples, and troubleshooting: [MCP guide](https://docs.paperseek.app/developers/mcp).
