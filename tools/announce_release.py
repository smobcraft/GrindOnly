"""Announce completed stable releases to Discord from GitHub Actions."""
import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


TAG_RE = re.compile(
    r"v?(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
)
REPOSITORY_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SHA_RE = re.compile(r"[0-9a-f]{40}")
DISCORD_WEBHOOK_PATH_RE = re.compile(
    r"/api/webhooks/[0-9]+/[A-Za-z0-9._-]+/?"
)
DISCORD_HOSTS = {"discord.com", "discordapp.com"}
RELEASE_WORKFLOW_NAME = "Publish release"
RELEASE_BRANCH = "master"
PAGE_SIZE = 100


def _get_json(api_url, endpoint, token):
    request = Request(
        api_url.rstrip("/") + endpoint,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "GrindOnly-release-announcer",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError("GitHub API request failed") from error


def _is_stable_release(release):
    if not isinstance(release, dict):
        return False
    tag = release.get("tag_name")
    return (
        isinstance(tag, str)
        and TAG_RE.fullmatch(tag) is not None
        and release.get("draft") is False
        and release.get("prerelease") is False
    )


def _utc_datetime(value):
    if not isinstance(value, str):
        return None
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if timestamp.tzinfo is None:
        return timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(timezone.utc)


def _published_during_run(release, started_at, completed_at):
    published_at = _utc_datetime(release.get("published_at"))
    return (
        published_at is not None
        and started_at <= published_at <= completed_at
    )


def _release_for_run(repository, api_url, token, run):
    run_id = run.get("id")
    head_sha = run.get("head_sha")
    run_started_at = _utc_datetime(run.get("run_started_at"))
    run_completed_at = _utc_datetime(run.get("updated_at"))
    if (
        not isinstance(run_id, int)
        or not SHA_RE.fullmatch(head_sha or "")
        or not REPOSITORY_RE.fullmatch(repository)
        or run_started_at is None
        or run_completed_at is None
    ):
        raise RuntimeError("Release workflow event has invalid repository metadata")

    jobs = _get_json(
        api_url,
        f"/repos/{repository}/actions/runs/{run_id}/jobs?per_page={PAGE_SIZE}",
        token,
    )
    if not isinstance(jobs, dict) or not isinstance(jobs.get("jobs"), list):
        raise RuntimeError("GitHub returned an unexpected workflow-jobs response")
    if not any(
        isinstance(job, dict)
        and job.get("name") == "publish"
        and job.get("conclusion") == "success"
        for job in jobs["jobs"]
    ):
        return None

    matching = []
    for page in range(1, 11):
        releases = _get_json(
            api_url,
            f"/repos/{repository}/releases?per_page={PAGE_SIZE}&page={page}",
            token,
        )
        if not isinstance(releases, list):
            raise RuntimeError("GitHub returned an unexpected releases response")
        matching.extend(
            release
            for release in releases
            if _is_stable_release(release)
            and release.get("target_commitish") == head_sha
            and _published_during_run(release, run_started_at, run_completed_at)
        )
        if len(releases) < PAGE_SIZE:
            break

    if not matching:
        raise RuntimeError(
            "The release job succeeded, but its stable release was not found"
        )
    return max(
        matching,
        key=lambda release: release.get("published_at") or "",
    )


def _release_for_manual_tag(repository, api_url, token, tag):
    if not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
        raise RuntimeError("Manual announcement requires a semantic-version tag")
    if not REPOSITORY_RE.fullmatch(repository):
        raise RuntimeError("Invalid repository name")

    release = _get_json(
        api_url,
        f"/repos/{repository}/releases/tags/{quote(tag, safe='')}",
        token,
    )
    if not _is_stable_release(release) or release.get("tag_name") != tag:
        raise RuntimeError("The requested tag is not a published stable release")
    return release


def resolve_release(event_name, event, repository, api_url, token):
    if event_name == "workflow_run":
        run = event.get("workflow_run")
        if not isinstance(run, dict):
            raise RuntimeError("Missing workflow-run event data")
        if (
            run.get("name") != RELEASE_WORKFLOW_NAME
            or run.get("head_branch") != RELEASE_BRANCH
            or (
                run.get("run_attempt") is not None
                and run.get("run_attempt") != 1
            )
        ):
            return None
        return _release_for_run(repository, api_url, token, run)

    if event_name == "workflow_dispatch":
        inputs = event.get("inputs")
        if not isinstance(inputs, dict):
            raise RuntimeError("Missing manual-dispatch inputs")
        return _release_for_manual_tag(
            repository,
            api_url,
            token,
            inputs.get("tag"),
        )

    raise RuntimeError("Unsupported release announcement event")


def release_message(repository, release):
    tag = release.get("tag_name") or ""
    if not TAG_RE.fullmatch(tag):
        raise ValueError("Release tag must be a semantic version")
    version = tag[1:] if tag.startswith("v") else tag
    download = (
        f"https://github.com/{repository}/releases/download/"
        f"{quote(tag, safe='')}/GrindOnly.zip"
    )
    return f"Grind Only v{version} is out!\nDownload: <{download}>"


def _validated_webhook_url(value):
    parsed = urlsplit(value or "")
    if (
        parsed.scheme != "https"
        or parsed.hostname not in DISCORD_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not DISCORD_WEBHOOK_PATH_RE.fullmatch(parsed.path)
    ):
        raise RuntimeError("Discord webhook URL is not a valid Discord endpoint")
    return value


def send_discord_message(webhook_url, message):
    webhook_url = _validated_webhook_url(webhook_url)
    payload = json.dumps(
        {
            "content": message,
            "allowed_mentions": {"parse": []},
        }
    ).encode("utf-8")
    request = Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=20):
            return
    except HTTPError as error:
        try:
            response = json.loads(error.read(4096))
        except (UnicodeDecodeError, json.JSONDecodeError):
            response = None
        discord_code = response.get("code") if isinstance(response, dict) else None
        discord_message = response.get("message") if isinstance(response, dict) else None
        details = f"HTTP {error.code}"
        if type(discord_code) is int:
            details += f" (Discord error {discord_code})"
        if isinstance(discord_message, str):
            discord_message = " ".join(discord_message.split())
            webhook_parts = urlsplit(webhook_url).path.rstrip("/").split("/")
            for sensitive_part in (webhook_url, *webhook_parts[-2:]):
                if sensitive_part:
                    discord_message = discord_message.replace(
                        sensitive_part,
                        "[redacted]",
                    )
            details += f" (Discord message: {discord_message[:120]})"
        headers = error.headers or {}
        content_type = headers.get("Content-Type")
        if isinstance(content_type, str):
            content_type = content_type.split(";", 1)[0]
            content_type = re.sub(r"[^A-Za-z0-9._+/-]", "", content_type)[:80]
            if content_type:
                details += f" (content type {content_type})"
        server = headers.get("Server")
        if isinstance(server, str):
            server = re.sub(r"[^A-Za-z0-9._/-]", "", server)[:60]
            if server:
                details += f" (server {server})"
        raise RuntimeError(f"Discord webhook delivery failed: {details}") from error
    except URLError as error:
        raise RuntimeError(
            "Discord webhook delivery failed due to a network error"
        ) from error
    except TimeoutError as error:
        raise RuntimeError("Discord webhook delivery timed out") from error


def main(environment=None):
    environment = environment or os.environ
    try:
        with open(environment["GITHUB_EVENT_PATH"], encoding="utf-8") as event_file:
            event = json.load(event_file)
        release = resolve_release(
            environment["GITHUB_EVENT_NAME"],
            event,
            environment["GITHUB_REPOSITORY"],
            environment["GITHUB_API_URL"],
            environment["GITHUB_TOKEN"],
        )
        if release is None:
            print("::notice::No successful stable release to announce.")
            return 0

        webhook_url = environment.get("DISCORD_RELEASE_WEBHOOK_URL")
        if not webhook_url:
            print(
                "::warning title=Discord release announcement skipped::"
                "Set the DISCORD_RELEASE_WEBHOOK_URL repository secret to enable delivery."
            )
            return 0

        send_discord_message(
            webhook_url,
            release_message(environment["GITHUB_REPOSITORY"], release),
        )
        print(f"Announced stable release {release['tag_name']} to Discord.")
        return 0
    except (KeyError, OSError, json.JSONDecodeError, RuntimeError, ValueError) as error:
        print(f"::error::{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
