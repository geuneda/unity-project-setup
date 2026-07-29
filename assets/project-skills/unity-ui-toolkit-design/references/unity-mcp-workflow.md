# Unity MCP UI evidence workflow

Discover the connected server's tools first; tool names differ by implementation. Never invent a
tool call.

## Capability map

Find tools for:

1. Unity/editor state and active scene;
2. asset read/write or scoped C# execution;
3. AssetDatabase refresh and compilation state;
4. Console read/clear;
5. Play Mode control;
6. Game View resolution/device simulation;
7. Game View screenshot;
8. EditMode/PlayMode tests.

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

Report the MCP capabilities used, changed assets, resolutions/states, Console result, audit score,
screenshot paths, and unresolved production-art/localization decisions.
