# Sprite production: plan, generate, repair

Knowledge for the `author`, `generate` and `fix` actions of `export next`. It explains how to do the work well; it does not set the order of steps (the script does) and it does not restate the numbers of the checks (the policy does). When this file and the JSON of an action disagree, the action wins.

Sources: `rebuild/inventory/2-san-xuat.md` (SX-xxx) and the user's decisions in `5-quyet-dinh.md` (K, S, M, N, T, Đ).

<a id="lap-ke-hoach"></a>
## 1. Writing the component plan (`author`, stage `plan`)

The plan lists every sprite needed to rebuild the approved screens, where each one sits, how big its file is, and how many images you will generate. The user approves it (and its image count) before anything is generated. You write `drafts/plan.json` in the kit; the script checks it, fills its own fields and imports it.

### How to look at a target

Open every image in `targets` at full size. A target is the design to reproduce: do not add features, icons, badges or decoration that are not in it, and do not drop a detail that belongs to one screen to save an image (SX-005, SX-006). For each screen list what is there, by function, before thinking about files. [design-thinking.md](design-thinking.md) explains how to read a screen.

Measure boxes on the target image in its own pixels (`size` of the target). A box is `[x, y, width, height]` of the FULL shape of the element, shadow and glow included. Do not use expected or rounded sizes (SX-037).

### Split by role, never by what is visible together (SX-051)

One sprite holds one role. The plan gate refuses a sprite that mixes them.

| What you see | Components |
|---|---|
| A button with a label | the button body (`role: button`, `parts: ["frame", "surface"]`, `text: "live"`); the label is live text given as `label` on the placement |
| A button with an icon | the body, and the icon as its own component |
| A popup | the panel (`panel`), the close icon, each button body, each icon; the title is text or lettering |
| A progress bar or slider | track, fill and thumb are three components (`role: bar`, `parts: ["track"]`, `["fill"]`, `["thumb"]`) (SX-030) |
| A card with art, a price and a badge | the frame, the item art, the badge; the price is live text |
| A currency counter | the plate (frame), the coin icon; the number is live text |

Roles: `button`, `panel`, `frame`, `bar`, `tab`, `icon`, `item`, `art`, `lettering`, `background_ui`, `background_scene`, `backdrop`. Parts: `frame`, `surface` (the two may go together), `icon`, `badge`, `item`, `art`, `track`, `fill`, `thumb`, `background`, `lettering`. The exact lists arrive in `fields` of the action.

### Text (SX-052)

- Ordinary text (labels, descriptions, numbers, prices) is never drawn into a sprite. On a component: `text: "live"` and a `label` on each placement. Standing alone (a title, a paragraph, a value): an entry in the top-level `texts`.
- Decorative lettering that is artwork (a logo, a carved sign, a title with relief) is its own component: `role: lettering`, `parts: ["lettering"]`, `text: "lettering"`, and a `label` with the exact English words on every placement. Use it only when live text cannot reproduce the look.
- `text: "none"` for everything else. Parts `text` and `number` exist only to be refused.

### One master for one thing (S3, SX-023)

The same thing on several screens (close icon, coin, the green button) is ONE component with several `placements` and `layer: "base"`. Never plan `icon_coin_home` and `icon_coin_shop`; never put a screen name or an instance number in an id. Two components whose crops look the same are refused. Keep real differences apart: two designs that only resemble each other stay two components.

- `layer: "base"`: used in two or more places (or add `layer_reason` when you keep a single-use element in the base on purpose).
- `layer: "screen"`: belongs to one screen.
- Ids: lower case `a-z0-9_`, named by function (`btn_green`, `icon_close`, `panel_popup`), no state suffix.

### Where the image of a component comes from (`master`)

| `master` | Use when |
|---|---|
| `{"kind": "generate", "sheet": "<sheet>"}` | the normal case: the element is redrawn clean by `image_gen` from the approved screen |
| `{"kind": "reuse", "from": "<file in the kit>", "sha256": "..."}` | a usable approved sprite already exists in the kit; it is reused unchanged (SX-018) |
| `{"kind": "crop_clean", "layout": "<layout>"}` | the element is an opaque rectangle that nothing overlaps on the target (for example a full background): it is cut from the target as it is |
| `{"kind": "derived", "parent_layout": "<layout>"}` | the dimmed backdrop of a popup: `role: backdrop`, `parts: ["background"]`, one placement over the whole canvas, `export_size` equal to the canvas. It is built by the script from the approved parent screen; it is never generated and never cut from the popup image (T5, SX-089) |

| `{"kind": "variant", "of": "<base>", "colors": [["#base", "#new"], ...]}` | a colour variant: the SAME drawing as `<base>` in other colours (the green purchase button and the red close button of the yellow claim button, the purple tab of the gold tab). A variant shorter or longer than its base is the base stretched by its 9-slice: it keeps the base's `export_size` and `stretchable`, and its placements have their own sizes along the stretch axis. Its master is the base master recoloured by the script; no image is generated or counted. 1-6 pairs: each main colour of the base (face, top light band, bottom thick band, coloured outline) and the matching colour measured on the variant's demo; black, white and grey need no pair. It is checked like any sprite against its own demo. It has ONE attempt and never falls back to a generated image (user 09/12): a clean recolour that differs from its demo is shown to the user on the sprite page next to the demo (`REGION_SHOWN_TO_USER`, like a drawing made again); a recolour a sprite gate blocks stops the component for the user to look at |

An element that sits on other art can never be `crop_clean`: its crop would carry the background behind it, which is a blocking defect.

