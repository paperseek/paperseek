# Architecture internals

This reference maps workspace feature responsibilities across `backend/src/` and `web/src/` for contributors working on the codebase.

- PaperSeek online consumes the Community Python packages and `web/` components directly — shared workflow logic and UI pages reside here rather than in deployment adapters.
- For CSS tokens, UI primitives, and layout rules, see [Interface guidelines](design-system.md).

## Source module map

*(Python paths are relative to `backend/src/`; frontend paths are relative to the repository root.)*

| Responsibility | Source location |
| --- | --- |
| Compact candidate metadata & document identity | `paperseek_core/bibliometrics/corpus.py` |
| Bibliometric distributions & field coverage | `paperseek_core/bibliometrics/statistics.py` |
| Keyword co-occurrence & bibliographic coupling networks | `paperseek_core/bibliometrics/networks.py` |
| Bibliometric analysis create/read/export/delete services | `paperseek_app/bibliometrics/services.py` |
| Bibliometric storage ports & record models | `paperseek_app/bibliometrics/ports.py`, `models.py` |
| Community SQLite persistence & FastAPI routes | `paperseek_community/persistence/sqlite_bibliometrics.py`, `api_routes/bibliometrics.py` |
| Venue ranking matching (ShowJCR, PKU Core, CSSCI) & acceptance | `paperseek_core/journal_metrics.py`, `paperseek_core/acceptance.py`, `paperseek_core/sources/openreview.py` |
| Shared settings validation & connectivity probes | `paperseek_app/settings.py`, `paperseek_app/settings_probes.py` |
| Review structured output parsing & JSON repair | `paperseek_core/review/structured.py` |
| Review evidence extraction & outline planning | `paperseek_core/review/planning.py` |
| Review section drafting, checks & shared prompts | `paperseek_core/review/generation.py`, `paperseek_core/review/prompts.py` |
| App shell, sidebar navigation & module history | `web/src/features/workspace/` |
| Search composer, live stages & model connection sheet | `web/src/features/search/`, `web/src/features/settings/ConnectionSheet.vue` |
| Bibliometrics views, controls & Web Worker graph layout | `web/src/features/bibliometrics/` |
| Review workspace, outline editor & evidence inspector | `web/src/features/review/` |

## Implementation invariants

- **Candidate corpus vs. ranked results:** During retrieval, metadata from fetched pages is retained prior to lane fusion and LLM budget slicing, then written as a separate `bibliometric_corpus` artifact upon run completion (excluded from SSE streams and paginated result endpoints to keep search payloads lightweight).
- **Bibliometrics storage & deletion:** Creating an analysis copies a compact compressed corpus and overview snapshot; SQLite stores summary metadata and cached network descriptors. Detail views load only the lightweight overview, loading the full corpus on demand for network computation or CSV/JSON export. Deletion marks the database record first, removes snapshot files, and retains a minimal idempotency deletion record so delayed retries do not recreate deleted entries.
- **Bounded graph computation:** Graph sizes and pair-work limits are enforced in `paperseek_core`, high-cost API operations are concurrency-guarded, and force-directed node layout executes inside a browser Web Worker. Keep heavy computation out of history-list queries and component mount hooks.
- **Credential & session boundaries:** Display titles are stored separately from original questions and execution snapshots. Saved connections, source keys, and proxy URLs are encrypted on disk by `paperseek_community/workspace_settings.py`, while `web/src/features/settings/store.ts` caches only masked public metadata. Submitted tasks receive isolated encrypted credential copies, and reopening a past run preserves its original execution snapshot.

## Workspace UI components

- **Shell & navigation:** `WorkspaceShell.vue` manages the header, collapsible 288px sidebar, mobile drawer, and main scroll container; `Sidebar.vue` renders active module navigation and history; `WorkspaceSettingsMenu.vue` renders the footer settings/account menu.
- **Settings:** `WorkspacePreferences.vue` routes `/settings/models`, `/settings/sources`, `/settings/general`, and `/settings/user` across `SettingsModels.vue`, `ConnectionSheet.vue`, `SettingsSources.vue`, `NetworkProxy.vue`, `JournalTables.vue`, `OpenAccessLinks.vue`, and `SettingsUser.vue`.
  - Model connection drafts are probed in memory without saving; data-source dialog probes invoke `saveSource(false)` first so the configured source adapter is tested against saved options.

## Verification after workspace changes

Run `test_bibliometrics.py`, run-recovery and import-boundary checks, `npm --prefix web run typecheck`, and the Playwright suites in `web/tests/browser/` (`shell.spec.ts`, `settings.spec.ts`, `records.spec.ts`, `reviews.spec.ts`). For synthetic corpus profiling on 3,000–10,000 papers, use `backend/scripts/benchmark_bibliometrics.py`.
