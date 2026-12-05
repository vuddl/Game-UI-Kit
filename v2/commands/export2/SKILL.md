---
name: export2
description: "TRIAL command of Game UI Kit v2: export approved game UI mockup images as production sprites (PNG with 9-slice data, optionally the screens re-assembled from those sprites). Runs without $setup. Use only when the user types $export2; the installed $export is a different, older command."
---

Trial name. When v2 replaces the old skill this command becomes `$export`; until then `$export2` exists so the installed `$export` is left untouched.

Read the `game-ui-kit-v2` skill's `SKILL.md` in the Codex skills folder and follow it exactly. If `game-ui-kit-v2` is not installed, say so in Vietnamese and stop; do not fall back to the old `game-ui-kit` skill.

1. Find the kit as that file describes (`gui.py kit doctor`, `gui.py kit resolve`, and `gui.py kit init --project "<folder>"` when the kit is unknown, or `gui.py kit init --name "<name>"` when the user has mockup images only).
2. Run `gui.py export begin --kit "<kit>"`.
3. Loop: run `gui.py export next --kit "<kit>"`, do the ONE action it returns as the action table in `SKILL.md` says, run its hand-in command, call `gui.py export next` again, until the action is `done` or `stop_report`.

Anything the user typed after `$export2` is an extra note for the plan. Images the user attached in the chat are source mockups: copy them into the form with `gui.py export add-source --file "<image>"` when the `ask_form` action offers it; they count only after the user submits the form. Never require `$setup`, `$wireframe` or `$mockup`.
