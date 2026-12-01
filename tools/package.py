"""Build a deterministic, install-ready ZIP from the runtime allowlist."""
import argparse
from pathlib import Path
import re
import zipfile


VERSION_RE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
TOC_VERSION_RE = re.compile(r"^## Version: (.+)$", re.MULTILINE)


def build_package(project_root, version_override=None):
    addon = Path(project_root) / "GrindOnly"
    toc_path = addon / "GrindOnly.toc"
    toc = toc_path.read_text(encoding="utf-8")
    versions = TOC_VERSION_RE.findall(toc)
    if len(versions) != 1 or not VERSION_RE.fullmatch(versions[0]):
        raise ValueError(f"Expected exactly one numeric version in {toc_path}")

    version = versions[0]
    if version_override:
        if not VERSION_RE.fullmatch(version_override):
            raise ValueError("Requested version must use major.minor.patch format")
        version = version_override
        toc = TOC_VERSION_RE.sub(f"## Version: {version}", toc, count=1)

    files = (
        ["GrindOnly.toc"]
        + [
            line.strip()
            for line in toc.splitlines()
            if line.strip() and not line.startswith("#")
        ]
        + [
            "Media/TacticalPanel.tga",
            "Media/TacticalCard.tga",
            "Media/TacticalHover.tga",
        ]
    )
    for name in files:
        path = addon / name
        if (
            not path.is_file()
            or path.is_symlink()
            or not path.resolve().is_relative_to(addon.resolve())
        ):
            raise ValueError(f"Invalid runtime file: {name}")

    output = Path(project_root) / "dist" / "GrindOnly.zip"
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo("GrindOnly/" + name, (2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            contents = (
                toc.encode("utf-8")
                if name == "GrindOnly.toc"
                else (addon / name).read_bytes()
            )
            archive.writestr(info, contents)

    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("Generated ZIP failed its integrity check")
        if set(archive.namelist()) != {"GrindOnly/" + name for name in files}:
            raise ValueError("Generated ZIP contains an unexpected file list")
    return version, output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--version",
        help="Version to write into the packaged TOC without changing the source",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    version, output = build_package(root, args.version)
    print(f"Packaged v{version}: {output}")


if __name__ == "__main__":
    main()
