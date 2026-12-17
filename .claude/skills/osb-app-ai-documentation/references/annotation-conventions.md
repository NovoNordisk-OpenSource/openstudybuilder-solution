# Annotation conventions (OSB application)

Same visual house style as the NeoDash guides, so both kinds of guide look alike.
Mechanics: `templates/annotation-snippet.js` (`osbAnnotate`, `osbFind`, masks).

## Files per target

- **Annotated** → `documentation_portal/osb-app-docs/<slug>/assets/annotated-<slug>-NN-<step>.png`
  — referenced in the draft. Red box plus either a named arrow or a letter badge (see below).
- **Clean** → `documentation_portal/osb-app-docs/<slug>/assets/<slug>-NN-<step>.png`
  — sidecar for review / re-rendering. Both are masked (sensitive info covered).

Order: **mask → annotated → clear annotations → clean → act**. The target can move
after a click, so the annotated shot always comes first.

## Two annotation kinds — pick one per screenshot

The two kinds do different jobs. Do not mix them on the same element.

| Kind | Looks like | Use when | Reader's task |
|---|---|---|---|
| **Name it** | Red box + arrow + white label chip with the UI name. No letter. | Orientation / overview shot: the reader must learn what a part of the UI is CALLED (Hamburger menu icon, Breadcrumb trail, Preference button, Slider, Search bar, Three dots button, Eye icon). | Recognise the name, then use it to find the same element in the live UI. |
| **Point to it** | Red box + letter badge (A, B, C…). No arrow, no label. | Procedure shot: the guide text already names the control and refers to it as "(A)", "(B)". | Follow the guide text in the screenshot; the letter ties the sentence to the place. |

Rule of thumb: a label chip answers "what is this called?"; a letter answers "which one
does the text mean?". A procedure screenshot with labels repeats the text and clutters
the UI; an overview screenshot with only letters teaches no names.

## Style

- Red `#e01e28`, box stroke 3px. Arrow 3px with triangular head, white label chip with
  red 2px border and bold red 15px Arial text (name-it kind only).
- **Letter badges** (A, B, C…): letters in reading order (left→right, top→bottom)
  within an image. Letters are unique within one procedure: when a procedure has
  several images, the letters CONTINUE across them (image 1 A–C, image 2 D–F…) so
  "(E)" never needs "in the previous image". Restart at A for the next procedure
  (the next bold-headed block). A reference to an image of another procedure names
  that image explicitly. Never digits — digits are ordered steps in the prose, letters are places on the
  screenshot. Badge: filled red circle, radius 13, on the box's top-left corner, white
  bold 14px letter. Used on procedure shots even with a single target if the text says "(A)".
- **Arrows** (name-it kind): never `arrow: 'auto'` — its guessed origin lands on top of
  other UI and draws odd diagonals. Pass `arrow: { x, y }`, the CENTRE of the label chip, placed in empty space next
  to the target (the arrow then runs from the chip to the nearest box edge). Keep
  arrows short and straight, keep chips off other controls and off each other, and
  make sure no arrow runs through another chip. Short UI names make this easier
  ("Preferences", not "Preferences button"). Check the PNG; expect a few iterations.
  For a target that is not one element (breadcrumb text, a group of tabs), append a
  temporary `position:fixed` div over it, annotate that, then remove it.
- Label wording = the UI wording ("Add activity"), not a paraphrase. If the control has
  no visible text, use the tooltip wording or the name the guide uses.
- No translucent fills, no click traces, no blur. Consistency beats cleverness.

## When to annotate

- A control the reader must click, select or fill (**Add activity** icon, a mandatory
  field, a dropdown, **SAVE**).
- An area the prose calls out as "(A)", "(B)" → point-to-it kind (letter).
- A page's main UI elements the reader must learn by name (first page of a guide,
  "Page overview" sections) → name-it kind (arrow + label), as in the Study Activities
  overview shot. Name only what is specific to the page (its tabs, filters, page-level
  buttons); leave out the shared shell (side menu, top bar, breadcrumb, search, row menu,
  table) that every page has and that is named elsewhere.

## When not to annotate

- A pure layout shot where no element needs naming (a whole page or tab).
- A result shot ("the table now lists…").

## Matching targets exactly

Never box by substring. `osbFind('Activities')` matches only a control whose whole
text is `Activities`, not `Activity Instances`; it throws on zero or multiple
matches. For fields, find by the visible label inside the form dialog:
`osbFind('Activity name', { within: '.v-dialog' })`, or use a selector taken from
`browser_snapshot`. After annotating, check every expected letter drew a box
(a missing badge means the selector hit another element) by looking at the image.

Icon-only buttons (table header, row menu) have no text for `osbFind`: hover for the
tooltip wording, then pass the element itself (see `app-navigation.md`).

## Manual path (no browser)

When screenshots are supplied by hand, draw the same boxes with
`.claude/skills/osb-neodash-ai-documentation/templates/annotate-manual.py` (JSON spec
of pixel boxes; identical style). Mask sensitive areas by adding filled rectangles
with Pillow or by re-taking the shot.
