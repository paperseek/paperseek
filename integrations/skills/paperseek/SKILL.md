---
name: paperseek
description: Run local literature searches, configuration checks, exports, and citation exploration with PaperSeek Community. Verifies or installs a Python 3.12+ environment, checks environment settings, executes durable CLI searches, and integrates with the local Web UI or MCP server when needed.
license: Apache-2.0
compatibility: Requires Python 3.12+ and PaperSeek Community 1.2.0rc2 (includes first-use installation steps). MCP integration uses the matching paperseek-mcp==1.2.0rc2 package.
---

# PaperSeek

Execute local literature searches and workspace diagnostics with PaperSeek Community (`1.2.0rc2`).

## Reference files

- `references/source-routing.md` — choosing among the 12 scholarly databases, field filters, and OpenAlex citation expansion.
- `references/cli-contract.md` — subcommands, flags, and JSON output fields for the `paperseek` CLI.
- `references/management-layer.md` — isolated virtual-environment setup, `PAPERSEEK_*` configuration, `doctor` diagnostics, `0.2.x` migration, and local Web / MCP setup.
- If command flags differ from these reference files, follow `paperseek <command> --help` or `/openapi.json` from the installed package.

## Standard workflow

1. **Locate PaperSeek.** Run `paperseek version` in the active environment, or check standard isolated virtual environments (`~/.local/share/paperseek/venv` on macOS/Linux, `%LOCALAPPDATA%\PaperSeek\venv` on Windows). If PaperSeek is not installed, follow `references/management-layer.md` to install `"paperseek==1.2.0rc2"` in an isolated Python 3.12+ virtual environment.
2. **Validate configuration.** Run `paperseek doctor --json`. If required `PAPERSEEK_LLM_*` or source credentials are missing, report the missing environment variable names so the user can configure them locally (never print or log secret values).
3. **Select a data source.** Default to `openalex` for general cross-disciplinary topics; consult `references/source-routing.md` for preprints, biomedicine, computer-science conferences, or Chinese databases.
4. **Execute the search.** Run `paperseek search "QUESTION" --source openalex --output json` and record the returned `run_id`.
5. **Present results.** Summarize the `run_id`, data source, warnings (if any), total returned papers, and top papers with title, authors, year, venue/ranking badges, DOI or URL, relevance score, and ranking explanation. Treat relevance scores as screening signals and advise checking original full texts before formal citation.
6. **Connect Web UI or MCP when requested.** Start `paperseek serve` against the same `--database` path when interactive filtering, bibliometrics, citation maps, or review drafting are needed. Install `paperseek-mcp==1.2.0rc2` only when configuring an MCP client.

## Safety rules

- Never ask users to paste raw API keys into chat, and never write credentials into Skill files, commits, tests, or logs.
- Use current `PAPERSEEK_*` environment variable names (convert legacy `0.2.x` `.env` files once via `paperseek migrate --legacy-env OLD --output-env NEW`).
- Report only metadata returned by the data source; never fabricate missing DOIs, authors, citation counts, or abstracts.
