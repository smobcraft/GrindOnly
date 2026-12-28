import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import aiohttp


BOT_DIR = Path(__file__).resolve().parents[1] / "tools" / "discord-bot"

from discord_bot_test_support import bot
from notifications import NotificationDeliveryError
from notifications import NotificationPoller
from state import BotState


def issue(number=12, state="open", labels=None, title="Example issue", updated_at=None):
    return {
        "number": number,
        "state": state,
        "state_reason": None,
        "title": title,
        "updated_at": updated_at or datetime.now(timezone.utc).isoformat(),
        "labels": [{"name": name} for name in (labels or [])],
        "html_url": f"https://github.example/issues/{number}",
    }


def stable_release(
    release_id,
    tag,
    *,
    draft=False,
    prerelease=False,
    published_at="2026-12-28T19:54:00Z",
    body=(
        "## What's Changed\n"
        "* feat: map spot recommendations and release notifications "
        "by @smobcraft in https://github.com/smobcraft/GrindOnly/pull/8\n"
        "\n**Full Changelog**: "
        "https://github.com/smobcraft/GrindOnly/compare/v1.7.0...v1.8.0"
    ),
):
    return {
        "id": release_id,
        "tag_name": tag,
        "draft": draft,
        "prerelease": prerelease,
        "published_at": published_at,
        "body": body,
    }


