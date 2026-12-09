# Screen PSD (`screen_psd`)

The export form may ask for a screen PSD. After the sprite review the run builds one PSD per assembled screen in the Photoshop the user chose in the form, measures it, and shows the user what the measure asks a person to look at. The script decides every layer; you write shape recipes for structural UI and fix what the actions name. Never edit a PSD by hand or with your own script, and never run Photoshop yourself: only `export psd-build` and `export psd-qa` do.

## How each component is built

| Component (plan role) | In the PSD |
|---|---|
| Button, panel, frame, bar, tab, background_ui, with a checked recipe | native shape layers with layer effects (bevel, stroke, shadow...), editable in Photoshop |
| The same without a recipe | a Smart Object of the delivered sprite, named `<component> \| chưa native` (not native yet) |
| Icon, item, art, lettering, background scene | a Smart Object holding the full-resolution approved image of that one component |
| Live text | a type layer. The kit's font when it has one, otherwise the installed font that looks most like the demo; the script chooses it, the user is not asked |
| A placement with `front` | a copy of the Smart Object right above `over`, with a layer mask of the polygon |
| Ad placeholders | nothing |

There is no vector trace and no text drawn as pixels.

<a id="recipe"></a>
## Writing a recipe

`export next` lists, in `recipes_missing`, the structural components without a recipe. For each, before running `export psd-build`:

