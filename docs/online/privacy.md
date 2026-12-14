# Data & privacy

Here is how [paperseek.app](https://paperseek.app/) stores and protects your API keys, temporary runs, and saved research history.

## How saved API keys are protected

- **Encrypted at rest:** Model and data-source keys you save in **Settings** are encrypted on the server and used strictly to execute tasks submitted by your account.
- **Masked after saving:** Once saved, plaintext keys are never returned to the browser — Settings displays only the last four characters so you can tell keys apart.
- **One-click removal:** You can wipe all saved connections and source keys anytime under **Settings → User → Clear keys** (see [Your account](account.md)).

## Search without signing in {#search-without-signing-in}

Want to try a quick search with your own API key before creating an account?

1. Open [paperseek.app](https://paperseek.app/) while signed out.
2. Pick a provider and model directly in the search form, paste your LLM API key (plus a data-source key if your chosen database needs one), and start the search.

- **Zero key persistence:** Keys entered in a signed-out search are used for that single run in memory only — they are never written to a database or browser storage.
- **Temporary in-memory results:** While the session stays active in memory, you can refresh the tab and export results, but closing the tab, waiting for session expiry, or a server restart clears the run.
- **Want to keep your work?** Sign in **before** starting the search — temporary runs aren't imported into history if you sign in afterwards, and **Bibliometrics**, **Reviews**, **Settings**, and saved **History** all require an account.

## Your saved research history

When signed in, your searches, bibliometric analyses, and review drafts are stored under your account so you can reopen and export them across devices. To delete everything permanently, go to **Settings → User → Clear history** (active tasks are stopped first; credit accounting logs remain unchanged).

Prefer keeping every query, database record, and key strictly on your own hardware? Run the self-hosted [Community edition](../self-hosting/index.md).
