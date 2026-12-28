import json
import logging
import re
from datetime import datetime, timezone
from urllib.parse import quote

import aiohttp
import discord


LOGGER = logging.getLogger(__name__)
PAGE_SIZE = 100
RELEASE_TAG_RE = re.compile(
    r"v?(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
)
REPOSITORY_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
RELEASE_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
RELEASE_ATTRIBUTION_RE = re.compile(r"\s+by\s+@[^\s]+(?:\s+in\s+\S+)?$")
RELEASE_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
RELEASE_CHANGE_RE = re.compile(
    r"^(feat|fix|docs|perf|refactor|chore)(?:\([^)]*\))?:\s*(.+)$",
    re.IGNORECASE,
)
RELEASE_SUMMARY_MAX_LENGTH = 240


class GitHubResponseError(Exception):
    pass


class NotificationDeliveryError(Exception):
    pass


def issue_status_signature(issue):
    labels = sorted(
        label.get("name", "")
        for label in issue.get("labels", [])
        if isinstance(label, dict) and isinstance(label.get("name"), str)
    )
    signature = {
        "labels": labels,
        "state": issue.get("state") or "",
        "state_reason": issue.get("state_reason") or "",
    }
    return json.dumps(signature, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _escaped(value, limit):
    text = discord.utils.escape_markdown(str(value or ""))
    return text[:limit]


def _issue_message(repository, issue, previous_signature):
    number = int(issue["number"])
    title = _escaped(issue.get("title") or "Untitled issue", 160)
    labels = sorted(
        label.get("name", "")
        for label in issue.get("labels", [])
        if isinstance(label, dict) and isinstance(label.get("name"), str)
    )
    state = _escaped(issue.get("state") or "unknown", 30)
    rendered_labels = ", ".join(_escaped(label, 60) for label in labels[:12]) or "none"
    prefix = "New issue" if previous_signature is None else "Issue status updated"
    url = f"https://github.com/{repository}/issues/{number}"
    return (
        f"{prefix} #{number}: **{title}**\n"
        f"State: {state} · Labels: {rendered_labels}\n{url}"
    )


def _is_stable_release(release):
    if not isinstance(release, dict):
        return False
    tag = release.get("tag_name")
    release_id = release.get("id")
    return (
        type(release_id) is int
        and release_id > 0
        and isinstance(tag, str)
        and RELEASE_TAG_RE.fullmatch(tag) is not None
        and release.get("draft") is False
        and release.get("prerelease") is False
    )


def _release_summary(body):
    if not isinstance(body, str):
        return "No release summary provided."

    bullets = []
    paragraph = None
    in_comment = False
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if "<!--" in line:
            if "-->" not in line:
                in_comment = True
            line = line.split("<!--", 1)[0].strip()
            if not line:
                continue
        if line.startswith("**Full Changelog**"):
            break
        if not line or line.startswith("#"):
            continue
        if line.startswith(("* ", "- ")):
            bullets.append(line[2:].strip())
            if len(bullets) == 2:
                break
        elif paragraph is None:
            paragraph = line

    summary_lines = bullets or ([paragraph] if paragraph else [])
    summaries = []
    verbs = {
        "feat": "Added",
        "fix": "Fixed",
        "docs": "Updated documentation:",
        "perf": "Improved",
        "refactor": "Refactored",
        "chore": "Maintenance:",
    }
    for line in summary_lines:
        line = RELEASE_LINK_RE.sub(r"\1", line)
        line = RELEASE_ATTRIBUTION_RE.sub("", line)
        line = RELEASE_URL_RE.sub("", line)
        line = re.sub(r"(?<!\w)@[\w-]+", "", line)
        line = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
        line = re.sub(r"`([^`]*)`", r"\1", line)
        line = re.sub(r"\s+", " ", line).strip(" \t\r\n.-:")
        if not line:
            continue
        change = RELEASE_CHANGE_RE.fullmatch(line)
        if change:
            verb = verbs[change.group(1).lower()]
            line = f"{verb} {change.group(2)}"
        summaries.append(line)

    if not summaries:
        return "No release summary provided."
    summary = discord.utils.escape_markdown("; ".join(summaries))
    if len(summary) > RELEASE_SUMMARY_MAX_LENGTH:
        summary = summary[: RELEASE_SUMMARY_MAX_LENGTH - 3]
        boundary = summary.rfind(" ")
        if boundary > RELEASE_SUMMARY_MAX_LENGTH // 2:
            summary = summary[:boundary]
        summary = summary.rstrip() + "..."
    return summary


def _release_message(repository, release):
    tag = release["tag_name"]
    if (
        not REPOSITORY_RE.fullmatch(repository)
        or RELEASE_TAG_RE.fullmatch(tag) is None
    ):
        raise ValueError("Release announcement metadata is invalid")
    version = tag[1:] if tag.startswith("v") else tag
    download = (
        f"https://github.com/{repository}/releases/download/"
        f"{quote(tag, safe='')}/GrindOnly.zip"
    )
    summary = _release_summary(release.get("body"))
    return (
        f"Grind Only v{version} is out!\n{summary}\n"
        f"Download: <{download}>"
    )


def _utc_timestamp():
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


class NotificationPoller:
    def __init__(self, state, github, deliver, repository):
        self.state = state
        self.github = github
        self.deliver = deliver
        self.repository = repository
        self.last_poll_at = None
        self.last_poll_status = "not yet polled"
        self.consecutive_failures = 0
        self._poll_failed = False

    def backoff_seconds(self, base_interval):
        if self.consecutive_failures == 0:
            return base_interval
        exponent = min(self.consecutive_failures, 10)
        return min(base_interval * (2 ** exponent), max(base_interval, 3600))

    async def _repository_is_public(self):
        try:
            repository = await self.github("GET", "")
        except (aiohttp.ClientError, TimeoutError, GitHubResponseError) as error:
            self._poll_failed = True
            LOGGER.warning("GitHub visibility check failed (%s)", type(error).__name__)
            return False
        if not isinstance(repository, dict) or repository.get("private") is not False:
            LOGGER.warning("GitHub notifications paused because public visibility was not confirmed")
            return False
        return True

    async def _fetch_pages(self, path, params):
        results = []
        page = 1
        while True:
            page_params = dict(params)
            page_params.update({"per_page": PAGE_SIZE, "page": page})
            result = await self.github("GET", path, params=page_params)
            if not isinstance(result, list):
                raise GitHubResponseError("GitHub returned an unexpected list response")
            results.extend(result)
            if len(result) < PAGE_SIZE:
                return results
            page += 1

    async def _poll_issues(self):
        if self.state.get_cursor("baseline_issues") is None:
            baseline_started = _utc_timestamp()
            try:
                issues = await self._fetch_pages(
                    "/issues",
                    {"state": "all", "sort": "updated", "direction": "asc"},
                )
            except (aiohttp.ClientError, TimeoutError, GitHubResponseError) as error:
                self._poll_failed = True
                LOGGER.warning("GitHub issue baseline failed (%s)", type(error).__name__)
                return

            snapshots = [
                (issue, issue_status_signature(issue))
                for issue in issues
                if isinstance(issue, dict)
                and "pull_request" not in issue
                and issue.get("number") is not None
            ]
            self.state.baseline_issues(snapshots, baseline_started)
            return

        cursor = self.state.get_cursor("issue_updated_at")
        if cursor is None:
            LOGGER.warning("Issue polling cursor is missing; baseline required")
            return

        try:
            issues = await self._fetch_pages(
                "/issues",
                {
                    "state": "all",
                    "sort": "updated",
                    "direction": "asc",
                    "since": cursor,
                },
            )
        except (aiohttp.ClientError, TimeoutError, GitHubResponseError) as error:
            self._poll_failed = True
            LOGGER.warning("GitHub issue poll failed (%s)", type(error).__name__)
            return

        valid_issues = [
            issue
            for issue in issues
            if isinstance(issue, dict) and issue.get("number") is not None
        ]
        updated_times = [
            issue["updated_at"]
            for issue in valid_issues
            if isinstance(issue.get("updated_at"), str)
        ]
        next_cursor = max(updated_times) if updated_times else None
        tracked = [
            issue for issue in valid_issues if "pull_request" not in issue
        ]
        snapshots = [
            (issue, issue_status_signature(issue))
            for issue in tracked
        ]
        messages = [
            _issue_message(
                self.repository,
                issue,
                self.state.get_issue_signature(issue["number"]),
            )
            for issue in tracked
        ]
        self.state.record_issue_changes(snapshots, next_cursor, messages)

    async def _poll_releases(self):
        try:
            releases = await self.github(
                "GET",
                "/releases",
                params={"per_page": PAGE_SIZE, "page": 1},
            )
        except (aiohttp.ClientError, TimeoutError, GitHubResponseError) as error:
            self._poll_failed = True
            LOGGER.warning("GitHub release poll failed (%s)", type(error).__name__)
            return

        if not isinstance(releases, list):
            self._poll_failed = True
            LOGGER.warning("GitHub release poll returned an unexpected response")
            return

        stable_releases = [
            release for release in releases if _is_stable_release(release)
        ]
        try:
            messages = [
                _release_message(self.repository, release)
                for release in stable_releases
            ]
        except (KeyError, TypeError, ValueError) as error:
            self._poll_failed = True
            LOGGER.warning(
                "GitHub release poll contained invalid announcement metadata (%s)",
                type(error).__name__,
            )
            return

        if self.state.get_cursor("baseline_releases") is None:
            latest = max(
                stable_releases,
                key=lambda release: (
                    release.get("published_at") or "",
                    release["id"],
                ),
                default=None,
            )
            self.state.baseline_releases(
                [release for release in stable_releases if release is not latest]
            )
            if latest is not None:
                self.state.ensure_release_notification(
                    latest,
                    _release_message(self.repository, latest),
                )
            return

        self.state.record_releases(stable_releases, messages)
        if stable_releases:
            latest = max(
                stable_releases,
                key=lambda release: (
                    release.get("published_at") or "",
                    release["id"],
                ),
            )
            self.state.ensure_release_notification(
                latest,
                _release_message(self.repository, latest),
            )

    async def _deliver_pending(self):
        for event_key, kind, message, attempts in self.state.pending_notifications():
            try:
                await self.deliver(message)
            except (
                aiohttp.ClientError,
                TimeoutError,
                discord.HTTPException,
                NotificationDeliveryError,
            ) as error:
                self._poll_failed = True
                self.state.mark_notification_attempt_failed(event_key)
                LOGGER.warning(
                    "Discord notification delivery failed (kind=%s, attempt=%s, error=%s)",
                    kind,
                    attempts + 1,
                    type(error).__name__,
                )
            else:
                self.state.mark_notification_delivered(event_key)

    async def poll_once(self):
        self._poll_failed = False
        if not await self._repository_is_public():
            self.last_poll_at = _utc_timestamp()
            if self._poll_failed:
                self.consecutive_failures = min(self.consecutive_failures + 1, 10)
                self.last_poll_status = "degraded"
                return False
            self.consecutive_failures = 0
            self.last_poll_status = "visibility unconfirmed"
            return True
        await self._poll_issues()
        await self._poll_releases()
        await self._deliver_pending()
        self.last_poll_at = _utc_timestamp()
        if self._poll_failed:
            self.consecutive_failures = min(self.consecutive_failures + 1, 10)
            self.last_poll_status = "degraded"
            return False
        self.consecutive_failures = 0
        self.last_poll_status = "ok"
        return True