1. `psd recipe draft --component C` writes a first guess (one rounded rectangle or ellipse with its fill and border) to `drafts/recipes/C.json`.
2. Look at the sprite (`elements/...`) and edit the draft the way the user builds UI by hand (see [How the user builds](psd.md#cach-dung) below): one body shape with layer effects, groups whose effects unify their pieces, clipping and layer masks, one texture for a pattern.
3. `psd recipe check --component C` draws the recipe at the sprite's size and judges it by STRUCTURE: the silhouette and the main colours of the sprite. It does not judge the noise of the AI image: glints, crumbs, dissolving dots and warped edges are dropped on purpose, and a clean recipe is not blocked for that. Look at `drafts/recipes/C.check.png` (sprite | recipe | difference x3).
4. When `check` is not `block`, `psd recipe add --component C` takes it. At most three `check`s per component: if it still blocks, leave it; it stays a Smart Object "chưa native". That is allowed and reported, never hidden.

Only the component whose own sprite it is has a recipe (a derived component uses its source's). A colour variant (plan master `variant`) needs no recipe: the PSD uses its base's recipe with the plan's colour pairs, so the two share one layer structure and differ only in colours. Write a recipe for a variant only when its base's recipe does not fit it. A new sprite voids the recipe (it is bound to the sprite's sha256). Photoshop's own render decides in `psd_qa`; the check is a cheap first look. In `psd_qa` a component drawn natively from a recipe whose structure matches is shown to the user, not blocked, when its similarity is low because the AI noise was dropped.

<a id="cach-dung"></a>
### How the user builds (their own PSDs, 08/12)

Build cleaner than the demo: an AI image can be warped or crumbly; make the details continuous and consistent. Quality comes first: few layers is the usual result, never a rule. Use more shapes when the look needs them.

| Look | Build it with |
|---|---|
| The body of a button, card, panel, tab | ONE shape. Pixel-stepped corners go in its `path` |
| A dark outline | `stroke` 3-4 px `outside` on that shape (or on the group, see below) |
| The face colour | `gradient_overlay` (angle -90 / 90); the fill under it may be another colour |
| A hard light band along the top edge | `inner_shadow` size 0, distance 4-8, angle 90, light colour, blend normal, opacity 100 |
| A thick darker band along the bottom edge | another `inner_shadow` size 0, distance 6-12, angle -90, dark colour: effects take a LIST for several of one kind, first item on top |
| A hard lip under a header or band | `drop_shadow` size 0, distance 2-3, a coloured shadow, blend normal, opacity 100 |
| A soft shadow on the ground | `drop_shadow` size 2-10, distance 6-10, black, opacity 35 |
| Pieces that read as one (a hanging tab + a header band) | the shapes in a group; the effects (outline, bands, lip) on the GROUP, so the outline wraps their union |
| A folded corner, a stripe across the face | a simple shape with `clip`: it clips to the layer or GROUP right below it, and the clip cuts it to that shape |
| A checker, stripes or dots | ONE `texture` layer: blend `overlay` or `soft_light`, `clip`, a gradient `mask` to fade it, `tint` for its colour. The same texture is reused on other components. Never dozens of small squares |
| A fade | a gradient layer `mask` on the layer, group or texture |
| Text, icons, items | not in the recipe: they are their own layers on top |

### Format

Coordinates are pixels of the sprite at its own size; layers go bottom to top. A 9-sliced sprite keeps its corners: the export maps the boxes the same way the sprite is 9-sliced.

```text
{"size": [240, 240], "layers": [
  {"name": "fill_rounded_rectangle", "shape": "rect", "box": [4, 4, 236, 236], "radius": 44,
   "fill": {"gradient": [["#f6e2ba", 0], ["#fff6de", 100]], "angle": 90},
   "effects": {"bevel": {"size": 14, "depth": 90, "angle": 90, "highlight_opacity": 40, "shadow": "#c99a5e", "shadow_opacity": 55}}},
  {"group": "stroke", "effects": {"bevel": {"size": 3}}, "layers": [
    {"name": "stroke_rounded_rectangle", "shape": "rect", "box": [4, 4, 236, 236], "radius": 44,
     "fill": "#ffffff", "fill_opacity": 0, "effects": {"stroke": {"size": 8, "color": "#30c7d5", "position": "inside"}}}]},
  {"name": "highlight_top_left", "shape": "ellipse", "box": [22, 18, 70, 40],
   "fill": {"gradient": [["#ffffff", 0, 30], ["#ffffff", 100, 95]], "angle": 90}}]}
```

Layer keys: `name`, `shape` (`rect` with `radius`, `ellipse`, `path` with `points` or `subpaths`), `box` [x0, y0, x1, y1], `fill` (`"#rrggbb"` or `{"gradient": [[color, position 0-100, opacity 0-100], ...], "angle": 90}`), `fill_opacity`, `opacity`, `blend`, `clip` (clip to the layer or group below), `mask`, `effects`. A group is `{"group": name, "layers": [...], "effects": {...}, "mask": ...}`: its effects apply to everything in it.

A layer mask: `"mask": {"gradient": [[opacity 0-100, position 0-100], ...], "angle": 90}` (opacity 100 shows, 0 hides; the gradient runs across the layer, angle as for fills: 90 runs from the bottom to the top).

A texture layer: `{"name": "checker", "texture": "checker" | "stripes" | "dots", "box": [x0, y0, x1, y1], "cell": 8, "colors": ["#ffffff", "transparent"], "angle": 45, "blend": "overlay", "opacity": 35, "clip": true, "mask": {...}, "tint": "#a060ff"}`. `angle` turns the pattern (checker: default 0, a square grid; 45 gives a diamond dither; stripes: default 45). It becomes one Smart Object (the same pattern at the same size is placed once and reused) with a Color Overlay for `tint`.

Effects (sizes in px, opacity 0-100, angle as in Photoshop: 90 = light from above): `stroke` (size, color or gradient, position outside/inside/center), `bevel` (style inner/outer/emboss/pillow, technique smooth/chisel_hard/chisel_soft, depth, direction up/down, size, soften, angle, altitude, highlight, highlight_opacity, shadow, shadow_opacity), `drop_shadow` and `inner_shadow` (color, opacity, angle, distance, spread, size, blend), `outer_glow` and `inner_glow`, `gradient_overlay` (gradient, angle, opacity, blend, scale), `color_overlay`. `stroke`, `drop_shadow`, `inner_shadow`, `gradient_overlay` and `color_overlay` take a list for several of that kind (first item on top, as in Photoshop's Layer Style dialog).

Example, the user's yellow button (one shape, five effects):

```text
{"size": [240, 92], "layers": [
  {"group": "button", "effects": {"drop_shadow": {"size": 2, "distance": 6, "angle": 90, "opacity": 35, "color": "#000000", "blend": "normal"}},
   "layers": [
    {"name": "body", "shape": "path", "points": [[13, 5], [227, 5], ...], "fill": "#5cb51f",
     "effects": {"stroke": {"size": 3, "position": "outside", "color": "#000000"},
                 "gradient_overlay": {"gradient": [["#f7a800", 0], ["#fce75a", 100]], "angle": 90},
                 "inner_shadow": [{"size": 0, "distance": 4, "angle": 90, "color": "#fffca7", "opacity": 100, "blend": "normal"},
                                  {"size": 0, "distance": 6, "angle": -90, "color": "#d55d04", "opacity": 100, "blend": "normal"}]}}]}]}
```

<a id="ma-loi"></a>
## Error codes

| Code | Meaning | What you do |
|---|---|---|
| `RECIPE_NOT_FOR_ROLE` | icons, art, lettering are Smart Objects | no recipe for them |
| `RECIPE_BLOCKED` | the recipe's silhouette or main colours are far from the sprite, or it adds a pattern (texture, stripes) the sprite has not there (`reasons`) | fix the shape or the colours, `check` again (at most three times), or leave the component without a recipe. Dropped AI noise never causes it |
| `PHOTOSHOP_NOT_CHOSEN`, `PHOTOSHOP_SCRIPT_CONSENT_NEEDED`, `PHOTOSHOP_RESTART_REQUIRED` | the form's Photoshop choice or its script warning | tell the user what the message says; never change Photoshop's settings yourself |
| `PSD_OPS_BLOCKED` with `FONT_NOT_FOUND` | no installed font Photoshop knows could be matched to a text | tell the user (a font may need installing); do not pick one yourself |
| `PSD_OPS_BLOCKED` with `FRONT_NOT_BELOW_OVER` | a placement with `front` is drawn above its `over` | fix `z` in the plan (`plan_then`) |
| `PSD_GATE_FAILED` (`psd.*` codes) | the saved PSD failed a structural gate | the codes say which; usually a recipe to fix, never the PSD itself |
| `PSD_COMPONENT_BLOCKED` | a component of the PSD is below the floor against the approved assembled screen | its recipe is wrong: fix it or delete `recipes/<component>.json` (back to Smart Object), then `rebuild` and `then` |
| `PSD_REJECTED_BY_USER` | the user refused something on the PSD page | do what `user_notes` say (a recipe, a colour); ask when unclear |
