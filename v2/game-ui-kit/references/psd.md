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
2. Look at the sprite (`elements/...`) and edit the draft: the outline (`stroke`), the thickness (`bevel` on the main shape), the shadow, a separate layer for a part with another material. Keep layers few; use groups as below.
3. `psd recipe check --component C` draws the recipe at the sprite's size and measures it against the sprite. Look at `drafts/recipes/C.check.png` (sprite | recipe | difference x3).
4. When `check` is not `block`, `psd recipe add --component C` takes it. At most three `check`s per component: if it still blocks, leave it; it stays a Smart Object "chưa native". That is allowed and reported, never hidden.

Only the component whose own sprite it is has a recipe (a derived component uses its source's). A new sprite voids the recipe (it is bound to the sprite's sha256). Photoshop's own render decides in `psd_qa`; the check is a cheap first look.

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

Layer keys: `name`, `shape` (`rect` with `radius`, `ellipse`, `path` with `points` or `subpaths`), `box` [x0, y0, x1, y1], `fill` (`"#rrggbb"` or `{"gradient": [[color, position 0-100, opacity 0-100], ...], "angle": 90}`), `fill_opacity`, `opacity`, `blend`, `clip` (clip to the layer below), `effects`. A group is `{"group": name, "layers": [...], "effects": {...}}`: its effects apply to everything in it.

Effects (sizes in px, opacity 0-100, angle as in Photoshop: 90 = light from above): `stroke` (size, color or gradient, position outside/inside/center), `bevel` (style inner/outer/emboss/pillow, technique smooth/chisel_hard/chisel_soft, depth, direction up/down, size, soften, angle, altitude, highlight, highlight_opacity, shadow, shadow_opacity), `drop_shadow` and `inner_shadow` (color, opacity, angle, distance, spread, size), `outer_glow` and `inner_glow`, `gradient_overlay`, `color_overlay`.

What to use when:
- a flat outline: `stroke` on the main shape;
- an outline with relief: a matching shape with `fill_opacity` 0 and `stroke`, and `bevel` on its group;
- rounded thickness: `bevel` on the main shape; a separate shape only for a visible lip;
- gloss or a local shadow: a gradient layer with `clip`, so it stays inside the surface.

<a id="ma-loi"></a>
## Error codes

| Code | Meaning | What you do |
|---|---|---|
| `RECIPE_NOT_FOR_ROLE` | icons, art, lettering are Smart Objects | no recipe for them |
| `RECIPE_BLOCKED` | the recipe is far from the sprite | edit the draft, `check` again (at most three times), or leave the component without a recipe |
| `PHOTOSHOP_NOT_CHOSEN`, `PHOTOSHOP_SCRIPT_CONSENT_NEEDED`, `PHOTOSHOP_RESTART_REQUIRED` | the form's Photoshop choice or its script warning | tell the user what the message says; never change Photoshop's settings yourself |
| `PSD_OPS_BLOCKED` with `FONT_NOT_FOUND` | no installed font Photoshop knows could be matched to a text | tell the user (a font may need installing); do not pick one yourself |
| `PSD_OPS_BLOCKED` with `FRONT_NOT_BELOW_OVER` | a placement with `front` is drawn above its `over` | fix `z` in the plan (`plan_then`) |
| `PSD_GATE_FAILED` (`psd.*` codes) | the saved PSD failed a structural gate | the codes say which; usually a recipe to fix, never the PSD itself |
| `PSD_COMPONENT_BLOCKED` | a component of the PSD is below the floor against the approved assembled screen | its recipe is wrong: fix it or delete `recipes/<component>.json` (back to Smart Object), then `rebuild` and `then` |
| `PSD_REJECTED_BY_USER` | the user refused something on the PSD page | do what `user_notes` say (a recipe, a colour); ask when unclear |
