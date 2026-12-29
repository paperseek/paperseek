# Models and ranking

PaperSeek uses a **language model (LLM)** for query planning, relevance scoring, citation verification assistance, and review drafting. During literature search, a **candidate pre-ranking** stage narrows large retrieved candidate pools down to the final LLM scoring budget.

## 1. Configure model and search connections

In Community (or online under **Your own key**), open **Settings → Model service**. All saved connections are organized under one **five-tab connection manager** (`LLM`, `Embedding`, `Rerank`, `Decision`, and `Search`):

1. Click **Add connection**, choose the connection **Type** at the top of the side sheet, and pick a **Provider**.
2. **Select the endpoint site (for dual-region providers):**
   - When selecting **Moonshot AI (Kimi)**, **Alibaba Cloud Model Studio (Qwen)**, **Z.ai / Zhipu AI (GLM)**, **SiliconFlow**, or **Volcengine Ark / BytePlus (Doubao)**, a **China / International** site selector appears with an inline note showing the active API domain.
   - **Initial default rule:** New connections default to **International** when the interface language is English and **China** when the interface language is Simplified Chinese. **Interface language only sets the initial default for new connections** — switching the UI language later never alters saved connections.
   - **Separate regional keys:** China and International consoles issue separate, non-interchangeable API keys. Toggling the site updates both the **Base URL** and the **Get China / International API key** console link automatically, and you can save connections for both sites side by side (each row is badged with its site in the connection table).
3. Choose a preset model (or click **Fetch list** where supported to query live models) or type any model ID supported by the provider, then enter your **API key**.
4. Optionally click **Test connection** to probe the unsaved draft in memory, then click **Save**.
5. In the **Defaults** card at the top of the page, assign default models or search services independently across the **Search**, **Verification**, and **Reviews** task tabs.

*(On `paperseek.app` under **PaperSeek Service**, model and web-search endpoints are managed by the platform and require no personal API keys.)*

### Built-in providers and dual-site endpoints

| Provider | Supported connection types | China Base URL | International / Global Base URL |
| --- | --- | --- | --- |
| **Moonshot AI (Kimi)** | `LLM` | `https://api.moonshot.cn/v1` | `https://api.moonshot.ai/v1` |
| **Alibaba Cloud Model Studio (Qwen)** | `LLM`, `Embedding`, `Decision` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `https://dashscope-intl.aliyuncs.com/compatible-mode/v1` |
| **Alibaba Cloud Model Studio (Qwen)** | `Rerank` | `https://dashscope.aliyuncs.com/compatible-api/v1` | `https://dashscope-intl.aliyuncs.com/compatible-api/v1` |
| **Z.ai / Zhipu AI (GLM)** | `LLM`, `Embedding` *(China also supports `Search`)* | `https://open.bigmodel.cn/api/paas/v4` | `https://api.z.ai/api/paas/v4` |
| **SiliconFlow** | `LLM`, `Embedding`, `Rerank` *(China also supports `Decision`)* | `https://api.siliconflow.cn/v1` | `https://api.siliconflow.com/v1` |
| **Volcengine Ark / BytePlus (Doubao)** | `LLM` | `https://ark.cn-beijing.volces.com/api/v3` | `https://ark.ap-southeast.bytepluses.com/api/v3` |
| **DeepSeek** | `LLM`, `Search` | — | `https://api.deepseek.com` |
| **OpenAI** | `LLM`, `Embedding`, `Decision`, `Search` | — | `https://api.openai.com/v1` |
| **Anthropic (Claude)** | `LLM` | — | `https://api.anthropic.com` |
| **Google Gemini** | `LLM`, `Decision` | — | `https://generativelanguage.googleapis.com/v1beta/openai` *(LLM)* |
| **OpenRouter** | `LLM`, `Embedding`, `Rerank`, `Decision` | — | `https://openrouter.ai/api/v1` |
| **NVIDIA NIM** | `LLM`, `Embedding`, `Rerank`, `Decision` | — | `https://integrate.api.nvidia.com/v1` *(dedicated retrieval URL for Rerank)* |
| **Tencent Hunyuan / Baidu Qianfan / ModelScope** | `LLM` *(ModelScope also supports `Embedding`)* | `tokenhub.tencentmaas.com/v1` / `qianfan.baidubce.com/v2` / `api-inference.modelscope.cn/v1` | — |
| **Cohere / Voyage AI / Jina AI** | `Embedding`, `Rerank` | — | `api.cohere.com/v2` / `api.voyageai.com/v1` / `api.jina.ai/v1` |
| **Tavily (Recommended) / Brave / Exa / Serper / SearXNG** | `Search` | — | Official provider endpoints (self-hosted instance URL for SearXNG, no key required) |
| **Ollama** | `LLM`, `Embedding`, `Decision` | — | `http://127.0.0.1:11434/v1` (local or LAN server, key optional) |

### Same-site key reuse across connection types

