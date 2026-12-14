# Run your first search locally

Get PaperSeek Community running on your computer, connect an LLM, and turn a research question into a ranked reading list in about five minutes.

Prefer not to install anything? [Run your first search online](online.md). Prefer containers? Jump to [Docker Compose setup](../self-hosting/index.md#docker-compose).

## 1. Install PaperSeek

Requires **Python 3.12 or newer**. Installing inside a dedicated virtual environment keeps dependencies clean:

::: code-group
~~~bash [macOS / Linux]
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "paperseek==1.0.0"
~~~
~~~powershell [Windows PowerShell]
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "paperseek==1.0.0"
~~~
:::

The published package already includes the built Web UI — you do not need Node.js unless you are developing frontend code from a repository checkout (see [Contributing](../developers/contributing.md)).

## 2. Start the local workspace

~~~bash
paperseek serve
~~~

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)** in your browser and keep the terminal window open while you work.

## 3. Add a model connection

PaperSeek needs one language-model (LLM) connection to plan queries and score papers:

1. Click **Settings** (`设置`) at the bottom of the left sidebar to open **Model APIs**.
2. Click **Add connection**, keep the type on **LLM**, and choose your **Provider** and **Model**:
   - Built-in presets cover **OpenAI**, **Anthropic**, **Google**, **DeepSeek**, **OpenRouter**, **DashScope**, **SiliconFlow**, **Moonshot**, **Zhipu**, **NVIDIA**, **ModelScope**, local **Ollama** (`http://127.0.0.1:11434/v1`, key optional), and **Custom** OpenAI-compatible endpoints.
   - If you use a **Custom** endpoint, check both the **Base URL** (typically ending in `/v1`) and **API type** under **Advanced** (`openai_chat` for standard OpenAI-compatible `/chat/completions`, `openai_responses` for OpenAI `/responses`, or `anthropic_messages` for Claude `/v1/messages`).
3. Enter your **API key**, optionally click **Test connection** to verify it responds, and click **Save**.
4. Confirm your saved connection is selected under **Defaults → Search and scoring**.

## 4. Run your first search

Click **Search** in the left sidebar to open a new search:

1. **Pick a data source:** **OpenAlex**, **arXiv**, **Crossref**, **PaperHub** (top CS conferences), **NSSD**, and **Chinese Medical Journals** all work right away without a data-source key.
   - *Tip:* OpenAlex is the best all-around starting point and supports citation expansion. If you have a free [OpenAlex API key](https://openalex.org/settings/api), you can save it anytime under **Settings → Data sources → OpenAlex → Configure** to avoid shared rate limits.
2. **Keep Search budget on `Auto`** for your first run (PaperSeek picks an appropriate budget from question complexity).
3. **Enter a concrete research question**, for example:

   > How does open-source software obtain funding for long-term maintenance?

4. Click **Start search** (or press **Ctrl+Enter** / **⌘+Enter**). You can watch query planning, iterations, retrieval, and LLM scoring live on the **Progress** tab.

## 5. Explore and export results

When the run finishes, switch to the **Results** tab:

- Read abstracts, relevance scores, and **Why it ranks** explanations, or filter by score, metadata availability, journal tier (CAS / JCR / CCF / PKU Core / CSSCI), and conference acceptance.
- Click **Export all** (or tick specific papers and click **Export selected**) to download **BibTeX**, **RIS** (for Zotero / EndNote), **CSV**, or **JSON**.
- Click **Bibliometrics** in the toolbar to analyze publication trends and keyword/coupling networks across the entire retrieved candidate pool, or tick 2–256 papers with abstracts and click **Create review** to draft an [abstract-based review](../guide/reviews.md).

All searches, analyses, and reviews are saved automatically in `~/.paperseek/` and stay available under each module's history list in the sidebar.

## Need a quick health check?

If the server fails to start or you are configuring environment variables for CLI/MCP use, run the offline diagnostics command:

~~~bash
paperseek doctor --json
~~~

For HTTP 401/404/429 errors, network proxy setup, or slow searches, check [Troubleshooting](../reference/troubleshooting.md).

## Next steps

- [Models & ranking](../guide/models.md) — provider presets, Ollama tips, and optional Embedding + Rerank or Jev pre-ranking.
- [Data sources](../guide/sources.md) — compare all 11 databases, get free API keys, and configure proxies.
- [Self-hosting](../self-hosting/index.md) — Docker Compose, LAN / reverse-proxy access, and backups.
