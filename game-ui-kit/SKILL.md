---
name: game-ui-kit
description: Design game UI from an idea, wireframe or playable prototype using the existing $setup, $wireframe, $mockup, $export, $reset and $info forms. Survey prototype UI, list actual screens, generate consistent demos from approved references, preserve popup backdrops, design Unity-ready 9-slice components, archive demos and sync one configured Figma file. Export selected PNG, PSD, Unity JSON or ZIP; standalone $export accepts supplied mockups without setup. Does not implement engine screens, prefabs or scenes.
---

# Game UI Kit

**Protect the source project.** UI, flow-design and wireframe work does not authorize changes to the game project or Unity. Do not change its structure, code/logic, runtime navigation, scenes or prefabs, or add/import resources, unless the user explicitly requests that change; act only within that scope. Do not commit/push design outputs to its branches without an explicit Git request. Never run a Git command that discards or rewrites work in the source project (`reset --hard`, `checkout -- <path>`, `restore`, `clean`, `stash`, `rebase`, `push --force`, deleting a branch) unless the user asks for that exact command first; read-only Git (`status`, `log`, `diff`, `show`) is fine. Demo approval and Unity JSON export do not grant those permissions. Keep design artifacts, captures, temporary files and kit state in an external workspace; read the source project for evidence without adding files to it. See [workspace boundaries](references/prototype.md#workspace-boundaries).

Produce new UI artwork with the built-in `image_gen` tool from the `imagegen` skill. It runs on the user's signed-in Codex account. Never use the `image_gen.py` CLI, an `OPENAI_API_KEY` or any paid service; if new art is needed and the built-in tool is unavailable or limited, report it. In `$mockup`, generate new demos/revisions from fixed approved source images and inspect identity/detail fidelity; cut-and-paste of every existing sprite is optional. Preserve approved popup backdrops through direct dim/blur operations. In `$export`, assemble screens from real sprites and reuse usable approved sprite masters unchanged; the Mockup generation rule does not replace this production assembly workflow. Use the scripts for cutting, naming, 9-slice and checks; never hand-edit `manifest.json`.

**Never edit the skill's own files** (scripts, forms, references, this file), even to add a missing feature for the user. Say what is missing and work within what the skill offers; a patched copy is overwritten at the next install and the user loses what it did. `state.py begin` reports `SKILL_MODIFIED` with the files that differ from the shipped skill: tell the user, and do not rely on those changes.

**Keep the current forms and six commands.** For a playable prototype, real project screen inventory, Figma/folder configuration or cross-chat continuation, read [prototype workflow](references/prototype.md). For later demos/revisions, popup backdrops, input fidelity and Unity resizing, read [stable references and regeneration](references/reuse.md). Screenshots establish functions; approved sources establish visual language and identity. Pass the actual sources into each generation/edit instead of chaining degraded drafts. Default scale is `(1, 1, 1)`; uniform enlargement/reduction is allowed, with 9-slice only on permitted axes. A discussion alone creates no artwork or project changes.

**Always reply to the user in Vietnamese,** including results, reports, choices and errors, whatever language the command or the scripts use. Keep commands, file paths and element names as they are.

Use English screen names throughout forms, inventories and Figma; descriptions and surrounding annotations use Vietnamese. Match Figma section surfaces to the current canvas's light/dark background as [prototype workflow](references/prototype.md) describes.

**Use English for all visible UI copy** in generated wireframes, concepts, mockups and prototypes, including titles, labels, button text, captions, badges and status messages. Translate visible copy carried over from briefs, references or earlier layouts. Check the rendered output for English copy before showing it, including after revisions.

Captured screenshots are historical evidence and stay unchanged, including their original copy.

For font selection, lettering FX and placement, follow [reference-based typography](references/fonts.md). Choose fonts by role and likeness to the demo, preserve each actual effect, prioritize English PNG artwork for distinctive decorated titles/signs, and center visible glyphs within the main face rather than the full image or its shadows/decorations.

Run scripts with `py -3` on Windows and `python3` elsewhere. They need Pillow and numpy. `<skill>` below is this skill's folder.

For sprite production, extraction and quality repairs, follow [clean edges, material alpha and effect fidelity](references/sprite-quality.md). Improve usable resolution and smoothness while preserving the approved design, volume, bevels and shaped reflections. Preserve good antialiased contours; minimum extra feather is not a binary cut. Match shadow/FX strength, softness and spread to the demo, not a generic subtle preset. Separate effects internally and deliver one composed PNG per asset by default. Compare at the same visible size and on multiple backdrops before delivery.

## Output

Resolve the absolute external kit path before any write. In examples, `ui_art/<kit>` is relative to that external workspace, never to the source game's cwd. Reuse the configured external kit; for a new one, use a separate design workspace such as `$CODEX_HOME/game-ui-kit/workspaces/<project>/ui_art/<kit>`. All helpers, forms, captures, previews, caches, exports and state target that kit, not the game repo. An explicitly requested source-project edit does not implicitly permit importing other outputs or using Git.

```text
ui_art/<kit_name>/
  briefs/     form answers: setup.json, wireframe/<screen>.json, mockup/<screen>.json, */full.json, export.json
  inputs/     files the user attached in the forms
  style/      style_anchor.png, style_guide.md, references/, concepts/
  sheets/     <sheet>.png and <sheet>.txt (element names, reading order)
  elements/   <family>/<name>.png   the sprites
  mockups/    <screen>__v1.json layouts: hidden working data, never shown as a result
  preview/    wireframes/, mockups/, backgrounds/, contact_sheet.png, compare.png, flow.png
  demo/       index.html, the clickable prototype
  export/     delivery/ (selected files), psd/, png/, unity/, backgrounds/, *_report.json
  .gui/       command state, kept by the scripts
  manifest.json and *_report.json
```

Copy every kept image out of `$CODEX_HOME/generated_images/` into the kit. Never change the user's original files.

## Commands

The user drives everything with six commands:

| Command | What it does |
|---|---|
| `$setup` | Asks orientation or size, game type and gameplay. Required for `$wireframe` and `$mockup`; optional for `$export`. |
| `$wireframe` | Makes wireframe images, screen by screen or all at once. |
| `$mockup` | Makes and reviews screen demos in one approved style. Creates and assembles UI kit sprites only when requested, then optionally enters `$export`. |
| `$export` | Exports supplied mockup images or existing screens. Select UI kit with demos, component PSD, screen PSDs, Unity JSON and/or ZIP with report. Needs no setup or earlier command. |
| `$reset` | Throws away what the current command has made and starts it again. |
| `$info` | Shows everything saved so far: the setup, each screen's answers, results, exports and where the current command stands. Changes nothing. |

**First resolve the existing project/kit**, including an external kit via `workflow.py resolve <project-path>` and its saved handoff. Never require a new Setup merely because the chat is new. Then run `state.py begin` with the command's name and act on what it prints:

```bash
py -3 <skill>/scripts/state.py ui_art/<kit> begin wireframe
```

| Prints | Do |
|---|---|
| `NEEDS_SETUP` | Applies only to `$wireframe` and `$mockup`. Tell the user to run `$setup` first. `$export` is exempt. |
| `START` | Start the command from its first step. |
| `RESUME` | The command was left unfinished for another one. Say so and carry on from its `step`. |
| `CONTINUE` | The same command is still running, so typing it again changes nothing. Carry on from its `step`. |

- **The latest command wins.** When the user types another command while one is unfinished, drop the old one at once, with no question and no wrap-up, and start the new one. The old one's work stays on disk.

  For an explicit user change/cancellation, supersede a pending Question with `workflow.py cancel-question --evidence` before the new command. Preserve an unfinished browser form/draft; don't close it merely to replace an unanswered scope question. If the user explicitly requests replacing a form, save its draft before doing so. An unanswered prompt by itself never authorizes a switch.
- **Record progress** after each step with `state.py ui_art/<kit> step "<what was just done>"`, and run `state.py ui_art/<kit> done` when the command finishes.
- **`$reset`:** run `state.py ui_art/<kit> reset`. It deletes every file the current command created, its form answers and attachments included, and restores the text files it changed. Resetting `$setup` also deletes the setup, which blocks `$wireframe` and `$mockup` until `$setup` runs again; `$export` remains available. Report the counts it prints, then start the same command again from its first step.

- **`$info`** only reports, so it never runs `state.py begin`, never changes the current command and never resets anything. Run `state.py ui_art/<kit> summary` and present it in Vietnamese, in this order, skipping empty parts:
  1. **Setup:** kit name, size and orientation (dọc or ngang), game type, gameplay. Without a setup, report that it is absent and continue showing standalone export progress and results; do not block `$info`.
  2. **Đang làm:** the current command and its step, or that none is running, plus commands left unfinished.
  3. **Wireframe:** each screen with its function, filled areas, options count and prototype choice; screens from the full form with its per-screen options count and prototype choice; the image paths; the prototype path.
  4. **Mockup:** each screen with its source, background and options count; draft and approved demo paths per screen, the style anchor and whether sprite production was requested; assembled mockup paths when present. Keep demo approval distinct from sprite production.
  5. **Export:** source images and dimensions, selected formats, layouts, chosen Photoshop, actual delivery paths and remaining warnings.
  6. The number of attached files kept in `inputs/`.
  End with the relevant command suggestions below. After `$info`, carry on with the current command only when the user asks.

**Which kit.** Resolve the project's registered kit/handoff before using `.active` in the external design workspace. `$setup` for a genuinely new game creates `ui_art/<game_slug>/` there, named after the project folder unless the user named the game, and records that name in that workspace's `ui_art/.active`. For an existing game reuse its external kit; read a legacy in-project kit without modifying it and resume in an external working copy. Only reopen Setup for missing/changed settings. `$export` may create an external export session without setup. If `.active` is missing, inspect the registry and briefs; ask which kit only when several match. Never require setup just to select an export session.

### Suggested next commands

After a command finishes, append **Lệnh tiếp theo** below the result in the final chat reply. Put each suggested command on its own bullet in the format `$tên_lệnh: mô tả ngắn` and list the most useful option first. Present suggestions for the user to invoke. If the user already chose the next command, proceed with that choice. Show suggestions after required forms and review choices are resolved.

| After | Suggested commands |
|---|---|
| `$setup` | `$wireframe: Tạo bố cục cho một hoặc nhiều màn.` `$mockup: Tạo demo giao diện từ ảnh hoặc link wireframe.` `$export: Xuất UI kit, PSD, JSON Unity hoặc ZIP nếu bạn đã có ảnh mockup.` |
| `$wireframe` | `$mockup: Thiết kế giao diện từ wireframe đã tạo.` `$wireframe: Tạo bố cục cho các màn còn lại.` |
| `$mockup` | Suggest `$mockup` for more screens or continued work from approved demos. Suggest `$export` when the user has an exportable screen or a mockup image to supply and has not just declined export. |
| `$export` | `$info: Xem các file đã xuất và tiến độ của kit.` Suggest `$setup` if the kit has no setup and the user wants to design new screens. |
| `$info` | Suggest resuming an unfinished command or use the latest completed stage above. With no setup, suggest `$setup` for starting a design or `$export` for a supplied mockup. |

`$reset` restarts the current command as described above. Use that command's suggestions once it finishes.

## Designing from a prototype or brief

Read [screen decisions, visual direction, states and layout guides](references/design-decisions.md) when starting `$wireframe` or `$mockup`. Decide the screen presentation and shared structure before choosing asset masters. Verify layout guides and ad placement before showing each draft. A style name admits multiple treatments; for Casual / Playful / Bold Cartoon, [AS39 / SR01](references/styles/casual-playful-bold-as39.md) is one optional visual reference, not the category definition or automatic default.

## Asking the user

**Forms** hold every question the flows below list. Open one with `ask.py`; never type those questions in chat:

```bash
py -3 <skill>/scripts/ask.py <form> ui_art/<kit> --out briefs/<file>.json
```

`<form>` is `setup`, `wireframe`, `full`, `mockup`, `revise` or `export`, from `<skill>/forms/`. The script starts the form server on its own, opens the browser, prints `FORM_URL <url>`, and then waits until the user presses Hoàn thành. Then it prints one JSON line with `"status": "SUBMITTED"` and the answers, which it also saved to `--out`. The form fills in earlier answers from `--out`, so asking again lets the user edit them. The exception is the `full` form under `$mockup`: each round starts empty, with no screen ticked and no notes, references or ad choices from the round before; locked screens are listed as đã chốt, unticked. An unsent draft is still restored.

**Stay in the turn while the form is open.** The user expects you to carry on by yourself the moment they press Hoàn thành, and once your turn ends nothing can wake you. So:

- Give the user the `FORM_URL` link in one short progress line, never as your final message. Never end the turn with "fill in the form and I'll wait" or similar.
- Keep the command running until it prints `SUBMITTED`. If the shell hands it back still running, keep polling that same session for more output. If it exits printing `WAITING`, run `ask.py ui_art/<kit> --wait` and keep waiting the same way. The wait prints nothing until the form ends.
- **One message, then silence.** While a form is open, the only message is the one with its link. Write nothing between polls: no "form vẫn đang mở", "đang chờ" or progress notes. Speak again only when it is submitted, or when the user writes in chat.
- While a form is pending, make the next tool call the wait/poll for that command, with a bounded wait of at most 30 seconds. These calls return early on output; do not insert sleeps, clock waits, repeated skill reads or speculative design work between them. The server signals completion directly; older servers retain a file-state fallback. A `SUBMITTED_PENDING` result means collect the existing answer with `--wait`, not open a new form.
- As soon as it prints `SUBMITTED`, go straight on with the next step of the command, in the same turn.
- Before opening a form, record the step as `waiting for form <form> --out <file>`, so a later turn knows a form is pending.
- **If the turn ended anyway,** the user's next message, whatever it says (such as "xong"), means: first run `ask.py ui_art/<kit> --wait --timeout 0`. `SUBMITTED` gives the answer, so carry on from there; `WAITING` means the form is still open, so give the link again and keep waiting. The server keeps an answer until `--wait` collects it.
- `TIMEOUT` means nothing was saved: ask the user whether to open the form again.
- If the form cannot be served or opened at all, say why, then ask its questions in chat as a numbered list, as the last resort.

Description and note fields place attachment thumbnails, text and a compact **+** control in the same box. Attach through the picker, drag and drop, or clipboard paste. Click a thumbnail to view the image or edit the attachment note where available. References are stored in `inputs/`. Existing reference areas can unpack ZIP files containing only supported artwork. The artwork pickers for wireframes, source mockups, UI kits and backgrounds accept PNG, JPG, WebP, PSD or ZIP and unpack supported artwork from ZIP files.

All artwork areas additionally accept RAR and a **Chọn folder** picker or directory drop, including subfolders with preserved grouping. Unsupported files are reported rather than silently treated as screens. RAR needs `rarfile` plus a supported unpacker (WinRAR/7-Zip/bsdtar); report a missing tool or password-protected archive clearly and retain existing form inputs. Drafts/uploads survive interrupted forms and are distinct from SUBMITTED/approval.

The existing UI-kit field also accepts `.ttf` and `.otf`, directly or inside folders/ZIP/RAR. Read these as font resources, not screen images. Compare supplied fonts by role, copy the selected files into `fonts/` and bind them explicitly following [typography](references/fonts.md). Keep **Mô tả style mong muốn** visible even with a prototype and supplied UI kit; use that direction together with the supplied resources.

Read attachments from the saved `answers`, including references in nested options and per-file fields. A field's attachments are listed under `files` or `field_files.<field id>` alongside its value. View attached images before using them and read other files as relevant to their field. Files no saved answer refers to are deleted. In the wireframe form, `answers.function.files` can supply the entire screen description. Each region keeps its text in `answers.areas.value` and its references in `answers.areas.field_files.<region>`.

Click an attached image thumbnail to view the original image in a large overlay in the form. Close it with the close button, Escape or the overlay background; the form keeps its text, attachments and scroll position.

**Short questions in between** use the listed interactive Question tool (async when available), with short choices. Record the pending question through `workflow.py question` before opening it and wait for the user's submitted reply. Do not prematurely finish the step/turn in a way that closes the panel, silently select/skip, or substitute a browser form while they are answering. Immediate tool return, elapsed time, Skip and dismissing the panel are not an answer. Record the actual reply with `workflow.py answer`, then open the corresponding existing form. If the current message already answers it, act directly. Use bounded waits for async replies and write nothing between them, as for forms; if the client requires a yield, preserve the pending question and resume it on the reply. Without an interactive tool, use numbered choices in chat. See [question and draft handling](references/prototype.md#questions-drafts-and-cross-chat-handoff).

**Revision prompts.** When the user chooses **Sửa demo**, **Sửa concept** or **Sửa chữa tiếp**, collect the change for the current draft or versions. A single demo draft is revised in chat as Style anchor step 2 describes; several drafts or versions at once open `revise` directly. Collect the change request, reference images and per-image notes together in the form. Apply each image as a reference for the version it was attached to.

## $setup

1. `state.py begin setup`, creating the kit as Which kit says.
2. Open the existing `setup` form with `--out briefs/setup.json`. It collects input mode, orientation/size, genre, gameplay, MREC/Banner use and design margins plus one project Figma URL and two distinctly labeled folders. Prototype mode requires project path and those destinations. Prefill observed facts and prior user choices; preserve drafts. See [prototype workflow](references/prototype.md) for the exact folder meanings and optional layout review.
3. For a prototype, first list the screens from the project, not from play: run `workflow.py screen-sources <kit>` and place every file it finds in a screen's `sources`, or in `not_screens` with a reason, as [complete survey](references/prototype.md#survey-and-capture) describes. Plan the cases from it (locked, max level, upgrade, preview, each mode's HUD and scoreboard, victory and defeat) before capturing. Then survey/play and capture the requested scope, write the real screen/case inventory, and document gameplay/current flows on the configured Figma file as [prototype workflow](references/prototype.md) describes. Record inaccessible cases honestly; don't silently change gameplay to capture them. If design scope already starts at mockup, improve layout there instead of imposing wireframes.
4. Run `workflow.py coverage <kit>`; capture what it lists or give each a reason, until it prints COMPLETE. `state.py done` refuses a prototype setup with gaps (`SURVEY_GAPS`). End with a short list for the user: how many screens and pictures were captured, and each screen that could not be captured with its reason, so they can add the missing ones in one go. Confirm actual results and append relevant suggestions. New chats reuse this setup and its registered kit.

