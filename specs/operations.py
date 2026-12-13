"""The map from the logical names in greenlight's own specs to the real command-line tool.

greenlight specifies its own behaviour the way it asks its users to: the features contain no paths, flags or exit
codes; they say `alice runs lint` and `the command fails with violations found`, and this file knows what those
mean. The command under test is `tools/bdd/bdd`, run in a fresh workspace per scenario.

This is the one project-specific file: `run_specs.py` copies it over the adapter's `tests/drivers/operations.py` in a
scaffold of the `python-pytest-bdd` adapter, which is exactly what a user's project does.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(os.environ["GREENLIGHT_REPO"])        # set by run_specs.py
BDD = ["sh", str(REPO / "tools" / "bdd" / "bdd")]


@dataclass(frozen=True)
class Api:
    method: str
    path: str


@dataclass(frozen=True)
class ErrorRule:
    """What a logical error looks like. Any field that is set must match."""
    statuses: tuple[int, ...] = ()
    exception: str = ""
    exit_code: int | None = None
    text: str = ""


API: dict[str, Api] = {}

# A reviewer writing its report in a session: the guard is asked with the Write call (and records what the reviewer
# wrote), then Claude Code reports the agent as finished. The report's text is the file the scenario gave.
REVIEWER_WRITES = """
import json, pathlib, subprocess, sys
bdd, path, agent = sys.argv[1:4]
call = {"tool_name": "Write", "agent_type": agent, "agent_id": "r1",
        "tool_input": {"file_path": path, "content": pathlib.Path(path).read_text(encoding="utf-8")}}
done = subprocess.run(["sh", bdd, "guard"], input=json.dumps(call), text=True, capture_output=True)
sys.stderr.write(done.stderr)
if done.returncode == 0:
    subprocess.run(["sh", bdd, "subagent-stop"], input=json.dumps({"agent_id": "r1", "agent_type": agent}), text=True)
