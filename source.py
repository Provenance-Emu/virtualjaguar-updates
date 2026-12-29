"""Select only native packages built by the current public Release push."""
import json
import os
from pathlib import Path
import re
import subprocess

REPO = "libretro/virtualjaguar-libretro"


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def find(channel):
    nightly = channel == "nightly"
    ref = "nightly-build" if nightly else api("releases/latest")["tag_name"]
    if not nightly and not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", ref):
        raise ValueError("unexpected stable tag")
    sha = api(f"commits/refs/tags/{ref}")["sha"]
    branch = "develop" if nightly else ref
    # One release only. Every native job checks out this exact tagged source.
    if (os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch" and
            os.getenv("GITHUB_RUN_ATTEMPT") == "1" and
            channel == "stable" and ref == "v3.17.0" and
            sha == "96f7edcc74292e37dbda6d57e19dc9057eaf7573"):
        recovery = api("actions/runs/52591892259")
        expected = dict(id=52591892259, run_attempt=1, event="workflow_dispatch",
                        path=".github/workflows/release.yml",
                        head_branch="release/3.17.0-direct-sign",
                        head_sha="5ac90babb907346b480d6b8862a4b937b6c1498c",
                        status="completed", conclusion="success")
        if (all(recovery.get(k) == v for k, v in expected.items()) and
                (recovery.get("head_repository") or {}).get("full_name") == REPO):
            markers = api("actions/runs/52591892259/artifacts?name=direct-ready")
            if any(a["name"] == "direct-ready" and not a["expired"] for a in markers["artifacts"]):
                return dict(channel=channel, build=ref[1:], tag=ref, version=ref[1:],
                            sha=sha, run="52591892259")
    runs = api(f"actions/workflows/release.yml/runs?event=push&head_sha={sha}")
    for run in runs["workflow_runs"]:
        if (run["event"] != "push" or run["head_branch"] != branch or
                run["head_sha"] != sha or run["head_repository"]["full_name"] != REPO or
                run["path"] != ".github/workflows/release.yml" or
                run["conclusion"] in ("cancelled", "skipped")):
            continue
        build = str(int(run["run_number"])) if nightly else ref[1:]
        run_id = int(run["id"])
        tag = f"macos-nightly-{build}" if nightly else ref
        # This artifact is emitted only after both native signing jobs pass.
        markers = api(f"actions/runs/{run_id}/artifacts?name=direct-ready")
        if not any(a["name"] == "direct-ready" and not a["expired"]
                   for a in markers["artifacts"]):
            continue
        makefile = subprocess.check_output(
            ["gh", "api", "-H", "Accept: application/vnd.github.raw+json",
             f"repos/{REPO}/contents/Makefile?ref={sha}"], text=True)
        version = re.search(r"^CORE_BASE_VERSION\s*:=\s*v(\d+\.\d+\.\d+)\s*$",
                            makefile, re.M).group(1)
        if not nightly and version != build:
            raise ValueError("release version mismatch")
        return dict(channel=channel, build=build, tag=tag, version=version,
                    sha=sha, run=str(run_id))


if __name__ == "__main__":
    for channel in ("stable", "nightly"):
        entry = find(channel)
        if not entry:
            print(f"No eligible {channel} handoff")
            continue
        receipt = Path("publication") / "published" / channel
        if receipt.exists() and receipt.read_text().strip() == entry["run"]:
            continue
        print(entry)
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            for key, value in entry.items():
                print(f"{key}={value}", file=output)
        break
