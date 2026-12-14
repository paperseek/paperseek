<div align="center">
  <h1>
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/public/paperseek-lockup-dark.svg">
      <img src="docs/public/paperseek-lockup.svg" width="320" alt="PaperSeek">
    </picture>
  </h1>
  <p><strong>Follow the question. Find the evidence.</strong></p>
  <p>Open-source literature search, bibliometric exploration, and abstract-based reviews.</p>
  <p>
    <a href="https://github.com/paperseek/paperseek/blob/main/LICENSE"><img alt="License: Apache 2.0" src="https://img.shields.io/badge/license-Apache%202.0-171717?style=flat-square"></a>
    <img alt="Version 1.0.0" src="https://img.shields.io/badge/version-1.0.0-171717?style=flat-square">
    <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-171717?style=flat-square">
    <img alt="Vue 3" src="https://img.shields.io/badge/frontend-Vue%203-171717?style=flat-square">
    <a href="https://modelscope.cn/studios/HongMingfeng/PaperSeek"><img alt="Try it on ModelScope" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fapi.paperseek.app%2Fbadges%2Fmodelscope.json&style=flat-square"></a>
  </p>
  <p>
    <a href="https://paperseek.app/">Try online</a> ·
    <a href="https://docs.paperseek.app/">Documentation</a> ·
    <a href="#quick-start">Quick start</a> ·
    <a href="README.zh-CN.md">简体中文</a>
  </p>
</div>

---

