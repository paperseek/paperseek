# PaperSeek MCP (`paperseek-mcp`)

`paperseek-mcp` exposes a local PaperSeek Community installation over the Model Context Protocol (MCP), enabling clients such as Claude Desktop, Cursor, VS Code, and Windsurf to run literature searches, inspect results and citation graphs, and export references.

<!-- mcp-name: io.github.paperseek/paperseek -->

## Installation

Requires **Python 3.12 or newer**. Installing `paperseek-mcp` installs the matching `paperseek` package automatically:

```sh
python -m pip install "paperseek-mcp==1.2.0rc2"
```

## Client configuration (`stdio`)

Configure your MCP client to invoke `paperseek-mcp` (use the absolute executable path inside your virtual environment if the environment is not on the client's `PATH`) and supply model credentials via `env`:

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

To verify configuration offline before connecting an MCP client, run `paperseek doctor --json` with the same environment variables.

## Transports and storage

`stdio` is the recommended transport for local desktop and IDE assistants:

```sh
paperseek-mcp --transport stdio
```

For clients connecting over loopback HTTP:

```sh
paperseek-mcp --transport streamable-http --host 127.0.0.1 --port 8766 --path /mcp
paperseek-mcp --transport sse-legacy --host 127.0.0.1 --port 8766
```

- **Persistent runs:** `start_search` creates a durable task in SQLite (default `~/.paperseek/paperseek.db`, configurable via `--database` or `PAPERSEEK_DATABASE`) and returns a `run_id` used by subsequent status, result, citation-graph, cancellation, and export calls.
- **Non-loopback HTTP security:** Binding beyond `127.0.0.1` requires `PAPERSEEK_MCP_SERVICE_TOKEN` (`Authorization: Bearer <token>`), an HTTPS `PAPERSEEK_MCP_PUBLIC_URL`, and explicit `PAPERSEEK_MCP_ALLOWED_HOSTS` and `PAPERSEEK_MCP_ALLOWED_ORIGINS` allowlists. All clients connected to one instance share its database and configured provider credentials.

Tool reference, pagination details, and troubleshooting: [MCP guide](https://docs.paperseek.app/developers/mcp).
