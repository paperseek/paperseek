# Meet PaperSeek

PaperSeek is an open-source workspace for academic literature research. Enter a research question in natural language, inspect how queries are planned and refined against scholarly databases, review ranked papers with written explanations, verify reference lists across bibliographic registries, analyze corpus bibliometrics and citation links, and draft literature reviews grounded in abstract quotes.

## Choose an edition

You can access PaperSeek in the browser or deploy the open-source Community edition on your own machine or server.

<StartOptions />

### Edition comparison

Both editions share the same search core, reference verification engine, bibliometric views, and review editor. They differ in data storage location and model provisioning:

| Dimension | PaperSeek online | Community edition |
| --- | --- | --- |
| Access | Open [paperseek.app](https://paperseek.app/) in a browser | Install via `pip` or Docker on a local machine or server |
| Models | Built-in **PaperSeek Service** (free daily credits in public beta) or **Your own key** | User-configured LLM API keys or local models (Ollama, vLLM, LAN endpoints) |
| Data & history | Stored under a signed-in account | Stored locally in SQLite and files (`~/.paperseek/`) |
| Account | Required to save searches, verifications, analyses, and reviews | Not required |
| Interfaces | Web workspace | Web workspace, CLI, HTTP API, MCP server, and Agent Skill |

Choose **PaperSeek online** to start without local setup. Choose **Community** for local data storage, self-hosted or intranet model endpoints, CLI/MCP automation, or account-free operation.

## Core research workflow

1. **Formulate a research question.** Describe the topic, method, population, or relationship in English or Chinese without manual Boolean syntax (and optionally attach a seed paper, proposal, or bibliography to ground Stage 1 intent recognition).
2. **Iterate and retrieve.** PaperSeek generates source-specific queries, evaluates hit counts, and refines broad or zero-hit queries automatically.
3. **Screen and export papers.** Read abstracts, relevance scores, and ranking explanations; filter by CAS, JCR, CCF, PKU Core / CSSCI journal tiers or conference Oral / Spotlight / Poster tags; and export to BibTeX, RIS, CSV, or JSON.
4. **Analyze networks and verify citations.** Enable OpenAlex citation expansion to trace references and citing works, open **Bibliometrics** to inspect yearly trends and coupling networks, or open **Reference Verification** to audit pasted bibliographies and uploaded spreadsheets against authoritative registries.
5. **Draft from abstract evidence.** Select 2–256 papers with abstracts, review and edit an outline, and generate a cited review draft where every citation links to its source abstract sentence.

## Scope and usage notes

- **Search coverage and relevance:** Each search queries one selected database within the configured budget (`Auto` through `Exhaustive`), and relevance scores measure alignment between paper metadata/abstracts and the research question. Formal systematic reviews should combine multiple databases and manual record screening.
- **Abstract-based review drafts:** The experimental review module synthesizes available abstracts and bibliographic metadata rather than full-text PDFs. Verify claims against original full-text papers before formal citation.

## Next steps

- [Local quick start](local.md) — install Community and complete a first search locally.
- [Online quick start](online.md) — run a first search in the browser on `paperseek.app`.
- [User guides](../guide/index.md) — documentation for search budgets, venue filters, bibliometrics, reviews, data sources, and model configuration.
- [Self-hosting](../self-hosting/index.md) — Docker Compose, network proxies, reverse proxies, backups, and upgrades.
