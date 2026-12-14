# Developers

Automate literature searches from scripts, AI coding/research agents, or custom applications — or contribute directly to PaperSeek.

## Choose an integration surface

All four entry points call the exact same `paperseek_app` services and share your local SQLite database (`~/.paperseek/paperseek.db` by default):

| Integration | Best when you want to… |
| --- | --- |
| [Command line (CLI)](cli.md) | Run searches, health checks, servers, or migrations from terminal scripts and cron jobs |
| [MCP server](mcp.md) | Give Claude Desktop, Cursor, VS Code, Windsurf, or another MCP client structured literature-search tools |
| [Agent Skill](skill.md) | Teach a command-capable agent (Claude Code, Codex, Cursor, Antigravity) how to install, diagnose, and run PaperSeek locally |
| [HTTP API](api.md) | Build your own dashboard or service against a running `paperseek serve` instance (`/api/v1`) |

## Contribute to PaperSeek

- [Contributing](contributing.md) — repository layout, local dev environment, test commands, and documentation conventions.
- [Architecture](architecture.md) — module map, bibliometrics storage layout, and workspace internals.
- [Interface guidelines](design-system.md) — CSS tokens, UI primitives, and responsive layout rules.
