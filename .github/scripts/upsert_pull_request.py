import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PATH = ROOT / ".github" / "pull_request_template.md"
MANAGED_LABELS = {
    "release-feature": ("0E8A16", "Automatically categorized feature update"),
    "release-bugfix": ("D73A4A", "Automatically categorized bug fix"),
}
GENERATED_HEADINGS = ("## Issue and scope", "## Changes")
NEW_PR_SECTIONS = {
    "## Validation performed": (
        "The Addon CI workflow runs on branch pushes and pull-request updates. "
        "Check the latest result before merging."
    ),
    "## In-game verification / limitations": (
        "Not performed by GitHub Actions. Record manual results here when applicable."
    ),
    "## Data migration or security impact": (
        "Review this change and record any applicable SavedVariables migration or security impact."
    ),
}


def _safe_line(value):
    return " ".join(str(value).replace("\r", " ").replace("\n", " ").split())


def _escape_markdown(value):
    text = _safe_line(value)
    text = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    text = re.sub(r"([\\`*_{}\[\]()#+.!|])", r"\\\1", text)
    return text.replace("@", "&#64;")


def _inline_code(value):
    text = _safe_line(value).replace("`", "\\`").replace("@", "&#64;")
    return "`" + text + "`"


def classify_subject(subject):
    normalized = _safe_line(subject)
    if re.match(r"^feat(?:ure)?(?:\([^)]*\))?!?:\s*", normalized, re.IGNORECASE):
        return "release-feature", "Feature update"
    if re.match(r"^(?:fix|bugfix)(?:\([^)]*\))?!?:\s*", normalized, re.IGNORECASE):
        return "release-bugfix", "Bug fix"
    return None, "Other change"


def replace_section(body, heading, content):
    lines = body.splitlines()
    matches = [index for index, line in enumerate(lines) if line.strip() == heading]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {heading!r} section in the PR template")
    start = matches[0]
    end = next(
        (
            index
            for index in range(start + 1, len(lines))
            if lines[index].startswith("## ")
        ),
        len(lines),
    )
    replacement = lines[: start + 1] + ["", content.rstrip(), ""] + lines[end:]
    return "\n".join(replacement).strip() + "\n"


def generated_sections(branch, title, subjects, changed_files, shortstat):
    _, category = classify_subject(title)
    shown_subjects = subjects[-20:]
    commit_lines = "\n".join(
        f"- {_escape_markdown(subject)}" for subject in shown_subjects
    ) or "- No commit subjects found."
    if len(subjects) > len(shown_subjects):
        commit_lines += f"\n- And {len(subjects) - len(shown_subjects)} earlier commit(s)."

    scope = (
        f"Automatically generated from pushes to {_inline_code(branch)}. "
        f"Commit classification: **{category}**.\n\n"
        f"Commit messages in this branch:\n{commit_lines}"
    )

    shown_files = changed_files[:30]
    file_lines = "\n".join(
        f"- {_inline_code(path)}" for path in shown_files
    ) or "- No changed files relative to the base branch."
    if len(changed_files) > len(shown_files):
        file_lines += f"\n- And {len(changed_files) - len(shown_files)} more file(s)."
    changes = (
        f"**Classification:** {category}.\n"
        f"**Diff summary:** {_escape_markdown(shortstat or 'No diff summary available.')}\n\n"
        f"**Changed files ({len(changed_files)}):**\n{file_lines}"
    )
    return {
        "## Issue and scope": scope,
        "## Changes": changes,
    }


def render_new_body(template, sections):
    body = template
    for heading, content in NEW_PR_SECTIONS.items():
        body = replace_section(body, heading, content)
    for heading in GENERATED_HEADINGS:
        body = replace_section(body, heading, sections[heading])
    return body


def update_generated_body(body, sections):
    for heading in GENERATED_HEADINGS:
        body = replace_section(body, heading, sections[heading])
    return body


def _run(command, **kwargs):
    return subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        **kwargs,
    ).stdout.strip()


def _gh_json(*arguments):
    return json.loads(_run(["gh", *arguments]))


def _ensure_label(repository, label):
    labels = _gh_json(
        "label",
        "list",
        "--repo",
        repository,
        "--limit",
        "1000",
        "--json",
        "name",
    )
    if any(item.get("name", "").casefold() == label.casefold() for item in labels):
        return
    color, description = MANAGED_LABELS[label]
    _run(
        [
            "gh",
            "label",
            "create",
            label,
            "--repo",
            repository,
            "--color",
            color,
            "--description",
            description,
            "--force",
        ]
    )


