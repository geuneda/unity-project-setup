# unity-project-setup

아무것도 세팅되지 않은 Unity 프로젝트에 개발 스택 전체를 한 번에 셋업하는 Claude Code /
Codex 공용 스킬.

## 무엇을 세팅하나

1. **geuneda 프레임워크** — gamedata, services, uiservice, statechart, inputextensions,
   nativeui, notificationservice, googlesheetimporter + 공통 의존성(UniTask, Addressables 등)을
   `Packages/manifest.json`에 추가
2. **Unity 공식 CLI + Pipeline** — `unity` CLI, `unity-cli` 에이전트 스킬, 유저 스코프 MCP
   `unity-editor-mcp`, 프로젝트 `com.unity.pipeline` 패키지 (레거시 IvanMurzak Unity-MCP 는 충돌하므로 제거)
3. **unity-ui-toolkit-design 스킬** — UXML/USS, 디자인 토큰, Safe Area, PanelSettings,
   모바일 해상도, 레퍼런스 재현, 품질 감사와 Game View 증거 루프. 레이아웃 원형 7종과 연출 프리셋
   5종을 톤 파일만 바꿔 쓰는 키트 포함
4. **verify-loop 스킬** — 플레이모드 검증(실제 플레이 → 입력 조작 → Game View 스크린샷 육안검증)을
   실패 시 반복하는 완료 검증 루프 (실전에서 얻은 함정 지식베이스 포함)
5. **report-discord / report-slack 스킬 (선택)** — 커밋 직후 기능 요약과 검증 스크린샷을
   팀 채널에 자동 보고
6. **CLAUDE.md + AGENTS.md** — 양쪽 에이전트가 공유하는 아키텍처, UI, 검증 규칙
7. **.gitignore** — Unity 표준 + 로컬 비밀 설정 제외

## 설치

```bash
git clone https://github.com/geuneda/unity-project-setup.git ~/.claude/skills/unity-project-setup
git clone https://github.com/geuneda/unity-project-setup.git ~/.codex/skills/unity-project-setup
```

UI Toolkit 디자인 스킬을 모든 로컬 프로젝트에서 자동 발견하게 설치:

```bash
python3 ~/.claude/skills/unity-project-setup/scripts/install_global_ui_skill.py
```

## 사용

Claude Code 또는 Codex에서 Unity 프로젝트 루트(또는 하위 디렉토리)에서:

```
/unity-project-setup
```

또는 "이 유니티 프로젝트 세팅해줘"라고 요청한다.

## 구조

```
unity-project-setup/
├── SKILL.md                        # 세팅 오케스트레이션 (5단계, 멱등)
├── scripts/
│   ├── add_packages.py             # manifest.json 패키지 병합
│   ├── install_agent_skills.py     # 프로젝트의 Claude/Codex 스킬 설치
│   └── install_global_ui_skill.py  # 로컬 전역 UI Toolkit 스킬 설치
└── assets/
    ├── CLAUDE.md.template          # 아키텍처 지침 템플릿
    ├── AGENTS.md.template          # Codex 프로젝트 지침 템플릿
    ├── gitignore.template          # Unity용 .gitignore
    └── project-skills/             # .claude/skills와 .agents/skills에 복사됨
        ├── unity-ui-toolkit-design/# UI Toolkit 디자인/감사/스타터
        ├── verify-loop/            # 검증 루프 + 함정 지식베이스 + 캡처 스크립트
        ├── report-discord/         # 디스코드 웹훅 보고 (스크린샷 첨부 지원)
        └── report-slack/           # 슬랙 보고 (봇 토큰 모드에서 스크린샷 첨부)
```

## 요구 사항

- macOS, Unity 6+, Unity Hub
- Unity 6.0+ 에디터 (Pipeline 패키지 요구), `unity` CLI 는 스킬이 자동 설치
- Python 3 (스크립트 실행용)
