---
name: reset
description: "Reset the current Game UI Kit command ($setup, $wireframe, $mockup or $export): delete everything it made so far and start it again. Export resets work without a setup."
---

Read the `game-ui-kit` skill's `SKILL.md` in the Codex skills folder, resolve the external kit and source-project boundaries before any writing command, then follow the `$reset` rule in its Commands section exactly: run `state.py reset` on the active kit, report what it deleted, and start that command again. If `game-ui-kit` is not installed, say so and stop.
