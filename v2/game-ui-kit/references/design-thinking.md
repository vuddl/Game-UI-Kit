# Design thinking for game UI (short version)

How to read and judge a game UI screen. `$export2` uses it to understand an approved mockup before planning its components; the mockup commands will get a fuller version later. These are ways of thinking, not thresholds: nothing here is checked by a number, and nothing here lets you change an approved design.

Source: `rebuild/inventory/1-thiet-ke.md`. Each point names its rule ids (TK-xxx) and the user's decisions (T-x, K-x in `5-quyet-dinh.md`).

## 0. What `$export2` may and may not do with this

- The mockup the user sent through the form is the approved design target. Reproduce it; do not improve, simplify, restyle or complete it (TK-036, TK-107).
- Use the sections below to decide WHAT each thing on the screen is (its role, whether it repeats, whether it stretches, whether it is text). That decides the component plan.
- If you see a real problem in the design (a missing state, unreadable text, a cut character), say it to the user in one sentence. Do not fix it silently in the sprites (TK-121, TK-070).

## 1. Read the screen before naming any asset

For every screen answer, in this order (TK-001, TK-002, TK-003):

1. What is the player doing here, what must they read, what is the next action?
2. What kind of presentation is it: full screen, popup over a dimmed parent, HUD over gameplay, overlay?
3. What is the reading order: the first thing seen, then the second?
4. Which parts are structure shared with other screens, and which are content that changes (art, numbers, names)?

Only then list assets. Structure and hierarchy decide the split; the look of one screenshot does not (TK-003, TK-011).

A screenshot or prototype proves function, data and states. It does not prove that a behaviour works, and it does not lock art style unless it is the approved target (TK-006, TK-060).

## 2. Hierarchy and the main action

- One screen has ONE primary action, the most prominent one. Other choices are secondary and look lower in rank, even when the screen offers two options (TK-028, T9).
- Attention is spent by size, contrast, colour area, empty space and detail, in the order things must be understood (TK-027).
- The main content must stand off the background; a card that melts into the scene is a defect (TK-029).
- The strongest accent belongs to the primary action (TK-090).

For the plan: the primary button and a secondary button are usually different components (different body), not one sprite in two tints, unless the target really shows the same body.

## 3. Groups and repeated things

- Controls are grouped by intent and by when they are used. A group reads through position, spacing and alignment; it does not need a shared panel behind it (TK-042).
- Items of the same level are the same component at the same size. Take the cleanest instance as the standard (TK-050).
- The same thing across screens keeps one identity: the coin on the shop is the coin on the home screen (TK-134, TK-081).
- Player/profile, ordinary feature buttons, and special offers are different groups with different treatments (TK-046, TK-047, T3).
- Settings usually sits in a top corner, on the currency row; a soft default, not a law (TK-048, T2).
- A full-screen child screen normally uses a Back button at the top left rather than a close X (T6).

For the plan: repeated things become ONE base component with many placements; a group is not a sprite.

## 4. Popups and dim

- A popup is an opaque, readable surface over its parent, dimmed by a black layer and not blurred, unless the approved design says otherwise (TK-123, TK-124, T5).
- The backdrop is the approved parent screen itself in its state before the popup, dimmed once. It is never redrawn or regenerated (TK-125, TK-126).
- Size the popup from its real content; when content grows the body stretches while corners, border and header keep their scale (TK-038).
- A popup cut out of its screen must be clean on the dimmed parent: no leftover rectangle, no clipped shadow (TK-128).

For the plan: the popup panel is a stretchable body; its backdrop is derived from the parent screen; header, close button and content are separate.

## 5. Lists, scroll and masks

- A list that can grow needs an overflow behaviour; a partly hidden item at the edge is the cue that more follows. A mask is preferred to a scrollbar unless scroll position matters (TK-135, TK-136, T7).
- Items keep their true size. What is hidden is hidden by the viewport mask, never by squeezing the last row (TK-137).

For the plan: a half-visible card is a full card under a mask.

## 6. Do not fit by shrinking or stretching

- When space is short, the answer is structure, spacing, content or a stretchable body. Never shrink all text, buttons and icons together to fit (TK-039).
- Never stretch an icon, text or call-to-action unevenly. Changing the proportions of a button means rebuilding its body while keeping silhouette, end caps and padding (TK-041).
- Measure the body of a panel or card, not its decoration or shadow that sticks out (TK-040).
- Ads (MREC, banner) are an input of the layout, placed first; they are placeholders, never game sprites (TK-061, TK-066).

For the plan: only bodies stretch, along the axes the design needs; everything else is fixed-size.

## 7. Text and lettering

