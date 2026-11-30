import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github" / "scripts" / "upsert_pull_request.py"
SPEC = importlib.util.spec_from_file_location("upsert_pull_request", SCRIPT)
AUTOMATION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUTOMATION)


class TestPullRequestAutomation(unittest.TestCase):
    def setUp(self):
        self.template = AUTOMATION.TEMPLATE_PATH.read_text(encoding="utf-8")
        self.sections = AUTOMATION.generated_sections(
            "feature/map-pins",
            "feat: add map-pin toggle",
            ["feat: add map-pin toggle"],
            ["GrindOnly/MobAtlas.lua", "tests/map_pins.lua"],
            "2 files changed, 20 insertions(+)",
        )

    def test_new_body_preserves_template_headings_and_generates_details(self):
        body = AUTOMATION.render_new_body(self.template, self.sections)
        headings = [line for line in body.splitlines() if line.startswith("## ")]

        self.assertEqual(
            headings,
            [
                "## Issue and scope",
                "## Changes",
                "## Validation performed",
                "## In-game verification / limitations",
                "## Data migration or security impact",
            ],
        )
        self.assertIn("feat: add map-pin toggle", body)
        self.assertIn("GrindOnly/MobAtlas.lua", body)
        self.assertIn("2 files changed", body)

    def test_updates_replace_generated_sections_and_preserve_manual_sections(self):
        body = AUTOMATION.render_new_body(self.template, self.sections)
        body = AUTOMATION.replace_section(
            body,
            "## Validation performed",
            "- [x] In-game smoke test completed.",
        )
        body = AUTOMATION.update_generated_body(
            body,
            AUTOMATION.generated_sections(
                "feature/map-pins",
                "feat: refine map-pin toggle",
                ["feat: add map-pin toggle", "feat: refine map-pin toggle"],
                ["GrindOnly/MobAtlas.lua"],
                "1 file changed, 3 insertions(+)",
            ),
        )

        self.assertIn("- [x] In-game smoke test completed.", body)
        self.assertIn("feat: refine map-pin toggle", body)
        self.assertNotIn("2 files changed", body)

    def test_subject_classification_uses_conventional_prefixes(self):
        self.assertEqual(
            AUTOMATION.classify_subject("feat(atlas): show mob pins"),
            ("release-feature", "Feature update"),
        )
        self.assertEqual(
            AUTOMATION.classify_subject("fix: avoid duplicate loot"),
            ("release-bugfix", "Bug fix"),
        )
        self.assertEqual(
            AUTOMATION.classify_subject("Update documentation"),
            (None, "Other change"),
        )

    def test_generated_text_neutralizes_mentions(self):
        sections = AUTOMATION.generated_sections(
            "feature/map-pins",
            "fix: handle @everyone text",
            ["fix: handle @everyone text"],
            ["README.md"],
            "1 file changed",
        )

        self.assertNotIn("@everyone", sections["## Issue and scope"])
        self.assertIn("&#64;everyone", sections["## Issue and scope"])

    def test_create_race_updates_pull_request_that_appeared(self):
        body = AUTOMATION.render_new_body(self.template, self.sections)
        pull_request = {
            "number": 4,
            "body": body,
            "labels": [],
        }
        with patch.object(
            AUTOMATION,
            "_with_body_file",
            side_effect=[
                subprocess.CalledProcessError(1, ["gh", "pr", "create"]),
                "Updated pull request #4",
            ],
        ) as with_body_file:
            with patch.object(
                AUTOMATION,
                "_find_open_pull_requests",
                return_value=[pull_request],
            ) as find_pull_requests:
                result = AUTOMATION._create_pull_request(
                    ["gh", "pr", "create"],
                    body,
                    "smobcraft/GrindOnly",
                    "improvements",
                    "master",
                    "feat: add map-pin toggle",
                    self.sections,
                )

        self.assertEqual(result, "Updated pull request #4")
        find_pull_requests.assert_called_once_with(
            "smobcraft/GrindOnly",
            "improvements",
            "master",
        )
        edit_arguments = with_body_file.call_args_list[1].args[0]
        self.assertEqual(edit_arguments[:4], ["gh", "pr", "edit", "4"])

    def test_create_failure_without_existing_pull_request_is_raised(self):
        create_error = subprocess.CalledProcessError(1, ["gh", "pr", "create"])
        body = AUTOMATION.render_new_body(self.template, self.sections)
        with patch.object(AUTOMATION, "_with_body_file", side_effect=create_error):
            with patch.object(AUTOMATION, "_find_open_pull_requests", return_value=[]):
                with patch.object(
                    AUTOMATION,
                    "_find_open_pull_request_by_branch",
                    return_value=None,
                ):
                    with self.assertRaises(subprocess.CalledProcessError):
                        AUTOMATION._create_pull_request(
                            ["gh", "pr", "create"],
                            body,
                            "smobcraft/GrindOnly",
                            "improvements",
                            "master",
                            "feat: add map-pin toggle",
                            self.sections,
                        )

    def test_create_race_finds_pr_by_branch_when_list_misses_it(self):
        body = AUTOMATION.render_new_body(self.template, self.sections)
        pull_request = {
            "number": 4,
            "body": body,
            "labels": [],
        }
        with patch.object(
            AUTOMATION,
            "_with_body_file",
            side_effect=[
                subprocess.CalledProcessError(1, ["gh", "pr", "create"]),
                "Updated pull request #4",
            ],
        ) as with_body_file:
            with patch.object(AUTOMATION, "_find_open_pull_requests", return_value=[]):
                with patch.object(
                    AUTOMATION,
                    "_find_open_pull_request_by_branch",
                    return_value=pull_request,
                ) as find_by_branch:
                    result = AUTOMATION._create_pull_request(
                        ["gh", "pr", "create"],
                        body,
                        "smobcraft/GrindOnly",
                        "improvements",
                        "master",
                        "feat: add map-pin toggle",
                        self.sections,
                    )

        self.assertEqual(result, "Updated pull request #4")
        find_by_branch.assert_called_once_with(
            "smobcraft/GrindOnly",
            "improvements",
            "master",
        )
        edit_arguments = with_body_file.call_args_list[1].args[0]
        self.assertEqual(edit_arguments[:4], ["gh", "pr", "edit", "4"])

    def test_branch_lookup_only_accepts_matching_open_pull_request(self):
        response = {
            "number": 4,
            "body": "body",
            "labels": [],
            "headRefName": "improvements",
            "baseRefName": "master",
            "state": "OPEN",
        }
        with patch.object(AUTOMATION, "_gh_json", return_value=response):
            self.assertEqual(
                AUTOMATION._find_open_pull_request_by_branch(
                    "smobcraft/GrindOnly",
                    "improvements",
                    "master",
                ),
                response,
            )

        for field, value in (
            ("state", "CLOSED"),
            ("baseRefName", "develop"),
            ("headRefName", "another-branch"),
        ):
            with self.subTest(field=field):
                mismatch = dict(response)
                mismatch[field] = value
                with patch.object(AUTOMATION, "_gh_json", return_value=mismatch):
                    self.assertIsNone(
                        AUTOMATION._find_open_pull_request_by_branch(
                            "smobcraft/GrindOnly",
                            "improvements",
                            "master",
                        )
                    )


if __name__ == "__main__":
    unittest.main()
