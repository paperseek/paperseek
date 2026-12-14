# Models and ranking

PaperSeek uses a **language model (LLM)** to plan search queries, score final candidate papers, and draft reviews. Before the LLM scores papers, a **candidate pre-ranking** stage narrows large retrieved pools down to the most promising subset.

## 1. Connect an LLM provider

In Community (or online under **Your own key**), open **Settings → Model APIs → Add connection** (`Settings → Model service` online):

1. Keep **Type** on **LLM** and select a **Provider**. PaperSeek includes built-in presets for:
   - **International providers:** OpenAI, Anthropic, Google Gemini, OpenRouter, NVIDIA NIM
   - **Chinese & regional providers:** DeepSeek, DashScope (Alibaba Bailian), SiliconFlow, Moonshot (Kimi), Zhipu (GLM), Volcengine (Doubao), Tencent Hunyuan, Baidu Qianfan, ModelScope, CSTCloud
   - **Self-hosted & custom:** **Ollama** (`http://127.0.0.1:11434/v1`) and **Custom**
2. Pick a suggested model from the dropdown or type any model ID your provider offers, then enter your **API key**.
3. Click **Test connection** to verify the draft in memory, then click **Save**.
4. Under **Defaults**, assign connections for **Search and scoring** and **Review writing** (you can use a fast model for search scoring and a stronger reasoning/writing model for reviews).

*(On PaperSeek online under **PaperSeek Service**, endpoints and keys are managed automatically — you simply pick from the built-in model options.)*

### Choosing the right API protocol and Base URL

If you select **Custom** or adjust **Advanced** settings, match the **API type** and **Base URL** to your provider's documentation:

| API type | Config value | Appended path | Typical Base URL format |
| --- | --- | --- | --- |
| **OpenAI Chat Completions** | `openai_chat` | `/chat/completions` | `https://api.deepseek.com` or `https://openrouter.ai/api/v1` |
| **OpenAI Responses** | `openai_responses` | `/responses` | `https://api.openai.com/v1` |
| **Anthropic Messages** | `anthropic_messages` | `/v1/messages` | `https://api.anthropic.com` |

- **Base URL tip:** Enter the root API prefix (typically ending in `/v1`, or the host root for Anthropic) — PaperSeek appends `/chat/completions`, `/responses`, or `/v1/messages` automatically. Keep query strings (`?...`), fragments (`#...`), and `user:pass@` credentials out of the Base URL.
- **Editing saved keys:** When editing an existing connection, leaving **API key** blank preserves the saved key as long as the provider and Base URL remain unchanged. Changing either clears the old key so credentials aren't accidentally sent to a different endpoint.

## 2. Running local models (Ollama, vLLM, LM Studio)

Community works smoothly with local and LAN model servers:

- **Local Ollama on the same machine:** Choose the **Ollama** provider preset (`http://127.0.0.1:11434/v1`, protocol `openai_chat`), type your pulled model tag (such as `qwen3:8b`), and leave **API key** empty. Connection tests give Ollama the same 180-second read timeout as searches so cold model loads don't time out.
- **PaperSeek in Docker Compose + Ollama on the host:** Replace `127.0.0.1` with `http://host.docker.internal:11434/v1` (or a container service name like `http://ollama:11434/v1` when both run on the same Docker network), and make sure Ollama listens beyond loopback (`OLLAMA_HOST=0.0.0.0`) if needed.
- **vLLM / LM Studio / SGLang:** Choose **Custom**, set **API type** to `openai_chat`, point **Base URL** to your server's `/v1` endpoint (for example `http://127.0.0.1:8000/v1`), and enter a token if your server enforces authentication.

*(On `paperseek.app` online, localhost and private LAN addresses are blocked for security because `127.0.0.1` would point to the cloud server rather than your computer — run Community whenever you want local endpoints.)*

## 3. Candidate pre-ranking {#preliminary-ranking}

A search can fetch hundreds or thousands of candidate papers across query lanes and citation expansion. Pre-ranking orders that full pool and selects the top subset sent to your main LLM for detailed relevance scoring:

| Pre-ranking mode | How it works | Extra connection needed? | When to choose it |
| --- | --- | --- | --- |
| **Local fusion** *(Default)* | Combines lexical BM25/term matching, local hashed semantic vectors, citation/recency signals, and multi-lane RRF | **No** | Great default for almost all users — zero extra API setup or latency |
| **Embedding + Rerank** | Embeds candidates with a dense vector model, optionally refines order with a cross-encoder Reranker | **Embedding** connection *(Reranker optional)* | Useful when your corpus uses heavy synonymy and you already have an Embedding/Rerank API (OpenAI, SiliconFlow, DashScope, NVIDIA, OpenRouter, etc.) |
| **System One decision** | Runs local fusion first, then uses a fast decision model (up to 2× the final LLM budget) to screen relevance | **System One** connection (e.g., TypeSafe `jev-latest` or SiliconFlow `SemIf`) | Helpful on large `Deep` / `Exhaustive` searches to filter out off-topic candidates before main LLM scoring |

### Setting up Jev (System One) or Embedding + Rerank

1. Go to **Settings → Model APIs → Add connection**.
2. Change **Type** from `LLM` to **System One** (for TypeSafe `jev-latest` or SiliconFlow `SemIf`), or add an **Embedding** connection (and optional **Reranker** connection).
3. Save the connection, then set **Candidate pre-ranking** under **Defaults** (or per search under **More options**).

If an optional Embedding, Rerank, or System One service times out or errors during a search, PaperSeek automatically falls back to local fusion ordering and displays a warning banner on the results so your run still completes cleanly. For diagnosing 401, 404, or 429 errors, see [Troubleshooting](../reference/troubleshooting.md).
