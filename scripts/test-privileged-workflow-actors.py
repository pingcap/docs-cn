"""Test authorization guards on privileged workflows."""

import os
import re
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]


def load_workflow(workflow_name):
    """Load a workflow without evaluating any GitHub expressions."""
    workflow_path = ROOT / ".github/workflows" / workflow_name
    return yaml.safe_load(workflow_path.read_text())


def load_job(workflow_name, job_name):
    """Load a job definition from a workflow."""
    return load_workflow(workflow_name)["jobs"][job_name]


class PrivilegedWorkflowActorTest(unittest.TestCase):
    def test_shared_authorization_allowlists_exactly_the_expected_accounts(self):
        step = load_job("authorize-privileged-workflow.yml", "authorize")["steps"][0]
        # Bash removes backslash-newline pairs before parsing the case pattern.
        run = step["run"].replace("\\\n", "")
        allowed_ids = re.findall(
            r'\bcase\s+"\$account_id"\s+in\s+([0-9]+(?:\s*\|\s*[0-9]+)*)\)\s*;;', run,
        )
        self.assertEqual(len(allowed_ids), 1)
        self.assertCountEqual(re.findall(r"[0-9]+", allowed_ids[0]), ["30922556", "79440533", "47792576"])

    def test_gate_checks_current_permission_and_rerun_initiator(self):
        gate = load_job("authorize-privileged-workflow.yml", "authorize")["steps"][0]
        mock_api = """
gh() {
    case "$2" in
        */attempts/2)
            printf '{"triggering_actor":{"login":"rerunner","id":%s}}' "$RERUN_ID"
            ;;
        */collaborators/renamed/permission)
            printf '{"user":{"id":%s},"permission":"%s"}' "$API_ID" "$ROLE"
            ;;
        */collaborators/rerunner/permission)
            printf '{"user":{"id":%s},"permission":"%s"}' "$RERUN_ID" "$RERUN_ROLE"
            ;;
        *) return 1 ;;
    esac
}
"""
        repo = "pingcap/docs-cn"
        ref = "refs/heads/release-8.5"
        bot = {"ACTOR_ID": "108142056", "GITHUB_ACTOR": "ti-chi-bot[bot]"}
        cases = (
            ("merge app", bot, True),
            ("maintainer", {}, True),
            ("media upload", {"GITHUB_WORKFLOW_REF": f"{repo}/.github/workflows/media.yml@{ref}"}, True),
            ("fork", {"GITHUB_REPOSITORY": "fork/docs"}, False),
            ("unexpected caller", {"GITHUB_WORKFLOW_REF": "other"}, False),
            ("unprotected branch", {**bot, "GITHUB_REF_PROTECTED": "false"}, False),
            ("wrong branch", {
                "GITHUB_REF": "refs/heads/master",
                "GITHUB_WORKFLOW_REF": f"{repo}/.github/workflows/dispatch.yml@refs/heads/master",
            }, False),
            ("manual event", {**bot, "GITHUB_EVENT_NAME": "workflow_dispatch"}, False),
            ("mismatched login", {"ACTOR_ID": "108142056"}, False),
            ("unknown pusher", {"ACTOR_ID": "42", "API_ID": "42"}, False),
            ("lost write access", {"ROLE": "read"}, False),
            ("reassigned login", {"API_ID": "42"}, False),
            ("maintainer rerun", {**bot, "GITHUB_RUN_ATTEMPT": "2"}, True),
            ("app rerun", {**bot, "GITHUB_RUN_ATTEMPT": "2", "RERUN_ID": "108142056"}, False),
            ("read-only rerun", {"GITHUB_RUN_ATTEMPT": "2", "RERUN_ROLE": "read"}, False),
        )
        with TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            for name, overrides, allowed in cases:
                with self.subTest(case=name):
                    output.write_text("")
                    env = {
                        **os.environ,
                        "GITHUB_REPOSITORY": repo,
                        "GITHUB_REF": ref,
                        "GITHUB_EVENT_NAME": "push",
                        "GITHUB_ACTOR": "renamed",
                        "GITHUB_REF_PROTECTED": "true",
                        "GITHUB_WORKFLOW_REF": f"{repo}/.github/workflows/dispatch.yml@{ref}",
                        "GITHUB_RUN_ID": "123",
                        "GITHUB_RUN_ATTEMPT": "1",
                        "GITHUB_OUTPUT": str(output),
                        "ACTOR_ID": "30922556",
                        "API_ID": "30922556",
                        "ROLE": "admin",
                        "RERUN_ID": "79440533",
                        "RERUN_ROLE": "write",
                        **overrides,
                    }
                    result = subprocess.run(
                        ["bash", "-c", mock_api + gate["run"]],
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )
                    self.assertEqual(result.returncode == 0, allowed, result.stderr)
                    expected = f"attempt={env['GITHUB_RUN_ATTEMPT']}\n" if allowed else ""
                    self.assertEqual(output.read_text(), expected)

    def test_privileged_jobs_require_the_shared_authorization_workflow(self):
        for filename, job_name in (
            ("dispatch.yml", "trigger"),
            ("media.yml", "upload"),
        ):
            with self.subTest(workflow=filename):
                workflow = load_workflow(filename)
                events = workflow.get("on", workflow.get(True))
                self.assertIn("release-8.5", events["push"]["branches"])
                gate = workflow["jobs"]["authorize"]
                self.assertEqual(
                    gate["uses"],
                    "./.github/workflows/authorize-privileged-workflow.yml",
                )
                self.assertEqual(gate["permissions"], {"actions": "read"})
                self.assertNotIn("secrets", gate)
                self.assertEqual(workflow["jobs"][job_name]["needs"], "authorize")
                self.assertEqual(
                    workflow["jobs"][job_name]["if"],
                    "needs.authorize.outputs.attempt == github.run_attempt",
                )

    def test_cdn_refresh_requires_current_authorization_and_upload(self):
        job = load_job("media.yml", "cdn-refresh")
        self.assertCountEqual(job["needs"], ["authorize", "upload"])
        self.assertEqual(job["if"], "needs.authorize.outputs.attempt == github.run_attempt")


if __name__ == "__main__":
    unittest.main()
