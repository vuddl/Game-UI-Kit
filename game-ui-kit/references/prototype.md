# Prototype, project continuity and Figma delivery

Use this branch when a game already runs or a project provides a real screen inventory. Keep the existing Setup, wireframe, full, mockup, revise and Export forms. Do not replace them with a separate dashboard. The six user commands remain unchanged; helpers below are internal operations.

## Resolve the project before Setup

### Workspace boundaries

Treat the source game project as read-only during design work. Creating UI artwork, changing a wireframe/flow proposal, approving a demo or exporting Unity data does not authorize changing the game's structure, logic, runtime flow, scenes/prefabs or adding/importing resources. Only a direct request to change the source project permits the specified edit. Commit/push requires its own explicit scope; a design command never implies it.

Resolve an external design workspace before invoking a writing helper or opening a form. Keep kit files, `.active`, survey/capture data, temporary files, exports and handoff outside the source project. The project's registry under `$CODEX_HOME/game-ui-kit/` can point to that external kit. Examples using `ui_art/<kit>` refer to this external workspace. Inspect helper inputs and configured delivery destinations before writing; do not use a source-repo destination merely because it was the cwd or a legacy default. If a registered kit lives inside the game repo, read it for continuity and use an external working copy; leave the original untouched. Do not move/delete existing source data to enforce this rule.

Observed flows and proposed design flows stay separate. Changes to `current_transitions`, source code or Unity navigation are not an automatic consequence of editing `proposed_transitions`. When a direct source edit is requested, implement only that edit without inferring permission for other resources or Git operations.

Read applicable project instructions. Before creating a new kit or asking the user to run Setup, look for `ui_art/.active`, existing setup/briefs and `.gui/handoff.json`. A kit may live outside the engine repo. Run:

```text
py -3 <skill>/scripts/workflow.py resolve <project-path>
```

The project registry maps a project path to its actual kit and is populated when Setup is submitted. Reuse that kit across chats. Missing state in a new working directory is not proof the project has no setup. If several plausible existing kits remain, ask which to use; do not silently start again. Do not store project-specific paths or Figma IDs in the global skill.

## Setup and the three destinations

The existing Setup form now asks input mode (idea / wireframe / playable prototype). Prefill observed size, genre and gameplay plus choices already made in chat; preserve user edits. For prototype mode collect:

Before opening Setup for a known prototype, inspect its configuration/gameplay and save `briefs/prototype_facts.json` with `project_path`, `size: [width, height]`, `game_type`, optional `game_type_description`, `gameplay` and `evidence` describing the inspected source. Use actual observed facts, not the project name as a genre guess. The form automatically reads these facts or the registered project's saved setup when prototype mode is selected, and refreshes after its project path changes. Unity PlayerSettings supply a size fallback. Preserve manual edits and drafts; show unresolved fields clearly rather than inventing values. For other engines, write the same facts from their settings/runtime before opening the form.

- `project_path`: the actual playable project; inspect how to run it rather than guessing an engine.
- `figma_url`: **one Figma file for the whole project**, with editable access. It receives captured screenshots, gameplay/flows, session-approved demos and final exported demos in distinct sections. Never ask for a second file URL merely to move to another phase.
- `approved_demo_folder`: **Folder lưu demo chốt trong phiên**. When the user approves a demo, archive that exact selected PNG here and sync its existing screen entry on Figma.
- `exported_demo_folder`: **Folder chứa demo chốt được xuất khi xuất file**. It contains the final demo images produced at Export. It is both the export-image destination and the source for the separate final-demo section. Include descendants; do not confuse it with session approvals.
- `layout_workflow`: improve layout during mockup, or review flow/wireframes first. A request to go directly to mockup selects the former; do not ask again or impose a wireframe gate.

Require missing prototype destinations clearly, explain each field and reuse them later. Folder paths are local directory paths, not web URLs. The two folders must differ. Setup grants the configured save/sync operations when the corresponding images are approved/exported, not arbitrary changes elsewhere. When continuing a legacy project, inspect its saved settings and established mappings, and prefill missing fields before asking only for unresolved information. Standalone Export remains usable without Setup or Figma.

