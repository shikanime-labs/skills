# Accessibility Audit (UI Diffs)

Load when the diff touches rendered markup, components, or styles. The
generic pass reads the code; this audit reads what assistive technology
receives — the accessibility tree, not the DOM. Findings qualify under
the Flag test in `SKILL.md`; a barrier that makes a flow unusable by
keyboard or screen reader is `important` or higher.

## Semantic structure

- Native elements over generic containers: a real button for an action,
  a real link for navigation, real form controls. A `div` with a click
  handler is a finding unless it carries a role, keyboard support, and
  focus handling.
- Name, role, and value are correct on every custom widget; a custom
  role replaces the native semantics it fakes, never supplements them.
- Icon-only controls carry a text label; decorative graphics are hidden
  from the accessibility tree, not left silent.

## Keyboard and focus

- Every interactive element is reachable and operable by keyboard, in a
  logical order.
- Focus is visibly indicated at every stop, with a high-contrast
  indicator that survives the component's own styles.
- Modals trap focus while open and release it cleanly on close (Escape
  or an explicit close button); dropdowns and menus restore focus to
  the trigger element.
- Drag interactions have a single-pointer alternative.

## Perceivable content

- Text contrast is at least 4.5:1; large text and UI components at
  least 3:1.
- Color is never the only carrier of meaning — an error or status also
  changes text or an icon.
- Non-text content has an alternative that states its purpose; alt text
  does not begin "Image of" — the role is already announced.
- Content reflows and stays functional at 400% zoom and text scaling.

## Understandable and robust

- Touch and click targets are at least 24x24 CSS pixels (44x44 on
  native platforms).
- Form errors are text-based, describe the problem, and suggest the
  correction; the same data is never asked twice.
- Dynamic status updates are announced through a live region without
  moving focus.
- On native platforms the same bars map to the platform's label and
  trait APIs — a missing label or trait is the finding's fix.

## Audit procedure

1. Read the rendered output, not only the diff: for each changed
   component, state what the accessibility tree carries (name, role,
   value) and what it loses.
2. Walk the changed flow keyboard-only; note every stop that is
   unreachable, invisible, or out of order.
3. Check the numeric bars — contrast, target size, zoom reflow, focus
   visibility — against the changed components.
4. Report each barrier as a finding at its line, naming the WCAG
   success criterion it breaks (2.1.2 no keyboard trap, 1.4.3 contrast
   minimum, 2.5.8 target size minimum, 4.1.2 name, role, value).
