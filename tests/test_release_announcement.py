import json
import unittest
from unittest.mock import patch

from tools.announce_release import (
    _validated_webhook_url,
    release_message,
    resolve_release,
    send_discord_message,
)


REPOSITORY = "smobcraft/GrindOnly"
API_URL = "https://api.github.com"
TOKEN = "test-token"
HEAD_SHA = "a" * 40


def stable_release(
    tag="v1.7.0",
    target_commitish=HEAD_SHA,
    published_at="2026-12-28T19:54:00Z",
):
    return {
        "tag_name": tag,
        "target_commitish": target_commitish,
        "published_at": published_at,
        "draft": False,
        "prerelease": False,
        "body": "Release notes are intentionally omitted.",
    }


class TestReleaseAnnouncement(unittest.TestCase):
    def test_message_contains_only_version_and_direct_download_link(self):
        self.assertEqual(
            release_message(REPOSITORY, stable_release()),
            "Grind Only v1.7.0 is out!\n"
            "Download: <https://github.com/smobcraft/GrindOnly/"
            "releases/download/v1.7.0/GrindOnly.zip>",
        )

    def test_workflow_completion_requires_successful_publish_job_and_matching_sha(self):
        event = {
            "workflow_run": {
                "id": 42,
                "name": "Publish release",
                "head_branch": "master",
                "head_sha": HEAD_SHA,
                "run_started_at": "2026-12-28T19:53:00Z",
                "updated_at": "2026-12-28T19:54:30Z",
                "run_attempt": 1,
            }
        }
        jobs = {"jobs": [{"name": "publish", "conclusion": "success"}]}
        releases = [
            stable_release(
                "v1.6.0",
                published_at="2026-12-27T19:54:00Z",
            ),
            stable_release(),
        ]
        with patch(
            "tools.announce_release._get_json",
            side_effect=[jobs, releases],
        ) as get_json:
            result = resolve_release(
                "workflow_run",
                event,
                REPOSITORY,
                API_URL,
                TOKEN,
            )

        self.assertEqual(result, releases[1])
        self.assertEqual(get_json.call_count, 2)

    def test_failed_or_skipped_publish_job_does_not_announce(self):
        event = {
            "workflow_run": {
                "id": 42,
                "name": "Publish release",
                "head_branch": "master",
                "head_sha": HEAD_SHA,
                "run_started_at": "2026-12-28T19:53:00Z",
                "updated_at": "2026-12-28T19:54:30Z",
                "run_attempt": 1,
            }
        }
        with patch(
            "tools.announce_release._get_json",
            return_value={"jobs": [{"name": "publish", "conclusion": "failure"}]},
        ):
            self.assertIsNone(
                resolve_release("workflow_run", event, REPOSITORY, API_URL, TOKEN)
            )

    def test_workflow_run_must_be_the_release_workflow_on_master(self):
        event = {
            "workflow_run": {
                "id": 42,
                "name": "Other workflow",
                "head_branch": "master",
                "head_sha": HEAD_SHA,
            }
        }
        with patch("tools.announce_release._get_json") as get_json:
            self.assertIsNone(
                resolve_release("workflow_run", event, REPOSITORY, API_URL, TOKEN)
            )
        get_json.assert_not_called()

    def test_workflow_rerun_does_not_duplicate_announcement(self):
        event = {
            "workflow_run": {
                "id": 42,
                "name": "Publish release",
                "head_branch": "master",
                "head_sha": HEAD_SHA,
                "run_attempt": 2,
            }
        }
        with patch("tools.announce_release._get_json") as get_json:
            self.assertIsNone(
                resolve_release("workflow_run", event, REPOSITORY, API_URL, TOKEN)
            )
        get_json.assert_not_called()

    def test_manual_dispatch_resolves_requested_published_tag(self):
        release = stable_release()
        with patch("tools.announce_release._get_json", return_value=release) as get_json:
            result = resolve_release(
                "workflow_dispatch",
                {"inputs": {"tag": "v1.7.0"}},
                REPOSITORY,
                API_URL,
                TOKEN,
            )

        self.assertEqual(result, release)
        self.assertIn("/releases/tags/v1.7.0", get_json.call_args.args[1])

    def test_webhook_must_be_a_discord_webhook_endpoint(self):
        valid = "https://discord.com/api/webhooks/123456/secret-token"
        self.assertEqual(_validated_webhook_url(valid), valid)
        for url in (
            "http://discord.com/api/webhooks/123456/secret-token",
            "https://example.com/api/webhooks/123456/secret-token",
            "https://discord.com.evil.example/api/webhooks/123456/secret-token",
            "https://discord.com/api/webhooks/123456/secret-token?x=1",
        ):
            with self.subTest(url=url):
                with self.assertRaisesRegex(RuntimeError, "valid Discord endpoint"):
                    _validated_webhook_url(url)

    def test_delivery_suppresses_mentions_and_sends_only_release_content(self):
        from tools import announce_release

        with patch.object(announce_release, "urlopen") as urlopen:
            send_discord_message(
                "https://discord.com/api/webhooks/123456/secret-token",
                "Grind Only v1.7.0 is out!",
            )

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(payload["content"], "Grind Only v1.7.0 is out!")
        self.assertEqual(payload["allowed_mentions"], {"parse": []})


if __name__ == "__main__":
    unittest.main()