class TestNotificationPoller(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.state = BotState(Path(self.temp_directory.name) / "bot.sqlite3")
        self.state.initialize()
        self.addCleanup(self.temp_directory.cleanup)
        self.issues = [issue()]
        self.releases = []
        self.repo_private = False
        self.github = AsyncMock(side_effect=self.fetch_github)
        self.deliver = AsyncMock()
        self.poller = NotificationPoller(
            self.state,
            self.github,
            self.deliver,
            "smobcraft/GrindOnly",
        )

    async def fetch_github(self, method, path, **kwargs):
        if path == "":
            return {"private": self.repo_private}
        if path == "/issues":
            return self.issues
        if path == "/releases":
            return self.releases
        raise AssertionError(f"Unexpected mocked endpoint: {path}")

    async def test_first_poll_baselines_without_historical_notifications(self):
        await self.poller.poll_once()

        self.deliver.assert_not_awaited()
        self.assertEqual(self.state.get_cursor("baseline_issues"), "complete")
        self.assertIsNotNone(self.state.get_cursor("issue_updated_at"))
        self.assertIn(
            "/releases",
            [call.args[1] for call in self.github.await_args_list],
        )
        self.assertEqual(self.state.get_cursor("baseline_releases"), "complete")

    async def test_first_poll_announces_latest_stable_and_baselines_older_releases(self):
        self.releases = [
            stable_release(17, "v1.7.0", published_at="2026-12-27T19:54:00Z"),
            stable_release(18, "v1.8.0"),
        ]

        await self.poller.poll_once()

        self.assertEqual(
            [call.args[0] for call in self.deliver.await_args_list],
            [
                "Grind Only v1.8.0 is out!\n"
                "Added map spot recommendations and release notifications\n"
                "Download: <https://github.com/smobcraft/GrindOnly/"
                "releases/download/v1.8.0/GrindOnly.zip>"
            ],
        )
        connection = self.state.connect()
        try:
            seen = {
                row[0]
                for row in connection.execute(
                    "SELECT release_id FROM seen_releases"
                )
            }
        finally:
            connection.close()
        self.assertEqual(seen, {"17", "18"})

        await self.poller.poll_once()

        self.assertEqual(self.deliver.await_count, 1)

    async def test_new_stable_release_is_announced_once(self):
        self.releases = [stable_release(17, "v1.7.0")]
        await self.poller.poll_once()

        self.releases = [
            stable_release(18, "v1.8.0"),
            stable_release(17, "v1.7.0"),
        ]
        await self.poller.poll_once()
        await self.poller.poll_once()

        messages = [call.args[0] for call in self.deliver.await_args_list]
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages.count(
            "Grind Only v1.8.0 is out!\n"
            "Added map spot recommendations and release notifications\n"
            "Download: <https://github.com/smobcraft/GrindOnly/"
            "releases/download/v1.8.0/GrindOnly.zip>"
        ), 1)

    async def test_release_description_is_brief_and_omits_links_and_attributions(self):
        self.releases = [
            stable_release(
                18,
                "v1.8.0",
                body=(
                    "<!-- Generated release notes -->\n"
                    "## What's Changed\n"
                    "### Features\n"
                    "* feat: level-based spot suggestions by @smobcraft "
                    "in https://github.com/smobcraft/GrindOnly/pull/18\n"
                    "* fix: invisible map markers by @copilot "
                    "in https://github.com/smobcraft/GrindOnly/pull/19\n"
                    "* feat: this third item should be omitted\n"
                    "\n**Full Changelog**: https://example.com/changes"
                ),
            )
        ]

        await self.poller.poll_once()

        message = self.deliver.await_args.args[0]
        self.assertIn(
            "Added level-based spot suggestions; Fixed invisible map markers",
            message,
        )
        self.assertNotIn("@smobcraft", message)
        self.assertNotIn("@copilot", message)
        self.assertNotIn("pull/18", message)
        self.assertNotIn("third item", message)
        self.assertNotIn("Full Changelog", message)

    async def test_release_description_is_capped(self):
        self.releases = [
            stable_release(20, "v1.8.2", body="* feat: " + ("x" * 300))
        ]

        await self.poller.poll_once()

        summary = self.deliver.await_args.args[0].splitlines()[1]
        self.assertLessEqual(len(summary), 240)
        self.assertTrue(summary.endswith("..."))

    async def test_drafts_and_prereleases_are_not_announced(self):
        self.releases = [
            stable_release(17, "v1.7.0"),
            stable_release(18, "v1.8.0", prerelease=True),
            stable_release(19, "v1.9.0", draft=True),
        ]

        await self.poller.poll_once()

        messages = [call.args[0] for call in self.deliver.await_args_list]
        self.assertEqual(len(messages), 1)
        self.assertIn("v1.7.0", messages[0])

    async def test_release_delivery_failure_is_retried(self):
        self.releases = [stable_release(18, "v1.8.0")]
        self.deliver.side_effect = [TimeoutError(), None]

        await self.poller.poll_once()

        pending = self.state.pending_notifications()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0][3], 1)

        await self.poller.poll_once()

        self.assertEqual(self.state.pending_notifications(), [])
        self.assertEqual(self.deliver.await_count, 2)

    async def test_release_fetch_failure_does_not_set_baseline(self):
        async def fail_release_fetch(method, path, **kwargs):
            if path == "":
                return {"private": False}
            if path == "/issues":
                return self.issues
            if path == "/releases":
                raise aiohttp.ClientConnectionError()
            raise AssertionError(f"Unexpected mocked endpoint: {path}")

        self.github.side_effect = fail_release_fetch
        await self.poller.poll_once()

        self.assertIsNone(self.state.get_cursor("baseline_releases"))

        self.github.side_effect = self.fetch_github
        self.releases = [stable_release(18, "v1.8.0")]
        await self.poller.poll_once()

        self.assertEqual(self.deliver.await_count, 1)

    async def test_private_repository_content_is_not_polled_or_announced(self):
        self.repo_private = True
        await self.poller.poll_once()

        self.assertEqual(self.github.await_args_list[0].args, ("GET", ""))
        self.assertEqual(len(self.github.await_args_list), 1)
        self.deliver.assert_not_awaited()
        self.assertIsNone(self.state.get_cursor("baseline_issues"))

    async def test_issue_status_changes_are_delivered_with_release_polling(self):
        await self.poller.poll_once()
        changed_issue = issue(
            state="closed",
            labels=["released"],
            updated_at=(datetime.now(timezone.utc) + timedelta(seconds=2)).isoformat(),
        )
        self.issues = [changed_issue]

        await self.poller.poll_once()

        messages = [call.args[0] for call in self.deliver.await_args_list]
        self.assertEqual(len(messages), 1)
        self.assertIn("Issue status updated #12", messages[0])
        self.assertTrue(all("github.com/smobcraft/GrindOnly" in msg for msg in messages))
        self.assertIn(
            "/releases",
            [call.args[1] for call in self.github.await_args_list],
        )

    async def test_title_only_edit_does_not_send_status_notification(self):
        await self.poller.poll_once()
        self.issues = [
            issue(
                title="Updated wording",
                updated_at=(datetime.now(timezone.utc) + timedelta(seconds=3)).isoformat(),
            )
        ]

        await self.poller.poll_once()

        self.deliver.assert_not_awaited()

    async def test_delivery_failure_is_queued_and_retried(self):
        await self.poller.poll_once()
        self.issues = [
            issue(
                state="closed",
                updated_at=(datetime.now(timezone.utc) + timedelta(seconds=4)).isoformat(),
            )
        ]
        self.deliver.side_effect = [TimeoutError(), None]

        await self.poller.poll_once()
        pending = self.state.pending_notifications()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0][3], 1)

        self.issues = []
        await self.poller.poll_once()

        self.assertEqual(self.state.pending_notifications(), [])
        self.assertEqual(self.deliver.await_count, 2)

    async def test_github_failure_does_not_advance_issue_cursor(self):
        await self.poller.poll_once()
        cursor = self.state.get_cursor("issue_updated_at")

        async def fail_issue_fetch(method, path, **kwargs):
            if path == "":
                return {"private": False}
            if path == "/issues":
                raise aiohttp.ClientConnectionError()
            if path == "/releases":
                return self.releases

        self.github.side_effect = fail_issue_fetch
        await self.poller.poll_once()

        self.assertEqual(self.state.get_cursor("issue_updated_at"), cursor)

    async def test_fetch_pages_follows_full_pages_until_short_page(self):
        calls = []

        async def paginated_github(method, path, **kwargs):
            calls.append(kwargs["params"]["page"])
            if kwargs["params"]["page"] == 1:
                return [{"id": number} for number in range(100)]
            return [{"id": 101}]

        self.poller.github = paginated_github
        results = await self.poller._fetch_pages("/issues", {})

        self.assertEqual(calls, [1, 2])
        self.assertEqual(len(results), 101)


