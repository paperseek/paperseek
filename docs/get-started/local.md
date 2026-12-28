# Run your first search locally

Install PaperSeek Community on your machine, configure a language model connection, and execute a first literature search.

> To use PaperSeek in the browser without local installation, see [Run your first search online](online.md). For containerized deployment, see [Docker Compose](../self-hosting/index.md#docker-compose).

## 1. Install PaperSeek

Requires **Python 3.12 or newer**. Installing inside an isolated virtual environment is recommended:

::: code-group
~~~bash [macOS / Linux]
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "paperseek==1.2.0rc1"
~~~
~~~powershell [Windows PowerShell]
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "paperseek==1.2.0rc1"
~~~
:::

The published package includes the prebuilt Web UI and does not require Node.js (Node.js is required only when building frontend source from a repository checkout; see [Contributing](../developers/contributing.md)).

## 2. Start the local service

~~~bash
paperseek serve
~~~

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)** in your browser and keep the terminal process running while using the workspace.

## 3. Configure a model connection

PaperSeek requires one language-model (LLM) connection for query planning and relevance scoring:

1. Click **Settings** at the bottom of the left sidebar and select **Model service**.
2. Click **Add connection**, keep **Type** set to **LLM**, and select a **Provider** and **Model**:
   - Built-in presets include **OpenAI**, **Anthropic (Claude)**, **Google Gemini**, **DeepSeek**, **OpenRouter**, **Alibaba Cloud Model Studio (Qwen)**, **SiliconFlow**, **Moonshot AI (Kimi)**, **Z.ai / Zhipu AI (GLM)**, **Volcengine Ark / BytePlus (Doubao)**, **NVIDIA NIM**, **ModelScope**, local **Ollama** (`http://127.0.0.1:11434/v1`, API key optional), and **Custom** OpenAI-compatible endpoints.
   - For dual-region providers (Kimi, Alibaba Model Studio, Z.ai / Zhipu, SiliconFlow, and Volcengine / BytePlus), verify that the **Site** toggle (**International** or **China**) matches the console where your API key was created.
   - For a **Custom** endpoint, expand **Advanced** to verify the **Base URL** (typically ending in `/v1`) and **API type** (`openai_chat` for OpenAI-compatible `/chat/completions`, `openai_responses` for OpenAI `/responses`, or `anthropic_messages` for Claude `/v1/messages`).
3. Enter your **API key** (use the **Get a key** link beneath the input if needed), optionally click **Test connection**, and click **Save**.
4. Confirm the saved connection is selected under **Defaults → Search → Search and scoring**.

## 4. Submit a search

Select **Search** in the left sidebar to open a new search form:

1. **Select a data source:** **OpenAlex**, **arXiv**, **Crossref**, **DataCite**, **PaperHub** (top CS conferences), **NSSD**, and **Chinese Medical Journals** work without configuring a data-source key.
2. **Set Search budget:** Keep the default **Auto** option so PaperSeek selects a budget according to question complexity.
3. **Enter a research question**, for example:

   > How does open-source software obtain funding for long-term maintenance?

4. Click **Start search** (or press **Ctrl+Enter** / **⌘+Enter**). Execution stages, query iterations, and scoring batches appear in real time on the **Progress** tab.

::: tip Tip
OpenAlex provides broad multidisciplinary coverage and supports citation expansion. For frequent searches, configure a free [OpenAlex API key](https://openalex.org/settings/api) under **Settings → Data sources → OpenAlex → Configure** to avoid shared anonymous rate limits.
:::

## 5. Inspect and export results

When execution finishes, switch to the **Results** tab:

- Review abstracts, relevance scores, and **Why it ranks** explanations, or filter by score, metadata availability, journal tier (CAS / JCR / CCF / PKU Core / CSSCI), and conference acceptance.
- Click **Export all** (or select individual papers and click **Export selected**) to download **BibTeX**, **RIS** (for Zotero or EndNote), **CSV**, or **JSON**.
- Click **Bibliometrics** in the toolbar to analyze distributions and networks across the retrieved candidate pool, or select 2–256 papers with abstracts and click **Create review** to start an [abstract-based review](../guide/reviews.md).

All searches, verifications, analyses, and reviews are persisted under `~/.paperseek/` and listed in each module's sidebar history.

## Environment diagnostics

If the service fails to start or you are configuring environment variables for CLI or MCP usage, run the offline diagnostic command:

~~~bash
paperseek doctor --json
~~~

For HTTP 401/404/429 errors, proxy configuration, or slow searches, refer to [Troubleshooting](../reference/troubleshooting.md).

## Next steps

- [Reference Verification](../guide/verification.md) — paste or upload reference lists to verify titles, authors, publication years, and DOIs.
- [Models & ranking](../guide/models.md) — dual-site provider endpoints, Ollama setup, and Embedding + Rerank or Decision pre-ranking.
- [Data sources](../guide/sources.md) — database comparison, API key links, and network proxy setup.
- [Self-hosting](../self-hosting/index.md) — Docker Compose deployment, LAN / reverse-proxy access, and backups.
