# Planning and prompts

## Element catalog

Include only requested screens and meaningful components required by their functions, brief and approved concept. **Base** parts are shared. The examples below are planning candidates, not compulsory decoration or a quota of unique assets. Preserve the concept's meaningful detail; a simple screen can be complete without a ribbon, divider or extra icon.

| Screen | Base parts it uses | Screen-specific candidates, as needed |
|---|---|---|
| Main menu | primary and secondary buttons, panel | title or logo, required settings/profile entries, meaningful gameplay/navigation imagery |
| Popup | popup panel, buttons | title when informative, close action, content/illustration needed for its message; dividers only when they clarify grouping |
| Shop | panel, buy button, currency icons | relevant tabs, item cards/art, quantities/prices and purchase action; sale/rarity badge or balance/add action only when applicable |
| Inventory | panel, buttons | item slot empty and selected, rarity frames, tabs, scrollbar, item art |
| HUD | bars, icon buttons | avatar frame, counter plates, pause button, action buttons, quick slots |
| Settings | panel, buttons, slider track and fill | row icons when useful, slider knob, toggle states, close action; section tabs when the content needs grouping |
| Results | panel, buttons | stars empty and filled, result ribbon, reward slots, item art |

Use icons/art when they help recognition and comparison. Preserve clear item art/quantity and price information for purchasable goods; do not add an icon to every row or a badge to every item merely to satisfy this catalog.

## Prompt template for a screen concept

Use this for initial demos and later reference-guided generations/edits. Record authoritative sources by attribute: an approved anchor guides its specified visual language; a prototype screenshot defines functions, not artwork or locked composition. A wireframe fixes only relationships or geometry actually approved. Follow [stable references, fidelity and resizing](reuse.md): pass relevant original images in every call, not just a later draft, and inspect identity/detail after generation. For a popup, generate only its transparent foreground and dim the original parent directly.

```text
Use case: stylized-concept
Asset type: game UI screen concept, used as the design target for one screen
Input images and roles: <actual sources; attributes/regions to borrow and exclude; inspiration/treatment/direct-use requirement; authoritative UI/gameplay/background/layout/component sources and conflict precedence>
Primary request: the <screen> screen of <game>, <orientation>, showing <functions of the screen>
Must include: <functions, states, meaningful details, identity and content required by the brief/approved concept; catalog candidates only where applicable>
UI copy: Render only these exact English strings: <primary button labels, navigation captions, offer/feature names in their intended groups, and essential text/values from the mockup copy rules>. Use illustrations, icons and numbers where they communicate clearly. Distinguish demo copy from verified dynamic data.
Style/medium: <style guide summary>
Preserve: <specific face/hair/clothes, silhouette/proportions, palette, border weight, material and lettering invariants from each relevant approved source>
Component families: <each base component and its colour variants, from briefs/mockup/components.json when present>. A variant keeps its base's exact silhouette, corners, outline, bevels, ornaments and proportions; only its colours differ. Controls of the same rank use one family.
Allowed changes: <requested content, layout, placement, uniform size, pose or design changes; keep any locked approved composition>
Component resizing: default visual scale 1; uniform enlargement/reduction when needed. Slice only safe regions on the component's permitted horizontal/vertical axes, retaining corner shapes and border thickness at the chosen visual scale. Keep icons, labels and ornaments separate from stretchable surfaces.
Composition/framing: full screen, front-on, following the approved scope of the supplied layout; retain exact geometry only where locked
Scene relationships: <target character pose, scale and visible body extent; intentional frame/counter/panel occlusion; support surfaces for scene props>. Match the target demo's composition; no exposed torso cuts or unintentionally floating scene objects.
Background: <approved source and visual direction>. For Home, show a crisp game scene with suitable props, a UI-kit background, or an abstract graphic backdrop. Use blur and dimming only on the parent screen behind a popup or overlay panel.
Avoid: duplicate labels, wireframe explanations, one plain panel holding only text and buttons, watermarks
```

For popup-only generation, change the asset type/request to the popup foreground, set a transparent output background using the tool's supported control, and use the parent solely as a style/placement reference. Explicitly exclude the parent scene, HUD and dim layer from the generated asset. Composite over the approved parent with deterministic dim/optional blur, starting from the undimmed source each time. For revisions, name the region to change and preserve unrelated layers where supported. Fidelity settings belong in supported tool arguments, not invented prompt/API fields.

## Sheet limits

For extracting or expanding a scene from a demo, use the dedicated prompt and measured canvas plan in [Background separation and multisize](backgrounds.md). This produces only the background plate and separately planned foreground assets. Requested production mockups are assembled from real sprites; demo concepts may use reference-guided generation. Do not run background reconstruction simply to dim an approved screen for a popup.

