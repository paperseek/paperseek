# Workspace and history

This page outlines the PaperSeek workspace layout, history management across modules, and how server-persisted records differ from browser session state. For filtering and exporting papers within a search, see [Results and history](results.md).

## Modules and independent histories

Switch among the three modules from the left sidebar (collapsible via the header toggle button, or presented as a drawer on narrow screens):

| Module | Internal views | Stored record |
| --- | --- | --- |
| **Search** | New search (`/search`), **Progress**, **Results** | One persisted search run with its execution settings snapshot |
| **Bibliometrics** | **Overview**, **Venue rankings**, **Keyword topics**, **Bibliographic coupling**, **Data quality** | An independent metadata snapshot of a search's retrieved candidate pool |
| **Reviews** | **Papers**, **Outline**, **Draft**, **Evidence** (`Claims in the draft` / `Paper citations`) | An editable review project with abstract quotes, outline, draft versions, and saved citation graph |

The sidebar displays history entries for the active module:

- Click **`+`** to open a new search, analysis, or review draft (drafts appear in history only after submission or saving).
- Click the search icon beside the history heading to filter titles, or click **All** to open the full history table.
- In the full table, open any row's **⋯** menu to **Rename** its display title (without altering the original research question or execution parameters), **Export**, or **Delete** finished records.

## Settings sections

Select **Settings** in the sidebar footer to manage workspace configuration across four sections:

- **Model APIs** (`/settings/models`; **Model service** online) — configure and test LLM, Embedding, Reranker, and System One connections, and assign default models for search and review writing.
- **Data sources** (`/settings/sources`) — configure data-source API keys, update or import local ShowJCR / PKU Core / CSSCI journal-ranking tables, and set an Unpaywall contact email for open-access PDF lookups.
- **General** (`/settings/general`) — change the interface language (English / 简体中文) and configure an optional HTTP(S) **Network proxy**.
- **User** (`/settings/user`) — view and copy the local data directory path (or view account details and daily credits online), **Clear saved keys**, or **Clear history** (both require typing a confirmation phrase; clearing history stops running tasks first).

Return to the active research module via the sidebar navigation or the browser Back button.

## Credential persistence and browser state

- **Encrypted server-side credentials:** Model connections, data-source keys, and proxy URLs saved in Settings are encrypted on disk (`credentials.master.key` beside `paperseek.db` in Community) and persist across page reloads and server restarts. API responses return only key status and masked suffixes.
  - In the model connection dialog, **Test connection** tests the unsaved form draft in memory; click **Save** to persist it. In a data-source configuration dialog, **Test connection** saves the entered key and options before running the probe.
- **Per-task credential copies:** Submitted tasks receive a temporary encrypted credential copy for execution and recovery, so running **Clear saved keys** does not interrupt tasks already in progress.
- **Browser storage and session cache:**
  - `localStorage` stores UI preferences only (interface language and sidebar visibility) — API keys are never written to browser storage.
  - Navigating between modules preserves loaded result pages, active filters, selected papers, scroll positions, and up to 10 recently viewed runs in tab memory; reloading the browser clears this in-memory view cache while retaining all database records.
  - Unsaved review outline or section edits prompt for confirmation before leaving the page; save changes prior to reloading.
- **Cross-module snapshots:** Bibliometric analyses retain an independent copy of their candidate corpus, and newly created reviews store a snapshot of the source citation graph, so deleting a source search later leaves derived analyses and reviews accessible.