## Survey and capture

Discover available engine MCP, playable builds or computer-use tools. Use the relevant skill for the actual engine/tool. No hard dependency on Unity MCP is assumed. Play the requested scope and inspect source to find states that are easy to miss. Do not claim play/capture from source reading alone. A whole-game survey begins at startup/Loading; a selected slice only covers its declared scope.

Save original PNGs under `captures/<screen>/<case>.png`, grouped by screen. Record cases, steps, prerequisites, images and whether they were reached by play or a runtime trigger. Source-only, blocked and unchecked cases remain explicit; do not invent images or claim complete coverage from file counts. Do not silently change game logic, persistent user progress or missing features just to obtain a screenshot. Prefer a separate available test profile; explain a concrete blocker when project changes would be required.

**List the screens from the project before playing.** Playing only reaches what the menus show; equipment upgrades, previews, each mode's scoreboard and win effects were missed that way. Run:

```text
py -3 <skill>/scripts/workflow.py screen-sources <kit> [--source <project>]
```

It reads the project only and writes `briefs/screen_sources.json`: the scenes enabled in the build and every script, prefab or layout inside a UI folder (UI, HUD, InGame, Lobby, Result, Shop, Popup, Screens and the like), outside plugins and third-party code. Read them and place each file: in the `sources` of the screen it builds (file paths or patterns such as `Assets/Prefabs/UI/InGame/Top*Container.prefab`; a pattern ending in `/` covers a folder), or in `not_screens` with a reason (`{"pattern": "Assets/Scripts/Game/UI/Framework/", "reason": "khung UI dùng chung, không phải màn"}`). A screen found only this way gets its own entry and cases. For each screen, also list the states its code has: locked, max level, upgrade, preview, empty, each game mode's HUD and scoreboard, victory and defeat effects.

Then check what is left:

```text
py -3 <skill>/scripts/workflow.py coverage <kit>
```

It lists the UI files placed nowhere, screens and cases neither captured nor explained, and pictures listed but missing. Capture them, or give each case a `reason` (hidden mode, needs purchase, crashes on open), until it prints COMPLETE. `state.py done` refuses to finish a prototype setup before that (`SURVEY_GAPS`). Show the user its short summary: captured screens and pictures, and `not_captured` with reasons.

Compare the feature and mode inventory with captured cases before visual exploration. Capture the visible locked state and resulting tooltip, dialog or navigation on attempted interaction (or note no response). Use available dev-provided debug controls, unlocked builds/saves or Unity Editor test settings to enter gated modes without replaying the whole progression. Capture the required screens and situations after unlock. Prefer images that show multiple genuine coexisting states and add captures for distinct responses or missing states. Report remaining gaps explicitly.

