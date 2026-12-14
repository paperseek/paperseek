# Agent Skill

If you use a coding or research agent that supports **Skills** and local terminal commands (such as Claude Code, Codex, Cursor, or Antigravity), adding the PaperSeek Skill teaches it how to install or locate PaperSeek Community, verify configuration, pick the right scholarly database, run searches, and summarize or export saved papers.

Everything runs locally on your machine using your own model and data-source settings — no PaperSeek account or running MCP server is needed.

## 1. Install the Skill

The Skill lives in the repository at [integrations/skills/paperseek](https://github.com/paperseek/paperseek/tree/main/integrations/skills/paperseek):

1. Use your agent client's Skill installer to add that directory, or copy the entire `paperseek/` folder into your client's user-level or project-level Skills directory.
2. Keep `SKILL.md` and the `references/` subfolder together — `references/` holds the isolated venv setup recipes, CLI flag contract, and 11-database routing guide.
3. Reload Skills in your client if needed and confirm **`paperseek`** appears in its available skills list.

*(You can add the Skill even before installing PaperSeek — the Skill includes step-by-step instructions for setting up an isolated Python 3.12+ environment on first use.)*

## 2. Configure model and source environment variables

Because the agent invokes the `paperseek` CLI in a shell subprocess, export your `PAPERSEEK_LLM_*` (and optional data-source) variables in your shell profile or your agent client's private environment settings — see [Command line setup](cli.md#1-set-environment-credentials) and the [Configuration reference](../reference/configuration.md).

> **Keep secrets out of chat:** Never paste raw API keys into the chat prompt or into `SKILL.md`. If a required variable isn't set yet, `paperseek doctor --json` reports the missing variable name so you can export it locally.

## 3. Run your first agent-driven search

Give your agent a concrete research prompt, for example:

> Use the PaperSeek Skill to find papers on how funding mechanisms affect long-term open-source software maintenance. Check my local installation first (or install PaperSeek in an isolated environment if missing) and verify configuration with `doctor`. Search OpenAlex, save the run, and summarize the top papers with venue badges and source links.

Behind the scenes, the Skill guides the agent to:

1. Check `paperseek version` (reusing an existing virtual environment if present, or installing `"paperseek==1.0.0"` cleanly into a dedicated Python 3.12+ venv).
2. Run `paperseek doctor --json` offline to confirm your LLM and source settings are ready.
3. Choose the best database for your topic (for example `openalex`, `arxiv`, `paperhub`, `pubmed`, `wanfang`, `nssd`, or `yiigle`) and execute `paperseek search ... --output json`.
4. Report the `run_id`, warnings, total paper count, and top ranked papers with relevance scores, reasons, venue tiers, and links.

## 4. Follow up or open the Web workspace

Because CLI runs persist to `~/.paperseek/paperseek.db`, you can ask the agent to inspect or export earlier runs, or launch `paperseek serve` to explore the same run interactively in your browser (filtering by journal tier, viewing bibliometrics, opening the citation map, or drafting a review):

> Start `paperseek serve` on my local database so I can inspect the search we just ran in the browser, and export the top results to BibTeX for Zotero.

## Skill vs. MCP vs. HTTP API

| Option | Best fit |
| --- | --- |
| **Agent Skill** | Agents with local terminal access that benefit from guided setup, database selection heuristics, and direct `paperseek` CLI execution |
| [MCP server](mcp.md) | Chat/IDE assistants (like Claude Desktop) that call typed MCP tools without running arbitrary shell commands |
| [HTTP API](api.md) | Custom web apps, dashboards, or backend pipelines integrating with `/api/v1` |
