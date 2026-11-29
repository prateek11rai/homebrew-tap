#!/usr/bin/env python3
"""Offline tests for bump.py --check: python3 -m unittest discover -s .github/scripts"""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Dict, List, Set
from unittest import mock

import bump

TEMPLATE = "https://cdn.example.com/tool-{version}-darwin-arm64.zip"


def package(name: str = "tool", current: str = "1.5.0") -> Dict:
    return {
        "name": name,
        "formula_path": f"Formula/{name}/{name}.rb",
        "current_version": current,
        "version_check": {"type": "cdn_url_probe", "url_template": TEMPLATE},
        "artifacts": {"darwin_arm64": {"url_template": TEMPLATE}},
    }


def cdn_with(versions: Set[str]):
    published = {TEMPLATE.replace("{version}", v) for v in versions}
    return lambda url: url in published


class ProbeTest(unittest.TestCase):
    def test_walks_patch_then_minor(self) -> None:
        with mock.patch.object(bump, "check_url_exists", cdn_with({"1.5.1", "1.5.2", "1.6.0"})):
            self.assertEqual(bump.probe_latest_version(package()), "1.6.0")

    def test_nothing_newer(self) -> None:
        with mock.patch.object(bump, "check_url_exists", cdn_with(set())):
            self.assertIsNone(bump.probe_latest_version(package()))


class CheckPackagesTest(unittest.TestCase):
    def run_check(self, packages: List[Dict], **kwargs) -> List[Dict[str, str]]:
        with redirect_stdout(io.StringIO()) as out:
            result = bump.check_packages(packages, **kwargs)
        self.output = out.getvalue()
        return result

    def test_up_to_date(self) -> None:
        self.assertEqual(self.run_check([package()], probe=lambda p: None), [])
        self.assertIn("Up to date", self.output)

    def test_same_version_is_not_a_bump(self) -> None:
        self.assertEqual(self.run_check([package()], probe=lambda p: "1.5.0"), [])

    def test_reports_bump(self) -> None:
        bumps = self.run_check([package()], probe=lambda p: "1.6.0")
        self.assertEqual(bumps, [{"name": "tool", "current": "1.5.0", "latest": "1.6.0"}])

    def test_only_filters(self) -> None:
        bumps = self.run_check([package("tool"), package("other")], only="other", probe=lambda p: "9.0.0")
        self.assertEqual([b["name"] for b in bumps], ["other"])

    def test_unknown_package_exits(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_check([package()], only="missing", probe=lambda p: None)

    def test_forced_version_skips_probe(self) -> None:
        def no_probe(pkg: Dict) -> str:
            raise AssertionError("probe must not run")

        bumps = self.run_check([package()], only="tool", forced_version="1.7.0", probe=no_probe)
        self.assertEqual(bumps, [{"name": "tool", "current": "1.5.0", "latest": "1.7.0"}])


class VersionedFormulaTemplateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.base = self.root / "Formula" / "tool" / "tool.rb"
        self.base.parent.mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def generate(self, base_text: str) -> str:
        self.base.write_text(base_text)
        with mock.patch.object(bump, "REPO_ROOT", self.root), redirect_stdout(io.StringIO()):
            path = bump.create_versioned_formula(self.base, "tool", "1.6", "1.6.0", "https://a", "a" * 64,
                                                 "https://b", "b" * 64)
        return path.read_text()

    def test_reuses_capitalised_main_desc_and_modern_asserts(self) -> None:
        text = self.generate('class Tool < Formula\n  desc "Tool server"\nend\n')
        self.assertIn('desc "Tool server (1.6 branch)"', text)
        self.assertIn('assert_path_exists bin/"agy_acp_server.par"', text)
        self.assertIn('assert_path_exists bin/"localharness_external"', text)
        self.assertNotIn("assert_predicate", text)
        self.assertIn("class ToolAT16 < Formula", text)

    def test_falls_back_to_capitalised_name(self) -> None:
        self.assertIn('desc "Tool (1.6 branch)"', self.generate("class Tool < Formula\nend\n"))


class MainCheckModeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.packages_file = self.root / "packages.json"
        self.packages_file.write_text(json.dumps({"packages": [package()]}, indent=2) + "\n")
        self.output_file = self.root / "github_output"
        self.output_file.write_text("")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_main(self, argv: List[str], cdn: Set[str]) -> str:
        before = self.packages_file.read_text()
        with mock.patch.object(bump, "PACKAGES_FILE", self.packages_file), \
                mock.patch.object(bump, "check_url_exists", cdn_with(cdn)), \
                mock.patch.object(bump, "calculate_sha256", side_effect=AssertionError("no downloads in --check")), \
                mock.patch.object(bump, "update_formula", side_effect=AssertionError("no writes in --check")), \
                mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(self.output_file)}), \
                mock.patch("sys.argv", ["bump.py", *argv]), \
                redirect_stdout(io.StringIO()):
            bump.main()
        self.assertEqual(self.packages_file.read_text(), before)
        return self.output_file.read_text()

    def test_check_up_to_date_writes_false(self) -> None:
        self.assertEqual(self.run_main(["--check"], set()), "updated=false\nbumps=[]\n")

    def test_check_finds_update_without_writing(self) -> None:
        out = self.run_main(["--check"], {"1.5.1"})
        self.assertIn("updated=true\n", out)
        self.assertIn('"latest":"1.5.1"', out)

    def test_check_forced_version(self) -> None:
        out = self.run_main(["--check", "--package", "tool", "--version", "2.0.0"], set())
        self.assertIn("updated=true\n", out)
        self.assertIn('"latest":"2.0.0"', out)

    def test_check_version_requires_package(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_main(["--check", "--version", "2.0.0"], set())


if __name__ == "__main__":
    unittest.main()
