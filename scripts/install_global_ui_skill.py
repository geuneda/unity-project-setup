#!/usr/bin/env python3
"""Install the UI Toolkit design skill for both Claude Code and Codex."""

from __future__ import annotations

import shutil
from pathlib import Path


def main() -> int:
    source = (
        Path(__file__).resolve().parents[1]
        / "assets"
        / "project-skills"
        / "unity-ui-toolkit-design"
    )
    destinations = (
        Path.home() / ".claude" / "skills" / source.name,
        Path.home() / ".codex" / "skills" / source.name,
    )
    for destination in destinations:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, destination, dirs_exist_ok=True)
        print(f"INSTALL {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
