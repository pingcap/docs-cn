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
        bot = {"ACTOR_ID": "108142056", "GITHUB_ACTOR": "ti-chi-bot[bot]"}
        push = {"GITHUB_EVENT_NAME": "push"}
        schedule = {"GITHUB_EVENT_NAME": "schedule"}
        cases = (
            ("authorized renamed commenter", {}, True),
            ("authorized manual dispatch", {"GITHUB_EVENT_NAME": "workflow_dispatch"}, True),
            ("authorized repository dispatch", {"GITHUB_EVENT_NAME": "repository_dispatch"}, True),
            ("unauthorized manual dispatch", {
                "GITHUB_EVENT_NAME": "workflow_dispatch", "ACTOR_ID": "42",
            }, False),
            ("unauthorized repository dispatch", {
                "GITHUB_EVENT_NAME": "repository_dispatch", "ACTOR_ID": "42",
            }, False),
            ("read-only repository dispatcher", {
                "GITHUB_EVENT_NAME": "repository_dispatch", "ROLE": "read",
            }, False),
            ("fork manual dispatch", {
                "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REPOSITORY": "fork/docs-cn",
            }, False),
            ("fork repository dispatch", {
                "GITHUB_EVENT_NAME": "repository_dispatch", "GITHUB_REPOSITORY": "fork/docs-cn",
            }, False),
            ("fork scheduled run", {
                "GITHUB_EVENT_NAME": "schedule", "GITHUB_REPOSITORY": "fork/docs-cn",
            }, False),
            ("public commenter", {"ACTOR_ID": "42", "COMMENT_AUTHOR_ID": "42"}, False),
            ("read-only allowlisted account", {
                "ACTOR_ID": "47792576", "COMMENT_AUTHOR_ID": "47792576",
                "API_ID": "47792576", "ROLE": "read",
            }, False),
            ("reassigned login", {"API_ID": "42"}, False),
            ("different comment author", {"COMMENT_AUTHOR_ID": "42"}, False),
            ("non-master dispatch", {
                "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/test",
            }, False),
            ("scheduled maintainer", schedule, True),
            ("scheduled merge app", {**schedule, **bot}, True),
            ("unknown scheduler", {**schedule, "ACTOR_ID": "42"}, False),
            ("former scheduler", {**schedule, "ROLE": "read"}, False),
            ("unprotected schedule", {**schedule, "GITHUB_REF_PROTECTED": "false"}, False),
            ("merge app push", {**push, **bot}, True),
            ("maintainer release push", {
                **push, "GITHUB_REF": "refs/heads/release-8.5",
                "GITHUB_WORKFLOW_REF": "pingcap/docs-cn/.github/workflows/media.yml@refs/heads/release-8.5",
            }, True),
            ("unknown pusher", {**push, "ACTOR_ID": "42"}, False),
            ("unprotected push", {**push, **bot, "GITHUB_REF_PROTECTED": "false"}, False),
            ("fork push", {**push, **bot, "GITHUB_REPOSITORY": "fork/docs-cn"}, False),
            ("unrelated workflow", {**push, **bot, "GITHUB_WORKFLOW_REF": "other"}, False),
            ("tag push", {
                **push, **bot, "GITHUB_REF": "refs/tags/master",
                "GITHUB_WORKFLOW_REF": "pingcap/docs-cn/.github/workflows/dispatch.yml@refs/tags/master",
            }, False),
            ("mismatched app login", {**push, "ACTOR_ID": "108142056"}, False),
            ("manual app dispatch", {**bot, "GITHUB_EVENT_NAME": "workflow_dispatch"}, False),
            ("unauthorized push rerun", {
                **push, **bot, "GITHUB_RUN_ATTEMPT": "2", "RERUN_ID": "108142056",
            }, False),
            ("non-master scheduled run", {
                "GITHUB_EVENT_NAME": "schedule", "GITHUB_REF": "refs/heads/test",
            }, False),
            ("non-master repository dispatch", {
                "GITHUB_EVENT_NAME": "repository_dispatch", "GITHUB_REF": "refs/heads/test",
            }, False),
            ("tag dispatch", {
                "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/tags/master",
            }, False),
            ("unexpected event", {"GITHUB_EVENT_NAME": "pull_request"}, False),
            ("authorized rerun", {"GITHUB_RUN_ATTEMPT": "2"}, True),
            ("unauthorized rerun", {"GITHUB_RUN_ATTEMPT": "2", "RERUN_ROLE": "read"}, False),
            ("original actor loses access", {"GITHUB_RUN_ATTEMPT": "2", "ROLE": "read"}, False),
            ("unauthorized scheduled rerun", {
                "GITHUB_EVENT_NAME": "schedule", "GITHUB_RUN_ATTEMPT": "2", "RERUN_ID": "42",
            }, False),
            ("unauthorized repository dispatch rerun", {
                "GITHUB_EVENT_NAME": "repository_dispatch", "GITHUB_RUN_ATTEMPT": "2",
                "RERUN_ID": "42",
            }, False),
        )
        with TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            for name, overrides, allowed in cases:
                with self.subTest(case=name):
                    output.write_text("")
                    env = {
                        **os.environ,
                        "GITHUB_REPOSITORY": "pingcap/docs-cn",
                        "GITHUB_REF": "refs/heads/master",
                        "GITHUB_EVENT_NAME": "issue_comment",
                        "GITHUB_ACTOR": "renamed",
                        "GITHUB_REF_PROTECTED": "true",
                        "GITHUB_WORKFLOW_REF": "pingcap/docs-cn/.github/workflows/dispatch.yml@refs/heads/master",
                        "GITHUB_RUN_ID": "123",
                        "GITHUB_RUN_ATTEMPT": "1",
                        "GITHUB_OUTPUT": str(output),
                        "ACTOR_ID": "30922556",
                        "COMMENT_AUTHOR_ID": "30922556",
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
            ("doc_review.yml", "review"),
            ("sync-ai-docs-en-to-zh.yml", "translate"),
            ("sync-doc-pr-en-to-zh.yml", "sync-docs"),
            ("flush.yaml", "flush-pdf"),
            ("flush-version.yaml", "flush-pdf"),
            ("link.yaml", "linkChecker"),
            ("keywords.yaml", "check-keywords"),
        ):
            with self.subTest(workflow=filename):
                workflow = load_workflow(filename)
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

    def test_link_issue_creation_requires_current_authorization_and_a_failed_scan(self):
        job = load_job("link.yaml", "createIssue")
        self.assertCountEqual(job["needs"], ["authorize", "linkChecker"])
        self.assertEqual(
            job["if"],
            "${{ always() && needs.authorize.result == 'success' && "
            "needs.authorize.outputs.attempt == github.run_attempt && "
            "needs.linkChecker.result == 'failure' && "
            "needs.linkChecker.outputs.report_artifact_id != '' }}",
        )

    def test_keywords_issue_write_permission_requires_authorization(self):
        workflow = load_workflow("keywords.yaml")
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        job = load_job("keywords.yaml", "check-keywords")
        self.assertEqual(
            job["permissions"],
            {"contents": "read", "issues": "write"},
        )

    def test_ai_sync_keeps_concurrency_scoped_to_translation(self):
        workflow = load_workflow("sync-ai-docs-en-to-zh.yml")
        self.assertNotIn("concurrency", workflow)
        self.assertEqual(
            workflow["jobs"]["translate"]["concurrency"],
            {"group": "sync-ai-docs-en-to-zh", "cancel-in-progress": True},
        )

    def test_ci_uses_read_only_repository_permissions(self):
        permissions = load_workflow("ci.yaml")["permissions"]
        self.assertEqual(permissions, {"contents": "read"})


if __name__ == "__main__":
    unittest.main()
