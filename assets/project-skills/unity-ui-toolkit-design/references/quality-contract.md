# UI Toolkit mobile-game quality contract

## Hierarchy and visual grammar

- Give each screen one dominant action or object. Allow at most two secondary accents.
- Establish hierarchy with size, contrast, and position before glow or extra color.
- For colorful casual games, favor a saturated canvas, compact dark/light chrome, chunky rounded
  cards, dark 2–3 px outlines, and short 3–5 px hard shadows.
- Use green for claim/play, yellow for progress/reward emphasis, purple for premium, and red for
  attention only when those roles match the project.
- Keep icons inside consistent optical boxes. Never use color alone for a critical state.

## Tokens

Define semantic tokens before screen USS:

- Color: canvas, surface, raised, ink, muted, primary, secondary, success, warning, danger, outline,
  scrim.
- Spacing: 4, 8, 12, 16, 24, 32 logical pixels.
- Radius: 8 chip, 12 control, 16 card, 24 hero.
- Type: 12 caption, 14 small, 16 body, 20 title, 28 display.
- Control: 48 minimum hit target, 52 default button, 64–76 bottom navigation before safe padding.
- Depth: outline, short shadow, optional highlight edge.

Keep literal colors and repeated numbers out of screen-specific USS when a token applies.

## Layout

- Start portrait work on a 390×844 reference unless the project specifies otherwise.
- Use PanelSettings Scale With Screen Size and document the width/height match policy.
- Keep the root full screen and persistent controls inside a dedicated safe-area element.
- Let content grow/shrink; bound headers and navigation.
- Use minimum sizes for localized text containers. Do not scale body text down to fit.
- Reserve absolute positioning for overlays, badges, notification dots, and intentional stage actors.

## Components and states

Every reusable interactive component needs one stable hit root, icon/label slots, optional badge,
and default, active, selected, disabled, focus, locked, and claimed variants when applicable.
State changes must not cause geometry jumps.

## Engineering

- Keep UXML shallow and semantic; avoid selector depth above three.
- Separate tokens, components, and screen USS.
- Query unique behavior hooks by `name`; style through classes.
- Register and unregister callbacks symmetrically.
- Use `ListView` virtualization for large collections.
- Profile representative content and production-like textures, not empty placeholders.

## Evidence

Require a clean Unity compile/Console, audit score ≥90 with zero errors, primary and narrow
screenshots, safe-area proof, long-text proof, state-matrix proof, and a list of missing art/fonts.
