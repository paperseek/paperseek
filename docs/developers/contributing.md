# Contributing

We welcome documentation improvements, source-adapter fixes, reproducible bug reports, and focused product changes. For large behavior or UX changes, open an issue first to align on scope before writing code.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `backend/src/paperseek_core` | Query iteration, retrieval, source adapters, ranking, review generation, and model protocols |
| `backend/src/paperseek_app` | Durable task submission, execution, cancellation, settings probes, and storage ports |
| `backend/src/paperseek_community` | SQLite persistence, local artifact storage, FastAPI `/api/v1` server, and CLI |
| `web` | Shared Vue 3 + TypeScript workspace UI |
| `integrations/mcp` | Standalone `paperseek-mcp` package |
| `integrations/skills` | PaperSeek Agent Skill (`SKILL.md` + `references/`) |
| `docs` | Bilingual VitePress documentation site (`docs/` for English, `docs/zh/` for Chinese) |

PaperSeek online builds directly on top of the Community Python packages and `web/` sources, so shared bug fixes and UI improvements belong in this repository.

## Architecture {#architecture}

PaperSeek `1.0` is organized as a **modular monolith with a durable task executor**, separating research algorithms from task orchestration and deployment adapters while shipping as a single easy-to-install local package.

### Layer boundaries

- **`paperseek_core`** implements query planning, multi-lane retrieval, candidate fusion, citation expansion, pre-ranking, LLM scoring, review drafting, and HTTP clients (`httpx` + `Pydantic`). It has zero dependency on FastAPI, user authentication, or SQLite.
- **`paperseek_app`** coordinates run submission, worker leases, cancellation, checkpoints, and queries through explicit storage ports.
- **`paperseek_community`** provides SQLite repositories (with Alembic migrations), local file artifacts, credential encryption, FastAPI routes, and the six-command CLI. The published `paperseek` wheel bundles `paperseek_core`, `paperseek_app`, `paperseek_community`, and the prebuilt `web/` assets.
- **`paperseek-mcp`** is a separate, version-matched package (`"paperseek==1.0.0"`) that exposes MCP tools on top of `paperseek_app`.

### Durable run lifecycle

1. Submitting a search records a snapshot of the effective settings and creates a database run.
2. A worker claims the run under a lease, executes the async workflow, and commits sequenced events, checkpoints, and artifacts transactionally. Final results become visible once all required artifacts are committed.
3. The browser loads the run snapshot and subscribes to sequenced SSE updates (`/api/v1/runs/{run_id}/events`). If interrupted, Community resumes compatible work from committed checkpoints while lease and cancellation guards block stale workers from writing late results.

Community stores state in local SQLite and disk artifacts; PaperSeek online plugs in PostgreSQL, object storage, account isolation, and credit accounting at the adapter layer without forking search or UI logic. See [Architecture internals](architecture.md) for file-by-file module ownership.

### Frontend & OpenAPI contract

The Vue 3 + TypeScript client talks to `/api/v1`. API types and provider presets are generated from the backend (`backend/scripts/generate_openapi_types.py`) — regenerate them whenever you modify API schemas or model presets.

## Local development setup

Requires **Python 3.12+**, **`uv`**, and **Node.js 22+ / npm**:

```sh
uv sync --locked --project backend
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run build -- --outDir ../backend/src/paperseek_community/static --emptyOutDir
uv run --locked --project backend paperseek serve
```

For hot-reloading frontend work, keep `paperseek serve` running on port `8765` and run `npm --prefix web run dev` in a second terminal (Vite proxies `/api` to `http://127.0.0.1:8765`).

## Running checks

```sh
uv run --directory backend --locked ruff check --config pyproject.toml src ../integrations/mcp/src
uv run --directory backend --locked mypy
uv run --directory backend --locked python tests/import_boundaries.py
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py"
uv run --directory backend --locked python scripts/generate_openapi_types.py --check
npm --prefix web run typecheck
npm --prefix web run build
```

