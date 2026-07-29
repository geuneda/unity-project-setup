#!/usr/bin/env python3
"""Install project skills for Claude Code and Codex without deleting user files."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


DEFAULT_SKILLS = ("verify-loop", "unity-ui-toolkit-design")
AGENT_PATHS = {
    "claude-code": Path(".claude/skills"),
    "codex": Path(".agents/skills"),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("unity_project", type=Path)
    parser.add_argument(
        "--agent",
        choices=("both", *AGENT_PATHS),
        default="both",
    )
    parser.add_argument("--skill", action="append", dest="skills")
    args = parser.parse_args()

    project = args.unity_project.expanduser().resolve()
    if not (project / "Packages/manifest.json").is_file():
        print(f"ERROR: Unity project not found: {project}", file=sys.stderr)
        return 2

    source_root = Path(__file__).resolve().parents[1] / "assets" / "project-skills"
    agents = tuple(AGENT_PATHS) if args.agent == "both" else (args.agent,)
    skills = tuple(args.skills or DEFAULT_SKILLS)

    for skill in skills:
        source = source_root / skill
        if not (source / "SKILL.md").is_file():
            print(f"ERROR: skill not found: {skill}", file=sys.stderr)
            return 2

    for agent in agents:
        destination_root = project / AGENT_PATHS[agent]
        destination_root.mkdir(parents=True, exist_ok=True)
        for skill in skills:
            destination = destination_root / skill
            shutil.copytree(source_root / skill, destination, dirs_exist_ok=True)
            print(f"INSTALL {agent}: {destination}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
