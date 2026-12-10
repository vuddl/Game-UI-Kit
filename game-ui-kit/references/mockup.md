# Mockup layout format

For playable prototypes, screenshots are function references and do not force `keep`. Improve layout during mockup unless the user requested prior wireframe review. Approved wireframes lock the relationships/regions or exact geometry actually approved; placeholders do not automatically dictate final artwork. Approved demos remain the composition target for production. Generate demos/revisions from fixed approved images per [stable references](reuse.md), preserving identity and detail. Keep approved popup backdrops intact and generate only the foreground popup. Requested production layouts remain assemblies of real sprites in the external kit, not changes to the source project.

One file per screen at `ui_art/<kit>/mockups/<screen>.json`, or `<screen>__v1.json`, `<screen>__v2.json` for variants. Items draw in list order, so later items sit on top.

```json
{
  "size": [1080, 1920],
  "background": "#1E2A44",
  "reference": "style/references/shop.png",
  "items": [
    {"element": "panels/shop_panel", "x": 540, "y": 960, "w": 980, "h": 1400, "anchor": "center"},
    {"text": "Shop", "x": 540, "y": 330, "w": 700, "h": 90, "anchor": "center", "text_size": 64},
    {"element": "buttons/btn_yellow", "x": 540, "y": 1500, "w": 420, "h": 130, "anchor": "center", "text": "Buy", "text_size": 48},
    {"element": "icons/ruby", "x": 200, "y": 700, "w": 140}
  ]
}
```

## Layout keys

| Key | Meaning |
|---|---|
| `size` | Required. Screen `[width, height]` in pixels. Use the reference's size when there is one, so positions can be measured directly. |
| `items` | Required. The list of items. |
| `title` | Screen name shown in the flow and demo. |
| `background` | Hex color, an element name, or an image path relative to the kit. Image backgrounds use uniform cover and crop overflow, preserving their proportions. |
| `background_profile` | Kit-relative JSON path, such as `briefs/backgrounds/home.json`. See [background multisize](backgrounds.md). Declares the actual master image, target sizes, protected subjects and top-left crop alignment. |
| `reference` | Image path relative to the kit. Also writes `<screen>_vs_reference.png`. |
| `font` | Actual selected font file, relative to the kit or absolute. Bind it explicitly after visual matching. The first-font/system fallback is a technical fallback, not a style choice; see [typography](fonts.md). |

## Item keys

| Key | Meaning |
|---|---|
| `element` | Element name from the manifest. An item needs `element`, `text`, or both. |
| `text` | Ordinary sample copy, centered by visible glyph bounds in the item's content box and shrunk to fit width and height. Use a separate text item for a surface whose usable face differs from its full image box. Decorated lettering may instead be an imported PNG `element`. |
| `x`, `y` | Required. Position of the `anchor` point on screen. |
| `w`, `h` | Size. Both set a box. One keeps the sprite's proportions. Neither uses its native size. |
| `anchor` | `top_left` by default, or `top`, `top_right`, `left`, `center`, `right`, `bottom_left`, `bottom`, `bottom_right`. |
| `mode` | `auto` by default: 9-slice if borders are ready, otherwise fit inside the box without distortion. Also `nine`, `fit`, `stretch`. Use `nine` only on the component's permitted resize axes; do not use `stretch` to distort artwork. |
| `border_scale` | 9-slice corner size. By default corners shrink with the sprite and never grow, so set this only to override that, such as 2 when the screen resolution is far above the sprite's. |
| `fill` | From 0 to 1, for progress bars. `w` is the full width, the bar shortens from the right, and its round ends are kept. |
| `opacity` | From 0 to 1, for overlays and dimmed backdrops. |
| `text_color`, `text_size`, `text_stroke` | Text color, pixel size and optional outline width. Stroke is not shadow and must not be enabled unless it matches the reference. The basic renderer has no arbitrary text-FX schema; use faithful artwork/native target effects where required. |
| `goto` | Screen this item opens in the flow and demo, or `back`. Use the screen name without `__v1`. |
| `label` | Name for this item in wireframes and the flow, when it has no text. |
| `group` | PSD folder. Neighboring items with the same group share a folder, so keep them adjacent in the list. |
| `wf` | Wireframe kind, listed below. Only the wireframe uses it; an item with only `wf` draws nothing in the mockup. |
| `icon` | Wireframe icon name, listed below. |
| `sub` | Wireframe second line under the text, smaller. |
| `badge` | Wireframe red dot: `true`, a short text such as `"3"` or `"HOT"`, or `"+"` for the add button on a `pill`. |
| `selected` | Wireframe: `true` marks the current `tab`. |
| `align` | Wireframe text alignment: `left`, `center` or `right`. Text kinds default to `left` with a left anchor. |

