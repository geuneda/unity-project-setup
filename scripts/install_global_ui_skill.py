#!/usr/bin/env python3

from __future__ import annotations

import shutil
from pathlib import Path


OBSOLETE = ("references/unity-mcp-workflow.md",)


def linked_targets(source: Path, destination: Path) -> list[Path]:
    relatives = [path.relative_to(source) for path in source.rglob("*")]
    targets = (destination, *[destination / path for path in (*relatives, *OBSOLETE)])
    return [path for path in targets if path.is_symlink()]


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
        linked = linked_targets(source, destination)
        if linked:
            print(f"SKIP {destination}: {linked[0]} is a symlink; update its target by hand")
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, destination, dirs_exist_ok=True)
        for name in OBSOLETE:
            stale = destination / name
            if stale.is_file():
                stale.unlink()
        print(f"INSTALL {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
