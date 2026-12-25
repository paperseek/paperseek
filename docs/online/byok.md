# Use your own keys

Select **Your own key** on [paperseek.app](https://paperseek.app/) to run tasks using your own model and data-source API keys instead of PaperSeek Service. Tasks executed under your own keys consume **0 PaperSeek credits**, with usage billed directly by your configured providers.

## Configuration steps

1. Open the account menu at the bottom-left of the sidebar (or **Settings → General → Service**) and select **Your own key**.
2. Navigate to **Settings → Model service → Add connection**, select a provider and model (for dual-region providers such as Kimi, Alibaba Model Studio, Z.ai / Zhipu, SiliconFlow, and Volcengine / BytePlus, verify that **Site** matches your API key's console), enter your API key, and click **Save** (see [Models & ranking](../guide/models.md) for regional endpoints and protocol specifications).
3. Navigate to **Settings → Data sources** and configure keys for the databases you plan to query:
   - **No key required:** **arXiv**, **Crossref**, **DataCite**, **PaperHub** (top CS conferences), **NSSD**, and **Chinese Medical Journals** work without a data-source key.
   - **Key required in online BYOK:** Save your own key for **OpenAlex** ([free key](https://openalex.org/settings/api)), **PubMed** ([free NCBI key](https://www.ncbi.nlm.nih.gov/books/NBK25497/)), **Semantic Scholar**, **Google Scholar (Serper)**, **Web of Science**, or **Wanfang Data**.

::: info Separate credentials
Model API keys and scholarly database API keys are issued by their respective providers — an LLM key authenticates query planning and scoring, while a database key authenticates literature queries.
:::

## Public endpoint requirement

Because requests on `paperseek.app` originate from PaperSeek's servers, **Your own key** accepts **public HTTP/HTTPS provider endpoints** only; `localhost`, `127.0.0.1`, and private network addresses are rejected. To connect local Ollama, vLLM, or intranet model servers, deploy the self-hosted [Community edition](../self-hosting/index.md).

## Related guides

- [Data & privacy](privacy.md) — how saved keys are encrypted on the server and how temporary signed-out searches operate.
- [Service & credits](credits.md) — using PaperSeek-managed models with daily credits.