def _with_body_file(arguments, body):
    with tempfile.TemporaryDirectory() as directory:
        body_path = Path(directory) / "pull-request-body.md"
        body_path.write_text(body, encoding="utf-8")
        return _run([*arguments, "--body-file", str(body_path)])


def _find_open_pull_requests(repository, branch, base):
    owner = repository.split("/", 1)[0]
    return _gh_json(
        "pr",
        "list",
        "--repo",
        repository,
        "--head",
        f"{owner}:{branch}",
        "--base",
        base,
        "--state",
        "open",
        "--json",
        "number,body,labels",
        "--limit",
        "5",
    )


def _find_open_pull_request_by_branch(repository, branch, base):
    try:
        pull_request = _gh_json(
            "pr",
            "view",
            branch,
            "--repo",
            repository,
            "--json",
            "number,body,labels,headRefName,baseRefName,state",
        )
    except subprocess.CalledProcessError:
        return None
    if (
        pull_request.get("state") == "OPEN"
        and pull_request.get("headRefName") == branch
        and pull_request.get("baseRefName") == base
    ):
        return pull_request
    return None


def _edit_existing_pull_request(repository, pull_request, title, sections):
    body = pull_request.get("body") or TEMPLATE_PATH.read_text(encoding="utf-8")
    if not pull_request.get("body"):
        body = render_new_body(body, sections)
    else:
        body = update_generated_body(body, sections)
    arguments = [
        "gh",
        "pr",
        "edit",
        str(pull_request["number"]),
        "--repo",
        repository,
        "--title",
        title,
    ]
    existing_labels = {
        item.get("name") for item in pull_request.get("labels", [])
    }
    label, _ = classify_subject(title)
    for managed_label in MANAGED_LABELS:
        if managed_label in existing_labels and managed_label != label:
            arguments.extend(["--remove-label", managed_label])
    if label and label not in existing_labels:
        arguments.extend(["--add-label", label])
    return _with_body_file(arguments, body)


def _create_pull_request(arguments, body, repository, branch, base, title, sections):
    try:
        return _with_body_file(arguments, body)
    except subprocess.CalledProcessError as create_error:
        existing = _find_open_pull_requests(repository, branch, base)
        if len(existing) > 1:
            raise RuntimeError(
                "Multiple open pull requests found for the same branch and base"
            ) from create_error
        if not existing:
            pull_request = _find_open_pull_request_by_branch(
                repository,
                branch,
                base,
            )
            if pull_request:
                existing = [pull_request]
            else:
                raise
        print("An open pull request appeared during creation; updating it.")
        return _edit_existing_pull_request(repository, existing[0], title, sections)


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    branch = os.environ["GITHUB_REF_NAME"]
    base = os.environ.get("BASE_BRANCH", "master")
    if branch == base:
        print(f"Skipping PR creation on the base branch {base}.")
        return

    _run(["git", "fetch", "--no-tags", "origin", base])
    base_ref = f"refs/remotes/origin/{base}"
    merge_base = _run(["git", "merge-base", base_ref, "HEAD"])
    revision_range = f"{merge_base}...HEAD"
    subjects = _run(
        ["git", "log", "--format=%s", "--reverse", f"{merge_base}..HEAD"]
    ).splitlines()
    if not subjects:
        print("No commits ahead of the base branch; no pull request changes needed.")
        return

    title = _safe_line(subjects[-1])[:250] or f"Update {branch}"
    changed_files = [
        path
        for path in _run(
            ["git", "diff", "--name-only", "-z", revision_range]
        ).split("\0")
        if path
    ]
    shortstat = _run(["git", "diff", "--shortstat", revision_range])
    sections = generated_sections(
        branch,
        title,
        subjects,
        changed_files,
        shortstat,
    )

    existing = _find_open_pull_requests(repository, branch, base)
    if len(existing) > 1:
        raise RuntimeError("Multiple open pull requests found for the same branch and base")

    label, _ = classify_subject(title)
    if label:
        _ensure_label(repository, label)

    if existing:
        result = _edit_existing_pull_request(repository, existing[0], title, sections)
        print(result)
    else:
        template = TEMPLATE_PATH.read_text(encoding="utf-8")
        body = render_new_body(template, sections)
        arguments = [
            "gh",
            "pr",
            "create",
            "--repo",
            repository,
            "--head",
            branch,
            "--base",
            base,
            "--title",
            title,
        ]
        if label:
            arguments.extend(["--label", label])
        print(
            _create_pull_request(
                arguments,
                body,
                repository,
                branch,
                base,
                title,
                sections,
            )
        )


if __name__ == "__main__":
    main()
