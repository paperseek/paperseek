# Troubleshooting

Find what you are seeing in the table below and jump straight to the fix.

## Quick symptom index

| What you see | Most common cause | Jump to |
| --- | --- | --- |
| Search stays waiting or runs slowly | Task is queued behind 4 active tasks, `Deep`/`Exhaustive` budget, or upstream throttling | [A search is taking a long time](#a-search-is-taking-a-long-time) |
| Zero results, missing abstracts, or count differences | Strict field filter, narrow terms, or source records without abstracts | [No results, missing abstracts, or different counts](#no-results-missing-abstracts-or-different-counts) |
| Citation map is empty | Ran on a non-OpenAlex source, or Citation expansion was turned off | [The citation map is empty](#the-citation-map-is-empty) |
| HTTP `401` / `403` | Invalid API key or model/account permission mismatch | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| HTTP `404` | Wrong Base URL (e.g. extra `/chat/completions`), wrong API protocol, or unknown model ID | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| HTTP `429` or `402` | Provider rate limit or depleted API balance | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| Connection failed / timed out / ranking tables failed to download | Network block or slow cold start on local model | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| Model URL rejected on `paperseek.app` | Localhost (`127.0.0.1`) or private LAN address used online | [My endpoint is rejected online](#my-endpoint-is-rejected-online) |
| Review outline or section fails mid-way | Provider timeout, rate limit, or malformed structured output | [A review outline or section fails](#a-review-outline-or-section-fails) |
| Auto-select by topic returns no selection | Writing model unreachable or returned an invalid list | [Auto-select by topic returns nothing usable](#auto-select-by-topic-returns-nothing-usable) |
| `paperseek serve` won't start | Python `< 3.12`, port `8765` already in use, or unwritable DB folder | [Local service cannot start](#local-service-cannot-start) |
| HTTP `421` (`host_not_allowed`) or `403` (`cross_site_request`) | Custom domain / LAN hostname missing from `PAPERSEEK_ALLOWED_HOSTS`, or mismatched proxy origin | [PaperSeek is opened under another host name](#paperseek-is-opened-under-another-host-name) |
| Verification email missing or password issues | Spam folder or superseded verification code | [Account email & password help](../online/account.md#email-or-password-problems) |

---

## Search & results

### A search is taking a long time {#a-search-is-taking-a-long-time}

- **Queued vs. running:** Check the status badge on **Progress**. By default up to 4 tasks run concurrently (`PAPERSEEK_MAX_CONCURRENT_RUNS`); queued tasks start automatically when a slot frees up (see [Concurrent tasks](configuration.md#concurrent-tasks)).
- **Source pacing & budget:** Databases like arXiv enforce strict request intervals (one request every 3 seconds shared across all active runs), and OpenAlex citation expansion + `Deep` / `Exhaustive` budgets evaluate many more candidates. Use `Fast` or `Balanced` for quick exploration, and add a free [OpenAlex](https://openalex.org/settings/api) or [NCBI PubMed](https://www.ncbi.nlm.nih.gov/books/NBK25497/) key to avoid slow anonymous rate limits.
- **Browser tab disconnected:** If your network flickers, reopen the run from **Search history** — tasks keep running on the server (except one-off [signed-out online searches](../online/privacy.md#search-without-signing-in), which live in temporary memory).

### No results, missing abstracts, or different counts {#no-results-missing-abstracts-or-different-counts}

- **Zero papers returned:** Reset **More options → Research field** to **Any**, phrase your question around 2–3 core concepts rather than many narrow constraints, or switch to a broader source like **OpenAlex**.
- **Missing abstracts or PDFs:** Publishers frequently omit abstracts in **Crossref** and **Web of Science Starter**. For rich abstract coverage (especially before writing a review), search **OpenAlex**, **arXiv**, **PubMed**, **Semantic Scholar**, **PaperHub**, or the three Chinese databases, and configure your contact email in **Settings → Data sources → Open-access links** to look up legal Unpaywall PDFs automatically.
- **Why counts differ across stages:** The database's reported total hits (often thousands), the deduplicated candidate pool fetched within your budget, and the final LLM-scored reading list represent successive steps of the search funnel.

### The citation map is empty {#the-citation-map-is-empty}

Citation graph traversal currently requires **OpenAlex** with **More options → Citation expansion** enabled *before* starting the search. Even on OpenAlex, very recent preprints or records whose publisher has not deposited reference lists may have zero indexed citation links within the search budget.

---

## Model, data-source, and network errors

### HTTP 401, 403, 404, or 429 {#http-401-403-404-or-429}

Check **which stage** reported the error on the **Progress** tab (stage 1/3 model calls vs. stage 2/3 database calls):

| Error | What to check and fix |
| --- | --- |
| **`401` / `403`** | Verify the API key has no trailing spaces, belongs to the right platform (model key vs. data-source key), and has permission to call the chosen model ID. |
| **`404`** | Most often a Base URL / protocol mismatch: for OpenAI-compatible services, set **API type** to `openai_chat` and end **Base URL** at `/v1` (remove any trailing `/chat/completions`), and confirm the exact model name exists on that provider. |
| **`429` / `402`** | Upstream rate limit or exhausted provider balance. Add a free source key (OpenAlex / PubMed), check your LLM provider billing dashboard, or lower concurrency. *(On `paperseek.app`, daily PaperSeek Service credits are separate from external BYOK provider balances.)* |
| **Timeout / connection failed** | If your network blocks the model provider, arXiv, or GitHub (for ShowJCR ranking tables), configure **Settings → General → Network proxy** (see [Network proxy](configuration.md#network-proxy)) or import ShowJCR CSV files locally under **Settings → Data sources → Journal rankings**. If using Docker + host Ollama, use `http://host.docker.internal:11434/v1`. |

### My endpoint is rejected online {#my-endpoint-is-rejected-online}

On `paperseek.app`, **Your own key** connects from cloud servers, so `localhost`, `127.0.0.1`, and private LAN IPs are blocked. Use a public HTTPS model provider online, or install [PaperSeek Community](../self-hosting/index.md) locally to connect to local Ollama, vLLM, or campus/company intranet models.

---

## Literature reviews

### A review outline or section fails {#a-review-outline-or-section-fails}

- **No work is lost:** Completed sections and saved outlines stay on disk. You never need to delete the review and start over.
- **Retry just what failed:** Check **Settings → Model APIs** (or expand the writing-model bar inside the review) to resolve any quota, timeout, or connection issue, then click retry — PaperSeek reuses already-extracted evidence and already-written sections, regenerating only the missing or failed parts.
- **Tip for long Detailed reviews:** Use a model with strong structured-JSON reliability and generous output-token limits, and select papers with substantive research abstracts.

### Auto-select by topic returns nothing usable {#auto-select-by-topic-returns-nothing-usable}

This happens if the writing model timed out or returned an unparseable response during screening. Verify your writing model connection in step 2 (**Writing**), click **Auto-select by topic** again, or filter by **Journal** tier and tick papers manually — nothing is charged or persisted until you click **Generate outline**.

---

## Local server & reverse proxies

### Local service cannot start {#local-service-cannot-start}

Run the built-in diagnostic check in your terminal:

```sh
paperseek doctor --json
```

Verify that:

1. You are running **Python 3.12+** (`python --version`).
2. The target `--database` folder exists and is writable by your OS user.
3. Port `8765` isn't already occupied by another process (pass `--port 8766` to `paperseek serve`, or change `PAPERSEEK_PORT` in Docker `.env`).
4. If running `paperseek serve --no-worker` alongside a separate `paperseek worker`, both commands point to the exact same `--database` path.

Check the terminal window or `docker compose logs -f paperseek` for full Python tracebacks.

### PaperSeek is opened under another host name {#paperseek-is-opened-under-another-host-name}

- **HTTP `421` (`host_not_allowed`):** You opened PaperSeek via a custom domain or LAN machine name (such as `papers.example.org` or `macbook.local`). Add that hostname to `PAPERSEEK_ALLOWED_HOSTS` and restart the server.
- **HTTP `403` (`cross_site_request`):** The browser page origin and `/api/v1` origin didn't match, or your reverse proxy didn't forward the public `Host` and `X-Forwarded-Proto` headers. Serve both UI and API from the exact same `scheme://host:port` — see [Network access & reverse proxies](../self-hosting/index.md#network-access).

---

## Reporting a bug

Still stuck? Open a [GitHub issue](https://github.com/paperseek/paperseek/issues) with:

- PaperSeek version (`paperseek version`) or online mode (`PaperSeek Service` / `Your own key`), OS, and browser;
- Selected data source, LLM provider + API protocol (`openai_chat` / `openai_responses` / `anthropic_messages`), pre-ranking mode, and search budget;
- Exact steps to reproduce, the stage where it failed, and the visible error message or terminal log snippet.

**Before posting:** Strip out all API keys, proxy passwords, email verification codes, cookies, and private unpublished data. For security vulnerabilities, follow [SECURITY.md](https://github.com/paperseek/paperseek/blob/main/SECURITY.md) instead of opening a public issue.
