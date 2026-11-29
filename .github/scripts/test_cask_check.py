#!/usr/bin/env python3
"""Offline tests for cask_check.py: python3 -m unittest discover -s .github/scripts"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List
from unittest import mock

import cask_check

NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)
GH_URL = 'url "https://github.com/acme/app/releases/download/v#{version}/App-#{arch}-#{version}.zip"'


def write_cask(directory: Path, token: str, version: str, url_line: str = GH_URL) -> None:
    (directory / f"{token}.rb").write_text(f'cask "{token}" do\n  version "{version}"\n  {url_line}\nend\n')


def release(tag: str, published_at: str) -> Dict[str, str]:
    return {"tag_name": tag, "published_at": published_at}


class CheckCasksTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.fetched: List[tuple] = []

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_check(self, latest: Dict[str, str], **kwargs) -> List[Dict[str, str]]:
        def fake_fetch(owner: str, repo: str) -> Dict[str, str]:
            self.fetched.append((owner, repo))
            return latest

        opts = {"only": None, "forced_version": None, "cooldown_days": 7}
        opts.update(kwargs)
        with redirect_stdout(io.StringIO()) as out:
            bumps = cask_check.check_casks(self.dir, fetch=fake_fetch, now=NOW, **opts)
        self.output = out.getvalue()
        return bumps

    def test_up_to_date(self) -> None:
        write_cask(self.dir, "app", "2.1.0")
        self.assertEqual(self.run_check(release("v2.1.0", "2026-10-29T00:33:27Z")), [])
        self.assertEqual(self.fetched, [("acme", "app")])
        self.assertIn("up to date", self.output)

    def test_newer_release_past_cooldown(self) -> None:
        write_cask(self.dir, "app", "2.0.12")
        bumps = self.run_check(release("v2.1.0", "2026-10-29T00:33:27Z"))
        self.assertEqual(bumps, [{"token": "app", "current": "2.0.12", "latest": "2.1.0"}])

    def test_newer_release_held_by_cooldown(self) -> None:
        write_cask(self.dir, "app", "2.0.12")
        self.assertEqual(self.run_check(release("v2.1.0", "2026-11-25T00:00:00Z")), [])
        self.assertIn("newer release 2.1.0 is only 4 days old, waiting", self.output)

    def test_older_upstream_is_not_a_bump(self) -> None:
        write_cask(self.dir, "app", "2.1.0")
        self.assertEqual(self.run_check(release("v2.0.12", "2026-09-08T00:00:00Z")), [])

    def test_numeric_not_lexical_compare(self) -> None:
        write_cask(self.dir, "app", "2.9.0")
        bumps = self.run_check(release("2.10.0", "2026-10-01T00:00:00Z"))
        self.assertEqual(bumps[0]["latest"], "2.10.0")

    def test_non_github_url_is_skipped_with_warning(self) -> None:
        write_cask(self.dir, "other", "1.0", 'url "https://example.com/other-#{version}.dmg"')
        self.assertEqual(self.run_check(release("v9.9", "2026-01-01T00:00:00Z")), [])
        self.assertEqual(self.fetched, [])
        self.assertIn("::warning::other", self.output)

    def test_forced_version_skips_discovery_and_cooldown(self) -> None:
        write_cask(self.dir, "app", "2.0.12")
        bumps = self.run_check(release("v0", "2026-11-29T00:00:00Z"), only="app", forced_version="2.1.0")
        self.assertEqual(bumps, [{"token": "app", "current": "2.0.12", "latest": "2.1.0"}])
        self.assertEqual(self.fetched, [])

    def test_only_filters_to_one_cask(self) -> None:
        write_cask(self.dir, "app", "2.0.12")
        write_cask(self.dir, "zzz", "1.0", 'url "https://example.com/zzz.dmg"')
        self.run_check(release("v2.1.0", "2026-10-29T00:33:27Z"), only="app")
        self.assertNotIn("zzz", self.output)

    def test_unknown_cask_errors(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_check(release("v1", "2026-01-01T00:00:00Z"), only="missing")


class ArgValidationTest(unittest.TestCase):
    def assert_rejected(self, argv: List[str]) -> None:
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as ctx:
            with mock.patch("sys.stderr", new=io.StringIO()):
                cask_check.main(argv)
        self.assertEqual(ctx.exception.code, 2)

    def test_rejects_bad_token(self) -> None:
        self.assert_rejected(["--cask", "Foo;rm"])

    def test_rejects_bad_version(self) -> None:
        self.assert_rejected(["--cask", "app", "--version", "1.0;rm -rf"])

    def test_version_requires_cask(self) -> None:
        self.assert_rejected(["--version", "1.0"])


if __name__ == "__main__":
    unittest.main()
