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

    @patch.dict("os.environ", GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_RUN_ATTEMPT="1")
    def test_pinned_recovery(self):
        sha = "96f7edcc74292e37dbda6d57e19dc9057eaf7573"
        run = dict(id=52591892259, run_attempt=1, event="workflow_dispatch",
                   path=".github/workflows/release.yml", head_branch="release/3.17.0-direct-sign",
                   head_sha="5ac90babb907346b480d6b8862a4b937b6c1498c",
                   head_repository={"full_name": source.REPO}, status="completed", conclusion="success")
        self.responses.update({"releases/latest": {"tag_name":"v3.17.0"},
            "commits/refs/tags/v3.17.0":{"sha":sha}, "actions/runs/52591892259":run,
            "actions/runs/52591892259/artifacts?name=direct-ready":{"artifacts":[self.marker]},
            "actions/workflows/release.yml/runs?event=push&head_sha="+sha:{"workflow_runs":[]}})
        self.assertEqual(self.find("stable")["sha"], sha)
        for env in ({"GITHUB_EVENT_NAME":"schedule"}, {"GITHUB_RUN_ATTEMPT":"2"}):
            with patch.dict("os.environ", env):
                self.assertIsNone(self.find("stable"))
        for key in run:
            with patch.dict(run, {key: None}):
                self.assertIsNone(self.find("stable"))
        self.marker["expired"] = True
        self.assertIsNone(self.find("stable"))
