# Stable references, regeneration and popup backdrops

The reference-guided generation rules apply to `$mockup` demos/revisions after a screen is approved, including legacy demos on resume. Generate those demos from fixed approved references; exact sprite cut-and-paste is optional during Mockup. Preserve unchanged layers when a direct operation suffices, especially the parent screen behind a popup. `$export` still assembles screens from real sprite masters under [the export workflow](export.md); reuse usable approved masters unchanged instead of regenerating them to compose an export. The resizing guidance below also applies to exported assets. Internal reference preparation does not authorize external sprite/PSD/Unity delivery. Review complete demos with the user, not every internal crop.

## Approved sources

An explicit instruction to use a supplied component directly overrides the optional choice to regenerate it. Keep its specified structure/details, change only requested content/attributes and inspect quality at its intended placement. A small reference can be authoritative in design without enough native detail for delivery; resolve or report that limit without silently redesigning it. Following a reference “about 80%” expresses fidelity intent, not a pixel-similarity threshold or permission to drop explicit requirements.

Keep the original full-resolution approved screen and useful close-ups of avatars, icons, buttons, panels and lettering. Prefer original files/layers over screenshots of previews. Record source paths, roles and invariant features in the existing style guide and screen notes: identity, silhouette, proportions, palette, materials, borders and typography. A later draft does not replace a reference merely because it is newer; promote design changes only after explicit approval and preserve history.

`workflow.py approve` retains immutable snapshots and queues sources in `style/reusable_components.json`. This queue calls for reference inspection/preparation, not compulsory extraction and pasting. Existing `internal_sprites`/component records remain compatible. When a close-up is useful, the optional helper preserves a lossless native-size crop:

```text
py -3 <skill>/scripts/workflow.py component <kit> --id player_avatar --source style/concepts/lobby__approved.png --box 20 30 220 230
```

Coordinates are left, top, right, bottom in source pixels. A crop with baked scenery is a reference region, not a transparent sprite. Keep its source/hash/rectangle; do not repeatedly crop or resize a later rendered copy. Existing IDs remain stable; use `--replace` only for an approved design change, retaining the earlier master. Do not claim that a generated reconstruction recovers identical hidden pixels.

## Generate and revise from fixed references

Pass the actual relevant reference files into every image generation/edit call; text descriptions or conversational memory alone are insufficient. Distinguish their roles:

- Approved full screen: visual language, palette, materials and detail level.
- Original component close-ups: identity, shape and distinctive details.
- Approved layout/current draft: placement, content and the requested change.

For each source, record the attributes/regions it governs, exclusions, required fidelity (inspiration, treatment or direct use), allowed changes and conflict precedence in the existing brief/style guide. A background/pattern reference does not redefine buttons, icons or lettering. A UI reference does not automatically change the game's 3D/2D representation. Keep the currently authoritative UI/background/layout/component sources distinct from approval history; a newer draft is not automatically a new master.

Use only relevant references and state conflicts explicitly. Write concrete invariants and allowed changes rather than only saying "same style." For example, retain an avatar's face, hair, clothes and head proportions while allowing its placement and display size to change. Generate a coherent new composition instead of forcing mismatched crops into it. A new screen may use a different layout unless an approved layout fixes it.

For revisions, prefer a localized edit when the composition is sound. Keep unrelated layers intact where available. A draft may communicate the current layout, but must not be the sole identity/style reference. If repeated edits drift or lose detail, return to the approved sources plus consolidated requested changes rather than continuing the degraded chain. Full-screen generation is allowed for a new screen/design where appropriate, except for protected popup backdrops below. Respect existing requested scope, image counts and retry limits.

Apply [execution preflight and geometry recovery](mockup-execution.md) before generation and when the same defect repeats. Check the actual image-reference limit, preserve reference roles when reducing inputs, and send the repaired request immediately after a definite argument rejection. Equal-size components and clipped rows use a measured guide or deterministic composition rather than repeated unconstrained edits.

## High input fidelity and tool capabilities

Use the built-in `image_gen` tool required by this skill. Inspect its actual schema and the available model's capabilities before choosing edit, multiple references, transparency or fidelity settings. Do not silently switch to a paid API/CLI or require credentials.

High input fidelity concerns preservation of input details; output quality/resolution concerns rendering. Check both. If the selected tool exposes a supported fidelity control, use its high-preservation setting. If it processes inputs at high fidelity automatically, do not add an unsupported parameter. The built-in tool's current schema does not expose `input_fidelity` or `quality`; supply the real references and preservation instructions, and never claim those switches were set. A request saying "high fidelity" is not evidence of an API setting.