Wireframe and generated mockup layouts use the setup's `size`. Standalone export layouts use each supplied image's actual size and orientation. The game type's description in [references/catalog.md](references/catalog.md) and the gameplay feed the tone and the layouts. A game type the user typed under Lựa chọn khác has no catalog entry; its `game_type_description`, when given, takes that place.

## $wireframe

Wireframes are clean, readable screens drawn from the layout in a headless browser: rounded cards, icons, a clear type scale, real progress bars and tab bars, and real text. No image generation and no art. `uikit.py wireframe` draws them with Edge or Chrome; it prints `WARNING NO_BROWSER` and draws plain boxes when neither is found, so tell the user.

0. **Choose the scope immediately.** On a new wireframe run, offer the two choices from step 3b before opening a screen form. If the user already requested one screen or multiple screens, go directly to step 1 or step 4 respectively. Multiple screens need only `$setup`; no first wireframe, concept or art-style approval is required. On RESUME/CONTINUE, keep the saved scope and pending step.
1. **Form for one screen.** Open the `wireframe` form with `--out briefs/wireframe/_new.json`. Rename the file to `briefs/wireframe/<screen>.json`, using its `screen`, replacing any earlier one.
2. **Draw it.** Write `options` layouts as `mockups/<screen>__v1.json`, `__v2` and so on, as Wireframe layouts describes, then run `uikit.py wireframe ui_art/<kit> --screen <screen>`. View each image in `preview/wireframes/` and show them. Make the options genuinely different and say in one line how.
3. **Ask about revisions after showing the wireframes.** This applies to both single-screen and batch results, including after each revision. Record `waiting for wireframe revision choice` with `state.py step`, then record it with `workflow.py question ui_art/<kit> --text "Bạn có muốn chỉnh sửa tiếp không?" --options "Có" "Không"` and open that interactive question with exactly **Có** and **Không**, using `request_user_input_async` when available. Record the reply with `workflow.py answer`, so a new chat sees a pending choice. Follow Asking the user for the numbered-choice fallback when the tool is unavailable. Wait for the answer; do not finish the command or suggest `$mockup` while this choice is pending. If the user's current message already explicitly answers this revision question, act on that answer directly.
   - **Có:** open the revision form in step 3a.
   - **Không:** choose the variants in step 4a, then finalize in step 5.
