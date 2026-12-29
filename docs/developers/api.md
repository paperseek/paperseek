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
- **Optional reference attachment (`POST /api/v1/runs/attachment`):** Send raw document bytes (`Content-Type: application/octet-stream`, up to 10 MiB) to `/api/v1/runs/attachment?filename=proposal.pdf` to extract a condensed reference excerpt (`AttachmentPreview` containing `filename`, `format`, `text`, `char_count`, `page_count`, `total_pages`, and `truncated`). Pass `text` and `filename` as optional `reference_context` and `reference_filename` fields in `POST /api/v1/runs` to ground Stage 1 intent recognition.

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

## 3. Reference Verification {#verification}

Preview the input, then submit each item in `references` individually. This example uses curl and jq.

```sh
base=http://127.0.0.1:8765/api/v1/verification
curl -fsS "$base/preview?format=txt&style=auto" \
  -H "Content-Type: application/octet-stream" --data-binary "PMID:26017442" |
  jq '{reference: .references[0], use_model: false}' |
  curl -fsS "$base/check" -H "Content-Type: application/json" --data-binary @-
```

- `POST /api/v1/verification/preview` takes raw text or file bytes, up to 5 MiB and 500 references. Set `format` to `txt`, `bib`, `bibtex`, `ris`, `csv`, `tsv` or `xlsx`. Optional `style` accepts `auto`, `apa`, `mla`, `chicago`, `gb`, `vancouver` or `ama`. Both `sheet` and `column` start at zero. The defaults select the first sheet and detect the column automatically (`-1`).
- To save progress, send `references` and `use_model` to `POST /api/v1/verification/history`. Pass the returned `id` as `record_id` on each check with the same row number, original citation and model setting. Omit it for a standalone check.
- List batches with `GET /api/v1/verification/history?query=&offset=0`. Use `GET`, `PATCH` (with `title`) or `DELETE` on `/api/v1/verification/history/{id}` to retrieve, rename or delete a batch.
- Submit `references`, `use_model` and `use_web` to `POST /api/v1/verification/jobs`. A 202 response identifies the server-side batch. Read `progress` from its history detail. Pause with `POST /api/v1/verification/history/{id}/pause`. Submit the same batch with `record_id` to resume and optionally `retry: true` for inconclusive rows.
- `POST /api/v1/verification/check` takes a single `reference` and optional `use_model` (default `false`). The response includes `verdict`, `checks`, `issues` and `candidates` with field comparisons. See [Reference Verification](../guide/verification.md).
- To enable assistance on an existing batch, call `POST /api/v1/verification/history/{id}/assist` and set `use_model` to `true` on subsequent checks.
- To supplement a saved result, repeat the check with its `record_id` and `supplement` set to `true`. The server uses the saved evidence and the configured Search connection. A completed search returns the provider, time and sources in `web`. Repeating this request reuses the saved web result. HTTP 503 leaves the previous result intact.
  `parsing_model` and `wording_model` report AI use for parsing and author or venue comparison separately. Each can be `off`, `unavailable`, `assisted` or `fallback`. The `model` field summarizes both stages. Each candidate lists fields matched by AI in `assisted`.
  Each check has a 35-second limit, including up to 15 seconds of model time shared by parsing and field comparison. Lookups that reach the overall limit have status `budget_exhausted` in `checks`. When a direct DOI lookup misses, title searches continue looking for a record with that DOI.
- HTTP 413 indicates an oversized upload. HTTP 422 indicates invalid input or citation fields.

## Client implementation guidelines

- **SSE reconnection:** `/events` streams live progress for a persistent database run. If the stream disconnects, query `GET /api/v1/runs/{run_id}` and reconnect to `/events` from the last received event sequence rather than submitting a new search.
- **Cursor pagination:** `/results` returns paginated responses — iterate using `next_cursor` until it is `null` (or call `/export?format=json` to download the complete result set).
- **Origin & `Host` validation:** Non-browser HTTP clients (`curl`, Python `httpx`, Node `fetch`) can call `http://127.0.0.1:8765/api/v1/...` directly. Browser frontends and reverse-proxy deployments must follow the [Network access](../self-hosting/index.md#network-access) configuration (`PAPERSEEK_ALLOWED_HOSTS`).
- **Output encoding:** Render returned bibliographic fields and model-generated text as escaped plain text rather than executable HTML.
