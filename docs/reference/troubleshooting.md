# Troubleshooting

Locate your symptom in the index below to review likely causes and resolution steps.

## Symptom index

| Symptom | Common cause | Section |
| --- | --- | --- |
| Search waits in queue or executes slowly | Task queued behind active runs, `Deep`/`Exhaustive` budget, or upstream rate limiting | [A search is taking a long time](#a-search-is-taking-a-long-time) |
| Zero results, missing abstracts, or differing counts | Restrictive field filter, narrow terms, or source records lacking abstracts | [No results, missing abstracts, or different counts](#no-results-missing-abstracts-or-different-counts) |
| Citation map is empty | Non-OpenAlex source selected, or Citation expansion disabled | [The citation map is empty](#the-citation-map-is-empty) |
| Search reference attachment cannot be parsed | File exceeds `10 MB` or is encrypted, or optional LibreOffice / Tesseract `tessdata` is missing locally | [A search attachment cannot be parsed](#a-search-attachment-cannot-be-parsed) |
| HTTP `401` / `403` | Invalid API key, China vs. International regional key mismatch, or missing model permissions | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| HTTP `404` | Malformed Base URL (e.g. trailing `/chat/completions`), protocol mismatch, or invalid model ID | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| HTTP `429` or `402` | Provider rate limit or exhausted API balance | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| Connection error / timeout / ranking-table download failure | Network reachability restriction or local model cold-start delay | [HTTP 401, 403, 404, or 429](#http-401-403-404-or-429) |
| Model endpoint rejected on `paperseek.app` | Loopback (`127.0.0.1`, `localhost`) or private LAN address used online | [My endpoint is rejected online](#my-endpoint-is-rejected-online) |
| Review outline or section fails | Model timeout, rate limit, or invalid structured response | [A review outline or section fails](#a-review-outline-or-section-fails) |
| Auto-select by topic returns no usable selection | Writing model unreachable or returned an unparseable response | [Auto-select by topic returns nothing usable](#auto-select-by-topic-returns-nothing-usable) |
| Spreadsheet import fails or misreads columns in Reference Verification | Workbook contains formula cells or needs explicit sheet/column selection | [Reference verification](#reference-verification) |
| Citation shows a resolved DOI or web hit but stays yellow (`Needs review`) | Year/page discrepancy, blocked publisher metadata, or secondary bibliography match only | [Reference verification](#reference-verification) |
| `paperseek serve` fails to start | Python `< 3.12`, port `8765` conflict, or unwritable database directory | [Local service cannot start](#local-service-cannot-start) |
| HTTP `421` (`host_not_allowed`) or `403` (`cross_site_request`) | Hostname missing from `PAPERSEEK_ALLOWED_HOSTS`, or mismatched reverse-proxy origin | [PaperSeek is opened under another host name](#paperseek-is-opened-under-another-host-name) |
| Verification email missing or password error | Spam filtering or superseded verification code | [Account email & password help](../online/account.md#email-or-password-problems) |

---

## Search & results

### A search is taking a long time {#a-search-is-taking-a-long-time}

- **Queued vs. running status:** Check the status indicator on **Progress**. Up to 4 tasks run concurrently by default (`PAPERSEEK_MAX_CONCURRENT_RUNS`), while additional submissions wait in queue and start automatically when a slot opens (see [Concurrent tasks](configuration.md#concurrent-tasks)).
- **Source pacing & budget level:** Sources such as arXiv enforce strict request intervals (one request every 3 seconds shared across active runs), and OpenAlex citation expansion combined with `Deep` or `Exhaustive` budgets processes substantially larger candidate sets. Use `Fast` or `Balanced` for quicker iteration, and configure a free [OpenAlex](https://openalex.org/settings/api) or [NCBI PubMed](https://www.ncbi.nlm.nih.gov/books/NBK25497/) key to avoid shared anonymous rate limits.
- **Interrupted browser connection:** If the browser disconnects temporarily, reopen the run from **Search history** to reconnect to live progress rather than submitting a duplicate search (temporary [signed-out online searches](../online/privacy.md#search-without-signing-in) remain in server memory only).

### No results, missing abstracts, or different counts {#no-results-missing-abstracts-or-different-counts}

- **Zero papers returned:** Reset **More options → Research field** to **Any**, focus the question on 2–3 core concepts rather than numerous narrow constraints, or test a broader multidisciplinary index such as **OpenAlex**.
- **Missing abstracts or PDFs:** **Crossref** and **Web of Science Starter** records frequently omit abstracts in publisher metadata. When full abstracts are required (especially for literature reviews), query **OpenAlex**, **arXiv**, **PubMed**, **Semantic Scholar**, **PaperHub**, or the three Chinese databases, and save a contact email under **Settings → Data sources → Open-access links** to enable Unpaywall open-access PDF lookups.
- **Differences among stage counts:** Total matches reported by the database index, the deduplicated candidate pool retrieved within your budget, and the final LLM-scored reading list correspond to distinct stages of the retrieval funnel.

### The citation map is empty {#the-citation-map-is-empty}

Citation expansion is supported on **OpenAlex** only and must be enabled under **More options → Citation expansion** prior to starting the search. Even when enabled, newly posted preprints or records whose publisher has not deposited reference lists may have zero indexed citation links within the search budget.

### A search attachment cannot be parsed {#a-search-attachment-cannot-be-parsed}

- **Legacy Office or presentation files (`.doc`, `.pptx`, `.ppt`, `.xls`, `.odt`, `.odp`, `.ods`, `.rtf`) in Community:** Digital PDFs, `.docx`, `.xlsx`, and plain-text / bibliography files work out of the box, whereas legacy Office and presentation conversion uses optional headless LibreOffice (`PAPERSEEK_LIBREOFFICE_PATH`) — install LibreOffice on the host or save the document as `.pdf` / `.docx` first (see [Optional tools for search attachment parsing](../self-hosting/index.md#attachment-tools)).
- **Scanned PDFs or images return empty text (`attachment_ocr_unavailable`):** Install Tesseract language packs (`eng`, `chi_sim`) on your Community server or point `PAPERSEEK_TESSDATA_PATH` to your `tessdata` directory. *(Both LibreOffice and Tesseract language data are pre-installed on `paperseek.app`.)*
- **Size, encryption, or macro restrictions:** Search attachments accept unencrypted files up to **10 MB** without embedded VBA macros or external OOXML links.

---

## HTTP, model, and network errors

### HTTP 401, 403, 404, or 429 {#http-401-403-404-or-429}

Expand the failing stage on the **Progress** tab to determine whether the error occurred during an LLM call or a data-source request:

| Error | Resolution steps |
| --- | --- |
| **`401` / `403`** | Verify that the API key has no leading/trailing whitespace, matches the target service (LLM key vs. data-source key), **matches the selected Site (`China` vs. `International`) for dual-region providers (Kimi, Alibaba Model Studio, Z.ai / Zhipu, SiliconFlow, Volcengine / BytePlus)**, and has access permissions for the chosen model ID. |
| **`404`** | Check the **Base URL** and **API type**: OpenAI-compatible services normally require `openai_chat` and a Base URL ending in `/v1` (without appending `/chat/completions`), plus an exact model ID offered by that provider. |
| **`429` / `402`** | Upstream rate limit or insufficient provider credit balance. Configure a free source key (OpenAlex / PubMed), inspect your LLM provider billing quota, or lower concurrency. *(On `paperseek.app`, daily PaperSeek Service credits are independent of external BYOK provider balances.)* |
| **Timeout / connection error** | When direct access to a model provider, arXiv, or GitHub (for ShowJCR tables) is restricted on your network, configure **Settings → General → Network proxy** (see [Network proxy](configuration.md#network-proxy)) or import ShowJCR CSV files locally under **Settings → Data sources → Journal rankings**. For Docker Compose connecting to host Ollama, use `http://host.docker.internal:11434/v1`. |

### My endpoint is rejected online {#my-endpoint-is-rejected-online}

On `paperseek.app`, **Your own key** initiates requests from cloud servers and rejects `localhost`, `127.0.0.1`, and private network addresses. Use a public HTTPS model endpoint online, or deploy [PaperSeek Community](../self-hosting/index.md) locally to connect local Ollama, vLLM, or intranet endpoints.

---

## Literature reviews

### A review outline or section fails {#a-review-outline-or-section-fails}

- **Saved progress is retained:** Completed sections and saved outlines remain stored; there is no need to recreate the review project.
- **Retry failed operations:** Resolve the model connectivity, quota, or timeout issue under **Settings → Model service** (or switch the writing model inside the review workspace), then retry — PaperSeek reuses verified evidence and completed sections, regenerating only missing or failed sections.
- **Long Detailed reviews:** Select a model with reliable structured-JSON output and sufficient output-token capacity, and choose papers with informative research abstracts.

### Auto-select by topic returns nothing usable {#auto-select-by-topic-returns-nothing-usable}

This indicates that the writing model could not be reached or returned an invalid selection payload. Check the writing model configured in the **Writing** step and retry **Auto-select by topic**, or filter by **Journal** tier and select papers manually. No review record or credit charge is created until **Generate outline** is submitted.

---

## Reference verification {#reference-verification}

### Spreadsheet upload fails or columns are misread

- **Spreadsheet formulas:** Workbooks containing live Excel formulas are rejected so unevaluated expressions are never treated as citations. Paste formula cells **as values** (or export to UTF-8 CSV) before uploading.
- **Selecting sheets and columns:** For multi-sheet `.xlsx` files or multi-column tables, choose the active **Sheet** and **Citation column** at the top of the preview card. While a batch is paused, you can also expand any pending or failed row to correct its parsed title, authors, year, or DOI before clicking **Resume**.

### A DOI resolves or a web link is found, yet the row stays yellow (`Needs review`)

- **Redirect vs. metadata confirmation:** A `doi.org` redirect confirms only that the DOI exists. If the cited year matches the online-first date rather than the assigned volume/issue year, page numbers or authors differ, or the publisher page blocked metadata extraction while registry records remain incomplete, the row stays yellow for manual inspection.
- **Secondary bibliography hits:** Finding a citation inside another paper's reference list corroborates individual fields without confirming the primary publication record (see [Reference Verification](../guide/verification.md#bibliographic-comparison-rules)).
- **“Original search route changed” prompt:** When resuming or retrying a batch whose original web search connection was removed or whose service mode changed, review **Settings → Model service → Verification** and click **Use current service** to proceed.

---

## Local service & reverse proxies

### Local service cannot start {#local-service-cannot-start}

Run the offline diagnostic command in your terminal:

```sh
paperseek doctor --json
```

Check the following requirements:

1. **Python 3.12+** is active (`python --version`).
2. The target `--database` directory exists and has write permissions for the current user.
3. Port `8765` is free (pass `--port 8766` to `paperseek serve`, or update `PAPERSEEK_PORT` in Docker `.env`).
4. When running `paperseek serve --no-worker` with a separate `paperseek worker`, both processes reference the exact same `--database` path.

Inspect the launching terminal or `docker compose logs -f paperseek` for detailed server logs.

### PaperSeek is opened under another host name {#paperseek-is-opened-under-another-host-name}

- **HTTP `421` (`host_not_allowed`):** The service was accessed through a domain or LAN hostname (such as `papers.example.org` or `workstation.local`) not yet permitted. Add that hostname to `PAPERSEEK_ALLOWED_HOSTS` and restart the service.
- **HTTP `403` (`cross_site_request`):** The browser page origin and `/api/v1` origin did not match, or the reverse proxy did not forward the public `Host` and `X-Forwarded-Proto` headers. Serve both the workspace and `/api/v1` under the exact same `scheme://host:port` — see [Network access & reverse proxies](../self-hosting/index.md#network-access).

---

## Reporting a reproducible issue

To report a bug, open a [GitHub issue](https://github.com/paperseek/paperseek/issues) including:

- Installed version (`paperseek version`) or online mode (`PaperSeek Service` / `Your own key`), operating system, and browser;
- Selected data source, LLM provider and API protocol (`openai_chat` / `openai_responses` / `anthropic_messages`), pre-ranking mode, and search budget;
- Steps to reproduce, failing execution stage, and the observed error code or sanitized log excerpt.

Remove all API keys, proxy credentials, verification codes, cookies, and private data before submitting. Report security vulnerabilities privately following [SECURITY.md](https://github.com/paperseek/paperseek/blob/main/SECURITY.md).
