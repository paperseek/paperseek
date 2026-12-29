---
outline: 2
---

# Changelog

Features, improvements, and upgrade notes, from the first demo to PaperSeek 1.2.0-rc2.

## 1.2.0-rc2 {#v1-2-0-rc2}

- General, model and data source settings share a centered column up to 1024 pixels wide.
- Verification reuses academic connections within each batch. Crossref title and DOI requests have separate rates. NSSD and DataCite limit concurrent requests and back off during outages.
- Open Library requests identify the app when a contact email is configured.

## 1.2.0-rc1 {#v1-2-0-rc1}

- Paste multiple keys into a model, search or data source connection. PaperSeek deduplicates them and rotates the starting key across requests.
- Attach a reference document in [Search](guide/search.md#reference-attachment) (up to 10 MB via button or drag and drop) to ground Stage 1 intent recognition with domain terminology, methods and complementary query views while keeping your research question authoritative. Preview or remove the extracted excerpt before starting the search.
- Parse digital PDFs, DOCX, XLSX, TXT, Markdown, TeX, BibTeX, RIS and CSV/TSV locally out of the box via `LiteParse` (`PDFium` + `Tesseract` bindings) and pure-Python OOXML fallbacks in isolated worker processes with zero idle memory overhead.
- Support optional [LibreOffice and Tesseract language data](self-hosting/index.md#attachment-tools) (`PAPERSEEK_LIBREOFFICE_PATH`, `PAPERSEEK_TESSDATA_PATH`) in Community deployments for `.doc`, `.pptx`, ODF/RTF conversion and scanned-document OCR (pre-installed on PaperSeek online).
- Verify up to 500 references per Community batch (100 online). Jobs continue on the server after you leave the page. Drag and drop files to import, click the three-color status pills (**Verified**, **Needs review**, **No match**) to filter rows, expand all review items in one click, edit pending rows while paused, and export **BibTeX (verified only)** or **BibTeX (all entries)** alongside CSV and JSON.
- Check book editions against Google Books, WorldCat and Open Library records by publisher, year, edition and ISBN. BibTeX exports retain book fields.
- Combine evidence for the same DOI, prefer the assigned issue year over Online First dates when volume/issue/pages are cited, and leave an unknown end page unconfirmed when the starting page matches. Resolve DOIs from citations and unambiguous matches during basic verification.
- Choose AI assistance and web verification per batch. Web retries reuse the original service and scope, and switching services requires confirmation. On PaperSeek online, literature reviews now cost **3 credits** (down from 5), and reference verification uses **1 / 2 / 3** tiered credits per batch.
- Configure search, verification, and review models separately above a unified five-tab connection manager (`LLM`, `Embedding`, `Rerank`, `Decision`, `Search`), with **China / International** dual-site switching and isolated keys for Moonshot AI (Kimi), Alibaba Cloud Model Studio (Qwen), Z.ai / Zhipu AI (GLM), SiliconFlow, and Volcengine Ark / BytePlus, monochrome vector provider icons, compatible OpenAI / DeepSeek search reuse, and full backward compatibility for previously saved `CSTCloud` and `Volcengine` Embedding connections.
- Add **Light**, **Dark**, and **System** workspace appearance themes, protect modals and configuration drawers against accidental dismissal during text selection or unsaved edits, and point **Docs & help** directly to `/get-started/`.
- Flag conflicting given names and conference editions, retain web evidence on retry, and save results for every duplicate reference.

## 1.1.2 {#v1-1-2}

- Search compares title keywords in the same script. When too few terms are comparable, it skips the title check so a Chinese question can retrieve English papers without repeated narrowing.
- Search no longer narrows because of title mismatches below the minimum result count. Queries above the retrieval pool limit still narrow.

## 1.1.1 {#v1-1-1}

- [Reference Verification](guide/verification.md) saves each result to your workspace as it finishes. Reopen a batch to continue checking or export results without repeating completed checks.
- Use **New verification** in the sidebar to start a separate batch. Search, rename, export or delete saved batches from verification history.

## 1.1.0 {#v1-1-0}

- [Reference Verification](guide/verification.md) accepts APA, MLA, Chicago, GB/T 7714, Vancouver and AMA citations, plus BibTeX, RIS, TXT, Excel, CSV and TSV files. Export results as CSV or JSON.
- Check identifiers and citation details against Crossref, DataCite, arXiv, PubMed and other indexes. Author comparisons recognize “et al.” and mark explicitly truncated records as unconfirmed. With model assistance on, the default model can also judge whether differently written authors or venues are the same; those fields are marked **Matched by AI**. The [verification API](developers/api.md#verification) supports automated checks.
- Search [DataCite](guide/sources.md) for datasets, software, reports and papers. Each required concept can match any synonym in its group.
- Long OpenAlex semantic queries now stay within the search limit. Metadata enrichment prioritizes high-scoring papers while ranking explanations are generated. Search progress shows enrichment and cancellation.
- Updated bilingual navigation and checks for broken links, anchors and assets. Wheel builds remove obsolete Python modules and web assets.
- Back up your data before [upgrading from 1.0](self-hosting/upgrade.md). Upgrade Community and MCP together if you use both.

## 1.0.0 {#v1-0-0}

- Configure a contact email in Settings or `PAPERSEEK_UNPAYWALL_EMAIL` to look up open-access copies of papers with a DOI. Result cards open HTTP and HTTPS links.
- When a review model returns malformed JSON, the formatting and retry prompts include the text around the error.
- Self-hosted Ollama models can serve searches, paper suggestions and reviews over a service host name with an optional API key. The connection test now gives Ollama the same 180-second read timeout as a search.
- Changing a model provider or base URL clears the old key. Before upgrading, remove credentials, query parameters and fragments from model base URLs, including `PAPERSEEK_LLM_BASE_URL`.
- For a reverse proxy or a local network host name, set `PAPERSEEK_ALLOWED_HOSTS` before upgrading. Serve the workspace and API at the same origin. See [network access](self-hosting/index.md#network-access).
- Redirected CLI JSON preserves Unicode text across Windows code pages. The MCP server uses the SDK's 30-minute idle session timeout.
- Windows can save results on volumes that do not allow hard links. If a 0.2 migration stops while moving result directories, it removes the directories created by that attempt before a retry.
- To upgrade from beta6, back up your data directory, then install `paperseek==1.0.0` and, if used, `paperseek-mcp==1.0.0`. For Docker, pin `PAPERSEEK_VERSION=1.0.0`. See the [upgrade guide](self-hosting/upgrade.md).

## 1.0.0-beta6 {#v1-0-0-beta6}

Searches no longer wait for one another, a local Ollama model can write reviews without a key, and a round of fixes covers data sources, queries, the worker, and the MCP server. It upgrades earlier 1.0 betas in place.

### Searches and reviews

- Start a new search while another is queued or running. All searches and reviews share the limit set by `PAPERSEEK_MAX_CONCURRENT_RUNS`.
- A local Ollama model writes reviews with no API key.
- The worker keeps running after a task fails or the database is briefly unavailable.
- A search cancelled just as it finishes ends as cancelled instead of staying in a cancelling state.
- Keys entered for a single search are deleted as soon as it ends.

### Data sources

- PubMed's recent-papers path sorts by publication date; it no longer raises a warning on every search.
- Crossref records keep volume, issue, and pages, and titles with doubly escaped characters such as `&amp;amp;` are decoded.
- Web of Science records keep their page range. Testing the source in settings no longer reports HTTP 400 for a valid key.
- A missing Web of Science or Google Scholar key is reported as a key problem.
- Source keys set in the environment are used as the defaults in settings.
- Importing a Chinese core journal workbook reads its first sheet, wherever that sheet was created.

### Queries

- Only uppercase `AND`, `OR`, and `NOT` are Boolean operators, so a query containing a lowercase "and" is accepted.
- A search skips query variants that are nearly identical to one it has already run.

### Reviews

- Evidence checking matches quotes that contain LaTeX commands, and locates quotes faster in long papers.
- The review list loads faster with many reviews.

### MCP

- The MCP server uses the saved network proxy and the configured concurrency, the same as the command line and the web interface.
- The error for a missing setup names an existing `doctor` option, and access tokens with non-ASCII characters are compared correctly.

### Interface

- Fixed repeated queue polling, error codes shown in place of messages, and an outline that kept an old version number after it was regenerated.

### Upgrade notes

- From an earlier 1.0 beta, install 1.0.0b6 with pip or set `PAPERSEEK_VERSION=1.0.0-beta6` for Docker. The database updates itself on the first start; back it up first, and do not open it with an older version afterwards. See [upgrading from an earlier 1.0 beta](self-hosting/upgrade.md#from-an-earlier-1-0-beta).

## 1.0.0-beta5 {#v1-0-0-beta5}

Results show where each paper was published and accepted, export straight into reference managers, and three Chinese databases join the sources. It upgrades earlier 1.0 betas in place, without a migration.

### Venue rankings and acceptance

- Results carry CAS tiers and Top, JCR quartiles and Impact Factor, and CCF classes from [ShowJCR](https://github.com/hitfyd/ShowJCR). The tables download to your computer on the first search; **Settings → Data sources → Journal rankings** shows their editions, updates them, or imports a local copy.
- Conference acceptance shows venue, year, and Oral, Spotlight, or Poster, from PaperHub and OpenReview. Only main-track, NeurIPS Datasets & Benchmarks, and TMLR acceptances count.
- The results page filters by CAS tier or Top, JCR quartile, CCF class, and acceptance, and sorts by Impact Factor. Details also show OpenAlex 2-year mean citedness and h-index alongside JCR Impact Factor.
- Chinese journals are labelled PKU Core (北大核心), CSSCI source journal, CSSCI source collection, or CSSCI Extended, with each list's edition, from a list PaperSeek keeps. They are matched by Chinese title or former title, and each list is its own results filter.
- The review paper picker shows the same labels and filters by them. Bibliometrics adds a **Venue rankings** view: tier, quartile, and class distributions and a table of ranked journals and conferences.

### Exports

- Complete and selected results export as BibTeX and RIS for Zotero, EndNote, and JabRef, with entry types for journal articles, conference papers, and preprints, and the conference acceptance in the note field. MCP `export_results` offers the same formats.
- Records from OpenAlex, Crossref, PubMed, and Semantic Scholar keep ISSN, volume, issue, and pages when the source provides them.

### Data sources

- **Wanfang Data** (your AppKey), the **National Social Sciences Database**, and **Chinese Medical Journals** join the sources. Their searches are planned and queried in Chinese, each in its own query form.
- The top-conference source also searches OpenReview and adds the accepted papers PaperHub lacks.

### Settings

- The network proxy moved to **Settings → General**. **Remove proxies** now removes them at once. OpenReview and the ShowJCR download use the data-source proxy scope.

### Fixes

- A model reply missing its final brackets is closed and accepted instead of failing; a reply cut off inside a later paragraph is repaired rather than shortened.
- A review section written with extra paragraphs keeps them, merged within the length limits and marked for review.
- Review paper selection survives switching modules, and the temporary draft is released once the review is saved.
- The MCP Docker image is built against its own release package.

### Upgrade notes

- From an earlier 1.0 beta, install 1.0.0b5 with pip or set `PAPERSEEK_VERSION=1.0.0-beta5` for Docker; your data needs no migration. See [upgrading from an earlier 1.0 beta](self-hosting/upgrade.md#from-an-earlier-1-0-beta).
- Venue labels are added when a search finishes, so earlier results have none; run a search again to label it. Recreate a bibliometric analysis to get its Venue rankings view.
- The ranking tables download from GitHub. If GitHub is unreachable, set a proxy in **Settings → General** or import the files.

See [Results and history](guide/results.md) and [Data sources](guide/sources.md) for details.

## 1.0.0-beta4 {#v1-0-0-beta4}

Reviews start from your scope, can pick papers by topic, and say which papers they leave out and why. Ranking runs in parallel with separate progress for scores and reasons. It upgrades earlier 1.0 betas in place, without a migration.

### Reviews

- Setup now comes before paper selection. Choose chapter count, paragraphs per chapter, and paragraph length in the output language's unit; each length suggests how many papers to select.
- **Auto-select by topic** considers the first 256 papers with usable abstracts in search-rank order, picks papers that cover distinct themes, and gives a reason for each. It creates nothing and does not count as a writing task.
- A review can use up to 256 papers, selected manually from the whole search.
- Each generated paragraph plan uses at most 10 papers. Papers the outline leaves out are listed with a reason; add one to a chapter to bring it back.
- While writing, a planned paper may be skipped only with a reason. The evidence check reviews each reason, marks doubtful ones, and marks a reason it could not check for manual review.
- Citations a paragraph cannot place beside a specific claim are listed under it, also in Markdown and Word exports. Internal evidence IDs no longer appear in the text.
- One failed section no longer stops the other sections; a retry writes only what is missing or needs revision.
- Evidence quotations keep the abstract's wording and language and are shortened only when a shorter supporting passage can be found reliably.

### Search ranking

- Scoring and the "Why it ranks" explanations run in parallel batches, with separate progress for each part.
- With your own key, the provider may receive several requests at once; its rate limits still apply.

### Upgrade notes

- From an earlier 1.0 beta, install 1.0.0b4 with pip or set `PAPERSEEK_VERSION=1.0.0-beta4` for Docker; your data needs no migration. See [upgrading from an earlier 1.0 beta](self-hosting/upgrade.md#from-an-earlier-1-0-beta).
- Reviews that have no written sections yet extract evidence again the next time you generate the outline. Reviews with written sections keep their evidence.

See [Literature reviews](guide/reviews.md) for the workflow and limits.

## 1.0.0-beta3 {#v1-0-0-beta3}

Searches that find nothing get a careful second try, data sources are paced across every running task, and you can route traffic through your own proxy. It upgrades earlier 1.0 betas in place, without a migration.

### Search

- When a search finds no papers, PaperSeek tries up to two more queries. Each one builds on the earlier queries and their counts and is checked against your question first, so required concepts, relationships and constraints stay in place. If nothing turns up, the search ends with a notice that says why.
- If the data source cannot be reached for one of these extra queries, the search ends with no papers and a notice instead of failing.
- When the model proposes a query that already ran, it is shown the earlier result and asked once more before refinement stops.
- The intent check accepts model replies that wrap their answer in extra text.

### Data sources

- PubMed rate-limit messages are recognized as rate limits instead of network errors, and PaperSeek waits before trying again.
- All running tasks share each source's pacing and cooldowns, including retries. arXiv receives one request every three seconds however many searches are running.
- Ordinary failures are retried after about a second; only rate limits wait longer.
- Web of Science is selectable again.

### Network proxy

- **Settings › Data sources › Network proxy** routes requests through your own HTTP(S) proxy. Choose any of: model requests, sources that limit by network address (arXiv, Crossref, PaperHub, and PubMed or OpenAlex without a key), and other sources. Everything else follows your system proxy settings, and local model endpoints always connect directly.
- Several proxies are used in turn. Addresses are stored encrypted on your machine, shown only by host and port, and removed by **Clear saved keys**.
- Server deployments can set `PAPERSEEK_PROXY_URLS` and `PAPERSEEK_PROXY_SCOPE` instead. See [Network proxy](reference/configuration.md#network-proxy).

### Running tasks

- Up to four searches and reviews run at the same time; the rest wait in the queue. `PAPERSEEK_MAX_CONCURRENT_RUNS` changes the limit, and `0` removes it. See [Concurrent tasks](reference/configuration.md#concurrent-tasks).

### Upgrade notes

- From an earlier 1.0 beta, install 1.0.0b3 with pip or set `PAPERSEEK_VERSION=1.0.0-beta3` for Docker; your data needs no migration. See [upgrading from an earlier 1.0 beta](self-hosting/upgrade.md#from-an-earlier-1-0-beta).
- The new settings are optional. Without them, PaperSeek behaves as before, except that up to four tasks now run at once.

## 1.0.0-beta2 {#v1-0-0-beta2}

A maintenance release. Reviews and search rankings now carry on when a model gets part of its answer wrong, running searches stay in your history, and Docker Compose is private to your machine by default. It upgrades 1.0.0-beta1 in place, without a migration.

### Reviews

- A review no longer fails because a few papers come back without usable evidence. Those papers are left out of the outline and marked in the paper list; the rest of the review goes ahead, and preparing the outline again retries only them.
- A paper keeps every quote that matches its abstract, even when the model gets another quote wrong. Quotes stitched together with an ellipsis (…) are checked as separate passages instead of being rejected.
- The outline no longer stops on a paper without checked evidence. That paper is dropped from the plan, and a paragraph left without sources is given new ones from the checked evidence.

### Search ranking

- When the model scores only some of the candidates, the scores it gave are kept and only the missing papers are asked for again. Papers that still have no score are listed after the scored ones in their original order, and the search reports a warning.
- "Why it ranks" explanations are requested in smaller groups, so long explanations, Chinese ones especially, are no longer cut off. Papers a reply skipped are asked for once more.

### History

- Queued and running searches now appear in the search history, also after you reload the page, and cannot be deleted while they run.

### Self-hosting

- The supplied Docker Compose file publishes PaperSeek on this machine only (127.0.0.1:8765). To open it from other devices, set `PAPERSEEK_HOST=0.0.0.0` in `.env` and protect access; `PAPERSEEK_PORT` still changes the port.
- The MCP Docker image builds again from a clean checkout.
- Third-party notice tables display correctly in every distribution.

### Documentation site

- On the home page, a resting finger or the end of a trackpad swipe no longer jumps to another section.

### Upgrade notes

- From 1.0.0-beta1, install 1.0.0b2 with pip or set `PAPERSEEK_VERSION` to `1.0.0-beta2` for Docker; your data needs no migration. See [upgrading from an earlier 1.0 beta](self-hosting/upgrade.md#from-an-earlier-1-0-beta).
- If you reach a Docker deployment from another device, take the new `compose.yaml` and set `PAPERSEEK_HOST` as described above.

## 1.0.0-beta1 {#v1-0-0-beta}

PaperSeek 1.0.0-beta1 is a **complete architectural refactor with breaking changes**. It rebuilds the execution model, frontend, storage boundaries, and distribution around a shared research application, with an explicit migration path for existing user data.

### Three modules and independent histories

- A redesigned workspace: Search, Bibliometrics, and Reviews in a collapsible sidebar with each module's history, and the account at the bottom.
- Settings pages for model APIs, data sources, general preferences, and the user's data: clear saved keys or all history, each after typing a confirmation phrase. Running tasks are stopped before history is cleared.
- Preliminary bibliometrics over the actually retrieved deduplicated candidate corpus; native-field coverage, keyword co-occurrence, bounded bibliographic coupling, cached networks, and independent exports. LLM scoring remains a subset.
- Review citation evidence alongside papers, outline, and draft; new reviews preserve available source graph snapshots.
- Rename history records; the original question and settings stay unchanged.

Install it from pip as `1.0.0b1`; the Docker image tag is `1.0.0-beta1`.

### PaperSeek online

- Sign in for PaperSeek Service: built-in models, no keys, and free daily credits during the public beta (20 a day). A search or an analysis uses 1 credit and a review 5, deducted when the task starts; a failed or cancelled task returns them.
- Your own key: save model connections and data-source keys to your account in Settings; tasks then use your API and no credits. Every data source that takes a key (OpenAlex, PubMed, Semantic Scholar, Google Scholar, Web of Science) requires one in this mode; arXiv, Crossref, and PaperHub work without.
- Without signing in, run one temporary search with your own key typed into the form. It is held in memory only and never saved.

### Architecture rebuilt around clear responsibilities

- Separate `paperseek_core` for retrieval, query iteration, citation expansion, ranking, and source/model protocols; `paperseek_app` for run submission, execution, persistence, and queries; and deployment adapters for Community and the online edition.
- Use one application layer across Web, CLI, HTTP API, and MCP. The search core is independent of FastAPI, authentication, SQLite, and Supabase.
- The online edition and Community share one search implementation and the same research pages.
- Rebuild the frontend with Vue 3, TypeScript, and Vite. Shared research pages use the versioned `/api/v1` contract; generated API types keep frontend and backend interfaces aligned.
- Use explicit asynchronous workflows and httpx clients, with Pydantic models at the boundaries. Retire obsolete runtime entry points.

### Persistent tasks, cancellation, and recovery

- Make saved searches database-backed runs with worker leases, ordered events, checkpoints, and result artifacts. Community can resume compatible interrupted work from committed checkpoints.
- Restore saved pages from a run snapshot and replayed events, then follow updates through SSE. Reconnecting the browser does not submit a new search.
- Coordinate cancellation and lease ownership so an obsolete worker or a late provider response cannot commit results after cancellation.
- Separate source/model failures from persistence failures: optional retrieval or ranking stages can report warnings and fall back, while storage failures fail the run cleanly.
- Introduce versioned SQLite migrations through Alembic and explicit migration commands. Community uses SQLite and local files. A signed-out online search is temporary and is not added to history.

Community can run the API and an embedded worker as one local service, or run them separately. Reconnecting the browser restores the page; an interrupted task resumes from its checkpoint.

### A complete research workspace

- Vue 3 interface with English and Chinese, consistent navigation, and task-stage progress.
- Question-driven query iteration, bounded retrieval, relevance ranking, and transparent search history.
- Eight scholarly source integrations, with source-specific fields and access settings.
- Local fusion, Embedding + Rerank, and System One preliminary-ranking options.
- Citation expansion and an interactive citation map through OpenAlex.
- Saved runs, filtering, selection, and complete CSV/JSON exports.
- **Experimental** abstract-based reviews with editable outlines, section writing, versions, citations, and Markdown/Word/BibTeX exports.

### One application, several entry points

The Web UI, six-command CLI, versioned HTTP API, and independent same-version MCP adapter reuse the same application services. Community keeps data in local SQLite and files. The online product adds accounts, service models, queueing, and isolated storage.

### Upgrade notes

Python **3.12+** is required. Old Python imports, internal APIs, frontend endpoints, and retired CLI/configuration entries are not retained. Supported 0.2 data and environment settings have explicit migration commands; migrated configuration uses the new names without a legacy runtime fallback. See the [migration guide](self-hosting/upgrade.md) and [architecture notes](developers/contributing.md#architecture).

Search uses abstracts and metadata provided by the source. Standalone cross-source abstract and citation-count enrichment are no longer part of the configuration.

## 0.2.1 {#v0-2-1}

July 5, 2026 · Provider routing and hosted service updates

### Models and retrieval

- Expanded provider routing with NVIDIA NIM and OpenRouter support.
- Updated PaperHub query handling and candidate-pool narrowing.

### Reliability

- Corrected NVIDIA reranker endpoint handling and improved ranking fallbacks.
- Added retries for transient API failures.
- Unified shared LLM route logging across providers.

### Documentation

- Expanded PaperSeek Service documentation, including hosted data-source credentials and release notes.

[Original release notes](https://github.com/paperseek/paperseek/releases/tag/v0.2.1)

## 0.2.0 {#v0-2-0}

July 4, 2026 · More sources and multi-lane retrieval

### Search and ranking

- Expanded the source lineup with arXiv, Semantic Scholar, PubMed, computer-science conferences, and Crossref.
- Introduced source-specific queries, intent recognition, and feedback across query iterations.
- Added preliminary ranking before LLM scoring. Retrieval combines relevance, influence or citations, freshness, and local quality signals, using RRF, BM25/term coverage, and local hashing embeddings.
- Added optional OpenAI-compatible embedding and reranker services.

### Online accounts

- Updated email registration and sign-in, with GitHub and ModelScope OAuth.
- Introduced a daily allowance of 20 successful searches for signed-in users at that release.

[Original release notes](https://github.com/paperseek/paperseek/releases/tag/v0.2.0)

## 0.1.1 {#v0-1-1}

June 6, 2026 · Discipline filters and bilingual use

### Search filters

- Added source-specific disciplines using OpenAlex Fields and Web of Science Categories.
- Applied OpenAlex discipline filters to both initial retrieval and citation expansion.
- Fixed handling of OpenAlex Field labels containing commas across the CLI, environment settings, API, and interface selections.

### Interface and packaging

- Added Chinese/English switching and refreshed user and deployment documentation.
- Reorganized the community package around its self-contained core.
- Included Docker/runtime packaging fixes, history improvements, and provider updates.

[Original release notes](https://github.com/paperseek/paperseek/releases/tag/v0.1.1)

## 0.1.0 {#v0-1-0}

June 2, 2026 · First demo release

The first release established the literature-discovery workflow:

- Research questions in Chinese or English, LLM-generated queries, and iterative widening or narrowing based on source results.
- Metadata collection and LLM relevance scores with brief explanations.
- OpenAlex citation expansion and an interactive map with dragging, zooming, and panning.
- Web results with search, filters, selection, and CSV export.
- Local Web UI, command-line use, Docker deployment, and an optional Agent Skill.
- Support for hosted model providers, compatible endpoints, and local Ollama.

The demo release linked to its commit history without a separate feature list. This summary follows the [README at the 0.1.0 tag](https://github.com/paperseek/paperseek/blob/v0.1.0/README.md).

[Original release](https://github.com/paperseek/paperseek/releases/tag/v0.1.0) · [Code history](https://github.com/paperseek/paperseek/commits/v0.1.0/)
