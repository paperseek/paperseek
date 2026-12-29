# Run your first search online

Complete a first literature search in the browser on [paperseek.app](https://paperseek.app/) without local installation.

> To deploy PaperSeek on your own hardware instead, see [Run your first search locally](local.md).

## Prerequisites

- **Account registration:** Registering with an email address grants **20 free credits per day** during the public beta (a search uses **1 credit**; see [Service & credits](../online/credits.md)).
- **Temporary signed-out search:** You can also run a single temporary search without signing in by supplying your own API key — see [Search without signing in](../online/privacy.md#search-without-signing-in). Sign in before starting a search if you want the results saved to history.

## 1. Sign in

Open [paperseek.app](https://paperseek.app/), click **Not signed in** at the bottom of the left sidebar, and select **Sign in or create an account**. Complete email verification and set a password, or sign in via GitHub, Hugging Face, or ModelScope when available. For account management details, see [Your account](../online/account.md).

## 2. Submit a research question

After signing in, **PaperSeek Service** is enabled by default — model endpoints and standard data-source credentials are managed automatically using daily credits.

1. Select **Search** in the left sidebar.
2. Keep the default data source **OpenAlex** and keep **Search budget** set to **Auto**.
3. Enter a specific research question, for example:

   > How does open-source software obtain funding for long-term maintenance?

4. Click **Start search** (or press **Ctrl+Enter** / **⌘+Enter**). The submission bar displays the credit cost (`1 credit`) and your remaining daily balance.

## 3. Monitor execution

On the **Progress** tab, PaperSeek executes four stages: query planning, iterative query refinement, candidate retrieval and relevance scoring, and result preparation. You can click **Stop** in the toolbar at any point to cancel execution. Stage details and budget levels are documented in [Search the literature](../guide/search.md).

## 4. Inspect and export results

Switch to the **Results** tab once execution completes:

- Review each paper's abstract, relevance score, **Why it ranks** explanation, venue badges, and link to the source record.
- Export full or selected results as **BibTeX**, **RIS**, **CSV**, or **JSON**.
- Reopen saved runs from **Search history** in the sidebar, start a [bibliometric analysis](../guide/bibliometrics.md) over the retrieved candidate pool, or select 2–256 papers with abstracts to create an [experimental review](../guide/reviews.md).

## Next steps

- [Search the literature](../guide/search.md) — question formulation, search budgets, and field filters.
- [Reference Verification](../guide/verification.md) — batch-check pasted citations or spreadsheets and export verified BibTeX, CSV, or JSON reports.
- [Your own keys](../online/byok.md) — configure your own LLM and data-source API keys to run tasks without spending credits.
- [Service & credits](../online/credits.md) — credit rates, refunds on failed or cancelled tasks, and daily refill rules.
