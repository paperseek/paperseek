# Run your first search online

Go from a research question to a ranked reading list on [paperseek.app](https://paperseek.app/) in your browser — no installation required, and about five minutes end to end.

Prefer to keep everything on your own machine? [Run PaperSeek locally](local.md) instead.

## Before you start

- **Email address:** Creating a free account gives you **20 free credits every day** during the public beta (a search costs **1 credit**; see [Service & credits](../online/credits.md)).
- **Just testing with your own API key?** You can also run a one-off temporary search without signing in — see [Search without signing in](../online/privacy.md#search-without-signing-in). Sign in first if you want your search saved to history.

## 1. Sign in

Open [paperseek.app](https://paperseek.app/), click **Not signed in** at the bottom of the left sidebar, and choose **Sign in or create an account**. You can register with an email verification code and password, or sign in via GitHub, Hugging Face, or ModelScope when offered. See [Your account](../online/account.md) for account options.

## 2. Ask your question

Once signed in, **PaperSeek Service** is active by default — models and standard data-source connections are managed for you using your daily credits.

1. Select **Search** in the left sidebar.
2. Keep the data source on **OpenAlex** and the search budget on **Auto**.
3. Type a clear research question, for example:

   > How does open-source software obtain funding for long-term maintenance?

4. Click **Start search** (or press **Ctrl+Enter** / **⌘+Enter**). The form shows the credit cost (1 credit) and your remaining daily balance before submitting.

## 3. Follow the run

On the **Progress** tab, PaperSeek walks through four stages: planning queries from your question, refining queries against OpenAlex, retrieving and scoring candidates, and finalizing results. You can click **Stop** in the toolbar at any time if you want to cancel and adjust your question. For details on stages and budgets, see [Search the literature](../guide/search.md).

## 4. Read and export results

Switch to **Results** once the search finishes:

- Inspect each paper's abstract, relevance score, **Why it ranks** summary, journal/conference badges, and link to the original record.
- Export all or selected papers as **BibTeX**, **RIS**, **CSV**, or **JSON**.
- Reopen past runs anytime from **Search history** in the sidebar, launch a **Bibliometrics** analysis over the retrieved candidate pool, or select 2–256 papers with abstracts to start an [experimental review](../guide/reviews.md).

## Next steps

- [Search the literature](../guide/search.md) — tips for writing effective questions, choosing budgets, and filtering fields.
- [Your own keys](../online/byok.md) — connect your own LLM and data-source API keys to run tasks without spending credits.
- [Service & credits](../online/credits.md) — credit costs, automatic refunds on failed/cancelled runs, and daily refills.