## Wireframe items

Without `wf`, the kind is guessed from the element name, such as `buttons/` as `button` and `icons/` as `icon_button`, so set it whenever the guess would be wrong.

| `wf` | Draws | Typical use |
|---|---|---|
| `panel` | Translucent rounded surface | Section backgrounds, popup bodies |
| `card` | Raised card with icon and text; wide cards put the icon on the left | Offers, items, building info |
| `button` | Secondary button | Normal actions |
| `button_primary` | Large bright button | The screen's one main action |
| `icon_button` | Square button with icon and a short caption | Side features: daily, spin, mail |
| `pill` | Rounded value with icon, `badge: "+"` adds a plus | Currencies, energy |
| `progress` | Track with a fill from `fill`, text on top | Progress, EXP, HP |
| `title`, `text`, `label` | Large bold title, body text, small uppercase caption | Headings, descriptions, section captions |
| `image` | Striped placeholder with an icon | Art, characters, previews |
| `avatar` | Round portrait frame | Player profile |
| `tab` | Icon over a caption; `selected` highlights it | Bottom or side navigation |
| `bar` | Full-width strip | Top and bottom bars behind tabs |
| `badge`, `slot`, `divider` | Red count, empty dashed slot, thin line | Notices, empty inventory slots, separators |

Icons, from Lucide: settings, coins, gem, zap, heart, star, store, shopping-cart, house, play, pause, trophy, medal, crown, gift, package, backpack, user, circle-user, users, lock, x, arrow-left, chevron-left, chevron-right, plus, mail, bell, calendar, clock, timer, hourglass, map, flag, sword, swords, shield, hammer, wrench, key, scroll, book-open, list-checks, ticket, rotate-ccw, refresh-cw, tv, ban, volume-2, music, globe, info, circle-help, check, thumbs-up, message-circle, share-2, sparkles, flame, target, award, castle, car, puzzle, gamepad-2, rocket, image, search, menu, sliders-horizontal, and more in `assets/wire_icons.json`. Short aliases also work: coin, energy, close, back, shop, profile, inventory, mission, ranking, daily, spin, sound, language, ads, no_ads, chest, battle, reward.

## Mockup copy

Use these rules for demo concepts, revisions and assembled mockups. Keep the layout and required features from the wireframe. Choose the final copy separately.

Apply [reference-based typography](fonts.md) to representation, font choice, effects and optical placement. When a title has a decorative top bulge or outer shadow, define the lower main face as a separate label box instead of centering in the complete sprite. Keep the exact English label for lettering artwork in notes/`label`, without a duplicate drawn `text` item.

- Prefer illustrations, icons and numbers when they communicate the feature. Show currency with its icon and balance, and progress with a bar and a value. Drop duplicate captions, explanatory sentences and descriptions the player can infer from the UI.
- Keep short English labels on primary action buttons such as `Play` and `Building`, even when the button has an icon.
- Keep short English names where needed for navigation such as `Shop`, `Home` and `Ranking`, offers such as `Starter Pack`, and features such as `Daily`, `Spin` and `Missions`. Their grouping and position follow the screen's tasks and hierarchy; no fixed IAP-left/features-right layout is implied.
- Keep other text when the player needs it to identify an item or understand an action. Before sharing a concept or mockup, check that each required feature is still recognizable and each required label is readable.

## Scene composition and asset fit

Apply to concepts, asset selection and assembled mockups, including `keep` layouts. Use the supplied mockup designated as the demo/layout target or the approved screen concept as the composition standard; a style-only reference does not override the chosen layout.