Maintain `briefs/project_screens.json` (merge discoveries, don't discard existing cases):

```json
{
  "scope": "Selected playable flow",
  "screens": [
    {
      "screen": "lobby", "label": "Lobby", "group": "Startup",
      "function": "Vào các chế độ và quản lý trang bị người chơi",
      "cases": [
        {"case": "default", "status": "captured", "method": "played",
         "steps": ["Mở game", "Đóng popup đầu tiên"], "path": "captures/lobby/default.png"}
      ],
      "layout_decision": "during_mockup"
    }
  ],
  "current_transitions": [],
  "proposed_transitions": []
}
```

This is a schema example, not observed game content. Cases use `captured`, `source-only`, `blocked` or `not-checked`; add a reason when not captured. Keep the catalog's `current_transitions` as evidence and proposals separately. An existing project's own screen list can be normalized with `workflow.py catalog <kit> --file <inventory.json>`; retain its names, groups and distinct screen IDs. The form combines project inventory, briefs and approved demos; real entries replace generic suggestions. Keep checkbox selection, descriptions, per-screen attachments and manual additions. Show each screen as chưa làm / đang sửa / đã chốt. Discover the list before opening a screen-selection form.

## Present the existing game on Figma

Use the configured file, inspect existing sections/mappings and read the relevant Figma skill before required tool calls. Reuse an existing project page if suitable. Put a concise genre/gameplay/core-loop/progression description at the top, based on observed facts; label inferences. Group original screenshots by actual mode/flow with editable captions and transition arrows labeled by action/condition. Keep detailed state lookup and add navigation when scale warrants it. Preserve screenshot pixels/copy/aspect ratio. Not every project has AS92's modes or seven groups.

Use separate sections for **UI hiện tại**, optional **Luồng/bố cục đề xuất**, **Demo chốt trong phiên**, and **Demo bản cuối sau Export**. References to section/page/image/card node IDs belong in `briefs/project_sync.json`, not in this skill. For a new file section inspect the file first and match its organization; never overwrite another project's section.

**Build the file so comments stay on their screen.** Figma pins a comment to a top-level frame, and a pinned comment moves with that frame; it does not attach to frames nested inside another frame, and cutting and pasting a layer disconnects its comments. So:
- Each screen is its own frame, placed directly on the page or inside a section, never inside another frame. The image fills that frame; the screen's name and caption sit inside the same frame.
- Group screens with sections, never with a large wrapper frame.
- To reorder or add screens, move whole frames (set their position or parent). Never cut and paste a screen frame.
- To update an approved screen, replace the image fill in its existing frame. Never delete the frame and make a new one: its comments would be lost.
- Keep the gaps between screens small (about 40–80 px), so a comment dropped beside a screen still lands on a frame.
- Inside a section, lay screens out by the game's flow, related screens together, at most three in a row.

**Read the sync back before recording it.** After updating Figma, read the section back and write its frames as Figma has them now (`id`, `key`, `group`, `x`, `y`, `w`, `h`, `parent_type`, and `keep` with a reason for an old card left on purpose), then run:

```text
py -3 <skill>/scripts/workflow.py figma-check <kit> --file <layout.json>
```

It fails on a screen with no card or two, a card of a screen that was replaced, more than three screens in a row, or a row that wraps before three while the next screen is in the same group. Remove a replaced card only for a screen replaced entirely, and ask the user first when it has comments. Then export each screen's image back from Figma and pass it to `mark-synced --exported`: it is compared with the approved image and refused when Figma still shows an older one (`FIGMA_STALE`), or when the last `figma-check` did not pass with that frame (`FIGMA_LAYOUT`). Save those exports as `preview/figma/<key>__figma.png`.

A file made before this rule keeps its screens nested in a wrapper frame, and the check would fail on them at every sync. Ask the user once whether to convert it now (see below). If they would rather not, record their answer and the ids of the old nested cards:

```text
py -3 <skill>/scripts/workflow.py figma-legacy <kit> --frames <old card ids>... --evidence "<their words>"
```

From then on `figma-check` leaves those cards out and checks only the new frames; say once in the sync report that the old part is exempt by their choice, and do not ask again.

Tell people who comment nothing special: a comment placed on a screen stays on it. After every sync, read back each screen frame's parent: it must be the page or a section. `mark-synced` takes it as `--parent-type` and refuses `FRAME` or `GROUP` (`NESTED_FRAME`).

**Converting an older file** that keeps screens inside one wrapper frame is a separate step, run only when the user agrees to it. Move each screen image out into a frame of its own at the same canvas position, inside a section that replaces the wrapper, and move its caption into that frame; reparent rather than cut and paste. Comments made before cannot be moved for others: the Figma API only creates and deletes comments, and only their author can delete one. Old comments stay pinned to the wrapper frame or where they were placed. Tell the user before converting that each old comment has to be dragged by hand onto its screen once, list how many there are when the connector can read them, and keep the wrapper (empty) until they have done so.

Before creating/updating a section, inspect the current page's actual canvas background (including a theme-bound background's resolved color), rather than inferring it from screenshots or the game art's theme. Use a corresponding light/dark section surface with readable text, cards and arrows to avoid a glaring color contrast. Recheck on later syncs; do not change the user's canvas background. If it cannot be read, use nearby existing sections as the visual reference and report that limitation.

