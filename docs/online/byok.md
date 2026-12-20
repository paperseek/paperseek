# Use your own keys

Select **Your own key** on [paperseek.app](https://paperseek.app/) to run tasks using your own model and data-source API keys instead of PaperSeek Service. Tasks executed under your own keys consume **0 PaperSeek credits**, with usage billed directly by your configured providers.

## Configuration steps

1. Open the account menu at the bottom-left of the sidebar and select **Your own key**.
2. Navigate to **Settings → Model service → Add connection**, select a provider and model, enter your API key, optionally test connectivity, and click **Save** (see [Models & ranking](../guide/models.md) for provider presets and protocol specifications).
3. Navigate to **Settings → Data sources** and configure keys for the databases you plan to query:
   - **No key required:** **arXiv**, **Crossref**, **DataCite**, and **PaperHub** (top CS conferences) work without a data-source key.
   - **Key required in online BYOK:** Save your own key for **OpenAlex** ([free key](https://openalex.org/settings/api)), **PubMed** ([free NCBI key](https://www.ncbi.nlm.nih.gov/books/NBK25497/)), **Semantic Scholar**, **Google Scholar (Serper)**, **Web of Science**, or **Wanfang Data**.

::: info Separate credentials
Model API keys and scholarly database API keys are issued by their respective providers — an LLM key authenticates query planning and scoring, while a database key authenticates literature queries.
:::

## Public endpoint requirement

Because requests on `paperseek.app` originate from PaperSeek's servers, **Your own key** accepts **public HTTP/HTTPS provider endpoints** only; `localhost`, `127.0.0.1`, and private network addresses are rejected. To connect local Ollama, vLLM, or intranet model servers, deploy the self-hosted [Community edition](../self-hosting/index.md).

## Related guides

- [Data & privacy](privacy.md) — how saved keys are encrypted on the server and how temporary signed-out searches operate.
- [Service & credits](credits.md) — using PaperSeek-managed models with daily credits.
