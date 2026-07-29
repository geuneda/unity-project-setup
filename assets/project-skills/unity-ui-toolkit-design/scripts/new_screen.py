#!/usr/bin/env python3
"""Create a guarded UI Toolkit screen from the bundled starter."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


SCREEN_NAME = re.compile(r"^[A-Z][A-Za-z0-9]*$")
STARTER_FILES = (
    "MobileGameTokens.uss",
    "MobileGameComponents.uss",
    "SafeAreaController.cs",
    "mobile-ui-guardrails.json",
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if not SCREEN_NAME.fullmatch(args.name):
        print("error: --name must be PascalCase", file=sys.stderr)
        return 2

    starter = Path(__file__).resolve().parents[1] / "assets" / "ui-toolkit-starter"
    output = args.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    destinations = [
        (starter / "PortraitScreen.uxml", output / f"{args.name}Screen.uxml"),
        *[(starter / name, output / name) for name in STARTER_FILES],
    ]

    conflicts = [destination for _, destination in destinations if destination.exists()]
    if conflicts and not args.force:
        print("error: refusing to overwrite starter files; pass --force", file=sys.stderr)
        return 1

    try:
        for source, destination in destinations:
            if source.name == "PortraitScreen.uxml":
                text = source.read_text(encoding="utf-8")
                destination.write_text(
                    text.replace("{{SCREEN_NAME}}", args.name),
                    encoding="utf-8",
                )
            else:
                shutil.copyfile(source, destination)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"Created {args.name} UI Toolkit starter in {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
