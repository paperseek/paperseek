# Workspace and history

This page outlines the PaperSeek workspace layout, history management across modules, and how server-persisted records differ from browser session state. For filtering and exporting papers within a search, see [Results and history](results.md).

## Modules and independent histories

Switch among the four modules from the left sidebar (collapsible via the header toggle button, or presented as a drawer on narrow screens):

| Module | Internal views | Stored record |
| --- | --- | --- |
| **Search** | New search (`/search`), **Progress**, **Results** (including **Map**) | One persisted search run with its execution settings snapshot |
| **Bibliometrics** | **Overview**, **Venue rankings**, **Keyword topics**, **Bibliographic coupling**, **Data quality** | An independent metadata snapshot of a search's retrieved candidate pool |
| **Reference Verification** | Import references (`/verification`), **Preview**, row-level evidence & verdict filters | A persisted verification batch storing per-row lookup checks, candidate diffs, and web evidence |
| **Reviews** | **Papers**, **Outline**, **Draft**, **Evidence** (`Claims in the draft` / `Paper citations`) | An editable review project with abstract quotes, outline, draft versions, and saved citation graph |

The sidebar displays history entries for the active module:

- Click **`+`** to open a new search, analysis, verification batch, or review draft (previews and unsaved drafts appear in history only after submission).
- Click the search icon beside the history heading to filter titles, or click **All** to open the full history table.
- In the full table, open any row's **⋯** menu to **Rename** its display title (without altering the original research question or execution parameters), **Export**, or **Delete** finished records.
- **Docs & help** at the bottom of the sidebar opens the documentation getting-started overview in your current interface language (`/get-started/` or `/zh/get-started/`), and the top-right header menu (as well as General settings) switches between **Light**, **Dark**, and **System** appearance.

## Settings sections

**Settings** opens **General** on the first visit and remembers the last section. Links from tasks open the relevant settings directly.

- **General** (`/settings/general`) — switch the interface language and appearance theme (Light, Dark, or System). In Community, configure the network proxy, copy the local data path and check saved key counts. Online, choose the service mode, view your account and daily credits and manage sign-in methods. In both editions, **Data management** at the bottom requires a confirmation phrase to clear keys or history.
- **Model service** (`/settings/models`) — assign task defaults for search, verification, and review writing at the top, and manage all connections across the unified `LLM / Embedding / Rerank / Decision / Search` tabs below.
- **Data sources** (`/settings/sources`) — check availability in the current mode, manage keys and options, and test connections. This section also contains journal rankings and open access links.

Return to the active research module via the sidebar navigation or the browser Back button.

## Credential persistence and browser state

- **Encrypted server-side credentials:** Model connections, data-source keys, and proxy URLs saved in Settings are encrypted on disk (`credentials.master.key` beside `paperseek.db` in Community) and persist across page reloads and server restarts. API responses return only key status and masked suffixes.
  - In the model connection dialog, **Test connection** tests the unsaved form draft in memory; click **Save** to persist it. In a data-source configuration dialog, **Test connection** saves the entered key and options before running the probe.
- **Per-task credential copies:** Submitted tasks receive a temporary encrypted credential copy for execution and recovery, so running **Clear saved keys** does not interrupt tasks already in progress.
- **Browser storage and session cache:**
  - `localStorage` stores UI preferences only (interface language, appearance theme, and sidebar visibility) — API keys are never written to browser storage.
  - Navigating between modules preserves loaded result pages, active filters, selected papers, scroll positions, and up to 10 recently viewed runs in tab memory; reloading the browser clears this in-memory view cache while retaining all database records.
  - Unsaved review outline or section edits prompt for confirmation before leaving the page; save changes prior to reloading.
- **Cross-module snapshots:** Bibliometric analyses retain an independent copy of their candidate corpus, and newly created reviews store a snapshot of the source citation graph, so deleting a source search later leaves derived analyses and reviews accessible.
