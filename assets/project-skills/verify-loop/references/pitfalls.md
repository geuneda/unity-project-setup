# 검증 루프 함정 모음

실제 프로젝트(idlerpg 등)에서 겪은 함정을 일반화한 지식베이스.

## 에디터/플레이모드

- **백그라운드 플레이모드 정지**: 에디터가 포커스를 잃으면 `Application.runInBackground=true`여도
  플레이어 루프가 멈출 수 있다(`Time.frameCount`가 고정됨). 해결: `script-execute`로
  `EditorApplication.update += () => EditorApplication.QueuePlayerLoopUpdate()` 펌프를 설치하거나
  `open -a Unity` 등으로 에디터를 전면화한다.
- **여러 Unity 인스턴스**: MCP 응답이 대상 프로젝트인지 씬/프로젝트 경로로 확인한다.
  `ps aux | grep MacOS/Unity`로 확인할 때 결과를 `head`로 자르면 다른 프로젝트 인스턴스만 보일 수 있다.
- **에디터가 열려 있으면 배치모드 `-runTests` 불가** → MCP `tests-run`을 사용한다.
  CLI 타임아웃(60초) 시 "already in progress"가 사라질 때까지 재시도 폴링한다.
- **APFS 클론 우회**: 원본 에디터 lock과 무관하게 배치모드 테스트가 필요하면
  `cp -Rc <proj> <proj>_verify`로 copy-on-write 클론을 만들어 실행한다.

## Unity-MCP 도구 규약

- **스크린샷은 인자 순서가 `--input '{}' --raw`** 여야 한다. `--raw`를 앞에 두면
  "Provide a Unity project path" 에러가 난다.
- 캡처 응답의 base64는 고정 경로가 아니라 **JSON 재귀 탐색**으로 찾는 것이 안전하다
  (`capture_game_view.py`가 처리: 길이 1000+ 이고 PNG 시그니처로 디코드되는 `data` 필드).
- **`script-execute` 규약**: 입력 키는 `csharpCode`, 클래스명은 `Script`, 진입점은 `Main()`.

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
