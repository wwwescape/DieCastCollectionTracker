"""Ported from VideoGameTrackarr: is a newer DieCastCollectionTracker release out on GitHub?

DCT has no shared cache backend, so the latest-release lookup keeps its own small in-memory
cache, the same way app/services/wiki_catalog.py caches wiki responses.
"""

import json
import logging
import threading
import time
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

GITHUB_REPO = "wwwescape/DieCastCollectionTracker"
RELEASES_LATEST_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=50"
# What's New shows at most this many releases (someone upgrading across many at once).
_WHATS_NEW_LIMIT = 10
CACHE_TTL_SECONDS = 6 * 60 * 60
REQUEST_TIMEOUT_SECONDS = 5.0


@dataclass
class LatestRelease:
    tag_name: str
    html_url: str


@dataclass
class Release:
    tag_name: str
    name: str
    body: str
    html_url: str
    published_at: str | None


@dataclass
class WhatsNew:
    current_version: str
    # Newest first; empty when there's nothing new, or the notes couldn't be fetched.
    releases: list[Release]
    # GitHub couldn't be reached: the page shows a link to the release instead.
    notes_unavailable: bool


_cache: tuple[float, str] | None = None
_releases_cache: tuple[float, str] | None = None
_cache_lock = threading.Lock()


def clear_cache() -> None:
    global _cache, _releases_cache
    with _cache_lock:
        _cache = None
        _releases_cache = None


def _fetch_latest_release_payload() -> str:
    """Single choke point for the GitHub call, so tests can swap it out."""
    response = httpx.get(
        RELEASES_LATEST_URL,
        headers={"Accept": "application/vnd.github+json"},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.text


def get_latest_release(force: bool = False) -> LatestRelease | None:
    """The repo's latest published GitHub release, cached for CACHE_TTL_SECONDS so every
    browser polling GET /api/version shares one GitHub call per window instead of each hitting
    the unauthenticated rate limit.

    `force` skips the cache *read* (the About page's "Check for updates" button, via
    GET /api/version?force=true); the fresh answer is still written back to the cache.

    Returns None on any failure (network error, non-2xx, malformed body) — an update check
    must never break a page over GitHub being unreachable."""
    global _cache
    now = time.monotonic()
    if not force:
        with _cache_lock:
            if _cache is not None and _cache[0] > now:
                return _parse_release_payload(_cache[1])

    try:
        payload = _fetch_latest_release_payload()
    except httpx.HTTPError as exc:
        logger.warning("Could not fetch latest GitHub release: %s", exc)
        return None

    with _cache_lock:
        _cache = (now + CACHE_TTL_SECONDS, payload)
    return _parse_release_payload(payload)


def _fetch_releases_payload() -> str:
    """The releases call's own choke point, so tests can swap it out."""
    response = httpx.get(
        RELEASES_URL,
        headers={"Accept": "application/vnd.github+json"},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.text


def get_releases() -> list[Release] | None:
    """The repo's published releases (drafts and pre-releases left out), cached like
    get_latest_release. None when GitHub can't be reached."""
    global _releases_cache
    now = time.monotonic()
    with _cache_lock:
        cached = _releases_cache
    if cached is not None and cached[0] > now:
        payload = cached[1]
    else:
        try:
            payload = _fetch_releases_payload()
        except httpx.HTTPError as exc:
            logger.warning("Could not fetch GitHub releases: %s", exc)
            return None
        with _cache_lock:
            _releases_cache = (now + CACHE_TTL_SECONDS, payload)
    try:
        return [
            Release(
                tag_name=item["tag_name"],
                name=item.get("name") or item["tag_name"],
                body=item.get("body") or "",
                html_url=item["html_url"],
                published_at=item.get("published_at"),
            )
            for item in json.loads(payload)
            if not item.get("draft") and not item.get("prerelease")
        ]
    except (ValueError, KeyError, TypeError):
        return None


def get_whats_new(current_version: str, last_seen_version: str | None) -> WhatsNew:
    """The releases since the version whose What's New you last closed, up to the one running.
    `last_seen_version` is null on an install from before What's New: then only the running
    version's notes show. Nothing shows when you've already seen this version, or when the
    running version has no published release (a development build)."""
    current = _parse_version(current_version)
    last = _parse_version(last_seen_version) if last_seen_version else None
    nothing = WhatsNew(current_version=current_version, releases=[], notes_unavailable=False)
    if current is None or (last is not None and last >= current):
        return nothing
    releases = get_releases()
    if releases is None:
        return WhatsNew(current_version=current_version, releases=[], notes_unavailable=True)
    picked = []
    for release in releases:
        version = _parse_version(release.tag_name)
        if version is None or version > current:
            continue
        if (last is None and version == current) or (last is not None and version > last):
            picked.append((version, release))
    picked.sort(key=lambda pair: pair[0], reverse=True)
    if not picked or picked[0][0] != current:
        return nothing
    return WhatsNew(
        current_version=current_version,
        releases=[release for _, release in picked[:_WHATS_NEW_LIMIT]],
        notes_unavailable=False,
    )


def release_url_for(version: str) -> str:
    return f"https://github.com/{GITHUB_REPO}/releases/tag/v{version.removeprefix('v')}"


def _parse_release_payload(payload: str) -> LatestRelease | None:
    try:
        data = json.loads(payload)
        return LatestRelease(tag_name=data["tag_name"], html_url=data["html_url"])
    except (ValueError, KeyError, TypeError):
        return None


def _parse_version(version: str) -> tuple[int, ...] | None:
    """"v1.4.0" / "1.4.0" -> (1, 4, 0). None for anything non-numeric, so a malformed tag
    never crashes the comparison — it just never claims an update is available."""
    try:
        return tuple(int(part) for part in version.removeprefix("v").split("."))
    except ValueError:
        return None


def is_newer(latest_tag: str, current_version: str) -> bool:
    latest = _parse_version(latest_tag)
    current = _parse_version(current_version)
    if latest is None or current is None:
        return False
    return latest > current
