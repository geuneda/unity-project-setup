# 검증 루프 함정 모음

실제 프로젝트(idlerpg 등)에서 겪은 함정을 일반화한 지식베이스.

## 에디터/플레이모드

- **백그라운드 플레이모드 정지**: 에디터가 포커스를 잃으면 `Application.runInBackground=true`여도
  플레이어 루프가 멈출 수 있다(`Time.frameCount`가 고정됨). 해결: `unity command eval`로
  `EditorApplication.update += () => EditorApplication.QueuePlayerLoopUpdate()` 펌프를 설치하거나
  `unity command editor_focus` 로 에디터를 전면화한다.
- **여러 Unity 인스턴스**: `unity status` 로 포트/프로젝트를 확인하고 `--project-path` 로 대상을 고정한다.
  `ps aux | grep MacOS/Unity`로 확인할 때 결과를 `head`로 자르면 다른 프로젝트 인스턴스만 보일 수 있다.
- **에디터가 열려 있으면 배치모드 `-runTests` 불가** → `unity command run_tests` 를 사용한다.
  타임아웃(기본 30초) 시 `--timeout` 을 늘리거나 `--detach` 후 `test_status` 로 회수한다.
- **APFS 클론 우회**: 원본 에디터 lock과 무관하게 배치모드 테스트가 필요하면
  `cp -Rc <proj> <proj>_verify`로 copy-on-write 클론을 만들어 실행한다.

## Unity CLI(com.unity.pipeline) 규약

- `capture_game_view --save_path` 는 **authoring root(`Assets/`) 상대 경로만** 허용한다. 프로젝트 밖 절대경로는
  400 으로 거부된다. `capture_game_view.py` 가 `Assets/Temp/` 에 찍고 밖으로 옮긴 뒤 `.meta` 까지 지운다.
- Play Mode 의 Screen Space Overlay UI 는 `--source screen` 이어야 찍힌다 (`camera` 는 카메라 렌더만).
- `eval` 은 문장 나열이며 값을 돌려주려면 `return`. 컴파일 실패는 `diagnostics` 로 온다. 도메인 리로드 중엔 503.
- 콘솔 조회는 `console --tail N [--level error]` (커서 `--since` 로 follow). `get_console_logs` 는 `--severity/--limit` 만 받는다.
- 패키지 변경 후 에디터가 백그라운드면 UPM 리졸브가 돌지 않는다 → `editor_focus` 또는
  `eval 'UnityEditor.PackageManager.Client.Resolve();'`.
- **IvanMurzak Unity-MCP 와 공존 불가**: `Assets/Plugins/NuGet/Microsoft.CodeAnalysis*.dll` 이 남아 있으면
  `TypeLoadException: CSharpCompilationOptions invalid vtable` 로 eval 이 죽는다. 폴더째 제거한다.
- 컴파일 에러 상태에선 Pipeline 이 로드되지 않아 모든 명령이 실패한다 → `Editor.log` 로 에러를 읽는다.

## UI Toolkit

- `layout.width/height`는 레이아웃 전 `NaN`일 수 있다. 크기 가드는 `value <= 0`이 아니라
  **`!(value > 0)`** 형태로 쓴다 (NaN 비교는 항상 false).
- 풀링한 `VisualElement`가 생성 시 보이는 상태면 첫 프레임에 미사용 요소가 원점에 겹쳐
  유령처럼 보인다. 생성 시 `display: none`으로 맞춘다.
- `ClickEvent`를 `SendEvent`로 보내도 `Clickable`에는 전달되지 않는다 → 리플렉션으로
  private `clicked` 델리게이트를 `Invoke()`한다.
- **PanelRenderer(Unity 6.5+)에는 `rootVisualElement`가 없다** → Presenter의 private 루트
  필드를 리플렉션으로 획득하거나 `RegisterUIReloadCallback`을 사용한다.

## 스크린샷 판독

- Game View 캡처는 색공간 변환 때문에 실제보다 밝게 보일 수 있다. 알파/명도 문제는
  `resolvedStyle.backgroundColor`, `opacity`로 교차검증한다.
- 에디터에 도킹된 다른 창이 반투명 프레임으로 겹쳐 찍힐 수 있다. 게임 요소인지 애매하면
  카메라 캡처, `panel.Pick(x,y)`, 요소 `worldBound`로 판별한다.
- 최종 보고에는 통과 상태를 명확히 보여주는 캡처만 쓴다.

## 테스트 픽스처

- 실제 `TickService`를 PlayMode 테스트 픽스처에 만들면 `DontDestroyOnLoad` 오브젝트가 남아
  이후 플레이 부팅을 망칠 수 있다. Stub 구현을 사용한다.
- 부트 씬을 연달아 다시 로드하면 이전 부트스트랩의 await가 뒤늦게 돌아와 파괴된 객체를
  만질 수 있다. 재로드 관련 변경은 실제 에디터 환경에서도 검증한다.
