---
name: info2
description: "TRIAL command of Game UI Kit v2: show, in Vietnamese, where a v2 kit stands (current command and stage, export answers, pending question, approvals, image count). Changes nothing. Use only when the user types $info2."
---

Trial name. When v2 replaces the old skill this command becomes `$info`.

Read the `game-ui-kit-v2` skill's `SKILL.md` in the Codex skills folder. If it is not installed, say so in Vietnamese and stop.

Find the kit with `gui.py kit resolve` (do not create one: if the answer is `KIT_UNRESOLVED`, tell the user no v2 kit exists for this folder). Run `gui.py info --kit "<kit>"` and present its JSON in Vietnamese: `message`, the current command with its `stage` and `step`, the status of each stage, the export brief (screens, formats), `image_gen`, the waiting `question` with its link if any, and the list of `approvals` with their times so the user can spot one they never gave. If `ledger.status` is `invalid`, say so first. Do not run `begin`, `next`, `reset` or any command that writes.
