"""E3 prepare (design 3.3): measure every source of the brief and write the
explicit layout <-> screen map, export/sources.json.

The canvas of a layout is the size of its source image (N12): it may differ
from the setup canvas without being an error, and the difference is recorded
here. Nothing is matched by name prefix later; every artifact is keyed by
the layout stem written here (G10).
"""

from __future__ import annotations

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, GuiError
from ..state import machine, store

SCHEMA = "gui.export.sources/2"


def _setup_canvas(kit: paths.Kit) -> list[int] | None:
    setup = kit.read_json_opt(paths.BRIEF_SETUP)
    size = setup.get("size") if isinstance(setup, dict) else None
    size = size or kit.meta.get("canvas")
    return [int(size[0]), int(size[1])] if isinstance(size, list) and len(size) == 2 else None


def build(kit: paths.Kit, run: dict) -> dict:
    from PIL import Image

    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    setup = _setup_canvas(kit)
    layouts, screens, bad = {}, {}, []
    for s in brief["sources"]:
        image, layout = s["image"], s["layout"]
        f = kit.path(image["path"])
        sha = io.sha256_file(f)
        measured = None
        if sha is not None:
            with Image.open(f) as im:
                measured = [im.width, im.height]
        if sha != image["sha256"] or measured != list(s["size"]):
            bad.append({"layout": layout, "path": image["path"], "measured": measured, "recorded": s["size"]})
            continue
        w, h = measured
        layouts[layout] = {"screen": s["screen"], "layout": layout, "label": s.get("label") or s["screen"],
                           "note": s.get("note") or "", "image": {"path": image["path"], "sha256": sha},
                           "size": measured, "canvas": measured,
                           "orientation": "portrait" if h > w else "landscape" if w > h else "square",
                           "fidelity_mode": s["fidelity_mode"], "approval_id": s["approval_id"],
                           "differs_from_setup": bool(setup and setup != measured)}
        screens.setdefault(s["screen"], []).append(layout)
    if bad:
        raise GuiError("SOURCE_CHANGED", "Ảnh nguồn đã đổi so với lúc gửi form; mở lại form export.", EXIT_GATE,
                       codes=["BRIEF_IMAGE_CHANGED"], sources=bad)
    return {"schema": SCHEMA, "run_id": run["run_id"], "submission_id": brief["submission_id"],
            "formats": brief["formats"], "requested_states": brief["requested_states"],
            "setup_canvas": setup, "layouts": layouts, "screens": screens}


def prepare(kit: paths.Kit) -> dict:
    state = store.load(kit)
    run = machine._active_run(state, "export")
    machine.require_stage(run, "export", "prepare")
    from ..runner import approval as A

    A.require_brief(kit, run)                   # A2: only the brief the form of this run signed is measured
    doc = build(kit, run)

    def mutate(tx: store.Tx) -> None:
        tx.write_json(paths.EXPORT_SOURCES, doc)

    store.update(kit, mutate, "export.prepare", "export")
    images = [row["image"]["path"] for row in doc["layouts"].values()]
    machine.set_stage(kit, "export", "prepare", "passed", inputs=[paths.BRIEF_EXPORT] + images,
                      outputs=[paths.EXPORT_SOURCES], step_text="đã đo ảnh nguồn; chờ lập kế hoạch component")
    return doc
