# Data & privacy

This page describes how [paperseek.app](https://paperseek.app/) handles saved API keys, temporary signed-out searches, and account history.

## Saved API keys

- **Encryption at rest:** Model connections and data-source keys saved in **Settings** are encrypted on the PaperSeek server and decrypted solely when executing tasks submitted by your account.
- **Masked display:** Plaintext keys are never returned to the browser after saving; Settings displays only the final four characters for identification.
- **Credential deletion:** Remove all saved connections and source keys at any time via **Settings → User → Clear keys** (see [Your account](account.md)).

## Search without signing in {#search-without-signing-in}

You can run an exploratory one-off search on `paperseek.app` without creating an account:

1. Open [paperseek.app](https://paperseek.app/) while signed out.
2. Select a model provider and model directly in the search form, enter your LLM API key (plus a data-source key if required by the selected source), and submit the search.

- **In-memory credential lifetime:** Keys entered for a signed-out search remain in server memory only for the duration of that run and are never persisted to disk, the database, or browser storage.
- **Temporary session results:** Results are held in server memory — reloading the current tab works while the session remains active, but closing the tab, session expiration, or a server restart clears the run.
- **Saving research records:** Sign in **before** submitting a search if you want to retain it — temporary runs are not imported into account history upon signing in afterwards, and **Bibliometrics**, **Reviews**, **Settings**, and saved **History** require an authenticated account.

## Account history

When signed in, searches, bibliometric analyses, and review projects are stored under your account so they can be reopened and exported across devices. To delete all stored records permanently, use **Settings → User → Clear history** (active tasks are stopped first; credit usage logs remain unchanged).

To keep all queries, database records, and credentials exclusively on your own hardware, deploy the self-hosted [Community edition](../self-hosting/index.md).
