"""Regression checks for repository and documentation defaults."""

from pathlib import Path
import re

import yaml


ROOT = Path(__file__).resolve().parents[1]

owners = yaml.safe_load((ROOT / "OWNERS").read_text())
automation_approvers = {"lilin90", "qiancai", "shhdgit"}
for path in ("OWNERS", "OWNERS_ALIASES", "latest_translation_commit.json"):
    matches = [
        set(policy["approvers"])
        for pattern, policy in owners["filters"].items()
        if "approvers" in policy and re.search(pattern, path)
    ]
    assert matches == [automation_approvers], (path, matches)
    assert not owners.get("approvers"), owners.get("approvers")

aliases = yaml.safe_load((ROOT / "OWNERS_ALIASES").read_text())["aliases"]
shadowed = automation_approvers.intersection(alias.casefold() for alias in aliases)
assert not shadowed, shadowed


ci_workflow = (ROOT / ".github/workflows/ci.yaml").read_text()
install_commands = [
    line.split("#", 1)[0]
    for line in ci_workflow.splitlines()
    if re.search(r"\bnpm\s+ci\b", line.split("#", 1)[0])
]
assert install_commands
assert all(
    re.search(r"(?:^|\s)--ignore-scripts(?:=true)?(?:\s|$)", command)
    for command in install_commands
)
assert all("--include=dev" in command for command in install_commands)

deployment = (ROOT / "check-before-deployment.md").read_text()
permission_commands = [
    line.strip()
    for line in deployment.splitlines()
    if re.search(r"\bchmod\b", line)
]
unsafe_permission_patterns = (
    re.compile(r"\bchmod\b[^\n]*\b[0-7]{2,3}[2367]\b"),
    re.compile(r"\b(?:a|ugo|go|g|o)[+=][^\s,]*w"),
)
assert not any(
    pattern.search(command)
    for command in permission_commands
    for pattern in unsafe_permission_patterns
)
assert "sudo install -d -o tidb -g tidb -m 700" in deployment
assert "sudo chmod -R u=rwX,go=" in deployment

dm_quick_start = (ROOT / "dm/quick-start-with-dm.md").read_text()
assert "--nogpgcheck" not in dm_quick_start
assert "不要通过禁用签名验证来绕过错误" in dm_quick_start

vector_quick_start = (ROOT / "ai/vector-search-get-started-using-python.md").read_text()
model_calls = re.findall(
    r"SentenceTransformer\s*\((.*?)\)", vector_quick_start, re.DOTALL
)
assert model_calls
assert all(
    re.search(r"\btrust_remote_code\s*=\s*False\b", call)
    for call in model_calls
)
assert not any(
    re.search(r"\btrust_remote_code\s*=\s*True\b", call)
    for call in model_calls
)

print("safer default checks passed")
