# Your account

Signing in on [paperseek.app](https://paperseek.app/) keeps your search history, bibliometric analyses, review drafts, saved API keys, and daily credits tied to one workspace across browsers. *(If you run the self-hosted Community edition instead, no PaperSeek account is needed.)*

## Create an account

1. Click **Not signed in** at the bottom-left of the sidebar and select **Create account**.
2. Enter your email address and click to send a six-digit verification code.
3. Enter the code from your inbox and set a password (at least 8 characters, following any prompts shown in the form).

## Sign in and link providers

You can sign in with:

- **Email + password**
- **Email + one-time verification code** (convenient when you don't have your password handy)
- **GitHub, Hugging Face, or ModelScope** OAuth when available on the sign-in dialog

> **Tip when using multiple sign-in methods:** Accounts are matched by email address — two different emails create two separate workspaces. After signing in, you can link or unlink GitHub, Hugging Face, and ModelScope under **Settings → User → Sign-in methods** so all of them open the same account.

## Managing your account (`Settings → User`)

Open **Account & credits** from the bottom-left account menu (or go to **Settings → User**):

- **Account:** Displays your email address and masked account ID (click **Show** or **Copy** whenever you need to share your account ID with support).
- **Credits:** Shows today's remaining credits, daily refill time, and per-task credit rates — see [Service & credits](credits.md).
- **Sign-in methods:** Connect or disconnect GitHub, Hugging Face, and ModelScope, or set a password on an OAuth-created account. Unlinking a provider leaves all saved history intact.
- **Data management:**
  - **Clear keys:** Permanently removes every model connection and data-source key saved to your account (type `clear saved keys` to confirm; tasks already running continue unaffected).
  - **Clear history:** Stops any active tasks and permanently deletes all searches, bibliometric analyses, reviews, and exports (type `clear` to confirm; credit usage logs remain unchanged).

Signing out of your browser leaves any already-submitted background tasks running to completion on the server.

## Email or password problems {#email-or-password-problems}

- **Verification email hasn't arrived:** Check your spam/junk folder and double-check the spelling of your email address. If you requested a code more than once, enter the **most recent** six-digit code (newer codes invalidate earlier ones).
- **Forgot your password:** Choose **Email code** on the sign-in screen to log in right away, then update your password under **Settings → User** if needed.
- **Keep credentials private:** Never share your password, email verification code, or API keys with anyone — PaperSeek support will only ever ask for your account ID and task ID. For other issues, check [Troubleshooting](../reference/troubleshooting.md).
