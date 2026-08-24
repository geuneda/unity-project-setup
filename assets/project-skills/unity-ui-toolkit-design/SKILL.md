---
name: unity-ui-toolkit-design
description: Build, revise, diagnose, or review polished Unity UI Toolkit interfaces with the Unity CLI (com.unity.pipeline). Use automatically for UXML, USS, UIDocument, PanelSettings, runtime UI controllers, mobile game HUDs, shops, inventories, battle passes, popups, bottom navigation, reference-image recreation, safe-area bugs, responsive layouts, UI consistency audits, or requests to improve agent-authored Unity UI quality.
---

# Unity UI Toolkit Design

Produce game-ready UI through a constrained design system and an evidence loop. Do not stop at
valid UXML or a successful import; prove the result in Game View.

## Load only what is needed

- Always read [references/quality-contract.md](references/quality-contract.md).
- Read [references/unity-cli-workflow.md](references/unity-cli-workflow.md) when a connected Editor
  (`unity status` shows `ready`) is available or requested.
- Read [references/runtime-patterns.md](references/runtime-patterns.md) when creating UIDocument,
  PanelSettings, safe-area, or runtime controller code.
- Copy from `assets/ui-toolkit-starter/` when the project lacks an equivalent token system.
- Preserve coherent project conventions instead of forcing the starter namespace.

## Workflow

### 1. Inspect

Determine the Unity version, orientation, target resolutions, existing UXML/USS, PanelSettings,
UIDocument, themes, fonts, sprites, controllers, localization policy, and the commands exposed by `unity list`.
Capture a baseline Game View and Console state.

For reference images, extract hierarchy, repeated components, color/type/spacing roles, depth,
navigation, and state grammar. Do not copy proprietary logos, characters, or named assets.

### 2. Declare the UI contract

Before editing, define:

- one focal point and one primary action;
- semantic color roles and a 4-point spacing scale;
- type roles, corner families, and no more than three depth levels;
- reusable components and required states;
- safe chrome, flexible content, CTA, and navigation zones.

Do not introduce a visual value when a token or component already expresses it.

### 3. Build system-first

- Keep structure in UXML, shared presentation in USS, and behavior/binding in C#.
- Use semantic classes and variables. Do not add inline UXML styles.
- Use flex layout for the skeleton; reserve absolute positioning for overlays and deliberate stage
  composition.
- Put persistent controls inside a safe-area element.
- Keep hit targets at least 48 logical pixels.
- Use 9-slice sprites for illustrated scalable panels/buttons.
- Use `ListView` for long data-backed collections.
- Toggle state classes instead of mutating many inline styles.
- Animate transform and opacity instead of layout dimensions.

For a greenfield screen:

```bash
python3 <skill-dir>/scripts/new_screen.py \
  --name BattlePass \
  --output Assets/UI/BattlePass
```

Treat the output as a guarded starting point, not finished art.

### 4. Run the evidence loop

After every coherent edit:

1. Refresh assets and wait for compilation.
2. Read and fix new Console errors.
3. Enter Play Mode and reproduce representative content/state.
4. Capture the actual Game View at the target resolution.
5. Inspect the PNG for clipping, overlap, hierarchy, text fit, dead space, and state clarity.

When installed, invoke `verify-loop` for the complete Play Mode and screenshot procedure.

### 5. Audit

```bash
python3 <skill-dir>/scripts/audit_ui.py Assets/UI
```

Fix every error. Review warnings deliberately. Use `--strict` for CI.

### 6. Test the matrix

Test 360×800, 390×844, and 430×932 portrait, or three equivalent landscape sizes. Include:

- notch/safe-area simulation;
- long localized text and large numbers;
- empty/loading/disabled/locked/claimed/selected states;
- primary touch input and scrolling;
- primary and narrow screenshots.

Review twice: first hierarchy/balance/color dominance, then alignment/baselines/icon sizing/text fit.
Cap blind polish iterations at three; then identify the missing art, font, API, or product decision.

## Completion gate

Finish only when compilation and runtime logs are clean, audit errors are zero, primary and narrow
screenshots were inspected, safe area and long content pass, and repeated decisions live in shared
tokens/components. Report tested resolutions, audit result, screenshots, and remaining production
asset substitutions.
