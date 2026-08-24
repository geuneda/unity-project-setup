---
name: verify-loop
description: "Unity 작업을 완료하기 전 컴파일/PlayMode 테스트, 실제 플레이, Game View 스크린샷 육안검증을 실패 시 반복한다. 게임 동작, UI, 씬, 프리팹, 설정 또는 플레이어 경험을 바꾸는 작업의 완료 검증에 사용한다."
---

# 검증 루프

변경을 자동 테스트만 통과한 상태에서 끝내지 말고 실제 플레이 결과까지 확인한다.
실패하면 수정부터 다시 반복하며, 통과 전에는 완료라고 답하지 않는다.

자주 걸리는 함정은 [pitfalls.md](references/pitfalls.md)를 읽는다.

## 1. 검증 범위 결정

- 변경된 동작과 플레이어가 확인할 수 있는 통과 조건을 먼저 적는다.
- 영향받는 테스트를 좁혀 빠르게 반복한 뒤, 완료 직전에 전체 관련 스위트를 실행한다.
- UI, 씬, 연출, 상호작용 또는 런타임 상태가 바뀌면 실제 플레이와 스크린샷 검증이 필수다.
- 화면 변화가 없는 변경(순수 로직, 에디터 도구)은 스크린샷을 억지로 만들지 않는다.

## 2. 자동 검증 반복

1. `unity status` 와 `unity command editor_status` 로 연결과 에디터 상태를 확인한다. Unity 인스턴스가
   여러 개면 `--project-path` 로 대상 에디터를 고정한다.
2. 열린 씬을 저장한 뒤 `unity command run_tests --mode PlayMode --filter <네임스페이스.클래스>` 로
   변경에 가까운 테스트를 실행한다 (결과는 동기 반환).
3. 완료 직전에 관련 PlayMode 스위트 전체를 실행한다. 실패 결과에는 메시지와 스택을 포함한다.
4. 실패, 컴파일 오류 또는 예외 로그가 하나라도 있으면 원인을 고치고 2단계부터 다시 반복한다.

도메인 리로드 중이면 503(Server Busy)이 온다. `unity command recompile_status` 가 `up_to_date`/`completed`
가 될 때까지 폴링한 뒤 다시 실행한다. 긴 스위트는 `--timeout` 을 늘리거나 `--detach` 후 `test_status` 로 회수한다.

## 3. 실제 플레이와 육안검증

1. `unity command editor_play` 로 Play Mode 에 진입하고 부팅 완료를 확인한다 (`editor_status` 의 `playMode`).
2. `unity command eval '<C#>'` 이나 안전한 검증 코드를 사용해 변경된 기능의 대표 상태와 경계 상태를 재현한다.
3. 스크린샷을 PNG로 저장한다:

```bash
python3 .claude/skills/verify-loop/scripts/capture_game_view.py \
  --output /private/tmp/unity-verify/feature-result.png
```

4. 저장한 PNG를 실제로 열어 다음을 확인한다:

   - 요청한 상태와 데이터가 보이는가
   - 빈 화면, 잘림, 겹침, NaN 레이아웃, 유령 요소가 없는가
   - 타깃 해상도(모바일이면 세로 화면)에서 텍스트와 버튼이 읽히는가
   - 로딩/입력/전환 전후가 의도대로 동작하는가
   - 새 Error/Exception 로그가 없는가 (`unity command console --tail 50`)

5. 하나라도 실패하면 캡처를 폐기하고 구현 수정 → 자동 테스트 → 실제 플레이 → 새 캡처 순서로
   반복한다.
6. 대표 결과만 최대 10장 남긴다. 중간 실패, 디버그 화면, 빈 화면, 거의 같은 중복 캡처는 제외한다.

색이나 알파가 이상해 보이면 캡처 픽셀값만으로 결론내리지 말고 `resolvedStyle`, `worldBound`,
`panel.Pick` 또는 카메라 캡처로 교차검증한다.

## 4. 보고 연계

`report-discord` 또는 `report-slack` 스킬이 설치돼 있으면 프로젝트 CLAUDE.md의 커밋 후 보고
규칙을 따른다. 최종 보고에는 검증을 통과한 스크린샷만 사용하고, 중간 실패 캡처는 사용하지 않는다.
