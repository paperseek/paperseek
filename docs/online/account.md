# Your account

An account on [paperseek.app](https://paperseek.app/) stores your search history, reference verifications, bibliometric analyses, review projects, saved API keys, and daily credits across browser sessions. *(Self-hosted Community installations operate locally and do not use a PaperSeek account.)*

## Register an account

1. Click **Not signed in** at the bottom-left of the sidebar and select **Create account**.
2. Enter your email address and request an eight-digit verification code.
3. Enter the verification code received by email and set a password (minimum 8 characters, following any validation rules displayed in the form).

## Sign in and link providers

Supported sign-in methods:

- **Email and password**
- **Email and one-time verification code**
- **GitHub, Hugging Face, or ModelScope** OAuth when enabled in the sign-in dialog

::: info Multiple sign-in methods
Accounts are identified by email address; two distinct email addresses maintain separate workspaces and histories. After signing in, you can link or unlink GitHub, Hugging Face, and ModelScope under **Settings → General → Sign-in methods** so all methods resolve to the same account.
:::

## Account settings (`Settings → General`)

Open **Account & credits** from the bottom-left account menu (or navigate to **Settings → General**):

- **Account:** Displays your registered email address and masked account ID (use **Show** or **Copy** when providing your account ID to support).
- **Credits:** Displays remaining daily credits, the scheduled refill time, and per-task credit rates — see [Service & credits](credits.md).
- **Sign-in methods:** Link or unlink GitHub, Hugging Face, and ModelScope, or configure a password for an OAuth-created account. Unlinking an OAuth provider retains all saved workspace history.
- **Data management:**
  - **Clear keys:** Removes all model connections and data-source keys saved to your account. Enter `clear saved keys` to confirm. Tasks already submitted continue unaffected.
  - **Clear history:** Stops active tasks and removes all searches, reference verifications, bibliometric analyses, reviews, and export files from your workspace. Enter `clear` to confirm. This action cannot be undone. Credit usage logs remain unchanged. See [Data & privacy](privacy.md) for details on backups.

Signing out of the browser leaves any already-running background tasks executing on the server.

## Email or password problems {#email-or-password-problems}

- **Verification email delayed or missing:** Check your spam/junk folder and confirm the spelling of your email address. If multiple codes were requested, enter the **most recent** eight-digit code (subsequent requests invalidate earlier codes).
- **Password recovery:** Select **Email code** in the sign-in dialog to authenticate with a one-time verification code, then set or update your password under **Settings → General** if needed.
- **Credential security:** Never send your password, email verification code, or API keys to anyone, including support; support requests require only your account ID and task ID. For additional diagnostics, see [Troubleshooting](../reference/troubleshooting.md).
