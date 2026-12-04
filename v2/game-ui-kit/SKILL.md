---
name: game-ui-kit-v2
description: "TRIAL of the rebuilt Game UI Kit. Turns approved game UI mockup images into production sprites (PNG, 9-slice data, optional re-assembled screens) through one script, gui.py, that decides every step. Used by the trial commands $export2, $info2 and $reset2. Does not replace the installed game-ui-kit skill and its $export."
---

# Game UI Kit v2 (trial)

This skill produces game UI sprites from mockup images the user approved. All logic, checks and thresholds live in one script. Your job is a loop: ask the script what to do, do that ONE thing, hand it in, ask again.

This trial delivers the two sprite formats only ("Chỉ sprite PNG", "Bộ UI kit"). PSD and ZIP are not built yet: the script stops and tells you when the form asks for them. The old `game-ui-kit` skill with `$setup`, `$wireframe`, `$mockup`, `$export` is a different skill; never mix its scripts, kits or rules with this one.

## Hard rules

1. **Everything goes through `gui.py`.** Do not decide the order of steps yourself and do not run any other script of this skill directly.
2. **One action at a time.** Call `export next`, do exactly the action it returns, run its hand-in command, then call `export next` again. Never skip ahead, never batch two actions.
3. **Write only where an action tells you.** Inside the kit you may write only the file named in `write` (a draft) and the image you generate. Every other file in the kit (state, briefs, plan, manifest, sprites, reports, approvals) is written by the script. Never edit, delete or "repair" them by hand.
4. **Approvals belong to the user.** Never write, copy or fake an approval record, never fill in or submit a form or review page, never answer a question for the user. A timeout or a closed page is not an answer: give the link again and wait.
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

Every call prints exactly one JSON line and sets an exit code. Commands inside the JSON (`run`, `then`, `open`, `add_source`) start with `gui.py ...` and already carry `--kit`: put `py -3 <skill>/scripts/` in front and replace only the `<...>` placeholders.

Finding the kit (once per chat):

1. `gui.py kit doctor` checks Python, the libraries and the skill's own files. If it fails, show the user its `problems` and stop; installing packages needs the user's consent.
2. `gui.py kit resolve` returns the kit of the current working folder. If it answers `KIT_UNRESOLVED`, ask the user which folder is the source game project (read-only), then run `gui.py kit init --project "<folder>"` and use the `kit` path it returns as `--kit` from then on.

## Exit codes

| Code | Meaning | What you do |
|---|---|---|
| 0 | Done | Follow `then` if present (normally `export next`). |
| 1 | Wrong usage or input | Read `message` and `usage`, correct your command. Do not retry blindly. |
| 2 | A check blocks | Read `codes`, `problems`, `fix`, `message`. Repair as told, or call `export next`, which returns the repair as a `fix` action. Never hide or bypass a blocked check. |
| 3 | Waiting for the user | Give the user the link or the question, then wait. Do not choose for them. |
| 4 | Waiting for you | Do the `author` or `generate` work, then run `then`. |
| 5 | Wrong stage or role | You ran a command out of turn. Call `export next` and follow it. |

`INTERNAL_ERROR`, `KIT_DOWNGRADED` and `LEDGER_INVALID` are never yours to repair: report them to the user in Vietnamese and stop.

## The loop

```bash
py -3 <skill>/scripts/gui.py export begin --kit "<kit>"     # START, RESUME or CONTINUE
py -3 <skill>/scripts/gui.py export next --kit "<kit>"      # returns ONE action
```

`export next` always returns `action`, `stage`, `message` (Vietnamese, the instruction for this step) and usually `then` (the hand-in command). Follow `message` when it is more specific than the table.

