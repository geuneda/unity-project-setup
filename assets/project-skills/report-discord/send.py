#!/usr/bin/env python3
"""작업 완료 보고를 디스코드 웹훅으로 보낸다.

사용법:
    send.py --title "도감 시스템" --body-file body.md [--image a.png ...] [--dry-run]

웹훅 URL은 환경변수 DISCORD_REPORT_WEBHOOK 에서 읽는다.
.claude/settings.local.json 의 env 에 넣어 두면 세션에서 자동으로 주입되며,
이 파일은 gitignore 대상이라 저장소에 올라가지 않는다.
"""

import argparse
import json
import mimetypes
import os
import sys
import urllib.request
import uuid

CONTENT_LIMIT = 2000
MAX_IMAGES = 10
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def build_multipart(payload, images):
    boundary = uuid.uuid4().hex
    sep = ("--" + boundary).encode()
    parts = []

    parts.append(sep)
    parts.append(b'Content-Disposition: form-data; name="payload_json"')
    parts.append(b"Content-Type: application/json")
    parts.append(b"")
    parts.append(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    for index, path in enumerate(images):
        name = os.path.basename(path)
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        with open(path, "rb") as handle:
            blob = handle.read()
        parts.append(sep)
        parts.append(
            'Content-Disposition: form-data; name="files[{}]"; filename="{}"'
            .format(index, name).encode("utf-8"))
        parts.append(("Content-Type: " + ctype).encode())
        parts.append(b"")
        parts.append(blob)

    parts.append(("--" + boundary + "--").encode())
    return boundary, b"\r\n".join(parts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--body-file", required=True)
    parser.add_argument("--image", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    with open(args.body_file, encoding="utf-8") as handle:
        body = handle.read().strip()

    content = "## {}\n\n{}".format(args.title, body)
    if len(content) > CONTENT_LIMIT:
        print("ERROR: 본문이 {}자로 디스코드 상한 {}자를 넘습니다. 줄여서 다시 보내세요."
              .format(len(content), CONTENT_LIMIT), file=sys.stderr)
        return 2

    images = []
    for path in args.image:
        if not os.path.isfile(path):
            print("ERROR: 이미지를 찾을 수 없습니다: " + path, file=sys.stderr)
            return 2
        size = os.path.getsize(path)
        if size > MAX_IMAGE_BYTES:
            print("SKIP: {} 이 {:.1f}MB 로 8MB 상한을 넘어 제외합니다."
                  .format(path, size / 1024 / 1024), file=sys.stderr)
            continue
        images.append(path)

    if len(images) > MAX_IMAGES:
        print("SKIP: 이미지 {}개 중 앞 {}개만 보냅니다."
              .format(len(images), MAX_IMAGES), file=sys.stderr)
        images = images[:MAX_IMAGES]

    if args.dry_run:
        print(content)
        print("\n[첨부 {}개] {}".format(len(images), ", ".join(images)))
        return 0

    url = os.environ.get("DISCORD_REPORT_WEBHOOK", "").strip()
    if not url:
        print("ERROR: DISCORD_REPORT_WEBHOOK 이 비어 있습니다. "
              ".claude/settings.local.json 의 env 에 웹훅 URL을 넣으세요.", file=sys.stderr)
        return 2

    boundary, data = build_multipart({"content": content}, images)
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header(
        "Content-Type", "multipart/form-data; boundary=" + boundary)
    # urllib 기본 User-Agent는 디스코드 앞단 Cloudflare가 막는다(HTTP 403, error code 1010).
    request.add_header("User-Agent", "UnityReporter (https://localhost, 1.0)")

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print("OK {} (본문 {}자, 첨부 {}개)"
                  .format(response.status, len(content), len(images)))
        return 0
    except Exception as error:  # noqa: BLE001 - 전송 실패 사유를 그대로 보여준다
        detail = ""
        body_attr = getattr(error, "read", None)
        if body_attr is not None:
            try:
                detail = " " + body_attr().decode("utf-8", "replace")[:400]
            except Exception:  # noqa: BLE001
                detail = ""
        print("ERROR: 전송 실패: {}{}".format(error, detail), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
