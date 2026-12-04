---
name: reset2
description: "TRIAL command of Game UI Kit v2: undo what the current v2 command ($export2) wrote in the kit and start it again. Never deletes anything outside the kit. Use only when the user types $reset2."
---

Trial name. When v2 replaces the old skill this command becomes `$reset`.

Read the `game-ui-kit-v2` skill's `SKILL.md` in the Codex skills folder. If it is not installed, say so in Vietnamese and stop.

1. Find the kit with `gui.py kit resolve`.
2. Run `gui.py reset --dry-run --kit "<kit>"` and tell the user, in Vietnamese, how many files would be removed, restored and kept. If it answers `NOTHING_TO_RESET`, say that no v2 command is running and stop.
3. The user typing `$reset2` is the request to reset. Run `gui.py reset --kit "<kit>"` and report its `message`: files undone, files kept because they changed afterwards, and copies outside the kit that are only marked stale (they are never deleted).
4. Start the same command again: `gui.py export begin --kit "<kit>"`, then the `gui.py export next` loop of `SKILL.md`.

Never delete kit files by hand to "help" the reset, and never touch the source game project.
