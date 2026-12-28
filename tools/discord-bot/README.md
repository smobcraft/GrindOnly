# Discord feedback bot

The bot is a maintainer-operated tool for collecting public GitHub issues. It does not run code or create pull requests from issues. Feature and maintenance PRs are opened manually; the push-triggered PR-creation workflow has been removed. The release workflow may create a version-metadata PR after publishing a release. Autonomous issue-to-PR work remains deferred.

## Run the bot

Use the already-created virtual environment from PowerShell in this directory:

```powershell
.\.venv\Scripts\python.exe bot.py
```

Or run `start-bot.cmd`. The launcher uses the existing virtual environment and keeps the process in the bot directory. Do not create a new environment or install global dependencies for routine operation.

After updating the bot, refresh its virtual environment if `requirements.txt` changed:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

GitHub API requests validate TLS using the operating system's native certificate store; certificate verification is not disabled.

To start the bot automatically when you sign in to Windows, run `.\install-login-startup.ps1` from this directory. It installs a shortcut in your user Startup folder, requires no administrator rights, and stores no Windows password. The bot runs as your user and uses the existing `.env`, virtual environment, database, and logs in this folder. Remove the shortcut with `.\install-login-startup.ps1 -Unregister`.

The command stays in the foreground while the bot runs; that is expected. Startup logs report state initialization, slash-command synchronization, and `Discord client is ready.` Use `/health` in the configured feedback channel to confirm the bot responds. If startup stops at a particular stage or reports an error, inspect the latest sanitized messages in `logs/bot.log`. Press Ctrl+C to stop it cleanly.

The local `.env` must define `DISCORD_TOKEN`, `GITHUB_TOKEN`, `DISCORD_GUILD_ID`, and `DISCORD_FEEDBACK_CHANNEL_ID`. Use a fine-grained GitHub token restricted to `smobcraft/GrindOnly`, with only the permissions needed by the enabled commands. Never commit `.env` or share credential values. The bot needs the Discord `bot` and `applications.commands` scopes; privileged intents are not required. Commands are guild-scoped and restricted to the configured feedback channel.

## Feedback and privacy

Commands include `/bug`, `/suggest`, `/feedback`, `/latest`, `/status`, `/health`, and `/help`. A user can also right-click their own message in the configured channel and select **Submit my message as feedback**. The resulting modal is an editable public-issue preview; nothing is sent to GitHub until the user confirms.

The context menu includes PNG, JPEG, GIF, and WebP image attachments as Markdown image links to Discord's CDN. These links are not copied to durable storage and may expire or stop working. Other attachment types are excluded. The issue is public, so submit only information and images that are safe to publish. The text/image preview is editable before submission.

Issue text and attachments are untrusted input. The maintainer reviews issues manually. `/approve` records exact-ID maintainer approval for an issue revision and applies the `ai-ready` label, but does not start automated development or authorize an agent to create a PR. Any future Phase 04 worker must independently verify approval provenance and issue-content integrity.

The bot stores submission deduplication, approvals, polling cursors, and notification state in a local SQLite database. The default is `data/grindonly-bot.sqlite3`; set `BOT_DATABASE_PATH` to override it. Keep the database local and back it up according to the maintainer's policy. Rotating logs are stored under `logs/`; configured credentials are redacted. Do not share logs or database files publicly.

Issue-status notifications and stable-release announcements are polled every `POLL_INTERVAL_SECONDS` (default 300) only after the GitHub API confirms that the repository is public. Issue notifications use a silent first-run baseline. On its first release poll, the bot announces the latest published stable release once and baselines older releases; subsequent new stable releases are deduplicated in SQLite. Announcements include up to two brief descriptions extracted from the release notes (capped at 240 characters, with links and author attributions removed), the version, and a direct link to that version's `GrindOnly.zip`. They are sent through the existing Discord client to `DISCORD_UPDATES_CHANNEL_ID` or the feedback-channel fallback, restricted to the configured server with mentions suppressed. No webhook secret, public endpoint, or tunnel is needed. The bot must be running; if it is offline during publication, the next poll after it starts will detect the release. A one-time startup migration marks legacy pending release messages as superseded while preserving the records; the current latest stable release is eligible for a single announcement. Delivery is at-least-once, so a process interruption after Discord accepts a message but before SQLite acknowledgement can result in a duplicate.
