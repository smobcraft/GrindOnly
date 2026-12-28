# Contributing

Report bugs and ideas through GitHub Issues when available. Include reproducible steps and versions; redact account names, chat, credentials and personal data. Do not upload SavedVariables. A maintainer prompt authorizes the assistant to implement that scoped change and prepare a pull request; it does not authorize merging or manually publishing a release. Use a branch, keep changes scoped, add tests, and describe in-game verification. Use the repository pull-request template and include exact validation results and limitations. See AGENTS.md.

## Prompt-driven development and releases

For each maintainer prompt, implement the requested change, run the relevant tests, update directly related documentation, and prepare a descriptive PR. For addon changes, infer the version bump from impact:

- **Patch:** bug fixes and small compatible corrections.
- **Minor:** new backwards-compatible addon features.
- **Major:** breaking behavior, saved-data, or compatibility changes.
- **No addon version bump:** documentation, tests, or workflow-only changes that do not alter the addon.

Include an addon version bump in the same PR as addon changes. When that PR is merged to `master`, the release workflow packages and publishes the bumped version. The maintainer-operated Discord bot detects the stable release through its normal GitHub polling and posts a brief sanitized summary from the release notes, version, and direct download link using its existing Discord connection (default delay: up to five minutes). The bot must be running; it will catch up when restarted. No Discord webhook secret or inbound network endpoint is used. Never merge the PR or manually publish a release unless the maintainer explicitly asks.
