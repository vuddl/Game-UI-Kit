"""Facts for the gates, built from the kit's own files (design 4.3).

A fact is something a pixel cannot tell: the role of a sprite, where it is
placed, which states the form asked for, the screen names. The gates take
them as params; the runner never takes them from the agent — every value
here is read from the brief, the plan or the manifest, which only the CLI and
the form write.
"""

from __future__ import annotations

from ..gates import data_export as G
from ..kit import paths

# plan role (+ parts) -> the role vocabulary of the sprite gates (gates/sprite.py)
_BACKGROUND_ROLES = ("background_ui", "background_scene", "backdrop")
FILE_GATES = ("sprite.canvas_multiple_of_4", "sprite.trim_margin", "sprite.alpha_specks", "sprite.opaque_background",
              "sprite.composite_parts", "sprite.baked_text", "sprite.optimal_size")
SET_GATES = ("sprite.truncated_by_mask", "sprite.near_duplicate_masters")
KIT_GATES = ("sprite.unrequested_states",)
# Roles a script never builds a sprite file for.
NO_SPRITE_ROLES = ("backdrop",)


def gate_role(comp: dict) -> str:
    role, parts = comp.get("role"), set(comp.get("parts") or [])
    if role in _BACKGROUND_ROLES:
        return "background"
    if role == "bar" and parts == {"thumb"}:
        return "slider_thumb"            # must be cut out (sprite.opaque_background)
    if role == "icon" and parts == {"badge"}:
        return "badge"
    return str(role)


def element_key(cid: str, comp: dict) -> str:
    return f"{comp['family']}/{cid}"


def element_file(cid: str, comp: dict) -> str:
    return f"{paths.ELEMENTS_DIR}/{comp['family']}/{cid}.png"


def is_alias(comp: dict) -> bool:
    """master.kind derived (of another component): it has no sprite of its own, layouts draw the source's."""
    m = comp.get("master") or {}
    return m.get("kind") == "derived" and comp.get("role") not in NO_SPRITE_ROLES


def sprite_components(plan: dict) -> dict[str, dict]:
    """Components that become a sprite file (not a backdrop, not an alias of another component)."""
    return {cid: c for cid, c in plan["components"].items()
            if c.get("role") not in NO_SPRITE_ROLES and not is_alias(c)}


def source_of(plan: dict, cid: str) -> str:
    """The component whose sprite `cid` is drawn with (itself, or the one it is derived of)."""
    seen = set()
    while cid in plan["components"] and is_alias(plan["components"][cid]) and cid not in seen:
        seen.add(cid)
        cid = plan["components"][cid]["master"].get("of")
    return cid


def layouts_of(comp: dict) -> list[str]:
    return list(dict.fromkeys(p["layout"] for p in comp.get("placements") or []))


def placement_sizes(comp: dict) -> tuple[list[int], list[int]]:
    """(smallest, largest) placement of a component, per axis."""
    boxes = [p["box"] for p in comp["placements"]]
    return ([int(round(min(b[2] for b in boxes))), int(round(min(b[3] for b in boxes)))],
            [int(round(max(b[2] for b in boxes))), int(round(max(b[3] for b in boxes)))])


def label_of(comp: dict) -> str | None:
    return next((str(p["label"]).strip() for p in comp.get("placements") or []
                 if isinstance(p.get("label"), str) and p["label"].strip()), None)


def file_facts(comp: dict, axes: str) -> dict[str, dict]:
    """{gate: facts} for the per-file sprite gates of one component. `axes` is the stretch the
    sprite really has now ("" once the user refused its 9-slice)."""
    role = gate_role(comp)
    facts: dict[str, dict] = {
        "sprite.canvas_multiple_of_4": {},
        "sprite.trim_margin": {},
        "sprite.alpha_specks": {"declared_role": role},
        "sprite.opaque_background": {"declared_role": role},
        "sprite.composite_parts": {"declared_role": role, "expected_parts": list(comp.get("parts") or [])},
        "sprite.baked_text": {"declared_role": role},
        "sprite.optimal_size": {"max_placement": G.max_placement(comp), "stretchable_axes": axes},
    }
    if comp.get("role") == "lettering" and label_of(comp):
        facts["sprite.baked_text"]["label"] = label_of(comp)
    return facts


def run_layouts(plan: dict | None) -> list[str]:
    """The layouts the export run works on: the plan's targets (gate fact `layouts`)."""
    return sorted(((plan or {}).get("targets") or {}).keys())


def screens(sources: dict) -> list[str]:
    return sorted(sources.get("screens") or {})


def set_facts(sources: dict) -> dict[str, dict]:
    return {"sprite.truncated_by_mask": {},
            "sprite.near_duplicate_masters": {"screens": screens(sources)},
            "sprite.unrequested_states": {"requested_states": list(sources.get("requested_states") or [])}}


def delivery_facts(sources: dict) -> dict:
    """Facts of delivery.quality_gate / delivery.qa_evidence: the screen names for the
    per-screen-copy rule of the sprite set gate they run on the delivered PNGs."""
    return {"sprite_params": {"sprite.near_duplicate_masters": {"screens": screens(sources)}}}
