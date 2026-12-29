# Configuration reference

PaperSeek resolves configuration across three precedence layers:

1. **Deployment defaults** (`PAPERSEEK_*` environment variables, or `.env` under Docker Compose),
2. **Workspace settings** saved in the Web UI (**Settings → Model service / Data sources / General**), and
3. **Per-run parameters** selected in the search form or CLI flags (stored as an immutable snapshot on each saved run).

## Community environment variables

The repository's [.env.example](https://github.com/paperseek/paperseek/blob/main/.env.example) provides the deployment template for Docker Compose and server installations.

| Variable | Default / Accepted values | Description |
| --- | --- | --- |
| `PAPERSEEK_DATABASE` | `~/.paperseek/paperseek.db` | Path to the local SQLite database (`artifacts/`, `journal-metrics/`, and `credentials.master.key` reside beside it) |
| `PAPERSEEK_HOST` | `127.0.0.1` *(in Compose)* | Host bind address used by `compose.yaml` (`0.0.0.0` exposes beyond localhost) |
| `PAPERSEEK_PORT` | `8765` *(in Compose)* | Host port published by `compose.yaml` (container port remains `8765`) |
| `PAPERSEEK_LLM_API_TYPE` | `openai_chat`, `openai_responses`, `anthropic_messages` | API protocol for the default LLM connection |
| `PAPERSEEK_LLM_BASE_URL` | e.g. `https://api.deepseek.com` | HTTP(S) API root URL (without `/chat/completions`, query parameters, or embedded credentials) |
| `PAPERSEEK_LLM_MODEL` | e.g. `deepseek-chat` | Model ID supported by the configured provider |
| `PAPERSEEK_LLM_API_KEY` | *(empty for local Ollama)* | API key for the default LLM connection |
| `PAPERSEEK_OPENALEX_API_KEY` | *(optional)* | OpenAlex API key |
| `PAPERSEEK_SEMANTIC_SCHOLAR_API_KEY` | *(optional)* | Semantic Scholar API key |
| `PAPERSEEK_PUBMED_API_KEY` | *(optional)* | NCBI E-utilities API key |
| `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY` | *(required for Scholar)* | Serper API key |
| `PAPERSEEK_WOS_API_KEY` | *(required for WoS)* | Clarivate Web of Science Starter API key |
| `PAPERSEEK_WOS_DB` | `WOS` | Web of Science database code |
| `PAPERSEEK_WANFANG_API_KEY` | *(required for Wanfang)* | Wanfang Data AppKey |
| `PAPERSEEK_CONTACT_EMAIL` | *(optional)* | Contact email sent to scholarly APIs with polite pools (such as OpenAlex, Crossref, DataCite, and PubMed) |
| `PAPERSEEK_UNPAYWALL_EMAIL` | *(optional)* | Contact email enabling Unpaywall open-access PDF lookups by DOI (an email saved in Web Settings takes precedence; empty disables lookups) |
| `PAPERSEEK_PROXY_URLS` | *(optional)* | HTTP(S) proxy pool (comma- or newline-separated); overrides proxies saved in Web Settings |
| `PAPERSEEK_PROXY_SCOPE` | `models,ip_limited_sources,other_sources` | Outbound request categories routed through `PAPERSEEK_PROXY_URLS` |
| `PAPERSEEK_MAX_CONCURRENT_RUNS` | `4` | Maximum concurrent searches and reviews (`0` removes the limit) |
| `PAPERSEEK_ALLOWED_HOSTS` | *(localhost & IPs)* | Comma-separated domain or LAN hostnames accepted in HTTP `Host` headers (`*` accepts any; see [Network access](../self-hosting/index.md#network-access)) |
| `PAPERSEEK_LIBREOFFICE_PATH` | *(auto-detected)* | Optional path to the `soffice` / `libreoffice` binary (or its directory) for converting `.doc`, `.pptx`, and ODF/RTF search attachments |
| `PAPERSEEK_TESSDATA_PATH` | *(auto-detected)* | Optional directory containing Tesseract `.traineddata` files (`eng`, `chi_sim`) for OCR on scanned PDFs and image attachments |

*(For `paperseek-mcp` HTTP transport variables such as `PAPERSEEK_MCP_SERVICE_TOKEN`, see the [MCP guide](../developers/mcp.md#streamable-http).)*

### Web UI Settings vs. process environment

- **Web UI (`paperseek serve`):** Starting `paperseek serve` does not require pre-setting `PAPERSEEK_LLM_*` in the terminal — connections can be added and saved directly under **Settings → Model service** and **Settings → Data sources**.
- **Docker Compose:** Compose loads `.env` automatically and passes those variables to the container.
- **CLI (`paperseek search`) and `paperseek-mcp`:** Export `PAPERSEEK_*` variables in your shell or MCP client `env` dictionary (direct Python CLI invocations read the active process environment and do not load `.env` automatically):

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_LLM_API_TYPE="openai_chat"
export PAPERSEEK_LLM_BASE_URL="https://api.deepseek.com"
export PAPERSEEK_LLM_MODEL="deepseek-chat"
export PAPERSEEK_LLM_API_KEY="<your-api-key>"
paperseek serve
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_LLM_API_TYPE = "openai_chat"
$env:PAPERSEEK_LLM_BASE_URL = "https://api.deepseek.com"
$env:PAPERSEEK_LLM_MODEL = "deepseek-chat"
$env:PAPERSEEK_LLM_API_KEY = "<your-api-key>"
paperseek serve
```
:::

### API key rotation

Model, search and data source API keys accept multiple values. Paste one key per line, or separate them with commas, semicolons or whitespace in the form or environment variable. Group only keys with equivalent access to the same service. Saving new keys replaces the entire group.

PaperSeek removes duplicates in order and rotates the starting key for each request. Each process keeps its own position and starts over after a restart. Adding keys does not increase the retry budget.

### Network proxy {#network-proxy}

Configure an HTTP(S) proxy when your network cannot reach an LLM provider, scholarly database, or GitHub ranking-table download directly, or when an IP-throttled database limits a shared network address:

- **Web UI configuration:** Open **Settings → General → Network proxy** (encrypted locally on disk, displaying only host and port afterwards; removed when executing **Clear saved keys**).
- **Environment variable configuration:** Set `PAPERSEEK_PROXY_URLS` and `PAPERSEEK_PROXY_SCOPE` (environment variables take precedence over Web UI settings and make the UI proxy section read-only; restart `serve` and `worker` after changes):

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_PROXY_URLS="http://127.0.0.1:7890"
export PAPERSEEK_PROXY_SCOPE="models,ip_limited_sources"
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_PROXY_URLS = "http://127.0.0.1:7890"
$env:PAPERSEEK_PROXY_SCOPE = "models,ip_limited_sources"
```
:::

| Scope value | Traffic routed through the proxy | Applicable scenario |
| --- | --- | --- |
| `models` | LLM, Embedding, Reranker, and Decision requests *(localhost and private LAN addresses always connect directly)* | Cloud model provider cannot be reached directly from the host network |
| `ip_limited_sources` | arXiv, Crossref, DataCite, PaperHub, OpenReview, NSSD, Chinese Medical Journals, ShowJCR / PKU Core / CSSCI table downloads from GitHub, plus anonymous OpenAlex and PubMed | GitHub or external databases are blocked, or a shared campus/office IP has been throttled |
| `other_sources` | Semantic Scholar, Web of Science, Google Scholar (Serper), Wanfang Data, and OpenAlex / PubMed when a key is configured | Required only when direct network connectivity to those APIs is unavailable (quotas are tracked per API key) |

- **Routing behavior:** Unselected scopes follow system proxy environment variables (`HTTPS_PROXY`, `NO_PROXY`). Multiple proxy URLs rotate per request while preserving global source request intervals and `Retry-After` cooldowns. If a configured proxy fails, requests return an error rather than falling back to a direct connection (HTTP `407` indicates proxy authentication failure; percent-encode reserved characters in `user:password@`).

### Concurrent tasks {#concurrent-tasks}

`PAPERSEEK_MAX_CONCURRENT_RUNS` (default `4`) controls how many searches and reviews execute simultaneously; additional submissions wait in queue (`0` removes the limit). Because concurrent tasks share per-source rate limits and upstream model quotas, keeping concurrency between `2` and `4` generally completes individual tasks faster than higher values.

## Protocol, Base URL, and optional ranking notes

- **Protocol & Base URL matching:** OpenAI-compatible endpoints typically use `PAPERSEEK_LLM_API_TYPE=openai_chat` with a Base URL ending in `/v1` (without appending `/chat/completions`). Use `openai_responses` for OpenAI `/v1/responses` and `anthropic_messages` for Anthropic `/v1/messages`. See [Models & ranking](../guide/models.md).
- **Pre-ranking connections:** **Local fusion** requires no external ranking endpoint. **Embedding + Rerank** and **Decision** (such as TypeSafe Jev) use dedicated connections configured under **Settings → Model service**.
- **PaperSeek online:** On `paperseek.app`, **PaperSeek Service** uses platform-managed model endpoints, while **Your own key** validates and stores public provider endpoints under your account — see [PaperSeek online](../online/index.md).
