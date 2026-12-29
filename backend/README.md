# PaperSeek

**Open-source literature search, reference verification, bibliometric analysis, and abstract-based reviews.**

PaperSeek turns a natural-language research question into a prioritized reading list. It plans and refines queries, retrieves candidate papers from a selected scholarly database, expands citations on OpenAlex when enabled, and scores each paper against the question with a written explanation. Results can be explored in a bilingual Web workspace (with Light, Dark, and System themes), filtered by journal rankings and conference acceptance, audited in Reference Verification, analyzed with corpus bibliometrics, exported to Zotero or EndNote, and synthesized into cited review drafts from selected abstracts.

[GitHub repository](https://github.com/paperseek/paperseek) · [Documentation](https://docs.paperseek.app/) · [中文文档](https://docs.paperseek.app/zh/) · [Try online](https://paperseek.app/)

## Quick start

Requires **Python 3.12 or newer**. The published wheel includes the prebuilt Web UI and does not require Node.js.

```sh
python -m pip install "paperseek==1.2.0rc1"
paperseek serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765), configure an LLM connection under **Settings → Model service** (with presets for OpenAI, Anthropic, Google Gemini, DeepSeek, OpenRouter, Alibaba Cloud Model Studio, SiliconFlow, Moonshot AI, Z.ai / Zhipu AI, Volcengine Ark / BytePlus, local Ollama, and custom OpenAI-compatible endpoints), and submit a research question.

## Key features

- **Twelve scholarly databases:** OpenAlex, arXiv, Crossref, DataCite, Semantic Scholar, PubMed, Google Scholar (via Serper), PaperHub top CS conferences (+ accepted OpenReview papers), Web of Science Starter, and three Chinese databases (Wanfang Data, NSSD, and Chinese Medical Journals, queried in Chinese).
- **Iterative retrieval & ranking:** Optional local `LiteParse` reference-document attachment parsing for Stage 1 intent grounding, multi-round query refinement, optional OpenAlex citation expansion, local fusion / Embedding + Rerank / Decision (Jev) pre-ranking, and LLM relevance scoring with explanations.
- **Reference verification:** Server-side batch checks (up to 500 citations per batch) across Crossref, DataCite, arXiv, PubMed, OpenAlex, Semantic Scholar, NSSD, and Wanfang, with optional AI assistance, web verification, and dual-mode BibTeX, CSV, and JSON exports.
- **Venue rankings & open-access links:** Automatic CAS tiers, JCR quartiles and Impact Factor, CCF classes (via ShowJCR), PKU Core / CSSCI labels, Oral / Spotlight / Poster conference badges, and optional Unpaywall open-access PDF lookup.
- **Exports & history:** Persistent local SQLite history, interactive citation maps, bibliometric analysis over the retrieved candidate pool, and CSV, JSON, BibTeX, and RIS exports.
- **Abstract-based reviews (Experimental):** Topic-based paper selection, editable outlines, section-by-section drafting with abstract-linked citations, and Markdown, Word (`.docx`), and BibTeX exports.

## CLI, HTTP API, and MCP

The `paperseek` CLI provides `serve`, `worker`, `search`, `doctor`, `migrate`, and `version`. Configure `PAPERSEEK_LLM_*` (and optional source keys) in the active process environment before running terminal searches:

```sh
paperseek doctor --json
paperseek search "How does open-source funding affect maintenance?" --source openalex --search-budget medium --output json
```

When `paperseek serve` is running, the HTTP API is served under `/api/v1` (OpenAPI schema at `/openapi.json`).

To expose PaperSeek tools to an MCP client (Claude Desktop, Cursor, VS Code, Windsurf), install the matching MCP package in the same environment:

```sh
python -m pip install "paperseek-mcp==1.2.0rc1"
paperseek-mcp --transport stdio
```

## Data storage and upgrades

By default, Community stores its SQLite database at `~/.paperseek/paperseek.db` alongside `artifacts/` and `credentials.master.key`. Back up the complete `~/.paperseek/` directory together.

For Docker Compose deployment, separate worker processes, reverse-proxy configuration, and `0.2.x` data migration, see [Self-hosting](https://docs.paperseek.app/self-hosting/) and the [Upgrade guide](https://docs.paperseek.app/self-hosting/upgrade).

## Architecture and license

This distribution packages `paperseek_core` (retrieval, ranking, source and model clients), `paperseek_app` (durable task services and storage ports), and `paperseek_community` (SQLite persistence, local artifacts, FastAPI, CLI, and prebuilt Vue UI).

[Contributing guide](https://docs.paperseek.app/developers/contributing) · [Report an issue](https://github.com/paperseek/paperseek/issues) · [Apache-2.0 license](https://github.com/paperseek/paperseek/blob/main/LICENSE)