- All visible UI copy is English, short and readable at the size it has on a phone (TK-167, TK-059, TK-058).
- Labels, descriptions, prices and changing values are editable text. Decorative lettering (logo, sign, title with relief or a curve) is artwork with its effects (TK-148).
- Text effects depend on role: a display title may carry a strong outline and shadow that a normal label does not. A shadow is not an outline (TK-147).
- Text is centred on the measured main face of its button or panel, ignoring transparent padding, outer shadow and ornaments (TK-149).
- Fonts are chosen by role and likeness to the design; a near substitute is reported as a substitute (TK-142, TK-146).

For the plan: text on a body is live text with a label; only true lettering becomes a sprite, with its exact words.

## 8. Icons, states and meaning

- A control's form (colour, frame, symbol) must say what it does. Colour meaning belongs to the game's own system (TK-153, TK-154).
- A "simple" icon has few shapes and reads small, but keeps the art language of the set; it is not a flat silhouette in the text colour (TK-155).
- Variants that differ only by flip or rotation share one icon; a different meaning or state needs its own art (TK-157).
- Three independent axes: selection, availability, action priority. Selected/unselected, on/off, available/unavailable and locked must each be distinguishable (TK-159).
- Locked must read as locked through the whole treatment, with the geometry kept (TK-160).
- No default disabled or pressed state for buttons. States the design shows (locked, unavailable, grey) are kept (TK-161, K3, M4).
- A status badge (NEW, HOT) attached to an item survives every revision; it is not decoration (TK-163, TK-158).

For the plan: a state gets its own art only when the target shows it or the form asked for it; a badge is its own component.

## 9. Style, colour and material (for judging likeness)

- A style is described by visible traits: proportions, silhouette, outer contour versus inner lines, light and dark masses, face and edge, material detail, depth (TK-071).
- The UI style is the style of the UI layer, not of the game world; a 3D world keeps its look under a flat or cartoon UI (TK-067, TK-068).
- All screens share one family of components: same surface treatment for controls of the same rank; a new component inherits the structure and changes only symbol or colour (TK-081, TK-082).
- A palette assigns roles (background, frame, value, action, state) by area, value and saturation. Unity is not one hue for everything (TK-088, TK-089).
- Depth comes from related face and edge colours, a contour and deliberate light. The dark contour goes around the outside of a volume only (TK-094, TK-095).
- Shadow, glow and effects match the reference in colour, direction, offset, strength, softness and spread at the final display size. "Subtle" is not a default, and higher quality does not mean a weaker shadow (TK-097, T8).
- Keep volume, bevel depth, rim width and shaped highlights. A "cleaner" version with another form is not the approved design (TK-099).
- Finish does not come from more gloss, bevel, glow or decoration; it comes from consistent shapes, typography, icons and a clear hierarchy (TK-078).
- Decoration needs a reason; its amount is not a measure of quality. Never add ribbons or icons to look richer (TK-164, TK-165).

For the plan and the prompts: describe each element by these traits when you reword a generation prompt, and compare the result with the crop on the same traits.

## 10. References and how closely to follow

- Every reference has a stated role: what is learned from it (style, layout, function), what is not, and how binding it is (TK-100).
- "Refer to / follow" means close, about four fifths, with the rest adapted to the game. "Exactly like / use this directly" means the same colours and parts, except functions the game does not have (TK-103, TK-104, T1).
- Authority by attribute: an approved full screen rules the visual language; a close-up of a component rules its identity; the approved layout rules position and content; a screenshot rules function (TK-107).
- Never add a feature the game does not have because a reference shows it (TK-008, TK-009).
- Original work, not a copy of someone else's kit, unless the user owns or licensed it (TK-076).

In `$export2` the approved targets are the only authority for look; the crops in a generation request show identity.

## 11. Backgrounds

- Every screen has a background; never a flat placeholder (TK-113).
- A UI background (gradient, pattern) and a scene background (a painted place) are different things: the first may be compact or tiled, the second is kept whole (S4, TK-116).
- Pattern elements must be large enough to read on a phone (TK-117, S5).
- Characters and props are not left cut in mid-air; a bust needs a frame, a screen edge or a real object covering it (TK-120).

## 12. Reviewing

- A passing check proves what it measures and nothing more. Geometry or similarity passing does not prove hierarchy, meaning, composition or style; your own judgment is not evidence either (TK-055, TK-172).
- Judge at the real display size on the target device (TK-058).
- Layout quality and style quality are two axes; one can pass while the other fails (TK-080).
- Fix the cause in the layer the feedback names. Short, local feedback does not cancel earlier constraints and does not become a rule for the whole game (TK-070).
- Choose review criteria by the task; do not run every criterion on every screen (TK-173).
- One project's choices (exact colours, sizes, fonts, button order) never become defaults for another project (TK-074, TK-045).
