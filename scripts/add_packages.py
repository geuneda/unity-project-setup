#!/usr/bin/env python3
"""Unity 프로젝트 manifest.json에 geuneda 프레임워크와 공통 의존성을 멱등하게 추가한다.

사용법:
    add_packages.py <unity-project-root>

이미 존재하는 패키지는 건너뛴다. dependencies는 Unity 규칙대로 알파벳순으로 정렬해 저장한다.
"""

import json
import sys
from pathlib import Path

PACKAGES = {
    # geuneda 프레임워크 (git UPM, 기본 브랜치 최신)
    "com.geuneda.gamedata": "https://github.com/geuneda/geuneda-gamedata.git",
    "com.geuneda.services": "https://github.com/geuneda/geuneda-services.git",
    "com.geuneda.uiservice": "https://github.com/geuneda/geuneda-uiservice.git",
    "com.geuneda.statechart": "https://github.com/geuneda/geuneda-statechart.git",
    "com.geuneda.inputextensions": "https://github.com/geuneda/geuneda-inputextensions.git",
    "com.geuneda.nativeui": "https://github.com/geuneda/geuneda-nativeui.git",
    "com.geuneda.notificationservice": "https://github.com/geuneda/geuneda-notificationservice.git",
    "com.geuneda.googlesheetimporter": "https://github.com/geuneda/geuneda-googlesheetimporter.git",
    # git 패키지(services/uiservice)의 git 의존성은 Unity가 자동 해결하지 못하므로 직접 추가
    "com.cysharp.unitask": "https://github.com/Cysharp/UniTask.git?path=src/UniTask/Assets/Plugins/UniTask#2.5.11",
    # 레지스트리 의존성 (버전 충돌 시 Package Manager 제안 버전으로 조정)
    "com.unity.addressables": "2.9.1",
    "com.unity.inputsystem": "1.19.0",
    "com.unity.mobile.notifications": "2.4.3",
    "com.unity.nuget.newtonsoft-json": "3.2.2",
    "com.unity.test-framework": "1.6.0",
}


def main():
    if len(sys.argv) != 2:
        print("사용법: add_packages.py <unity-project-root>", file=sys.stderr)
        return 2

    manifest_path = Path(sys.argv[1]).expanduser().resolve() / "Packages" / "manifest.json"
    if not manifest_path.is_file():
        print("ERROR: manifest.json이 없습니다: {}".format(manifest_path), file=sys.stderr)
        return 2

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        print("ERROR: manifest.json 파싱 실패: {}".format(error), file=sys.stderr)
        return 2

    deps = data.setdefault("dependencies", {})
    added = []
    skipped = []
    for name, version in PACKAGES.items():
        if name in deps:
            skipped.append(name)
        else:
            deps[name] = version
            added.append(name)

    data["dependencies"] = dict(sorted(deps.items()))
    manifest_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for name in added:
        print("ADD  " + name)
    for name in skipped:
        print("SKIP " + name + " (이미 있음)")
    print("완료: 추가 {}개, 건너뜀 {}개".format(len(added), len(skipped)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