For model-specific behavior consult the [current image generation guide](https://developers.openai.com/api/docs/guides/image-generation#image-input-fidelity). For example, GPT Image 2 automatically processes image inputs at high fidelity and does not accept a configurable `input_fidelity`. The [high-input-fidelity cookbook](https://developers.openai.com/cookbook/examples/generate_images_with_high_input_fidelity) is archived; use its preservation principles, not its old code/model settings as a universal contract. No fidelity setting guarantees pixel identity or removes the need for visual review.

## Popups on approved dimmed screens

The user's working default is a black overlay at **0.8 opacity**, with no implicit blur; a specific popup/brief override wins. Record the setting in the kit's existing effect/style notes and pass it explicitly (`uikit.py backdrop ... --dim 0.8 --blur 0` when that helper's input is appropriate). Do not rely on the CLI's legacy default or present 80% as a universal UX rule. Do not retrofit old projects without a request.

Use the exact approved parent screen in the correct pre-popup state as the backdrop. Retain its scene, characters and HUD. Apply dimming deterministically with an overlay; apply blur only when the approved design calls for it. Generate only the new popup/foreground on a transparent background and composite it over the parent, checking scale, placement, alpha edges and shadows. Do not ask the generator to redraw the parent to add or revise a popup.

Keep the original undimmed parent, dim/blur settings and popup separate. Each export starts from that parent and applies the intended effects once, never from an already dimmed/blurred derivative. For nested popups retain the actual lower screen/popup state and the intended dim scope. Do not carry a later success message, changed balance or unrelated state into the earlier screen. Use the native screen image, excluding presentation captions/card frames.

Remove unwanted details directly by hiding/deleting their layers or using an available clean plate. If a flattened image hides scenery, restore only the affected region; use a localized AI edit only when needed, preserving the rest. Do not regenerate alternate whole backgrounds to remove a detail. Validate transparency; a baked background/checkerboard is not a usable popup layer.

`uikit.py backdrop` can dim a rendered production parent, with `--blur 0` for dim-only. Use it only if that render actually matches the approved parent state. For a painted approved demo, process the approved PNG directly instead of rebuilding it from approximate sprites. The optional `workflow.py compose` helper only pastes components with optional uniform scaling; it does not implement dim/blur or 9-slice. Use appropriate deterministic image/layer operations for those tasks and retain the sources.

## Unity proportions and 9-slice

Design components for their intended resizing behavior from the start. Record native size, allowed resize axes (none, horizontal, vertical, both) and protected corners/borders in existing component/style notes. Set actual sprite borders through the provided `uikit.py nineslice` tools, not by hand-editing the manifest. These are asset/export instructions; this skill does not build engine screens.

- Default Unity transform scale is `(1, 1, 1)`. Resize a slice-safe surface through `RectTransform` width/height with `Image.Type.Sliced` and valid sprite borders.
- When enlargement/reduction is needed, scale X and Y uniformly to retain proportions, preferably once from the original at sufficient resolution. Uniform enlargement is allowed; it does not create new native detail. Preserve crisp pixel-art sampling where applicable.
- Uniform scaling and slicing may be combined: choose the uniform visual scale, then extend only the permitted axes. Relative to that scale, preserve corner shapes and border thickness; edges stretch only along their length and the safe center fills the remaining area. Do not shrink below the protected borders' combined size.
- Keep icons, avatars, text and distinctive ornaments separate from stretchable bodies. Never use non-uniform stretch to fit them into a box. If a design has no safe stretch region, create a reference-guided size variant rather than forcing 9-slice.
- Inspect native, smallest and largest intended sizes and each permitted resize axis. Check corners, seams, border weight, patterns, labels and icon proportions. A single good-looking base-size image does not validate slicing. Use the [Unity uGUI guidance](https://github.com/Unity-Technologies/uGUI/blob/main/com.unity.ugui/Documentation~/UIVisualComponents.md) for sliced Image semantics.

## Review and acceptance

Compare each result with the fixed source at equal visible size and at detail zoom. Check identity, silhouette/proportions, palette, detail, lettering, border weight, materials, alpha and full-screen integration. A sharp image with the wrong identity fails; a similar image with lost detail also fails. For popup screens verify the backdrop against the source plus the intended dim/blur/removal only. Apply the existing sprite/background/production QA where relevant; numerical PASS alone does not establish visual fidelity.

Do not promote a failed draft into a new reference. Fix localized defects or regenerate within the authorized scope. If the same major defect repeats, change reference selection, prompt structure or supported workflow instead of making near-identical calls indefinitely; report unresolved tool/resolution limits honestly. Only requested deliverables are exported.

Choose review checks relevant to the change: compare an equivalent component with its approved master at equal visible size to expose differences in proportions, outer/inner lines, face/edge lighting, icon treatment and role-specific lettering. Then inspect the full screen for CTA meaning, selected states, badge-to-item mapping, palette area, legibility and relevant scroll positions. Check changed numbers/text for leftover ink or inconsistent quality, and popup corners/edges on the real dimmed parent. Keep unaffected invariants. Layout acceptance is separate from style acceptance; static visual approval does not validate runtime interaction or live data. Use existing screen notes, not a new mandatory checklist or generation round.

For initial adoption, validate a representative detail across several screens/revisions and a popup over a dimmed approved parent, within the user's authorized image count. This is a production check when artwork is requested, not a requirement to generate assets during an instruction-only skill update.
