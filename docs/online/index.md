# PaperSeek online

Open [paperseek.app](https://paperseek.app/) to run the full PaperSeek workspace in your browser — search, results, bibliometrics, citation maps, and experimental literature reviews — without installing anything locally. PaperSeek online is currently in public beta.

First time using it? Start with [Run your first search online](../get-started/online.md).

## Two ways to run tasks online

You can switch modes anytime from the account menu at the bottom of the left sidebar or in **Settings → Model service**:

| | PaperSeek Service *(Default)* | Your own key (BYOK) |
| --- | --- | --- |
| **Models** | Built-in models managed by PaperSeek | Your own saved LLM, Embedding, Rerank, or System One connections |
| **Data-source keys** | Managed for standard databases *(bring your own key for WoS or Wanfang)* | Your own keys in **Settings → Data sources** *(arXiv, Crossref, and PaperHub need no key)* |
| **Credits** | Uses free daily credits (20/day in public beta) | Uses 0 credits — billed directly by your own API providers |
| **Account** | Sign-in required | Sign-in required to save history; one-off temporary searches work signed out |

Explore the online guides:

- [Service & credits](credits.md) — daily credit allowance, per-task costs, and automatic refunds on failed or cancelled runs.
- [Your own keys](byok.md) — connecting your own LLM and scholarly database API keys.
- [Your account](account.md) — email and OAuth sign-in, linked accounts, and clearing keys or history.
- [Data & privacy](privacy.md) — how saved keys are encrypted, plus how signed-out temporary searches work.

## When your task is queued {#when-your-task-is-queued}

To keep upstream databases responsive for everyone, the site bounds how many tasks run at once. If capacity is busy, your search or review displays its queue position and starts automatically as soon as a slot opens — no need to resubmit. Clicking **Leave queue** while waiting cancels the task immediately and returns any deducted credits.

## Related guides

- [Search the literature](../guide/search.md) — framing questions, choosing budgets, and following progress stages.
- [Troubleshooting](../reference/troubleshooting.md) — fixing common API errors, queue delays, and sign-in issues.
