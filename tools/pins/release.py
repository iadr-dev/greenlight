#!/usr/bin/env python3
"""Prepare the next release: the version in every place it is written, and the changelog section.

    python tools/pins/release.py [--write] [--bump patch|minor|major] [--intro TEXT]

Prints the new version. With ``--write`` it edits the files (the workflow commits them to a branch and opens the pull
request, as every release of this repository is made). The places are the plugin manifest, the marketplace entry, the
package version, and the release tag the adapters' CI templates and guides clone. The changelog's *Unreleased* content
becomes the section of the new version. Nothing is released while *Unreleased* is empty. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
CLONE = re.compile(r"((?:GREENLIGHT_REF:\s*|--branch\s+)v)\d+\.\d+\.\d+")
INTRO = "A patch release made by the update automation: the language versions the workflows and the adapters' CI templates pin were brought up to date."


def current(root: Path) -> str:
    version = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    if not SEMVER.match(version):
        raise SystemExit(f"plugin.json version {version!r} is not MAJOR.MINOR.PATCH")
    return version


def patch_after(version: str) -> str:
    major, minor, patch = version.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


def bumped(version: str, kind: str = "patch") -> str:
    """The next version: a patch (1.2.2 to 1.2.3), a minor (1.2.2 to 1.3.0) or a major (1.2.2 to 2.0.0)."""
    major, minor, _ = (int(part) for part in version.split("."))
    if kind == "major":
        return f"{major + 1}.0.0"
    if kind == "minor":
        return f"{major}.{minor + 1}.0"
    if kind == "patch":
        return patch_after(version)
    raise SystemExit(f"--bump is patch, minor or major, not {kind!r}")


def unreleased_span(text: str) -> tuple[int, int] | None:
    """(start, end) of the text between the Unreleased heading and the next version heading."""
    heading = "## [Unreleased]\n"
    start = text.find(heading)
    if start < 0:
        return None
    start += len(heading)
    end = text.find("\n## [", start)
    return (start, end) if end >= 0 else None


def unreleased(text: str) -> str:
    span = unreleased_span(text)
    return text[span[0]:span[1]].strip() if span else ""


def changelog(text: str, version: str, today: datetime.date, intro: str = INTRO) -> str:
    body = unreleased(text)
    if not body:
        raise SystemExit("nothing under Unreleased in CHANGELOG.md: nothing to release")
    start, end = unreleased_span(text)
    lead = f"{intro}\n\n" if intro else ""
    section = f"\n## [{version}] - {today.isoformat()}\n\n{lead}{body}\n"
    return text[:start] + section + text[end:]


def inside(path: Path) -> Path:
    """``path`` when it is a file of this repository, else the run stops."""
    resolved = os.path.realpath(path)
    if not resolved.startswith(os.path.realpath(REPO) + os.sep):
        raise SystemExit(f"{path} is outside the repository")
    return Path(resolved)


def stamped(text: str, old: str, new: str) -> str:
    return text.replace(f'"version": "{old}"', f'"version": "{new}"').replace(f'__version__ = "{old}"', f'__version__ = "{new}"')


def plan(old: str, new: str) -> dict[Path, str]:
    """The new text of every file that names the version."""
    texts: dict[Path, str] = {}
    for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "tools/bdd/bddlib/__init__.py"):
        path = inside(REPO / rel)
        texts[path] = stamped(path.read_text(encoding="utf-8"), old, new)
    for found in sorted(REPO.glob("adapters/*/ci/github-actions.yml")) + sorted(REPO.glob("adapters/*/ci.md")):
        path = inside(found)
        text = path.read_text(encoding="utf-8")
        if CLONE.search(text):
            texts[path] = CLONE.sub(lambda m: f"{m.group(1)}{new}", text)
    return texts


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Prepare the next release (a patch by default).")
    ap.add_argument("--write", action="store_true", help="edit the files (default: only print the new version)")
    ap.add_argument("--bump", choices=("patch", "minor", "major"), default="patch", help="which part of the version moves")
    ap.add_argument("--intro", help="the lead paragraph of the changelog section (a patch made by the update automation has its own)")
    args = ap.parse_args(argv)
    old = current(REPO)
    new = bumped(old, args.bump)
    if not SEMVER.match(new):
        raise SystemExit(f"{new!r} is not MAJOR.MINOR.PATCH")
    log = REPO / "CHANGELOG.md"
    intro = INTRO if args.bump == "patch" and args.intro is None else (args.intro or "")
    release_log = changelog(log.read_text(encoding="utf-8"), new, datetime.date.today(), intro)
    if args.write:
        for path, text in plan(old, new).items():
            path.write_text(text, encoding="utf-8", newline="\n")
        log.write_text(release_log, encoding="utf-8", newline="\n")
    print(new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
