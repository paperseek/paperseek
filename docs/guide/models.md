# Models and ranking

PaperSeek uses a **language model (LLM)** for query planning, relevance scoring, and review drafting. Prior to LLM scoring, a **candidate pre-ranking** stage narrows retrieved candidate pools down to the scoring budget.

## 1. Configure an LLM connection

In Community (or online under **Your own key**), open **Settings → Model APIs → Add connection** (**Settings → Model service** online):

1. Keep **Type** set to **LLM** and choose a **Provider**. Built-in presets are provided for:
   - **Global providers:** OpenAI, Anthropic, Google Gemini, OpenRouter, NVIDIA NIM
   - **Regional providers:** DeepSeek, DashScope (Alibaba Bailian), SiliconFlow, Moonshot (Kimi), Zhipu (GLM), Volcengine (Doubao), Tencent Hunyuan, Baidu Qianfan, ModelScope
   - **Local & custom endpoints:** **Ollama** (`http://127.0.0.1:11434/v1`) and **Custom**
2. Select a preset model or enter any model ID supported by your provider, then enter your **API key**.
3. Optionally click **Test connection** to test the unsaved draft in memory, then click **Save**.
4. Under **Defaults**, select connections for **Search and scoring** and **Review writing** (search scoring and review drafting can use separate model connections).

*(On PaperSeek online under **PaperSeek Service**, model endpoints and keys are managed by the platform.)*

### New connections and key reuse

| Type | Initial provider | Model or parameter |
| --- | --- | --- |
| LLM | OpenAI | `gpt-6-luna` |
| Embedding | OpenAI | `text-embedding-3-small` |
| Rerank | SiliconFlow | `BAAI/bge-reranker-v2-m3` |
| Decision | OpenRouter | `typesafe/jev-1.16` |
| Search | Tavily | `search_depth=basic` |

These presets apply to new connections. Existing connections and PaperSeek Service defaults stay unchanged. Select **Fetch list** where available or enter the model ID manually.

Choose **Key source** to reuse a connection on the same provider’s official endpoints. The new connection stores a reference and picks up key rotations. Change the reference before deleting the original. Custom endpoints require separate credentials.

Ollama supports local LLM, Embedding and Decision connections. Custom Decision endpoints use the System One protocol. Hosted connections require publicly reachable endpoints.

### API protocols and Base URLs

When configuring a **Custom** connection or editing **Advanced** options, match **API type** and **Base URL** to your provider's API specification:

| API type | Config value | Appended path | Example Base URL |
| --- | --- | --- | --- |
| **OpenAI Chat Completions** | `openai_chat` | `/chat/completions` | `https://api.deepseek.com` or `https://openrouter.ai/api/v1` |
| **OpenAI Responses** | `openai_responses` | `/responses` | `https://api.openai.com/v1` |
| **Anthropic Messages** | `anthropic_messages` | `/v1/messages` | `https://api.anthropic.com` |

- **Base URL formatting:** Enter the API root prefix (commonly ending in `/v1`, or the host root for Anthropic) without appending `/chat/completions`, `/responses`, or `/v1/messages`. Exclude query parameters (`?...`), fragments (`#...`), and embedded `user:pass@` credentials from the Base URL.
- **Updating saved keys:** When editing an existing connection, leaving **API key** empty preserves the stored key only if both the provider and Base URL remain unchanged. Modifying either clears the previous key so credentials remain scoped to their original endpoint.

## 2. Local model servers (Ollama, vLLM, LM Studio)

Community supports local and LAN-hosted model servers:

- **Ollama on the same machine:** Select the **Ollama** preset (`http://127.0.0.1:11434/v1`, protocol `openai_chat`), enter an installed model tag (such as `qwen3:8b`), and leave **API key** empty. Connection probes use a 10-second connect timeout and a 180-second read timeout to accommodate initial model loading.
- **PaperSeek in Docker Compose + Ollama on the host:** Set **Base URL** to `http://host.docker.internal:11434/v1` (or a container service name such as `http://ollama:11434/v1` on a shared Docker network), and ensure Ollama listens on non-loopback interfaces (`OLLAMA_HOST=0.0.0.0`) when required.
- **vLLM / LM Studio / SGLang:** Choose **Custom**, set **API type** to `openai_chat`, enter your server's `/v1` Base URL (for example `http://127.0.0.1:8000/v1`), and provide an API key if authentication is enabled.

::: info Online endpoint policy
On `paperseek.app`, connections configured under **Your own key** accept public endpoints only; loopback (`127.0.0.1`, `localhost`) and private network addresses are blocked for SSRF protection. Use Community to connect local or intranet model servers.
:::

## 3. Candidate pre-ranking {#preliminary-ranking}

Multi-lane retrieval and citation expansion can collect hundreds or thousands of candidate papers. Pre-ranking orders that pool and selects the top subset sent to the main LLM for detailed relevance scoring:

| Pre-ranking mode | Mechanism | Additional connection | Typical use case |
| --- | --- | --- | --- |
| **Local fusion** *(Default)* | Combines lexical BM25/term coverage, local hashed semantic vectors, citation/recency signals, and multi-lane RRF | **None** | Default choice requiring no external ranking API or extra network round-trips |
| **Embedding + Rerank** | Computes dense vector similarity via an Embedding API, with optional cross-encoder Reranker refinement | **Embedding** *(Reranker optional)* | Useful when dense semantic retrieval is desired and Embedding/Rerank APIs are available (OpenAI, SiliconFlow, DashScope, NVIDIA, OpenRouter, etc.) |
| **Decision** | Applies local fusion first, then evaluates up to 2× the final LLM candidate budget with a fast decision model | **Decision** (e.g., TypeSafe `jev-1.16.0` or SiliconFlow `SemIf`) | Suitable for larger `Deep` / `Exhaustive` budgets to pre-filter candidates prior to main LLM scoring |

### Configuring Decision (Jev) or Embedding + Rerank

1. Open **Settings → Model APIs → Add connection**.
2. Set **Type** to **Decision** (for TypeSafe `jev-1.16.0` or SiliconFlow `SemIf`), or add an **Embedding** connection (and optional **Reranker** connection).
3. Save the connection, then select the pre-ranking mode under **Defaults → Candidate pre-ranking** (or per search under **More options**).

If an optional Embedding, Rerank, or Decision request fails during a run, PaperSeek retains local fusion ordering and displays a warning notice on the results page so the search still completes. For diagnosing 401, 404, or 429 provider errors, see [Troubleshooting](../reference/troubleshooting.md).