3a. **Revise.** Open the `revise` form with `--out briefs/revise.json --kind wireframes --screens <screen>`, listing every screen just shown, comma-separated. It shows each version with its image; the user ticks the ones to change, writes the change for each, and may attach images with a note each, such as "nút bo tròn như ảnh này". Its record lists `versions`, each with `layout`, `change` and `files`, plus a `common` answer for all. View every attached image, change only the ticked layouts, draw and show them again, then ask step 3 again.
3b. **Choose the scope.** At the beginning of a wireframe run, or when the user explicitly asks to add more screens, ask "Bạn muốn làm tiếp theo cách nào?" with exactly these two choices. This scope menu does not replace the revision question after showing results.
   - **Làm nhiều màn · Ít chi tiết hơn** opens the batch form in step 4. Focus on each screen's core features and use shared patterns to keep the batch consistent.
   - **Làm 1 màn · Chi tiết hơn** opens the single-screen form in step 1. Give the next screen a dedicated pass on layout and details before showing it.
4. **Multiple screens.** Open the `full` form with `--out briefs/wireframe/full.json` while the current command is `wireframe`. It asks for screens, whether to create a flow prototype, and 1–5 options for each screen. Draw every selected screen at the size and orientation from `$setup`, using the batch brief's `options` count for each screen, its notes/reference images and the shared request/files. Do not inherit a previous single-screen count or require an existing wireframe. Make the options meaningfully different. View and show every screen's images, then go to the revision question in step 3; do not skip directly to completion or `$mockup`.
4a. **Choose one variant per screen.** For every screen just shown with more than one option, ask which option to keep as an interactive question recorded with `workflow.py question`, showing the options' images side by side, one choice per option (`v1`, `v2`, …). Do not pick for the user. Record each answer with `workflow.py answer` and `uikit.py choose ui_art/<kit> <screen> <variant>`. Then run `uikit.py confirm ui_art/<kit> wireframe`, which records the chosen layouts and keeps a copy of each in `mockups/wireframes/`. `$mockup` then offers only the chosen image for that screen. Screens with one option need no question.
5. **Result, after the user declines further revisions.** List every wireframe image path in `preview/wireframes/`. No layout JSON is shown or delivered. For a batch, use its own `prototype` choice; for single-screen work, use the screen form's choice. If yes, only now add `goto` to buttons that change screen, run `uikit.py flow ui_art/<kit> --wireframe --start <first selected screen>` and give the path of `demo/index.html`. Include all selected screens in the prototype. The flow uses the variant chosen in step 4a for each screen; state which options the demo uses. Then run `state.py done` and append the suggestions for `$wireframe`.

### Wireframe layouts

Write layouts as [references/mockup.md](references/mockup.md) describes, at the setup's `size`, from the screen's function and its areas in the form: portrait Top, Middle, Bottom, or landscape Top, Left, Right, Bottom, used as `group` names. An empty area is yours to decide. Elements that do not exist yet are fine here. Follow the per-screen minimum in [references/prompts.md](references/prompts.md), so each screen shows what it is for.

- **Give every item its kind** with `wf`, and an `icon`, as the Wireframe items table in [references/mockup.md](references/mockup.md) lists, so it draws as a real control: currency as `pill` with `coins` or `gem`, the main action as `button_primary`, side features as `icon_button` with a short caption, a bottom `bar` with `tab` items and one `selected`, progress as `progress` with `fill`, art as `image`.
- **Real text.** Write the actual English titles, values, captions and button labels the player should see, such as "Play", "12,500" and "Progress 3 / 8". Reserve element names for the source layout.
- **Build a hierarchy:** one large `title`, small `label` captions above sections, values in bold, secondary lines in `text`. Use a few sizes consistently.
- **No flow text on the screen.** Never write a target such as "> shop" or "gem > shop" in a label. Add `goto` only when the applicable single-screen or batch form said yes to a prototype, in step 5; links show only in `demo/index.html` and `preview/flow.png`, never on the wireframe.

## $mockup

**A request in plain words is `$mockup`.** "Tạo cho tôi 3 option mockup demo cho màn này theo style đã chốt", "làm lại màn này", "sửa demo này" and the like follow this whole flow even when the user does not type `$mockup`: run `state.py begin mockup`, write the function list, self-check every draft and show only drafts that passed. `workflow.py approve` refuses a draft made in the kit that has no passing check on its exact bytes (`NOT_CHECKED`), so an unchecked draft cannot be approved, synced to Figma or given a component board. The user's own edit, saved as `<screen>__user_edit_<n>.png`, is approved as it is.

**Screens the user takes off the list** ("mấy cái này xóa đi, không cần demo nữa") are removed with `workflow.py exclude-screens <kit> --screens <id>... --evidence "<their words>"` (`--restore` puts them back). Their pictures and history stay; no screen list, capture folder or survey brings them back. The "Làm tiếp demo các màn" form has the same choice under **Bỏ màn khỏi danh sách**.

