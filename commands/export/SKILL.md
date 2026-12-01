---
name: export
description: "Export supplied game UI mockup images or existing Game UI Kit screens as a UI kit with demos, editable component PSD, screen PSDs, Unity JSON or ZIP with a report. Supports multiple selections. Runs independently without $setup, $wireframe or $mockup."
---

Read the `game-ui-kit` skill's `SKILL.md` in the Codex skills folder, resolve the external kit and source-project boundaries before any writing command, then follow its `$export` section and `references/export.md`, starting with `state.py begin export` on that external kit. Treat anything the user typed after `$export` as extra notes and preserve supplied files as source mockups. Never require `$setup`, `$wireframe` or `$mockup` for this command. If `game-ui-kit` is not installed, say so and stop.
