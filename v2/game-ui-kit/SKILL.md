---
name: game-ui-kit-v2
description: "TRIAL of the rebuilt Game UI Kit. Turns approved game UI mockup images into production sprites (PNG, 9-slice data, optional re-assembled screens) through one script, gui.py, that decides every step. Used by the trial commands $export2, $info2 and $reset2. Does not replace the installed game-ui-kit skill and its $export."
---

# Game UI Kit v2 (trial)

This skill produces game UI sprites from mockup images the user approved. All logic, checks and thresholds live in one script. Your job is a loop: ask the script what to do, do that ONE thing, hand it in, ask again.

This trial delivers the two sprite formats only ("Chỉ sprite PNG", "Bộ UI kit"). The form does not offer PSD, ZIP or extra button states yet. The old `game-ui-kit` skill with `$setup`, `$wireframe`, `$mockup`, `$export` is a different skill; never mix its scripts, kits or rules with this one.

## Hard rules

1. **Everything goes through `gui.py`.** Do not decide the order of steps yourself and do not run any other script of this skill directly.
2. **One action at a time.** Call `export next`, do exactly the action it returns, run its hand-in command, then call `export next` again. Never skip ahead, never batch two actions.
3. **Write only where an action tells you.** Inside the kit you may write only the file named in `write` (a draft) and the image you generate. Every other file in the kit (state, briefs, plan, manifest, sprites, reports, approvals) is written by the script. Never edit, delete or "repair" them by hand.
4. **Approvals belong to the user.** Never write, copy or fake an approval record, never fill in or submit a form or review page, never answer a question for the user. A timeout or a closed page is never an answer. After giving the link, call `ask wait`; each call waits about a minute and a half. While its answer says `"action": "wait_again"`, call it again immediately and do NOT end your turn. Only when it says `tell_user_and_stop` (about ten minutes in total) tell the user the page is still waiting and stop.
5. **The source game project is read-only.** The kit lives outside it. Do not add or change files, scenes, prefabs, code or Git state there.
6. **No paid API.** Create images only with the built-in `image_gen` tool of Codex. Never use an API key, an `image_gen.py` CLI or an external service. If the tool is unavailable, report it and stop.
7. **Do not edit pixels yourself.** Background removal, cutting, trimming, resizing and 9-slice are done by the script from the image you hand in.
8. **Language.** Talk to the user in Vietnamese (results, questions, errors). Visible text on UI artwork is English. Keep commands, paths and element names unchanged.
9. **Thresholds are not yours.** Numbers used by the checks live in the skill's policy. Do not restate, guess or loosen them; report the codes the script returns.

## Running the script

`<skill>` is the folder that contains this file (in Codex: the `game-ui-kit-v2` folder under the skills folder of `$CODEX_HOME`, default `~/.codex`). Use `py -3` on Windows, `python3` elsewhere:

```bash
py -3 <skill>/scripts/gui.py <group> <command> [options] --kit "<kit>"
```

Every call prints exactly one JSON line and sets an exit code. Commands inside the JSON (`run`, `then`, `open`, `add_source`) are complete command lines (`py -3 "<full path of gui.py>" ... --kit "<kit>"`): run them as they are and replace only the `<...>` placeholders (`<IMAGE_FILE>`, `<USER_WORDS>`, `<VALUE>`...).

Finding the kit (once per chat):

1. `gui.py kit doctor` checks Python, the libraries and the skill's own files. If it fails, show the user its `problems` and stop. When libraries are missing it names the pip command (`install`); run `gui.py kit doctor --install` only after the user agreed.
2. `gui.py kit resolve` returns the kit of the current working folder. If it answers `KIT_UNRESOLVED`, ask the user which folder is the source game project (read-only), then run `gui.py kit init --project "<folder>"`. A user who only has mockup images and no project: `gui.py kit init --name "<name>"`. Use the `kit` path it returns as `--kit` from then on.

## Exit codes

| Code | Meaning | What you do |
|---|---|---|
| 0 | Done | Follow `then` if present (normally `export next`). |
| 1 | Wrong usage or input | Read `message` and `usage`, correct your command. Do not retry blindly. |
| 2 | A check blocks | Read `codes`, `problems`, `fix`, `message`. Repair as told, or call `export next`, which returns the repair as a `fix` action. Never hide or bypass a blocked check. |
| 3 | Waiting for the user | Give the user the link or the question, then wait with `ask wait` as its `action` says (`wait_again`: call it again at once, do not end your turn). Do not choose for them. |
| 4 | Waiting for you | Do the `author` or `generate` work, then run `then`. |
| 5 | Wrong stage or role | You ran a command out of turn. Call `export next` and follow it. With `TASK_BUSY` the same command is already running in another process: wait for it, then call `export next`; never start a second copy. |