**A screen that only repeats an approved frame** (same prefab or panel, other text or state, such as Get More Cash beside the approved Insufficient Currency popup) gets no options of its own. Find this in the code before drawing and record `shares_frame_with` in its function list; tell the user in one line and offer to skip it or make a single image. Options of one screen differ in layout or graphics, never only in wording: the check refuses options that are nearly the same picture.

**Screens the user adds** (pictures the survey missed, pasted in chat, put on Figma or in a folder) go into the screen list with `workflow.py add-screen` in the same task as the Figma update, so the next screen form offers them. See [screens the user adds](references/prototype.md#present-the-existing-game-on-figma).

For generation preflight, immediate error recovery, repeated geometry defects and bounded progress checks, read [mockup execution](references/mockup-execution.md). Apply it to first demos, later screens and revisions; preserve the existing image count, approval and production boundaries.

**Chốt demo / Chốt concept** approves the exact current image and automatically starts its configured archive/Figma sync and internal reference preparation. Preserve full-resolution sources and useful close-ups incrementally without a separate sprite request or per-component review. Use them as actual image inputs to later generations/edits. It does not request external PSD/Unity/ZIP delivery or a complete generic production kit. A draft selection, form submission or style reference alone is not demo approval. Follow [stable references and regeneration](references/reuse.md).

1. **Form.** Open the `mockup` form with `--out briefs/mockup/_new.json`. It records the wireframes, UI kit/references/art style, background and one demo count per screen (`options`, 1–5), used for both the first style demo and later screens. Do not ask for a separate concept/generation count. Each uploaded wireframe or link is one screen, listed in `screens` with its `label`, `note` and either `file` or `url`. The kit's existing wireframes come prefilled. Users can submit just links, or combine them with uploads.
   - In prototype mode the same form lists actual project screens in `prototype_screens`. Screenshots are optional prefilled function references; the user selects the scope, without having to supply a separate wireframe. Improve layout during mockup when that path was chosen. Keep all chosen screens queued and start with a representative screen when a style still needs approval.
   - Each linked wireframe has a URL and an optional description with inline image attachments. Open the URL with an available connector or browser and inspect the intended frame. Use the description and its images in that link entry's `field_files.note` under `answers.wireframe.value` to locate the frame or guide the layout. If you cannot open the link, tell the user and continue with the description or other references if they define the screen. Ask for an accessible link or an image if you still need the layout.
   - A screen with an empty `screen` has no name. Name it from its linked frame, description or images, and say which name you gave.
   - Use the submitted wireframe for each screen. If several versions of the same screen are listed, use the one the user explicitly confirmed when it is among those sources. Ask which one only if the choice is still ambiguous.
   - Rename the file to `briefs/mockup/<first screen>.json`. Start with a representative screen for the chosen direction and prioritize other distinct design challenges in the queue.
2. **First demo and style.** Apply the visual direction review in [design decisions](references/design-decisions.md) before the first demo. Select representative screens that cover different design decisions. Use Role A or B. The submitted `options` is the demo count per screen. Pass relevant approved screen/component sources with explicit roles and invariants into generation/edit calls; inspect fidelity and use only supported tool controls. Protect popup parents as [reuse](references/reuse.md) describes. Prototype screenshots describe functions; improve the composition unless an approved wireframe locks it. Follow Style anchor to revise and approve the selected demo, establish the anchor and perform archive/sync/reference preparation in the same task. Reuse saved approvals and sources on resume; the retired `concept_count` is historical, not another count.
3. **Demo action menu.** After each demo approval, show the approved screen's component board and offer **Làm tiếp ở chat mới**, **Làm tiếp demo màn khác**, **Tạo UI kit sprite**, **Dừng tại demo** and **Sửa bảng component**. Choosing any of the first four accepts the board. **Sửa bảng component** collects the corrections in chat, fixes the table on the approved image without regenerating the demo, redraws the board and offers this same menu again, never the Chốt/Sửa demo review. Before showing the menu, record `waiting for demo action menu <screen>` with `state.py step`; a later turn resuming on that step shows the existing board again (`workflow.py components` without `--file` only redraws it) instead of measuring anew. If the user's message already selects one, act on it directly.
   - **Làm tiếp ở chat mới:** the same as **Làm tiếp demo màn khác**, in a fresh chat, so a long chat does not slow down or lose detail. Offer it first after every approved screen. Record `open the next-screens form in a new chat` with `state.py step`, which refreshes `.gui/handoff.json`, then open a new chat with the host's new-chat tool and hand over the kit path and that step. If the host has no such tool, ask the user to open a new chat and type `$mockup`. The new chat reads the handoff and goes straight to step 4: it does not show this menu again and asks nothing about one screen or several.
   - **Làm tiếp demo màn khác:** step 4, in this chat. Keep the first screen's approved style as the anchor.
   - **Tạo UI kit sprite:** step 5. Prepare the requested production kit, reusing the internal masters already built.
   - **Dừng tại demo:** show approved demos and any remaining drafts, save progress, then `state.py done`. Preserve all demo approvals so a later request can resume them. Do not start production or automatically enter export.
4. **More screen demos.** **Làm tiếp demo màn khác** and **Làm tiếp ở chat mới** differ only in where the work goes on: never ask whether to do one screen or several. Unless the user's message already says which screens, or queued briefs remain, open the `full` form straight away; the user ticks one screen or several there. Generate each selected screen's demos and review them one by one. Its screen checkboxes must list actual discovered project screens/briefs/demos and their status, with manual additions; generic catalog suggestions are fallback only. Inherit style, background instructions and `options` without asking again. Choose the form and composition from the screen’s role. Generate coherent demos from fixed approved references, retaining identity/detail and Unity-safe proportions; use existing layers directly where appropriate. Review each complete demo separately. Another screen's approval doesn't approve the rest or replace the first style anchor. Return to step 3.
5. **Requested sprite production.** Record the explicit request and its screen scope in the demo register below. Use only demos already approved for those screens. If any requested screen still lacks approval, finish its demo review first. Plan shared and screen-specific assets from the exact approved demos and `briefs/mockup/components.json`: put each variant on the same sheet as its base, and ask for the same drawing with only its `colors` changed. State the asset list and generation count, then follow Component sheets, Process and Backgrounds and art. Reuse existing kit sprites where they match. Approval to produce sprites for some screens does not automatically include future screens or revised demo versions.
6. **Assemble and compare.** Use each approved demo as its screen layout's `reference` in `keep` mode; preserve its composition, proportions, visual hierarchy, typography and details. Write one production layout per approved demo: the screen's chosen layout file (`mockups/chosen.json`), its only layout, or a new `mockups/<screen>.json` when the screen has no layout. Assembly rewrites that file, so run `uikit.py confirm ui_art/<kit> wireframe` first when the screen's wireframe was not confirmed yet; its layout stays in `mockups/wireframes/`. Assemble the real sprites there, render `preview/mockups/<layout>.png`, compare against the corresponding approved demo and complete QA. A painted demo is a design target; the assembled sprite mockup is the production result. Show both for review. **Sửa chữa tiếp** opens `revise --kind mockups`; apply production fixes against the approved demo. A requested design change returns that screen to demo review before rebuilding affected sprites. When the user accepts a screen's assembled result, run `uikit.py confirm ui_art/<kit> <screen>`; a later edit of its layout undoes the confirmation.
7. **Ask, as a choice, "Export không?"**
   - **Có:** step 8.
   - **Không:** ask "Sửa tiếp không?". If yes, open the `revise` form as in `$wireframe` step 3a, with `--kind mockups`; make the changes, show the result as in step 6, then ask "Export không?" again. If no, `state.py done`.
8. **Export.** Use the same form, format choices and packaging as standalone `$export`. Finish the mockup command with `state.py done`, then `state.py begin export` on the same kit. Enter the flow below with existing screens as the source. Do not force Unity, PNG or a component PSD when it was not selected. Finish the export state when its selected outputs are delivered.

### Demo register and resume

Save `briefs/mockup/demos.json` with the first `style_anchor`, per-screen drafts/current approval, and separate legacy-compatible `internal_sprites` and optional external `sprite_production` scope. Use `workflow.py approve` on actual approvals to maintain exact snapshots, canonical images, compatible screen briefs, folder copies and pending remote sync. The internal component/source registry is `style/reusable_components.json`; its inspection queue does not require pasting crops into later demos. A revision preserves the previous approved version and sources; the new draft remains unapproved until explicitly chốt. State/checkpoint records source roles/invariants, popup parent/effect settings, pending work and remote status so another chat resumes without setup or repeated questions. A missing external production request never blocks internal reference preparation.

## $export

This is a standalone command. It requires neither `$setup` nor completed wireframes/mockups, and it does not run those commands as prerequisites.

1. Resolve or create the session as Which kit describes, then run `state.py ui_art/<kit> begin export`. Respect START/RESUME/CONTINUE and save steps normally.
2. For source images already attached in chat, preserve and prefill them with `delivery.py add-source ui_art/<kit> "<original file>"`, optionally `--screen <screen>`; it copies attachments and ZIP contents into `inputs/` without changing originals. Do not make the user attach them twice. If exporting existing screens, use those directly.
3. Record `waiting for form export --out briefs/export.json` and open the `export` form every time. Keep waiting until SUBMITTED. When no kit screens exist, the form uses supplied images automatically and hides the source question; when both sources are available, let the user choose. It supports multiple simultaneous output choices. PSD choices require an explicit local Photoshop selection; the form checks/configures script execution for that installation immediately and shows readiness or the one-time restart requirement before submission, as [Photoshop configuration](references/photoshop.md#configure-script-execution-in-the-export-form) describes. PNG/UI-kit or Unity-only requests do not require Photoshop configuration.
4. For supplied images, inspect each one, infer a useful screen name when blank, and update its source entry in the export brief. Run `delivery.py prepare ui_art/<kit>` to read each image's own dimensions and allocate layout names. Its NEEDS_RECONSTRUCTION status is a work step: proceed with separation and reconstruction as [Standalone export](references/export.md) describes. Do not create a setup, reinterpret the source as an unapproved style concept, or deliver a screenshot as extracted components.
5. Follow [Standalone export](references/export.md) for reconstruction, background multisize, selected PSD/Unity creation, dynamic Base organization, global resource deduplication and packaging. Existing kit exports enter the same work at validation/reuse, avoiding unnecessary regeneration.
6. Run the checks for the selected outputs, build the delivery and run `state.py done`. In the final reply, list actual files and remaining limits in Vietnamese, report image generation count, and append the suggestions for `$export`.

## Choose the role

The `$mockup` form decides it: **A** when the user gave a UI kit, **B** when not.

### Role A: a UI kit is provided

During demo design, use the provided kit's actual sources and visual direction as references. Direct use of clean matching sprites remains available, but reference-guided regeneration is allowed for coherent demos; preserve the originals and validate identity/detail. A user's explicit instruction to retain a particular asset still applies. External production requests prepare selected deliverables from the same sources:

- **Use the kit first.** For every slot on a screen, pick the kit element that fits its role best, and use the kit to the fullest. Create a new element only when no kit element suits the slot, not merely because a closer match could be drawn. Be flexible, though: the kit rarely covers every case, and a forced misfit is worse than a new element. List each new element with the slot it fills and why no kit element fits, and agree the list and image count before generating.
- **Keep kit names.** Import kit sprites with their original file names recorded, as Existing kit describes. Never set a layout item's `name` for a kit sprite. The PSD and Unity exports then name its layer by the user's own file name, with the same name on every use, so exporting layers from the PSD maps back to one resource instead of duplicates.
- **Every screen gets its own parts.** Check each screen against the per-screen minimum in [references/prompts.md](references/prompts.md). When the kit lacks a screen's specific parts, create them rather than filling the screen with the kit's generic panel and buttons.
- **New elements match the kit.** Use 2 to 4 kit sprites of the same family as the style reference, put the result in the matching family folder, such as a new button in `buttons/`, and name it by the naming rule in Export step 2. Only new elements get new names.
- The kit's own description in the form tells you what it is for and how to use it.

### Role B: no UI kit

1. **Starting point,** from the form:
   - **References:** use every file given, with its note deciding whether it is a reference for **layout** or **art style**, art style when it does not say. Give each the matching role in the Brief.
   - **Description:** use the colors, bright or dark theme, the chosen UI style and its description from [references/catalog.md](references/catalog.md), and the notes. A style typed under Lựa chọn khác uses its `ui_style_description` instead of a catalog entry. Put them into the style guide and every prompt.
   - **References with style answers:** with references, the colors, theme, UI style and notes are optional. What is left empty comes from the references; what is answered overrides them, such as a dark theme over a bright reference. Say in one line what you took from the references and what from the answers.
2. **First demo.** Generate and review the first demo screen as in Style anchor. Use its approved draft as the style anchor. For every later screen, inherit this style and save that screen's own approved demo as its visual `reference` for production in `keep` mode.
3. **More demos.** When the user chooses to continue, generate and review selected screens using the first demo's visual language and fixed approved component references. Check identity and detail independently of output sharpness; preserve popup backdrops directly. Each screen needs its own approval before external production/delivery.
4. **Two layers of components, after the explicit sprite request.** Build the base set first, exactly as [references/ui_kit_standard.md](references/ui_kit_standard.md) lists it: buttons in 6 colors plus special buttons, popup, font, title frames in 6 colors, background and pattern, the common icons, coin and gem in 5 tiers, common shapes, palette, reward frames and loading bars, with the names it gives. Draw the shapes with `shapes` rather than `image_gen`. Use and reuse the base set on every screen. Then build each screen's specific parts from its approved demo, such as tabs, item cards and price tags for a shop, or row icons and toggles for settings. Do not limit other screens to what the first demo showed. Keep the base small and avoid near-duplicates, but never drop a screen's specific parts to save resources. Tell the user the image count per screen.

## Backgrounds and art

During demo review, inspect scene/UI/foreground composition and retain approved full-resolution references and useful component close-ups under [stable references](references/reuse.md). Generate coherent new designs from those sources without making later drafts the sole reference. Preserve an approved popup parent directly and remove unwanted details only in the affected region. Production/export additionally follows [Background separation and multisize](references/backgrounds.md): remove baked UI, reconstruct hidden scenery where required, plan target ratios and inspect clean/background-overlay boards. A crop with baked scenery is not a transparent sprite. Standalone Export retains its selected reconstruction scope.

**Reuse is a preference, not a fixed asset limit.** One or two shared backgrounds or character images are useful when they fit the screens. Judge each against the supplied mockup or approved screen concept; matching the theme or character identity alone is insufficient. If the scene framing, pose, crop or occlusion cannot match with the existing art, plan a suitable variant or regenerate that background/character within the authorized scope and image count. Follow [scene composition and asset fit](references/mockup.md#scene-composition-and-asset-fit) before choosing assets and before delivery. Present each mockup in its best intended state with coherent scenery, subjects and UI.

The form's background answer decides the source:

- **Provided:** use the user's files, one per screen where they say which. A full mockup must first go through separation and reconstruction; an existing clean plate can go straight to multisize planning and checks.
- **Extract demo:** use the demo/reference already supplied, or the files on this option. Resolve its intended screen from the image and notes; ask only if multiple sources remain ambiguous. Preserve the scene identity while cleaning and extending the background.
- **From the kit:** use the kit's own backgrounds and patterns when their composition fits the target screen. A thematically similar background that cannot reproduce the demo's framing or support its subjects does not cover that screen; plan a matching variant or new background and state the image count before generating.
- **Generate:** create new backgrounds in the art style, following the rules below.

The form's background note applies to all of these. Then:

- **Multisize:** use the optional `background_targets` answer and any already supplied device requirements. Otherwise state the working range from `background.default_targets(setup_size)`: base size, 16:9, 20:9 and 4:3 in the setup's orientation. This is a stated test range, not universal device support. Create a profile in `briefs/backgrounds/`, link it with `background_profile` in each affected layout, and run `background.py check` with and without that layout's UI overlay. Show the background identification, clean expanded image and multisize board. Uniform cover must preserve the image proportions; export the full master, its actual dimensions and crop/alignment guidance for Unity. If a protected subject fails or UI hides it, adjust the extension or alignment, separate the subject, or propose variants for the affected aspect ranges. Recheck after background or UI changes.
- **Every screen has a background,** never a flat placeholder color.
  - **Home:** use a crisp scene with scenery and props that fit the game, a suitable background from the UI kit, or an abstract graphic backdrop without a specific setting. Compose the background with quieter areas behind UI controls.
  - **HUD:** generate a gameplay scene image that fits the game's art style, and put it under the HUD.
  - **Popup or overlay panel:** retain the exact approved parent at the correct pre-popup state and dim it directly; blur is optional, only when the design calls for it. Generate only the transparent popup layer. Never regenerate the parent to add a popup, and never accumulate dim/blur from earlier derivatives. See [popup backdrops](references/reuse.md#popups-on-approved-dimmed-screens). For a production layout whose render matches that source, run:

```bash
py -3 <skill>/scripts/uikit.py backdrop ui_art/<kit> <parent_screen> --dim 0.8 --blur 0
```

  This writes `elements/backgrounds/bg_blur_<parent_screen>.png`. Set it as the overlay layout's `background`, adjust dim to the design, and rebuild from the original parent with `--force` when the approved parent changes. Set nonzero blur only when required. For a painted demo process its approved PNG directly instead of substituting an approximate production render. Standalone screens keep normal brightness/sharpness.
- **Characters and items:** reuse kit art when its pose, perspective, scale, visible body extent and intended occlusion fit the target mockup. Otherwise plan a matching variant or new `characters/` or `items/` element while preserving the game's art style and character identity. Never leave a torso cut exposed in open scenery; use the reference's intentional framing/occlusion or artwork with enough body for the visible area. Show an item with its art, not with text or long descriptions.
- Production backgrounds, scenes, characters and items are elements like any other, made with `image_gen` after the production request and listed with their image count before generating. Mark them `"role": "art"` in layouts. Complete painted images are allowed for demo design; final production mockups are assembled from real sprites.

## Existing kit

The supplied UI kit artwork is in `inputs/` after the form, with supported assets from ZIP files already unpacked.

1. **Sheets:** copy each into `sheets/`, write its `.txt` names by viewing it, then slice as in step 4. If the sheet has a painted background or touching elements that the script rejects, report this rather than regenerating, because regenerating would replace the user's art.
2. **Loose sprites:** preview the names, because file names become element names. The original file name is also recorded, and exports name the sprite's layer by it, so renaming here never changes what the user's own files are called. Give button base names no state suffix, such as `btn_yellow`, so states work, using `--map` to rename:

```bash
py -3 <skill>/scripts/uikit.py import ui_art/<kit> "<kit folder>" --prefix buttons
```

Import each family into its own prefix, or use `--map` with lines of `relative/file.png = buttons/btn_yellow`. The files are copied unchanged. PSD, JPG and other formats are skipped and counted, so ask for PNG exports of those if needed.

3. View the kit, list which elements it lacks for the requested screens, and agree the list and image count with the user. Copy 2 to 4 representative sprites or screens into `style/references/`, write `style/style_guide.md` from what you see, and use these as the style anchor in step 3.

## 1. Brief

Everything comes from the forms and explicit chat instructions: the setup, each screen's form and the `full` form. Do not ask again for what they answered. View local references first. Record each source's relevant attributes/regions, what not to borrow, whether it is inspiration, a treatment to preserve or an exact component to use, and which source wins a conflict. Keep UI, gameplay/world appearance, layout and background separate when their authority differs. Use the existing brief/style guide, not another required form. Give each reference one or more roles:

| Role | Decides | Stored in |
|---|---|---|
| **style** | Line work, shapes and materials | `style/references/` |
| **layout** | Approved spatial relationships or exact geometry, according to the user's approval scope | a layout's `reference` |
| **function** | Which controls must exist | `style/function_reference/` |

**Propose a tone** from the gameplay, brief and references, then follow the visual approval step before producing new demos. Reuse the recorded direction when resuming.

This discretion applies to unspecified art direction. A supplied mockup used as the layout/demo target or an approved concept remains the composition standard; do not reinterpret it merely to accommodate shared assets.

Weigh:

- **The game:** its genre, audience and mood, and the colors of its scene. UI must stay readable over that scene and feel part of the same world.
- **The references:** any existing UI's colors and surface treatment, and how well they suit this game.
- **Any kit art being reused:** new art must still sit beside it as one set.

Then use whichever fits best: the game's world, a reference, or a palette you compose from several. Decide the surface treatment too (opaque, translucent or outlined), since a palette alone does not capture it. Record the source and reason in `style/style_guide.md`, and tell the user in one or two lines what you chose and why.

Record the decision so everything stays consistent. Sample an image, using regions to keep out what you do not want, or give composed colors:

```bash
py -3 <skill>/scripts/uikit.py palette ui_art/<kit> <image> --region 0,0,240,120 --region 700,0,864,300
```
```bash
py -3 <skill>/scripts/uikit.py palette ui_art/<kit> --hex "#112233,#445566"
```

View `preview/palette.png`, and use tighter regions if it picked up colors you did not intend. Use only these colors in sheet prompts, layout backgrounds and text. Once sprites exist, change the palette only when the tone is deliberately changed, because existing sprites will not follow it and must be regenerated.

When extending a kit the user owns or says is licensed for this, match it closely. Otherwise, match the general art direction of a third-party kit without reproducing its elements one for one. If the user wants an exact copy of a purchased kit, say that its license decides this.

After the explicit sprite-production request, plan the element list from all approved demos in scope using [references/prompts.md](references/prompts.md), name every new element by [references/ui_kit_standard.md](references/ui_kit_standard.md), split it into sheets, then tell the user the plan and image count. Plan it in two layers:

- **Base:** shared by every screen, such as the font, main buttons, panel, bars and frames. Keep this layer small and reuse it everywhere.
- **Screen-specific:** for each screen, the parts that show what the screen is for, taken from its screen concept and the per-screen minimum in [references/prompts.md](references/prompts.md). Every screen gets its own, so no screen is only a base panel, a button and text.

Keeping resources few applies to the base layer and to near-duplicates, never to the screen-specific layer. Reuse a screen-specific part on another screen only when it does the same job there, such as one close button for every popup.

## 2. Style anchor

Create the approved number of demos of a representative screen. Before drawing any screen (first demo, later screens and full redos), list what each element does as [function list](references/mockup.md#function-list-before-drawing) describes and save it with `demo_check.py functions`; draw each element as its `control` (a game-mode choice is a choice list, never big tabs). The role comes from what the code does when it is pressed, not its look in Unity: the Unity UI is unfinished, so take its functions and data, never its layout or how it shows things, and rearrange the UX where the logic calls for it. Each interactive element records `evidence` from the code, how the old UI shows it and whether that misleads; the list carries a 2–4 line `ux_review`, which you say to the user before showing the options. Every draft declares `drawn_as` for each interactive element, and the check refuses one drawn against its role, as [roles of the controls](references/mockup.md#roles-of-the-controls) describes. Read the logic of the whole flow before drawing any of its screens: the screens of a flow share one role table (`flow`, `flow_logic`); the display `cases` (locked, owned, MAX…) and the real item `count` of each list come from the game data, and a list with more items than fit shows that it scrolls. When a flow's roles change, redo every approved screen `functions` lists under `redo`, after telling the user once. Start from the approved screen built most like this one (`layout_from`, parts marked `layout_like`), and choose the layout on the `representative_case` before drawing the other cases, each once. Rules the user locked hold for the whole kit and every draft answers each one in `visual.locks.rules`. `workflow.py question` refuses to ask while a draft of this run is unchecked (`NOT_CHECKED`); keep intermediate pictures in `style/concepts/work/`. Use an approved wireframe when present; prototype screenshots only establish functions and states. The [screen concept prompt](references/prompts.md) establishes new art/style or guides regeneration from fixed approved sources under [reuse](references/reuse.md). Select English copy using the mockup-copy rules and the chosen background source. Supply actual references and explicit invariants; preserve the original parent behind popups.

1. **Select a draft.** Save the concept images in `style/concepts/` with distinct names such as `home__concept_1.png`. Self-check every image before showing it, as [self-check](references/mockup.md#self-check-before-showing-a-demo) describes, then show them. If there is more than one, ask which to refine. With one concept, use it as the draft. Record the draft's path in the command step and enter review.
2. **Review the current draft.** Show the draft image alone, only after its self-check passed (`demo_check.py status` prints PASS; never show one with UNCHECKED, FAIL or STALE), and offer **Sửa demo**, **Chốt demo**, **Chốt ảnh tôi tự sửa** and **Tách lớp để tự sửa**. Make no component table or board for a draft and ask nothing about components while it is under revision. Also accept the earlier labels **Sửa concept / Chốt concept**. On **Sửa demo** for this one draft, do not open a form. Record `waiting for demo change in chat <draft_stem>` with `state.py step`, ask in chat "Bạn muốn sửa gì ở demo này? Có thể gõ ý sửa và dán ảnh minh họa." and wait for the reply. When a later turn resumes on that step, the user's next message is the change. Save it with `ask.py revise ui_art/<kit> --kind concepts --screens <draft_stem> --out briefs/mockup/concept_revisions/<draft_stem>.json --chat "<the user's words>"`: pass their message verbatim, never a summary; the record keeps it as `quote`. Add `--attach <image>...` for each image they gave in chat. If a pasted image cannot be saved to a file, say so and open the `revise` form for this draft instead, so no image is lost. The command writes the same record as the form. When several drafts need changes at once, open `revise` with those stems in `--screens` instead; the form collects changes and optional reference images per draft. On `SUBMITTED`, view the reference images and apply the edits to the draft while keeping the confirmed wireframe layout. Change only what the user named; a request about some parts never restyles the rest. A screenshot they send to show a style is rebuilt clean, never pasted in. Make the revision as local patches on the screen's best base, as [best base](references/mockup.md#best-base-and-local-edits) describes: regenerate only the changed regions and paste them onto the base; never regenerate the whole screen from the previous revision. Save the revised image under a new name, self-check it with `--base`, fix every failure, record its path, show it, and repeat this review step. The check wants evidence: `asked` lists each thing the user asked, every ask has a changed region with its `result`, and no region slides back to an older draft unasked. Say what changed for each ask only from a check that passed; never report an ask as done without it. A file the user gave to use (a background, an icon, an image they edited) is composited as it is and listed in `provided`, never redrawn; from a screenshot take only the part they named. A part they want "like" an approved one or a sample is copied from it and marked `like`, with nothing added. When the background changes, rebuild the text and shapes from clean components on the new background; never cut the UI off the old one. List the plate surfaces in `plates`: one plate on every panel and row makes the screen monotonous. A state (active, locked, MAX, selected) keeps one look on every draft of every screen; when the user changes it, record the new look with `demo_check.py looks` and redo every draft that shows it. See [what the user sends](references/mockup.md#what-the-user-sends-and-what-was-locked).
   - **Tách lớp để tự sửa:** export the draft as two PNGs on the full canvas, the UI alone on transparent and the background with its characters, both without any dim layer, and save them with `demo_check.py layers` as [layers for hand editing](references/mockup.md#layers-for-hand-editing) describes. Give both paths, record `waiting for edited layers <draft_stem>` with `state.py step` and wait for the image the user sends back; use it as it is and return to this review step. If their message already asks for the layers, act on it directly.
   - **Chốt ảnh tôi tự sửa:** ask in chat for the image the user edited themselves (pasted or a path). Save it into `style/concepts/<screen>__user_edit_<n>.png` byte for byte, never re-encoded or resized; it must be PNG, otherwise ask for the PNG. Run `workflow.py approve` with that file and the user's words as evidence, then continue with step 3. Their image is the approved demo as it is: do not self-check, fix or regenerate it. If their message already gives the image with "chốt", act on it directly.
3. **Finalize and preserve exact sources.** Run `workflow.py approve` for the exact image. Save the rules the user locked while revising this screen with `demo_check.py locks`, as [locked rules](references/mockup.md#what-the-user-sends-and-what-was-locked) describes. Then, once, name the approved demo's components and their colour variants as [components and variants](references/mockup.md#components-and-variants) describes, measuring every box on `style/concepts/<screen>__approved.png`, and run `workflow.py components`. Group by job first (panel frame, list row, top-bar plate, navigation button, call-to-action button, small control), then by build inside a job; one job with one build is one base component, each use a placement with a `label`, sizes covered by `stretchable`, colours and states by variants. Neither split one build per use nor merge different jobs or builds: a solid button is never a variant of an outlined panel, and radio dots, checkboxes, toggles and + buttons are their own components with state variants. The command refuses a table that splits or merges wrongly (`SAME_SHAPE`, `VARIANT_STRUCTURE`, `MISSING_CONTROL`). On `UNSURE_SAME_SHAPE`, when the build is not clear, show its candidates picture and ask one short question instead of guessing. Its output lists `suggested_variants`: boxes drawn with the same frame in another colour. Look at each pair and every other repeated shape on the demo yourself: a frame reused in another colour, also after 9-slice to another width, is a variant of the base (for example the red bottom buttons of the frame around a "+" button). Put each into the table with `variant_of` and its `colors` and run `workflow.py components` again, before the board is shown; the user should not have to name them. The board `preview/components/<screen>.png` is shown with the demo action menu, not as a separate question. Then execute/verify its configured Figma update and prepare internal references as [prototype workflow](references/prototype.md#on-demo-approval) and [stable references](references/reuse.md) describe. Write the first style guide with palette, materials, corners, borders, lighting, icons, typography and resizing constraints. Later approvals preserve the first anchor and prior source history; only approved design changes update the corresponding standard. Return to the demo action menu; no external delivery is implied. A draft without explicit approval stays in review.

**Screen demos.** Generate only the selected screens, using the first anchor for visual language and original approved sources for recurring component identity. Each screen gets its own functional layout; prefer localized edits for sound compositions and direct operations for protected popup backdrops. Write each screen's function list before drawing it and self-check every result before showing it, as in Style anchor. Every later screen and state inherits the locked rules (`demo_check.py locks <kit> --screen <screen>`) and copies shared parts, such as the top bar, BACK, currency and the + button, from the locked screens unchanged. Save versioned results as `style/concepts/<screen>__concept_<n>.png`, compare with fixed sources at equal visible size and detail zoom, and review each screen separately. A shared pattern does not share approval. Requested production assemblies additionally compare against their exact approved demo and resolve `DETAIL_GAP` before delivery.

An existing kit supplies style, image references and usable sprites. Demo generation is not bound to cut-and-paste; requested production assemblies still use real sprites. Each complete screen needs its own approval before external production/delivery. Standalone Export follows its supplied-image workflow.

## 3. Component sheets

For either role, approved demos automatically supply stable internal references and optional reusable sprites. Demo generation may redraw components from those fixed references; it does not require sheets after every approval. A complete external production kit is built only for the requested scope, using usable source sprites or faithful reconstruction against the approved demo. Respect the agreed image count and avoid unnecessary regeneration of suitable production assets.

Generate one `image_gen` call per sheet using the templates in [references/prompts.md](references/prompts.md), attaching the style anchor as a style reference every time. Save each as `sheets/<sheet>.png`.

Plan the [base components](references/ui_kit_standard.md) before building screen-specific parts. Use one canonical, upright icon for any set of variants that can be flipped or rotated from the same artwork. List the base sprite once and reuse it with a transform in the game. Keep distinct art for different meanings or states. Put each loading bar fill and track on the same sheet so `slice` can align their canvases.

Write `sheets/<sheet>.txt` with one element name per line, left to right and top to bottom, such as `buttons/btn_yellow`. Names use lowercase letters, digits and underscores, with `/` for folders.

Check each sheet by eye before slicing. Regenerate it if elements overlap, contain unintended text, drift from the anchor, or are missing. Planned English lettering artwork is intentional; follow the typography rules rather than deleting or replacing it with generic text.

## 4. Process

Slice each sheet:

```bash
py -3 <skill>/scripts/uikit.py slice ui_art/<kit> sheets/<sheet>.png --canonical-icons
```

The script reads real alpha when present, otherwise it keys out a flat background. It trims sprites to their visible bounds and adds only the transparent padding needed for width and height to be multiples of four. It preserves the standard reward frame size and gives loading bar pairs on the same sheet a shared canvas. Use `--canonical-icons` for newly generated sheets and omit it when importing existing kit artwork. Handle its failures this way:

| Result | Action |
|---|---|
| `BACKGROUND_NOT_FLAT` | The sheet has a painted or fake checkerboard background. Regenerate on the flat key color. |
| `COUNT_MISMATCH` | Open the labeled sheet in `preview/`. Fix `--gap` if parts split or merged, fix the `.txt` if the list is wrong, or regenerate. |
| `DUPLICATE_ICON` | Keep the canonical icon in the plan and reuse it for the equivalent directions. |

Apply [Unity proportions and 9-slice](references/reuse.md#unity-proportions-and-9-slice): default scale `(1, 1, 1)`, uniform enlargement/reduction when needed, then slice only along permitted axes. Keep corners/border thickness at the selected visual scale, separate labels/icons from stretchable bodies, and inspect actual minimum/maximum sizes. Set borders for slice-safe elements, then derive disabled button sprites:

```bash
py -3 <skill>/scripts/uikit.py nineslice ui_art/<kit> --match "popups/*" --match "buttons/btn_*"
```
```bash
py -3 <skill>/scripts/uikit.py nineslice ui_art/<kit> --match "bars/*" --axis horizontal
```
```bash
py -3 <skill>/scripts/uikit.py states ui_art/<kit> --match "buttons/btn_*"
```

Use the normal button sprite for press feedback in the game. Generate a separate state only when it needs different artwork, such as a locked button with a padlock.

## Compare with references

During sprite production, run this whenever new production art and references exist, including after **the first sheet and before generating the rest**, so style drift costs one image instead of a whole kit:

```bash
py -3 <skill>/scripts/uikit.py compare ui_art/<kit>
```

It compares each new element with the recorded `style/palette.json`, or without one, with `style/style_anchor.png`, `style/references/` and any imported sprites, on palette fit, lightness and saturation, then writes `compare_report.json` and `preview/compare.png`, which shows references and palette beside the elements with flagged ones in red. Derived states and disabled elements are skipped. Add `--ref <image>` for another reference and `--match "icons/*"` to narrow it.

The numbers are only a screening aid and cannot judge shape, border style, material or lighting. **Always view `preview/compare.png`** and judge those yourself. A flag can be correct art, such as a red danger button in a kit with no red, so explain such cases rather than regenerating. A clean result does not prove the style matches.

## Mockup

Build mockups from the kit's real sprites, so the user can judge how the set works together. Run 9-slice first, so panels and buttons stretch correctly.

**Layout.** Distinguish function screenshots from approved layout targets. A prototype screenshot does not impose `keep`: rethink hierarchy, grouping and composition in the approved style, either during mockup or in optional prior wireframes. Explicitly approved wireframes/concepts do impose `keep` within their approved scope. Preserve required functions and flag gameplay changes separately. Demo options may be generated from fixed approved references with identity/detail checks. Production layouts use real sprites, uniform scaling and permitted 9-slice axes without distortion. Follow [layout format](references/mockup.md).

**Count.** The form's `options` is the number of demo options per screen, not of assembled layouts. Production assembles one layout per approved demo. Tell the user the total before rendering, which `--plan` prints:

```bash
py -3 <skill>/scripts/uikit.py mockup ui_art/<kit> --plan
```
```bash
py -3 <skill>/scripts/uikit.py mockup ui_art/<kit> --screen <screen>
```

When there is a reference, view it, measure positions in its pixels, and set `reference`. Convert a reference of another size with `resize-layout`, which scales without distortion and reports empty margins; tell the user about them.

**Text.** Apply the [mockup copy rules](references/mockup.md#mockup-copy) and [typography rules](references/fonts.md) to the concept and assembled screen. Keep ordinary English copy editable where its appearance is supported; prioritize faithful English PNG artwork for decorated titles, signs and emblems. Do not impose live text on stylized lettering or render a duplicate label over its PNG. Match text FX and place the glyphs in the measured main face, excluding shadows and decorative peaks.

**Font.** Respect explicitly required fonts; otherwise compare kit/local/source candidates against each role in the approved demo following [references/fonts.md](references/fonts.md). Reuse a kit font when it fits, not merely because it exists or sorts first. Bind the actual selected file/weight, report close substitutions honestly and inspect them in the rendered screen. Do not default every role to Lilita One. A missing-font warning must be resolved or reported, and a successful glyph check alone does not establish a visual match.

**Richness.** `PLAIN_SCREEN` counts screen-specific elements/text versus art; `DETAIL_GAP` compares visual detail against the concept. Investigate these signals against the brief and approved source: restore missing meaningful details, but do not add ribbons, icons or ornaments just to satisfy a score. A deliberately simple screen or shared popup may be correct. Record that rationale in the review; fidelity loss in production still needs repair. These metrics do not establish hierarchy, meaning or design quality.

View each image in `preview/mockups/`, plus `<screen>_variants.png` and `<screen>_vs_reference.png` when present. Apply [scene composition and asset fit](references/mockup.md#scene-composition-and-asset-fit) to the full composite, not just individual sprites. Fix crowding, overlaps, wrong sizes and script warnings by editing the layout, which costs no quota, and render again. If a sprite cannot fit its role without distorting the target composition, replace or regenerate it within the approved scope/count; seek approval only for work beyond that authorization. Check stretched sprites closely, especially at small sizes. If one looks bad, adjust `border_scale` or the size, draw bars with `fill`, and report what cannot be fixed by layout.

`image_gen` can establish the first demo and generate later demos/revisions from fixed approved screen/component references under [reuse](references/reuse.md). Localized revisions retain unrelated layers where available; popup parents are preserved by direct dim/blur and only the popup is generated. Final production mockups use real sprites and backgrounds; never substitute a painted whole-screen image for the requested production assembly.

## 5. Check

For each scene background, run the profile checks in [Background separation and multisize](references/backgrounds.md) and inspect the clean and UI-overlay boards. Geometric PASS does not prove clean reconstruction, scene composition or visibility behind UI. Keep the exported QA current with the image, profile and layout; profile-based exports stop on stale or failed geometry checks.

Before showing a result, complete the [full-composite visual review](references/mockup.md#scene-composition-and-asset-fit): exposed body cuts, unintended floating props and mismatched scene/UI relationships are quality faults even when every individual asset is attractive and scripts pass. Repair them within the existing generation limits before delivery, or report the unresolved fault rather than presenting it as finished.

```bash
py -3 <skill>/scripts/uikit.py qa ui_art/<kit>
```

Run this before showing an assembled sprite mockup result. Demo-only reviews use visual inspection of the complete demo and do not require sprite production or this production QA. View `preview/contact_sheet.png`, `preview/compare.png`, `preview/mockups/` and the images in `preview/nineslice/`. Check the sprite canvases and resolve duplicate directional icons in the new kit before delivery. Fix what the reports and your own eyes find, regenerating a given sheet at most twice. After that, stop and report the problem instead of spending more of the user's quota.

A `needs_review` 9-slice means no stretchable band was found. Regenerate that element with a plainer center, or tell the user it needs manual border work. Never report it as ready. A large-border warning means the corners take most of the sprite, so it only looks right near its original size. Keep it at that size or regenerate it with smaller corners.

## Export

From `$export` or `$mockup` step 8, export only what the shared form selected. Follow [Standalone export and delivery](references/export.md). Apply the same Photoshop rules to standalone UI element and component PSD requests, using their approved references.

- **PSD.** Follow [Photoshop source and export](references/photoshop.md) before building any PSD. For standalone PSD requests too, list local installs with `scripts/photoshop.py` and require a user choice before building; save the selected `photoshop` object in `briefs/export.json`. Use that installation for screen PSDs, component masters, edits and verification. `uikit.py psd` reads this choice and stops if it is missing or invalid; reopen the export form to choose again. Never fall back to generic `Photoshop.Application` or another installed version. Rebuild reusable UI with native shape layers and layer effects, and match the approved demo at least 95%. Keep complex icon, decor, illustration and VFX artwork as clean, full-resolution embedded Smart Objects. Keep ordinary interface copy live where supported; preserve decorated lettering as artwork/Smart Objects and export its composed PNG, following the typography rules. Use [shape recipes](references/recipes.md) for supported native constructions and finish other details in Photoshop.
- **Component master.** Only when `components_psd` was selected, create a separate `export/psd/components.psd` with each component at its optimized sprite size. Verify 9-slice at the sizes in which it will be used. Deliver it with any independently selected screen PSDs in `export/psd/<layout>.psd`.
- **UI kit and demos.** `ui_kit` is one combined selection. `delivery.py build` writes selected sprites/fonts and freshly assembled demo PNGs to `export/delivery/UI/`. Shared resources go under dynamic `Base/<actual family>/` folders; screen-specific resources go under their screen folder, with completed images in `demo/`. Create no empty or fixed category skeleton and export each identical resource only once. The low-level `uikit.py export --png-only` remains a rendering helper, not a separate form choice.
- **Layouts.** Pass each layout selected in `briefs/export.json` with `--layout` to `uikit.py psd`, `unity` and `export`. Without `--layout` they take only screens with one chosen variant that were confirmed, and stop with `NOT_CHOSEN` or `NOT_CONFIRMED`. Never run `choose` or `confirm` to get past that: tell the user which screens are undecided and let them pick in the export form or in `$mockup`.
- **Unity.** Only when `unity` was selected, `uikit.py unity` writes `export/unity/<layout>.json` with the hierarchy, inferred anchors, parent-relative positions, sizes, sprites, 9-slice borders, text, font and links. Identify anchors that need adjustment. This is an assembly guide for Unity.
- **ZIP/report.** `zip` adds an archive and user-facing report containing only the selected delivery files and necessary dependencies. It must accompany another output choice. Internal QA reports are working data, not an implicit request for every export format.
- **Delivery.** Check the saved PSDs and actual Photoshop renders. Use `export/psd_report.json` as the script's report, and account for any native Photoshop edits made afterward. List delivered files, verified fidelity and remaining warnings, including missing fonts and failed effects. Report the number of images generated.
