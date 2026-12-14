# Use your own keys

Switch to **Your own key** on [paperseek.app](https://paperseek.app/) whenever you want to choose your own model provider or keep researching after using your daily credits. Tasks run under your own API accounts and spend **0 PaperSeek credits**.

## Set up your keys

1. Open the account menu at the bottom-left of the sidebar and switch the mode to **Your own key**.
2. Go to **Settings → Model service → Add connection**, choose your LLM provider and model, paste your API key, test if needed, and click **Save** (see [Models & ranking](../guide/models.md) for provider presets and protocol tips).
3. Go to **Settings → Data sources** and add keys for the databases you plan to search:
   - **No key needed:** **arXiv**, **Crossref**, and **PaperHub** (top CS conferences) work immediately.
   - **Key required in online BYOK:** Add your own key for **OpenAlex** ([free key](https://openalex.org/settings/api)), **PubMed** ([free NCBI key](https://www.ncbi.nlm.nih.gov/books/NBK25497/)), **Semantic Scholar**, **Google Scholar (Serper)**, **Web of Science**, or **Wanfang Data**.

*(Keep in mind that LLM keys and literature-database keys come from their respective platforms — for example, an OpenAI or DeepSeek key powers query planning and scoring, while an OpenAlex key authenticates OpenAlex searches.)*

## Public model endpoints

Because requests from `paperseek.app` originate from PaperSeek's cloud servers, **Your own key** accepts **public HTTPS/HTTP provider URLs** only — `localhost`, `127.0.0.1`, and private LAN addresses are rejected. To connect local Ollama, vLLM, or intranet endpoints, run the [Community edition](../self-hosting/index.md) on your own machine.

## Related guides

- [Data & privacy](privacy.md) — how saved keys are encrypted on the server and how signed-out temporary searches work.
- [Service & credits](credits.md) — switch back anytime to PaperSeek-managed models with daily credits.
