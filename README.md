# Grind Only

A local grinding analytics addon for **World of Warcraft: Forever**. Track earnings, experience, buffs and farming history, and explore potential farming targets using ForeverDB.

**Current addon version:** v1.9.0 (released). Target client interface: 16001. English loot and buff messages are assumed.

[Installation](#installation) · [Features](#features-and-how-to-use-them) · [Screenshots](#screenshots) · [Commands](#commands) · [Feedback](#feedback-and-development)

![Version](https://img.shields.io/badge/version-1.9.0-blue) ![Client](https://img.shields.io/badge/client-WoW%20Forever-gold) ![Status](https://img.shields.io/badge/status-development-orange)

## Grind smarter

Track your gold and XP in real time, compare farming locations, discover mob drops and keep your buffs active — all inside the game.

![Live performance dashboard](docs/images/dashboard.png)

*Live dashboard from an earlier development build. Left-click the minimap icon to toggle it.*

## Installation

1. Close WoW Forever.
2. Before a stable release is published, download the repository ZIP from GitHub and use the inner `GrindOnly` folder. After a stable release is published, use [GrindOnly.zip from the latest release](https://github.com/smobcraft/GrindOnly/releases/latest/download/GrindOnly.zip).
3. Copy that folder into `World of Warcraft/_forever_/Interface/AddOns/` so `AddOns/GrindOnly/GrindOnly.toc` exists. Do not nest it twice.
4. For database features, download [ForeverDB by Fatedfr](https://www.curseforge.com/wow/addons/forever-db) separately. Extract its supplied addon folders into the same AddOns directory; enable ForeverDB on the character selection AddOns screen. The inspected reference version is 2026.11.23.41. The core tracker does not require it.
5. Restart WoW, enable Grind Only, log in and left-click the Grind Only coin icon on your minimap (or type `/wgf show`) to open the dashboard. Right-click the icon or type `/wgf stats` for analytics.

For upgrades, close the game and replace only the addon folder. Keep `WTF/Account/<account>/SavedVariables/GrindOnly.lua` and its backup. Never copy personal SavedVariables into this repository.

test
## Features and how to use them

| Feature | How to use |
| --- | --- |
| Live dashboard | Left-click the Grind Only minimap icon to toggle the dashboard, or type `/wgf show`; drag/resize the panel. Rolling 15-minute gold and XP rates, session totals, buff status, playtime-yield grade and estimated grind-focused grade. |
| Overview | `/wgf stats` → Overview for session history. |
| Mobs | Stats → Mobs; select a row for observed kills, earnings and attributed drops. |
| Loot | Stats → Loot; select an item for recorded sources; hover for native item tooltip. |
| Zones | Stats → Zones; select a zone to drill into subzones and compare rates. Historical XP may be estimated. |
| Spots | Stats → Spots or `/wgf spots` for observed farming locations; click **Find spots** on the main panel for level-matched estimates. Suggestions exclude non-normal-rank/titled NPCs and obvious unique-name patterns, require at least four nearby mapped spawns, and check recorded respawn times against estimated supply. Click a suggestion to see its grouped X markers on the map. |
| Trends | Stats → Trends; choose Day, Week or Month. |
| Notable | Stats → Notable; switch value/rarity sorting. |
| Combat | Stats → Combat for approximate target timing and gaps. |
| Efficiency | Stats → Efficiency or `/wgf eff`; compare playtime yields with comparable history and view the separate estimated grind grade. |
| Buffs | Stats → Buffs or `/wgf buffs`; configure tracked and custom buffs. |
| Explorer | Stats → Explorer; search by name or ID, select category, click results and page through details. Items, NPCs, quests, objects, zones and personal history. |
| Mob Atlas | `/goatlas <mob name>` to search; `/goatlas map` for map pins. Pins are off by default; middle-click the minimap button or use the world-map checkbox to toggle them. Use level filters to narrow map pins. |
| Notable loot | Hover a living NPC; native tooltip shows up to five selected drops when supported. |
| Predictive grinding | Hover a living NPC; estimated gold/hr and XP/hr. `/goatlas prediction detail` reveals assumptions and per-kill rates. |

## Screenshots

These are actual in-game screenshots from development builds; the current interface may differ slightly.

### Historical analytics

Review lifetime earnings and compare recent sessions.

![Historical earnings and session chart](docs/images/history.png)

### Zone profitability

Compare farming locations and drill down into subzones.

![Zone profitability table](docs/images/zones.png)

### Mob Atlas

Search mobs and explore their known locations with ForeverDB.

| Mob Atlas search | World map pins |
| --- | --- |
| ![Mob Atlas search panel](docs/images/mob-atlas.png) | ![Mob locations on the world map](docs/images/map-pins.png) |

Explorer and predictive tooltip screenshots will be added when current captures are available.

## Commands

`/wgf` and `/grindonly` are aliases. No argument toggles the dashboard. Subcommands: `show`, `hide`, `stats`, `buffs`, `spots`, `eff` (or `efficiency`), `mob <row number>`, `reset` (starts a new session, not a history wipe), `debug` (cast diagnostics).

The separate Discord feedback bot accepts reports through commands and an own-message context menu with an editable preview. Supported image attachments are linked from Discord and may expire. `/approve <issue number>` records a content-revision approval and adds an `ai-ready` label; it does not authorize automated code execution. A maintainer prompt can authorize the assistant to implement a scoped change and prepare a descriptive PR; there is no issue-triggered autonomous coding workflow. See [contribution and release steps](CONTRIBUTING.md). The bot running on the maintainer's PC polls published stable releases with issue-status notifications every `POLL_INTERVAL_SECONDS` (default 300) and posts a brief sanitized description from the release notes, version, and direct versioned ZIP link through its configured Discord channel. Its first release poll announces the latest stable release once and baselines older releases. The bot must be running; if it is offline during publication, it catches up on a later poll. No incoming-webhook secret, public endpoint, or tunnel is required. The GitHub Actions release workflow publishes the addon and handles version metadata only. Release metadata PRs are created automatically only when the repository allows GitHub Actions to create pull requests; otherwise, the release workflow leaves a version-sync branch and reports a manual PR link. Release notes use GitHub's generated notes; maintainers can apply the `release-feature` or `release-bugfix` label to categorize a PR. This is not issue-to-PR code generation. See [bot setup and security details](tools/discord-bot/README.md).

`/goatlas` opens the atlas; `/goatlas <name>` searches; `/goatlas map` opens the map; middle-click the minimap button or use the world-map checkbox to toggle persisted map pins (off by default); `/goatlas level <min> <max>` filters map levels; `/goatlas tooltip on|off|toggle` controls notable loot; `/goatlas prediction on|off|detail|compact` controls forecasts; `/goatlas debug` prints database/map/hook diagnostics.

## Understanding the numbers

Gold is looted coin plus vendor sell value, not auction-house profit. Mailbox rewards and loot reported for other party members are excluded; personal non-grinding loot from chat may still count. XP tracking measures character XP changes, including quests. The playtime-yield grade divides rewards by all elapsed addon session time, so travel, dungeons and idle time count. The separate grind estimate counts time while a hostile NPC target is observed during combat, plus a two-minute grace after the last qualifying observation; dungeon mobs count when observed. It is not actual combat uptime: it may include nearby non-grind rewards during that grace and miss untargeted/AoE activity. Its baseline needs three comparable new sessions with at least five active minutes each; older history is not backfilled. Predictions and spot suggestions use historical session throughput, database loot probabilities and a provisional solo XP formula with a rested-pool cap. Spot suggestions require at least four spawn records within adjacent 5%-of-map cells and use recorded respawn times, when present, to screen for enough estimated spawn supply; missing timers are not inferred. They exclude non-normal-rank and titled NPCs, plus obvious individual-name patterns, because some ForeverDB rank labels are incomplete; other database misclassifications can still pass. They still use broad historical throughput and do not model target-specific kill speed, travel, or competition. These are estimates, not guarantees. Missing history or prices can prevent hourly forecasts. See [known issues](docs/KNOWN_ISSUES.md).

## Feedback and development

Use [GitHub Issues](https://github.com/smobcraft/GrindOnly/issues) to report bugs or suggest improvements. Include addon/client versions, steps, expected and actual behavior, and sanitized Lua errors. The maintainer reports that the Phase 03A Discord feedback bot is running and the slash commands, issue creation and issue status lookup have been verified; this session did not live-test Discord bot commands or GitHub issue operations. See [CONTRIBUTING](CONTRIBUTING.md), [roadmap](ROADMAP.md), [architecture](docs/ARCHITECTURE.md), and [Phase 03B documentation](docs/phases/PHASE-03-DISCORD.md).

All addon tracking is local to WoW SavedVariables; addon telemetry is not sent externally. The separate Discord bot is a maintainer-operated feedback workflow that explicitly posts public GitHub issues only after a user submits a feedback modal. ForeverDB is a separate project and is not bundled. This repository is licensed under GPL-3.0-only; the maintainer has confirmed rights to distribute the included source and Tactical textures. See [LICENSE](LICENSE).
