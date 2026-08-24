# Unity CLI UI evidence workflow

Editor control goes through the Unity CLI (`unity command <name>`, backed by `com.unity.pipeline`).
Run `unity list` first to see the commands the connected Editor exposes; never invent a command.
Set `UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1`.

## Capability map

| Need | Command |
| --- | --- |
| Editor state / active scene | `editor_status`, `list_open_scenes`, `get_scene_hierarchy` |
| Scoped C# execution | `eval '<statements; return value;>'`, `eval_file <path.cs>` |
| Refresh / compilation state | `recompile`, then poll `recompile_status` |
| Console read / clear | `console --tail N [--level error]`, `get_console_logs --severity error --limit N`, `clear_console` |
| Play Mode | `editor_play`, `editor_pause`, `editor_stop` |
| Game View resolution | `eval` with `UnityEditor.GameViewSizes` / `PlayerSettings` (no dedicated command yet) |
| Game View screenshot | `capture_game_view --source screen --save_path Assets/Temp/x.png` (Assets-relative only) |
| Tests | `list_tests`, `run_tests --mode EditMode|PlayMode --filter <prefix>` |

If a capability is absent, use safe local operations and explicitly identify the missing proof.

## Loop

1. Record version, target screen/resolution, active scene, UIDocument, PanelSettings, and Console.
2. Capture a baseline.
3. Edit one coherent layer: skeleton, tokens, components, behavior, then polish.
4. Refresh and wait until compilation and import finish.
5. Fix all introduced errors.
6. Enter Play Mode, wait for populated UI, and capture the exact Game View.
7. Compare focal point, safe area, spacing, text wrapping, numeric width, state clarity, 9-slice
   integrity, and bottom navigation.
8. Repeat at narrow and wide targets.

Do not change packages, PlayerSettings, input backends, build settings, global fonts, scenes, or
prefabs outside the user's requested scope. Preserve unrelated user changes.

Report the Unity CLI commands used, changed assets, resolutions/states, Console result, audit score,
screenshot paths, and unresolved production-art/localization decisions.
