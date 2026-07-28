---
name: report-slack
description: "작업 완료를 슬랙 팀 채널에 보고한다. 기능 요약과 검증 스크린샷을 함께 올린다. 이 프로젝트에서 커밋을 마친 직후 자동으로 실행하며, 사용자가 '슬랙에 알려줘' / '팀에 공유해줘' / '보고 올려줘'라고 할 때도 사용한다."
---

# 슬랙 작업 보고

방금 커밋한 작업을 팀 채널에 공유한다. **읽는 사람은 기획자와 팀원**이지 이 코드를 아는 사람이 아니다.

## 언제 실행하나

**이 프로젝트에서 커밋을 완료한 직후 자동으로 실행한다.** 사용자에게 다시 묻지 않고 바로 보낸다.
커밋이 곧 작업 완료 신호다.

실행하지 않는 경우:

- 커밋이 실패했거나 되돌린 경우
- 오타 수정, 주석 정리처럼 팀에 알릴 내용이 없는 커밋
- 사용자가 "보고하지 마"라고 한 경우

## 절차

### 1. 보고 본문을 쓴다

스크래치패드 임시 파일(예: `/private/tmp/unity-verify/slack-body.md`)에 쓴다. 저장소에 남기지 않는다.

**형식 (기획/팀 공유용 간결):**

```
게임에서 무엇이 되는지 한 줄.

- 플레이어가 보는 변화 3~5개, 개발 용어 없이
- 수치가 있으면 수치로 (세트 26종, 탭 4개)
- 아직 안 되는 것이 있으면 명시 (동료 탭은 준비중)

검증: PlayMode 294/294, 육안 확인 완료
커밋: `dbc8b2f`
```

- 클래스명, 파일 경로, 네임스페이스, API 시그니처는 **쓰지 않는다**
- 제목 + 본문 **4000자 이하**, 이모지 금지
- 기획 결정이 필요한 미확정 항목이 있으면 마지막에 한 줄로 남긴다

### 2. 스크린샷을 고른다

육안 검증을 통과한 결과 캡처만 고른다. 최대 10장.
**스크린샷 첨부는 봇 토큰 모드에서만 가능하다** — 웹훅 모드면 본문만 보내진다.

### 3. 보낸다

먼저 `--dry-run`으로 확인하고, 이어서 실제 전송한다.

```bash
python3 .claude/skills/report-slack/send.py \
  --title "기능 이름" \
  --body-file /private/tmp/unity-verify/slack-body.md \
  --image /private/tmp/unity-verify/feature-result.png \
  --dry-run

python3 .claude/skills/report-slack/send.py \
  --title "기능 이름" \
  --body-file /private/tmp/unity-verify/slack-body.md \
  --image /private/tmp/unity-verify/feature-result.png
```

### 4. 결과를 사용자에게 알린다

성공하면 한 줄로 보고한다. 실패하면 실패 사유를 그대로 전하고, **커밋은 이미 끝났으므로
재시도 여부를 묻는다.** 전송 실패가 작업 실패는 아니다.

## 설정

`.claude/settings.local.json`의 `env`에 둘 중 한 가지 방식으로 넣는다:

**봇 토큰 모드 (권장 — 스크린샷 첨부 가능):**

```json
{
  "env": {
    "SLACK_BOT_TOKEN": "xoxb-...",
    "SLACK_REPORT_CHANNEL": "C0123456789"
  }
}
```

봇 앱에 `chat:write`, `files:write` 스코프가 필요하고, 봇을 대상 채널에 초대해야 한다.

**웹훅 모드 (텍스트만):**

```json
{
  "env": {
    "SLACK_REPORT_WEBHOOK": "https://hooks.slack.com/services/..."
  }
}
```

이 파일은 gitignore 대상이라 저장소에 올라가지 않는다.
**토큰과 웹훅 URL을 SKILL.md, CLAUDE.md, 커밋 메시지, 대화 로그 어디에도 적지 않는다.**