<a id="bien-the"></a>
**Components and their variants (user 08/12).** Before writing the plan, sort the screen's elements into families. The same drawing at the same size in the same colours is ONE component with several placements (instances). The same drawing in other colours is a family, also when one member is another stretched or shortened by a 9-slice (a long yellow button and a short red one with the same ends and corners): the member with the largest placement is the base (`generate`, stretchable along the axis the members differ in), every other member is a `variant` of it with the base's `export_size` and `stretchable`. Another shape is another component. A family shares one structure in the sprite step and in the PSD (one recipe, the variants differ only in colours).

### Size (S2)

`export_size` is `[width, height]`, both multiples of 4.

- **Not stretchable** (icon, item, art, lettering, thumb, a button used at one size): the largest placement, each side rounded up to a multiple of 4. Larger wastes memory, smaller is upscaled in the game; both are refused.
- **Stretchable** (panel, frame, long button, bar track and fill, tab): the most compact version that keeps both ends or all corners intact. Along a stretch axis the file is short (corners plus a small plain middle), never longer than the smallest placement; along a fixed axis it follows the rule above. The size in the game comes from 9-slice.

All placements of a fixed component must have the same proportions; a stretchable one may differ only along its stretch axes. If instances differ otherwise, they are different components or your boxes are wrong (SX-057).

### Stretch and 9-slice (S1)

`stretchable: {"axes": "" | "x" | "y" | "xy", "reason": "..."}`. Only bodies stretch: `button`, `panel`, `frame`, `bar`, `tab`, `background_ui`, `backdrop`. Give the reason from the design ("the popup grows with its content", "the button is used at two widths"). A stretchable component gets `nine_slice: {"status": "proposed"}`; borders are measured by the script and 9-slice is used only once it is approved. The user decided that the component stretches when they approved the plan; when the script then rebuilds the sprite at every size it is used at and gets the master back (`sprite.nineslice_roundtrip`), it approves the 9-slice itself (`approval_id: "auto"`, listed in the delivery report). Only a 9-slice it cannot prove is shown to the user, with its preview at the smallest and the largest real size. You never set `approved`.

Plan stretchable bodies with a plain middle: labels, icons and ornaments that would be stretched are separate components placed on top (SX-029, SX-065).

### States (K3, M4)

`states: ["normal"]`. Do not plan `pressed` or `disabled` unless `requested_states` of the action lists them. A state that is visible in a target (a locked card, a grey unavailable button) is kept: add the state to `states` and mark the placement that shows it with `"state": "<name>"`.

### Items cut by a mask (SX-055)

