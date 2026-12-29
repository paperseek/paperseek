# PaperSeek online

Access [paperseek.app](https://paperseek.app/) to use the PaperSeek workspace in the browser — search, reference verification, bibliometrics, citation maps, and experimental literature reviews — without local installation. PaperSeek online is currently in public beta.

> For a guided walkthrough, start with [Run your first search online](../get-started/online.md).

## Execution modes

Switch modes at any time from the account menu at the bottom of the left sidebar or under **Settings → General → Service**.

| Dimension | PaperSeek Service *(Default)* | Your own key (BYOK) |
| --- | --- | --- |
| **Models** | Built-in models and web search routes managed by PaperSeek | User-configured LLM, Embedding, Rerank, Decision, or Search connections |
| **Data-source keys** | Managed for standard databases *(configure your own key for WoS or Wanfang)* | User-configured keys under **Settings → Data sources** *(arXiv, Crossref, DataCite, PaperHub, NSSD, and Chinese Medical Journals require no key)* |
| **Credits** | Consumes daily credits (`20/day` in public beta) | Consumes `0` credits — billed directly by your API providers |
| **Account** | Sign-in required | Sign-in required to save searches, verifications, analyses, and reviews; temporary signed-out searches are supported |

Online documentation topics:

- [Service & credits](credits.md) — daily credit allowance, per-task credit rates, and automatic refunds on failed or cancelled runs.
- [Your own keys](byok.md) — configuring your own LLM and scholarly database API keys.
- [Your account](account.md) — email and OAuth sign-in, linked accounts, and clearing saved keys or history.
- [Data & privacy](privacy.md) — server-side credential encryption and temporary signed-out search behavior.

## When your task is queued {#when-your-task-is-queued}

To maintain stable responsiveness across upstream providers, the service limits global concurrent executions. When capacity is occupied, a submitted search or review displays its queue position and starts automatically once a slot opens without requiring resubmission. Clicking **Leave queue** cancels the queued task and refunds any deducted credits.

## Related guides

- [Search the literature](../guide/search.md) — formulating questions, selecting budgets, and monitoring execution stages.
- [Troubleshooting](../reference/troubleshooting.md) — diagnosing API errors, queue waiting times, and account sign-in issues.