`INTERNAL_ERROR`, `KIT_DOWNGRADED` and `LEDGER_INVALID` are never yours to repair: report them to the user in Vietnamese and stop.

## The loop

```bash
py -3 <skill>/scripts/gui.py export begin --kit "<kit>"     # START, RESUME or CONTINUE
py -3 <skill>/scripts/gui.py export next --kit "<kit>"      # returns ONE action
```

`export next` always returns `action`, `stage`, `message` (Vietnamese, the instruction for this step) and usually `then` (the hand-in command). Follow `message` when it is more specific than the table.

| `action` | Meaning | What you do | Hand in with |
|---|---|---|---|
| `run` | The script can do this step alone. | Run the command in `run` unchanged. An earlier run's delivery is moved to `export/archive/<run_id>/` by `export package`, never deleted; say so when `message` mentions it. | `run`, then `then` (`export next`) |
| `author` | A draft file is needed from you. | Open every image in `targets`. Read the files listed in `read` (paths relative to `<skill>`). Write the JSON file named in `write` (relative to the kit) following `fields`, `rules`, `example` and `schema`; every visible part of a screen belongs to a component, a text entry, or a declared placeholder (an ad slot drawn on the mockup is not exported: `placeholders`, see `placeholder_hints`). Elements that lie on each other are each planned as a WHOLE thing ([references/sprite.md](references/sprite.md#lop-de-nhau)). Generate no image here. | `then` (`export plan --from ...`) |
| `generate` | One image is needed. | Call `image_gen` ONCE with `prompt` and the images in `references`. You may reword the prompt; never change `expect`, the element list or `key_color`. Read [references/sprite.md](references/sprite.md#sinh-anh). Save the image as it comes out, unedited. | `then` (`export add-image --request <id> --file <image>`; add `--names` only if the elements came out in another reading order) |
| `ask_form` | The user must fill in the export form. | First copy images the user pasted in the chat with the `add_source` command (`export add-source --file <image>`). Run `open`. When its answer has `link`, give the user exactly that link (it opens the page once; never open it yourself); without `link` the user's browser was opened for them. If the user lost the page, run `open` again: the same waiting page comes back with a fresh link. Then run `then`. A form sent again during the run opens with the earlier answers filled in. | `then` (`ask wait`). Its answer has its own `action`: `wait_again` = run its `then` again at once, without ending your turn and without asking the user anything; `tell_user_and_stop` = tell the user the page is still open and to message you when they are done, then end the turn, and call `export next` when they write again. After `SUBMITTED` call `export next` |
| `ask_review` | The user must decide on a review page built by the script. | Same as `ask_form`: run `open`, give the link, say in one Vietnamese sentence what the page shows (`summary`, `waiting`, `needs_review`). Pages show only what the user decides: one picture per screen and a few lines; what the machine checked and found fine is folded under "Máy đã kiểm (đạt)". The plan page also asks how many spare images to allow for retries, and shows one picture per colour family the first time it is declared. The sprite page outlines the components that are a little off the mockup on each assembled screen and groups them under one "Duyệt cả nhóm" button; the user still decides each item. It also carries any 9-slice the machine could not prove (`nineslice` in the action). An item the user already answered for the same pixels or the same part of the plan is not asked again. On the sprite page, generated sprites that are clean but differ from the mockup are shown to the user with the reason ("ĐƯA BẠN XEM", [references/sprite.md](references/sprite.md#dua-ban-xem)); they are not blocked and not approved. Do not describe the result as approved. | `then` (`ask wait`), looped exactly as for `ask_form`, then `export next` |
| (any) with `auto_passed` | Steps passed on their own because nothing was left for the user to decide: a plan corrected during production with no new image (only boxes, sizes or stretch changed), and 9-slices the approved plan stretches and the machine rebuilt exactly. | Tell the user each line of `auto_passed` in one Vietnamese sentence, then do the action as usual. Never open a page for them. | as the action says |
| `ask_question` | A choice the user must make (more images than the plan allowed). Not asked while a delegation of the user covers it (`delegation` in the answer of `export next`). | Ask exactly the text and options in `question` with the Question tool (or a numbered list). The user's words are quoted in the final report. | `then` (`question answer --id ... --value <chosen value> --evidence "<the user's words>"`) |
| `fix` | A check blocked the stage, or the user asked for changes. | Read `codes`, `problems`, `user_notes` and the files in `read`. Change only what the action names: the draft in `write`, or run `open` / `run` when given. Never delete or edit other kit files to make a check pass. For codes see [references/sprite.md](references/sprite.md#ma-loi). A `fix` at stage `plan` that arrives during production means the sprites are clean and the plan is wrong: correct only the entries in `problems` as their `fix` and `suggest` say; no image is generated and none is lost. | `then` (re-submit command; for a refused sprite review: `export redo --component <id> --note "<the user's words>"`, or, when the user's note asks to move or resize a shown component, the plan edit handed in with `plan_then`; only when a generated image itself drew the wrong shape: the `regen` command, `export regen --component <id> --note "<what is wrong>"`) |
| `stop_report` | The script stops something for a reason only the user can resolve. | Tell the user `code`, the components and screens in `components` / `not_delivered` / `formats`, and the reason. Call `then` only if the action has one; otherwise stop and wait for the user. | `then` when present |
| `done` | Every stage passed. | Read the file named in `report` (relative to the kit) to the user as it is, in Vietnamese, with the delivery folder. | `run` (`export done`) |

After every hand-in command, whatever its exit code, call `export next` again: a blocked sprite or screen is returned to you as the next `generate` or `fix` action, with the reason added to the prompt. When the retry budget of a component is used up, the script stops that component itself. A plan handed in again during production is approved again by the user (only the screens whose part of the plan changed, plus the overview); the script then reuses every image it already has.

**The user's notes come first.** When the user refuses something on a review page and types a note, every later action carries it word for word in `user_notes` (with page, component and answer in `user_notes_from`). Read it before doing what the action proposes. If the note asks for a change of the plan (drop a component, do not export a region, another box), edit the draft in `plan_write` and hand it in with `plan_then` instead of the rest of the action; if it only explains the choice, go on. When the meaning is unclear, ask the user. Never drop or reword a note. A note may end with `Ảnh kèm ghi chú (mở để xem): <paths>`: images the user pasted or uploaded to show what they mean. Open every one of them before acting, and keep that line when you pass the note on (`--note`).

## What you may tell the user

- Before a form or review page: what will be asked and the link.
- At `author`: nothing is generated yet; the plan and its image count will be shown for approval.
- When a check blocks: the codes and the affected components, in plain Vietnamese, without inventing a cause.
- At `done`: the report text, what was delivered, what was not delivered and why. Never call a delivery complete when `not_delivered` is not empty.

## Other commands

- `gui.py info --kit "<kit>"` shows where the kit stands (current command, stage, pending question, approvals). It changes nothing. Used by `$info2`.
- `gui.py reset --dry-run --kit "<kit>"` lists what a reset would undo; `gui.py reset --kit "<kit>"` undoes the current command by the journal. Run the real reset only on the user's explicit request. Used by `$reset2`.
- Delegation (time-limited): when the user wants the work to go on without being asked for more images while away, run `gui.py ask open delegate --kit "<kit>"` and give the link; the user picks what, how long and how many images on that page, or withdraws it there. Words in the chat are not a delegation. It never covers any approval. `gui.py ask revoke-delegation --evidence "<the user's words>"` ends it at once when the user says so. Every use is listed in the final report.
- `gui.py ask cancel --evidence "<the user's words>"` and `gui.py question cancel --evidence "<the user's words>"` close a waiting page or question, only when the user said so.
- `gui.py gate list` and `gui.py gate run <name>` are for diagnosis; their result is never recorded and never replaces a stage.
- `gui.py export report --kit "<kit>"` prints the report text again after a delivery.

The script trusts the signed approval book and the files, not its own state: a stage marked done by hand, a brief edited after the form, or a changed skill file (`SKILL_INTEGRITY_FAILED`) is refused at the next step, at packaging and at `export done`.

## Knowledge

Read these when an action points to them; they hold knowledge, not procedure:

- [references/sprite.md](references/sprite.md): how to write the component plan, how to generate sheets, what each error code means.
- [references/psd.md](references/psd.md): the screen PSD (form "PSD màn hình"): how each component is built in Photoshop, how to write shape recipes (`psd recipe draft`, `check`, `add`), its error codes.
- [references/design-thinking.md](references/design-thinking.md): how to read a game UI screen (roles, hierarchy, states, text) before planning its components.