A card or item partly hidden by a scroll area or a screen edge is planned as the full shape, at the size of its fully visible siblings. Give the full box (it may extend past the visible area) and name the mask in `clip`. Never plan a half card, and never use `_partial` in a name. Declare the visible area of the scroll view once, in the top-level `masks` of the draft: `"masks": [{"layout": "shop__v1", "name": "product_viewport", "box": [287, 330, 1165, 505]}]`, measured on the demo where the last card is cut. The assembled screen, the PSD (a layer mask on the item's group) and the comparison with the demo keep only the part inside that box. An item that leaves the screen edge may use `clip` without a mask: the screen edge is the mask.

When the user wants a part drawn inside a panel kept in the panel's own sprite (a title band merged into the panel, not a component of its own), plan the panel alone with that part in its `shape_note`, and declare the part's region on the placement: `"built_in": [{"box": [245, 119, 1242, 125], "note": "purple title band"}]`. Only panels, frames, tabs and background_ui take `built_in`; the plan gate then counts that region as claimed by the panel. Everything drawn on the band (lettering, icons, a close button) still needs its own component or `texts` entry.

### Objects that cover each other (z-order)

Decorative objects often overlap (a pile of tools behind a title plaque, a character behind a panel). Each object is still ONE whole sprite: the image tool redraws the complete object, not the part you see.

- Give the box of the WHOLE object, estimated from the visible part and the shape of the thing (a bottle continues below the plaque that hides its base). The box may overlap other components. A box drawn around the visible part only has other proportions than the sprite and comes back as `PLAN_BOX_ASPECT`.
- Say what is in front with `"z"` on the placements: a larger `z` is drawn later (on top). A placement with `z` is drawn above every placement without one, so give `z` to the covered objects AND to the component that covers them (for example tools `0`, `1`, the plaque `2`, the cloth lying over the plaque `3`). Without `z` the script orders by role (backgrounds, panels, frames, bars, buttons, items, icons and art, lettering).
- The re-assembled screen is compared with the demo as a whole picture, so a correctly ordered covered part is not counted against the object.

<a id="lop-truoc-sau"></a>
### One object partly behind and partly in front of another (`front`, a sprite mask)

Sometimes one object is tucked behind another and also hangs over it (on the mockup the cloth lies behind the top edge of the title plaque, and its tip falls in front of the plaque). No single `z` can draw that. The user asked for a mask: the object stays ONE whole sprite, it is placed BELOW the other component (its `z` is smaller), and the part that must show in front is given as a polygon:

```text
{"layout": "pause__v1", "box": [652, 880, 228, 140], "z": 1,
 "front": {"over": "panel_title", "polygon": [[800, 950], [880, 950], [880, 1020], [800, 1020]]}}
```

- `over`: the component it shows in front of (on the same screen). `polygon`: at least 3 points in screen coordinates, around the part of the object that lies in front on the mockup; the part outside the polygon stays behind `over`. Trace the polygon on the GENERATED sprite as it is placed in its box (open the sprite file and add the box's x, y), not on the mockup: a regenerated object has its own shape, and a polygon traced on the mockup cuts it in the wrong place (real run 05/12: a hard-edged sliver of cloth and a cream gap). Where the polygon crosses `over`, its edge must run along the sprite's own outline or a fold line of the drawing, never straight across a flat surface; leave the rest of the polygon generously outside the sprite (transparent pixels cost nothing). Use the mockup only to decide WHICH part is in front.
- The script draws the whole sprite at its `z`, then draws the polygon part again just above `over`. In the game this is the same as a duplicate of the sprite above `over` with a sprite mask of that polygon: the delivery carries that mask as `UI/<screen>/masks/<component>__front_<over>.png` (the sprite's own size, white inside the polygon), and the delivered manifest lists it under the element's `front_masks` with a one-line note on how to use it.
- No image is spent: it is a plan change, handed in with `plan_then`. `PLACEMENT_FRONT_INVALID` when `over` is not on the screen, or the polygon has fewer than 3 points or does not touch the placement box.

<a id="lop-de-nhau"></a>
### Layers that cover each other: every layer is a whole thing (M9)

The user's rule: when one UI element lies on another, each of them is rebuilt as a complete object.

- The LOWER layer (a popup under its title plaque, a card under a badge, a frame under a ribbon) is continuous under the upper one: its outer outline is complete, and the area behind the upper layer is filled with the lower layer's OWN material. It is never transparent there, and it never has a notch or dent in the shape of the upper layer. Example of the real run: the popup is a complete blue rounded rectangle; the area behind the title plaque is solid blue; only the cream inner surface dips there. An image with the plaque's shape cut out of the popup is wrong.
- The UPPER layer is a component of its own, placed on top. What shows around it on the mockup belongs to the lower layer unless the mockup clearly shows otherwise (the script measures the colour on the mockup and tells you in the request and on the plan page); do not invent a border for the upper layer.
- In the plan: give the lower layer the box of its WHOLE shape (it does not stop at the edge of the upper layer), write `z` on the placement of the component that lies on top whenever two boxes overlap partly, and add `shape_note` to the lower component: one English sentence that describes its whole shape. The script puts it into the image request together with "draw it whole, as if nothing covered it".
- Whether the whole shape can be a 9-slice is measured by the script on the generated image (a shape with a tab in the middle of one side may stretch on one axis only, or not at all): plan what the screens need and follow the `fix` you get; do not assume.
- The user sees every pair of layers on the plan review page ("Các lớp đè nhau") before any image is generated.

Codes: `LAYER_ORDER_MISSING` (two components overlap partly and the upper one has no `z`: look at the mockup, write `z`), `LAYER_NOT_WHOLE` (the box of a component stops exactly where another begins while its shape goes on: give the whole box, `suggest.box_at_least` reaches under the covering component), and after generation `OCCLUDER_BAKED_IN` (the generated lower layer has the upper layer's shape cut out of it: it is generated again; this is a hard block, never shown to the user as acceptable).

### The same drawing at two sizes (S3 and N8 together)

Two controls that use the same drawing at two different sizes on purpose (the knob of a slider and the larger knob of a toggle) are two components with ONE master: the component with the largest placement owns the master (`generate`), the smaller one has `master: {"kind": "derived", "of": "<id of the larger>"}` and is not listed in any sheet. One image, one sprite, each component keeps one size. Do not merge the two sizes into the placements of one component (`COMPONENT_SIZE_MISMATCH`, `INSTANCE_SIZE_MISMATCH`) and do not derive the larger from the smaller (`DERIVED_LARGER_THAN_SOURCE`: a fixed sprite is never scaled up).

<a id="vung-giu-cho"></a>
### Placeholders: drawn on the mockup, not exported (S5)

A mockup often shows where an ad will sit: a flat plate with a caption such as "MREC AD", "BANNER" or an ad size. The game does not ship that plate, so it is not a sprite. Declare it in the top-level `placeholders` of the draft (next to `texts`), one entry per slot: `"placeholders": [{"layout": "pause__v1", "box": [90, 40, 900, 750], "kind": "ad", "note": "MREC 300 x 250 dp"}]`.

- `box` is the whole slot on the target; `kind` comes from a closed list (`fields` of the action; today only `"ad"`); `note` is free text for the user.
- Plan NO component for the plate and NO `texts` entry for its caption. Nothing is generated, cut or delivered for it; the re-assembled screen leaves the place empty and is not compared with the demo there.
- A placeholder is not a way to skip real UI. It may not cover or contain a component or a planned text (`PLACEHOLDER_OVERLAPS_COMPONENT`); a panel that holds the slot is fine. The user sees every placeholder on the plan page, marked as not exported, and approves the plan with it.
- `placeholder_hints` of the action (when present) lists places where the script read an ad caption on a target, with a proposed box. It is a hint: look at the image and decide. Anything that is not an ad slot stays a normal component.

### Construction

`construction: "shape"` for bodies that could be rebuilt from shapes (`button`, `panel`, `frame`, `bar`, `tab`, `background_ui`, `backdrop`); `"smart_object_by_role"` for `icon`, `item`, `art`, `lettering`, `background_scene`. It matters for PSD later; the gate checks it now.

### Sheets and the image count (Q3, SX-026)

Every generated component belongs to one sheet. `sheets: {"<name>": {"components": [...], "image_gen": k}}` means k images; the components are split over them in order. `image_gen_total` is the sum, and it is the number the user approves. Going over it later needs the user's answer.

- One family per sheet where possible (buttons together, icons together): shared lighting and scale keep the style consistent (SX-025).
- The image tool does not let you choose a size, and the script only shrinks, never enlarges. Every element must come out at least as large as its largest placement. Put few large elements in one image (one or two panels), more small ones (several buttons or bars, a handful of icons). When in doubt use fewer elements per image.
- Do not plan images "just in case"; do not plan a second image for something that can be reused (SX-014).

### Example

A valid draft for one screen with layout `shop__v1` of 400×600 (a popup panel, a close icon, a coin icon, a progress bar as track, fill and thumb, a green button with the label BUY, and a title as text). Every visible part of the screen is in it: something left out is refused (`PLAN_COVERAGE_LOW`). Layout names come from `targets[].layout` of the action. Do not write `schema`, `run_id`, `targets`, `max_placement` or `reuse`: the script owns them.

```json
{
  "components": {
    "panel_popup": {
      "role": "panel", "layer": "screen", "family": "panels", "parts": ["frame", "surface"],
      "master": {"kind": "generate", "sheet": "s1"},
      "stretchable": {"axes": "xy", "reason": "the popup grows with its content"},
      "nine_slice": {"status": "proposed"},
      "construction": "shape", "states": ["normal"], "text": "none",
      "placements": [{"layout": "shop__v1", "box": [20, 100, 360, 440]}],
      "export_size": [160, 160]
    },
    "icon_close": {
      "role": "icon", "layer": "screen", "family": "icons", "parts": ["icon"],
      "master": {"kind": "generate", "sheet": "s1"},
      "stretchable": {"axes": "", "reason": ""},
      "construction": "smart_object_by_role", "states": ["normal"], "text": "none",
      "placements": [{"layout": "shop__v1", "box": [330, 110, 40, 40]}],
      "export_size": [40, 40]
    },
    "icon_coin": {
      "role": "icon", "layer": "screen", "family": "icons", "parts": ["icon"],
      "master": {"kind": "generate", "sheet": "s2"},
      "stretchable": {"axes": "", "reason": ""},
      "construction": "smart_object_by_role", "states": ["normal"], "text": "none",
      "placements": [{"layout": "shop__v1", "box": [40, 130, 48, 48]}],
      "export_size": [48, 48]
    },
    "bar_track": {
      "role": "bar", "layer": "screen", "family": "bars", "parts": ["track"],
      "master": {"kind": "generate", "sheet": "s2"},
      "stretchable": {"axes": "x", "reason": "the bar follows the width of its row"},
      "nine_slice": {"status": "proposed"},
      "construction": "shape", "states": ["normal"], "text": "none",
      "placements": [{"layout": "shop__v1", "box": [110, 140, 200, 28]}],
      "export_size": [64, 28]
    },
    "bar_fill": {
      "role": "bar", "layer": "screen", "family": "bars", "parts": ["fill"],
      "master": {"kind": "generate", "sheet": "s2"},
      "stretchable": {"axes": "x", "reason": "the fill grows with the value"},
      "nine_slice": {"status": "proposed"},
      "construction": "shape", "states": ["normal"], "text": "none",
      "placements": [{"layout": "shop__v1", "box": [110, 140, 120, 28]}],
      "export_size": [64, 28]
    },
    "bar_thumb": {
      "role": "bar", "layer": "screen", "family": "bars", "parts": ["thumb"],
      "master": {"kind": "generate", "sheet": "s2"},
      "stretchable": {"axes": "", "reason": ""},
      "construction": "shape", "states": ["normal"], "text": "none",
      "placements": [{"layout": "shop__v1", "box": [214, 134, 40, 40]}],
      "export_size": [40, 40]
    },
    "btn_green": {
      "role": "button", "layer": "screen", "family": "buttons", "parts": ["frame", "surface"],
      "master": {"kind": "generate", "sheet": "s1"},
      "stretchable": {"axes": "x", "reason": "the same button is used at several widths"},
      "nine_slice": {"status": "proposed"},
      "construction": "shape", "states": ["normal"], "text": "live",
      "placements": [{"layout": "shop__v1", "box": [60, 440, 280, 72], "label": "BUY", "label_style": {"color": "#FFFFFF"}}],
      "export_size": [140, 72]
    }
  },
  "texts": [{"layout": "shop__v1", "box": [120, 60, 160, 30], "text": "SHOP"}],
  "sheets": {"s1": {"components": ["panel_popup", "btn_green", "icon_close"], "image_gen": 1},
             "s2": {"components": ["icon_coin", "bar_track", "bar_fill", "bar_thumb"], "image_gen": 1}},
  "image_gen_total": 2
}
```

Hand in with the `then` command of the action (`gui.py export plan --from drafts/plan.json --kit "<kit>"`). A refused plan comes back with `problems`: one entry per defect with its `code`, `message` and component. Fix each entry in the same draft and hand in again.

<a id="sinh-anh"></a>
## 2. Generating an image (`generate`, stage `masters`)

The script wrote a request and gives you its content in the action: `prompt`, `references`, `key_color`, `expect`. You call `image_gen` once and hand in the file it produced.

1. **Prompt.** Start from `prompt` as written. It already says: a production sprite sheet, the exact elements in reading order (left to right, then top to bottom), the flat key colour up to the border, the gap between elements, the minimum size of each, no text, and the corrections from the last failed attempt. You may reword for clarity and add what you see in the target (material, outline, lighting, corner shape). You may not change the list or order of elements, the key colour, or ask for a transparent background.
2. **References.** Attach the images in `references`. Those with `role: "visual"` are the approved screens (the style to match); those with `role: "function"` are crops that show what each element is. Say so in the prompt: match the style of the screen, do not copy the screen behind the crops. The image tool accepts a limited number of reference images (five at the time of writing). When the action lists more, keep every `visual` screen, then the crops of the elements that are hardest to recognise; the others are still visible in the screen.
3. **No baked text.** Bodies are drawn empty. Never ask for a label on a button, a number on a counter or a title on a panel. Only a `lettering` element carries words, and exactly the words the prompt gives.
4. **No extra variants.** No pressed or disabled copies, no alternative colours, no decoration around the elements, no shadow or glow on the background.
5. **Look before handing in.** Open the result. If it is plainly unusable (elements touching or overlapping, an element missing, text on a body, a gradient or texture as background), you still hand it in when it is the only image you made: every generated image counts against the approved budget, and the script records why it failed. Do not generate a second image for the same request on your own.
6. **Hand in the original file.** Use the path the tool returned (for example under the generated-images folder of Codex). Do not crop, resize, recolour, remove the background or convert it. Do not hand in a reference image or an image used for another request.
7. **Order.** If the elements came out in another reading order than `expect.names`, pass `--names a,b,c` with the order on the image. The names must be exactly the elements of the request.

After `export add-image`, call `export next`. A failed attempt is retried by the script's own rule (first the same way, then another way, for example one element alone); the next `generate` action carries the correction in its prompt and `attempts_left` per component. When the budget of attempts is used, the script stops that component and reports it; screens that need it are not delivered (K8, Đ6).

If `export next` returns `ask_question` about the image budget, ask the user exactly that question. Never generate past the approved count.

<a id="sua-plan-khi-sprite-sach"></a>
### When the sprite is clean and the plan is wrong (`fix` at stage `plan` during production)

Some blocks cannot be repaired by a new image: the generated element is clean, complete and large enough, but the plan describes it wrongly. The script recognises these, keeps the image, spends no attempt and no image of the budget, and returns `fix` with `write` (the plan draft), `problems` and `then` (`export plan --from ...`). Each entry of `problems` names one component:

- `PLAN_BOX_ASPECT`: the box has other proportions than the sprite. With `because: "nineslice_declined"` the component was planned as a 9-slice and the user answered "Không dùng 9-slice": it is now built as one fixed sprite from the same image, and only then do the proportions of its box count; read `user_notes` first, the user may have said why. `suggest.fit` is the box with the sprite's proportions inside the old box (use it when the whole object is visible on the demo, the box was just measured loosely). Each proposed box says how it was anchored (`anchor`: the centre, or the side of the old box that is kept), chosen by measuring on the demo which position matches best (`anchor_scores`), and `off_px`, how far each side moved: a sprite with other proportions cannot keep both opposite sides of the old box, so check the proposal against the demo and move it if the other side matters more. `suggest.cover` is the size of the whole object when your box was only its visible part (another component covers the rest): use that size, place the box so the visible part matches the demo, and set `z` as described in "Objects that cover each other". Copy `export_size` from the option you take. Look at the demo to choose; do not pick by habit.
- `PLAN_STRETCH_NOT_COMPACT`: the shape cannot be made compact along a stretch axis you planned (a notch, an ear, two plain zones). `suggest.axes` is the stretch to use instead: `""` means a fixed sprite (remove `nine_slice`, `export_size` from the largest placement, and take the box in `suggest.fit` when one is given); a single axis means that axis still stretches. When `suggest.axes` is null the placements really need the stretch: split the component by size or by part.

Change only the components named, keep every other entry and every component id as it is (a renamed component is a new one and would need a new image; when two components must merge, keep one of the two ids). Hand the draft in with `then`. When the correction only changes boxes, sizes, stretch or 9-slice, no component is added or removed, no colour family is declared and no image is needed, the approval the user signed stays in force and the step passes without a page (`auto_passed` in the next action: tell the user that one line). Otherwise the user approves the changed plan again. Then the script cuts the sprites again from the images it already has.

Only when you compare the sprite with the demo and the IMAGE drew the wrong thing (another shape, squashed, a pattern the demo does not have) use the `regen` command of the action: `export regen --component <id> --note "<what is wrong>"`. That is a normal failed attempt: it costs one attempt and one image.

A component K8 stopped (three failed attempts) is opened again only by the user, and only when its failures came from the skill and the skill was fixed since (user 06/12): `export regen --component <id> --note "<what was wrong in the skill>" --evidence "<the user's own words>"`. The failed attempts stay in the record, marked excused with those words, and K8 counts again from zero. Never pass words the user did not write.

<a id="ma-loi"></a>
## 3. Error codes: cause and repair

`codes` and `problems` arrive in a `fix` action or in the JSON of a hand-in command (exit code 2). Repair only through the place the action names. "Regenerate" below never means generating on your own: call `export next` and answer the `generate` action it returns.

### Plan (`fix` at stage `plan`: edit the draft, hand in again)

| Code | Cause | Repair |
|---|---|---|
| `PLAN_SCHEMA_INVALID`, `PLAN_FIELD_INVALID`, `ROLE_INVALID`, `COMPONENT_ID_INVALID`, `PARTS_MISSING` | a field is missing, misspelt or has a value outside its list; or the draft sets a field the script owns | use the values in `fields`; remove script-owned fields |
| `LAYOUT_WITHOUT_COMPONENTS`, `PLACEMENT_MISSING`, `PLACEMENT_BOX_INVALID` | a screen with nothing planned; a component without a placement; a box that is not `[x, y, w, h]`, names an unknown layout, or leaves the canvas without `clip` | measure the box on the target again; add `clip` for masked items |
| `MIXED_ROLES` | one sprite holds several roles (frame + icon, track + fill) | split into one component per role |
| `TEXT_BAKED_IN_SPRITE`, `LABEL_NOT_LIVE` | text planned inside a sprite; a `label` on a component whose `text` is not `live`; lettering without its label | make the text live or an entry of `texts`; give lettering its `label` |
| `SHARED_MASTER_SPLIT`, `REGION_CLAIMED_TWICE` | two components are the same thing (same function, or near-identical crops); two components claim one region | merge into one component with several placements |
| `VARIANT_NOT_DECLARED` | structural components (button, tab, frame, panel, bar) have one shape on the demo (as a whole, or the same ends when one is the other stretched by a 9-slice: `suggest.stretch`) and other colours, planned as separate drawings (user 08/12: a family) | keep the master of `suggest.base` (stretchable along `suggest.stretch` when it is set); write `suggest.variant` as `master: {"kind": "variant", "of": "<base>", "colors": [["#base", "#new"], ...]}` with the main colours measured on the demo and the base's `export_size` and `stretchable`, take it out of its sheet, hand the plan in again. During production the same code comes as a `fix` at stage `plan` before the PSD: no image is spent, the variant's sprite is the base recoloured ([variants](sprite.md#bien-the)) |
| `LAYER_NOT_BASE`, `BASE_WITHOUT_REUSE` | used on several screens but not `base`; `base` with a single use | set the layer correctly, or add `layer_reason` |
| `STATE_NOT_REQUESTED` | a state nobody asked for and no target shows; a state suffix in an id | remove it; keep only states in `requested_states` or visible in a target |
| `MASTER_INVALID`, `SHEET_INVALID`, `IMAGE_GEN_TOTAL_MISMATCH` | unknown master kind, reuse of a missing or changed file, a generated component without a sheet, a sheet naming a wrong component, a total that is not the sum | correct `master`, `sheets`, `image_gen_total` |
| `SHEET_OVER_CAPACITY` | a sheet asks for more elements than its images can hold at their placed size (the image tool does not choose the size); with `too_large`, one element is bigger than a whole image | raise `image_gen` of that sheet or split it, and update `image_gen_total`; for `too_large` re-measure the box or split the element by role (more images cannot help) |
| `BACKDROP_PARENT_INVALID` | a popup backdrop that is not derived from the approved parent screen | `master: {"kind": "derived", "parent_layout": "<parent layout>"}`, full-canvas box. If the parent screen is not among the targets, tell the user: it has to be sent in the form. A parent that is only a scene (gameplay behind the popup, no text on it) is planned as one full-canvas `background_scene` with `master: {"kind": "crop_clean", "layout": "<parent layout>"}` |
| `BUILT_IN_INVALID` | `built_in` on a placement that is not a panel, frame, tab or background_ui, or a region not inside the placement box | keep `built_in` on the container's placement, with boxes inside it |
| `MASK_INVALID`, `CLIP_MASK_UNDECLARED` | a `masks` entry without a known layout, a name (a-z, 0-9, _) or a box inside the canvas, or a name used twice; a `clip` inside the screen that names no mask of its layout, or a box that does not touch its mask | declare the visible area in `masks` and name it in `clip`; drop `clip` from an item the view does not cut |
| `ITEM_CUT_BY_MASK`, `INSTANCE_SIZE_MISMATCH` | an item planned at its cut size; instances of one component with different proportions | plan the full shape with `clip`; re-measure, or split into two components |
| `STRETCH_ROLE_INVALID`, `NINE_SLICE_WITHOUT_STRETCH`, `NINE_SLICE_STATUS_INVALID` | stretch on a role that never stretches; 9-slice without stretch; a status other than `proposed` | fix `stretchable` / `nine_slice` |
| `EXPORT_SIZE_NOT_MULTIPLE_OF_4`, `EXPORT_SIZE_OVERSIZED`, `EXPORT_SIZE_NOT_OPTIMAL`, `MAX_PLACEMENT_MISMATCH` | file size not a multiple of 4, larger or smaller than the rule in "Size" | recompute `export_size` from the largest placement (fixed axes) and the compact rule (stretch axes) |
| `PLAN_REJECTED_BY_USER` | the user asked for changes on the plan review page; `export plan` also refuses, at once, a draft identical to the plan the user refused | apply `user_notes` to the draft, nothing more |
| `PLAN_COVERAGE_LOW` | a visible part of a screen (an icon, a bar, a line of text, often inside a panel) is in no component and no `texts` entry; `largest_gap` shows where | add the missing component or text entry; a panel box does not cover what is drawn on it; an ad slot drawn on the mockup goes in `placeholders` |
| `PLACEHOLDER_INVALID` | an entry of `placeholders` without a known layout, with a box that is not `[x, y, w, h]` inside the canvas, or with a `kind` outside the list | correct the entry; only an ad slot is a placeholder, anything else is a component |
| `PLACEHOLDER_OVERLAPS_COMPONENT` | a placeholder covers or contains a component, a label, a `texts` entry or another placeholder (`overlaps` names them) | remove the components and texts that belong to the ad slot itself (they are not exported), or shrink the placeholder so it leaves real UI alone |

### Handing in an image (`export add-image`)

| Code | Cause | Repair |
|---|---|---|
| `REQUEST_NOT_OPEN`, `STAGE_NOT_CURRENT` | the request id is not the one the last `generate` action named | call `export next` |
| `IMAGE_INVALID` | the file is not a readable image | hand in the file the tool actually produced |
| `IMAGE_IS_REFERENCE`, `IMAGE_ALREADY_USED` | the file is a reference or was handed in before | hand in the newly generated image for this request |
| `NAMES_MISMATCH` | `--names` is not exactly the elements of the request | list the same names in the order seen on the image |
| `IMAGE_BUDGET_EXCEEDED` | the approved number of images is used | call `export next`; it asks the user |
| `BACKGROUND_NOT_FLAT` | the background is not one flat key colour | next attempt: insist on one flat colour up to the border, no gradient, texture or shadow |
| `SHEET_COUNT_MISMATCH` | the number of separate shapes differs from the request (missing, extra, touching, or one element in pieces) | next attempt: exactly the listed elements, clearly apart, each in one piece |
| `EMPTY_SHEET` | nothing but background found | next attempt: elements must contrast with the key colour |
| `KEY_CONFLICT` | the elements themselves are drawn in the key colour, so the background cannot be removed cleanly | next attempt: the script picks another key colour; use exactly the one in the new prompt |
| `SHEET_ORDER_UNCERTAIN` | the shapes on the image do not match the requested elements in reading order | look at the image and hand it in again with `--names` in the order seen on it |
| `REUSE_FILE_CHANGED` | a file the plan reuses is no longer the file whose `sha256` the plan names | call `export next`; if the component stops, tell the user which file changed |
| `VARIANT_BASE_STOPPED` | the base of a colour `variant` stopped, so there is no master to recolour | nothing to do: the variant stops with its base (no image is generated for it, user 09/12); `export next` reports the screen to the user |

### Sprite checks (`export sprites`; the component goes back to `generate`, except the plan cases below)

| Code | Cause | What to ask for in the next image |
|---|---|---|
| `OPAQUE_BACKGROUND`, `CUT_EDGE` | the element still carries a rectangle of background, or a side is cut straight | the whole shape with its own outline on every side, nothing but key colour around it |
| `COMPOSITE_SPRITE`, `FOREIGN_PART_IN_SPRITE`, `LETTERING_WITHOUT_LABEL` | several parts in one sprite (an icon on a plate, a fill inside its track); shapes read as letters on a sprite that has no label. Colours the approved screen shows for this very component (the components above it left out) are its own, never parts: a yellow end that dissolves into a purple bar is one sprite (user 07/12) | only this one part; nothing that looks like letters or digits |
| `BAKED_TEXT`, `TEXT_EXPORTED_AS_SPRITE` | text found on a sprite that must have none | no letters or numbers |
| `ALPHA_SPECKS` | detached dust, sparkles or faint glow | nothing detached from the element |
| `UPSCALED`, `UPSCALED_IN_PLACEMENT`, `OVERSIZED`, `UNTRIMMED_MARGIN` | the element came out too small for its placement, or with other proportions than its crop | larger, same proportions as the reference crop; fewer elements in the image |
| `ASPECT_MISMATCH` | the element's width:height differs from its placement | exactly the proportions the prompt gives |
| `PLAN_BOX_ASPECT` (`SPRITES_PLAN_FIX`) | `UPSCALED_IN_PLACEMENT` / `ASPECT_MISMATCH` on a clean sprite that is large enough: the box of the plan has other proportions (often the visible part of a covered object) | no new image: `fix` on the plan, see [the plan is wrong](sprite.md#sua-plan-khi-sprite-sach) |
| `PLAN_STRETCH_NOT_COMPACT` (`SPRITES_PLAN_FIX`) | `NOT_COMPACT_STRETCH` / `NINESLICE_NO_UNIFORM_BAND` on a clean sprite: the shape cannot be compact on a planned stretch axis | no new image: `fix` on the plan (drop the axis, or make it a fixed sprite) |
| `PLAN_FIX_NOT_CONVERGED` | the plan of a component was corrected several times and still does not fit its clean sprite; the component is stopped, no image was spent | report it to the user with the codes; they decide about the box or the stretch |
| `KEY_SPILL` | key colour is left on the visible edge of the sprite (a shadow or glow drawn onto the background) | no shadow or glow falling on the background colour |
| `NINESLICE_NO_UNIFORM_BAND`, `NOT_COMPACT_STRETCH` | no plain stretch band in the middle | a plain middle: no pattern, ornament or gradient along the stretch axis |
| `TRUNCATED_BY_MASK`, `PARTIAL_NAME` | the element was drawn cut by a screen edge or mask | the complete element |
| `NEAR_DUPLICATE_NO_MASTER`, `PER_SCREEN_COPY`, `DUPLICATE_RESOURCE` | two sprites are the same thing (`fix` with `write`) | same size: merge them into one component in the draft; two sizes on purpose: keep both, the smaller one `derived` of the larger ([two sizes](sprite.md#lop-de-nhau)); hand the plan in again |
| `OCCLUDER_BAKED_IN` | the element lies under another component and was drawn with that component's shape cut out of it (a notch, a transparent hole) | the WHOLE element as if nothing covered it: complete outline, the hidden area filled with its own material ([layers](sprite.md#lop-de-nhau)) |

### Re-assembled screens (`export assemble`)

| Code | Cause | Repair |
|---|---|---|
| `CUT_EDGE`, `SPRITE_EMPTY` | on the assembled screen the sprite shows a straight cut the demo does not have (a square, opaque side of a sprite lies on it), or shows (almost) nothing | hard block: the component goes back to `generate`. A straight stroke drawn inside a regenerated sprite (a pixel-art step, no square side on it) is not a cut: it is shown on the sprite review page (`CUT_EDGE_UNCONFIRMED`) |
| `REGION_CONTENT_MISSING`, `REGION_CONTENT_ADDED`, `REGION_MISALIGNED`, `REGION_BLOCKED` | a sprite that was NOT generated (cut from the demo, reused) differs clearly from the approved screen at its place | the component goes back to `generate`: match the crop, same proportions, nothing missing, nothing extra |
| `REGION_SHOWN_TO_USER` | a GENERATED sprite is clean but differs from the demo in its drawing or sits a little off (the same three codes, listed in `shown`) | nothing: not blocked, not generated again; the user sees it on the sprite review page, see [shown to the user](sprite.md#dua-ban-xem) |
| `REGION_SIZE_MISMATCH`, `SPRITE_MISSING` | the screen cannot be assembled as planned (`fix` with `write`) | correct the plan entries named in `problems` and hand the plan in again |
| `PLAN_BOX_MISALIGNED` | the sprite is right but its box in the plan is off by the same offset everywhere (`shift_px`); no image is spent on it | move the box in the draft by `shift_px` and hand the plan in again |
| `BACKDROP_PARENT_MISSING`, `BACKDROP_PARENT_MISMATCH`, `BACKDROP_DIM_MISMATCH`, `BACKDROP_BLURRED` | the popup's backdrop is not its parent screen dimmed the standard way | check `parent_layout` in the plan; if the target itself was made differently, report it to the user |
| `REGION_NEEDS_REVIEW` | a small measured difference | not yours: the user sees these components on the sprite review page |

<a id="dua-ban-xem"></a>
### Shown to the user: clean, generated, different from the demo (M8)

The user decided: a generated sprite that is cut cleanly and only differs from the demo in its drawing, or sits a little off, is good enough to be SHOWN. `export assemble` does not block it and asks for no new image; its answer lists such components per screen under `shown` with the reason in plain Vietnamese. On the sprite review page each of them is an item "ĐƯA BẠN XEM" with the demo crop next to the assembled crop. Tell the user how many there are; do not call them approved.

When the user refuses one, `export next` returns `fix` at stage `sprite_review` with code `SHOWN_COMPONENT_REFUSED_BY_USER`, the user's words in `user_notes` and the measured reasons in `shown`. Do what the note says, component by component: a note about place, size or layer order means editing that component's box (or `z`) in the draft named in `write` and handing it in with `plan_then` (no image is spent); a note that asks for a new drawing means the `then` command (`export redo --component <id> --note "<the user's words>"`, one attempt and one image). If the note does not say which, ask the user.

Structural errors are never shown this way: a square or dirty cut, an opaque background, a straight cut edge, an empty sprite, a lower layer with the upper layer's shape cut out of it are blocked and made again.

### Reviews, budget, delivery

| Code | Meaning | What you do |
|---|---|---|
| `SHOWN_COMPONENT_REFUSED_BY_USER` | the user refused a component that was shown as "clean but different from the demo" | follow the note: plan edit (`plan_then`) or `export redo`, see [shown to the user](sprite.md#dua-ban-xem) |
| `SPRITES_REJECTED_BY_USER`, `REJECTED_BY_USER` | the user refused sprites or a whole screen on the review page | from `user_notes` decide which components the user means (a note on a screen or on the table names components too), then per note: a change of place, size, stretch (`stretchable.axes`), layer (`z`) or front part (`front`) is a plan edit in `write`, handed in with `plan_then` (no image); only a note that asks for a new drawing is `export redo --component <id> --note "<the user's words>"`. A note that says not to regenerate is never a `redo`. Ask when it is unclear |
| `NINESLICE_NOT_APPROVED` | a 9-slice the user has not approved, or refused (asked on the sprite page; assemble may draw a proposed one for that page, package never ships one) | follow `export next`: it reopens the review or rebuilds the sprite as fixed |
| `user_notes` on any action | the user typed a note when refusing on a review page (9-slice, sprites); it stays on every action while it applies | do what the note says before the action's own proposal; a note that changes the plan is applied in the draft (`plan_write`) and handed in with `plan_then` |
| `RETRY_BUDGET_USED` | a component failed every allowed attempt | report each component with its codes; call `then` to continue with the other screens |
| `IMAGE_BUDGET_DENIED` | the user chose not to allow more images | report; the waiting components are stopped |
| `IMAGE_BUDGET_EXCEEDED` | every approved image (plan plus the spare images approved on the plan page, plus images the user allowed by a question or by a delegation still in force) is used; an image counts as soon as its request is handed to you | call `export next`: it asks the user ONE question for all the images still missing, unless the user's delegation covers them |
| `DELEGATION_*` | the delegation page (`ask open delegate`) refused the terms, or `ask revoke-delegation` found nothing active | report it; the user chooses again on the page; never write a delegation anywhere yourself |
| `TASK_BUSY` | the same long command (`export sprites`, `export package`) is already running in another process | wait for it to finish, then call `export next`; never start a second copy |
| `TOKEN_REQUIRED` (on the page) | the user opened the plain page address, or a link already used | run the `open` command again: the waiting page is reused and the user gets a fresh link |
| `NOTHING_DELIVERABLE` | every screen needs a stopped component | report per screen and ask the user: other images or scope, or `$reset2` |
| `FORMAT_NOT_IMPLEMENTED` | the form asked for PSD or ZIP | tell the user this trial delivers sprite formats only; they run `$export2` again and choose one of them |
| (no code) earlier delivery | an earlier run's delivery is in `export/delivery`; `export package` moves it to `export/archive/<run_id>/` before writing the new one, nothing is asked or deleted | tell the user where the old delivery went |
| `STATE_NOT_REQUESTED` (stage `sprites`) | images named like a state nobody asked for are in the kit; the script removes the ones it made itself | report the listed files to the user; never delete them yourself |
| `SKILL_INTEGRITY_FAILED` | a file of the skill differs from its integrity list | report to the user and stop; nothing is packaged or finished |
| `PACKAGE_BLOCKED`, `DELIVERY_NOT_VERIFIED`, `SPRITE_QA_FAILED`, `QA_STALE`, `UNLISTED_DELIVERY_FILE` | the delivery does not pass its checks (often a file changed after it was checked) | call `export next`; never copy files into the delivery folder by hand |
| `BRIEF_*`, `BRIEF_NOT_SIGNED`, `SOURCE_CHANGED`, `APPROVAL_NOT_SIGNED` | the form answers are missing, old, from an earlier run, or changed after the form signed them | reopen the form (`open` in the action) for the user; never edit the brief |
| `REVIEW_NOT_SIGNED`, `APPROVAL_FACTS_MISSING`, `REVIEW_SKIPPED_WITH_SUBJECTS` | a review stage is marked done without the user's signed answer for the files as they are | call `export next`: the review page is opened again |
| `LEDGER_INVALID`, `KIT_DOWNGRADED`, `INTERNAL_ERROR` | the approval book or the kit is damaged, or the script crashed | report to the user and stop |

A code that is not in these tables: report it with its `message` as it is. Do not guess a repair that touches files the action did not name.
