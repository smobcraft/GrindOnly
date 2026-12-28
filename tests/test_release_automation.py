import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.package import build_package
from tools.release_automation import (
    determine_release_version,
    read_toc_version,
    update_release_metadata,
)


class TestReleaseVersioning(unittest.TestCase):
    def test_manual_defaults_to_patch_from_toc_without_release_tags(self):
        self.assertEqual(
            determine_release_version(
                "workflow_dispatch",
                "1.3.19",
            ),
            "1.3.20",
        )

    def test_manual_defaults_to_patch_and_uses_highest_toc_or_tag(self):
        self.assertEqual(
            determine_release_version(
                "workflow_dispatch",
                "1.3.19",
                tags=["v1.4.0", "v1.4.1-rc.1", "not-a-version"],
            ),
            "1.4.1",
        )

    def test_manual_major_and_minor_bumps_reset_lower_components(self):
        self.assertEqual(
            determine_release_version(
                "workflow_dispatch",
                "1.3.19",
                major=True,
            ),
            "2.0.0",
        )
        self.assertEqual(
            determine_release_version(
                "workflow_dispatch",
                "1.3.19",
                minor=True,
            ),
            "1.4.0",
        )

    def test_selecting_both_bump_toggles_fails(self):
        with self.assertRaisesRegex(ValueError, "not both"):
            determine_release_version(
                "workflow_dispatch",
                "1.3.19",
                major=True,
                minor=True,
            )

    def test_push_release_requires_an_increased_toc_version(self):
        self.assertEqual(
            determine_release_version(
                "push",
                "1.4.0",
                previous_version="1.3.19",
            ),
            "1.4.0",
        )
        for version in ("1.3.19", "1.3.18"):
            with self.subTest(version=version):
                with self.assertRaisesRegex(ValueError, "must increase"):
                    determine_release_version(
                        "push",
                        version,
                        previous_version="1.3.19",
                    )

    def test_toc_version_must_be_single_and_semantic(self):
        self.assertEqual(
            read_toc_version("## Version: 1.4.0\n"),
            "1.4.0",
        )
        for toc in (
            "## Version: 1.4.0\n## Version: 1.4.1\n",
            "## Version: 01.4.0\n",
        ):
            with self.subTest(toc=toc):
                with self.assertRaises(ValueError):
                    read_toc_version(toc)


class TestReleaseMetadata(unittest.TestCase):
    def test_metadata_sync_updates_toc_and_readme_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            addon = root / "GrindOnly"
            addon.mkdir()
            toc_path = addon / "GrindOnly.toc"
            toc_path.write_text(
                "## Version: 1.3.19\n## Title: Grind Only\n",
                encoding="utf-8",
            )
            readme_path = root / "README.md"
            readme_path.write_text(
                "**Current addon version:** v1.3.19 "
                "(the release has not yet been published). "
                "Target client interface: 16001. English loot and buff messages are assumed.\n"
                "![Version](https://img.shields.io/badge/version-1.3.19-blue)\n"
                "Unrelated documentation.\n",
                encoding="utf-8",
            )

            update_release_metadata(root, "1.4.0")

            self.assertEqual(
                toc_path.read_text(encoding="utf-8"),
                "## Version: 1.4.0\n## Title: Grind Only\n",
            )
            readme = readme_path.read_text(encoding="utf-8")
            self.assertIn(
                "**Current addon version:** v1.4.0 (released). "
                "Target client interface: 16001. English loot and buff messages are assumed.",
                readme,
            )
            self.assertIn("version-1.4.0-blue", readme)
            self.assertIn("Unrelated documentation.", readme)

            update_release_metadata(root, "1.4.1")
            self.assertIn(
                "## Version: 1.4.1",
                toc_path.read_text(encoding="utf-8"),
            )
            updated_readme = readme_path.read_text(encoding="utf-8")
            self.assertIn(
                "**Current addon version:** v1.4.1 (released). "
                "Target client interface: 16001. English loot and buff messages are assumed.",
                updated_readme,
            )
            self.assertIn("version-1.4.1-blue", updated_readme)

    def test_metadata_sync_rejects_unexpected_readme_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            addon = root / "GrindOnly"
            addon.mkdir()
            (addon / "GrindOnly.toc").write_text(
                "## Version: 1.3.19\n",
                encoding="utf-8",
            )
            (root / "README.md").write_text("No version metadata\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "README.md"):
                update_release_metadata(root, "1.4.0")


class TestPackageVersionOverride(unittest.TestCase):
    def test_override_changes_only_packaged_toc(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            addon = root / "GrindOnly"
            (addon / "Media").mkdir(parents=True)
            source_toc = (
                "## Version: 1.3.19\n## Title: Grind Only\n"
                "Example.lua\n"
            )
            (addon / "GrindOnly.toc").write_text(source_toc, encoding="utf-8")
            (addon / "Example.lua").write_text("-- test\n", encoding="utf-8")
            for name in (
                "TacticalPanel.tga",
                "TacticalCard.tga",
                "TacticalHover.tga",
            ):
                (addon / "Media" / name).write_bytes(b"fixture")

            version, output = build_package(root, "1.4.0")

            self.assertEqual(version, "1.4.0")
            self.assertEqual(
                (addon / "GrindOnly.toc").read_text(encoding="utf-8"),
                source_toc,
            )
            with zipfile.ZipFile(output) as archive:
                packaged_toc = archive.read("GrindOnly/GrindOnly.toc").decode()
            self.assertIn("## Version: 1.4.0", packaged_toc)
            self.assertNotIn("## Version: 1.3.19", packaged_toc)

    def test_override_must_be_semantic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            addon = root / "GrindOnly"
            addon.mkdir()
            (addon / "GrindOnly.toc").write_text(
                "## Version: 1.3.19\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "major.minor.patch"):
                build_package(root, "1.4")


if __name__ == "__main__":
    unittest.main()
