import importlib.util
import unittest
from pathlib import Path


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


if __name__ == "__main__":
    unittest.main()
