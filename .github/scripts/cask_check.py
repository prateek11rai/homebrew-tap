#!/usr/bin/env python3
"""
Find casks in Casks/ whose upstream GitHub release is newer than the pinned version.

A newer release is only reported once it has been public for COOLDOWN_DAYS.
Writes `bumps` (JSON list of {token, current, latest}) and `count` to $GITHUB_OUTPUT.

Usage:
  cask_check.py                              # check every cask
  cask_check.py --cask <token>               # check one cask
  cask_check.py --cask <token> --version <v> # force <v>, skipping discovery and cooldown
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

COOLDOWN_DAYS = 7

TOKEN_RE = re.compile(r"^[a-z0-9-]+$")
VERSION_ARG_RE = re.compile(r"^[0-9][0-9A-Za-z.+-]*$")
CASK_VERSION_RE = re.compile(r'^\s*version\s+"([^"]+)"', re.MULTILINE)
CASK_URL_RE = re.compile(r'^\s*url\s+"([^"]+)"', re.MULTILINE)
GITHUB_RELEASE_URL_RE = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/releases/download/")
DEFAULT_CASKS_DIR = Path(__file__).resolve().parents[2] / "Casks"

Release = Dict[str, str]


def fetch_latest_release(owner: str, repo: str) -> Release:
    req = urllib.request.Request(
        f"https://api.github.com/repos/{owner}/{repo}/releases/latest",
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "homebrew-tap-cask-check",
        },
    )
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return {"tag_name": data["tag_name"], "published_at": data["published_at"]}


def version_key(version: str) -> Tuple[Tuple[int, int, str], ...]:
    parts = re.split(r"[.+-]", version)
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in parts)


def is_newer(latest: str, current: str) -> bool:
    return version_key(latest) > version_key(current)


def parse_cask(path: Path) -> Tuple[Optional[str], Optional[Tuple[str, str]]]:
    text = path.read_text()
    version_match = CASK_VERSION_RE.search(text)
    url_match = CASK_URL_RE.search(text)
    version = version_match.group(1) if version_match else None
    repo = None
    if url_match:
        gh = GITHUB_RELEASE_URL_RE.match(url_match.group(1))
        if gh:
            repo = (gh.group(1), gh.group(2))
    return version, repo


def check_casks(
    casks_dir: Path,
    only: Optional[str],
    forced_version: Optional[str],
    cooldown_days: int,
    fetch: Callable[[str, str], Release] = fetch_latest_release,
    now: Optional[datetime] = None,
) -> List[Dict[str, str]]:
    now = now or datetime.now(timezone.utc)
    paths = sorted(casks_dir.glob("*.rb"))
    if only:
        paths = [p for p in paths if p.stem == only]
        if not paths:
            raise SystemExit(f"error: no cask named '{only}' in {casks_dir}")

    bumps = []
    for path in paths:
        token = path.stem
        current, repo = parse_cask(path)
        if current is None:
            print(f"::warning::{token}: no plain `version \"...\"` stanza, skipping")
            continue

        if forced_version:
            if forced_version == current:
                print(f"{token}: already at forced version {current}")
            else:
                print(f"{token}: forced bump {current} -> {forced_version} (discovery and cooldown skipped)")
                bumps.append({"token": token, "current": current, "latest": forced_version})
            continue

        if repo is None:
            print(f"::warning::{token}: url is not a GitHub release download, skipping")
            continue

        release = fetch(*repo)
        latest = release["tag_name"].removeprefix("v")
        if not VERSION_ARG_RE.match(latest):
            print(f"::warning::{token}: unexpected upstream tag '{release['tag_name']}', skipping")
            continue
        if not is_newer(latest, current):
            print(f"{token}: up to date at {current} (latest upstream {latest})")
            continue

        published = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
        age_days = (now - published).days
        if age_days < cooldown_days:
            print(f"{token}: newer release {latest} is only {age_days} days old, waiting (cooldown {cooldown_days} days)")
            continue

        print(f"{token}: bump {current} -> {latest} (released {age_days} days ago)")
        bumps.append({"token": token, "current": current, "latest": latest})
    return bumps


def write_outputs(bumps: List[Dict[str, str]]) -> None:
    output_file = os.environ.get("GITHUB_OUTPUT")
    if not output_file:
        return
    with open(output_file, "a") as f:
        f.write(f"bumps={json.dumps(bumps, separators=(',', ':'))}\n")
        f.write(f"count={len(bumps)}\n")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cask", default="", help="limit to one cask token")
    parser.add_argument("--version", default="", help="force this version (requires --cask)")
    parser.add_argument("--casks-dir", type=Path, default=DEFAULT_CASKS_DIR)
    parser.add_argument("--cooldown-days", type=int, default=COOLDOWN_DAYS)
    args = parser.parse_args(argv)

    if args.cask and not TOKEN_RE.match(args.cask):
        parser.error("--cask must match ^[a-z0-9-]+$")
    if args.version:
        if not VERSION_ARG_RE.match(args.version):
            parser.error("--version must match ^[0-9][0-9A-Za-z.+-]*$")
        if not args.cask:
            parser.error("--version requires --cask")

    try:
        bumps = check_casks(args.casks_dir, args.cask or None, args.version or None, args.cooldown_days)
    except urllib.error.HTTPError as e:
        print(f"::error::GitHub API request failed: HTTP {e.code} {e.reason}")
        return 1
    except urllib.error.URLError as e:
        print(f"::error::GitHub API request failed: {e.reason}")
        return 1

    print(f"\n{len(bumps)} cask(s) to bump: {json.dumps(bumps)}")
    write_outputs(bumps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