sys.exit(done.returncode)
"""


def reviewer_writes(path: str, agent: str) -> list[str]:
    return [sys.executable, "-c", REVIEWER_WRITES, BDD[1], path, agent]


COMMANDS: dict[str, list[str]] = {
    "lint": [*BDD, "lint"],
    "lock": [*BDD, "lock"],
    "unlock": [*BDD, "unlock"],
    "trace": [*BDD, "trace"],
    "status": [*BDD, "status"],
    "migrate": [*BDD, "migrate"],
    "gate": [*BDD, "gate"],
    "create feature": [*BDD, "state", "init"],
    "next feature id": [*BDD, "state", "next-id"],
    "detect adapters": [*BDD, "init", "--detect"],
    "report": [*BDD, "report"],
    "add the .NET adapter": [*BDD, "adapter", "apply", "dotnet-reqnroll"],
    "add the Node adapter": [*BDD, "adapter", "apply", "ts-cucumber-js"],
    "route": [*BDD, "route"],
    "classify": [*BDD, "classify"],
    "helpers": [*BDD, "helpers"],
    "docs": [*BDD, "docs"],
    "cost": [*BDD, "cost"],
    "subagent stop": [*BDD, "subagent-stop"],
    "doctor": [*BDD, "doctor"],
    "guard": [*BDD, "guard"],
    "init": [*BDD, "init"],
    "add the standards": [*BDD, "init", "--standards"],
    "refresh the records": [*BDD, "init", "--refresh"],
    "approve": [*BDD, "approve"],
    "the prompt check": [*BDD, "tripwire", "--accept"],
    "the tool-call check": [*BDD, "tripwire"],
    "the approval hook": [*BDD, "approve", "--from-hook"],
    "gallery": [*BDD, "gallery"],
    "change": [*BDD, "change"],
    "design": [*BDD, "design"],
    "check": [*BDD, "check"],
    "start a repository": ["git", "init", "-q"],
    "the design review by the ui-reviewer": reviewer_writes(".bdd/design-reviews/design-ui-reviewer.md",
                                                            "greenlight:ui-reviewer"),
}

LIB: dict[str, str] = {}

# Files a scenario can create or look at, by logical name. Each is relative to the scenario's workspace.
FILES: dict[str, str] = {
    "project config": ".bdd/config.toml",
    "project settings": ".claude/settings.json",
    "newer project config": ".bdd/config.toml",
    "rules": ".bdd/features/FEAT-007-discounts/rules.md",
    "test design": ".bdd/features/FEAT-007-discounts/test-design.md",
    "tasks": ".bdd/features/FEAT-007-discounts/tasks.md",
    "helpers record": ".bdd/helpers.json",
    "docs record": ".bdd/features/FEAT-007-discounts/docs-consulted.json",
    "feature file": "features/discounts.feature",
    "discounts state": ".bdd/features/FEAT-007-discounts/state.json",
    "step file": "steps/steps.py",
    "lock record": ".bdd/features/FEAT-007-discounts/lock.json",
    "second feature file": "features/refunds.feature",
    "second rules": ".bdd/features/FEAT-008-refunds/rules.md",
    "second step file": "steps/refunds.py",
    "second lock record": ".bdd/features/FEAT-008-refunds/lock.json",
    "support file": "steps/conftest.py",
    "plumbing lock record": ".bdd/plumbing.lock.json",
    "package manifest": "package.json",
    "pubspec manifest": "pubspec.yaml",
    "python project": "pyproject.toml",
    "go module": "go.mod",
    "typescript config": "tsconfig.json",
    "sources record": ".bdd/sources.toml",
    "design system": "design/DESIGN.md",
    "design inventory": "design/inventory.md",
    "design screen": "design/screens/home.html",
    "design tokens": "design/tokens.json",
    "design token styles": "design/tokens.css",
    "design flows": "design/flows.html",
    "product description": "design/PRODUCT.md",
    "gallery": "design/gallery.html",
    "product spec": "product-spec.md",
    "product map": ".bdd/product.md",
    "architecture": ".bdd/architecture.md",
    "design review": ".bdd/design-reviews/design-ui-reviewer.md",
    "design record": ".bdd/design-stage.json",
    "design lock record": ".bdd/design.lock.json",
    "company state": ".bdd/features/FEAT-001-company-profile/state.json",
    "company rules": ".bdd/features/FEAT-001-company-profile/rules.md",
    "technical design": ".bdd/features/FEAT-001-company-profile/design.md",
    "company code review": ".bdd/features/FEAT-001-company-profile/reviews/design-code-reviewer.md",
    "second state": ".bdd/features/FEAT-002-error-wording/state.json",
    "second technical design": ".bdd/features/FEAT-002-error-wording/design.md",
    "example source": "src/orders/form.ts",
    "sign-in feature file": "features/sign-in.feature",
    "sign-in state": ".bdd/features/FEAT-001-sign-in/state.json",
    "sign-in rules": ".bdd/features/FEAT-001-sign-in/rules.md",
    "sign-in design": ".bdd/features/FEAT-001-sign-in/design.md",
    "sign-in tasks": ".bdd/features/FEAT-001-sign-in/tasks.md",
    "sign-in code review": ".bdd/features/FEAT-001-sign-in/reviews/T-001.1-code-reviewer.md",
    "sign-in ui review": ".bdd/features/FEAT-001-sign-in/reviews/T-001.2-ui-reviewer.md",
    "sign-in quality result": ".bdd/.runs/FEAT-001/quality.json",
    ".NET lock file": "tests/packages.lock.json",
    "Node lock file": "tests/pnpm-lock.yaml",
    "first feature state": ".bdd/features/FEAT-001-sign-in/state.json",
    "second feature state": ".bdd/features/FEAT-002-sign-up/state.json",
    "discounts state": ".bdd/features/FEAT-007-discounts/state.json",
    "recorded run": ".bdd/.runs/FEAT-007/latest.json",
    "agent notes": ".bdd/.runs/agents.jsonl",
    "agent transcript": "transcripts/project/s/subagents/agent-x.jsonl",
    "session transcript": "transcripts/project/s.jsonl",
    "plugin manifest": "plugin/.claude-plugin/plugin.json",
    "plugin guard": "plugin/tools/bdd/bddlib/guard.py",
    "updated plugin manifest": "claude-home/plugins/cache/gl/greenlight/1.2.2/.claude-plugin/plugin.json",
    "copied plugin manifest": "plugin-copy/.claude-plugin/plugin.json",
    "copied plugin guard": "plugin-copy/tools/bdd/bddlib/guard.py",
    "acknowledging session transcript": "claude-home/projects/project/s.jsonl",
    "integrity record": ".bdd/.integrity/violations.json",
    "Claude Code plugin record": "claude-home/plugins/installed_plugins.json",
    "call record": ".bdd/.integrity/calls.json",
}

ERRORS: dict[str, ErrorRule] = {
    "usage error": ErrorRule(exit_code=2),
    "violations found": ErrorRule(exit_code=1),
    "refused": ErrorRule(exit_code=2),
    "integrity violation": ErrorRule(exit_code=2, text="integrity check failed"),
}
