# Contributing

PaperSeek welcomes documentation improvements, source-adapter fixes, reproducible bug reports, and focused product changes. For substantial behavior or interface changes, open an issue to align on scope prior to implementation.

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

PaperSeek online builds on the Community Python packages and `web/` sources, so shared bug fixes and interface changes belong in this repository.

## Architecture {#architecture}

PaperSeek `1.0` uses a **modular monolith with a durable task executor**, separating research algorithms from task orchestration and deployment adapters while distributing as a single installable local package.

### Layer boundaries

- **`paperseek_core`** implements query planning, multi-lane retrieval, candidate fusion, citation expansion, pre-ranking, LLM scoring, review drafting, and HTTP clients (`httpx` + `Pydantic`). It does not depend on FastAPI, user authentication, or SQLite.
- **`paperseek_app`** coordinates run submission, worker leases, cancellation, checkpoints, and queries through explicit storage ports.
- **`paperseek_community`** supplies SQLite repositories (with Alembic migrations), local file artifacts, credential encryption, FastAPI routes, and the six-command CLI. The published `paperseek` wheel bundles `paperseek_core`, `paperseek_app`, `paperseek_community`, and the prebuilt `web/` assets.
- **`paperseek-mcp`** is a separate, version-matched package (`"paperseek==1.2.0rc2"`) exposing MCP tools over `paperseek_app`.

### Durable run lifecycle

1. Submitting a search records a snapshot of effective settings and creates a database run record.
2. A worker claims the run under a lease, executes the asynchronous workflow, and commits sequenced events, checkpoints, and artifacts transactionally. Final results become visible once all required artifacts are committed to storage.
3. The browser loads the run snapshot and subscribes to sequenced SSE updates (`/api/v1/runs/{run_id}/events`). After an interruption, Community resumes compatible work from committed checkpoints while lease and cancellation checks prevent stale workers from writing outdated results.

Community stores state in local SQLite and disk artifacts; PaperSeek online provides PostgreSQL, object storage, account isolation, and credit accounting in its deployment adapters without forking search or UI logic. See [Architecture internals](architecture.md) for file-level module ownership.

### Frontend & OpenAPI contract

The Vue 3 + TypeScript client targets `/api/v1`. TypeScript API definitions and provider presets are generated from backend schemas via `backend/scripts/generate_openapi_types.py` — regenerate them whenever backend schemas or model presets change.

## Local development setup

Requires **Python 3.12+**, **`uv`**, and **Node.js 22+ / npm**:

```sh
uv sync --locked --project backend
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run build -- --outDir ../backend/src/paperseek_community/static --emptyOutDir
uv run --locked --project backend paperseek serve
```

For frontend development with hot module replacement, keep `paperseek serve` running on port `8765` and execute `npm --prefix web run dev` in a second terminal (Vite proxies `/api` to `http://127.0.0.1:8765`).

## Verification checks

```sh
uv run --directory backend --locked ruff check --config pyproject.toml src tests scripts setup.py ../integrations/mcp/src ../integrations/mcp/tests ../.github/scripts
uv run --directory backend --locked mypy
uv run --directory backend --locked python tests/import_boundaries.py
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py"
uv run --directory backend --locked python scripts/generate_openapi_types.py --check
npm --prefix web run typecheck
npm --prefix web run build
```

- Ruff checks the backend, MCP adapter, tests and project scripts. Mypy checks the modules listed in `backend/pyproject.toml`. The web workspace runs `vue-tsc` in strict mode.
- **Test isolation:** Keep live provider experiments separate from deterministic automated suites, and never run integration or migration tests against a production database.

### Test scope and maintenance {#test-scope-and-maintenance}

Add regression tests at the lowest layer owning the behavior, and extend the existing test module rather than duplicating full workflows across Web, CLI, and MCP:

| Boundary | Primary test suite |
| --- | --- |
| Query planning, source HTTP mapping, ranking, review evidence | Backend behavior tests (`backend/tests/behavior/test_*.py`) with controlled fixtures |
| SQLite transactions, migrations, leases, cancellation, recovery | Persistence, lifecycle, and migration suites (`tests/behavior/test_run_*`, `tests/migration/`) |
| Workspace navigation, forms, mobile drawers, accessibility | Playwright browser journeys (`web/tests/browser/*.spec.ts`) |
| Packaging, CLI entry points, MCP transports | Installed-wheel smoke checks and clean Docker builds (`.github/workflows/ci.yml`) |

Feature ownership in `backend/tests/behavior/`:

| Area | Owning modules |
| --- | --- |
| Submission, defaults & query syntax | `test_submission.py`, `test_search_attachments.py`, `test_query_syntax.py` (CLI/API/MCP tests verify forwarding and error translation only) |
| Retrieval, sources & ranking | `test_query_*`, `test_search_*`, `test_candidate_selection.py`, `test_ranking.py`, `test_source_http.py`, `test_model_http.py`, `test_http_retry.py` |
| Review evidence & generation | `test_review_evidence.py`, `test_review_planning.py`, `test_review_generation.py`, `test_review_selection.py`, `test_review_output.py` |
| Review persistence & HTTP | `test_review_storage.py`, `test_review_api.py` |
| Reference verification & persistence | `test_verification*.py` |
| Run lifecycle & results | `test_run_*`, `test_worker.py`, `test_results.py`, `test_bibliometrics.py` |

Assert user-meaningful outcomes (request payloads, ranking order, access enforcement, data retention) rather than exact display copy or private function names. Run targeted modules during iteration:

```sh
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_review*.py" -v -b
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py" -k cancel -v -b
npm --prefix web run test:browser -- reviews.spec.ts
```

## Documentation workflow

```sh
npm ci
npm run docs:dev
npm run docs:check
npm run docs:lint
npm run docs:build
```

Run the navigation and link checks from `web/` after building the site.

```sh
cd web
npx playwright test --config playwright.docs.config.ts
```

- Update both `docs/` and `docs/zh/`. Run `npm run docs:check` to check the page pairs, published URL destinations and release pins (`1.2.0-rc2`).
- **Writing conventions:**
  - Use task-oriented headings and concise technical prose with concrete commands and configuration examples (including `macOS / Linux` and `Windows PowerShell` tabs where shell syntax differs).
  - Match UI labels defined in `web/src/locales/ui.ts` (for example, **Settings → Model service**, and search budgets **Auto / Fast / Balanced / Deep / Exhaustive**).
  - State feature scope where relevant (for example, bibliometrics analyzes the retrieved candidate pool, and reviews synthesize available abstracts rather than full-text PDFs).
- Link directly to current pages in both languages. After moving a published page, update every internal link and preserve the original public URL in `docs/.vitepress/redirects.mjs`. The docs browser tests check built links, section IDs, and assets.

## Submitting a pull request

Explain the problem addressed, affected product surfaces, and verification commands executed (include before/after screenshots for UI changes). Contributions follow the [Code of Conduct](https://github.com/paperseek/paperseek/blob/main/CODE_OF_CONDUCT.md) and are licensed under [Apache-2.0](https://github.com/paperseek/paperseek/blob/main/LICENSE).
