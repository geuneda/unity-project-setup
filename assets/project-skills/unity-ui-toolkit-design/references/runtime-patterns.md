# UI Toolkit runtime patterns and pitfalls

## PanelSettings

For portrait mobile UI, begin with Scale With Screen Size, 390×844, Match Width or Height, and a
width-first match value of 0. Change this only for a documented fixed-height or landscape policy.

Unity 6.5 can clear a newly-created UIDocument's PanelSettings reference during its first scene
serialization. For generated scenes, persist PanelSettings and VisualTreeAsset in a small custom
bootstrap component and assign them to UIDocument in `OnEnable`. Do not rely on editor-frame timing.

## Safe area

`Screen.safeArea` is in screen pixels with a bottom-left origin. UI Toolkit uses a top-left layout
origin. Convert the top padding from `Screen.height - safeArea.yMax`, scale each axis into panel
space, and guard unresolved layout with `!(value > 0)` because early dimensions may be NaN.

Reapply when screen size, safe area, or root geometry changes.

## Collections and animation

- Use `ListView` for large data-backed collections and reuse item visuals.
- Prefer `RefreshItems` when item count is stable; use rebuild only for structural changes.
- Prefer transform/opacity transitions. Layout-property animation can trigger repeated layout and
  geometry work.
- Use `UsageHints.DynamicTransform` only for elements that truly transform frequently.

## USS

- `:last-child` is ignored with an "Unknown pseudo class" warning (seen on 6000.7). Remove the
  trailing gap with a negative margin on the container instead.
- USS has no `box-shadow`. Draw depth with a dedicated shadow element or a thicker bottom border.
- Border width and font size change box sizes. Put outlines on an absolutely positioned face element
  and give text boxes a fixed height, so swapping the token file does not move the layout.

## Art and text

- Import scalable panel/button art as Sprite and configure borders for 9-slice.
- Keep icon bounding boxes consistent and distinguish deliberate from accidental transparent
  padding.
- Verify Korean, Latin, digits, and symbols against the production font/fallback setup.
- Bake static ornament into atlased art instead of creating many decorative VisualElements.