| `action` | Meaning | What you do | Hand in with |
|---|---|---|---|
| `run` | The script can do this step alone. | Run the command in `run` unchanged. Add `--force` to `export package` only when the user asked to replace an earlier delivery. | `run`, then `then` (`export next`) |
| `author` | A draft file is needed from you. | Open every image in `targets`. Read the files listed in `read` (paths relative to `<skill>`). Write the JSON file named in `write` (relative to the kit) following `fields`, `rules` and `schema`. Generate no image here. | `then` (`export plan --from ...`) |
| `generate` | One image is needed. | Call `image_gen` ONCE with `prompt` and the images in `references`. You may reword the prompt; never change `expect`, the element list or `key_color`. Read [references/sprite.md](references/sprite.md#sinh-anh). Save the image as it comes out, unedited. | `then` (`export add-image --request <id> --file <image>`; add `--names` only if the elements came out in another reading order) |
| `ask_form` | The user must fill in the export form. | First copy images the user pasted in the chat with the `add_source` command (`export add-source --file <image>`). Run `open` (or reuse `url` when the page is still open), give the user the link, then run `then`. | `then` (`ask wait`), repeated while it answers `WAITING`; after `SUBMITTED` call `export next` |
| `ask_review` | The user must decide on a review page built by the script. | Same as `ask_form`: run `open`, give the link, say in one Vietnamese sentence what the page shows (`summary`, `waiting`, `needs_review`). Do not describe the result as approved. | `then` (`ask wait`), then `export next` |
| `ask_question` | A choice the user must make. | Ask exactly the text and options in `question` with the Question tool (or a numbered list). | `then` (`question answer --id ... --value <chosen value> --evidence "<the user's words>"`) |
| `fix` | A check blocked the stage, or the user asked for changes. | Read `codes`, `problems`, `user_notes`. Change only what the action names: the draft in `write`, or run `open` / `run` when given. For codes see [references/sprite.md](references/sprite.md#ma-loi). | `then` (re-submit command; for a refused sprite review: `export redo --component <id> --note "<the user's words>"`) |
| `stop_report` | The script stops something for a reason only the user can resolve. | Tell the user `code`, the components and screens in `components` / `not_delivered` / `formats`, and the reason. Call `then` only if the action has one; otherwise stop and wait for the user. | `then` when present |
| `done` | Every stage passed. | Read the file named in `report` (relative to the kit) to the user as it is, in Vietnamese, with the delivery folder. | `run` (`export done`) |

After every hand-in command, whatever its exit code, call `export next` again: a blocked sprite or screen is returned to you as the next `generate` or `fix` action, with the reason added to the prompt. When the retry budget of a component is used up, the script stops that component itself.

## What you may tell the user

- Before a form or review page: what will be asked and the link.
- At `author`: nothing is generated yet; the plan and its image count will be shown for approval.
- When a check blocks: the codes and the affected components, in plain Vietnamese, without inventing a cause.
- At `done`: the report text, what was delivered, what was not delivered and why. Never call a delivery complete when `not_delivered` is not empty.

## Other commands

- `gui.py info --kit "<kit>"` shows where the kit stands (current command, stage, pending question, approvals). It changes nothing. Used by `$info2`.
- `gui.py reset --dry-run --kit "<kit>"` lists what a reset would undo; `gui.py reset --kit "<kit>"` undoes the current command by the journal. Run the real reset only on the user's explicit request. Used by `$reset2`.
- `gui.py ask cancel --evidence "<the user's words>"` and `gui.py question cancel --evidence "<the user's words>"` close a waiting page or question, only when the user said so.
- `gui.py gate list` and `gui.py gate run <name>` are for diagnosis; their result is never recorded and never replaces a stage.
- `gui.py export report --kit "<kit>"` prints the report text again after a delivery.

## Knowledge

Read these when an action points to them; they hold knowledge, not procedure:

- [references/sprite.md](references/sprite.md): how to write the component plan, how to generate sheets, what each error code means.
- [references/design-thinking.md](references/design-thinking.md): how to read a game UI screen (roles, hierarchy, states, text) before planning its components.
