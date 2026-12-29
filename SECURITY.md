# Security Policy

## Supported Versions

Security fixes target the `main` branch and the latest published `1.0.x` release of `paperseek` and `paperseek-mcp`.

## Reporting a Vulnerability

Please report security vulnerabilities privately by email:

```text
support@paperseek.app
```

Please do not open public GitHub issues for security vulnerabilities, credential leaks, or account-access bugs.

## How PaperSeek Handles Credentials

- **Local encryption at rest:** When you save a model connection, data-source key, or network proxy in Community **Settings**, secret values are encrypted with AES-GCM using `credentials.master.key` next to your SQLite database (`~/.paperseek/` by default). API responses return only key status and a masked suffix.
- **Form testing behavior:** In the model connection dialog, **Test connection** tests your unsaved form draft in memory; click **Save** to persist it. In the data-source dialog, **Test connection** saves the entered key and options first so the configured source adapter can be probed.
- **Per-task credential snapshots:** Running and queued tasks keep a temporary encrypted credential snapshot (expiring after 25 hours) for execution and recovery. Using **Settings → General → Data management → Clear saved keys** removes saved connections, source keys, and proxy URLs for future tasks without breaking tasks already in flight.
- **Browser storage:** API keys are never written to `localStorage` or `sessionStorage`; browser storage holds only UI preferences such as language and sidebar state.
- **Environment files & backups:** Protect `~/.paperseek/` (database, `artifacts/`, and `credentials.master.key`) and any deployment `.env` files with restricted filesystem permissions, and keep them out of version control.
- **Publisher terms:** PaperSeek works with metadata, abstracts, and legal open-access links (such as Unpaywall and arXiv); it does not bypass paywalls, store publisher login sessions, or bulk-download restricted PDFs.
