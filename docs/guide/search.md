<script setup>
import DesignFigure from '../.vitepress/theme/DesignFigure.vue'
</script>

# Search the literature

Describe your research topic in natural language. PaperSeek translates the question into database-specific queries, refines them across multiple iterations, and ranks candidate papers by relevance.

## Search views and controls

- **New search (`/search`):** Select a data source, choose a search budget, and configure optional field filters or model overrides under **More options**. Global defaults are managed under **Settings** in the sidebar footer.
- **Progress and Results tabs:** Submitting a search opens the **Progress** tab and enables the **Results** tab once execution finishes. Use **Search settings** in the toolbar to view the read-only parameter snapshot for the run, click **Stop** while a run is active, or click **Edit and run again** on a finished run to prefill a new search form.

## Formulating a research question

State the primary subject alongside the relationship, mechanism, or comparison you want to examine. Include a method, target population, or time frame when relevant.

- **Broad:** *"Open-source software"*
- **Specific:** *"How do different funding mechanisms affect the long-term maintenance of open-source software?"*

Questions may be written in English or Chinese (up to 10,000 characters) without manual Boolean operators. PaperSeek automatically builds queries in the target database's language and query syntax.

### Attaching a reference document {#reference-attachment}

Click anywhere in the **Upload reference** area below the question or drop a file on that area or the question box. You can attach one seed paper, proposal, outline, slide deck or bibliography (up to **10 MB**). The question is still required.

<DesignFigure name="en-upload" width="713" height="268" caption="Click anywhere in the dashed area or drop a file." />

- **How it informs the search:** PaperSeek parses up to the first **12 pages** locally and condenses up to **8,000 characters** of core academic text (which you can inspect via **Preview extracted text** or remove before submitting). The excerpt is passed **only to Stage 1 (Intent and queries)** as untrusted background reference material to resolve shorthand references (such as *"this paper's framework"* or *"the proposed method"*) and extract domain terminology and complementary query views. Your typed **Research question** remains required and determines the actual search objective.
- **Supported formats:** Digital **PDF**, **DOCX**, **XLSX**, **TXT**, **Markdown**, **TeX**, **BibTeX**, **RIS**, and **CSV / TSV** parse out of the box. Presentation and legacy Office files (`.pptx`, `.ppt`, `.doc`, `.xls`, `.odt`, `.odp`, `.ods`, `.rtf`) convert automatically on [PaperSeek online](https://paperseek.app/) and on self-hosted instances where optional [LibreOffice](../self-hosting/index.md#attachment-tools) is installed; scanned PDFs and images (`.png`, `.jpg`, `.webp`, `.tiff`) use OCR when Tesseract `tessdata` is installed.

For XLSX, PaperSeek reads visible cells within the first 400 rows and 32 columns of up to five visible sheets. When Word pagination is uncertain, PaperSeek extracts text in document order. You can search immediately or preview the text first. If a scanned page is unreadable, try a searchable PDF.

## Selecting a data source and field scope

Each search run executes against **one selected data source**:

- **Native discipline filters:** **OpenAlex**, **arXiv**, and **Web of Science** provide official discipline or category selectors under **More options → Research field** (for example, `cs.CL` on arXiv).
- **Field text hints:** Other data sources accept a free-text **Research field** hint that guides query formulation without applying a database-level category filter.
- **Citation expansion (OpenAlex only):** Under **More options**, **Citation expansion** (enabled by default on OpenAlex) retrieves references and citing works from high-scoring seed papers to include foundational or follow-up studies.

For interdisciplinary questions, leave **Research field** set to **Any** on the initial run so relevant cross-domain records are not excluded early. See [Data sources](sources.md) for a comparison of all 12 databases.

## Search budgets

The **Search budget** sets upper bounds on query iterations, retrieved candidate pages, citation expansion depth, and LLM scoring batches:

| UI option | API / CLI value | Description |
| --- | --- | --- |
| **Auto** *(Recommended)* | `fast` | The web form currently uses Fast. Select a higher level for additional iterations. |
| **Fast** | `fast` | Minimal iteration count for quick exploratory checks |
| **Balanced** | `medium` | Standard balance of recall depth, execution time, and token usage |
| **Deep** | `high` | Additional query variants, larger candidate pools, and wider citation traversal |
| **Exhaustive** | `max` | Highest retrieval and scoring ceiling; longest runtime and highest token consumption |

::: tip Tip
If a `Balanced` search returns broad or noisy results, narrowing the research question typically improves precision more effectively than increasing the budget to `Exhaustive`.
:::

## Execution stages

On the **Progress** tab, expand any of the four stages to inspect execution details:

1. **Intent and queries:** Decomposes the question into core concept groups and generates initial queries for the chosen database.
2. **Query iterations:** Executes candidate queries, evaluates hit counts and database feedback, narrows overly broad queries or broadens zero-hit queries, and retains the highest-performing query round.
3. **Recall and ranking:** Collects and deduplicates candidate pages, performs optional OpenAlex citation expansion, runs [candidate pre-ranking](models.md#preliminary-ranking), and scores top candidates with the configured LLM. Relevance scoring runs in batches of 64 papers and **Why it ranks** explanations run in groups of 32 (up to 8 batches concurrently), with separate progress indicators.
4. **Results:** Applies local journal-ranking labels and open-access links, saves the reading list, and unlocks **View results**.

### Candidate count definitions

Three distinct counts appear across the stages:

- **Source hit count:** Total matching records reported by the external database index.
- **Fetched / fused candidates:** Deduplicated records retrieved across query lanes and citation expansion within the active budget (this candidate pool is also the input to [Bibliometrics](bibliometrics.md)).
- **Scored / final results:** Ranked papers evaluated during pre-ranking and LLM relevance scoring.

## Cancellation, reconnection, and concurrency

- **Cancel a task:** Click **Stop** in the toolbar to cancel a queued or running search. The status briefly shows **Stopping** while active HTTP requests conclude.
- **Page reload and reconnection:** Tasks execute asynchronously on the server and persist to the database. Reloading the browser or reopening a record from **Search history** reconnects to the existing task state without creating a new search.
- **Concurrency and queuing:** Community runs up to 4 concurrent searches and reviews by default (`PAPERSEEK_MAX_CONCURRENT_RUNS`); additional tasks enter a queue and start automatically when capacity becomes available. For online queuing and temporary anonymous sessions, see [PaperSeek online](../online/index.md#when-your-task-is-queued) and [Search without signing in](../online/privacy.md#search-without-signing-in).
