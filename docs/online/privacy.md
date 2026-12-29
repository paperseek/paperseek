# Data & privacy

This page describes how [paperseek.app](https://paperseek.app/) handles saved API keys, temporary signed-out searches, and account history.

## Saved API keys

- **Encryption at rest:** Model connections and data-source keys saved in **Settings** are encrypted on the PaperSeek server and decrypted solely when executing tasks submitted by your account.
- **Masked display:** Plaintext keys are never returned to the browser after saving; Settings displays only the final four characters for identification.
- **Credential deletion:** Remove all saved connections and source keys at any time via **Settings → General → Data management → Clear keys** (see [Your account](account.md)).

## Search without signing in {#search-without-signing-in}

You can run an exploratory one-off search on `paperseek.app` without creating an account:

1. Open [paperseek.app](https://paperseek.app/) while signed out.
2. Select a model provider and model directly in the search form, enter your LLM API key (plus a data-source key if required by the selected source), and submit the search.

- **In-memory credential lifetime:** Keys entered for a signed-out search remain in server memory only for the duration of that run and are never persisted to disk, the database, or browser storage.
- **Temporary session results:** Results are held in server memory — reloading the current tab works while the session remains active, but closing the tab, session expiration, or a server restart clears the run.
- **Saving research records:** Sign in **before** submitting a search if you want to retain it — temporary runs are not imported into account history upon signing in afterwards, and **Reference Verification**, **Bibliometrics**, **Reviews**, **Settings**, and saved **History** require an authenticated account.

## Account history

Searches, reference verifications, bibliometric analyses, and reviews created while signed in are saved to your account so you can reopen and export them across devices. The server extracts text from reference attachments. Images and some Office documents use temporary files that are removed after parsing. Signed-in searches save the excerpt (up to 8,000 characters), filename and extraction details. The selected intent model receives the excerpt. Vultr hosts the backend and stores this work in Tokyo, Japan.

**Export important work promptly and keep your own copies.** We regularly back up user data to a separate server, but we cannot guarantee against data loss or promise a full recovery. Changes made since the last backup may be lost.

Selecting **Settings → General → Data management → Clear history** stops active tasks and removes the history and export files from your workspace. Credit usage logs remain unchanged. Clearing history does not immediately erase copies in existing backups. See the [Privacy Policy](../privacy.md) for details.

To keep all queries, database records, and credentials exclusively on your own hardware, deploy the self-hosted [Community edition](../self-hosting/index.md).