[![PaperSeek: follow the question, find the evidence](docs/public/images/readme-banner-en.png)](https://paperseek.app/)

PaperSeek turns a natural-language research question into a prioritized reading list. Enter what you want to investigate, pick a scholarly database, and PaperSeek plans and refines search queries, retrieves candidate papers (with optional citation expansion on OpenAlex), and scores each paper against your question with a written explanation. From the same workspace you can filter by journal rankings or conference acceptance, export to Zotero or EndNote, run bibliometric summaries over the retrieved corpus, and draft an abstract-based literature review with traceable citations.

Run the Community edition locally or on your own server with your preferred LLM API (or local Ollama), or use [PaperSeek online](https://paperseek.app/) directly in the browser. Beyond the Web UI, PaperSeek also ships a CLI, an HTTP API, an MCP server, and an Agent Skill.

## Contents

- [Highlights](#highlights)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [Data sources](#data-sources)
- [Models and ranking](#models-and-ranking)
- [Bibliometrics and reviews](#bibliometrics-and-reviews)
- [CLI, MCP, HTTP API, and Agent Skill](#cli-mcp-http-api-and-agent-skill)
- [Community vs. online](#community-vs-online)
- [What's new in 1.0.0](#whats-new-in-100)
- [Documentation](#documentation)
- [Architecture and contributing](#architecture-and-contributing)
- [Acknowledgements and license](#acknowledgements-and-license)

## Highlights

- **Start with a question, skip hand-crafted Boolean syntax.** Describe the topic, method, population, or research gap in English or Chinese. PaperSeek builds source-specific queries and refines them over multiple rounds based on what comes back.
- **Transparent search process.** Every query iteration, hit count, citation expansion step, and scoring batch is visible while the search runs and saved in local history for later inspection.
- **Eleven scholarly databases.** Search OpenAlex, arXiv, Crossref, Semantic Scholar, PubMed, Google Scholar (via Serper), top CS conferences (PaperHub + OpenReview), Web of Science Starter, Wanfang Data, NSSD, and Chinese Medical Journals.
- **Flexible model stack.** Built-in presets cover OpenAI, Anthropic, Google Gemini, DeepSeek, OpenRouter, DashScope, SiliconFlow, Moonshot, Zhipu, NVIDIA NIM, local Ollama, and any OpenAI-compatible endpoint.
- **Venue rankings, conference acceptance, and open-access links.** Results automatically label CAS tiers, JCR quartiles and Impact Factor, CCF classes, PKU Core / CSSCI Chinese core journals, and Oral / Spotlight / Poster conference status, with optional Unpaywall open-access PDF lookup.
- **Ready for your reference manager.** Filter and export full or selected results as BibTeX, RIS, CSV, or JSON for Zotero, EndNote, JabRef, or downstream scripts.

## Quick start

### Option 1: Python package (fastest for local use)

Requires **Python 3.12+**. The published wheel bundles the built Web UI (no Node.js required).

```sh
python -m pip install "paperseek==1.0.0"
paperseek serve
```

1. Open [http://127.0.0.1:8765](http://127.0.0.1:8765) in your browser (no PaperSeek account needed).
2. Go to **Settings → Model APIs → Add connection** in the bottom-left sidebar, pick your LLM provider (or local **Ollama**), enter your API key, and click **Save**.
3. Return to **Search**, pick a source (for example **OpenAlex** or **arXiv**, both usable right away without a source key), and ask your first research question.

### Option 2: Docker Compose

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.0.0 docker compose up -d
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.0.0"
docker compose up -d
```

Edit `.env` if you want to preconfigure default model or source keys, change the host port (`PAPERSEEK_PORT`), or expose the service on a LAN / reverse proxy (`PAPERSEEK_HOST` and `PAPERSEEK_ALLOWED_HOSTS`; see [Network access](https://docs.paperseek.app/self-hosting/#network-access)). By default Compose listens on `127.0.0.1:8765` and persists data in the `paperseek-data` volume.

### Option 3: ModelScope Studio

Try the hosted [PaperSeek Studio on ModelScope](https://modelscope.cn/studios/HongMingfeng/PaperSeek), or fork it into your own Docker Studio:

<a href="https://modelscope.cn/studios/fork?target=HongMingfeng/PaperSeek"><img src="docs/public/deploy-modelscope.svg" alt="Deploy to ModelScope" height="32"></a>

> **Privacy tip:** Community is a single-user workspace without sign-in. When forking a Studio, set your copy to **Private** so visitors don't share your saved API keys and search history.

### Option 4: Install from source

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

The Python package lives under `backend/`. If you are modifying the Vue frontend in `web/`, see [CONTRIBUTING.md](CONTRIBUTING.md) for frontend build commands.

### Data directory and configuration notes

- **Local storage:** By default, history, artifacts, and the local credential encryption key (`credentials.master.key`) live under `~/.paperseek/` (SQLite file `~/.paperseek/paperseek.db`). Back up the entire `~/.paperseek/` directory together.
- **Web UI vs. CLI/MCP settings:** Connections saved in the Web UI are stored encrypted in `~/.paperseek/`. When running `paperseek search` from the terminal or using `paperseek-mcp`, export `PAPERSEEK_*` environment variables in your shell or MCP client configuration (Docker Compose loads `.env` automatically; direct CLI commands read your shell environment). See [.env.example](.env.example) and the [Configuration reference](https://docs.paperseek.app/reference/configuration).

## How it works

[![Watch the PaperSeek tour: from a research question to a cited review](docs/public/images/promo-video-poster.jpg)](https://docs.paperseek.app/videos/paperseek-promo.mp4)

*A 70-second walkthrough from question to review — click the image to play.*

Each search runs against **one chosen data source** in four visible stages:

| Stage | What PaperSeek does | What you see in the UI |
| --- | --- | --- |
| 1. Intent & queries | Analyzes your question and plans source-appropriate queries | Parsed research scope and initial query plan |
| 2. Query iterations | Tests queries against the source and refines broad or empty queries | Every query round and the hit count reported by the source |
| 3. Recall & ranking | Deduplicates retrieved pages, optionally expands citations, runs pre-ranking, and scores relevance with your LLM | Candidate counts, scoring batches, and per-paper explanations |
| 4. Results | Labels journal tiers and open-access links, and saves the run | Filterable paper cards, exports, bibliometrics, and review picker |

> **Reading the numbers:** A database might report tens of thousands of total matches for a query while PaperSeek fetches a bounded pool of candidate pages within your chosen budget (`Auto`, `Fast`, `Balanced`, `Deep`, or `Exhaustive`), then sends the top pre-ranked candidates to the LLM for relevance scoring.

## Data sources

| Source | Best for | Key requirement (Community) |
| --- | --- | --- |
| OpenAlex | Broad cross-disciplinary search and citation expansion | Recommended (free key avoids shared rate limits) |
| arXiv | Preprints in CS, physics, math, statistics, q-bio, economics | None |
| Crossref | Publisher metadata and DOI verification | None |
| Semantic Scholar | Cross-disciplinary papers and citation metadata | Optional (recommended for heavy use) |
| PubMed | Biomedicine and life sciences | Optional NCBI API key |
| Google Scholar (via Serper) | Broad web scholarly discovery through Serper | Serper API key required |
| PaperHub (+ OpenReview) | Top CS conferences (ICLR, ICML, NeurIPS, AAAI, etc.) with Oral / Spotlight / Poster tags | None |
| Web of Science Starter | Clarivate WoS collection search | Clarivate API key required |
| Wanfang Data (万方数据) | Chinese journal articles, theses, and conference papers | Wanfang AppKey required |
| NSSD (国家哲社科期刊库) | Chinese humanities and social sciences journals | None |
| Chinese Medical Journals (中华医学期刊库) | Chinese Medical Association journals (titles and abstracts) | None |

- **Chinese database support:** Searches on Wanfang, NSSD, and Chinese Medical Journals automatically plan and query in Chinese terminology regardless of the language of your question.
- **Key rotation & network proxy:** OpenAlex and Serper accept comma- or space-separated key pools. If your network cannot reach a model provider or database directly, configure an HTTP(S) proxy in **Settings → General → Network proxy**.
- Details and API key application links: [Data sources guide](https://docs.paperseek.app/guide/sources).

## Models and ranking

Your **LLM connection** handles query planning, relevance scoring, and review writing. Choose the protocol that matches your provider endpoint:

| Protocol | Config value | Typical providers |
| --- | --- | --- |
| OpenAI-compatible Chat Completions | `openai_chat` | DeepSeek, OpenRouter, Google Gemini (OpenAI endpoint), DashScope, SiliconFlow, Moonshot, Zhipu, NVIDIA NIM, local Ollama / vLLM |
| OpenAI Responses | `openai_responses` | OpenAI official API (`/v1/responses`) |
| Anthropic Messages | `anthropic_messages` | Anthropic Claude official API and Anthropic-compatible endpoints |

Before the main LLM scores papers, **candidate pre-ranking** narrows large candidate pools down to the scoring budget:

- **Local fusion (default):** Combines lexical matching, local semantic hashing, and multi-lane retrieval ranks out of the box — no extra API needed.
- **Embedding + Rerank:** Uses an external Embedding API (plus an optional Reranker API) for dense vector retrieval before LLM scoring.
- **System One decision (e.g., Jev):** Uses a fast decision model such as TypeSafe Jev (`jev-latest`) or SiliconFlow decision models to screen up to 2× the final candidate budget before main LLM scoring.

Details and setup tips: [Models & ranking guide](https://docs.paperseek.app/guide/models).

## Bibliometrics and reviews

- **Bibliometrics:** Pick any completed search to analyze its full retrieved and deduplicated candidate set — publication year trends, venue rankings (CAS / JCR / CCF), top authors, institutions, countries, keyword co-occurrence networks, and bibliographic coupling networks. No extra LLM calls are needed. See [Bibliometrics](https://docs.paperseek.app/guide/bibliometrics).
- **Reviews (Experimental):** Select 2–256 papers with abstracts (or let the writing model auto-select papers by topic), review and edit a structured outline, and generate a cited draft section by section. Every citation traces back to quoted sentences in the source abstract, omitted papers include explicit reasons, and finished drafts export to **Markdown, Word (`.docx`), and BibTeX**. Because drafts are synthesized from abstracts and metadata, always read the original full-text papers before citing claims in your own work. See [Literature reviews](https://docs.paperseek.app/guide/reviews).

## CLI, MCP, HTTP API, and Agent Skill

### Command line

Export your `PAPERSEEK_LLM_*` (and optional source) environment variables, then run searches or manage your local workspace from the terminal:

```sh
paperseek doctor --json
paperseek search "How does open-source funding affect maintenance?" --source openalex --search-budget medium --output json
```

The CLI provides six subcommands: `serve`, `worker`, `search`, `doctor`, `migrate`, and `version`.

### Model Context Protocol (MCP)

Install the version-matched MCP server in the same Python environment to expose PaperSeek tools to Claude Desktop, Cursor, VS Code, Windsurf, or any MCP client:

```sh
python -m pip install "paperseek-mcp==1.0.0"
paperseek-mcp --transport stdio
```

MCP tools let an assistant list sources, start searches, poll status, inspect paginated results and citation graphs, cancel runs, and export JSON, CSV, BibTeX, or RIS. Streamable HTTP is also supported for local or private server setups.

### HTTP API

When `paperseek serve` is running, the versioned REST + SSE API is available under `/api/v1`, with interactive OpenAPI schema metadata at `/openapi.json`.

### Agent Skill

Copy [integrations/skills/paperseek](integrations/skills/paperseek) into an agent client that supports Skills and local shell commands (such as Claude Code, Codex, Cursor, or Antigravity). It guides the agent to check or install PaperSeek in an isolated environment, verify configuration via `paperseek doctor`, run searches, and summarize saved results.

[CLI guide](https://docs.paperseek.app/developers/cli) · [MCP setup](https://docs.paperseek.app/developers/mcp) · [HTTP API](https://docs.paperseek.app/developers/api) · [Agent Skill](https://docs.paperseek.app/developers/skill)

## Community vs. online

Both editions share the exact same search engine and Vue workspace; they differ in where data is stored and how models are supplied:

| | Community edition | PaperSeek online |
| --- | --- | --- |
| Runs on | Your computer or server | [paperseek.app](https://paperseek.app/) |
| Account | None required | Required for saved history, bibliometrics, and reviews (anonymous one-off BYOK search also available) |
| Models | Your own API keys or local models (Ollama, vLLM, LAN endpoints) | Built-in **PaperSeek Service** (20 free daily credits during public beta) or **Your own key** (public endpoints) |
| Data storage | Local SQLite database and files (`~/.paperseek/`) | Account-isolated cloud storage |

[Online edition guide →](https://docs.paperseek.app/online/)

## What's new in 1.0.0

PaperSeek 1.0 is a ground-up refactor built around durable database-backed tasks and a unified workspace:

- **Three-module workspace:** Search, Bibliometrics, and Reviews live side by side in a collapsible sidebar with independent histories, plus unified Settings for models, data sources, network proxy, and local data management.
- **Durable concurrent tasks:** Up to 4 searches and reviews run concurrently by default (`PAPERSEEK_MAX_CONCURRENT_RUNS`), with checkpoint recovery, clean cancellation, and parallel scoring / explanation batches.
- **Smarter zero-hit recovery & shared pacing:** Empty searches retry up to twice with concept-checked queries; rate-limit cooldowns and request pacing are shared across all active tasks.
- **Venue rankings, Chinese core journals, and open-access lookup:** CAS, JCR, CCF (via [ShowJCR](https://github.com/hitfyd/ShowJCR)), PKU Core / CSSCI, PaperHub + OpenReview Oral/Spotlight/Poster tags, and optional Unpaywall OA PDF discovery.
- **Three Chinese scholarly databases:** Wanfang Data, NSSD, and Chinese Medical Journals with native Chinese query planning.
- **Zotero & EndNote exports:** Full or selected exports in BibTeX and RIS alongside CSV and JSON.
- **Traceable review workflow:** Scope-first setup, topic-based auto-selection up to 256 papers, explicit reasons for excluded papers, and abstract-verified citations.

Earlier `1.0.0-beta*` installations upgrade in place (`pip install -U "paperseek==1.0.0"`). Upgrading from `0.2.x` requires Python 3.12+ and a one-time data migration — see the [Upgrade guide](https://docs.paperseek.app/self-hosting/upgrade) and full [Changelog](https://docs.paperseek.app/changelog).

## Documentation

| Getting started & daily use | Deployment & integrations |
| --- | --- |
| [Local quick start](https://docs.paperseek.app/get-started/local) | [Models & ranking](https://docs.paperseek.app/guide/models) |
| [Search workflow](https://docs.paperseek.app/guide/search) | [Data sources](https://docs.paperseek.app/guide/sources) |
| [Results, rankings & exports](https://docs.paperseek.app/guide/results) | [Self-hosting & Docker](https://docs.paperseek.app/self-hosting/) |
| [Bibliometrics](https://docs.paperseek.app/guide/bibliometrics) & [Citation maps](https://docs.paperseek.app/guide/citation-map) | [Configuration reference](https://docs.paperseek.app/reference/configuration) |
| [Literature reviews](https://docs.paperseek.app/guide/reviews) | [Troubleshooting](https://docs.paperseek.app/reference/troubleshooting) |

[English documentation](https://docs.paperseek.app/) · [中文文档](https://docs.paperseek.app/zh/)

## Architecture and contributing

PaperSeek is structured as a modular monolith with a persistent task executor:

```text
Web UI / CLI / HTTP API / MCP
              │
        paperseek_app ────→ paperseek_core
              │             Query planning, retrieval, ranking, source & model clients
              ▼
    paperseek_community     SQLite, local artifacts, FastAPI server, and CLI
```

- **`paperseek_core`:** Pure research workflows and source/model clients (independent of web frameworks, auth, or databases).
- **`paperseek_app`:** Task submission, worker leases, cancellation, checkpoints, and storage ports.
- **`paperseek_community`:** Local SQLite persistence, artifact storage, FastAPI routes, CLI, and bundled Vue assets — all packaged into a single `paperseek` wheel.

Bug reports, documentation improvements, source adapter fixes, and focused feature PRs are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for local dev setup and test commands, [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community guidelines, and [SECURITY.md](SECURITY.md) for private vulnerability disclosures.

## Acknowledgements and license

PaperSeek is built with Python, FastAPI, httpx, Vue 3, and Vite, with documentation powered by VitePress and UI styling inspired by [shadcn/ui](https://ui.shadcn.com/).

Special thanks to the open-source projects and data maintainers that PaperSeek builds upon:

- [paper-search-pro](https://github.com/O0000-code/paper-search-pro) (Apache-2.0) — journal-ranking matching and OpenReview acceptance rules are adapted and rewritten from its design.
- [PaperHub](https://github.com/Yupu-Wang/paper-hub) — curated index of top computer-science conference papers with Oral / Spotlight / Poster presentation labels, integrated with the author's permission.
- [ShowJCR](https://github.com/hitfyd/ShowJCR) — CAS, JCR, and CCF venue ranking tables, downloaded on demand at runtime.
- [paper-search-cli](https://github.com/dr-dumpling/paper-search-cli) — inspiration for CLI ergonomics and literature-search workflow design.
- [openclaw-paper-search](https://github.com/Lloyd-Jahn/openclaw-paper-search) — inspiration for paper-search tool organization.
- [wosstarter_python_client](https://github.com/clarivate/wosstarter_python_client) — reference for calling the Web of Science Starter API.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for bundled dependencies and attributions.

Code is licensed under [Apache-2.0](LICENSE). Scholarly metadata and external APIs remain subject to each provider's terms of use.
