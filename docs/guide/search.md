# Search the literature

Describe what you want to investigate in plain language. PaperSeek translates your question into database-specific queries, refines them over multiple rounds, and ranks candidate papers by relevance.

## Navigating a search

- **New search (`/search`):** Choose your data source, search budget, and optional field or model overrides under **More options**. Default model and source preferences live in **Settings** at the bottom of the left sidebar.
- **Progress and Results tabs:** Once submitted, a search opens on the **Progress** tab and unlocks the **Results** tab as soon as the run completes. You can inspect **Search settings** (a read-only snapshot of what was used), click **Stop** while a task is active, or click **Edit and run again** on a finished run to prefill a new draft.

## Framing an effective research question

State the core subject and the relationship, mechanism, or comparison you care about. Add a method, population, or time frame when it matters to your question.

- **Too vague:** *"Open-source software"*
- **Focused and actionable:** *"How do different funding mechanisms affect the long-term maintenance of open-source software?"*

You can write in either English or Chinese (up to 10,000 characters) without Boolean operators — PaperSeek generates the appropriate query syntax for the chosen database automatically.

## Choosing a data source and field scope

Each search run targets **one selected data source**:

- **Source-native field filters:** **OpenAlex**, **arXiv**, and **Web of Science** let you pick official discipline or category filters under **More options → Research field** (for example, `cs.CL` on arXiv).
- **Topic hints:** Other sources offer a free-text **Research field** hint that guides query planning without applying a strict database filter.
- **Citation expansion (OpenAlex only):** Under **More options**, **Citation expansion** (enabled by default on OpenAlex) fetches references and citing papers around high-scoring seed papers to surface foundational or follow-up work that keyword queries alone might miss.

If your topic spans multiple disciplines, try running your first search with **Research field** set to **Any** so relevant cross-disciplinary papers aren't filtered out early. See [Data sources](sources.md) for a side-by-side comparison of all 11 databases.

## Choosing a search budget

The **Search budget** controls how many query rounds, candidate pages, citation neighbors, and LLM scoring batches PaperSeek runs:

| UI option | API / CLI value | When to use it |
| --- | --- | --- |
| **Auto** *(Recommended)* | *(omit)* | Lets PaperSeek pick a budget based on the breadth and complexity of your question |
| **Fast** | `fast` | Quick exploratory check with minimal rounds, usually done in a couple of minutes |
| **Balanced** | `medium` | Good everyday balance between recall depth, latency, and token cost |
| **Deep** | `high` | More query variants, deeper candidate retrieval, and wider citation expansion |
| **Exhaustive** | `max` | Largest retrieval and scoring ceiling for thorough literature mapping; slowest and uses the most model tokens |

> **Tip:** If a `Balanced` search returns noisy papers, sharpening your question usually improves results much more than switching to `Exhaustive`.

## What happens during the four stages

On the **Progress** tab, you can expand any of the four stages to inspect live details:

1. **Intent and queries:** Breaks your question into core concepts and drafts initial queries tailored to the database's syntax.
2. **Query iterations:** Runs candidate queries, checks hit counts and database feedback, narrows overly broad queries or broadens zero-hit ones, and selects the strongest query round (returning to an earlier round if a later rewrite performs worse).
3. **Recall and ranking:** Collects and deduplicates candidate pages, runs optional OpenAlex citation expansion, applies [candidate pre-ranking](models.md#preliminary-ranking), and sends top candidates to your LLM. Relevance scores run in batches of 64 papers and **Why it ranks** explanations run in groups of 32 (up to 8 batches in parallel), each with its own progress bar.
4. **Results:** Matches local journal-ranking tables and open-access links, commits the final reading list, and enables **View results**.

### How to read the three paper counts

During a run you will see three different numbers — each describes a distinct step in the funnel:

- **Source hit count:** Total matching records reported by the external database (often thousands or tens of thousands).
- **Fetched / fused candidates:** The deduplicated pool of papers actually downloaded across query lanes and citation expansion within your search budget (this full pool is also what [Bibliometrics](bibliometrics.md) analyzes).
- **Scored / final results:** The prioritized reading list after pre-ranking and LLM relevance evaluation.

## Stopping, refreshing, and re-running

- **Stop a run:** Click **Stop** in the toolbar to cancel a queued or running search. In-flight HTTP requests take a moment to wrap up while the status shows **Stopping**.
- **Refresh or switch tabs freely:** Tasks run on the server and persist to the database. Reloading the page or closing and reopening the run from **Search history** reconnects to the live task without starting a duplicate search.
- **Concurrency & queuing:** Community runs up to 4 searches and reviews concurrently by default (`PAPERSEEK_MAX_CONCURRENT_RUNS`); extra submissions wait in queue and start automatically. For online queuing and anonymous sessions, see [PaperSeek online](../online/index.md#when-your-task-is-queued) and [Search without signing in](../online/privacy.md#search-without-signing-in).
