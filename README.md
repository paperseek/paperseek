<div align="center">
  <h1>
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/public/paperseek-lockup-dark.svg">
      <img src="docs/public/paperseek-lockup.svg" width="320" alt="PaperSeek">
    </picture>
  </h1>
  <p><strong>Follow the question. Find the evidence.</strong></p>
  <p>Open-source literature search, reference verification, bibliometric analysis, and abstract-based reviews.</p>
  <p>
    <a href="https://github.com/paperseek/paperseek/blob/main/LICENSE"><img alt="License: Apache 2.0" src="https://img.shields.io/badge/license-Apache%202.0-171717?style=flat-square"></a>
    <img alt="Version 1.1.4" src="https://img.shields.io/badge/version-1.1.4-171717?style=flat-square">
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

PaperSeek is an open-source workspace for academic literature discovery. Enter a natural-language research question, select a scholarly database, and PaperSeek plans and refines search queries, retrieves candidate papers (with optional citation expansion on OpenAlex), and scores each paper against your question with a written explanation. From the same workspace you can filter by journal rankings or conference acceptance, verify reference lists against bibliographic registries, export references to Zotero or EndNote, run bibliometric analysis over the retrieved candidate set, and draft an abstract-based literature review with traceable citations.

Deploy the Community edition locally or on your own server with your preferred LLM API or local Ollama instance, or use [PaperSeek online](https://paperseek.app/) in the browser. In addition to the Web UI, PaperSeek provides a CLI, an HTTP API, an MCP server, and an Agent Skill.

## Contents

- [Key features](#key-features)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [Data sources](#data-sources)
- [Models and ranking](#models-and-ranking)
- [Reference Verification](#reference-verification)
- [Bibliometrics and reviews](#bibliometrics-and-reviews)
- [CLI, MCP, HTTP API, and Agent Skill](#cli-mcp-http-api-and-agent-skill)
- [Community vs. online](#community-vs-online)
- [What's new in 1.1.x](#whats-new-in-11x)
- [Documentation](#documentation)
- [Architecture and contributing](#architecture-and-contributing)
- [Acknowledgements and license](#acknowledgements-and-license)

## Key features

- **Natural-language query planning & reference attachments:** Describe the subject, method, population, or research gap in English or Chinese — and optionally attach a seed paper, proposal, outline, or bibliography (`PDF`, `DOCX`, `XLSX`, `Markdown`, `TeX`, `BibTeX`, `RIS`, `CSV/TSV`) parsed locally via `LiteParse` to ground Stage 1 intent recognition. PaperSeek generates source-specific queries and refines them across multiple rounds using retrieval feedback.
- **Observable execution:** Inspect every query iteration, hit count, citation-expansion step, and scoring batch in real time or later from saved local history.
- **Twelve scholarly databases:** Search OpenAlex, arXiv, Crossref, DataCite, Semantic Scholar, PubMed, Google Scholar (via Serper), top computer-science conferences (PaperHub + OpenReview), Web of Science Starter, Wanfang Data, NSSD, and Chinese Medical Journals.
- **Broad model compatibility:** Built-in presets support OpenAI, Anthropic (Claude), Google Gemini, DeepSeek, OpenRouter, Alibaba Cloud Model Studio (Qwen), SiliconFlow, Moonshot AI (Kimi), Z.ai / Zhipu AI (GLM), Volcengine Ark / BytePlus (Doubao), NVIDIA NIM, ModelScope, local Ollama, and custom OpenAI-compatible endpoints — with **China / International** dual-site switching and separate task defaults for search, verification, and reviews.
- **Multi-registry reference verification:** Audit pasted citations, BibTeX, RIS, or spreadsheets (up to 500 entries per batch in Community) against Crossref, DataCite, arXiv, PubMed, OpenAlex, Semantic Scholar, NSSD, and Wanfang, with optional AI assistance, web verification, status filters, and dual-mode BibTeX / CSV / JSON exports.
- **Venue rankings, conference acceptance, and open-access links:** Results annotate CAS tiers, JCR quartiles and Impact Factor, CCF classes, PKU Core / CSSCI Chinese core journals, and Oral / Spotlight / Poster conference status, with optional Unpaywall open-access PDF lookup.
- **Reference-manager exports:** Filter and export full or selected results as BibTeX, RIS, CSV, or JSON for Zotero, EndNote, JabRef, or downstream analysis pipelines.

## Quick start

### Option 1: Install via pip (recommended for local use)

Requires **Python 3.12 or newer**. The published wheel includes the prebuilt Web UI and does not require Node.js.

```sh
python -m pip install "paperseek==1.1.4"
paperseek serve
```

1. Open [http://127.0.0.1:8765](http://127.0.0.1:8765) in your browser (no PaperSeek account is required).
2. Open **Settings → Model service → Add connection** in the bottom-left sidebar, select an LLM provider (or local **Ollama**), enter your API key, and click **Save**.
3. Return to **Search**, choose a data source (such as **OpenAlex** or **arXiv**, which work without a data-source key), and submit a research question.

### Option 2: Deploy with Docker Compose

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.1.4 docker compose up -d
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.1.4"
docker compose up -d
```

By default, Compose binds to `127.0.0.1:8765` and stores persistent data in the `paperseek-data` volume. Edit `.env` before starting if you want to supply default model or source keys, change the host port (`PAPERSEEK_PORT`), or expose the service over a LAN or reverse proxy (`PAPERSEEK_HOST` and `PAPERSEEK_ALLOWED_HOSTS`; see [Network access](https://docs.paperseek.app/self-hosting/#network-access)).

### Option 3: ModelScope Studio

Try the hosted [PaperSeek Studio on ModelScope](https://modelscope.cn/studios/HongMingfeng/PaperSeek), or fork it as a Docker Studio:

<a href="https://modelscope.cn/studios/fork?target=HongMingfeng/PaperSeek"><img src="docs/public/deploy-modelscope.svg" alt="Deploy to ModelScope" height="32"></a>

> **Note:** Community is designed for single-user environments without login authentication. Set forked Studios to **Private** so visitors cannot access your saved API keys or search history.

### Option 4: Install from source

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

The Python package resides in `backend/`. For frontend development under `web/`, see [CONTRIBUTING.md](CONTRIBUTING.md).

### Data storage and configuration

- **Local data directory:** By default, the SQLite database (`~/.paperseek/paperseek.db`), artifacts (`artifacts/`), journal-ranking caches, and local credential encryption key (`credentials.master.key`) are stored under `~/.paperseek/`. Back up the complete `~/.paperseek/` directory together.
- **Web UI vs. environment variables:** Connections saved in the Web UI are encrypted on disk inside `~/.paperseek/`. When invoking `paperseek search` from the CLI or running `paperseek-mcp`, configure `PAPERSEEK_*` environment variables in your shell or MCP client settings (Docker Compose loads `.env` automatically; direct CLI invocations read the active process environment). See [.env.example](.env.example) and the [Configuration reference](https://docs.paperseek.app/reference/configuration).

## How it works

[![Watch the PaperSeek tour: from a research question to a cited review](docs/public/images/promo-video-poster.jpg)](https://docs.paperseek.app/videos/paperseek-promo.mp4)

*A 70-second product walkthrough from question to review. Click the image to play.*

Each search executes against **one selected data source** across four stages:

| Stage | Operation | Exposed details |
| --- | --- | --- |
| 1. Intent & queries | Parses the research question (plus any attached reference excerpt) and generates source-specific queries | Parsed research scope, reference filename, and initial query plan |
| 2. Query iterations | Executes trial queries and refines broad or zero-hit queries | Query history and hit counts reported by the source |
| 3. Recall & ranking | Deduplicates retrieved pages, optionally expands citations, runs pre-ranking, and scores relevance with the LLM | Candidate counts, scoring batches, and per-paper explanations |
| 4. Results | Matches journal rankings and open-access links, and saves the run | Filterable paper cards, exports, bibliometrics, and review selection |

> **Note:** A database may report thousands of total matches for a query while PaperSeek retrieves a bounded pool of deduplicated candidates within your selected budget (`Auto`, `Fast`, `Balanced`, `Deep`, or `Exhaustive`), then forwards the top pre-ranked subset to the LLM for relevance scoring.

## Data sources

| Source | Primary coverage | Key requirement (Community) |
| --- | --- | --- |
| OpenAlex | Cross-disciplinary discovery and forward/backward citation expansion | Recommended (free key avoids shared anonymous rate limits) |
| arXiv | Preprints in computer science, physics, mathematics, statistics, q-bio, and economics | None |
| Crossref | Publisher bibliographic metadata and DOI verification | None |
| DataCite | Datasets, software and other research outputs with DOIs | None |
| Semantic Scholar | Cross-disciplinary papers and citation graph metadata | Optional (recommended for sustained use) |
| PubMed | Biomedicine and life sciences | Optional NCBI API key |
| Google Scholar (via Serper) | Google Scholar results via the Serper API | Serper API key required |
| PaperHub (+ OpenReview) | Top CS conferences (ICLR, ICML, NeurIPS, AAAI, etc.) with Oral / Spotlight / Poster tags | None |
| Web of Science Starter | Clarivate WoS collection search | Clarivate API key required |
| Wanfang Data (万方数据) | Chinese journal articles, theses, and conference papers | Wanfang AppKey required |
| NSSD (国家哲社科期刊库) | Chinese humanities and social sciences journals | None |
| Chinese Medical Journals (中华医学期刊库) | Chinese Medical Association journals (titles and abstracts) | None |

- **Chinese database query planning:** Searches on Wanfang Data, NSSD, and Chinese Medical Journals automatically plan and query using Chinese academic terminology regardless of input language.
- **Key rotation & network proxy:** OpenAlex and Serper support comma- or whitespace-separated key pools. If your network requires a proxy to reach external providers or databases, configure an HTTP(S) proxy under **Settings → General → Network proxy**.
- Configuration details and credential links: [Data sources guide](https://docs.paperseek.app/guide/sources).

## Models and ranking

The main **LLM connection** handles query planning, relevance scoring, optional verification assistance, and review drafting (defaults can be assigned independently per task under **Settings → Model service**). Select the API protocol matching your provider endpoint:

| Protocol | Configuration value | Compatible providers |
| --- | --- | --- |
| OpenAI-compatible Chat Completions | `openai_chat` | DeepSeek, OpenRouter, Google Gemini (OpenAI endpoint), Alibaba Model Studio, SiliconFlow, Moonshot AI (Kimi), Z.ai / Zhipu, Volcengine Ark / BytePlus, NVIDIA NIM, local Ollama / vLLM |
| OpenAI Responses | `openai_responses` | OpenAI official `/v1/responses` endpoint |
| Anthropic Messages | `anthropic_messages` | Anthropic Claude official API and compatible endpoints |

Before main LLM scoring, **candidate pre-ranking** filters large retrieved pools down to the scoring budget:

- **Local fusion (default):** Combines lexical matching, local semantic hashing, and multi-lane retrieval ranks without requiring external services.
- **Embedding + Rerank:** Calls an external Embedding API (and optional Reranker API) for dense vector similarity ranking.
- **Decision (e.g., Jev):** Uses a decision model such as TypeSafe Jev (`jev-1.16.0`) or SiliconFlow `SemIf` to evaluate up to twice the final candidate budget prior to LLM scoring.

Full setup instructions: [Models & ranking guide](https://docs.paperseek.app/guide/models).

## Reference Verification

Open **Reference Verification** at `/verification`. Paste one APA, MLA, Chicago, GB/T 7714, Vancouver, or AMA citation per line, paste BibTeX, or click / drag and drop to import a TXT, BibTeX, RIS, CSV, TSV, or Excel (`.xlsx`) file (up to 500 entries and 5 MiB per batch in Community, or 100 entries on `paperseek.app`). Spreadsheets may contain one combined citation column or separate columns such as `title`, `authors`, `year`, and `doi`. Choose a worksheet or column, preview the parsed fields, and adjust any entry before starting.

PaperSeek checks DOIs through Crossref, DataCite, and `doi.org`, arXiv IDs through arXiv, and PMIDs through PubMed, alongside language-aware title lookups across OpenAlex, Semantic Scholar, NSSD, and Wanfang Data (when a key is configured). Same-DOI records are merged across registries, issue years are distinguished from Online First dates, and conflicting identifiers remain visible even when a title search recovers the work.

Batches execute persistently on the server and save each result to verification history as it finishes — leaving the page never interrupts an active check. You can opt into **AI assistance** (parsing unconventional strings and reconciling author/venue variants) and **web verification** (via OpenAI, DeepSeek, Tavily, Brave, Exa, Z.ai / Zhipu, Serper, or SearXNG) per batch, filter outcomes via the three-color status pills, edit pending rows while paused, and export **BibTeX (verified only)**, **BibTeX (all entries)**, **CSV**, or **JSON**. See [Reference Verification](https://docs.paperseek.app/guide/verification).

## Bibliometrics and reviews

- **Bibliometrics:** Analyze the complete retrieved and deduplicated candidate set from any completed search — publication trends by year, venue rankings (CAS / JCR / CCF), top authors, institutions, countries, keyword co-occurrence networks, and bibliographic coupling networks — without additional LLM calls. See [Bibliometrics](https://docs.paperseek.app/guide/bibliometrics).
- **Reviews (Experimental):** Select 2–256 papers with abstracts (or auto-select papers by topic), review and edit a structured outline, and generate a cited draft section by section. Citations trace back to verbatim abstract quotes, omitted papers record explicit reasons, and drafts export to **Markdown, Word (`.docx`), and BibTeX**. Because drafts are synthesized from abstracts and metadata, verify claims against original full-text papers before formal citation. See [Literature reviews](https://docs.paperseek.app/guide/reviews).

## CLI, MCP, HTTP API, and Agent Skill

### Command line

Configure `PAPERSEEK_LLM_*` (and optional source) environment variables in your shell, then run diagnostics or searches:

```sh
paperseek doctor --json
paperseek search "How does open-source funding affect maintenance?" --source openalex --search-budget medium --output json
```

Available subcommands: `serve`, `worker`, `search`, `doctor`, `migrate`, and `version`.

### Model Context Protocol (MCP)

Install the version-matched MCP package in the same Python environment to integrate with Claude Desktop, Cursor, VS Code, Windsurf, or other MCP clients:

```sh
python -m pip install "paperseek-mcp==1.1.4"
paperseek-mcp --transport stdio
```

MCP tools expose source discovery, search submission, status polling, paginated result and citation-graph queries, cancellation, and JSON, CSV, BibTeX, or RIS exports over `stdio` or Streamable HTTP.

### HTTP API

When `paperseek serve` is active, the versioned REST and SSE API is served under `/api/v1`, with the OpenAPI schema at `/openapi.json`.

### Agent Skill

Add [integrations/skills/paperseek](integrations/skills/paperseek) to a skill-capable coding or research agent (such as Claude Code, Codex, Cursor, or Antigravity) to guide isolated installation, `paperseek doctor` checks, source selection, and local CLI searches.

[CLI guide](https://docs.paperseek.app/developers/cli) · [MCP setup](https://docs.paperseek.app/developers/mcp) · [HTTP API](https://docs.paperseek.app/developers/api) · [Agent Skill](https://docs.paperseek.app/developers/skill)

## Community vs. online

Both editions run the same search core and Vue workspace, differing in storage location and model provisioning:

| Dimension | Community edition | PaperSeek online |
| --- | --- | --- |
| Deployment | Local computer or self-managed server | Managed service at [paperseek.app](https://paperseek.app/) |
| Account | Not required | Required for saved history, reference verification, bibliometrics, and reviews (signed-out temporary BYOK search supported) |
| Models | User-configured API keys or local models (Ollama, vLLM, LAN endpoints) | **PaperSeek Service** (20 free daily credits in public beta) or **Your own key** (public endpoints) |
| Storage | Local SQLite database and files (`~/.paperseek/`) | Account-scoped cloud storage |

[Online edition guide →](https://docs.paperseek.app/online/)

## What's new in 1.1.x

- **Search reference attachments (`1.1.4`):** Click or drag and drop a reference document (up to 10 MB) into the search box to ground Stage 1 intent recognition with domain terminology, methods, and complementary query views while keeping your research question authoritative. Digital PDFs, DOCX, XLSX, TXT, Markdown, TeX, BibTeX, RIS, and CSV/TSV parse locally out of the box via `LiteParse` (`PDFium` + `Tesseract` bindings) with zero idle memory overhead, and optional LibreOffice / `tessdata` extends support to `.doc`, `.pptx`, ODF/RTF, and scanned-document OCR. [Read the guide](https://docs.paperseek.app/guide/search#reference-attachment).
- **Reference Verification (`1.1.0`–`1.1.3`):** Server-side persistent batches (up to 500 entries in Community, 100 online) audit pasted citations, BibTeX, RIS, and spreadsheets across scholarly registries — merging same-DOI records, distinguishing issue years from Online First dates, supporting optional AI assistance and web verification, filtering by three-color status pills, and exporting **BibTeX (verified only / all entries)**, CSV, or JSON. [Read the guide](https://docs.paperseek.app/guide/verification).
- **Dual-site model presets & per-task defaults (`1.1.3`):** Switch between **China** and **International** endpoints with isolated API keys for Moonshot AI (Kimi), Alibaba Cloud Model Studio (Qwen), Z.ai / Zhipu AI (GLM), SiliconFlow, and Volcengine Ark / BytePlus, and configure separate default models for Search, Reference Verification, and Reviews across a unified five-tab connection manager.
- **Workspace appearance & interaction guards (`1.1.3`):** Switch between **Light**, **Dark**, and **System** themes, with accidental-close and unsaved-draft protection across modals and configuration drawers.
- **DataCite & cross-script retrieval (`1.1.0`–`1.1.2`):** Search DataCite for datasets, software, reports, and papers with DOIs; cross-script title checks prevent Chinese questions from over-narrowing English paper retrieval while metadata enrichment prioritizes top-scoring candidates.

Back up your data before upgrading from 1.0. If you use MCP, upgrade both packages together. See the [upgrade guide](https://docs.paperseek.app/self-hosting/upgrade) and [changelog](https://docs.paperseek.app/changelog).

## Documentation

| Getting started & user guides | Deployment & integrations |
| --- | --- |
| [Local quick start](https://docs.paperseek.app/get-started/local) | [Models & ranking](https://docs.paperseek.app/guide/models) |
| [Search workflow](https://docs.paperseek.app/guide/search) | [Data sources](https://docs.paperseek.app/guide/sources) |
| [Results & history](https://docs.paperseek.app/guide/results) · [Reference verification](https://docs.paperseek.app/guide/verification) | [Self-hosting & Docker](https://docs.paperseek.app/self-hosting/) |
| [Bibliometrics](https://docs.paperseek.app/guide/bibliometrics) · [Citation maps](https://docs.paperseek.app/guide/citation-map) | [Configuration reference](https://docs.paperseek.app/reference/configuration) |
| [Literature reviews](https://docs.paperseek.app/guide/reviews) | [Troubleshooting](https://docs.paperseek.app/reference/troubleshooting) |

[English documentation](https://docs.paperseek.app/) · [中文文档](https://docs.paperseek.app/zh/)

## Architecture and contributing

PaperSeek uses a modular monolith with a persistent task executor:

```text
Web UI / CLI / HTTP API / MCP
              │
        paperseek_app ────→ paperseek_core
              │             Query planning, retrieval, ranking, source & model clients
              ▼
    paperseek_community     SQLite persistence, local artifacts, FastAPI server, and CLI
```

- **`paperseek_core`:** Research workflows and source/model clients, independent of web frameworks, authentication, or databases.
- **`paperseek_app`:** Task submission, worker leases, cancellation, checkpoints, and storage ports.
- **`paperseek_community`:** Local SQLite repositories, artifact storage, FastAPI routes, CLI, and prebuilt Vue assets packaged in a single `paperseek` wheel.

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and test suites, [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community standards, and [SECURITY.md](SECURITY.md) for private vulnerability reporting.

## Cloud Infrastructure Partner

<a href="https://discover.vultr.com/open-source">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/public/vultr-dark.svg">
    <img src="docs/public/vultr.svg" width="134" alt="Vultr">
  </picture>
</a>

Vultr provides cloud credits for PaperSeek through its [Open Source Credits Program](https://discover.vultr.com/open-source-credits).

## Acknowledgements and license

PaperSeek is built with Python, FastAPI, httpx, Vue 3, and Vite, with documentation powered by VitePress and UI styling inspired by [shadcn/ui](https://ui.shadcn.com/).

PaperSeek also builds upon the following open-source projects and data resources:

- [paper-search-pro](https://github.com/O0000-code/paper-search-pro) (Apache-2.0) — journal-ranking matching and OpenReview acceptance rules are adapted and rewritten from its design.
- [PaperHub](https://github.com/Yupu-Wang/paper-hub) — index of top computer-science conference papers with Oral / Spotlight / Poster presentation labels, integrated with the author's permission.
- [ShowJCR](https://github.com/hitfyd/ShowJCR) — CAS, JCR, and CCF venue ranking tables, downloaded on demand at runtime.
- [paper-search-cli](https://github.com/dr-dumpling/paper-search-cli) — reference for CLI design and literature-search workflows.
- [openclaw-paper-search](https://github.com/Lloyd-Jahn/openclaw-paper-search) — reference for paper-search tool organization.
- [wosstarter_python_client](https://github.com/clarivate/wosstarter_python_client) — reference for calling the Web of Science Starter API.
- [RefChecker](https://github.com/markrussinovich/refchecker) — reference for separating model-assisted extraction from source-backed verification.
- [paper-preflight](https://github.com/Fanglei-Liu/paper-preflight) — reference for identifier lookup, title recovery, and candidate disambiguation.
- [refaudit](https://github.com/uw-share-lab/refaudit) — reference for telling missing records from unavailable services and for handling conflicting identifiers.
- [AnyStyle](https://github.com/inukshuk/anystyle) — reference for separating citation field parsing from normalization.
- [@lobehub/icons-static-svg](https://github.com/lobehub/lobe-icons) (MIT) — monochrome vector provider icons.
- [LiteParse](https://github.com/run-llama/liteparse) (Apache-2.0, bundling PDFium and Tesseract bindings) — local document layout extraction for search reference attachments.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for bundled dependencies and attributions.

Licensed under [Apache-2.0](LICENSE). External scholarly metadata and APIs remain subject to each provider's terms of use.
