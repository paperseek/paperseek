---
name: paperseek
description: Run local literature searches, configuration checks, exports, and citation exploration with PaperSeek Community. Checks or sets up a Python 3.12+ installation, verifies environment settings, runs durable CLI searches, and connects to the local Web UI or MCP server when helpful.
license: Apache-2.0
compatibility: Requires Python 3.12+ and PaperSeek Community 1.0.0 (includes first-use setup steps). MCP integration uses the matching paperseek-mcp==1.0.0 package.
---

# PaperSeek

Run literature searches locally with PaperSeek Community (`1.0.0`).

## References

- `references/source-routing.md` — choosing among the 11 scholarly databases, field filters, and OpenAlex citation expansion.
- `references/cli-contract.md` — exact subcommands, flags, and JSON output fields for the `paperseek` CLI.
- `references/management-layer.md` — isolated venv installation, `PAPERSEEK_*` configuration, `doctor` diagnostics, `0.2.x` migration, and local Web / MCP setup.
- When command flags differ from these notes, defer to `paperseek <command> --help` or `/openapi.json` from the installed package.

## Recommended workflow

1. **Locate PaperSeek.** Run `paperseek version` in the user's active environment, or check an existing virtual environment (`~/.local/share/paperseek/venv` on macOS/Linux, `%LOCALAPPDATA%\PaperSeek\venv` on Windows). If PaperSeek isn't installed yet, follow `references/management-layer.md` to install `"paperseek==1.0.0"` in an isolated Python 3.12+ venv.
2. **Verify configuration.** Run `paperseek doctor --json`. If `PAPERSEEK_LLM_*` or a required source key is missing, tell the user which environment variable names need to be set locally (never echo or log secret values).
3. **Pick a data source.** Default to `openalex` for general cross-disciplinary questions; consult `references/source-routing.md` for preprints, biomedicine, CS conferences, or Chinese databases.
4. **Run the search.** Execute `paperseek search "QUESTION" --source openalex --output json` and keep the returned `run_id`.
5. **Summarize clearly.** Report the `run_id`, data source, warnings (if any), total returned papers, and the top papers with titles, authors, year, venue/ranking badges, DOI or URL, relevance score, and ranking reason. Present scores as relevance signals for screening, and remind the user to inspect full texts for key claims.
6. **Hand off to Web UI or MCP when useful.** Start `paperseek serve` against the same `--database` path when the user wants interactive filtering, bibliometrics, citation maps, or review drafting. Install `paperseek-mcp==1.0.0` only when configuring an MCP client.

## Safety guidelines

- Never ask users to paste raw API keys into chat, and never write keys into Skill files, commits, tests, or logs.
- Use current `PAPERSEEK_*` environment variable names (convert legacy `0.2.x` `.env` files once via `paperseek migrate --legacy-env OLD --output-env NEW`).
- Report only metadata returned by the data source — never invent missing DOIs, authors, citation counts, or abstracts.