Apply [Unity proportions and 9-slice](reuse.md#unity-proportions-and-9-slice) when sizing components: default transform scale 1, uniform enlargement/reduction if needed, then slice-safe extension only on permitted axes. Preserve corners/borders relative to the chosen uniform scale; keep labels/icons/ornaments out of stretch regions. Validate smallest/largest placements and report insufficient source resolution rather than claiming upscaled detail.

- **Compare the actual scene.** Check character pose, viewing angle, expression, scale, position, crop and occlusion order, plus background framing, props and their spatial relationships. Reuse one or two shared backgrounds/characters when they fit; do not treat that count as a cap or accept a match based only on theme or character identity. Create a screen-specific variant or regenerate the relevant art when reuse would compromise the demo, preserving identity and art direction and respecting the authorized generation scope/count.
- **Resolve body cuts intentionally.** A bust or half-body character needs an intentional portrait frame, viewport-edge crop or foreground occluder such as the demo's counter/panel. The occluder must actually cover the cut in the final composite. If the layout exposes more of the body, use or generate artwork with enough anatomy for that area. A torso ending in open scenery with an unexplained gap below it is a fault. A full body is not required when the reference calls for a framed or occluded portrait.
- **Preserve the target layout when repairing.** Prefer a suitable asset, body extension or correct layer order to forcing an incompatible sprite into place. Do not add arbitrary UI/props or move/enlarge the main panel solely to hide a cut when that departs from the demo. Make layout corrections only when they preserve the intended design or the user authorized rearranging; report material changes.
- **Judge scene and UI roles.** Props belonging to the scenery need plausible support, perspective, scale, lighting and contact/shadow relationships for the art style. A mixer intended to stand on a counter should not appear suspended above it. UI illustrations, framed portraits and intentionally floating magical objects can follow their own visual treatment when that role is clear from the demo; do not impose physical grounding on every icon.
- **Show the best intended state.** Choose the background and character variants that work together on this screen. Avoid unexplained empty gaps, awkward tangencies, accidental intersections, hidden focal details and attractive individual assets that form an incoherent whole. Preserve intentional negative space and reference occlusion rather than filling every gap.

Before delivery, view the full assembled screen beside its target at the same displayed size, then inspect joins and crop edges at full resolution. Check: does any body cut remain exposed, do scene props have the intended support, does each overlap make sense, and does the whole composition match the demo? Repeat on the required size/variant previews after repairs. Script PASS and asset-level QA do not answer these questions. Fix faults within the authorized scope and existing retry limits; otherwise report what remains unresolved rather than calling the screen finished. Record composition findings with the existing screen/background review notes, including why a new variant was needed when applicable.

## Layout guide for rearranging

Use this to judge your own work, and adapt it to the game's genre and the user's references.

- Give each screen one obvious main action, and make it the largest and strongest in color.
- Keep related items together. Align to a shared grid with a few consistent gaps, and use the same size for items of the same rank.
- On phones, put frequent actions within thumb reach at the lower corners. Put status at the top and infrequent menus away from the thumbs. Avoid covering the center of a gameplay view.
- Keep tappable items at least about 7 percent of the screen's short side, and clear of edges and notches.
- Leave breathing room rather than filling every space, and move secondary actions into a menu when a screen is crowded.
- Keep text short and readable. For a supplied design, preserve its original readability treatment: do not replace its shadow with a generic outline. For a new design, choose a treatment consistent with the approved art direction.
- Take colors from the kit's palette. Group by tone, and keep the same surface treatment across all controls of one rank, so the screen reads as one set. Reserve the strongest accent for the main action.
- Follow the visual weight of the tone you chose. Light, translucent controls and heavy dark panels are different decisions, and mixing them looks wrong even if every color is on the palette.

The `mockup` command warns about small tap targets, items too near the edge or off screen, and edges that almost align. It cannot judge beauty, so always view the result.

## Function list before drawing

Before drawing a screen, read what it does in the project: its code (scripts, scenes, UI prefabs) and its current screenshots. Do not judge a control from its look in the old screen. Without a project, use the wireframe, brief and references as sources. Write one entry per element and save it:

```json
{"sources": ["Assets/Scripts/UI/MapSelection.cs", "captures/map_selection.png"],
 "elements": [
   {"id": "mode", "label": "Game mode", "function": "chọn một chế độ chơi cho trận: Team, Solo, Gun Game, Snipers", "control": "select-one"},
   {"id": "reward_progress", "label": "Mode reward", "function": "tiến độ nhận thưởng của chế độ", "control": "progress"},
   {"id": "currency_gold", "label": "Gold", "function": "số vàng, nút + mở Store", "control": "currency"}]}
```

```text
py -3 <skill>/scripts/demo_check.py functions <kit> --screen <screen> --file <functions.json>
```

`control` is one of button, select-one, select-many, tab, toggle, slider, input, list, nav, display, progress, currency, counter, timer, badge or image. Draw each element as its control: a choice of game mode is a list of choices with one selected, not a row of big tabs; a tab changes the content below it. Every element is required unless it has `"required": false`. Keep every element of the source screen, such as both currencies. Do not use a top-level `states` key in this file.

Before drawing, also look at the approved screens: which plates, materials and open areas they use, and where they leave content on the background with no frame. Plan this screen's surfaces from them, so one plate is not repeated on every panel and row.

## Roles of the controls

Name what each control really does from the code, not from how the Unity screen draws it. That screen is an unfinished build: take its functions and data, never its layout or styling. Open the handler of every pressable element and decide its `control`:
- `tab`: switches the content of a region on this screen. `changes` names that region's element.
- `select-one` / `select-many`: picks a value that something else uses, such as the mode Play starts. `used_by` names that element, or `"immediate"` when the pick applies at once.
- `toggle`: turns a setting on or off. `button` / `nav`: does an action or opens another screen.
- Everything that only shows something is `display`, `progress`, `currency`, `counter`, `timer`, `badge` or `image`.

Every interactive element also records `evidence` (the file and handler that show it), `current_ui` (how Unity draws it now) and `misleading`: whether that drawing suggests another role. When it does, `fix` says how the new demo shows it. Two faction badges that switch the roster are tabs drawn as information; a game-mode column that sets the mode for Play is a choice drawn as tabs.

```json
{"id": "modes", "function": "chọn chế độ trước khi vào trận", "control": "select-one", "used_by": "play",
 "evidence": "MapChoosePlane.cs SelectMode; StartGame đọc mode đã chọn",
 "current_ui": "cột nút giống tab", "misleading": true, "fix": "danh sách chọn có dấu tick, gắn nút PLAY"}
```

The list ends with `ux_review`: two to four short lines on what the screen does, where the old UI misleads and what the new demo changes. Say them to the user before showing the options, in Vietnamese, without more detail. Rearrange the screen where the logic calls for it.

On the draft, every interactive element declares `drawn_as`, and the check holds it to the role:

| Role | Drawn as |
|---|---|
| tab | `tab`, with a selected state, touching the region it changes |
| select-one | `radio`, `segmented`, `list-select`, `card-select` or `dropdown`, with a clear selected mark; the element in `used_by` is on the screen |
| select-many | `checkbox`, `chips` or `card-select` |
| toggle | `toggle`, `switch` or `checkbox` |
| button / nav | `button`, `icon-button` (nav also `back`) |
| display and the like | nothing, or `label`, `info`, `image`, `progress`, `counter`, `badge`; never anything that looks pressable |

Look at the result under `roles` in `visual`. A function list saved before this rule fails the check until it is written again with roles.

**Read the whole flow, not one screen.** Every function list names its `flow` (for example `operator` for Operator, Owned, Gloves, Boots and Character Preview) and `flow_logic`: the steps of the whole flow read from the code, one per line (entering and leaving, switching tabs, choosing, equipping, buying, upgrading, previewing). The screens of a flow share one role table, `briefs/mockup/flows/<flow>.json`: an element keeps one role on every screen of it. Saving a different role is refused. When reading the code again shows the shared role was wrong, save it with `"flow_roles_changed": "<why>"`. The result's `redo` then lists the approved screens of that flow drawn against the new roles, or never checked against them. Tell the user once which screens need redoing and why, and redo them; do not wait for them to find each one.

**Display cases.** `cases` lists every way the screen shows its content in the logic (locked, owned, equipped, upgrade, MAX, not enough money…), each with the elements it `shows` and `hides`; a screen with a single look has one case, `default`. Each draft names its `case`, and the check holds it to that list.

**Start from the closest approved screen.** Before drawing, find the approved screen built like this one (a list beside a preview, a stat plate, an action button) and record it as `layout_from`; with none, set it to null and say why in `layout_reason`. Its layout, name size, plates, scroll style and masks are the default: mark each part taken from it with `layout_like` (the component id there), and the check holds it to that size. A part stretched only one way says `stretch: "x"` or `"y"`; a size the user asked to change says so in `layout_change`.

**Choose the layout on one case first.** A screen with several cases records `representative_case`. Draw the options on that case only; once the user picks one (`demo_check.py base`), draw each other case once, on that layout. The check refuses drafts of other cases before then.

**Long lists.** Each `list`, `select-one` and `select-many` records `count`: how many items the game data really has. On the draft it declares `visible`, how many are seen. When the game has more, the draft shows that it scrolls (`scroll_hint`: `cut` for a last item cut off at the edge, `scrollbar`, `arrows`, `fade` or `page-dots`).

## Self-check before showing a demo

The user sees only drafts that passed. Check every draft before showing it: each new option, revision and redo. For each one, write the boxes of what it shows, measured on the draft at full size:

```json
{"elements": [{"id": "mode", "box": [44, 160, 420, 700]},
              {"id": "reward_progress", "box": [1300, 820, 560, 40], "value": "12/30"},
              {"id": "back", "box": [44, 44, 66, 68], "locked": "back_control"},
              {"id": "card_spec_ops", "box": [1180, 300, 220, 300], "repeat": "roster", "subject": [1230, 330, 120, 110]},
              {"id": "card_scarlet", "box": [1420, 300, 220, 300], "repeat": "roster", "subject": [1470, 330, 120, 110]},
              {"id": "hero", "box": [300, 200, 600, 840], "art": true},
              {"id": "buy", "box": [1512, 924, 368, 116], "value": "200,000", "text": [1642, 952, 172, 58],
               "like": "btn_primary_striped"},
              {"id": "background", "box": [0, 0, 1920, 1080], "bleed": true}],
 "asked": ["thanh process reward làm theo kiểu này"],
 "changed": [{"box": [1300, 800, 576, 80], "request": "thanh process reward làm theo kiểu này",
              "result": "thanh cao 40 px, nền tối, phần đầy màu vàng 12/30"}],
 "provided": [{"file": "inputs/revise/versions/profile/showroom.png", "box": [0, 0, 2340, 1080], "use": "whole",
               "quote": "lấy chính xác bg mà tôi đã cung cấp"}],
 "plates": {"scratched_graphite": ["detail_panel"], "red_tab": ["buy"]},
 "not_on_screen": ["mission_tag"],
 "visual": {"corners": {"pass": true, "note": "4 thẻ góc vuông như Lobby"},
            "borders": {"pass": true, "note": "viền 3 px đều, không cắt"},
            "seams": {"pass": true, "note": "không có vệt quanh vùng ghép"},
            "font": {"pass": true, "note": "cùng họ font Lobby, chỉ khác độ đậm"},
            "clean": {"pass": true, "note": "top bar dựng lại, không còn nền ảnh chụp"},
            "detail": {"pass": true, "note": "mặt, tay, icon hệ nét ở 200%"},
            "locks": {"pass": true, "note": "có shadow thẻ, chất liệu xước, lề 44"}}}
```

```text
py -3 <skill>/scripts/demo_check.py check <kit> --screen <screen> --draft <draft.png> --file <elements.json> [--base <best base>]
```

It checks:
- **Size.** The image size equals the setup size.
- **Margins.** The outermost elements sit exactly on the setup margins (±2 px). `bleed` marks a background or full-width layer.
- **Missing elements.** Every required element of the function list has a box.
- **Demo values.** A progress, currency, counter or timer value is filled in and not 0. Use believable numbers such as 12/30.
- **Drift and scope.** With `--base`, nothing outside the `changed` regions differs from the base, and every changed region carries `request`: the user's words it answers.
- **Locked parts.** An element with `locked` is compared with that component on the approved screen, from `components.json`. It must have the same size (±2 px) and the same pixels or outline.
- **Shared parts.** Every component placed on two or more approved screens, such as the top bar, BACK, currency and the + button, is either `locked` on an element or listed in `not_on_screen`.
- **Repeats.** Elements of one `repeat` group have the same size. Their `subject` boxes, such as the portrait's head, have the same size ratio and position.
- **Seams on the background.** A long straight step across the background that no element explains is where two pictures were butted together, such as an old top-bar band kept over a new background. It fails as `seam`. Rebuild the background as one continuous plate. A real panel is declared as an element (its edge then explains the line). A line that belongs to the background art itself is listed in `background_edges` with `axis`, `at` and a `why`; lines of a `provided` background are recognised on their own.
- **Files the user gave.** `provided` lists every file the user gave to be used as it is: a background, an icon, an image they edited. `box` is where the whole file (or its `part`) lands on the demo, and may run past the canvas for a background that covers it. With `use: "whole"`, every pixel that no UI element, `art` element or `covered` box hides must equal the file. With `use: "part"`, only the part they named is taken from a screenshot, and its own background must not come along. The list is always there; write `[]` when they gave no such file.
- **Evidence.** With `--base`, `asked` lists each thing the user asked this round in their words. Every ask is the `request` of at least one changed region. Every region really differs from the base and carries `result`: what is different now, with a measurement. A region that went back to an older draft of this screen fails, unless the user asked to go back and the region says `"restores": "<that draft's stem>"`.
- **Like a sample.** An element with `like` copies an approved component (its id) or a sample image the user gave (`{"file", "box"}`): the corners and the rim must match. Nothing the sample lacks is added, such as a border, a shadow or a texture.
- **Halo.** Around every `text` box and `icon` box, the ring just outside the lettering must match the ground a little further out. A fringe there means the UI was cut off another background and laid on this one. Rebuild the text and shapes clean on the new background. A deliberate outline or glow is marked `halo_ok` with the reason.
- **Centred and filled.** An element with `centered` has its content in the middle of its own box, or of the frame or element named in `in`, on the `axis` given (±4 px or 3%). An element with `fills` is a highlight that must reach every inner edge of that cell, such as the white selected row.
- **Plates.** `plates` lists every plate surface (frame, scratched panel, strip) and the elements using it. One plate on more than six elements, or inside itself (a framed row in a panel of the same plate), fails. Put rows straight on the panel or the background, or use another surface, as the approved screens do. Write `{}` when the screen has none.
- **One look per state.** An element with `state: {"kind": "tier_node", "is": "active"}` must look like every other element of that kind and state, on this draft and on every earlier draft of any screen. The first passing draft sets the look in `briefs/mockup/state_looks.json`. When the user changes a state's look, record it with their words and redo every draft that shows it:

  ```text
  py -3 <skill>/scripts/demo_check.py looks <kit> --kind tier_node --state active --draft <draft.png> --box x,y,w,h --quote "<their words>"
  ```
- **Icons.** An element's `icon` box holds the glyph only. If its rim is a flat band unlike what is just around it, the icon was cut out with its old background, and the check refuses it. A button that needs a backing square declares that square as its own element; a deliberate ground says `ground_ok` with the reason.
- **Contrast.** Lettering must read against what is right behind it. Every element with a `value` is measured, on its `text` box when given, else on its own box. Below 2:1 it fails; change the text colour until it is clearly darker or lighter than its ground.
- **Visual items.** Corners, borders, seams, font and clean each have `pass: true` and a note. So do `detail` when an element is `art`, and `locks` when a locked screen has rules.

It writes `briefs/mockup/checks/<draft>.json` and a zoom sheet `preview/checks/<draft>__zoom.png`. The sheet shows every element's four corners at 3×, each `art` element whole at 2× and a strip around every background seam. With `--base` it also writes `preview/checks/<draft>__changes.png`: each changed region before and after, side by side. Look at that sheet before writing `result`. View the zoom sheet and the draft at full size before filling in `visual`:
- **Corners** keep the approved screen's shape; nothing becomes rounded on its own.
- **Borders** are even on all four sides and not clipped by the composite.
- **Seams:** no paste lines around changed regions. A `seam` note marks an edge to look at.
- **Font:** one family as the approved screen, varying only weight.
- **Clean:** no pasted screenshot with its background, no ragged cut edges, no box of old background behind text or icons.
- **Detail:** characters and icons are crisp at 100% and 200%, with no mushy, smeared or broken detail. Generate them at high quality; a soft result is regenerated, not shown.
- **Locks:** everything the earlier locked screens fixed is here (the check lists the rules).

Then fix every failure and check again. A fix is made on the draft or base, never by asking the user. Size: generate at the setup aspect ratio and scale the whole image uniformly to the canvas. Never shrink it with padding to "fit". Margins: move the UI groups onto the margin lines; do not scale the whole screen. If the approved anchor screen's own margins differ from the setup (the check prints `anchor_margin`), ask the user once which to use and record the answer in the setup; that is a real decision.

`demo_check.py status <kit> --draft <draft.png>` prints PASS only when the latest check passed on those exact bytes. Show a draft only after PASS. `workflow.py question` refuses to ask anything while a PNG in `style/concepts/` made during this mockup run has no passing check (`NOT_CHECKED`), so options cannot be offered unchecked. Keep raw generations and other intermediate pictures in `style/concepts/work/`; no name there ends in a state word such as `_pressed` or `_disabled`, which export reads as a requested state. If the same failure remains after two different fixes, show the draft and name the remaining defect in one line, as [mockup execution](mockup-execution.md) describes.

## What the user sends, and what was locked

**A screenshot the user sends to show a style** is a reference, not a layer. Rebuild that part clean in the demo, with the demo's own background, font and edges. Never paste the screenshot, or crops of it, into the screen. This applies to a top bar, button, coin icon or label crop. Paste a user image only when they say to use that exact image. Even then, cut it cleanly: no leftover background, no ragged edges.

**A file the user gives to use is used as it is.** A background, an icon or an image they edited goes into the demo from the file itself, scaled uniformly and placed; the image model never redraws it. List it in `provided`. When they say "lấy đúng file này" after a draft, the earlier draft was wrong: composite the file in, do not regenerate. From a screenshot, take only the part they named, such as the icon, cut out cleanly without the screenshot's ground.

**"Like that one" means a copy.** When the user says to make a part like an approved one ("làm giống thẻ ở Lobby") or like a sample image, take the frame from that approved component or sample and mark the element `like`. Add nothing the sample does not have. When they send the sample again to correct you, compare with it before answering.

**Shared parts are copied, not redrawn.** The top bar, BACK, currency and + button are taken from the locked screens, at the same pixels and size, and marked `locked`.

**Repeated items match.** Sibling cards share one portrait framing: the same head size and the same amount of body. Make the second and third portraits against the first and mark them with `repeat` and `subject`.

**Each locked screen keeps a list of what was locked.** At approval, write down every rule the user fixed while revising it: shadows, card material and texture, fonts, margins, frame treatments. Use their words:

```json
{"rules": [{"topic": "shadow", "rule": "thẻ nhân vật và nút BUY đổ shadow nhẹ xuống dưới", "quote": "cho 3 thẻ nhân vật có shadow đổ 1 chút"},
           {"topic": "card material", "rule": "thẻ character có texture xước cũ", "quote": "tôi vẫn muốn thẻ character có chất liệu kiểu như này"}]}
```

```text
py -3 <skill>/scripts/demo_check.py locks <kit> --screen <screen> --file <locks.json>
py -3 <skill>/scripts/demo_check.py locks <kit> --screen <new screen>
```

The second command prints the rules a new screen or state inherits from all locked screens. A rule holds for the whole kit, such as "a price button for in-game money shows only the icon and price, no BUY" or "cards cast a short shadow"; one that belongs to a single screen says `"scope": "screen"`. Every draft answers each inherited rule by its topic in `visual.locks.rules`: how it is applied here, or why the screen has nothing it applies to. Put them into its generation prompt and check them under `locks`. A state of a screen, such as Owned after Operator, inherits them the same way.

## Best base and local edits

Each screen has one best base: the image revisions are made on. It starts as the draft the user chose to refine. Record it:

```text
py -3 <skill>/scripts/demo_check.py base <kit> --screen <screen> --set <image> --reason "<why>"
```

A revision regenerates only the changed regions, from the base region plus the fixed references, and pastes them onto the base. Accepted earlier patches stay. Never regenerate the whole screen from the latest revision; each such round loses detail. Self-check with `--base` pointing to the image the patches went onto, and list the patched boxes in `changed`, each with the user's words in `request`.

**Report only what the check proved.** After a revision, say for each ask what changed, from the `result` of a check that passed. Never write "đã sửa" for an ask without a changed region. When the user doubts a fix ("có thực sự sửa chưa?"), show the before/after from `preview/checks/<draft>__changes.png` for that ask and correct it if it is not what they asked.

**Edit only what was asked.** A change named for some parts applies to those parts only. For example, "transparent frame for Search and ATTRIBUTES" does not touch the top bar or the character frames. When `drift` fails, put back everything nobody asked to change. This only writes the draft:

```text
py -3 <skill>/scripts/demo_check.py revert <kit> --draft <draft.png> --base <previous revision> --file <elements.json>
```

Then check again.

When the user says an earlier version looked better, set that version as the base, then re-apply the still-wanted changes as patches. Set a new base only for:
- a full redo the user asked for;
- a layout change that touches most of the screen. That revision is then the next base, after it passes.

## Layers for hand editing

When the user chooses **Tách lớp để tự sửa**, or asks for the UI and the background apart to edit themselves, export two PNGs of the current draft. Both are on the full demo canvas with every part at its place and size:
- the UI alone on a transparent ground: no background, no characters, no dim layer;
- the background with its characters, opaque, without UI and without any dim layer.

Build them from the layers the draft was composited from, not by cutting the flat draft. Then check and save them:

```text
py -3 <skill>/scripts/demo_check.py layers <kit> --screen <screen> --draft <draft.png> --ui <ui.png> --scene <scene.png>
```

It refuses layers of another size, a UI layer that is not transparent or whose parts moved, and a background layer with holes. It saves them as `style/edit_layers/<screen>/<draft>__ui.png` and `<draft>__scene.png` and reports where they differ from the draft, which is the dim layer left out. Give the user both paths, record `waiting for edited layers <draft_stem>` with `state.py step` and wait. It is a step, not a recorded question: do not call `workflow.py question` for it, and never run `state.py done` while waiting. The image they send back is a file they gave: save it under `inputs/`, composite it as it is, list it in `provided` and continue the review on the new draft. If they send a finished screen and say to approve it, follow **Chốt ảnh tôi tự sửa**.

## Components and variants

Each demo, once it is approved (Chốt demo), gets its components named, with the colour variants of each one. Never during revisions: drafts get no table and no board. The table `briefs/mockup/components.json` covers the whole kit, since one component may appear on several screens. Sprite production and export use it to keep one structure per family. A variant is its base's drawing in its own colours, and the field names match the export plan's `variant` master (`of`, `colors`).

```json
{"components": {
  "btn_claim": {"role": "button", "placements": [{"screen": "shop", "box": [96, 1610, 400, 120]}]},
  "btn_buy": {"role": "button", "variant_of": "btn_claim", "colors": [["#f5a623", "#3fae3a"], ["#ffd84a", "#7be05a"]],
              "placements": [{"screen": "shop", "box": [584, 1610, 400, 120]}]},
  "tab": {"role": "tab", "placements": [{"screen": "shop", "box": [40, 260, 240, 90]}]},
  "tab_selected": {"role": "tab", "variant_of": "tab", "state": "selected", "colors": [["#7b4fd6", "#f2b632"]],
                   "placements": [{"screen": "shop", "box": [290, 260, 240, 90]}]}
}}
```

- **Component:** one drawing with one job. Group in this order:
  1. **By job:** panel frame, list row, top-bar plate, navigation button, call-to-action button, small control. Each job is its own group, with its own `role`.
  2. **By build inside a job:** the same fill type (dark translucent face or solid filled face), border build, corner shape and effects. Parts of one job with one build are ONE component, whatever their size.
  3. **Then sizes and variants** inside that component.
  Do not split one build into a component per use, and do not merge different jobs or builds because their outline looks alike. A solid glossy button is never a variant of an outlined dark panel. Rows of a list are their own component, not variants of the big panel around them.
- **Small repeated controls** are components too: the radio dot, checkbox, toggle and + button inside rows and plates. Box each one. Its states are variants, such as `radio` and `radio_selected`. They are not part of the row's frame.
- **Names:** lowercase `a-z0-9_`, by job and look, such as `mode_row` or `panel_frame`, without the screen name. Icons, items, characters and text are not listed.
- **Each use is a placement** of that component, with a `label` saying what it is there, such as `"label": "gold"`. The same drawing at another size is the same component stretched by 9-slice: give the base `"stretchable": {"axes": "x" | "y" | "xy"}` for the axes its sizes differ on. This matches the export plan, where one component has many placements and `stretchable.axes`. A part that cannot stretch on an axis, yet appears at two sizes on it, is two components.
- **Variant (`variant_of`):** the same job and build as its base, with only colours or state changed. The same silhouette alone is not enough. It must have the same silhouette, corners, outline, bevels, ornaments and proportions, and the same `role`. A size difference alone is still the same component, so give it another placement. A variant has the same `stretchable` as its base. A different shape or different decoration is a separate base component.
- **`colors`:** 1–6 pairs `["#base colour", "#variant colour"]`, for the main colours that change: face, gradient ends, rim light, shadow band. Pick each from the demo. A colour that stays the same, such as a black outline or a white highlight, is not listed. Only variants have `colors`.
- **One level:** a variant's base is never itself a variant. Choose the base as the most common or most neutral member of the family.
- **`state`:** optional. Use it for a variant that shows a state, such as `selected` for a chosen tab.
- **`placements`:** each `box` is `[x, y, w, h]` in pixels of the demo image, covering the whole component. A partly covered component still gets its full box.

Write the screen's draft as `{"components": {...}}`, holding only that screen's placements, then run:

```text
py -3 <skill>/scripts/workflow.py components <kit> --screen <screen> --file <draft.json>
```

The command works only on the approved demo `style/concepts/<screen>__approved.png`. Measure every box on that exact image; never copy boxes from an earlier draft's table. It merges the draft into the table. Placements on other screens are kept, and a base already listed is reused by its id. It rejects a broken table: an unknown base, a variant of a variant, a role mismatch, wrong colour pairs, a box outside the image, or one component at several sizes without `stretchable` for that axis.

It also refuses the table, without saving it, in four cases. Fix each and run it again:
- **`SAME_SHAPE`:** two components of the same role have the same 9-slice corners and fill type. Same colours: merge them into one base with a placement per use. Other colours or state: `variant_of` and `colors`. Really different: `"not_same_as": {"<other id>": "what differs"}`.
- **`UNSURE_SAME_SHAPE`:** two components of different roles look like one frame. Compare their build yourself. If it is clear, merge them or record `not_same_as` with the reason. If it is not clear, show the user `preview/components/<screen>__candidates.png`, which puts them side by side, and ask one short question: "Các khung này là cùng một component hay khác nhau?" Record the answer in the table. Never guess.
- **`VARIANT_STRUCTURE`:** a colour variant's face is much brighter or darker than its base's, so it is another build. Make it its own base. A variant with `state` is exempt. `same_structure_as_base` with a reason is for the rare colour variant that really shares the build.
- **`MISSING_CONTROL`:** the function list has a select-one, select-many or toggle element, but no component has the role `radio`, `checkbox` or `toggle`. Box the control and add it.

The checks see corners and face brightness only. Also compare by eye what they cannot match, such as a bigger corner cut or a glow. It records the image's sha256 under `measured_on.<screen>` and draws `preview/components/<screen>.png`: each family in one colour. The base is labelled `(gốc)` once; its other uses show their size and label, and variants show `= biến thể của <base>`. Below the pictures, one line per base lists its uses, sizes, 9-slice axes and colour variants.

Without `--file` it only redraws. It refuses with `STALE_BOARD` when the screen's boxes were measured on another image, for example after a design change was approved again: measure the boxes again on the new approved demo and run it with `--file`.

## Notes

- Show a progress bar with its track as one item and its fill on top with `fill`, sized slightly inside the track.
- Use the bare button sprite such as `btn_yellow` for normal and press feedback. Use an existing `_pressed` sprite when reproducing a legacy layout that specifies it, and `_disabled` to show a disabled button.
- A missing element draws as a red `MISSING` box and exits with status 2.
- Unknown keys are rejected, so a typo cannot silently change the layout.