class TestNotificationDestination(unittest.IsolatedAsyncioTestCase):
    async def test_sends_only_to_configured_guild_without_mentions(self):
        channel = SimpleNamespace(
            guild=SimpleNamespace(id=bot.GUILD),
            send=AsyncMock(),
        )
        with patch.object(
            bot,
            "CONFIG",
            SimpleNamespace(updates_channel_id=None),
        ), patch.object(bot.client, "get_channel", return_value=channel):
            await bot.deliver_notification("release update")

        channel.send.assert_awaited_once()
        allowed_mentions = channel.send.await_args.kwargs["allowed_mentions"]
        self.assertFalse(allowed_mentions.everyone)
        self.assertFalse(allowed_mentions.roles)
        self.assertFalse(allowed_mentions.users)
        self.assertFalse(allowed_mentions.replied_user)

    async def test_rejects_channel_outside_configured_guild(self):
        channel = SimpleNamespace(
            guild=SimpleNamespace(id=bot.GUILD + 1),
            send=AsyncMock(),
        )
        with patch.object(
            bot,
            "CONFIG",
            SimpleNamespace(updates_channel_id=None),
        ), patch.object(bot.client, "get_channel", return_value=channel):
            with self.assertRaises(NotificationDeliveryError):
                await bot.deliver_notification("private details")

        channel.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
