#!/usr/bin/env python3
"""Capture the connected Unity Game View to a local PNG via the Unity CLI (com.unity.pipeline)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


def find_unity_root(start: Path) -> Path | None:
    d = start.resolve()
    while d != d.parent:
        if (d / "Packages" / "manifest.json").is_file() and (d / "Assets").is_dir():
            return d
        d = d.parent
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source", default="screen", choices=("screen", "camera"),
                        help="screen: Play Mode 백버퍼(오버레이 UI 포함), camera: 카메라 렌더")
    parser.add_argument("--project", default=None)
    args = parser.parse_args()

    root = Path(args.project).resolve() if args.project else find_unity_root(Path.cwd())
    if root is None:
        print("ERROR: Unity 프로젝트 루트를 찾지 못했습니다 (--project 지정).", file=sys.stderr)
        return 2

    # Pipeline 은 authoring root(Assets/) 하위 경로만 허용하므로 Assets/Temp 에 찍고 옮긴다.
    temp_rel = Path("Temp") / "verify-capture.png"
    temp_abs = root / "Assets" / temp_rel
    env = {**os.environ, "UNITY_NO_BANNER": "1", "UNITY_NON_INTERACTIVE": "1"}
    result = subprocess.run(
        ["unity", "command", "--project-path", str(root), "capture_game_view",
         "--source", args.source, "--save_path", str(temp_rel)],
        check=False, capture_output=True, text=True, env=env,
    )
    if result.returncode != 0 or not temp_abs.is_file():
        print("ERROR: Game View 캡처 호출 실패 (unity status 로 에디터 연결을 확인)", file=sys.stderr)
        if result.stderr:
            print(result.stderr[-1000:], file=sys.stderr)
        return result.returncode or 1

    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(temp_abs), str(output))
    for leftover in (temp_abs.with_suffix(".png.meta"), temp_abs.parent.with_suffix(".meta")):
        leftover.unlink(missing_ok=True)
    try:
        temp_abs.parent.rmdir()
    except OSError:
        pass
    print(f"OK: {output} ({output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
