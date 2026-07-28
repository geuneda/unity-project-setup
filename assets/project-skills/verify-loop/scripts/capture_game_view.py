#!/usr/bin/env python3
"""Capture the connected Unity Game View to a local PNG without logging image data."""

from __future__ import annotations

import argparse
import base64
import binascii
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Iterator


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def string_values(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "data" and isinstance(child, str):
                yield child
            yield from string_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from string_values(child)


def parse_json(output: str) -> Any:
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        start = output.find("{")
        end = output.rfind("}")
        if start < 0 or end <= start:
            raise
        return json.loads(output[start : end + 1])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = subprocess.run(
        [
            "unity-mcp-cli",
            "run-tool",
            "screenshot-game-view",
            "--input",
            "{}",
            "--raw",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print("ERROR: Game View 캡처 호출 실패", file=sys.stderr)
        if result.stderr:
            print(result.stderr[-1000:], file=sys.stderr)
        return result.returncode or 1

    try:
        payload = parse_json(result.stdout)
    except json.JSONDecodeError as error:
        print(f"ERROR: 캡처 응답 JSON 파싱 실패: {error}", file=sys.stderr)
        return 2

    png = None
    for encoded in string_values(payload):
        if len(encoded) < 1000:
            continue
        try:
            candidate = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            continue
        if candidate.startswith(PNG_SIGNATURE):
            png = candidate
            break

    if png is None:
        print("ERROR: 캡처 응답에서 PNG 데이터를 찾지 못했습니다.", file=sys.stderr)
        return 2

    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(png)
    print(f"OK: {output} ({len(png)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