When adding multiple official connections for the same provider **on the same regional site** (for example, adding an Alibaba Cloud Model Studio International `Embedding` or `Rerank` connection after saving an International `LLM` connection, or adding a DeepSeek `Search` connection backed by your DeepSeek `LLM` key):

- Select **Key source → Reuse** in the connection sheet to reference the existing connection's encrypted key.
- Linked connections store a reference rather than duplicating secret text, so rotating the source connection's key updates all linked connections automatically. Reassign or unlink dependent connections before deleting the source connection.
- To prevent cross-region `401` authentication failures, **key reuse is strictly isolated per regional site** (China keys cannot be linked to International endpoints or vice versa) and disabled for **Custom** endpoints.

### API protocols and custom Base URLs

When configuring a **Custom** connection or expanding **Advanced** settings, align **API type** and **Base URL** with your server's specification:

| API type | Config value | Appended path | Example Base URL |
| --- | --- | --- | --- |
| **OpenAI Chat Completions** | `openai_chat` | `/chat/completions` | `https://api.deepseek.com`, `https://api.siliconflow.com/v1`, `https://openrouter.ai/api/v1` |
| **OpenAI Responses** | `openai_responses` | `/responses` | `https://api.openai.com/v1` |
| **Anthropic Messages** | `anthropic_messages` | `/v1/messages` | `https://api.anthropic.com` |

- **Base URL formatting:** Enter the API root prefix (commonly ending in `/v1`, or the host root for Anthropic) **without** appending `/chat/completions`, `/responses`, or `/v1/messages`. Exclude query strings (`?...`), fragments (`#...`), and embedded `user:pass@` credentials.
- **Credential safety on edits:** Leaving **API key** blank while editing an existing connection keeps its stored key only when both the provider and Base URL remain unchanged. Switching regional sites, providers, or Base URLs clears the retained key so credentials are never sent to a different endpoint.

## 2. Local model servers (Ollama, vLLM, LM Studio)

Community supports local and intranet-hosted inference servers:

- **Ollama on the same machine:** Choose the **Ollama** preset (`http://127.0.0.1:11434/v1`, protocol `openai_chat`), enter an installed model tag (such as `qwen3:8b`), and leave **API key** empty unless authentication is configured. Connection probes use a 10-second connect timeout and a 180-second read timeout to accommodate cold-start model loading.
- **PaperSeek in Docker Compose + Ollama on the host:** Set **Base URL** to `http://host.docker.internal:11434/v1` (or a container service name such as `http://ollama:11434/v1` on a shared Docker network), and ensure Ollama listens on non-loopback interfaces (`OLLAMA_HOST=0.0.0.0`) when required.
- **vLLM / LM Studio / SGLang:** Choose **Custom**, set **API type** to `openai_chat`, enter your server's `/v1` Base URL (for example `http://127.0.0.1:8000/v1`), and supply an API key if authentication is enabled.

::: info Online endpoint policy
On `paperseek.app`, connections configured under **Your own key** accept publicly routable HTTPS/HTTP endpoints only; loopback (`127.0.0.1`, `localhost`) and private network addresses are blocked for SSRF protection. Deploy Community locally to connect local or intranet model servers.
:::

## 3. Candidate pre-ranking {#preliminary-ranking}

Multi-lane retrieval and citation expansion can collect hundreds or thousands of deduplicated candidate papers. Pre-ranking orders that pool and selects the top subset forwarded to the primary LLM for detailed relevance scoring:

| Pre-ranking mode | Mechanism | Additional connection | Typical use case |
| --- | --- | --- | --- |
| **Local fusion** *(Default)* | Combines lexical BM25/term coverage, local hashed semantic vectors, citation/recency signals, and multi-lane RRF | **None** | Default choice requiring no external ranking API or extra network round-trips |
| **Embedding + Rerank** | Computes dense vector similarity via an Embedding API, with optional cross-encoder Reranker refinement | **Embedding** *(Rerank optional)* | Dense semantic retrieval when Embedding/Rerank APIs are configured (OpenAI, SiliconFlow, Alibaba Model Studio, NVIDIA, OpenRouter, Cohere, Voyage, or Jina) |
| **Decision** | Applies local fusion first, then evaluates up to 2× the final LLM candidate budget with a fast decision model | **Decision** (e.g., OpenRouter / TypeSafe `jev-1.16` or SiliconFlow `SemIf`) | Larger `Deep` / `Exhaustive` budgets where rapid pre-filtering improves final candidate precision |

### Configuring Decision or Embedding + Rerank

1. Open **Settings → Model service**, select the **Embedding**, **Rerank**, or **Decision** tab in the connections section, and click **Add connection**.
2. Once saved, select the pre-ranking mode under **Defaults → Search → Candidate pre-ranking** (or per search under **More options**).

If an optional Embedding, Rerank, or Decision call fails during execution, PaperSeek automatically falls back to local fusion ordering and displays a warning banner on the results page so the search still completes. For diagnosing HTTP `401`, `404`, or `429` errors, see [Troubleshooting](../reference/troubleshooting.md).
