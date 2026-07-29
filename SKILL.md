---
name: unity-project-setup
description: "신규 또는 기존 Unity 프로젝트에 Claude Code와 Codex 공용 개발 스택을 셋업할 때 사용한다. geuneda 패키지, Unity-MCP(IvanMurzak), UI Toolkit 모바일게임 디자인 스킬, PlayMode/스크린샷 검증 루프, 선택적 Discord/Slack 보고, CLAUDE.md, AGENTS.md, Unity .gitignore를 설치한다. 트리거: 유니티 프로젝트 세팅, 새 유니티 프로젝트 셋업, geuneda 스택 설치, Unity MCP 설치, UI Toolkit 에이전트 환경 구성."
---

# Unity 프로젝트 올인원 세팅

빈 Unity 프로젝트를 geuneda 스택 기반 개발 환경으로 만든다. 아래 단계를 순서대로 실행한다.
각 단계는 멱등이다 — 이미 세팅된 항목은 건너뛴다.

이 문서에서 `$SKILL_DIR`는 이 스킬의 베이스 디렉토리, `$UP`은 Unity 프로젝트 루트를 뜻한다.

## 0. 전제 확인

현재 디렉토리에서 위로 올라가며 Unity 프로젝트 루트를 찾는다.

```bash
find_unity_root() {
  d="${1:-$PWD}"
  while [ "$d" != "/" ]; do
    if [ -f "$d/Packages/manifest.json" ] && [ -d "$d/ProjectSettings" ] && [ -d "$d/Assets" ]; then
      echo "$d"; return 0
    fi
    d="$(dirname "$d")"
  done
  return 1
}
UP="$(find_unity_root)"
grep m_EditorVersion: "$UP/ProjectSettings/ProjectVersion.txt"
```

- 프로젝트를 못 찾으면 사용자에게 경로를 묻는다. 프로젝트 자체가 없으면 Unity Hub로 먼저
  생성해야 한다고 안내하고 중단한다 (에디터 버전과 템플릿은 사용자가 고른다).
- git 저장소가 아니면 `git init` 한다.
- `node`/`npm`이 없으면 Unity-MCP 단계에서 필요하다고 미리 알린다.

## 1. 패키지 설치 (geuneda 프레임워크 + 공통 의존성)

```bash
python3 "$SKILL_DIR/scripts/add_packages.py" "$UP"
```

geuneda 8종(gamedata, services, uiservice, statechart, inputextensions, nativeui,
notificationservice, googlesheetimporter)과 UniTask(git 의존성은 Unity가 자동 해결하지
못하므로 직접 추가), Addressables, Input System, Mobile Notifications, Newtonsoft JSON,
Test Framework를 manifest.json에 추가한다. 이미 있는 항목은 건너뛴다.

- 에디터가 레지스트리 패키지 버전 호환 문제를 보고하면 Package Manager가 제안하는 버전으로
  조정한다.
- 특정 커밋에 고정하고 싶으면 git URL 뒤에 `#<sha>`를 붙인다
  (예: 재현 가능한 빌드가 필요한 팀 프로젝트의 `com.geuneda.services`).

## 2. Unity-MCP 설치 (IvanMurzak/Unity-MCP)

```bash
command -v unity-mcp-cli >/dev/null || npm install -g unity-mcp-cli
grep -q "com.ivanmurzak.unity.mcp" "$UP/Packages/manifest.json" || unity-mcp-cli install-plugin "$UP"
unity-mcp-cli setup-mcp claude-code "$UP"
unity-mcp-cli setup-mcp codex "$UP"
```

설치 후 사용자에게 안내할 것:

- **Unity 에디터에서 프로젝트를 열거나 리로드**해야 패키지가 임포트되고 MCP 브릿지가 뜬다.
- 브릿지가 뜬 뒤 Claude Code와 Codex에서 **세션 재시작 또는 MCP 재연결**이 필요하다.
- `manifest.json`(플러그인 + openupm 스코프 레지스트리)은 커밋 대상, `.mcp.json`(프로젝트별
  고유 포트)은 로컬 전용 — 4단계의 .gitignore 템플릿에 이미 포함돼 있다.

에디터가 이미 실행 중이고 `unity-mcp-cli status "$UP"`가 available이면 MCP 도구 래퍼
스킬도 생성한다 (에디터가 꺼져 있으면 실패하므로 시도하지 않는다):

```bash
unity-mcp-cli setup-skills claude-code "$UP"
unity-mcp-cli setup-skills codex "$UP"
```

## 3. 프로젝트 스킬 설치 (UI Toolkit + 검증 루프 + 보고)

