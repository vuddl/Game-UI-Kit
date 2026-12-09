"""Layout -> Photoshop ops for one screen PSD (design 6.4, slice 8). No Photoshop here.

Every item of the assembled layout (mockups/<layout>.json) takes exactly ONE route, decided from
the approved plan (the layer-type table of the v1 skill's Photoshop reference, decisions K9, N5,
SX-117..121):

  structural UI (button, panel, frame, bar, tab, background_ui)
      a checked recipe in recipes/<component>.json  -> native shape layers + layer effects
      no recipe                                     -> Smart Object of the delivered sprite drawn at
                                                       its box (9-sliced when it is), "not native" (K9)
  icon, item, art, lettering, background_scene      -> Smart Object of the component's MASTER: the
                                                       full-resolution cut, trimmed and cleaned like
                                                       the sprite; scaled into the box (upscaling is
                                                       recorded, not an error: N5)
  live text (layout `texts`)                        -> a type layer in the font of the kit (fonts/);
                                                       no kit font -> the installed font nearest the
                                                       demo, chosen without asking (user 06/12)
  a placement with `clip` naming a mask           -> its group gets a layer mask of the mask's box
  a placement with `front` {over, polygon}          -> the same Smart Object again, just above `over`,
                                                       with a layer mask of the polygon
  placeholders (an ad slot)                         -> nothing (S5)
  popup backdrop                                    -> Smart Object of the dimmed parent screen

There is no vector trace and no pixel text (K9). Ops are drawn bottom to top in list order, in
the op format of jsx/build.jsx. Images the ops place are returned in `assets` (name -> RGBA
array); the builder writes them next to the PSD.
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

from ..runner import specs

SCHEMA = "gui.psd_ops/1"
SHAPE_ROLES = ("button", "panel", "frame", "bar", "tab", "background_ui")
WRAPPER_SUFFIX = " | vùng cuộn"      # a group that only holds scrolled components under one mask: not a component
SURFACE = "surface"                  # the group of a component's own drawing (its recipe)
SO_ROLES = ("icon", "item", "art", "lettering", "background_scene")


# ------------------------------------------------------------------ fonts
def postscript_name(font_file: str | Path) -> str | None:
    """The PostScript name (name id 6) of a TrueType/OpenType font: what Photoshop asks for.
    None when it cannot be read: the caller reports it, it never guesses a font."""
    try:
        data = Path(font_file).read_bytes()
        tables = struct.unpack(">H", data[4:6])[0]
        for i in range(tables):
            tag, _, offset, _ = struct.unpack(">4sIII", data[12 + i * 16:28 + i * 16])
            if tag != b"name":
                continue
            _, count, start = struct.unpack(">HHH", data[offset:offset + 6])
            for j in range(count):
                platform, _, _, name_id, length, where = struct.unpack(
                    ">6H", data[offset + 6 + j * 12:offset + 18 + j * 12])
                if name_id == 6:
                    raw = data[offset + start + where:offset + start + where + length]
                    name = raw.decode("utf-16-be" if platform in (0, 3) else "latin-1").strip("\x00 ")
                    if name:
                        return name
    except (OSError, struct.error, UnicodeDecodeError):
        return None
    return None


def style_key(style: dict) -> tuple:
    """Texts that look alike share a font: same colour, same stroke (width and colour), size within ~15%."""
    size = float(style.get("size") or 0)
    band = int(round(__import__("math").log(size, 1.15))) if size > 0 else 0
    return (str(style.get("color") or "").upper(), int(style.get("stroke") or 0),
            str(style.get("stroke_color") or "").upper(), band)


def _rgb(color: str | None, default=(0, 0, 0)) -> list[int]:
    c = str(color or "").lstrip("#")
    if len(c) != 6:
        return list(default)
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


# ------------------------------------------------------------------ images
def trimmed_clean(arr: np.ndarray) -> np.ndarray | None:
    """A master cut as the sprite is: stray specks and border fragments cleared, then trimmed."""
    from ..sprite import normalize as N

    out = N.clean(np.asarray(arr, dtype=np.uint8))
    return N.trim(out)


def _nine(sprite: np.ndarray, border: dict, w: int, h: int) -> np.ndarray:
    from PIL import Image

    from ..sprite import nineslice as NS

    img = NS.render(Image.fromarray(sprite, "RGBA"), {k: int(border[k]) for k in ("left", "right", "top", "bottom")},
                    max(1, w), max(1, h))
    return np.asarray(img.convert("RGBA"))


# ------------------------------------------------------------------ build
def build(doc: dict, plan: dict, manifest: dict, masters: dict, images, fonts: dict[str, Path],
          recipes: dict[str, dict] | None = None, match_fonts=None) -> dict:
    """The ops of one layout.

    doc       mockups/<layout>.json (gui.layout/2)
    plan      components/plan.json
    manifest  manifest.json
    masters   components/masters.json "components" ({cid: {"path", "size", ...}})
    images    callable(rel path) -> RGBA uint8 array
    fonts     {file name in fonts/: path}
    recipes   {component: checked recipe} (psd/recipe.load_recipe); None or missing = no recipe
    match_fonts  callable(texts without a font) -> {text name: {"file", "postscript", "score", "shared"}}:
              the installed fonts nearest the demo (psd/fonts.choose); None = no substitution
    """
    recipes = recipes or {}
    W, H = (int(v) for v in doc["size"])
    out: dict = {"schema": SCHEMA, "layout": doc["layout"], "size": [W, H], "ops": [], "assets": {},
                 "construction": {}, "not_native": [], "upscaled": [], "problems": [], "fonts": {}, "font_substituted": {},
                 "placeholders_skipped": [p["name"] for p in doc.get("placeholders") or []]}
    ops = out["ops"]
    groups: dict[str, dict] = {}

    bg = doc.get("background") or {}
    if bg.get("kind") == "flat" and bg.get("color") and not _scene_covers(doc, plan, manifest, masters, images, W, H):
        # the ground of the approved assembled screen, as one editable solid layer: without it the PSD
        # canvas is transparent and its PNG render shows the hidden colour of clear pixels (06/12)
        ops.append({"op": "path", "name": "background", "color": _rgb(bg["color"]), "opacity": 100,
                    "subpaths": [[[0, 0], [W, 0], [W, H], [0, H]]]})
    if bg.get("kind") == "backdrop":
        out["assets"]["backdrop"] = images(bg["file"])
        ops.append({"op": "smart", "name": "backdrop", "asset": "backdrop", "box": [0, 0, W, H], "opacity": 100})

    items = sorted(doc["items"], key=lambda i: i.get("z", 0))
    last_of = {i["component"]: i["name"] for i in items}
    fronts = [i for i in items if isinstance(i.get("front"), dict)]
    placed: set[str] = set()
    for item in items:
        cid = item["component"]
        comp = plan["components"][cid]
        src = specs.source_of(plan, cid)
        role = comp["role"]
        x, y, w, h = (int(round(float(item[k]))) for k in ("x", "y", "w", "h"))
        box = [x, y, x + w, y + h]
        group = {"op": "group", "name": item["name"], "children": []}
        entry = manifest["elements"].get(item["element"]) or {}
        if role in SHAPE_ROLES and src in recipes:
            from . import recipe as R

            rec = recipes[src]
            native = (int(rec["size"][0]), int(rec["size"][1]))
            ns = entry.get("nine_slice") if (entry.get("nine_slice") or {}).get("status") == "approved" else None
            mapper = R.nine_mapper(ns, native, tuple(box)) if item.get("mode") == "nine" and ns                 else R.box_mapper(native, tuple(box))
            group["children"].append(R.to_photoshop(rec, "surface", mapper, 100, assets=out["assets"]))
            out["construction"][cid] = "shape"
        elif role in SHAPE_ROLES:
            sprite = images(entry["file"])
            ns = entry.get("nine_slice") if (entry.get("nine_slice") or {}).get("status") == "approved" else None
            nine = item.get("mode") == "nine" and ns
            asset = f"{src}__{w}x{h}" if nine else src            # one image per drawing and size
            if asset not in out["assets"]:
                out["assets"][asset] = _nine(sprite, ns, w, h) if nine else sprite
            group["children"].append({"op": "smart", "name": f"{cid} | chưa native", "asset": asset, "box": box,
                                      "opacity": 100})
            out["construction"][cid] = "smart_object_fallback"
            if cid not in out["not_native"]:
                out["not_native"].append(cid)
        else:
            master = masters.get(src) or {}
            raw = images(master["path"]) if master.get("path") else images(entry["file"])
            img = trimmed_clean(raw) if master.get("path") else raw
            if img is None:
                out["problems"].append({"code": "SO_SOURCE_EMPTY", "component": cid})
                continue
            out["assets"].setdefault(src, img)
            group["children"].append({"op": "smart", "name": cid, "asset": src, "box": box, "opacity": 100})
            out["construction"][cid] = "smart_object_by_role"
            if img.shape[1] < w or img.shape[0] < h:                      # N5: recorded, not an error
                out["upscaled"].append({"component": cid, "source": [img.shape[1], img.shape[0]], "box": [w, h]})
        cb = item.get("clip_box")
        if cb and [round(float(v)) for v in cb] != [0, 0, W, H]:      # a scroll view's mask: the group shows
            cx, cy, cw, ch = (float(v) for v in cb)                    # only what lies inside it
            group["mask_polygon"] = [[cx, cy], [cx + cw, cy], [cx + cw, cy + ch], [cx, cy + ch]]
        ops.append(group)
        groups[item["name"]] = group
        group["_item"] = item
        if last_of.get(cid) == item["name"]:
            for f in fronts:
                if f["front"].get("over") == cid and f["name"] in groups:
                    placed.add(f["name"])
                    piece = next(c for c in groups[f["name"]]["children"] if c["op"] == "smart")
                    ops.append({"op": "smart", "name": f"{f['component']} | phần trước {cid}",
                                "asset": piece["asset"], "box": piece["box"], "opacity": 100,
                                "mask_polygon": [[float(a), float(b)] for a, b in f["front"]["polygon"]]})

    for f in fronts:              # `front` means: drawn BELOW `over`; above it there is nothing to mask
        if f["name"] not in placed:
            out["problems"].append({"code": "FRONT_NOT_BELOW_OVER", "component": f["component"],
                                    "over": f["front"].get("over")})
    _nest(ops, items, groups, plan, W, H, {f["name"] for f in fronts} | {f["front"].get("over") for f in fronts})
    texts = doc.get("texts") or []
    if match_fonts is not None:
        unfonted = [t for t in texts if not (t.get("style") or {}).get("font")]
        chosen = match_fonts(unfonted) if unfonted else {}
    else:
        chosen = {}
    names: dict[str, int] = {}
    for t in texts:
        style = t.get("style") or {}
        font_file = Path(str(style["font"])).name if style.get("font") else None
        ps = postscript_name(fonts[font_file]) if font_file in fonts else None
        if ps is not None:
            out["fonts"][font_file] = ps
        elif not font_file and t["name"] in chosen:      # user 06/12: no kit font -> the nearest installed
            pick = chosen[t["name"]]                     # one, chosen here; ordinary text stays live text
            ps = pick["postscript"]
            out["font_substituted"][t["name"]] = pick
        else:
            out["problems"].append({"code": "FONT_UNREADABLE" if font_file else "FONT_NOT_FOUND",
                                    "text": t["name"], "font": font_file})
        bx, by, bw, bh = (float(v) for v in t["box"])
        # named by its words, as Photoshop names a type layer (user 08/12: "text_1 ... text_23" said nothing)
        label = " ".join(str(t["text"]).split())[:40] or t["name"]
        names[label] = names.get(label, 0) + 1
        label = label if names[label] == 1 else f"{label} #{names[label]}"
        op = {"op": "text", "name": label, "text": t["text"], "font": ps, "size": int(style.get("size") or bh),
              "color": _rgb(style.get("color")), "center": [bx + bw / 2, by + bh / 2], "max_width": bw,
              "stroke": int(style.get("stroke") or 0), "stroke_color": _rgb(style.get("stroke_color"), (255, 255, 255)),
              "align": style.get("align") or "center"}
        parent = groups.get(t.get("of") or "") or _text_parent(t, items, groups, W, H)
        (parent["children"] if parent else ops).append(op)
    _wrap_scroll(ops, doc)
    for g in groups.values():
        g.pop("_item", None)
    return out


# ------------------------------------------------------------------ structure (user 08/12, point 5)
# A component's text and icons belong in its group, the cards in the panel, the scrolled items in ONE group with
# one mask: the user's PSDs are nested, the skill's had 63 flat top-level entries. Nesting never changes what is
# drawn: an item moves into a group only when nothing drawn between the group and it overlaps it.

def _area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _inter(a, b):
    return [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]


def _box(item) -> list[float]:
    x, y, w, h = (float(item[k]) for k in ("x", "y", "w", "h"))
    b = [x, y, x + w, y + h]
    cb = item.get("clip_box")
    if cb:                                    # a scrolled item counts by what its viewport shows
        cx, cy, cw, ch = (float(v) for v in cb)
        b = _inter(b, [cx, cy, cx + cw, cy + ch])
    return b


def _scene_covers(doc, plan, manifest, masters, images, W, H) -> bool:
    """An opaque background scene over the whole canvas: the flat `background` layer under it is never seen
    (user 08/12: a solid 1673x943 layer under the scene)."""
    for item in doc["items"]:
        comp = plan["components"].get(item["component"]) or {}
        if comp.get("role") != "background_scene":
            continue
        if [int(round(float(item[k]))) for k in ("x", "y", "w", "h")] != [0, 0, W, H]:
            continue
        src = specs.source_of(plan, item["component"])
        master = masters.get(src) or {}
        entry = manifest["elements"].get(item["element"]) or {}
        rel = master.get("path") or entry.get("file")
        if rel:
            try:
                if int(images(rel)[..., 3].min()) >= 250:
                    return True
            except (OSError, KeyError, IndexError):
                return False
    return False


def _nest(ops: list[dict], items: list[dict], groups: dict, plan: dict, W: int, H: int, keep_flat: set) -> None:
    canvas = W * H
    boxes = {i["name"]: _box(i) for i in items}
    z = {i["name"]: float(i.get("z", 0)) for i in items}
    parent: dict[str, str] = {}

    def inside(name, anc):
        while name in parent:
            name = parent[name]
            if name == anc:
                return True
        return False

    for b in items:
        nb = b["name"]
        if nb in keep_flat or _area(boxes[nb]) <= 0:
            continue
        best = None
        for a in items:
            na = a["name"]
            if na == nb or na in keep_flat or z[na] >= z[nb]:
                continue
            if (plan["components"].get(a["component"]) or {}).get("role") not in SHAPE_ROLES:
                continue
            aa, ab = _area(boxes[na]), _area(boxes[nb])
            if aa >= 0.9 * canvas or ab >= 0.6 * aa or _area(_inter(boxes[na], boxes[nb])) < 0.5 * ab:
                continue
            if best is None or aa < _area(boxes[best]):
                best = na
        if best is None:
            continue
        between = [c["name"] for c in items if z[best] < z[c["name"]] < z[nb] and not inside(c["name"], best)]
        if any(_area(_inter(boxes[c], boxes[nb])) > 0 for c in between):
            continue                          # something drawn between them covers it: keep the drawing order
        parent[nb] = best
    if not parent:
        return
    for nb, na in sorted(parent.items(), key=lambda kv: z[kv[0]]):
        groups[na]["children"].append(groups[nb])
    moved = {id(groups[n]) for n in parent}
    ops[:] = [op for op in ops if id(op) not in moved]


def _text_parent(t: dict, items: list[dict], groups: dict, W: int, H: int):
    """The group a text belongs in: the smallest item that holds it (its centre and >= 80% of its box), when
    nothing drawn above that item covers the text."""
    bx, by, bw, bh = (float(v) for v in t["box"])
    tb = [bx, by, bx + bw, by + bh]
    best = None
    for i in items:
        b = _box(i)
        if _area(b) >= 0.9 * W * H or _area(_inter(b, tb)) < 0.8 * _area(tb):
            continue
        if not (b[0] <= bx + bw / 2 <= b[2] and b[1] <= by + bh / 2 <= b[3]):
            continue
        if best is None or _area(b) < _area(_box(best)):
            best = i
    if best is None or best["name"] not in groups:
        return None
    holder = groups[best["name"]]

    def contains(g, target):
        return any(c is target or (c.get("op") == "group" and contains(c, target)) for c in g.get("children") or [])

    for i in items:                            # an item above the holder that covers the text keeps it on top
        if float(i.get("z", 0)) > float(best.get("z", 0)) and _area(_inter(_box(i), tb)) > 0 \
                and not contains(holder, groups.get(i["name"])):
            return None
    return holder


def _wrap_scroll(ops: list[dict], doc: dict) -> None:
    """Siblings in one scroll viewport go into ONE group named after the viewport, with one mask (user 08/12:
    the mask sat on three scattered groups). A sibling joins the run when it carries the viewport's mask or lies
    inside it; the run stays contiguous, so the drawing order does not change."""
    masks = {m["name"]: m for m in doc.get("masks") or []}

    def strip(g, poly):
        for c in g.get("children") or []:
            if c.get("mask_polygon") == poly:
                c.pop("mask_polygon")
            strip(c, poly)

    def walk(children):
        # outer lists first: a run wrapped here strips the viewport's mask from everything inside it
        i = 0
        while i < len(children):
            c = children[i]
            item = c.get("_item") or {}
            if c.get("op") != "group" or not c.get("mask_polygon") or item.get("clip") not in masks:
                i += 1
                continue
            poly = c["mask_polygon"]
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            rect = [min(xs), min(ys), max(xs), max(ys)]

            def joins(op):
                it = op.get("_item") or {}
                if op.get("op") != "group" or not it:
                    return False
                if op.get("mask_polygon") == poly:
                    return True
                b = _box(it)
                return not op.get("mask_polygon") and b[0] >= rect[0] - 1 and b[1] >= rect[1] - 1 \
                    and b[2] <= rect[2] + 1 and b[3] <= rect[3] + 1
            lo = i
            while lo > 0 and joins(children[lo - 1]):
                lo -= 1
            hi = i
            while hi + 1 < len(children) and joins(children[hi + 1]):
                hi += 1
            run = children[lo:hi + 1]
            if len(run) == 1:                       # one item alone keeps its own mask
                i += 1
                continue
            for r in run:
                r.pop("mask_polygon", None)
                strip(r, poly)
            wrapper = {"op": "group", "name": f"{item['clip']}{WRAPPER_SUFFIX}", "children": run, "mask_polygon": poly}
            children[lo:hi + 1] = [wrapper]
            i = lo + 1
        for c in children:
            if c.get("op") == "group":
                walk(c["children"])

    walk(ops)


def build_for_kit(kit, layout: str, photoshop_fonts: set[str] | None = None) -> dict:
    """build() with the kit's own files. `photoshop_fonts`: the PostScript names the selected Photoshop
    knows; when given, a font is chosen only among them (a font the machine has but that Photoshop
    does not list would stop the build at the first text)."""
    from ..kit import paths

    doc = kit.read_json(f"{paths.MOCKUPS_DIR}/{layout}.json")
    plan = kit.read_json(paths.PLAN)
    manifest = kit.read_json(paths.MANIFEST)
    masters = (kit.read_json_opt(paths.MASTERS) or {}).get("components") or {}
    fonts_dir = kit.path("fonts")
    fonts = {p.name: p for p in fonts_dir.glob("*") if p.suffix.lower() in (".ttf", ".otf")} if fonts_dir.is_dir() else {}

    def images(rel: str) -> np.ndarray:
        from PIL import Image

        with Image.open(kit.path(rel)) as im:
            return np.asarray(im.convert("RGBA")).copy()

    def match_fonts(texts: list[dict]) -> dict:
        from . import fonts as F

        demo = images(doc["target"]["path"])
        rows = []
        for t in texts:
            x, y, w, h = (int(round(float(v))) for v in t["box"])
            st = t.get("style") or {}
            rows.append({"name": t["name"], "text": t["text"], "crop": demo[max(0, y):y + h, max(0, x):x + w],
                         "color": _rgb(st.get("color")) if st.get("color") else None,
                         "style": style_key(st)})
        def known(p):
            ps = postscript_name(p)
            return ps if ps and (photoshop_fonts is None or ps in photoshop_fonts) else None

        return F.choose(rows, F.installed(), known)

    from . import recipe as R

    recipes = {}
    for cid, comp in plan["components"].items():
        if comp.get("role") in SHAPE_ROLES:
            rec = R.load_recipe(kit, cid)
            if rec is not None:
                recipes[cid] = rec
    # user 08/12: a colour variant shares its base's layer structure; only the colours change. A variant with no
    # recipe of its own takes the base's, recoloured with the plan's pairs, when it matches the variant's sprite.
    from ..sprite import recolor as RC

    variants = {}
    for cid, comp in plan["components"].items():
        master = comp.get("master") or {}
        if comp.get("role") not in SHAPE_ROLES or cid in recipes or master.get("kind") != "variant":
            continue
        base = recipes.get(master.get("of"))
        entry = next((e for e in manifest["elements"].values() if e.get("component") == cid), None)
        if base is None or not entry:
            continue
        sprite = images(entry["file"])
        # user 09/12: a variant shorter or longer than its base is the base stretched by the base's 9-slice
        base_entry = next((e for e in manifest["elements"].values() if e.get("component") == master.get("of")), {})
        ns = base_entry.get("nine_slice") if (base_entry.get("nine_slice") or {}).get("status") == "approved" else None
        border = {k: ns[k] for k in ("left", "right", "top", "bottom")} if ns and all(k in ns for k in (
            "left", "right", "top", "bottom")) else None
        rv = R.refit(RC.recolor_recipe(base, master.get("colors") or []), (sprite.shape[1], sprite.shape[0]), border)
        if R.check(rv, sprite)["verdict"] != "block":
            recipes[cid] = rv
            variants[cid] = master.get("of")
    res = build(doc, plan, manifest, masters, images, fonts, recipes=recipes, match_fonts=match_fonts)
    res["variant_recipes"] = variants
    return res