- **Lint & types:** `ruff` checks `backend/src` and `integrations/mcp/src`; `mypy` checks the shared transport, key-rotation, credential, and settings modules configured in `backend/pyproject.toml`; `web` runs strict `vue-tsc`.
- **Test safety:** Keep live third-party API experiments separate from deterministic automated suites, and never run integration or migration tests against a real user database.

### Test scope and maintenance {#test-scope-and-maintenance}

Place regression tests at the lowest layer that owns the behavior, and extend the existing owner module rather than replaying the same scenario through Web, CLI, and MCP:

| Boundary | Primary test suite |
| --- | --- |
| Query planning, source HTTP mapping, ranking, review evidence | Backend behavior tests (`backend/tests/behavior/test_*.py`) with controlled fixtures |
| SQLite transactions, migrations, leases, cancellation, recovery | Persistence, lifecycle, and migration suites (`tests/behavior/test_run_*`, `tests/migration/`) |
| Workspace navigation, forms, mobile drawers, accessibility | Playwright browser journeys (`web/tests/browser/*.spec.ts`) |
| Packaging, CLI entry points, MCP transports | Installed-wheel smoke checks and clean Docker builds (`.github/workflows/ci.yml`) |

Feature ownership in `backend/tests/behavior/`:

| Area | Owning modules |
| --- | --- |
| Submission, defaults & query syntax | `test_submission.py`, `test_query_syntax.py` (CLI/API/MCP tests verify forwarding and error mapping only) |
| Retrieval, sources & ranking | `test_query_*`, `test_search_*`, `test_candidate_selection.py`, `test_ranking.py`, `test_source_http.py`, `test_model_http.py`, `test_http_retry.py` |
| Review evidence & generation | `test_review_evidence.py`, `test_review_planning.py`, `test_review_generation.py`, `test_review_selection.py`, `test_review_output.py` |
| Review persistence & HTTP | `test_review_storage.py`, `test_review_api.py` |
| Run lifecycle & results | `test_run_*`, `test_worker.py`, `test_results.py`, `test_bibliometrics.py` |

Assert outcomes that matter to users (request payloads, ranking order, auth/host enforcement, data retention) rather than exact prose wording or private helper names. Run targeted suites while iterating:

```sh
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_review*.py" -v -b
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py" -k cancel -v -b
npm --prefix web run test:browser -- reviews.spec.ts
```

## Working on the documentation site

```sh
npm ci
npm run docs:dev
npm run docs:check
npm run docs:lint
npm run docs:build
```

To run the Playwright homepage/outline scroll check as well:

```sh
cd web
npx playwright test --config playwright.docs.config.ts scrolling.spec.ts
```

- **Bilingual parity:** English pages live under `docs/` and Chinese pages mirror them file-for-file under `docs/zh/`. `npm run docs:check` verifies parity, redirect stubs, and version pins (`1.0.0`).
- **Writing conventions:**
  - Use task-oriented headings and direct, concise prose with concrete commands and configuration examples (including `macOS / Linux` and `Windows PowerShell` tabs where shell syntax differs).
  - Match product UI labels from `web/src/locales/ui.ts` (for example, **Settings → Model APIs** in Community, **Settings → Model service** online, and search budgets **Auto / Fast / Balanced / Deep / Exhaustive**).
  - Document feature scope where relevant (for example, bibliometrics analyzes the retrieved candidate pool, and reviews synthesize available abstracts rather than full-text PDFs).
- **Preserve published URLs:** When moving or retiring a page, leave a `noindex` redirect stub at the old path (see `docs/user-manual.md`). VitePress fails the build on any broken link or missing anchor.

## Submitting a pull request

Describe what problem you solved, which surfaces changed, and which checks you ran (include before/after screenshots for UI changes). All contributions follow the [Code of Conduct](https://github.com/paperseek/paperseek/blob/main/CODE_OF_CONDUCT.md) and are licensed under [Apache-2.0](https://github.com/paperseek/paperseek/blob/main/LICENSE).
