"""The layout of a screen assembled from sprites: schema gui.layout/2 (mockups/<layout>.json).

It is DERIVED from the component plan (the placements the user approved on the
plan page) and the manifest; nobody writes it by hand. The canvas is the size
of the approved target image, never a default (G12). A stretchable component
is drawn 9-sliced (`mode: nine`), everything else at its box (`mode: fit`);
there is no free `stretch` mode. Items keep the field names the gates read
(element, x, y, w, h, mode, name).

    {"schema": "gui.layout/2", "layout": "shop__v1", "screen": "shop", "size": [1080, 1920],
     "target": {"path", "sha256"}, "background": {"kind": "flat" | "backdrop", ...},
     "items": [{"name": "btn_buy#1", "component": "btn_buy", "element": "buttons/btn_buy",
                "x": 120, "y": 1540, "w": 420, "h": 132, "mode": "nine", "role": "button", "z": 6,
                "master_kind": "generate"}],
     "texts": [{"name": "btn_buy#1.label", "text": "BUY", "box": [...], "style": {...}, "of": "btn_buy#1"}],
     "placeholders": [{"name": "placeholder_1", "kind": "ad", "box": [...], "note": "..."}]}

`masks` (only when the plan has some): [{"name", "box"}], the visible area of a scroll view. An item
with `clip` carries `clip_box` (its mask, else the canvas): the assembled screen, its label and the
fidelity gate keep only what lies inside it, as the game's mask does.

`placeholders` (S5, only when the plan has some): regions drawn on the approved image that are NOT
exported (an ad slot). Nothing is drawn there (the ground or the panel under it shows) and the
fidelity gate leaves these boxes out of every region it measures.
"""

from __future__ import annotations

from ..runner import specs

SCHEMA = "gui.layout/2"
_RANK = {"background_scene": 0, "backdrop": 0, "background_ui": 1, "panel": 2, "frame": 3, "bar": 4, "tab": 5,
         "button": 6, "item": 7, "icon": 8, "art": 8, "lettering": 9}
_BAR = {"track": 0, "fill": 1, "thumb": 2}
_STYLE_KEYS = ("color", "size", "stroke", "stroke_color", "font", "align")


def _style(source: dict) -> dict:
    style = dict(source.get("style") or {}) if isinstance(source.get("style"), dict) else {}
    for k in _STYLE_KEYS:
        if k in source and k not in style:
            style[k] = source[k]
    return style


def build(plan: dict, layout: str, manifest: dict, background: dict, run_id: str) -> dict:
    target = plan["targets"][layout]
    rows = []
    for order, (cid, comp) in enumerate(plan["components"].items()):
        if comp["role"] in specs.NO_SPRITE_ROLES:
            continue
        here = [p for p in comp["placements"] if p["layout"] == layout]
        src = specs.source_of(plan, cid)
        key = specs.element_key(src, plan["components"][src])
        entry = manifest["elements"].get(key) or {}
        part = next(iter(comp.get("parts") or []), "")
        for n, p in enumerate(here):
            x, y, w, h = (float(v) for v in p["box"])
            name = cid if len(here) == 1 else f"{cid}#{n + 1}"
            z = p.get("z") if isinstance(p.get("z"), (int, float)) and not isinstance(p.get("z"), bool) else None
            rank = (_RANK.get(comp["role"], 5), _BAR.get(part, 0), -(w * h), order, n)
            item = {"name": name, "component": cid, "element": key, "x": x, "y": y, "w": w, "h": h,
                    "mode": "nine" if entry.get("nine_slice") else "fit", "role": comp["role"]}
            kind = (plan["components"][src].get("master") or {}).get("kind")
            if isinstance(kind, str):                       # M8: composite.region_fidelity shows a regenerated
                item["master_kind"] = kind                  # component to the user instead of blocking it
            if p.get("state", "normal") != "normal":
                item["state"] = p["state"]
            if p.get("clip"):
                item["clip"] = p["clip"]
                item["clip_box"] = _clip_box(plan, layout, p["clip"])   # only this part is drawn and measured
            if isinstance(p.get("front"), dict):          # drawn below `over`, the polygon part again above it
                item["front"] = {"over": p["front"].get("over"),
                                 "polygon": [[float(a), float(b)] for a, b in p["front"].get("polygon") or []]}
            label = p.get("label") if isinstance(p.get("label"), str) and p["label"].strip() else None
            rows.append((z, rank, item, label, p))
    explicit = [r for r in rows if r[0] is not None]
    rows = sorted([r for r in rows if r[0] is None], key=lambda r: r[1]) + sorted(explicit, key=lambda r: (r[0], r[1]))
    items, texts = [], []
    for z, (item_row) in enumerate(rows):
        _, _, item, label, p = item_row
        item["z"] = z
        items.append(item)
        if label and item["role"] != "lettering":          # lettering carries its text in the sprite
            box = p.get("label_box") if isinstance(p.get("label_box"), list) and len(p["label_box"]) == 4 \
                else [item["x"], item["y"], item["w"], item["h"]]
            texts.append({"name": f"{item['name']}.label", "text": label.strip(), "box": [float(v) for v in box],
                          "style": _style({"style": p.get("label_style")}), "of": item["name"]})
    for n, t in enumerate(t for t in plan.get("texts") or [] if isinstance(t, dict) and t.get("layout") == layout):
        if isinstance(t.get("text"), str) and isinstance(t.get("box"), list) and len(t["box"]) == 4:
            texts.append({"name": f"text_{n + 1}", "text": t["text"], "box": [float(v) for v in t["box"]],
                          "style": _style(t), "of": None})
    held = [{"name": f"placeholder_{n + 1}", "kind": ph.get("kind"), "box": [float(v) for v in ph["box"]],
             "note": str(ph.get("note") or "")}
            for n, ph in enumerate(ph for ph in plan.get("placeholders") or []
                                   if isinstance(ph, dict) and ph.get("layout") == layout
                                   and isinstance(ph.get("box"), list) and len(ph["box"]) == 4)]
    masks = [{"name": m["name"], "box": [float(v) for v in m["box"]]} for m in plan.get("masks") or []
             if isinstance(m, dict) and m.get("layout") == layout and isinstance(m.get("box"), list)]
    return {"schema": SCHEMA, "layout": layout, "screen": target["screen"], "size": list(target["size"]),
            "run_id": run_id, "target": {"path": target["image"], "sha256": target["sha256"]},
            "fidelity_mode": target.get("fidelity_mode", "standard"), "background": background,
            "items": items, "texts": texts, **({"placeholders": held} if held else {}),
            **({"masks": masks} if masks else {})}


def _clip_box(plan: dict, layout: str, clip) -> list[float]:
    """The declared mask of that name, else the canvas (an item past the edge of the screen)."""
    for m in plan.get("masks") or []:
        if isinstance(m, dict) and m.get("layout") == layout and m.get("name") == clip:
            return [float(v) for v in m["box"]]
    w, h = plan["targets"][layout]["size"]
    return [0.0, 0.0, float(w), float(h)]


def backdrop_of(plan: dict, layout: str) -> tuple[str, dict] | None:
    """(component id, component) of the backdrop planned for a layout, or None."""
    for cid, comp in plan["components"].items():
        if comp["role"] == "backdrop" and any(p["layout"] == layout for p in comp["placements"]):
            return cid, comp
    return None
