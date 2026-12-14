# HTTP API

When `paperseek serve` is running, PaperSeek exposes a versioned REST + Server-Sent Events (SSE) API under `/api/v1`. Open `http://127.0.0.1:8765/openapi.json` on your running server to inspect every endpoint, request schema, and response model.

## 1. Submit a search run

With a model connection configured in **Settings** (or via `PAPERSEEK_LLM_*` environment variables on the server):

```sh
curl -X POST http://127.0.0.1:8765/api/v1/runs \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: search-2026-001" \
  -d '{
    "question": "How does open-source funding affect maintenance?",
    "source": "openalex",
    "search_budget": "fast"
  }'
```

The server responds with **HTTP 202 Accepted** and a JSON run snapshot containing `id` (`run_id`) and initial `status` (`queued` or `running`).

- **Idempotency:** Generate a fresh `Idempotency-Key` for each new search you want to create; reuse the exact same key and payload only when retrying a network timeout on submission so duplicate runs aren't created.

## 2. Track progress, fetch results, and export

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/runs/{run_id}` | Current run snapshot (`queued`, `running`, `cancelling`, `completed`, `completed_with_warnings`, `failed`, `cancelled`) |
| `GET` | `/api/v1/runs/{run_id}/events` | Live SSE stream of sequenced stage and batch events |
| `POST` | `/api/v1/runs/{run_id}/cancel` | Request cancellation of a queued or running search |
| `GET` | `/api/v1/runs/{run_id}/results` | Paginated, filterable paper results (`query`, `min_score`, `metadata`, `journal`, `acceptance`, `sort`, `cursor`) |
| `GET` | `/api/v1/runs/{run_id}/citation-map` | Nodes and edges of the OpenAlex citation graph |
| `GET` | `/api/v1/runs/{run_id}/export?format=bibtex` | Full download in `csv`, `json`, `bibtex`, or `ris` |
| `GET` | `/api/v1/history` | Paginated list of saved search runs |

`/openapi.json` also documents selected-paper exports, run audit details, bibliometric analysis creation/network endpoints, review projects and writing jobs, and workspace settings probes.

### Example: poll and download BibTeX

```sh
# Check status until completed or completed_with_warnings
curl http://127.0.0.1:8765/api/v1/runs/<run_id>

# Export complete references for Zotero
curl -OJ "http://127.0.0.1:8765/api/v1/runs/<run_id>/export?format=bibtex"
```

## Tips for building API clients

- **Reconnect cleanly on SSE drops:** `/events` is a live progress stream over a durable database run. If the connection drops, fetch `GET /api/v1/runs/{run_id}` and reconnect to `/events` using the last seen event sequence rather than posting a new search.
- **Follow cursors on `/results`:** Result pages are paginated — keep fetching `next_cursor` until it returns `null` (or call `/export?format=json` when you want the entire run in one file).
- **Same-origin & `Host` checks:** Non-browser HTTP clients (`curl`, Python `httpx`, Node `fetch`) can call `http://127.0.0.1:8765/api/v1/...` directly without Origin headers. Browser frontends and reverse-proxy domains should follow the [Network access](../self-hosting/index.md#network-access) rules (`PAPERSEEK_ALLOWED_HOSTS`).
- **Sanitize rendered text:** Always render paper metadata and LLM-generated explanations as plain text rather than raw HTML.
