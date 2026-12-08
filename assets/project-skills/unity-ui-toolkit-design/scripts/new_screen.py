#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

try:
    import fcntl
except ImportError:
    fcntl = None


SCREEN_NAME = re.compile(r"^[A-Z][A-Za-z0-9]*$")
CONTROLLER = "SafeAreaController.cs"
CONTROLLER_TYPE = (
    re.compile(r"\bnamespace\s+Game\.UI\s*[{;]"),
    re.compile(r"\bclass\s+SafeAreaController\b"),
)
STARTER_FILES = (
    "MobileGameTokens.uss",
    "MobileGameComponents.uss",
    CONTROLLER,
    "mobile-ui-guardrails.json",
)
ARCHETYPES = ("L01", "L02", "L03", "L04", "L06", "L07", "L09")
ARCHETYPE_FILES = (
    ("archetypes", "MobileGameLayouts.uss"),
    ("motion", "MotionTimings.uss"),
    ("motion", "MotionPresets.uss"),
)
COLUMNS = {
    "L01": (2, 6, "item cells drop below 48px at 360 width above 6 columns"),
    "L03": (2, 3, "product cells cannot fit amount, art, bonus and price above 3 columns"),
}
MAIN_GRID = re.compile(r'(name="main-grid" class="mg-grid mg-grid--cols-)\d+')
STYLE_SRC = re.compile(r'(<Style src=")([^"/]+\.uss")')


def fail(message: str, code: int) -> int:
    print(f"error: {message}", file=sys.stderr)
    return code


def declares_controller(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    return all(pattern.search(text) for pattern in CONTROLLER_TYPE)


def project_root(folder: Path) -> Path | None:
    return next((p for p in (folder, *folder.parents) if p.name == "Assets"), None)


def lock_project(folder: Path):
    if fcntl is None:
        return None
    key = hashlib.sha256(str(project_root(folder) or folder).encode("utf-8")).hexdigest()[:16]
    handle = open(Path(tempfile.gettempdir()) / f"unity-ui-new-screen-{key}.lock", "w")
    fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


def project_has_controller(folder: Path) -> bool:
    root = project_root(folder)
    return root is not None and any(
        p.parent != folder and p.is_file() and declares_controller(p)
        for p in root.rglob(CONTROLLER)
    )


def install_once(source: Path, destination: Path) -> bool:
    data = source.read_bytes()
    try:
        handle = open(destination, "xb")
    except FileExistsError:
        return False
    try:
        with handle:
            handle.write(data)
    except OSError:
        destination.unlink(missing_ok=True)
        raise
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--archetype", choices=ARCHETYPES)
    parser.add_argument("--columns", type=int)
    parser.add_argument("--kit-dir", type=Path)
    args = parser.parse_args()

    if not SCREEN_NAME.fullmatch(args.name):
        return fail("--name must be PascalCase", 2)
    if args.archetype is None and (args.columns is not None or args.kit_dir is not None):
        return fail("--columns and --kit-dir need --archetype", 2)
    if args.columns is not None:
        if args.archetype not in COLUMNS:
            return fail(f"{args.archetype} has no column grid; use L01 or L03", 2)
        low, high, reason = COLUMNS[args.archetype]
        if not low <= args.columns <= high:
            return fail(f"--columns for {args.archetype} must be {low}-{high}; {reason}", 2)

    assets = Path(__file__).resolve().parents[1] / "assets"
    starter = assets / "ui-toolkit-starter"
    output = args.output.expanduser().resolve()
    screen = output / f"{args.name}Screen.uxml"
    if args.archetype:
        kit = (args.kit_dir.expanduser() if args.kit_dir else output.parent / "Kit").resolve()
        source = assets / "archetypes" / f"{args.archetype}.uxml"
    else:
        kit = None
        source = starter / "PortraitScreen.uxml"
    home = output if kit is None else kit
    held_lock = lock_project(home)
    starter_files = [
        (starter / name, home / name) for name in STARTER_FILES
        if name != CONTROLLER or not project_has_controller(home)
    ]
    if kit is None:
        overwrite = starter_files
        shared = []
    else:
        overwrite = []
        shared = [
            *starter_files,
            *[(assets / folder / name, kit / name) for folder, name in ARCHETYPE_FILES],
        ]

    targets = [screen, *[d for _, d in overwrite], *[d for _, d in shared]]
    unsafe = [str(t) for t in targets if t.is_symlink() or t.is_dir()]
    if unsafe:
        return fail("refusing symlink or directory targets: " + ", ".join(unsafe), 1)
    folders = {output, *output.parents} | ({kit, *kit.parents} if kit is not None else set())
    if any(t in folders for t in targets):
        return fail("--output and --kit-dir must not be a generated file path", 1)
    if any(t.exists() for t in (screen, *[d for _, d in overwrite])) and not args.force:
        return fail("refusing to overwrite starter files; pass --force", 1)

    try:
        text = source.read_text(encoding="utf-8").replace("{{SCREEN_NAME}}", args.name)
    except OSError as error:
        return fail(str(error), 1)
    if args.columns is not None:
        text = MAIN_GRID.sub(rf"\g<1>{args.columns}", text)
    if kit is not None:
        prefix = escape(Path(os.path.relpath(kit, output)).as_posix(), {'"': "&quot;"})
        text = STYLE_SRC.sub(lambda match: f"{match.group(1)}{prefix}/{match.group(2)}", text)

    try:
        output.mkdir(parents=True, exist_ok=True)
        if kit is not None:
            kit.mkdir(parents=True, exist_ok=True)
        installed = sum([install_once(s, d) for s, d in shared])
        for source_file, destination in overwrite:
            shutil.copyfile(source_file, destination)
        try:
            with open(screen, "w" if args.force else "x", encoding="utf-8") as handle:
                handle.write(text)
        except FileExistsError:
            return fail("refusing to overwrite starter files; pass --force", 1)
    except OSError as error:
        return fail(str(error), 1)

    if kit is None:
        print(f"Created {args.name} UI Toolkit starter in {output}")
    else:
        print(f"Created {args.name} {args.archetype} screen in {output}; "
              f"kit {kit}: installed {installed}, kept {len(shared) - installed}")
    del held_lock
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
