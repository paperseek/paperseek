# Configuration reference

PaperSeek resolves configuration in three layers:

1. **Environment / deployment defaults** (`PAPERSEEK_*` environment variables, or `.env` under Docker Compose),
2. **Workspace settings** saved in the Web UI (**Settings → Model APIs / Data sources / General**), and
3. **Per-run overrides** chosen in the search composer or CLI flags (recorded as an immutable snapshot on each saved run).

## Community environment variables

Use the repository's [.env.example](https://github.com/paperseek/paperseek/blob/main/.env.example) as a starting template for Docker Compose or server deployments.

| Variable | Default / Accepted values | Description |
| --- | --- | --- |
| `PAPERSEEK_DATABASE` | `~/.paperseek/paperseek.db` | Path to the local SQLite database (artifacts, journal-ranking tables, and `credentials.master.key` live beside it) |
| `PAPERSEEK_HOST` | `127.0.0.1` *(in Compose)* | Host bind address used by `compose.yaml` (`0.0.0.0` exposes beyond localhost) |
| `PAPERSEEK_PORT` | `8765` *(in Compose)* | Host port published by `compose.yaml` (container port stays `8765`) |
| `PAPERSEEK_LLM_API_TYPE` | `openai_chat`, `openai_responses`, `anthropic_messages` | API protocol for the default LLM connection |
| `PAPERSEEK_LLM_BASE_URL` | e.g. `https://api.deepseek.com` | Clean HTTP(S) base URL (without `/chat/completions`, query params, or embedded credentials) |
| `PAPERSEEK_LLM_MODEL` | e.g. `deepseek-chat` | Model ID offered by the configured provider |
| `PAPERSEEK_LLM_API_KEY` | *(empty for local Ollama)* | API key for the default LLM connection |
| `PAPERSEEK_OPENALEX_API_KEY` | *(optional)* | OpenAlex API key or comma/space-separated key pool |
| `PAPERSEEK_SEMANTIC_SCHOLAR_API_KEY` | *(optional)* | Semantic Scholar API key |
| `PAPERSEEK_PUBMED_API_KEY` | *(optional)* | NCBI E-utilities API key |
| `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY` | *(required for Scholar)* | Serper API key or comma/space-separated key pool |
| `PAPERSEEK_WOS_API_KEY` | *(required for WoS)* | Clarivate Web of Science Starter API key |
| `PAPERSEEK_WOS_DB` | `WOS` | Web of Science collection code |
| `PAPERSEEK_WANFANG_API_KEY` | *(required for Wanfang)* | Wanfang Data AppKey |
| `PAPERSEEK_CONTACT_EMAIL` | *(optional)* | Contact email sent to scholarly APIs with polite pools (such as OpenAlex / Crossref / PubMed) |
| `PAPERSEEK_UNPAYWALL_EMAIL` | *(optional)* | Contact email enabling post-search Unpaywall open-access PDF lookups by DOI (an email saved in Web Settings overrides this; empty disables lookups) |
| `PAPERSEEK_PROXY_URLS` | *(optional)* | HTTP(S) proxy pool (comma- or newline-separated); overrides any proxy saved in Web Settings |
| `PAPERSEEK_PROXY_SCOPE` | `models,ip_limited_sources,other_sources` | Which outbound traffic uses `PAPERSEEK_PROXY_URLS` |
| `PAPERSEEK_MAX_CONCURRENT_RUNS` | `4` | Maximum searches and reviews executing at once (`0` removes the limit) |
| `PAPERSEEK_ALLOWED_HOSTS` | *(localhost & IPs)* | Comma-separated domain or LAN hostnames allowed in HTTP `Host` headers (`*` allows any; see [Network access](../self-hosting/index.md#network-access)) |

*(For `paperseek-mcp` HTTP server variables such as `PAPERSEEK_MCP_SERVICE_TOKEN`, see the [MCP guide](../developers/mcp.md#4-running-over-streamable-http-optional).)*

### Web UI Settings vs. shell environment

- **Using the Web UI (`paperseek serve`):** You don't have to set `PAPERSEEK_LLM_*` in your terminal — you can start `paperseek serve` directly and save connections in **Settings → Model APIs** and **Settings → Data sources**.
- **Using Docker Compose:** Compose reads `.env` automatically and injects those values into the container.
- **Using the CLI (`paperseek search`) or `paperseek-mcp`:** Export `PAPERSEEK_*` variables in your shell or MCP client `env` block (Python CLI commands read the active process environment rather than auto-loading a `.env` file in the current folder):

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

### Key pools for OpenAlex and Google Scholar (Serper)

Both `PAPERSEEK_OPENALEX_API_KEY` and `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY` (as well as their Web UI key inputs) accept multiple distinct keys separated by commas, semicolons, or whitespace. PaperSeek rotates the starting key across requests and separates auth failures (HTTP 401/403) from temporary rate limits (HTTP 429).

### Network proxy {#network-proxy}

Configure an HTTP(S) proxy whenever your machine cannot reach an LLM provider, scholarly database, or GitHub ranking-table download directly — or when an IP-throttled database limits your shared network address:

- **In the Web UI:** Open **Settings → General → Network proxy** (encrypted locally, displaying only host and port afterwards; wiped when you run **Clear saved keys**).
- **Via environment variables:** Set `PAPERSEEK_PROXY_URLS` and `PAPERSEEK_PROXY_SCOPE` (environment variables take precedence and make the Web UI proxy card read-only; restart `serve` / `worker` after editing):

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

| Scope value | Traffic routed through the proxy | When to enable it |
| --- | --- | --- |
| `models` | LLM, Embedding, Reranker, and System One requests *(localhost and private LAN addresses always connect directly)* | Your network cannot reach your cloud model provider directly |
| `ip_limited_sources` | arXiv, Crossref, PaperHub, OpenReview, NSSD, Chinese Medical Journals, ShowJCR / PKU Core / CSSCI table downloads from GitHub, plus anonymous OpenAlex and PubMed | GitHub or international databases are blocked, or a shared campus/office IP has been throttled |
| `other_sources` | Semantic Scholar, Web of Science, Google Scholar (Serper), Wanfang Data, and OpenAlex / PubMed when a key is configured | Only needed if your network cannot reach those APIs directly (quotas are tracked per API key) |

- **Behavior details:** Unselected scopes fall back to standard system proxy variables (`HTTPS_PROXY`, `NO_PROXY`). Multiple proxy URLs rotate per request while preserving global source request intervals and `Retry-After` cooldowns. If a configured proxy is unreachable, requests fail closed rather than silently bypassing it (HTTP `407` indicates proxy authentication failed — URL-encode special characters in `user:password@`).

### Concurrent tasks {#concurrent-tasks}

`PAPERSEEK_MAX_CONCURRENT_RUNS` (default `4`) caps how many searches and reviews execute simultaneously; additional submissions queue automatically (`0` removes the cap). Because all running tasks share per-source rate limits and model quotas, keeping concurrency around `2–4` usually finishes individual runs faster than raising it high.

## Protocol, Base URL, and optional ranking notes

- **Match protocol to Base URL:** Most OpenAI-compatible services expect `PAPERSEEK_LLM_API_TYPE=openai_chat` and a Base URL ending in `/v1` (without appending `/chat/completions`). Use `openai_responses` for OpenAI's `/v1/responses` endpoint and `anthropic_messages` for Anthropic's `/v1/messages` API. See [Models & ranking](../guide/models.md).
- **Pre-ranking connections:** **Local fusion** works with zero extra configuration. To use **Embedding + Rerank** or **System One** (such as TypeSafe Jev), add the corresponding connection types in **Settings → Model APIs**.
- **PaperSeek online:** On `paperseek.app`, **PaperSeek Service** manages model endpoints automatically, while **Your own key** validates and saves public provider endpoints under your account — see [PaperSeek online](../online/index.md).
