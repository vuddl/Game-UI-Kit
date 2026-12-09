# Mockup execution and delay recovery

Use for new demos, continued screens and revisions. Keep the existing forms, review choices, configured option count and fixed-reference rules. One selected screen can have several requested options; state the inherited count before generation, without silently reducing it for speed.

## Form to generation

Keep polling the active form command with bounded waits of at most 30 seconds; do not sleep between polls. On `SUBMITTED`, read that record and its relevant images, then prepare the requested result. Do not reask answered scope questions, reopen the same form, reread unrelated skill sections or survey the whole project again. Inspect only missing assets needed for the selected screen. User thinking time is separate from submission-to-collection delay.

When exact scenery/characters must stay unchanged, use the existing screenshot/layers and clean plate. Restore only regions covered by the old UI and check their seams. Avoid a new whole-project asset hunt when a registered source already serves that screen. Do not invent obscured pixels as identical originals.

## Check the actual generation request

Inspect the available built-in image tool and save its complete local-image arguments as JSON in the external kit, for example `briefs/mockup/<screen>__generation_request.json`:

```json
{
  "prompt": "Complete prompt with the role and precedence of each attached ImageN...",
  "referenced_image_paths": ["C:/absolute/path/approved_source.png"],
  "transparent_background": true
}
```

Run the local check before each new/changed request:

```text
py -3 <skill>/scripts/generation_preflight.py <request.json>
```

The helper validates prompt, supported local-image arguments, readable images and the reference limit (currently five). Relative image paths resolve beside the request JSON. Use `--max-references` only when the actual available tool confirms a different limit. This helper checks inputs; it neither calls an API nor starts generation. For other supported tool mechanisms, such as recent conversation images, validate the equivalent arguments against that mechanism instead of feeding them to this local-path helper.

Read `READY.arguments` and pass that object to the built-in `image_gen` tool in the next work call. Do not just announce that generation is starting. Keep the saved request as the durable source rather than relying only on an ephemeral `store/load` value.

For excess references, retain the authoritative layout/edit target, fixed style/component sources and user-required details. Select by role, or combine compatible supporting references into a clearly labeled board at enough resolution. Inspect the board, update every affected ImageN role in the prompt, then validate again. Never blindly use `slice(0, 5)` or silently discard a required source. A brand-new image with no references omits the reference argument.

If the tool rejects arguments before generation starts, correct the saved request, rerun preflight and call generation immediately after `READY`, within the same turn and existing authorization. Make at most one automatic resubmission for that rejection; if it rejects again, report the exact blocker. For an uncertain timeout/disconnection, inspect returned status and existing outputs first; do not blindly repeat a possibly completed generation or charge. Success, quota, availability and output quality remain separate conditions.

## Self-check and best base

Every draft passes `demo_check.py check` before it is shown, and revisions are local patches on the screen's best base. See [self-check](mockup.md#self-check-before-showing-a-demo) and [best base](mockup.md#best-base-and-local-edits).

## Repeated components and constrained geometry

When the brief fixes equal card dimensions, gaps, viewport bounds or a partially hidden row, establish one canonical component rectangle and deterministic layout/mask before asking for final artwork. A lower row's underlying component stays the same size even when its visible portion is clipped. Do not squeeze rows to show every card.

Use a measured guide as an actual generation reference. If a generated correction still changes the required geometry, switch to generating the required artwork separately and composing it into the fixed layout with usable native components or permitted 9-slice surfaces. This is a targeted demo repair, not an automatic full sprite-production request. Preserve materials, lettering, shadows, state identity and popup backdrop; inspect seams and the complete composite. Do not repeatedly ask the generator to solve the same pixel constraint.

Allow one focused correction for the same major defect, then change method. Keep the original approved sources and consolidated requested edits; never promote a failed intermediate into the new master. Existing image/retry limits still apply. If the alternative also fails, checkpoint and show the current draft with its unresolved defect rather than spending quota indefinitely or claiming it is finished. Do not request new authorization for a repair already in scope; ask only if extra scope/quota is needed.

## Work in complete units

Group fast dependent local operations into one work call where practical: preserve the generated source, compose, save the draft/register and record progress. Do not combine steps across a required user answer or external verification. Read only the changed output/affected regions plus the full composite; demo review does not require production sprite extraction or full production QA.

After approval, archive the exact image and obtain the pending sync plan together. Use established Figma node mappings to inspect/update the affected screen and batch related node reads/edits in the supported connector call. Skip already verified unchanged hashes. Verify the actual image/layout before recording `mark-synced`; do not rebuild unrelated sections or block the next-action menu on optional extraction of every component. Preserve error/pending status and the existing bounded retry rule for external writes.

## Recognize idle work

At a tool return, compare the last concrete progress time (form collected, generation started/completed, draft saved, sync verified). If roughly two minutes passed without new progress, inspect what is actually pending before more planning: user input, an existing shell session, an image job, a rejected request, or a finished result awaiting collection. Continue the active wait, collect the result or repair the error as appropriate. Report the observed reason promptly; never call an unsent/rejected request “generating.” Save the next concrete action in `state.py step` for recovery.

Use existing tool timings and brief `submitted` timestamps to distinguish user wait, result collection, tool execution and gaps between calls. This is a recovery procedure at tool boundaries, not a background watchdog: a skill cannot interrupt model thinking, wake an ended chat or guarantee model/network latency. Do not change the user's model/reasoning settings or promise a fixed completion time.
