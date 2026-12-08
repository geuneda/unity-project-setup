---
name: unity-project-setup
description: "신규 또는 기존 Unity 프로젝트에 Claude Code와 Codex 공용 개발 스택을 셋업할 때 사용한다. geuneda 패키지, Unity 공식 CLI(`unity`) + Pipeline 패키지, UI Toolkit 모바일게임 디자인 스킬, 플레이모드 검증 루프, 선택적 Discord/Slack 보고, CLAUDE.md, AGENTS.md, Unity .gitignore를 설치한다. 트리거: 유니티 프로젝트 세팅, 새 유니티 프로젝트 셋업, geuneda 스택 설치, Unity CLI 설치, Pipeline 패키지 설치, UI Toolkit 에이전트 환경 구성."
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
- 에디터 버전이 6000.0 미만이면 2단계(Pipeline 패키지)를 쓸 수 없다고 미리 알린다.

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

## 2. Unity CLI + Pipeline 패키지 설치 (Unity 공식)

에디터 제어는 Unity 공식 `unity` CLI 와 `com.unity.pipeline` 패키지를 쓴다.
**IvanMurzak Unity-MCP(`com.ivanmurzak.unity.mcp`, `Assets/Plugins/NuGet/`)와는 Roslyn DLL 이
이중 로드되어 양쪽 eval 이 모두 죽으므로 공존 불가** — 발견되면 3단계 전에 제거한다.

```bash
export UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1
# CLI (머신 전역, 1회)
command -v unity >/dev/null || curl -fsSL https://public-cdn.cloud.unity3d.com/hub/prod/cli/install.sh | bash
# 에이전트 스킬 + MCP 설정 (머신 전역, 1회)
[ -d ~/.claude/skills/unity-cli ] || unity skill install claude-code
[ -d ~/.agents/skills/unity-cli ] || unity skill install codex
unity mcp configure claude-code   # claude mcp add --scope user unity-editor-mcp unity mcp (멱등)
unity mcp configure codex
# 프로젝트 패키지
grep -q '"com.unity.pipeline"' "$UP/Packages/manifest.json" || unity pipeline install --project-path "$UP"
```

기존 Unity-MCP 잔재 제거 (있을 때만):

```bash
if grep -q com.ivanmurzak.unity.mcp "$UP/Packages/manifest.json"; then
  python3 - "$UP" <<'EOF'
import json,sys,pathlib
p=pathlib.Path(sys.argv[1])/'Packages/manifest.json'; d=json.load(p.open())
d['dependencies'].pop('com.ivanmurzak.unity.mcp',None)
for r in d.get('scopedRegistries',[]):
    r['scopes']=[x for x in r['scopes'] if x not in ('com.ivanmurzak','extensions.unity')]
d['scopedRegistries']=[r for r in d.get('scopedRegistries',[]) if r['scopes']]
p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
EOF
  rm -rf "$UP/Assets/Plugins/NuGet" "$UP/Assets/Plugins/NuGet.meta" "$UP/.mcp.json" "$UP/.ai-game-dev"
  # 플러그인이 자동 생성한 툴 문서(.claude/skills/<tool-name>/) 도 제거한다 — ping, script-execute 등 77종
fi
```

설치 후 안내:

- 에디터에서 프로젝트를 열거나(이미 열려 있으면 **포커스**) 패키지 리졸브가 돌아야 서버가 뜬다.
  `unity status` 에 포트와 `ready` 가 보이면 연결된 것이다. 안 보이면 에디터를 전면화하거나
  `unity pipeline list` 로 패키지 상태를 본다.
- `manifest.json` 의 `com.unity.pipeline` 은 커밋 대상이다. 프로젝트별 `.mcp.json` 은 더 이상 만들지 않는다
  (MCP 는 유저 스코프 `unity-editor-mcp` 하나로 모든 프로젝트를 커버).
- 컴파일 에러 상태에서는 Pipeline 이 로드되지 않아 연결이 끊긴다. 이때는 `Logs/`/`Editor.log` 로 에러를 읽는다.
- 확인: `unity command eval 'return UnityEngine.Application.unityVersion;'`, `unity list` (내장 명령 전체).

## 3. 프로젝트 스킬 설치 (UI Toolkit + 검증 루프 + 보고)

### 3-1. UI Toolkit 디자인과 검증 루프 (항상 양쪽 설치)

```bash
python3 "$SKILL_DIR/scripts/install_agent_skills.py" "$UP"
```

다음 두 스킬을 `.claude/skills`와 `.agents/skills`에 모두 설치한다:

- `unity-ui-toolkit-design`: UXML/USS, PanelSettings, UIDocument, Safe Area, 모바일 게임 화면,
  레퍼런스 재현, 품질 감사, Unity CLI 시각 검증, 레이아웃 원형·연출 프리셋 키트.
- `verify-loop`: 컴파일 확인 → 실제 Play Mode 에서 입력 조작 → Game View PNG 육안검증.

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
`.mcp.json`, `.claude/settings.local.json`, `.ai-game-dev/` (앞 둘은 레거시 Unity-MCP 잔재 차단용).

## 5. 마무리 검증

1. `python3 -m json.tool "$UP/Packages/manifest.json" > /dev/null` — JSON 유효성.
2. 에디터가 실행 중이면 `unity command recompile_status` 와 `unity command console --tail 30` 으로 컴파일 에러가 없는지 확인한다.
   실행 중이 아니면 배치모드 컴파일 확인 명령을 안내한다:

   ```bash
   "/Applications/Unity/Hub/Editor/<버전>/Unity.app/Contents/MacOS/Unity" \
     -batchmode -quit -nographics -projectPath "$UP" -logFile /tmp/setup-compile.log
   grep "error CS" /tmp/setup-compile.log
   ```

3. 사용자에게 요약을 보고한다: 추가된 패키지 목록, Unity CLI 연결 상태(`unity status` 결과와 다음 행동),
   Claude/Codex에 설치된 프로젝트 스킬, 생성/병합된 파일. 남은 수동 단계(에디터 열기/포커스,
   웹훅 URL 입력 등)를 명시한다.
