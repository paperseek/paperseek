# Contributing to PaperSeek

Thanks for your interest in contributing! We welcome documentation improvements, reproducible bug reports, data-source fixes, diagnostics, tests, and focused feature work.

Please keep the repository's layer boundaries intact:

- `backend/` — shared Python packages (`paperseek_core`, `paperseek_app`, and `paperseek_community`)
- `web/` — Vue 3 + TypeScript workspace UI
- `integrations/mcp/` — standalone `paperseek-mcp` package
- `integrations/skills/` — PaperSeek Agent Skill
- `docs/` — bilingual VitePress documentation site (`docs/` for English, `docs/zh/` for Chinese)

## Local setup

See the full [Contributing guide](https://docs.paperseek.app/developers/contributing) ([中文贡献指南](https://docs.paperseek.app/zh/developers/contributing)) for architecture details, frontend dev workflow, and documentation conventions.

```bash
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ./backend
```

On Windows PowerShell, activate with `./.venv/Scripts/Activate.ps1`.

## Running checks

```bash
uv run --directory backend --locked ruff check --config pyproject.toml src tests scripts setup.py ../integrations/mcp/src ../integrations/mcp/tests ../.github/scripts
uv run --directory backend --locked mypy
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py"
uv run --directory backend --locked python -m unittest discover -s tests/integration -p "*integration.py"
uv run --directory backend --locked python -m unittest discover -s tests/migration -p "*.py"
uv run --directory backend --locked python tests/import_boundaries.py
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run build
```

To package a wheel with freshly built Web UI assets:

```bash
npm --prefix web run build -- --outDir ../backend/src/paperseek_community/static --emptyOutDir
python -m pip wheel ./backend -w dist --no-deps
```

For documentation changes, run:

```bash
npm ci
npm run docs:check
npm run docs:lint
npm run docs:build
```

## Guidelines

- **Focused tests:** Extend the existing test module that owns a behavior (see [Test scope and maintenance](docs/developers/contributing.md#test-scope-and-maintenance)) rather than duplicating full end-to-end suites across adapters. Assert user-meaningful behavior rather than exact UI wording.
- **Single source of truth:** Keep submission, retrieval, ranking, and persistence logic in `paperseek_core` / `paperseek_app` rather than duplicating it across Web, CLI, or MCP adapters.
- **Bilingual docs:** When changing user-facing behavior, update both `docs/` and `docs/zh/` and add a changelog note.
- **Secrets & compliance:** Never commit real API keys, `.env` files, local SQLite databases, `credentials.master.key`, or private search data. Features that bypass paywalls or bulk-download restricted PDFs are out of scope.

When opening a pull request, describe what changed, which product surfaces are affected, and which checks you ran.
