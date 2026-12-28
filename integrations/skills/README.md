# PaperSeek Agent Skill

`integrations/skills/paperseek/` provides an Agent Skill for coding and research agents with local shell execution (such as Claude Code, Codex, Cursor, and Antigravity). It documents how to verify or install PaperSeek Community (`1.2.0rc1`), validate configuration, select a scholarly database, execute searches, and export saved results.

## Capabilities covered

- **CLI execution:** Running `paperseek version`, `doctor`, `search`, `serve`, `worker`, and `migrate` from an isolated Python 3.12+ virtual environment.
- **Source routing:** Selecting among PaperSeek's 12 scholarly databases (OpenAlex, arXiv, PubMed, PaperHub, Crossref, DataCite, Semantic Scholar, Google Scholar, Web of Science, Wanfang Data, NSSD, and Chinese Medical Journals) and applying discipline filters or OpenAlex citation expansion.
- **Web UI & MCP integration:** Starting the local Web server (`/api/v1`) for interactive filtering, bibliometrics, and review drafting, or configuring the version-matched `paperseek-mcp` package when an MCP client is used.

## Local installation

Install PaperSeek Community from PyPI:

```sh
python -m pip install "paperseek==1.2.0rc1"
paperseek doctor --json
```

Or install in editable mode from a repository checkout:

```sh
python -m pip install -e ./backend
paperseek doctor --json
```

To enable the Skill, copy the complete `integrations/skills/paperseek/` directory (keeping `SKILL.md` and `references/` together) into your client's Skills directory. See the [Agent Skill guide](https://docs.paperseek.app/developers/skill) for full setup and usage instructions.
