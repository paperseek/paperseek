# Agent Skill

Add the PaperSeek Skill to a coding or research agent that supports **Skills** and local command execution (such as Claude Code, Codex, Cursor, or Antigravity). The Skill guides the agent through environment checks, isolated installation, configuration diagnostics, source selection, CLI searches, and result exports.

All searches execute in your local PaperSeek Community installation without requiring a PaperSeek account or a running MCP server.

## 1. Install the Skill

The Skill directory is located at [integrations/skills/paperseek](https://github.com/paperseek/paperseek/tree/main/integrations/skills/paperseek) in the repository:

1. Add that directory via your agent client's Skill installer, or copy the complete `paperseek/` folder into your client's user-level or project-level Skills directory.
2. Keep `SKILL.md` and the `references/` subfolder together — `references/` documents virtual-environment installation commands, CLI flags, and routing rules across the 12 databases.
3. Reload Skills in your client if required and verify that **`paperseek`** is registered.

*(The Skill can be installed before PaperSeek itself; first-use instructions guide the agent through setting up an isolated Python 3.12+ virtual environment.)*

## 2. Configure model and source credentials

Because the agent invokes the `paperseek` CLI in a subprocess, export `PAPERSEEK_LLM_*` (and optional data-source) environment variables in your shell profile or your agent client's private environment settings — see [Configure environment credentials](cli.md#environment-credentials) and the [Configuration reference](../reference/configuration.md).

::: warning Protect API keys
Never paste raw API keys into chat prompts or into `SKILL.md`. When required variables are unset, `paperseek doctor --json` reports the variable names so you can configure them locally.
:::

## 3. Execute an agent-assisted search

Prompt your agent with a specific research question, for example:

> Use the PaperSeek Skill to search for literature on how funding mechanisms affect long-term open-source software maintenance. Check the local installation first (or install PaperSeek in an isolated virtual environment if missing) and verify configuration with `doctor`. Search OpenAlex, save the run, and summarize the top papers with venue badges and source links.

Execution sequence guided by the Skill:

1. Check `paperseek version` (reusing an existing dedicated virtual environment when present, or installing `"paperseek==1.2.0rc2"` in a Python 3.12+ virtual environment).
2. Run `paperseek doctor --json` offline to verify required LLM and source configuration before making network requests.
3. Select the database matching the topic (`openalex`, `arxiv`, `paperhub`, `pubmed`, `wanfang`, `nssd`, `yiigle`, etc.) and execute `paperseek search ... --output json`.
4. Report the `run_id`, warnings, total paper count, and top ranked papers with relevance scores, explanations, venue badges, and URLs.

## 4. Open saved runs in the Web workspace

Because CLI runs persist to `~/.paperseek/paperseek.db`, you can ask the agent to export earlier runs or start `paperseek serve` to inspect the same run in the browser (filtering by journal tier, running bibliometrics, viewing citation maps, or drafting a review):

> Start `paperseek serve` using the same local database so I can inspect the search run in the browser, and export the results to BibTeX for Zotero.

## Integration comparison

| Interface | Recommended scenario |
| --- | --- |
| **Agent Skill** | Agents with local shell execution that benefit from guided installation, database selection rules, and direct `paperseek` CLI invocation |
| [MCP server](mcp.md) | Assistants (such as Claude Desktop) that invoke structured MCP tools without arbitrary shell commands |
| [HTTP API](api.md) | Custom web interfaces, dashboards, or backend services integrating with `/api/v1` |
