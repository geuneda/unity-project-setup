#!/usr/bin/env python3
"""작업 완료 보고를 슬랙으로 보낸다.

사용법:
    send.py --title "도감 시스템" --body-file body.md [--image a.png ...] [--dry-run]

인증은 환경변수에서 읽는다 (.claude/settings.local.json 의 env 에 넣는다):
- 봇 토큰 모드: SLACK_BOT_TOKEN + SLACK_REPORT_CHANNEL (스크린샷 첨부 가능)
- 웹훅 모드:   SLACK_REPORT_WEBHOOK (텍스트만)
"""

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

CONTENT_LIMIT = 4000
MAX_IMAGES = 10
USER_AGENT = "UnityReporter (https://localhost, 1.0)"


def http_post(url, data, headers):
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header("User-Agent", USER_AGENT)
    for key, value in headers.items():
        request.add_header(key, value)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def slack_api(token, method, payload):
    body = http_post(
        "https://slack.com/api/" + method,
        urllib.parse.urlencode(payload).encode("utf-8"),
        {"Authorization": "Bearer " + token,
         "Content-Type": "application/x-www-form-urlencoded"})
    result = json.loads(body)
    if not result.get("ok"):
        raise RuntimeError("{} 실패: {}".format(method, result.get("error", body[:200])))
    return result


def send_via_webhook(url, content, images):
    if images:
        print("SKIP: 웹훅 모드는 이미지 첨부를 지원하지 않아 본문만 보냅니다. "
              "스크린샷이 필요하면 SLACK_BOT_TOKEN 을 설정하세요.", file=sys.stderr)
    http_post(url, json.dumps({"text": content}, ensure_ascii=False).encode("utf-8"),
              {"Content-Type": "application/json"})
    print("OK 웹훅 전송 (본문 {}자, 첨부 0개)".format(len(content)))


def send_via_bot(token, channel, content, images):
    if not images:
        slack_api(token, "chat.postMessage", {"channel": channel, "text": content})
        print("OK 봇 전송 (본문 {}자, 첨부 0개)".format(len(content)))
        return

    uploaded = []
    for path in images:
        name = os.path.basename(path)
        with open(path, "rb") as handle:
            blob = handle.read()
        ticket = slack_api(token, "files.getUploadURLExternal",
                           {"filename": name, "length": len(blob)})
        http_post(ticket["upload_url"], blob,
                  {"Content-Type": "application/octet-stream"})
        uploaded.append({"id": ticket["file_id"], "title": name})

    body = json.dumps({
        "files": uploaded,
        "channel_id": channel,
        "initial_comment": content,
    }, ensure_ascii=False).encode("utf-8")
    result = json.loads(http_post(
        "https://slack.com/api/files.completeUploadExternal", body,
        {"Authorization": "Bearer " + token,
         "Content-Type": "application/json; charset=utf-8"}))
    if not result.get("ok"):
        raise RuntimeError("files.completeUploadExternal 실패: "
                           + result.get("error", "unknown"))
    print("OK 봇 전송 (본문 {}자, 첨부 {}개)".format(len(content), len(uploaded)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--body-file", required=True)
    parser.add_argument("--image", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    with open(args.body_file, encoding="utf-8") as handle:
        body = handle.read().strip()

    content = "*{}*\n\n{}".format(args.title, body)
    if len(content) > CONTENT_LIMIT:
        print("ERROR: 본문이 {}자로 상한 {}자를 넘습니다. 줄여서 다시 보내세요."
              .format(len(content), CONTENT_LIMIT), file=sys.stderr)
        return 2

    images = []
    for path in args.image:
        if not os.path.isfile(path):
            print("ERROR: 이미지를 찾을 수 없습니다: " + path, file=sys.stderr)
            return 2
        images.append(path)
    if len(images) > MAX_IMAGES:
        print("SKIP: 이미지 {}개 중 앞 {}개만 보냅니다."
              .format(len(images), MAX_IMAGES), file=sys.stderr)
        images = images[:MAX_IMAGES]

    if args.dry_run:
        print(content)
        print("\n[첨부 {}개] {}".format(len(images), ", ".join(images)))
        return 0

    token = os.environ.get("SLACK_BOT_TOKEN", "").strip()
    channel = os.environ.get("SLACK_REPORT_CHANNEL", "").strip()
    webhook = os.environ.get("SLACK_REPORT_WEBHOOK", "").strip()

    try:
        if token and channel:
            send_via_bot(token, channel, content, images)
        elif webhook:
            send_via_webhook(webhook, content, images)
        else:
            print("ERROR: SLACK_BOT_TOKEN + SLACK_REPORT_CHANNEL 또는 SLACK_REPORT_WEBHOOK 이 "
                  "필요합니다. .claude/settings.local.json 의 env 에 넣으세요.", file=sys.stderr)
            return 2
        return 0
    except Exception as error:  # noqa: BLE001 - 전송 실패 사유를 그대로 보여준다
        print("ERROR: 전송 실패: {}".format(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
