import unittest
from unittest.mock import patch
import source


class Discovery(unittest.TestCase):
    def setUp(self):
        self.run = dict(id=50, run_number=25, path=".github/workflows/release.yml",
                        head_branch="develop", head_sha="abc", event="push",
                        head_repository={"full_name": source.REPO}, conclusion=None)
        self.marker = dict(name="direct-ready", expired=False)
        self.responses = {
            "releases/latest": {"tag_name": "v3.16.0"},
            "commits/refs/tags/nightly-build": {"sha": "abc"},
            "commits/refs/tags/v3.16.0": {"sha": "abc"},
            "actions/workflows/release.yml/runs?event=push&head_sha=abc": {"workflow_runs": [self.run]},
            "actions/runs/50/artifacts?name=direct-ready": {"artifacts": [self.marker]},
        }

    def find(self, channel="nightly"):
        with patch.object(source, "api", self.responses.__getitem__), patch.object(
                source.subprocess, "check_output", return_value="CORE_BASE_VERSION := v3.16.0"):
            return source.find(channel)

    def test_channels(self):
        self.assertEqual(self.find()["tag"], "macos-nightly-25")
        self.assertIsNone(self.find("stable"))
        self.run["head_branch"] = "v3.16.0"
        self.assertEqual(self.find("stable")["build"], "3.16.0")
        self.assertIsNone(self.find())

    def test_wrong_source(self):
        for key, value in dict(path="other", event="pull_request", head_sha="prev",
                               conclusion="cancelled", head_repository={"full_name": "fork"}).items():
            with patch.dict(self.run, {key: value}):
                self.assertIsNone(self.find())

    def test_missing_marker(self):
        for change in ({"expired": True}, {"name": "desktop-direct-mac"}):
            with patch.dict(self.marker, change):
                self.assertIsNone(self.find())
