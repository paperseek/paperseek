# HTTP API

When `paperseek serve` is running, PaperSeek serves a versioned REST and Server-Sent Events (SSE) API under `/api/v1`. Access `http://127.0.0.1:8765/openapi.json` on the running server for complete request and response schemas.

## 1. Submit a search run

After configuring a model connection in **Settings** (or via `PAPERSEEK_LLM_*` environment variables on the server):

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

The endpoint returns **HTTP 202 Accepted** with a JSON run snapshot containing `id` (`run_id`) and initial `status` (`queued` or `running`).

- **Idempotency keys:** Use a distinct `Idempotency-Key` for each new search submission; reuse the same key and request payload only when retrying an interrupted submission request so duplicate runs are not created.

## 2. Monitor status, read results, and export

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/runs/{run_id}` | Current run snapshot (`queued`, `running`, `cancelling`, `completed`, `completed_with_warnings`, `failed`, `cancelled`) |
| `GET` | `/api/v1/runs/{run_id}/events` | SSE stream of sequenced stage and batch events |
| `POST` | `/api/v1/runs/{run_id}/cancel` | Request cancellation of a queued or running task |
| `GET` | `/api/v1/runs/{run_id}/results` | Paginated, filterable paper results (`query`, `min_score`, `metadata`, `journal`, `acceptance`, `sort`, `cursor`) |
| `GET` | `/api/v1/runs/{run_id}/citation-map` | Nodes and edges of the OpenAlex citation graph |
| `GET` | `/api/v1/runs/{run_id}/export?format=bibtex` | Full export in `csv`, `json`, `bibtex`, or `ris` |
| `GET` | `/api/v1/history` | Paginated list of saved search runs |

`/openapi.json` also specifies selected-paper exports, run audit endpoints, bibliometric analysis and network endpoints, review project and generation endpoints, and workspace settings probes.

### Example: check status and export BibTeX

```sh
# Poll run status until completed or completed_with_warnings
curl http://127.0.0.1:8765/api/v1/runs/<run_id>

# Download complete BibTeX references
curl -OJ "http://127.0.0.1:8765/api/v1/runs/<run_id>/export?format=bibtex"
```

## Client implementation guidelines

- **SSE reconnection:** `/events` streams live progress for a persistent database run. If the stream disconnects, query `GET /api/v1/runs/{run_id}` and reconnect to `/events` from the last received event sequence rather than submitting a new search.
- **Cursor pagination:** `/results` returns paginated responses — iterate using `next_cursor` until it is `null` (or call `/export?format=json` to download the complete result set).
- **Origin & `Host` validation:** Non-browser HTTP clients (`curl`, Python `httpx`, Node `fetch`) can call `http://127.0.0.1:8765/api/v1/...` directly. Browser frontends and reverse-proxy deployments must follow the [Network access](../self-hosting/index.md#network-access) configuration (`PAPERSEEK_ALLOWED_HOSTS`).
- **Output encoding:** Render returned bibliographic fields and model-generated text as escaped plain text rather than executable HTML.
