# PaperSeek Agent Skill

`integrations/skills/paperseek/` is an Agent Skill for coding and research agents that can run local commands (such as Claude Code, Codex, Cursor, and Antigravity). It teaches the agent how to check or install PaperSeek Community (`1.0.0`), verify configuration, choose the best scholarly database for a question, run searches, and export saved results.

## What the Skill covers

- **CLI workflow:** Running `paperseek version`, `doctor`, `search`, `serve`, `worker`, and `migrate` safely from an isolated Python 3.12+ environment.
- **Source selection:** Picking among PaperSeek's 11 scholarly databases (OpenAlex, arXiv, PubMed, PaperHub, Crossref, Semantic Scholar, Google Scholar, Web of Science, Wanfang Data, NSSD, and Chinese Medical Journals) and applying field filters or OpenAlex citation expansion.
- **Local Web & MCP handoff:** Opening the local Web UI (`/api/v1`) for interactive filtering, bibliometrics, and reviews, or connecting the version-matched `paperseek-mcp` server when needed.

## Install PaperSeek locally

If you haven't installed PaperSeek yet, install it from PyPI or from a repository checkout:

```sh
python -m pip install "paperseek==1.0.0"
paperseek doctor --json
```

Or from this checkout during development:

```sh
python -m pip install -e ./backend
paperseek doctor --json
```

To add the Skill to your agent, copy the complete `integrations/skills/paperseek/` directory (keeping `SKILL.md` and `references/` together) into your client's Skills folder. See the [Agent Skill guide](https://docs.paperseek.app/developers/skill) for step-by-step usage.
