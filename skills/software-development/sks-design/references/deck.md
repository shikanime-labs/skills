# Deck

Read this before building a presentation deck: an HTML slide deck, a pitch
or workshop deck, a PPTX-to-web conversion, or an enhancement of existing
HTML slides. The deck is a surface like any other — the same direction
doctrine applies — but the viewport-fit gate and the density caps are
deck-specific hard rules.

## Non-Negotiables

1. **Zero dependencies.** Default to one self-contained HTML file with
   inline CSS and JS. Fonts may come from a font CDN.
2. **Viewport fit is mandatory.** Every slide fits inside one viewport with
   no internal scrolling.
3. **Show, don't tell.** Discover the user's taste with visual previews,
   not an abstract style questionnaire.
4. **Distinctive design.** No generic purple-gradient, Inter-on-white,
   template-looking decks.
5. **Production quality.** Accessible, responsive, performant; semantic
   structure (`main`, `section`, `nav`), keyboard-only navigation, and
   `prefers-reduced-motion` support.

## Workflow

1. **Detect the mode.** New presentation (topic, notes, or draft), PPT/PPTX
   conversion, or enhancement of existing HTML slides.
2. **Confirm the deliverable size.** Ask only the minimum: purpose (pitch,
   teaching, conference talk, internal update), length (5-10, 10-20, 20+,
   or a single one-pager), and content state (finished copy, rough notes,
   topic only). When the user supplies a slide count, honor it and state
   the deliverable size in one short line before building ("Confirming
   deliverable size: 1-slide architecture overview"). "Everything about X"
   alone does not imply one slide. If the user has content, have them paste
   it before styling.
3. **Discover the style.** If the user knows the desired style, use it
   directly. Otherwise default to visual exploration: ask what feeling the
   deck should create (impressed, energized, focused, inspired), generate
   two or three single-slide preview files in a scratch directory — each
   self-contained, showing typography, color, and motion clearly, under
   roughly 100 lines of slide content — and ask which to keep or what to
   mix.
4. **Build.** Output `presentation.html` or a named file; an `assets/`
   folder only for extracted or user-supplied images. Required structure:
   semantic slide sections, CSS custom properties for theme values, a
   presentation controller for keyboard, wheel, and touch navigation, a
   progress indicator or slide index, reveal-on-enter animation triggers,
   and reduced-motion support. Prefer atmospheric backgrounds, strong type
   hierarchy, and abstract shapes, gradients, grids, and noise over
   illustrations.
5. **Enforce viewport fit** (hard gate, below).
6. **Validate** at 1920x1080, 1280x720, 768x1024, 375x667, and 667x375.
   If browser automation is available, verify no slide overflows and that
   keyboard navigation works.
7. **Deliver.** Delete temporary previews unless the user wants them. Open
   the deck with the platform opener when useful. Summarize file path,
   style used, slide count, and the theme customization points.

## Viewport Fit

- Every slide uses `height: 100vh; height: 100dvh; overflow: hidden;`.
- All type and spacing scales with `clamp()`.
- When content does not fit, split into multiple slides.
- Never solve overflow by shrinking text below readable sizes.
- Never allow scrollbars inside a slide.

## Density Caps

Maxima unless the user explicitly asks for denser slides and readability
still holds:

| Slide type | Limit |
| --- | --- |
| Title | 1 heading + 1 subtitle + optional tagline |
| Content | 1 heading + 4-6 bullets or 2 short paragraphs |
| Feature grid | 6 cards max |
| Code | 8-10 lines max |
| Quote | 1 quote + attribution |
| Image | 1 image constrained by viewport |

## PPTX Conversion

1. Prefer `python3` with `python-pptx` to extract text, images, and notes.
2. If `python-pptx` is unavailable, ask whether to install it or fall back
   to a manual/export-based workflow.
3. Preserve slide order, speaker notes, and extracted assets.
4. Then run the same style-selection workflow as a new presentation.

Keep conversion cross-platform; do not rely on macOS-only tools when Python
can do the job.

## Anti-Patterns

- Generic startup gradients with no visual identity.
- System-font decks unless intentionally editorial.
- Long bullet walls; code blocks that need scrolling.
- Fixed-height content boxes that break on short screens.
- Invalid negated CSS functions like `-clamp(...)`.

## Deliverable Checklist

- The deck runs from a local file in a browser.
- Every slide fits the viewport without scrolling.
- The style is distinctive and intentional; animation is meaningful, not
  noisy; reduced motion is respected.
- File paths and customization points are explained at handoff.