Actual generated dimensions vary. Plan sheet density conservatively and measure each returned asset against its largest placement; a requested resolution is not proof of native detail. Reduce items per sheet or render a hero asset individually when needed.

- Large panels and popups: 1 to 2 per sheet.
- Buttons, plates and cards: 4 to 6 per sheet.
- Bars and sliders: 4 to 6 per sheet, drawn long and horizontal.
- Icons: at most 9 per sheet. Use 4 for hero icons.

Keep one family in a sheet, because shared lighting and scale are the main defense against style drift.

## Prompt template for a component sheet

This template is for new component production. For extraction or quality restoration of an approved demo, use an edit prompt that locks its shape, proportions, volume, material, rim, bevel, palette, lighting and reflection geometry. Character edits must also preserve identity, expression, hair, clothes, pose and crop from the target demo, rather than locking an unsuitable reused sprite. Specify enough body extent for the target layout and its intended occlusion; extend hidden anatomy when needed without changing the approved visible appearance. Follow [scene composition and asset fit](mockup.md#scene-composition-and-asset-fit). Explicitly exclude accidental color/opacity mottling on uniform surfaces, while retaining intended texture. Follow [sprite fidelity and effect calibration](sprite-quality.md); a prompt requesting smoothness is not a quality check.

Plan native component size, permitted slice axes and protected borders before generation. Request a clear stretch-safe body without baked labels/icons or distinctive ornaments in stretch regions. Keep those details on separate layers. Preserve aspect ratio when uniformly scaling; use a size-specific variant when no valid slice region exists. Validate actual borders and resized previews after extraction; a prompt alone cannot establish Unity 9-slice readiness.

For intentional title/sign/logo lettering, use the exact English copy and preserve the reference's letterforms, line breaks, material, shadow/relief and shaped highlights following [typography](fonts.md). Produce a clean composed lettering PNG at usable resolution when that is the faithful representation. The generic no-text rule below applies to reusable body sheets, not these approved lettering assets. A named font in a generation prompt is a visual reference unless the actual font file is used to render the glyphs.

```text
Use case: stylized-concept
Asset type: game UI component sheet to be cut into separate sprites
Input images: Image 1: style reference, match its materials, palette, border treatment and lighting; do not copy its layout
Primary request: <count> separate <family> elements, arranged in a grid of <rows> rows and <columns> columns, in this exact reading order: <element list>
Style/medium: <style guide summary>
Composition/framing: flat front-on orthographic view; every element fully inside the frame; wide empty gaps between elements, at least 8 percent of the image width; no element touches another or the image edge
Scene/backdrop: transparent background
Constraints: no text, letters or numbers; no scene, no mockup, no drop shadow extending beyond the element; consistent scale
Avoid: painted checkerboard pattern, background gradient, floor shadow, watermark, overlap
```

The no-external-shadow constraint is suitable for a body-only working image whose effects will be rebuilt. It is not permission to remove the reference's intended effects from the final sprite. Reconstruct and match their strength, softness and extent, then compose them with the body into one final PNG unless separate effect files were requested.

If the output has no real transparency, use this instead and pick a key color absent from the art, usually magenta and green for pink or purple art:

```text
Scene/backdrop: perfectly flat solid #FF00FF background, one uniform color edge to edge, no gradient, no texture, no shadow on the background
Constraints: never use the background color or anything close to it inside the elements
```

## Additions by family

- **Stretchable panels, buttons, plates:** Put stretch-safe detail at the borders when the approved design allows it. Preserve its dimensional gradients and reflections. Choose a safe stretch axis, fixed aspect ratio or another rendering approach when required; never flatten the reference's face or remove its gloss just to make 9-slice easier.
- **Buttons:** draw the normal state. The script derives disabled sprites. Use the normal sprite for press feedback in the game.
- **Bars:** draw the track and fill separately on the same sheet, with the same height and a plain horizontal middle section.
- **Icons:** use consistent visual weight, outline and lighting. Draw one straight base pose per icon and reuse it for directional variants that can be obtained by flipping or rotating it.

## Common failures

| Symptom | Fix |
|---|---|
| Parts of one element are cut apart | Raise `--gap`, or ask for a tighter single shape |
| Neighbors merge | Regenerate with wider gaps and fewer items |
| Style drifts between sheets | Re-attach the anchor, restate the style guide, reduce items per sheet |
| Colored fringe on edges | Regenerate with a key color further from the art |
