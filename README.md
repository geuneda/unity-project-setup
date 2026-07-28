# unity-project-setup

아무것도 세팅되지 않은 Unity 프로젝트에 개발 스택 전체를 한 번에 셋업하는 Claude Code 스킬.

## 무엇을 세팅하나

1. **geuneda 프레임워크** — gamedata, services, uiservice, statechart, inputextensions,
   nativeui, notificationservice, googlesheetimporter + 공통 의존성(UniTask, Addressables 등)을
   `Packages/manifest.json`에 추가
2. **Unity-MCP (IvanMurzak)** — `unity-mcp-cli`, `com.ivanmurzak.unity.mcp` 플러그인,
   프로젝트별 고유 포트 `.mcp.json`
3. **verify-loop 스킬** — PlayMode 테스트 → 실제 플레이 → Game View 스크린샷 육안검증을
   실패 시 반복하는 완료 검증 루프 (실전에서 얻은 함정 지식베이스 포함)
4. **report-discord / report-slack 스킬 (선택)** — 커밋 직후 기능 요약과 검증 스크린샷을
   팀 채널에 자동 보고
5. **CLAUDE.md** — 금지 패턴, MVP + POCO + Observable 아키텍처 원칙, 프레임워크 스킬 규칙,
   검증·보고 규칙
6. **.gitignore** — Unity 표준 + `.mcp.json`, 로컬 비밀 설정 제외

## 설치

```bash
git clone https://github.com/geuneda/unity-project-setup.git ~/.claude/skills/unity-project-setup
```

## 사용

Claude Code에서 Unity 프로젝트 루트(또는 하위 디렉토리)에서:

```
/unity-project-setup
```

또는 "이 유니티 프로젝트 세팅해줘"라고 요청한다.

## 구조

```
unity-project-setup/
├── SKILL.md                        # 세팅 오케스트레이션 (5단계, 멱등)
├── scripts/
│   └── add_packages.py             # manifest.json 패키지 병합
└── assets/
    ├── CLAUDE.md.template          # 아키텍처 지침 템플릿
    ├── gitignore.template          # Unity용 .gitignore
    └── project-skills/             # 대상 프로젝트 .claude/skills/에 복사됨
        ├── verify-loop/            # 검증 루프 + 함정 지식베이스 + 캡처 스크립트
        ├── report-discord/         # 디스코드 웹훅 보고 (스크린샷 첨부 지원)
        └── report-slack/           # 슬랙 보고 (봇 토큰 모드에서 스크린샷 첨부)
```

## 요구 사항

- macOS, Unity 6+, Unity Hub
- Node.js/npm (unity-mcp-cli 설치용)
- Python 3 (스크립트 실행용)
