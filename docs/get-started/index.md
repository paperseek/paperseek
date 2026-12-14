# Meet PaperSeek

PaperSeek is an open-source workspace for academic literature discovery. Ask a research question in plain language, inspect how queries are planned and refined against scholarly databases, screen ranked papers with written explanations, explore citation links and bibliometrics, and draft literature reviews grounded in abstract quotes.

## Choose how to run PaperSeek

You can open PaperSeek directly in your browser or run the open-source Community edition on your own computer or server.

<StartOptions />

### Online vs. Community at a glance

Both editions share the exact same search engine, ranking pipeline, bibliometrics views, and review editor — the difference is where your data lives and how model APIs are provided:

| | PaperSeek online | Community edition |
| --- | --- | --- |
| Setup | Open [paperseek.app](https://paperseek.app/) in your browser | Install via `pip` or Docker on your computer or server |
| Models | Built-in **PaperSeek Service** (free daily credits in public beta) or **Your own key** | Your own LLM API keys or local models (Ollama, vLLM, LAN endpoints) |
| Data & history | Saved to your signed-in account | Stored locally in SQLite and files (`~/.paperseek/`) |
| Account | Required to save history, analyses, and reviews | None required |
| Automation | Web workspace | Web workspace, CLI, HTTP API, MCP server, and Agent Skill |

Pick **PaperSeek online** if you want to start researching immediately without installing Python or Docker. Pick **Community** if you want local data storage, local or intranet model servers, terminal/MCP automation, or a self-hosted setup without accounts.

## What a typical session looks like

1. **Ask a focused question.** Describe the topic, method, population, or relationship you want to study in English or Chinese — no manual Boolean syntax needed.
2. **Watch the search iterate.** PaperSeek plans database-specific queries, checks hit counts, and refines broad or zero-hit queries automatically.
3. **Screen and filter papers.** Read abstracts, relevance scores, and written explanations; filter by CAS, JCR, CCF, PKU Core / CSSCI journal tiers or conference Oral / Spotlight / Poster tags; and export to BibTeX, RIS, CSV, or JSON.
4. **Zoom out on the corpus.** Enable OpenAlex citation expansion to trace references and citing works, or open **Bibliometrics** to inspect yearly trends, top venues, keyword networks, and bibliographic coupling.
5. **Draft from abstract evidence.** Select 2–256 papers with abstracts, review and edit an outline, and generate a cited review draft where every citation links back to its source abstract sentence.

## Working effectively with PaperSeek

- **Search scope and relevance:** Each search queries one selected database within your chosen budget (`Auto` through `Exhaustive`), and relevance scores reflect how closely a paper's metadata and abstract match your question. For formal systematic reviews, combine multiple databases and screen original records carefully.
- **Abstract-based review drafts:** The experimental review module synthesizes available abstracts and bibliographic metadata rather than full-text PDFs. Always read the original papers before citing claims in published work.

## Where to go next

- [Local quick start](local.md) — install Community and run your first search in five minutes.
- [Online quick start](online.md) — run your first search in the browser on `paperseek.app`.
- [User guides](../guide/index.md) — practical guides to search budgets, venue filters, bibliometrics, reviews, data sources, and model setup.
- [Self-hosting](../self-hosting/index.md) — Docker Compose, network proxies, reverse proxies, backups, and upgrades.
