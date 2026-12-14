# Workspace and history

Learn how the three modules fit together, how history records are managed, and what lives on the server versus in your browser tab. For filtering and exporting papers inside a search, see [Results and history](results.md).

## Three modules, three independent histories

Switch modules anytime from the left sidebar (collapsible via the top-left header button, or opened as a slide-out drawer on mobile screens):

| Module | Views inside the module | What each history item stores |
| --- | --- | --- |
| **Search** | New search (`/search`), **Progress**, **Results** | One persisted search run and its parameter snapshot |
| **Bibliometrics** | **Overview**, **Venue rankings**, **Keyword topics**, **Bibliographic coupling**, **Data quality** | An independent snapshot of the search's full retrieved candidate pool |
| **Reviews** | **Papers**, **Outline**, **Draft**, **Evidence** (`Claims in the draft` / `Paper citations`) | An editable review project with abstract quotes, outline, draft versions, and saved citation graph |

The sidebar shows the history list for whichever module is currently active:

- Click the **`+`** button to start a new search, analysis, or review.
- Click the magnifying glass next to the history heading to filter titles quickly, or click **All** to open the full management table.
- In the full list, each row's **⋯** menu lets you **Rename** its display title (keeping the original research question and run settings intact), **Export**, or **Delete** finished records.

## Settings pages

Click **Settings** in the sidebar footer to configure global defaults across four tabs:

- **Model APIs** (`/settings/models`; **Model service** online) — add and test LLM, Embedding, Reranker, and System One connections, and pick default models for search and review writing.
- **Data sources** (`/settings/sources`) — save data-source API keys, update or import local ShowJCR / PKU Core / CSSCI journal-ranking tables, and configure your Unpaywall contact email for open-access PDF links.
- **General** (`/settings/general`) — switch interface language (English / 简体中文) and set up an optional HTTP(S) **Network proxy**.
- **User** (`/settings/user`) — inspect your local data directory path (or account & daily credits online), **Clear saved keys**, or **Clear history** (both require typing a confirmation phrase; clearing history stops active tasks first).

Return to your research module anytime via the left sidebar or your browser's Back button.

## How keys, drafts, and browser state are stored

Understanding where state lives helps avoid surprises when refreshing or backing up:

- **Saved keys and proxy URLs (server-side, encrypted):** Connections, data-source keys, and proxy addresses saved in Settings are encrypted on disk (`credentials.master.key` next to `paperseek.db` in Community) and persist across browser reloads and server restarts. The UI displays only masked suffixes.
  - *Tip:* In the model dialog, **Test connection** tests your unsaved form draft in memory; click **Save** to keep it. In a data-source dialog, **Test connection** saves the entered key/options before running the test.
- **In-flight task credentials:** When you submit a task, it receives its own temporary encrypted credential copy so **Clear saved keys** won't break searches or reviews that are already running.
- **Browser storage vs. tab memory:**
  - `localStorage` holds only harmless UI preferences (interface language and sidebar collapse state) — never API keys.
  - Switching modules keeps your loaded result pages, active filters, ticked papers, scroll position, and up to 10 recently visited runs cached in tab memory for fast navigation; a full browser reload resets that in-memory view cache while keeping all saved database records.
  - Unsaved review outline or section edits warn you before leaving the page — save them before refreshing.
- **Independent snapshots across modules:** Bibliometric analyses copy their own candidate-pool snapshot, and newly created reviews store a snapshot of the source citation map — so deleting an old search later won't break analyses or reviews created from it.
