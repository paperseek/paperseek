# Service & credits

**PaperSeek Service** is the default mode after signing in on [paperseek.app](https://paperseek.app/): PaperSeek supplies the language models and standard scholarly database connections, and tasks use your daily credits without touching your own API accounts.

## Running tasks with PaperSeek Service

1. Sign in to [paperseek.app](https://paperseek.app/) — **PaperSeek Service** is selected automatically.
2. Enter your research question, pick a data source, and choose a search budget.
3. Click **Start search**. The submit area always shows how many credits the task costs and how many you have left today.

- **Models & pre-ranking:** Searches and reviews run on PaperSeek's built-in **Default** model configuration; you can still adjust preliminary ranking preferences under **Settings → Model service**.
- **Using Web of Science or Wanfang Data:** Because Clarivate and Wanfang licenses are user-specific, save your own API key under **Settings → Model service** if you want to search those two databases while using PaperSeek Service.

## How daily credits work

During the public beta, every signed-in account receives **20 free credits per day**. Credits apply only to **PaperSeek Service** (switching to [Your own key](byok.md) uses 0 credits):

| Task | Credits | Billing & refund rules |
| --- | --- | --- |
| **Literature search** | **1** | Deducted on submission; automatically refunded if the search fails or is cancelled |
| **Bibliometric analysis** | **1** | Deducted when creating a new analysis snapshot |
| **Literature review** | **5** *(per review)* | Charged **once** on the review's first writing task — regenerating the outline, writing remaining sections, and rewriting sections within the same review are all free |
| **Auto-select papers by topic** | **0** *(free)* | Free helper step during review setup |

*(Runs that complete with partial warnings still deliver usable results and are not refunded.)*

Check your remaining balance and exact daily refill time anytime in the bottom-left sidebar or under **Settings → User**.

## Need a higher daily allowance for active research?

If you are running a course, research project, or intensive literature review during the public beta and need more daily credits, email **[support@paperseek.app](mailto:support@paperseek.app)** with:

- Your **Account ID** (copy it from **Settings → User**),
- Your university, lab, or affiliation, and
- A brief note on your research use case.

## Related guides

- [Your own keys](byok.md) — connect your own model and database API keys to run unlimited tasks without spending credits.
- [Your account](account.md) — sign-in options and account settings.
