# Service & credits

**PaperSeek Service** is the default execution mode after signing in on [paperseek.app](https://paperseek.app/): PaperSeek manages the language models and standard scholarly database credentials, and tasks draw from your daily credit allowance rather than your own provider accounts.

## Using PaperSeek Service

1. Sign in to [paperseek.app](https://paperseek.app/) — **PaperSeek Service** is active by default.
2. Enter a research question, select a data source, and choose a search budget.
3. Click **Start search**. The submission bar displays the task's credit cost and your remaining daily balance.

- **Models & pre-ranking:** Under **Settings → Model service**, choose models separately for **Search & scoring**, **Review writing**, and **Verification** (including an optional search service for web verification). Their defaults may differ. Expand **More models** to see the remaining options. You can also adjust pre-ranking here.
- **Web of Science and Wanfang Data:** Save your Web of Science API key or Wanfang AppKey under **Settings → Data sources**. Until you save the corresponding key, the source appears as unavailable in settings and is omitted from the search menu.

## Credit allowance and billing rules

During the public beta, every signed-in account receives **20 free credits per day**. Credits apply exclusively to **PaperSeek Service** (tasks executed under [Your own key](byok.md) consume `0` credits):

| Task | Credits | Deduction & refund rules |
| --- | --- | --- |
| **Literature search** | **1** | Deducted upon submission; refunded automatically if the task fails or is cancelled |
| **Bibliometric analysis** | **1** | Deducted when creating an analysis snapshot |
| **Reference verification** | **1 / 2 / 3** *(per batch)* | Up to 100 references per batch: **1** for basic verification, **2** total when AI assistance is used, or **3** total when web verification completes. Settled only after a source responds; upgrading within the same batch charges only the difference, and pausing, resuming, or retrying is not billed twice |
| **Literature review** | **3** *(per review)* | Charged **once** when the review's first writing job starts; regenerating the outline, writing remaining sections, and rewriting sections within the same review consume no additional credits |
| **Auto-select papers by topic** | **0** | Free selection helper during review setup |

*(Tasks that finish with partial warnings still return usable results and are not refunded.)*

Remaining credits and the daily refill timestamp appear in the sidebar footer and under **Settings → General → Today’s credits**.

## Requesting a higher credit allowance

Researchers, instructors, or teams needing a higher daily allowance during the public beta can email **[support@paperseek.app](mailto:support@paperseek.app)** with:

- Your **Account ID** (copied from **Settings → General → Account**),
- Your institution or research group, and
- A brief summary of your intended research usage.

## Related guides

- [Your own keys](byok.md) — connect your own model and database API keys to run tasks without spending credits.
- [Your account](account.md) — sign-in methods and account management.
