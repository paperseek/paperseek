# PaperSeek

**Open-source literature search, bibliometric exploration, and abstract-based reviews.**

PaperSeek turns a natural-language research question into a prioritized reading list. It plans and refines queries, retrieves candidate papers from your chosen scholarly database, expands citations on OpenAlex when enabled, and scores each paper against your question with a written explanation. Explore results in a bilingual Web workspace, filter by venue rankings and conference acceptance, run bibliometric summaries, export to Zotero or EndNote, and draft cited reviews from selected abstracts.

[GitHub repository](https://github.com/paperseek/paperseek) · [Documentation](https://docs.paperseek.app/) · [中文文档](https://docs.paperseek.app/zh/) · [Try online](https://paperseek.app/)

## Quick start

Requires **Python 3.12 or newer**. The wheel includes the built Web UI (no Node.js needed).

```sh
python -m pip install "paperseek==1.0.0"
paperseek serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765), add an LLM connection under **Settings → Model APIs** (supports OpenAI, Anthropic, Google Gemini, DeepSeek, OpenRouter, DashScope, SiliconFlow, local Ollama, and any OpenAI-compatible API), and ask your research question.

## Key features

- **Eleven scholarly databases:** OpenAlex, arXiv, Crossref, Semantic Scholar, PubMed, Google Scholar (via Serper), PaperHub top CS conferences (+ accepted OpenReview papers), Web of Science Starter, and three Chinese databases (Wanfang Data, NSSD, and Chinese Medical Journals, queried in Chinese).
- **Iterative retrieval & ranking:** Multi-round query refinement, optional OpenAlex citation expansion, local fusion / Embedding + Rerank / System One (Jev) pre-ranking, and LLM relevance scoring with explanations.
- **Venue rankings & open-access links:** Automatic CAS tiers, JCR quartiles and Impact Factor, CCF classes (via ShowJCR), PKU Core / CSSCI labels, Oral / Spotlight / Poster conference badges, and optional Unpaywall open-access PDF lookup.
- **Exports & history:** Persistent local SQLite history, interactive citation maps, bibliometric summaries over the retrieved candidate pool, and CSV, JSON, BibTeX, and RIS exports.
- **Abstract-based reviews (Experimental):** Topic-based paper selection, editable outlines, section-by-section drafting with abstract-linked citations, and Markdown, Word (`.docx`), and BibTeX exports.

## CLI, HTTP API, and MCP

The `paperseek` CLI provides `serve`, `worker`, `search`, `doctor`, `migrate`, and `version`. Export `PAPERSEEK_LLM_*` (and optional source keys) in your shell environment before running terminal searches:

```sh
paperseek doctor --json
paperseek search "How does open-source funding affect maintenance?" --source openalex --search-budget medium --output json
```

When `paperseek serve` is running, the HTTP API is available under `/api/v1` (OpenAPI schema at `/openapi.json`).

To expose PaperSeek tools to an MCP client (Claude Desktop, Cursor, VS Code, Windsurf), install the version-matched MCP package in the same environment:

```sh
python -m pip install "paperseek-mcp==1.0.0"
paperseek-mcp --transport stdio
```

## Data storage and upgrades

By default, Community stores its SQLite database at `~/.paperseek/paperseek.db` alongside `artifacts/` and `credentials.master.key`. Back up the entire `~/.paperseek/` directory together.

For Docker Compose deployment, separate worker processes, reverse proxy setup, and `0.2.x` data migration, see [Self-hosting](https://docs.paperseek.app/self-hosting/) and the [Upgrade guide](https://docs.paperseek.app/self-hosting/upgrade).

## Architecture and license

This distribution packages `paperseek_core` (retrieval, ranking, source/model clients), `paperseek_app` (durable task services and storage ports), and `paperseek_community` (SQLite, local artifacts, FastAPI, CLI, and prebuilt Vue UI).

[Contributing guide](https://docs.paperseek.app/developers/contributing) · [Report an issue](https://github.com/paperseek/paperseek/issues) · [Apache-2.0 license](https://github.com/paperseek/paperseek/blob/main/LICENSE)