### 3-1. UI Toolkit 디자인과 검증 루프 (항상 양쪽 설치)

```bash
python3 "$SKILL_DIR/scripts/install_agent_skills.py" "$UP"
```

다음 두 스킬을 `.claude/skills`와 `.agents/skills`에 모두 설치한다:

- `unity-ui-toolkit-design`: UXML/USS, PanelSettings, UIDocument, Safe Area, 모바일 게임 화면,
  레퍼런스 재현, 품질 감사, MCP 시각 검증.
- `verify-loop`: 테스트 → 실제 Play Mode → Game View PNG 육안검증.

UI Toolkit 작업에서는 `unity-ui-toolkit-design`을 먼저 사용하고 최종 검증은 `verify-loop`로
마무리한다.

### 3-2. 보고 시스템 (선택)

AskUserQuestion으로 보고 채널을 묻는다:

- **Discord (권장)** — 웹훅만으로 스크린샷 첨부까지 지원
- **Slack** — 웹훅은 텍스트만, 스크린샷 첨부는 봇 토큰 필요
- **건너뛰기**

선택한 스킬을 복사한다:

```bash
cp -R "$SKILL_DIR/assets/project-skills/report-discord" "$UP/.claude/skills/"   # 또는 report-slack
```

웹훅 URL을 사용자에게 받아 `$UP/.claude/settings.local.json`의 `env`에 넣는다
(기존 파일이 있으면 `env` 키만 병합한다):

```json
{
  "env": {
    "DISCORD_REPORT_WEBHOOK": "https://discord.com/api/webhooks/..."
  }
}
```

Slack은 `SLACK_REPORT_WEBHOOK` 또는 `SLACK_BOT_TOKEN` + `SLACK_REPORT_CHANNEL`을 넣는다.
사용자가 URL을 아직 모르면 스킬만 설치하고 나중에 넣도록 안내한다.
**웹훅 URL은 문서, 커밋, 대화 로그 어디에도 출력하지 않는다.**

## 4. CLAUDE.md, AGENTS.md와 .gitignore 생성

### CLAUDE.md

`$SKILL_DIR/assets/CLAUDE.md.template`를 읽어 플레이스홀더를 치환한 뒤
`$UP/CLAUDE.md`로 저장한다:

- `{{PROJECT_NAME}}` — 프로젝트 폴더명 (사용자에게 확인)
- `{{UNITY_VERSION}}` — ProjectVersion.txt의 `m_EditorVersion`
- `{{REPORT_SECTION}}` — 3-2 선택에 따라:
  - Discord/Slack 선택 시: 템플릿 하단 주석에 있는 보고 섹션을 스킬 이름만 바꿔 삽입
  - 건너뛰기 시: 섹션 자체를 제거

기존 CLAUDE.md가 있으면 **덮어쓰지 말고** 템플릿과 비교해 빠진 섹션(금지 패턴, 검증,
보고)만 병합을 제안한다.

### AGENTS.md

Codex가 동일 규칙을 자동으로 읽도록 `$SKILL_DIR/assets/AGENTS.md.template`의
`{{PROJECT_NAME}}`, `{{UNITY_VERSION}}`를 치환해 `$UP/AGENTS.md`로 저장한다. 기존 파일이
있으면 덮어쓰지 말고 UI Toolkit 품질, 스킬 호출, 검증 섹션만 병합한다.

### .gitignore

없으면 `$SKILL_DIR/assets/gitignore.template`를 `$UP/.gitignore`로 복사한다.
이미 있으면 다음 항목만 빠져 있는지 확인해 추가한다:
`.mcp.json`, `.claude/settings.local.json`, `.ai-game-dev/`.

## 5. 마무리 검증

1. `python3 -m json.tool "$UP/Packages/manifest.json" > /dev/null` — JSON 유효성.
2. 에디터가 실행 중이면 MCP 콘솔 로그로 컴파일 에러가 없는지 확인한다.
   실행 중이 아니면 배치모드 컴파일 확인 명령을 안내한다:

   ```bash
   "/Applications/Unity/Hub/Editor/<버전>/Unity.app/Contents/MacOS/Unity" \
     -batchmode -quit -nographics -projectPath "$UP" -logFile /tmp/setup-compile.log
   grep "error CS" /tmp/setup-compile.log
   ```

3. 사용자에게 요약을 보고한다: 추가된 패키지 목록, MCP 상태(브릿지 연결 여부와 다음 행동),
   Claude/Codex에 설치된 프로젝트 스킬, 생성/병합된 파일. 남은 수동 단계(에디터 열기, MCP 재연결,
   웹훅 URL 입력 등)를 명시한다.
