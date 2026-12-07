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
    if bg.get("kind") == "flat" and bg.get("color"):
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
            group["children"].append(R.to_photoshop(rec, "surface", mapper, 100))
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
    texts = doc.get("texts") or []
    if match_fonts is not None:
        unfonted = [t for t in texts if not (t.get("style") or {}).get("font")]
        chosen = match_fonts(unfonted) if unfonted else {}
    else:
        chosen = {}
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
        op = {"op": "text", "name": t["name"], "text": t["text"], "font": ps, "size": int(style.get("size") or bh),
              "color": _rgb(style.get("color")), "center": [bx + bw / 2, by + bh / 2], "max_width": bw,
              "stroke": int(style.get("stroke") or 0), "stroke_color": _rgb(style.get("stroke_color"), (255, 255, 255)),
              "align": style.get("align") or "center"}
        parent = groups.get(t.get("of") or "")
        (parent["children"] if parent else ops).append(op)
    return out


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
            rows.append({"name": t["name"], "text": t["text"], "crop": demo[max(0, y):y + h, max(0, x):x + w],
                         "color": _rgb((t.get("style") or {}).get("color")) if (t.get("style") or {}).get("color") else None})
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
    return build(doc, plan, manifest, masters, images, fonts, recipes=recipes, match_fonts=match_fonts)