Use English for every screen name/title/label in the inventory, forms and Figma cards; write descriptions, captions, notes, gameplay explanations and transition-action explanations in Vietnamese. Translate legacy display labels when presenting/syncing them, while retaining stable screen IDs/node mappings and original captured screenshot pixels/copy. These Vietnamese annotations are outside the generated game UI, whose visible copy remains English.

**Screens the user adds.** When the user adds screen pictures the survey missed, by pasting them, putting them on Figma or dropping them in a folder, record each one in the kit's screen list right away, in the same task as the Figma update:

```text
py -3 <skill>/scripts/workflow.py add-screen <kit> --screen <id> --label "English name" --group "<flow>" --image <picture> [--case <state>] [--function "<what it does>"]
py -3 <skill>/scripts/workflow.py add-screen <kit> --screen <id> --node-id <card node> --url "<verified link>"
```

The first copies the picture's bytes to `captures/<id>/<case>.png` and adds or updates the screen in `briefs/project_screens.json`, which every screen form lists. The second records its card on Figma after the card is checked. A picture the user put on Figma only is exported from there first. Before a screen form opens, `ask.py` adds every `captures/<id>/` folder the list does not know yet, and an open form picks up new screens within 15 seconds while keeping what the user typed. Still run `add-screen` with the real name, group and function: the automatic entry only has the folder name.

## Layout and mockup

Prototype screenshots determine required functions, data and states, not a locked composition or art style. Design anew using the approved screens' palette, materials, lettering, icon language and reusable masters. Improve grouping, hierarchy and placement while retaining functionality. Discuss gameplay/unlock-rule changes or added/removed features separately.

- **Before mockup:** present only necessary flow/layout changes for review. Store the user's approval and approved wireframe. Stable screens can keep their layout.
- **During mockup:** make the new layout in the demo itself and briefly state meaningful changes. The user reviews layout and appearance together. Do not demand an extra wireframe approval.

An explicitly approved wireframe or demo locks only its approved scope. Record whether approval fixes grouping/regions/transitions or exact geometry; placeholder containers are not automatically final artwork. Exact approved demo composition still governs production assembly. A style anchor does not force every new screen to use the first screen's layout. Apply [fixed-reference regeneration, popup preservation and Unity resizing](reuse.md); exact sprite pasting is optional unless the user specifically requests it.

## On demo approval

Only the user's explicit approval of the exact current image counts; selecting a draft to refine is not approval. In the same task, save and sync without asking for destination permission again:

Record what is approved: layout, appearance, tab/content and the static states actually shown. Keep this distinct from runtime/device validation. In the existing style guide/handoff, identify the current authoritative source for UI, background/pattern, layout and components, with the user's decision and any superseded scope; approval history, the first anchor and the newest file are not interchangeable. A user-edited reference governs its explicitly changed parts before final demo approval, while unaffected references remain in force. Approval does not permit edits/imports/Git in the source game project.

```text
py -3 <skill>/scripts/workflow.py approve <kit> --screen <stable-id> --label "Screen name" --group "Flow" --image "<exact-approved.png>" --evidence "User approval message" [--filename existing-name.png]
```

This copies bytes to an immutable snapshot, canonical image and the configured session folder; it updates the demo register/screen brief, queues reusable-component inspection and marks Figma pending. It does not generate artwork or silently mark a queue item remotely synced. Existing project filenames/mappings win over default filenames. Reconcile an unmanaged/external edit before replacement; the helper preserves the approval and reports a folder error rather than destroying that file. Repeat the same approved image after fixing an unavailable destination; do not require approval again.

Run `workflow.py sync-plan <kit> --namespace approved`, then actually update through the Figma connector. Each existing screen keeps its card/image node; replace its image fill, preserving the exact source ratio. Add new screens once in the right flow. By default, lay the approved section out by the game's flow (for example Lobby and Profile, then Operator, Armory, Talents, Map selection): related screens and the states of one screen sit together, at most three screens in a row, then a new row. Keep that order when adding screens later, and move cards rather than recreate them. Reconcile file contents when mapping is missing or a previous call's result is uncertain. Inspect the resulting image/layout before:

```text
py -3 <skill>/scripts/workflow.py mark-synced <kit> --namespace approved --key <screen-id> --sha256 <current-hash> --node-id <screen-frame-id> --url "<verified-node-link>" --parent-type SECTION --exported preview/figma/<screen-id>__figma.png
```

This only records evidence of the connector operation. Never call it on assumed success. Preserve section/card IDs in each queue record as needed. Keep error/pending status if access, copy or verification fails; retry one transient failure after reading state, then report the concrete incomplete part. Do not keep retrying uncertain writes or duplicate a card. Uploading an image through the connector can leave a temporary "Uploaded Image" node (or one named after the file) on the canvas. After the image fill is verified, find and delete every such node that this sync created and that no card uses, then check that none remain before `mark-synced`. Never delete nodes the user made. Approval alone enables internal reference preparation and optional sprite extraction; it does not order PSD, Unity or other external deliverables.

## Final exported demos and folder imports

`delivery.py build` copies only selected, freshly assembled UI demo PNGs to the second folder, preserving screen/demo/version paths and exact bytes; it records copy failures without undoing successful delivery. The separate `exported` queue follows the full source-relative path (case-insensitive) plus SHA-256. Scan with:

```text
py -3 <skill>/scripts/workflow.py sync-plan <kit> --namespace exported
```

On Export completion or a user request to update that folder, reconcile the queue against Figma, add new images, replace changed ones in their existing image nodes, skip verified unchanged hashes and verify the result. Mark each with `mark-synced --namespace exported --key <relative-path-key> ...`. Do not replace the separate session-approval section. Missing source files never imply permission to delete Figma entries. Ambiguous screen names remain unchanged until clarified. No watcher/schedule is implied; reuse/update an established automation only if the user requested one.

When the user asks to import a folder of session-approved demos, use the first folder and established IDs/filenames. A folder confirmed to contain approved images supplies batch approval evidence; don't ask the user to reapprove every file. A mixed draft folder needs identification of the approved subset. Do not confuse final export images with session approval of new designs.

## Questions, drafts and cross-chat handoff

Before an interactive choice use `workflow.py question <kit> --text "..." --options "Option 1" "Option 2"`. Keep the Question pending until the user actually submits. Do not answer it yourself, close/replace it, open its downstream form or conclude the step prematurely. With an immediate-return async question tool, keep waiting with bounded waits; continue only independent work. If a client requires yielding, preserve the pending question and resume it on the reply rather than substituting a browser form. Skip, dismissing the panel and elapsed time do not choose an option.

After the actual reply record `workflow.py answer <kit> --choice "Option 1" --evidence "Actual reply"`, then open the corresponding existing form. If the user's current message already explicitly selects scope/action, record/use that answer directly and don't ask again. A user explicitly changing/canceling the task can supersede the pending question via `cancel-question --evidence "..."`; silence/Skip cannot.

For visual choices, show the relevant images at comparable visible sizes and say which decision is open. If the user reports that the Question is not visible, recover the same choice through an available channel while preserving its context; do not reinterpret a next-action choice as a design-option choice. After approval/archive/sync, present the existing next-action menu unless the user has already chosen the next step. Do not add another approval gate.

The form reuses a still-running instance; it does not kill it to open another. Input drafts and uploads persist under `.gui/drafts/`, with local browser recovery. Drafts are not submissions or approvals. Wait for Hoàn thành/SUBMITTED before dependent work. A failed submission keeps the form and draft. If the user explicitly requests replacing/updating a form, use `ask.py ... --replace` after saving its draft; this closes only that form and retains its data. Never use replacement to bypass an unanswered Question. Never claim recovery of unsent Question text that the host did not expose.

`state.py step/done` automatically refresh `.gui/handoff.json`. Before suggesting a new chat, checkpoint and note current screen/draft, pending revision/question/form, exact style/master sources, configuration, approvals and unsynced items. Suggest the handoff after many revision rounds at a convenient saved milestone, not in the middle of an unresolved choice. Don't invent a cache threshold or promise image quality from changing chats. Do not create a chat without an explicit request. A new chat in the same project reads the registry/handoff/briefs and resumes, with no new Setup or repeated configuration.
