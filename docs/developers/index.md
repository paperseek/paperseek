# Developers

Integrate PaperSeek into terminal scripts, AI coding and research agents, or external applications, or contribute directly to the project.

## Integration interfaces

All four integration entry points invoke the same `paperseek_app` service layer and share your local SQLite database (`~/.paperseek/paperseek.db` by default):

| Interface | Recommended scenario |
| --- | --- |
| [Command line (CLI)](cli.md) | Execute searches, diagnostics, servers, or migrations from terminal scripts and scheduled tasks |
| [MCP server](mcp.md) | Provide structured literature-search tools to Claude Desktop, Cursor, VS Code, Windsurf, or other MCP clients |
| [Agent Skill](skill.md) | Guide a shell-capable agent (Claude Code, Codex, Cursor, Antigravity) to install, validate, and run PaperSeek locally |
| [HTTP API](api.md) | Integrate custom applications or services against a running `paperseek serve` instance (`/api/v1`) |

## Project contribution

- [Contributing](contributing.md) — repository layout, local development environment, test commands, and documentation conventions.
- [Architecture](architecture.md) — module map, bibliometric storage design, and workspace internals.
- [Interface guidelines](design-system.md) — CSS design tokens, UI primitives, and responsive layout rules.
