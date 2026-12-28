"""Version and metadata helpers used by the stable release workflow."""
import argparse
from pathlib import Path
import re
import subprocess


VERSION_RE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
TOC_VERSION_RE = re.compile(r"^## Version: (.+)$", re.MULTILINE)
README_VERSION_RE = re.compile(
    r"^\*\*Current addon version:\*\* v"
    r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
    r" \([^)]*\)\.(?P<suffix>.*)$",
    re.MULTILINE,
)
README_BADGE_RE = re.compile(
    r"!\[Version\]\(https://img\.shields\.io/badge/version-"
    r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)-blue\)"
)
ROOT = Path(__file__).resolve().parents[1]


def parse_version(value):
    if not VERSION_RE.fullmatch(value):
        raise ValueError(f"Invalid semantic version: {value}")
    return tuple(int(component) for component in value.split("."))


def read_toc_version(toc_text):
    versions = TOC_VERSION_RE.findall(toc_text)
    if len(versions) != 1:
        raise ValueError("Expected exactly one version entry in GrindOnly.toc")
    parse_version(versions[0])
    return versions[0]


def _stable_tag_versions(tags):
    for tag in tags:
        if not tag.startswith("v"):
            continue
        version = tag[1:]
        try:
            parse_version(version)
        except ValueError:
            continue
        yield version


def determine_release_version(
    event,
    current_version,
    previous_version=None,
    tags=(),
    major=False,
    minor=False,
):
    current = parse_version(current_version)
    if event == "workflow_dispatch":
        if major and minor:
            raise ValueError("Select either a major or minor bump, not both")
        candidates = [current]
        candidates.extend(parse_version(tag) for tag in _stable_tag_versions(tags))
        base = max(candidates)
        if major:
            return f"{base[0] + 1}.0.0"
        if minor:
            return f"{base[0]}.{base[1] + 1}.0"
        return f"{base[0]}.{base[1]}.{base[2] + 1}"

    if event == "push":
        if previous_version is None:
            raise ValueError("Previous master version is required for push releases")
        previous = parse_version(previous_version)
        if current <= previous:
            raise ValueError(
                f"GrindOnly.toc version must increase from "
                f"{previous_version} to {current_version}"
            )
        return current_version

    raise ValueError(f"Unsupported release event: {event}")


def _version_from_previous_commit(before_sha):
    if not re.fullmatch(r"[0-9a-f]{40}", before_sha or ""):
        raise ValueError("Could not identify the previous master revision")
    previous_toc = subprocess.run(
        ["git", "show", f"{before_sha}:GrindOnly/GrindOnly.toc"],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    ).stdout
    return read_toc_version(previous_toc)


def _calculate_from_repository(event, major, minor, before_sha, root):
    toc_text = (root / "GrindOnly" / "GrindOnly.toc").read_text(encoding="utf-8")
    current_version = read_toc_version(toc_text)
    if event == "workflow_dispatch":
        tags = subprocess.run(
            ["git", "tag", "--list", "v*"],
            check=True,
            text=True,
            stdout=subprocess.PIPE,
        ).stdout.splitlines()
        return determine_release_version(
            event,
            current_version,
            tags=tags,
            major=major,
            minor=minor,
        )
    previous_version = _version_from_previous_commit(before_sha)
    return determine_release_version(
        event,
        current_version,
        previous_version=previous_version,
    )


def update_release_metadata(root, version):
    parse_version(version)
    root = Path(root)
    toc_path = root / "GrindOnly" / "GrindOnly.toc"
    toc = toc_path.read_text(encoding="utf-8")
    read_toc_version(toc)
    updated_toc, toc_count = TOC_VERSION_RE.subn(
        f"## Version: {version}",
        toc,
        count=1,
    )
    if toc_count != 1:
        raise ValueError("Could not update GrindOnly.toc version")

    readme_path = root / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    updated_readme, line_count = README_VERSION_RE.subn(
        lambda match: (
            f"**Current addon version:** v{version} (released)."
            f"{match.group('suffix')}"
        ),
        readme,
    )
    updated_readme, badge_count = README_BADGE_RE.subn(
        f"![Version](https://img.shields.io/badge/version-{version}-blue)",
        updated_readme,
    )
    if line_count != 1 or badge_count != 1:
        raise ValueError("Expected one current-version line and badge in README.md")

    if updated_toc != toc:
        toc_path.write_text(updated_toc, encoding="utf-8")
    if updated_readme != readme:
        readme_path.write_text(updated_readme, encoding="utf-8")


def _parse_boolean(value):
    normalized = value.casefold()
    if normalized not in ("true", "false"):
        raise argparse.ArgumentTypeError("expected true or false")
    return normalized == "true"


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    version_parser = subparsers.add_parser("version")
    version_parser.add_argument("--event", required=True)
    version_parser.add_argument("--before", default="")
    version_parser.add_argument("--major", type=_parse_boolean, default=False)
    version_parser.add_argument("--minor", type=_parse_boolean, default=False)
    metadata_parser = subparsers.add_parser("sync-metadata")
    metadata_parser.add_argument("--version", required=True)
    args = parser.parse_args()

    if args.command == "version":
        print(
            _calculate_from_repository(
                args.event,
                args.major,
                args.minor,
                args.before,
                ROOT,
            )
        )
    else:
        update_release_metadata(ROOT, args.version)


if __name__ == "__main__":
    main()
