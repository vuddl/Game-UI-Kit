"""Gates of the first $export stages (design 01, 3.4): the export brief and the
component plan.

data.brief_schema     briefs/export.json is a gui.brief.export/2 the form wrote.
data.component_plan   components/plan.json follows the production rules that can
                      be checked before any image is generated (K3/M4, S2/N4,
                      S3/N3, SX-051/052/055).
Both read the kit; neither trusts a flag in the file it checks.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import GateResult, gate
from ._data_common import first_path, load_json_opt, sha256_file
from ._params import typed

BRIEF_SCHEMA = "gui.brief.export/2"
PLAN_SCHEMA = "gui.plan/2"
FORMATS = ("sprites_png", "ui_kit", "components_psd", "screen_psd", "zip")
PSD_FORMATS = ("components_psd", "screen_psd")
STATES = ("pressed", "disabled")
FIDELITY_MODES = ("standard", "redraw")
LEGACY_BRIEF_FIELDS = ("quality_required", "draft", "art", "screens")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_NAME = re.compile(r"^[a-z0-9][a-z0-9_]*$")


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _size(v: Any) -> bool:
    return isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, int) and not isinstance(x, bool)
                                                                and x > 0 for x in v)


def _rel_file(kit: Path, rel: Any) -> Path | None:
    """<kit>/<rel> when rel is a relative path that stays inside the kit, else None."""
    if not isinstance(rel, str) or not rel or re.match(r"^([a-zA-Z]:|[\\/])", rel):
        return None
    if ".." in rel.replace("\\", "/").split("/"):
        return None
    return kit / rel


class _Problems:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, code: str, message: str, **where: Any) -> None:
        self.items.append({"code": code, "message": message, **{k: v for k, v in where.items() if v is not None}})

    @property
    def codes(self) -> list[str]:
        return list(dict.fromkeys(p["code"] for p in self.items))


# ---------------------------------------------------------------- brief

@gate("data.brief_schema")
@typed(formats="str_list", states="str_list")
def brief_schema(spec, params):
    """briefs/export.json is a complete gui.brief.export/2 (design 3.5.2, 6.1).

    Kit input. Codes:
    BRIEF_MISSING            no briefs/export.json.
    BRIEF_SCHEMA_INVALID     not an object with schema gui.brief.export/2, or a
                             required field is absent / of the wrong type.
    BRIEF_LEGACY_FIELD       a field of the old brief (quality_required, draft,
                             art, screens): QA is never a switch (N9), a draft
                             is never a brief (G19).
    BRIEF_FORMAT_INVALID     no format, a format outside params.formats (unity is
                             not offered, Đ7), zip alone, sprites_png with ui_kit.
    BRIEF_SOURCE_INVALID     no source, or a source without screen / layout /
                             image{path, sha256} / size / fidelity_mode /
                             approval_id; `layouts` is not the list of source layouts.
    BRIEF_LAYOUT_DUPLICATE   two sources with one layout stem (the layout is the
                             ONE key of every later artifact, G10).
    BRIEF_STATE_INVALID      requested_states outside params.states (M4).
    BRIEF_IMAGE_MISSING      a source image is not in the kit.
    BRIEF_IMAGE_CHANGED      a source image has another sha256 or size than recorded.
    BRIEF_PHOTOSHOP_MISSING  a PSD format without photoshop{path, version,
                             consent_id} or psd.background (image | redraw).
    """
    kit = first_path(spec["path"])
    if not (kit / "briefs" / "export.json").is_file():
        return GateResult.failed("BRIEF_MISSING", note="briefs/export.json does not exist")
    brief = load_json_opt(kit / "briefs" / "export.json")
    if not isinstance(brief, dict) or brief.get("schema") != BRIEF_SCHEMA:
        return GateResult.failed("BRIEF_SCHEMA_INVALID",
                                 note=f"schema is {brief.get('schema') if isinstance(brief, dict) else None!r}")
    P = _Problems()
    for name, kind in (("submission_id", str), ("submitted", str), ("formats", list), ("sources", list),
                       ("layouts", list), ("requested_states", list), ("source", str)):
        if not isinstance(brief.get(name), kind):
            P.add("BRIEF_SCHEMA_INVALID", f"thiếu trường {name} hoặc sai kiểu", field=name)
    for name in LEGACY_BRIEF_FIELDS:
        if name in brief:
            P.add("BRIEF_LEGACY_FIELD", f"trường của brief cũ: {name}", field=name)
    if P.items:
        return GateResult.failed(*P.codes, problems=P.items)

    allowed = list(params.get("formats") or FORMATS)
    formats = brief["formats"]
    if not formats or any(f not in allowed for f in formats) or len(set(formats)) != len(formats):
        P.add("BRIEF_FORMAT_INVALID", "định dạng xuất trống, trùng hoặc không được hỗ trợ", formats=formats)
    if "zip" in formats and len(formats) < 2:
        P.add("BRIEF_FORMAT_INVALID", "zip cần đi cùng ít nhất một định dạng khác")
    if "sprites_png" in formats and "ui_kit" in formats:
        P.add("BRIEF_FORMAT_INVALID", "sprites_png và ui_kit không chọn cùng nhau")
    states = brief["requested_states"]
    ok_states = list(params.get("states") or STATES)
    if any(s not in ok_states for s in states):
        P.add("BRIEF_STATE_INVALID", "requested_states có trạng thái không được hỗ trợ", states=states)

    from PIL import Image

    seen: dict[str, int] = {}
    sources = brief["sources"]
    if not sources:
        P.add("BRIEF_SOURCE_INVALID", "brief không có ảnh nguồn nào")
    for n, s in enumerate(sources):
        where = f"sources[{n}]"
        image = s.get("image") if isinstance(s, dict) else None
        ok = (isinstance(s, dict) and isinstance(s.get("screen"), str) and _NAME.match(s["screen"])
              and isinstance(s.get("layout"), str) and _NAME.match(s["layout"])
              and isinstance(image, dict) and isinstance(image.get("path"), str)
              and isinstance(image.get("sha256"), str) and _SHA.match(image["sha256"])
              and _size(s.get("size")) and s.get("fidelity_mode") in FIDELITY_MODES
              and isinstance(s.get("approval_id"), str) and s["approval_id"])
        if not ok:
            P.add("BRIEF_SOURCE_INVALID", "nguồn thiếu screen/layout/image/size/fidelity_mode/approval_id", where=where)
            continue
        if s["layout"] in seen:
            P.add("BRIEF_LAYOUT_DUPLICATE", f"layout {s['layout']} xuất hiện hai lần", where=where)
        seen[s["layout"]] = n
        f = _rel_file(kit, image["path"])
        if f is None or not f.is_file():
            P.add("BRIEF_IMAGE_MISSING", f"không thấy ảnh nguồn {image['path']}", where=where)
            continue
        try:
            with Image.open(f) as im:
                measured = [im.width, im.height]
        except Exception:
            measured = None
        if sha256_file(f) != image["sha256"] or measured != list(s["size"]):
            P.add("BRIEF_IMAGE_CHANGED", f"ảnh nguồn {image['path']} đã đổi so với lúc gửi form", where=where,
                  measured=measured, recorded=list(s["size"]))
    if [s.get("layout") for s in sources if isinstance(s, dict)] != brief["layouts"]:
        P.add("BRIEF_SOURCE_INVALID", "layouts không trùng danh sách layout của sources")

    if set(formats) & set(PSD_FORMATS):
        ps, psd = brief.get("photoshop"), brief.get("psd")
        if not (isinstance(ps, dict) and isinstance(ps.get("path"), str) and ps["path"]
                and isinstance(ps.get("version"), str) and isinstance(ps.get("consent_id"), str) and ps["consent_id"]
                and isinstance(psd, dict) and psd.get("background") in ("image", "redraw")):
            P.add("BRIEF_PHOTOSHOP_MISSING", "xuất PSD cần bản Photoshop đã chọn, đồng ý script và lựa chọn background")
    details = {"formats": formats, "layouts": brief["layouts"], "requested_states": states,
               "submission_id": brief["submission_id"]}
    if P.items:
        return GateResult.failed(*P.codes, problems=P.items, **details)
    return GateResult.passed(**details)


# ----------------------------------------------------------------- plan

ROLES = ("button", "panel", "frame", "bar", "tab", "icon", "item", "art", "lettering",
         "background_ui", "background_scene", "backdrop")
LAYERS = ("base", "screen")
MASTER_KINDS = ("generate", "reuse", "crop_clean", "derived", "variant")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
CONSTRUCTIONS = ("shape", "smart_object_by_role", "smart_object_fallback")
SMART_OBJECT_ROLES = ("icon", "item", "art", "lettering", "background_scene")
STRETCH_ROLES = ("button", "panel", "frame", "bar", "tab", "background_ui", "backdrop")
TEXT_MODES = ("none", "live", "lettering")
NINE_STATUSES = ("proposed", "approved", "rejected")
PARTS = ("frame", "surface", "icon", "item", "art", "badge", "text", "number", "track", "fill", "thumb",
         "background", "lettering")
_BODY = [{"frame"}, {"surface"}, {"frame", "surface"}]
# role -> the sets of visual parts ONE sprite of that role may hold (SX-051)
ROLE_PARTS = {
    "button": _BODY, "panel": _BODY, "tab": _BODY, "frame": _BODY + [{"badge"}],
    "bar": [{"track"}, {"fill"}, {"thumb"}],
    "icon": [{"icon"}, {"badge"}], "item": [{"item"}], "art": [{"art"}], "lettering": [{"lettering"}],
    "background_ui": [{"background"}], "background_scene": [{"background"}], "backdrop": [{"background"}],
}
_STATE_SUFFIX = re.compile(r"_(pressed|disabled|hover|selected|normal)$")


def _backdrop_problem(kit: Path, master: dict, by_layout: dict, used: set, boxes: list) -> str | None:
    """T5 / SX-089: a popup backdrop is DERIVED from the approved parent screen (parent x 0.2,
    no blur); it is never generated, reused or cut from the popup image itself."""
    if master.get("kind") != "derived":
        return "backdrop phải là master derived từ màn parent đã duyệt (không gen, không cắt từ popup)"
    parent_layout, parent = master.get("parent_layout"), master.get("parent")
    if isinstance(parent_layout, str):
        if parent_layout not in by_layout or parent_layout in used:
            return "parent_layout phải là một layout KHÁC của brief (màn parent trước khi mở popup)"
    elif isinstance(parent, dict):
        f = _rel_file(kit, parent.get("path"))
        if f is None or not f.is_file() or sha256_file(f) != parent.get("sha256"):
            return "parent cần path (ảnh trong kit) và sha256 đúng"
        from ..ask import approvals as AP

        eff = AP.effective(kit)
        approved = {a["sha256"] for r in eff["records"].values()
                    if r["kind"] in AP.TARGET_KINDS and r["answer"]["value"] == "approve" for a in r["approved"]}
        if parent["sha256"] not in approved:
            return "ảnh parent chưa được người dùng duyệt (sổ duyệt không có sha256 này)"
    else:
        return "backdrop cần master.parent_layout (layout parent trong brief) hoặc master.parent {path, sha256}"
    for box, size in boxes:
        if [round(v) for v in box] != [0, 0, size[0], size[1]]:
            return "backdrop phủ trọn canvas: box phải là [0, 0, rộng, cao] của màn"
    return None


def ceil4(v: float) -> int:
    n = int(-(-float(v) // 1))
    return n + (-n) % 4


def _built_in_ok(value: Any, role: Any, box: list[float], tol: float = 2.0) -> bool:
    """`built_in` of a container placement: regions of its inside drawn by its own sprite (a title band
    merged in, user 07/12). Each a box inside the placement box (± tol px) and a note string."""
    from ._plan_coverage import CONTAINERS

    if role not in CONTAINERS or not isinstance(value, list) or not value or len(value) > 8:
        return False
    for m in value:
        b = _box(m.get("box")) if isinstance(m, dict) else None
        if b is None or not isinstance(m.get("note", ""), str):
            return False
        if b[0] < box[0] - tol or b[1] < box[1] - tol or b[0] + b[2] > box[0] + box[2] + tol                 or b[1] + b[3] > box[1] + box[3] + tol:
            return False
    return True


def _front_ok(front: Any, cid: str, layout: str, box: list[float], comps: dict, placement_z: Any = None) -> bool:
    """A placement's `front`: the polygon part of it shows in front of `over` (a sprite mask)."""
    if not isinstance(front, dict) or not isinstance(front.get("over"), str) or front["over"] == cid:
        return False
    over = comps.get(front["over"])
    there = [q for q in (over.get("placements") or []) if isinstance(q, dict) and q.get("layout") == layout] \
        if isinstance(over, dict) else []
    if not there:
        return False
    zs = [q.get("z") for q in there if _num(q.get("z"))]
    if _num(placement_z) and zs and float(placement_z) >= max(float(z) for z in zs):
        return False                      # `front` lies BELOW `over`: above it nothing would be masked
    poly = front.get("polygon")
    if not isinstance(poly, list) or len(poly) < 3 or not all(
            isinstance(pt, list) and len(pt) == 2 and all(_num(v) for v in pt) for pt in poly):
        return False
    xs, ys = [float(pt[0]) for pt in poly], [float(pt[1]) for pt in poly]
    return min(xs) < box[0] + box[2] and max(xs) > box[0] and min(ys) < box[1] + box[3] and max(ys) > box[1]


def _box(v: Any) -> list[float] | None:
    if isinstance(v, (list, tuple)) and len(v) == 4 and all(_num(x) for x in v) and v[2] > 0 and v[3] > 0:
        return [float(x) for x in v]
    return None


def _iou(a: list[float], b: list[float]) -> float:
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


def _source(comps: dict, cid: str) -> str:
    """The component whose master `cid` is drawn with (follows master.kind derived / of)."""
    seen = set()
    while isinstance(comps.get(cid), dict) and cid not in seen:
        m = comps[cid].get("master") if isinstance(comps[cid].get("master"), dict) else {}
        if m.get("kind") != "derived" or comps[cid].get("role") == "backdrop" or m.get("of") not in comps:
            break
        seen.add(cid)
        cid = m["of"]
    return cid


def axes_of(comp: dict) -> str:
    st = comp.get("stretchable")
    axes = st.get("axes") if isinstance(st, dict) else None
    return "".join(a for a in "xy" if isinstance(axes, str) and a in axes.lower())


def max_placement(comp: dict) -> list[int] | None:
    """Largest width and largest height over the placements (per axis)."""
    boxes = [b for b in (_box(p.get("box")) for p in comp.get("placements") or [] if isinstance(p, dict)) if b]
    if not boxes:
        return None
    return [int(round(max(b[2] for b in boxes))), int(round(max(b[3] for b in boxes)))]


def function_key(cid: str, screen_tokens: list[str]) -> str:
    """The id without screen names and without a trailing instance number
    (N3: `icon_close_pause` and `icon_close_settings` are one function)."""
    key = cid
    for tok in sorted(screen_tokens, key=len, reverse=True):
        key = re.sub(rf"(^|_){re.escape(tok)}(?=_|$)", "", key)
    key = re.sub(r"_\d+$", "", key)
    return re.sub(r"__+", "_", key).strip("_")


def _crop_hash(image, box: list[float], min_side: int):
    """pHash of the demo crop of a placement, or None when the crop is too small or flat to compare."""
    import imagehash
    import numpy as np

    x0, y0 = max(0, int(box[0])), max(0, int(box[1]))
    x1, y1 = min(image.width, int(box[0] + box[2])), min(image.height, int(box[1] + box[3]))
    if x1 - x0 < min_side or y1 - y0 < min_side:
        return None
    crop = image.crop((x0, y0, x1, y1)).convert("L")
    if float(np.asarray(crop, dtype=np.float32).std()) < 8.0:
        return None
    return imagehash.phash(crop)


def _sheet_over_capacity(members: list, n: int, comps: dict, params: dict) -> dict | None:
    """Review B9: can `n` generated images hold the sheet's components, each at least at its
    largest placement? The image tool does not choose the size (about 1024-2172 px a side):
    the shorter side is assumed `sheet_side_px` (1024). The components are split in n runs
    as export/masters.sheet_parts does; a run fits when every element (+ the gap) fits an image of
    `sheet_side_px` x `sheet_long_side_px` (either way round: the tool draws landscape and
    portrait images) and the summed areas fill at most `sheet_pack_ratio` of the square of the
    short side. A background_scene alone in its sheet fits when, scaled down by
    `background_upscale_max_ratio` (user 06/12), it fits the image without a gap. A run with an element
    wider than the short side fits when the elements, drawn up to `sheet_upscale_max_ratio` smaller,
    fit in rows in the landscape or portrait image (user 06/12).
    An element that does not fit even alone cannot be helped by more images: its part is reported
    in "too_large" ([component, w, h]) and need_images is None.
    -> None, or {"side_px", "long_side_px", "parts", "need_images", "too_large"}."""
    side = float(params.get("sheet_side_px", 1024))
    long_side = max(side, float(params.get("sheet_long_side_px", side)))
    ratio = float(params.get("sheet_pack_ratio", 0.5))
    gap = float(params.get("sheet_gap_px", 48))
    bg_up = float(params.get("background_upscale_max_ratio", 1.25))
    sizes = [max_placement(comps[m]) or [0, 0] for m in members]
    # user 06/12: a full-screen background scene alone in its sheet is drawn edge to edge (no gap) and
    # may be scaled up to `background_upscale_max_ratio` to cover its placement
    scene = len(members) == 1 and comps[members[0]].get("role") == "background_scene"

    def alone(w: float, h: float) -> bool:
        if scene:
            a, b = sorted((w / bg_up, h / bg_up))
            return a <= side and b <= long_side
        a, b = sorted((w + 2 * gap, h + 2 * gap))
        return a <= side and b <= long_side

    sheet_up = float(params.get("sheet_upscale_max_ratio", 1.05))

    def shelf(chunk: list, W: float, H: float) -> bool:
        """Rows of elements (tallest first), drawn up to `sheet_upscale_max_ratio` smaller, in a W x H image."""
        k = 1.0 / max(1.0, sheet_up)
        row = 0.0
        x, y = gap, gap
        for w, h in sorted(((w * k, h * k) for w, h in chunk), key=lambda t: -t[1]):
            if w + 2 * gap > W:
                return False
            if x + w + gap > W:
                x, y, row = gap, y + row + gap, 0.0
            x, row = x + w + gap, max(row, h)
        return y + row + gap <= H          # geometry with the gaps: the area rule is for many small loose elements

    def fits(chunk: list) -> bool:
        if len(chunk) == 1:
            return alone(*chunk[0])
        area = sum((w + gap) * (h + gap) for w, h in chunk)
        if all(max(w, h) + 2 * gap <= side for w, h in chunk) and area <= ratio * side * side:
            return True
        # user 06/12: an element wider than the short side may share an image with others, laid out in rows
        # in the landscape or portrait image, drawn at most `sheet_upscale_max_ratio` smaller
        return any(max(w, h) + 2 * gap > side for w, h in chunk) and (shelf(chunk, long_side, side)
                                                                       or shelf(chunk, side, long_side))

    def runs(k: int) -> list:
        k = max(1, min(k, len(sizes)))
        size = -(-len(sizes) // k)
        return [sizes[i * size:(i + 1) * size] for i in range(k) if sizes[i * size:(i + 1) * size]]

    bad = [i + 1 for i, chunk in enumerate(runs(n)) if not fits(chunk)]
    if not bad:
        return None
    too_large = [[m, int(w), int(h)] for m, (w, h) in zip(members, sizes) if not alone(w, h)]
    need = None if too_large else next((k for k in range(n + 1, len(sizes) + 1) if all(fits(c) for c in runs(k))),
                                       len(sizes))
    return {"side_px": int(side), "long_side_px": int(long_side), "parts": bad, "need_images": need,
            "too_large": too_large}


def _size_rules(P, cid, es, axes, boxes, compact, compact_floor, oversize) -> None:
    """N4 / N1: the export size against the placements it is drawn at (a base: its own and its variants')."""
    def ceil4(v):
        return int(-(-float(v) // 4) * 4)
    mw, mh = max(b[2] for _, b in boxes), max(b[3] for _, b in boxes)
    mins = [min(b[2] for _, b in boxes), min(b[3] for _, b in boxes)]
    for i, axis in enumerate("xy"):
        biggest = (mw, mh)[i]
        if axis in axes:
            limit = compact * biggest if biggest > compact_floor else ceil4(biggest)
            if es[i] > ceil4(mins[i]) or es[i] > limit:
                P.add("EXPORT_SIZE_NOT_OPTIMAL",
                      f"trục {axis} giãn được: xuất bản gọn (giữ hai đầu/góc), không lớn hơn chỗ đặt nhỏ nhất "
                      f"và ≤ {compact:g} × chỗ đặt lớn nhất", component=cid, axis=axis, export=es[i],
                      smallest=mins[i], largest=biggest)
        elif es[i] > oversize * biggest and es[i] > ceil4(biggest):     # N1: the pad to 4 is not oversize
            P.add("EXPORT_SIZE_OVERSIZED", f"trục {axis}: {es[i]} px lớn hơn {oversize:g} × chỗ đặt lớn nhất "
                  f"({biggest:g} px)", component=cid, axis=axis, export=es[i], largest=biggest)
        elif es[i] != ceil4(biggest):
            P.add("EXPORT_SIZE_NOT_OPTIMAL", f"trục {axis} không giãn: export phải là {ceil4(biggest)} px "
                  "(chỗ đặt lớn nhất, đệm cho chia hết 4)", component=cid, axis=axis, export=es[i], largest=biggest)


FAMILY_ROLES = ("button", "tab", "frame", "panel", "bar", "background_ui")


def _edges(im):
    import numpy as np
    from scipy.ndimage import gaussian_filter

    g = np.asarray(im.convert("L")).astype(float)
    gy, gx = np.gradient(g)
    return gaussian_filter(np.hypot(gx, gy), 1.5)


def _ssim(a, b) -> float:
    """Correlation of two edge maps (zero mean): SSIM rated two mostly empty maps alike (a flat button and a
    flat ellipse 0.49); correlation rates where the edges lie (0.27 for those, 0.92 for one button in two colours)."""
    a = a - a.mean()
    b = b - b.mean()
    den = float(((a * a).sum() * (b * b).sum()) ** 0.5)
    return float((a * b).sum() / den) if den > 1e-9 else 0.0


def _shape_similarity(a, b) -> tuple[str, float]:
    """How alike two crops are in SHAPE, colour left out, allowing a 9-slice stretch (user 08/12: the red close
    button is the claim button shortened, its ends and corners unchanged). Luminance edges, normalised, at one
    scale: the whole crop at one size, or along x the left and right end caps at one height, or along y the
    top and bottom caps at one width. -> (best way: "" | "x" | "y", SSIM of it)."""
    from PIL import Image

    N, CAP = 96, 0.3
    c = int(CAP * N)

    def caps(A, B):
        ea = _edges(A.resize((max(int(A.width * N / A.height), N), N), Image.LANCZOS))
        eb = _edges(B.resize((max(int(B.width * N / B.height), N), N), Image.LANCZOS))
        return min(_ssim(ea[:, :c], eb[:, :c]), _ssim(ea[:, -c:], eb[:, -c:]))
    rot = Image.Transpose.ROTATE_90
    opts = {"": _ssim(_edges(a.resize((N, N), Image.LANCZOS)), _edges(b.resize((N, N), Image.LANCZOS))),
            "x": caps(a, b), "y": caps(a.transpose(rot), b.transpose(rot))}
    way = max(opts, key=opts.get)
    return way, opts[way]


def _colour_difference(a, b) -> float:
    import numpy as np
    from skimage.color import rgb2lab

    la = rgb2lab(np.asarray(a).astype(float) / 255).reshape(-1, 3).mean(0)
    lb = rgb2lab(np.asarray(b).astype(float) / 255).reshape(-1, 3).mean(0)
    return float(np.sqrt(((la - lb) ** 2).sum()))


def _variants_not_declared(P, comps: dict, first_crop: dict, images: dict, params: dict) -> None:
    """User 08/12: structural components with one shape in other colours (the yellow claim, green purchase and red
    close buttons; the gold tab and the purple tabs) are ONE family, also when one is the other stretched or
    shortened by its 9-slice: one base, the others `variant` of it. Families are the linked pairs; the base is the
    member with the largest placement. A member planned as its own drawing is VARIANT_NOT_DECLARED."""
    shape_min = float(params.get("variant_shape_min", 0.45))
    colour_min = float(params.get("variant_colour_min", 15.0))

    def family(cid):
        m = comps[cid].get("master") or {}
        return m.get("of") if m.get("kind") in ("variant", "derived") and m.get("of") in comps else cid
    ids = sorted(c for c in first_crop if comps[c].get("role") in FAMILY_ROLES and images.get(first_crop[c][0]))
    crops = {}
    for cid in ids:
        layout, (x, y, w, h) = first_crop[cid]
        crops[cid] = images[layout].crop((int(x), int(y), int(x + w), int(y + h)))
    parent = {c: c for c in ids}

    def root(c):
        while parent[c] != c:
            c = parent[c]
        return c
    link: dict = {}
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if comps[a]["role"] != comps[b]["role"] or sorted(comps[a].get("parts") or []) != sorted(comps[b].get("parts") or []):
                continue                          # a variant is the same drawing: one role and the same parts
            way, shape = _shape_similarity(crops[a], crops[b])
            if shape >= shape_min and _colour_difference(crops[a], crops[b]) >= colour_min:
                parent[root(a)] = root(b)
                link[(a, b)] = link[(b, a)] = (way, round(shape, 3))
    groups: dict = {}
    for c in ids:
        groups.setdefault(root(c), []).append(c)
    for members in groups.values():
        if len(members) < 2:
            continue
        area = {c: crops[c].width * crops[c].height for c in members}
        base = max(members, key=lambda c: (area[c], len(comps[c].get("placements") or []), c))
        for var in sorted(members):
            if var == base or family(var) == family(base):
                continue
            way, shape = link.get((base, var)) or _shape_similarity(crops[base], crops[var])
            bw, bh, vw, vh = crops[base].width, crops[base].height, crops[var].width, crops[var].height
            # a few pixels of measuring are one size; a real difference along one side is the 9-slice stretch
            stretch = way if max(bw / vw, vw / bw, bh / vh, vh / bh) > 1.06 else ""
            P.add("VARIANT_NOT_DECLARED",
                  f"{var} cùng hình với {base}, chỉ khác màu" + (f" (bản giãn/co theo {stretch} của nó bằng 9-slice)"
                                                                 if stretch else "") + ": một họ component. Giữ master "
                  f"của {base}, ghi {var} là master {{\"kind\": \"variant\", \"of\": \"{base}\", \"colors\": "
                  "[[\"#màu_gốc\", \"#màu_mới\"], ...]} (đo màu trên demo), cùng export_size và stretchable với gốc, "
                  "bỏ nó khỏi sheet",
                  components=sorted(members), suggest={"base": base, "variant": var, "stretch": stretch},
                  shape=shape)


@gate("data.component_plan")
@typed(forbid_name_regex="str", placeholder_kinds="str_list")
def component_plan(spec, params):
    """The component plan obeys the production rules checkable before generation (design 3.5.7).

    Kit input. The plan is components/plan.json, or the file given as
    input.plan (a draft being submitted). Reads briefs/export.json for the
    targets and the requested states, and the target images for the crops.

    Structure
    PLAN_MISSING / PLAN_SCHEMA_INVALID   no plan, not gui.plan/2, no components.
    PLAN_TARGET_MISMATCH       targets differ from the brief's sources (layout, sha256, size, fidelity_mode).
    LAYOUT_WITHOUT_COMPONENTS  a layout of the brief has no placement.
    COMPONENT_ID_INVALID       id is not [a-z0-9_]+.
    ROLE_INVALID               role outside the role list.
    PLAN_FIELD_INVALID         layer / family / text / construction / stretchable of the wrong form;
                               smart_object_by_role on a role that must be built from shapes.
    PLACEMENT_MISSING          a component with no placement.
    PLACEMENT_BOX_INVALID      box is not [x, y, w, h] > 0, unknown layout, outside the canvas without
                               `clip` (the mask that hides the rest), a state the component lacks.
    PLACEMENT_FRONT_INVALID    `front` (user 05/12: a layer drawn below `over` whose polygon part shows in
                               front of it, a sprite mask) is not {"over": another component on the same
                               layout, "polygon": >= 3 [x, y] points touching the placement box}.
    REGION_CLAIMED_TWICE       two components of one role and one part claim the same region
                               (IoU > region_iou_max).
    PLAN_COVERAGE_LOW          (B12) less than coverage_min_ratio of the target's visible UI (pixels that
                               differ from their smoothed surroundings by > coverage_ui_delta) lies in a
                               component box, a text box, or the border ring of a container: something on
                               the screen was left out of the plan (gates/_plan_coverage.py). A popup's
                               parent screen planned as one full-canvas background_scene is covered
                               by it when OCR reads no text on it (scene_only_parent).
    BUILT_IN_INVALID           `built_in` on a placement that is not a container's, or not a list of
                               {"box" inside the placement box, "note"}: regions of the container's
                               inside drawn by its own sprite (user 07/12), claimed by it for coverage.
    Masks (user 07/12)
    MASK_INVALID               `masks` is not a list of {"layout", "name", "box"} inside the canvas, or
                               names one mask twice on a layout.
    CLIP_MASK_UNDECLARED       a placement's `clip` names no mask of its layout (allowed without one only
                               when the box leaves the canvas: the screen edge is the mask), or its box
                               does not touch that mask.
    Placeholders (S5, user 05/12)
    PLACEHOLDER_INVALID        `placeholders` is not a list of {"layout", "box", "kind", "note"}: an unknown
                               layout, a box that is not [x, y, w, h] > 0 inside the canvas, a kind outside
                               `placeholder_kinds` (closed list: "ad"), a note that is not a string.
    PLACEHOLDER_OVERLAPS_COMPONENT  a placeholder is not a way round a real component: its box shares more
                               than `placeholder_overlap_max_ratio` of the smaller of the two with the box
                               of a component, a label box, a `texts` entry or another placeholder. Not
                               counted: full-canvas grounds (backdrop, background_scene) and a container
                               (panel, frame, background_ui, tab) that holds the whole placeholder.
                               A placeholder is never generated, has no master and no sprite; coverage
                               counts its box as claimed; the user sees it on the plan page (signed).
    States (K3 / M4)
    STATE_NOT_REQUESTED        a state other than normal that is neither in the brief's
                               requested_states nor shown in a target (a placement with that state);
                               an id ending in _pressed / _disabled... without that request.
    Roles and text (SX-051, SX-052)
    PARTS_MISSING              `parts` (what the sprite shows) absent or with an unknown part.
    MIXED_ROLES                one sprite holds parts of several roles (frame + item + badge,
                               track + fill + thumb, icon + background + number...).
    TEXT_BAKED_IN_SPRITE       text / number among the parts, or text "baked": ordinary text is live text.
    LABEL_NOT_LIVE             a placement carries a label but the component's text is not "live";
                               a lettering sprite without its label.
    Masters (S3 / N3)
    SHARED_MASTER_SPLIT        two components are one function (same role and same id once screen
                               names and instance numbers are removed), or their target crops are
                               near duplicates (pHash distance <= phash_max_distance).
    LAYER_NOT_BASE             a component placed in two or more layouts is not layer "base".
    BASE_WITHOUT_REUSE         layer "base" with fewer than two placements and no layer_reason.
    MASTER_INVALID             master.kind unknown; reuse without an existing file of that sha256;
                               derived without its source component; crop_clean without a target layout.
    BACKDROP_PARENT_INVALID    a backdrop that is not derived from an approved parent screen: master
                               {"kind": "derived", "parent_layout": "<another layout of the brief>"} or
                               {"kind": "derived", "parent": {"path", "sha256"}} (an image approved in the
                               ledger), placed over the whole canvas (T5, SX-089).
    SHEET_INVALID              a generated component without its sheet, a sheet naming an unknown or
                               non-generated component, image_gen < 1.
    IMAGE_GEN_TOTAL_MISMATCH   image_gen_total is not the sum over the sheets.
    SHEET_OVER_CAPACITY        (review B9) the sheet's images cannot hold its components at their
                               largest placement (image side assumed `sheet_side_px`, summed area
                               <= `sheet_pack_ratio`, `sheet_gap_px` between): raise image_gen. An
                               element alone fits a `sheet_side_px` x `sheet_long_side_px` image
                               either way round; one that does not is reported in `too_large`
                               (more images cannot help it).
    VARIANT_NOT_DECLARED       (user 08/12) structural components (button, tab, frame, panel, bar,
                               background_ui) of one role whose target crops have one shape
                               (variant_shape_min, colour left out; the whole crop, or the end caps when
                               one is the other stretched by its 9-slice) and other colours
                               (variant_colour_min) are a family planned as separate drawings: the member
                               with the largest placement is the base, the others `master: {"kind":
                               "variant", "of": <base>, "colors": [...]}` with the base's export_size and
                               stretchable.
    DERIVED_LARGER_THAN_SOURCE a component `derived` of another one is placed larger than every
                               placement of its fixed source: a fixed sprite is never scaled up (S2).
                               Two components that are the same drawing at two sizes (N3: one master;
                               N8: each component keeps one size) are planned as the larger one owning
                               the master and the smaller one derived of it; their near-identical
                               crops are then not SHARED_MASTER_SPLIT.
    Layers that cover each other (M9, user 05/12; gates/_plan_layers.py)
    LAYER_ORDER_MISSING        two components overlap partly (neither box holds the other; not the
                               track / fill / thumb of a bar), the one drawn on top carries no `z`, and
                               the order is a guess: same rank (sizes decide) or the upper one is an
                               art / item (it may as well sit behind).
    LAYER_NOT_WHOLE            the box of a component stops where another one begins (facing edges
                               within layer_touch_px) and on the demo its content runs into that edge
                               without closing (no outline, rim or rounded end in the last 10 px on
                               >= layer_open_edge_share of the shared run): the box is the visible
                               part. `suggest.box_at_least` reaches under the covering component.
    Geometry (SX-055, N8)
    ITEM_CUT_BY_MASK           id matches forbid_name_regex (_partial), or a smaller instance sits at a
                               canvas edge / under a clip: the asset was planned at its cut size.
    INSTANCE_SIZE_MISMATCH     placements of a fixed component differ in aspect, or of a stretchable
                               one differ along the axis that does not stretch (max(4 px, 2%)).
    Size (S2 / N4)
    MAX_PLACEMENT_MISMATCH     max_placement is not the largest placement.
    STRETCH_ROLE_INVALID       stretchable axes on a role that never stretches (icon, item, art...).
    NINE_SLICE_WITHOUT_STRETCH nine_slice on a component that does not stretch.
    NINE_SLICE_STATUS_INVALID  a stretchable component without nine_slice.status proposed /
                               approved / rejected (S1: use needs an approved preview, checked later).
    EXPORT_SIZE_NOT_MULTIPLE_OF_4
    EXPORT_SIZE_OVERSIZED      a fixed axis larger than oversize_max_ratio x the largest placement (N4);
                               the largest placement padded to a multiple of 4 never is (N1: a 5 px
                               divider is exported 8 px).
    EXPORT_SIZE_NOT_OPTIMAL    a fixed axis that is not the largest placement padded to 4 (larger wastes,
                               smaller is upscaled in game); a stretch axis larger than the smallest
                               placement or not compact (> stretch_compact_ratio x the largest placement).
    """
    kit = first_path(spec["path"])
    plan_path = spec.get("plan")
    plan_path = Path(plan_path) if plan_path else kit / "components" / "plan.json"
    if not plan_path.is_file():
        return GateResult.failed("PLAN_MISSING", note=f"{plan_path.name} does not exist")
    plan = load_json_opt(plan_path)
    comps = plan.get("components") if isinstance(plan, dict) else None
    if not isinstance(plan, dict) or plan.get("schema") != PLAN_SCHEMA or not isinstance(comps, dict) or not comps \
            or not all(isinstance(c, dict) for c in comps.values()):
        return GateResult.failed("PLAN_SCHEMA_INVALID", note="needs schema gui.plan/2 and a non-empty components object")
    brief = load_json_opt(kit / "briefs" / "export.json")
    sources = [s for s in (brief.get("sources") if isinstance(brief, dict) else None) or [] if isinstance(s, dict)]
    if not sources:
        return GateResult.failed("BRIEF_MISSING", note="the plan is checked against briefs/export.json")

    tol_px = float(params.get("size_tolerance_px", 4))
    tol_ratio = float(params.get("size_tolerance_ratio", 0.02))
    oversize = float(params.get("oversize_max_ratio", 1.5))
    compact = float(params.get("stretch_compact_ratio", 0.75))
    compact_floor = float(params.get("stretch_compact_floor_px", 128))
    iou_max = float(params.get("region_iou_max", 0.9))
    phash_max = int(params.get("phash_max_distance", 6))
    min_side = int(params.get("crop_min_side_px", 24))
    partial = re.compile(params.get("forbid_name_regex") or r"_partial(_|$)")
    requested = [s for s in (brief.get("requested_states") or []) if isinstance(s, str)]
    P = _Problems()

    # ---- targets
    by_layout = {s.get("layout"): s for s in sources}
    targets = plan.get("targets") if isinstance(plan.get("targets"), dict) else {}
    if set(targets) != set(by_layout):
        P.add("PLAN_TARGET_MISMATCH", "targets của plan không trùng các layout của brief",
              plan=sorted(targets), brief=sorted(map(str, by_layout)))
    for layout, t in targets.items():
        s = by_layout.get(layout)
        if s is None or not isinstance(t, dict):
            continue
        img = s.get("image") or {}
        if t.get("sha256") != img.get("sha256") or list(t.get("size") or []) != list(s.get("size") or []) \
                or t.get("fidelity_mode", s.get("fidelity_mode")) != s.get("fidelity_mode"):
            P.add("PLAN_TARGET_MISMATCH", f"target {layout} không khớp ảnh nguồn trong brief", layout=layout)
    canvas = {layout: s.get("size") for layout, s in by_layout.items() if _size(s.get("size"))}
    screen_tokens = sorted({str(s.get("screen")) for s in sources if s.get("screen")} | {str(l) for l in by_layout})

    # ---- masks: the visible area of a scroll view, named by a placement's `clip`
    raw_masks = plan.get("masks")
    declared_masks: dict[str, dict[str, list[float]]] = {}
    if raw_masks is not None and not isinstance(raw_masks, list):
        P.add("MASK_INVALID", "masks phải là danh sách [{layout, name, box}]")
        raw_masks = []
    for n, mk in enumerate(raw_masks or []):
        box = _box(mk.get("box")) if isinstance(mk, dict) else None
        size = canvas.get(mk.get("layout")) if isinstance(mk, dict) else None
        name = mk.get("name") if isinstance(mk, dict) else None
        if box is None or size is None or not isinstance(name, str) or not _NAME.match(name):
            P.add("MASK_INVALID", "mask cần layout có trong brief, name (a-z, 0-9, _) và box [x, y, w, h] > 0", mask=n)
            continue
        if box[0] < 0 or box[1] < 0 or box[0] + box[2] > size[0] or box[1] + box[3] > size[1]:
            P.add("MASK_INVALID", "box của mask vượt canvas", mask=n, layout=mk["layout"])
            continue
        if name in declared_masks.setdefault(mk["layout"], {}):
            P.add("MASK_INVALID", f"mask {name!r} khai hai lần trên {mk['layout']}", mask=n, layout=mk["layout"])
            continue
        declared_masks[mk["layout"]][name] = box

    sheets = plan.get("sheets") if isinstance(plan.get("sheets"), dict) else {}
    used_layouts: set[str] = set()
    regions: dict[str, list[tuple[str, list[float], str, tuple]]] = {}
    first_crop: dict[str, tuple[str, list[float]]] = {}

    for cid, c in comps.items():
        if not isinstance(cid, str) or not _NAME.match(cid):
            P.add("COMPONENT_ID_INVALID", "id component chỉ gồm a-z, 0-9, _", component=cid)
            continue
        role = c.get("role")
        if role not in ROLES:
            P.add("ROLE_INVALID", f"role {role!r} không hợp lệ; dùng: {', '.join(ROLES)}", component=cid)
            continue
        axes = axes_of(c)
        st = c.get("stretchable")
        if (c.get("layer") not in LAYERS or not isinstance(c.get("family"), str) or not _NAME.match(c.get("family") or "")
                or c.get("text") not in TEXT_MODES + ("baked",) or c.get("construction") not in CONSTRUCTIONS
                or not isinstance(st, dict) or not isinstance(st.get("axes"), str)
                or set(st["axes"].lower()) - {"x", "y"}):
            P.add("PLAN_FIELD_INVALID", "layer/family/text/construction/stretchable sai dạng", component=cid)
            continue
        if c["construction"] == "smart_object_by_role" and role not in SMART_OBJECT_ROLES:
            P.add("PLAN_FIELD_INVALID", f"role {role} phải dựng bằng shape (construction: shape)", component=cid)

        # ---- placements
        placements = [p for p in c.get("placements") or [] if isinstance(p, dict)]
        states = c.get("states") if isinstance(c.get("states"), list) else None
        if not placements:
            P.add("PLACEMENT_MISSING", "component không có chỗ đặt nào trong các màn", component=cid)
            continue
        if not states or "normal" not in states or not all(isinstance(s, str) for s in states):
            P.add("PLAN_FIELD_INVALID", "states phải là danh sách có 'normal'", component=cid)
            continue
        boxes: list[tuple[dict, list[float]]] = []
        for n, p in enumerate(placements):
            box, layout = _box(p.get("box")), p.get("layout")
            size = canvas.get(layout)
            if box is None or size is None:
                P.add("PLACEMENT_BOX_INVALID", "placement cần layout có trong brief và box [x, y, w, h] > 0",
                      component=cid, placement=n)
                continue
            outside = box[0] < 0 or box[1] < 0 or box[0] + box[2] > size[0] or box[1] + box[3] > size[1]
            no_overlap = box[0] >= size[0] or box[1] >= size[1] or box[0] + box[2] <= 0 or box[1] + box[3] <= 0
            if no_overlap or (outside and not (isinstance(p.get("clip"), str) and p["clip"].strip())):
                P.add("PLACEMENT_BOX_INVALID", "box vượt canvas mà không khai clip (mask che phần còn lại)",
                      component=cid, placement=n, layout=layout)
                continue
            clip = p.get("clip")
            if clip is not None:
                mbox = declared_masks.get(layout, {}).get(clip) if isinstance(clip, str) else None
                if mbox is None and not (outside and isinstance(clip, str) and clip.strip()):
                    P.add("CLIP_MASK_UNDECLARED", f"clip {clip!r} không là mask nào khai ở `masks` của {layout}: "
                          "khai mask (tên + box vùng nhìn thấy) hoặc bỏ clip", component=cid, placement=n,
                          layout=layout, masks=sorted(declared_masks.get(layout, {})))
                    continue
                if mbox is not None and not (box[0] < mbox[0] + mbox[2] and box[0] + box[2] > mbox[0]
                                             and box[1] < mbox[1] + mbox[3] and box[1] + box[3] > mbox[1]):
                    P.add("CLIP_MASK_UNDECLARED", f"box không chạm mask {clip!r}: phần nhìn thấy rỗng",
                          component=cid, placement=n, layout=layout)
                    continue
            if p.get("state", "normal") not in states:
                P.add("PLACEMENT_BOX_INVALID", f"placement dùng state {p.get('state')!r} không có trong states",
                      component=cid, placement=n)
                continue
            if "built_in" in p and not _built_in_ok(p["built_in"], role, box):
                P.add("BUILT_IN_INVALID", "built_in chỉ dùng cho panel/frame/tab/background_ui: danh sách "
                      "[{\"box\": [x, y, w, h], \"note\": \"<phần vẽ chung sprite>\"}] nằm trong box của placement",
                      component=cid, placement=n, layout=layout)
                continue
            if "front" in p and not _front_ok(p["front"], cid, layout, box, comps, p.get("z")):
                P.add("PLACEMENT_FRONT_INVALID",
                      "front phải là {\"over\": <component khác có mặt trên cùng màn>, \"polygon\": [[x, y], ...] "
                      "(≥ 3 điểm, tọa độ màn, chạm box của placement)}; z của placement phải nhỏ hơn z của over",
                      component=cid, placement=n, layout=layout)
                continue
            boxes.append((p, box))
            used_layouts.add(layout)
            first_crop.setdefault(cid, (layout, box))
        if not boxes:
            continue
        layouts_used = {p["layout"] for p, _ in boxes}

        # ---- states (K3 / M4)
        shown = {p.get("state", "normal") for p, _ in boxes}
        extra = [s for s in states if s != "normal" and s not in requested and s not in shown]
        m = _STATE_SUFFIX.search(cid)
        if m and m.group(1) != "normal" and m.group(1) not in requested and m.group(1) not in extra:
            extra.append(m.group(1))
        if extra:
            P.add("STATE_NOT_REQUESTED", f"sinh trạng thái {extra} khi form không yêu cầu và demo không có",
                  component=cid, states=extra, requested=requested)

        # ---- parts and text (SX-051 / SX-052)
        parts = c.get("parts")
        part_set = set(parts) if isinstance(parts, list) and parts and all(isinstance(x, str) for x in parts) else None
        if part_set is None or part_set - set(PARTS):
            P.add("PARTS_MISSING", f"parts phải liệt kê thứ sprite này chứa, trong: {', '.join(PARTS)}", component=cid)
        else:
            baked = (part_set & {"text", "number"}) and role != "lettering"
            if baked or c["text"] == "baked":
                P.add("TEXT_BAKED_IN_SPRITE", "chữ/số thường không nướng vào sprite: tách thành live text",
                      component=cid, parts=sorted(part_set))
            rest = part_set - {"text", "number"}
            if rest and rest not in ROLE_PARTS[role]:
                P.add("MIXED_ROLES", f"sprite gộp nhiều vai {sorted(rest)}: tách thành component riêng "
                      f"(role {role} chỉ chứa một trong {[sorted(s) for s in ROLE_PARTS[role]]})",
                      component=cid, parts=sorted(part_set))
        if c["text"] == "baked":
            pass
        elif role == "lettering":
            if c["text"] != "lettering" or not all(isinstance(p.get("label"), str) and p["label"].strip() for p, _ in boxes):
                P.add("LABEL_NOT_LIVE", "lettering cần text: lettering và label (chữ trên ảnh) ở mỗi placement", component=cid)
        elif c["text"] != "live" and any(isinstance(p.get("label"), str) and p["label"].strip() for p, _ in boxes):
            P.add("LABEL_NOT_LIVE", "placement có label thì text phải là live (chữ tách riêng)", component=cid)

        # ---- masters, layer
        if len(layouts_used) >= 2 and c["layer"] != "base":
            P.add("LAYER_NOT_BASE", "component có mặt ở nhiều màn phải là layer base (một master dùng chung)",
                  component=cid, layouts=sorted(layouts_used))
        if c["layer"] == "base" and len(boxes) < 2 and not str(c.get("layer_reason") or "").strip():
            P.add("BASE_WITHOUT_REUSE", "layer base cần ít nhất 2 chỗ đặt hoặc layer_reason", component=cid)
        master = c.get("master") if isinstance(c.get("master"), dict) else {}
        kind = master.get("kind")
        if role == "backdrop":
            why = _backdrop_problem(kit, master, by_layout, layouts_used,
                                    [(b, canvas[p["layout"]]) for p, b in boxes])
            if why:
                P.add("BACKDROP_PARENT_INVALID", why, component=cid)
        elif kind not in MASTER_KINDS:
            P.add("MASTER_INVALID", f"master.kind phải thuộc {MASTER_KINDS}", component=cid)
        elif kind == "generate":
            sheet = sheets.get(master.get("sheet")) if isinstance(master.get("sheet"), str) else None
            if not isinstance(sheet, dict) or cid not in (sheet.get("components") or []):
                P.add("SHEET_INVALID", "component gen mới phải thuộc một sheet có liệt kê nó", component=cid)
        elif kind == "reuse":
            f = _rel_file(kit, master.get("from"))
            if f is None or not f.is_file() or sha256_file(f) != master.get("sha256"):
                P.add("MASTER_INVALID", "master reuse cần from (file trong kit) và sha256 đúng", component=cid)
        elif kind == "derived":
            if master.get("of") not in comps or master.get("of") == cid:
                P.add("MASTER_INVALID", "master derived cần of = id component gốc", component=cid)
            elif role != "backdrop":
                # S2: a fixed sprite is never scaled up. The component that owns the master is the one
                # with the LARGEST placement; the others draw it at their own, smaller size.
                src = comps.get(_source(comps, cid))
                sb = [_box(p.get("box")) for p in (src.get("placements") or []) if isinstance(p, dict)] \
                    if isinstance(src, dict) else []
                sb = [b for b in sb if b]
                if sb and not axes_of(src) and (max(b[2] for _, b in boxes) > max(b[2] for b in sb) + tol_px
                                                or max(b[3] for _, b in boxes) > max(b[3] for b in sb) + tol_px):
                    P.add("DERIVED_LARGER_THAN_SOURCE", f"{cid} dùng master của {master.get('of')} nhưng chỗ đặt của nó "
                          "lớn hơn: sprite cố định không được phóng to. Đổi vai: component có chỗ đặt LỚN NHẤT giữ master "
                          "(generate), component nhỏ hơn ghi derived của nó.", component=cid, source=master.get("of"))
        elif kind == "variant":
            # user 08/12: the same drawing as `of` in other colours (the green purchase button of the yellow claim
            # button): its master is the base master recoloured, no image is generated for it
            base = comps.get(master.get("of")) if isinstance(master.get("of"), str) else None
            bkind = ((base or {}).get("master") or {}).get("kind") if isinstance(base, dict) else None
            pairs = master.get("colors")
            if base is None or master.get("of") == cid or bkind in ("variant", "derived"):
                P.add("MASTER_INVALID", "master variant cần of = id component gốc (không phải variant hay derived)",
                      component=cid)
            elif base.get("role") != role:
                P.add("MASTER_INVALID", f"variant cùng vai với gốc: {cid} là {role}, {master.get('of')} là "
                      f"{base.get('role')}", component=cid)
            elif (c.get("export_size") and base.get("export_size") and c["export_size"] != base["export_size"]) or                     ((c.get("stretchable") or {}).get("axes") or "") != ((base.get("stretchable") or {}).get("axes") or ""):
                P.add("MASTER_INVALID", f"variant dùng chung sprite của gốc đổi màu: export_size và stretchable của {cid} "
                      f"phải giống {master.get('of')} (khác cỡ thì là gốc giãn/co bằng 9-slice: placement theo trục "
                      "stretchable)", component=cid)
            elif not (isinstance(pairs, list) and 1 <= len(pairs) <= 6 and all(
                    isinstance(x, list) and len(x) == 2 and all(isinstance(v, str) and HEX.match(v) for v in x)
                    for x in pairs)):
                P.add("MASTER_INVALID", 'variant cần colors: 1-6 cặp ["#màu_gốc", "#màu_mới"]', component=cid)
        elif kind == "crop_clean" and master.get("layout") not in by_layout:
            P.add("MASTER_INVALID", "master crop_clean cần layout nguồn", component=cid)

        # ---- cut by a mask, instance sizes (SX-055 / N8)
        if partial.search(cid):
            P.add("ITEM_CUT_BY_MASK", "tên *_partial: asset bị cắt cụt theo mask; lập kế hoạch hình đầy đủ", component=cid)
        mw, mh = max(b[2] for _, b in boxes), max(b[3] for _, b in boxes)
        for n, (p, b) in enumerate(boxes):
            if axes == "xy":
                break
            if axes == "x":
                off = abs(b[3] - mh) > max(tol_px, tol_ratio * mh)
            elif axes == "y":
                off = abs(b[2] - mw) > max(tol_px, tol_ratio * mw)
            else:
                scale = max(b[2] / mw, b[3] / mh)
                off = (abs(b[2] - mw * scale) > max(tol_px, tol_ratio * mw)
                       or abs(b[3] - mh * scale) > max(tol_px, tol_ratio * mh))
            if not off:
                continue
            size = canvas[p["layout"]]
            at_edge = b[0] <= 0 or b[1] <= 0 or b[0] + b[2] >= size[0] or b[1] + b[3] >= size[1]
            if at_edge or p.get("clip"):
                P.add("ITEM_CUT_BY_MASK", "instance nhỏ hơn các instance khác và nằm sát mép/mask: "
                      "khai box đầy đủ của asset kèm clip", component=cid, placement=n, box=b)
            else:
                P.add("INSTANCE_SIZE_MISMATCH", "các chỗ đặt của một component lệch kích thước trên chiều không giãn",
                      component=cid, placement=n, box=b, largest=[mw, mh])

        # ---- size (S2 / N4), 9-slice (S1)
        want_max = [int(round(mw)), int(round(mh))]
        if c.get("max_placement") is not None and list(c.get("max_placement") or []) != want_max:
            P.add("MAX_PLACEMENT_MISMATCH", f"max_placement phải là {want_max}", component=cid)
        nine = c.get("nine_slice")
        if axes and role not in STRETCH_ROLES:
            P.add("STRETCH_ROLE_INVALID", f"role {role} không giãn được", component=cid)
        if not axes and nine is not None:
            P.add("NINE_SLICE_WITHOUT_STRETCH", "component không giãn thì không có nine_slice", component=cid)
        if axes and not (isinstance(nine, dict) and nine.get("status") in NINE_STATUSES):
            P.add("NINE_SLICE_STATUS_INVALID", "component giãn được cần nine_slice.status = proposed", component=cid)
        es = c.get("export_size")
        if not _size(es):
            P.add("EXPORT_SIZE_NOT_OPTIMAL", "thiếu export_size [w, h]", component=cid)
            continue
        if es[0] % 4 or es[1] % 4:
            P.add("EXPORT_SIZE_NOT_MULTIPLE_OF_4", "export_size phải chia hết cho 4", component=cid, export_size=list(es))
        if kind == "variant":
            pass                                  # its sprite is its base's, recoloured: the base answers for its size
        else:
            # a base draws its variants too (user 08/12): its size must fit their placements as well
            fam = list(boxes) + [(p, b) for v, vc in comps.items()
                                 if isinstance(vc, dict) and (vc.get("master") or {}).get("kind") == "variant"
                                 and (vc.get("master") or {}).get("of") == cid
                                 for p in (vc.get("placements") or []) if isinstance(p, dict)
                                 for b in [_box(p.get("box"))] if b]
            _size_rules(P, cid, es, axes, fam, compact, compact_floor, oversize)
        for p, b in boxes:
            regions.setdefault(p["layout"], []).append((cid, b, role, tuple(sorted(part_set or ()))))


    for layout in by_layout:
        if layout not in used_layouts:
            P.add("LAYOUT_WITHOUT_COMPONENTS", f"màn {layout} chưa có component nào", layout=layout)

    # ---- one function, one master (S3 / N3): the name law
    groups: dict[tuple, list[str]] = {}
    for cid, c in comps.items():
        if isinstance(cid, str) and c.get("role") in ROLES:
            groups.setdefault((c["role"], function_key(cid, screen_tokens)), []).append(cid)
    named_pairs = set()
    for (role, key), ids in groups.items():
        if len(ids) > 1:
            named_pairs |= {tuple(sorted((a, b))) for a in ids for b in ids if a != b}
            P.add("SHARED_MASTER_SPLIT", f"các component {sorted(ids)} cùng một chức năng ({role} '{key}'): "
                  "gộp thành MỘT component layer base, các màn cùng tham chiếu", components=sorted(ids), by="name")
    # ---- ... and near-duplicate crops of the targets
    hashes: dict[str, Any] = {}
    images: dict[str, Any] = {}
    try:
        from PIL import Image

        for cid, (layout, box) in first_crop.items():
            if layout not in images:
                f = _rel_file(kit, (by_layout[layout].get("image") or {}).get("path"))
                images[layout] = Image.open(f).convert("RGB") if f is not None and f.is_file() else None
            if images[layout] is not None:
                h = _crop_hash(images[layout], box, min_side)
                if h is not None:
                    hashes[cid] = h
        _variants_not_declared(P, comps, first_crop, images, params)
    finally:
        for im in images.values():
            if im is not None:
                im.close()
    ids = sorted(hashes)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if (a, b) in named_pairs or comps[a].get("role") != comps[b].get("role"):
                continue
            if _source(comps, a) == _source(comps, b):
                continue                                  # one master already: one is `derived` of the other (S3)
            d = hashes[a] - hashes[b]
            if d <= phash_max:
                P.add("SHARED_MASTER_SPLIT", f"ảnh demo của {a} và {b} gần trùng (pHash {d}/64): dùng chung một master",
                      components=[a, b], by="phash", distance=int(d))

    # ---- one region, one component
    for layout, rows in regions.items():
        for i, (a, ba, ra, pa) in enumerate(rows):
            for b, bb, rb, pb in rows[i + 1:]:
                if a != b and ra == rb and pa == pb and _iou(ba, bb) > iou_max:
                    P.add("REGION_CLAIMED_TWICE", f"{a} và {b} cùng chiếm một vùng của {layout}", layout=layout,
                          components=[a, b])

    # ---- placeholders (S5): regions of the demo that are declared and NOT exported
    kinds = list(params.get("placeholder_kinds") or ["ad"])
    overlap_max = float(params.get("placeholder_overlap_max_ratio", 0.05))
    raw_ph = plan.get("placeholders")
    held: list[tuple[int, str, list[float]]] = []
    if raw_ph is not None and not isinstance(raw_ph, list):
        P.add("PLACEHOLDER_INVALID", "placeholders phải là danh sách [{layout, box, kind, note}]")
        raw_ph = []
    for n, ph in enumerate(raw_ph or []):
        box = _box(ph.get("box")) if isinstance(ph, dict) else None
        size = canvas.get(ph.get("layout")) if isinstance(ph, dict) else None
        if box is None or size is None:
            P.add("PLACEHOLDER_INVALID", "vùng giữ chỗ cần layout có trong brief và box [x, y, w, h] > 0", placeholder=n)
            continue
        if box[0] < 0 or box[1] < 0 or box[0] + box[2] > size[0] or box[1] + box[3] > size[1]:
            P.add("PLACEHOLDER_INVALID", "box của vùng giữ chỗ vượt canvas", placeholder=n, layout=ph["layout"])
            continue
        if ph.get("kind") not in kinds:
            P.add("PLACEHOLDER_INVALID", f"kind {ph.get('kind')!r} không hợp lệ; vùng giữ chỗ chỉ có loại: "
                  f"{', '.join(kinds)} (ô giữ chỗ quảng cáo vẽ trên demo). Thứ khác là component thật.",
                  placeholder=n, layout=ph["layout"], kinds=kinds)
            continue
        if ph.get("note") is not None and not isinstance(ph.get("note"), str):
            P.add("PLACEHOLDER_INVALID", "note của vùng giữ chỗ phải là chuỗi", placeholder=n)
            continue
        held.append((n, ph["layout"], box))

    def _shared(a: list[float], b: list[float]) -> float:
        w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
        h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
        return max(0.0, w) * max(0.0, h) / min(a[2] * a[3], b[2] * b[3])

    for i, (n, layout, box) in enumerate(held):
        hit: list[str] = []
        for cid, b, role, _ in regions.get(layout, []):
            holds = b[0] <= box[0] and b[1] <= box[1] and b[0] + b[2] >= box[0] + box[2] and b[1] + b[3] >= box[1] + box[3]
            size = canvas[layout]
            ground = role in ("backdrop", "background_scene") and [round(v) for v in b] == [0, 0, size[0], size[1]]
            if ground or (role in ("panel", "frame", "background_ui", "tab") and holds and b[2] * b[3] > box[2] * box[3]):
                continue
            if _shared(box, b) > overlap_max:
                hit.append(cid)
        for cid, c in comps.items():
            for pl in c.get("placements") or []:
                lb = _box(pl.get("label_box")) if isinstance(pl, dict) and pl.get("layout") == layout else None
                if lb and _shared(box, lb) > overlap_max and cid not in hit:
                    hit.append(cid)
        for k, t in enumerate(plan.get("texts") or []):
            tb = _box(t.get("box")) if isinstance(t, dict) and t.get("layout") == layout else None
            if tb and _shared(box, tb) > overlap_max:
                hit.append(f"texts[{k}] \"{t.get('text')}\"")
        for m, layout2, box2 in held[i + 1:]:
            if layout2 == layout and _shared(box, box2) > overlap_max:
                hit.append(f"placeholders[{m}]")
        if hit:
            P.add("PLACEHOLDER_OVERLAPS_COMPONENT", f"vùng giữ chỗ placeholders[{n}] của {layout} đè lên: "
                  + ", ".join(dict.fromkeys(hit)) + ". Vùng giữ chỗ không xuất gì nên không được chứa hay đè component "
                  "khác: bỏ component/chữ nằm TRONG vùng quảng cáo khỏi plan (chúng không được xuất), hoặc thu box "
                  "vùng giữ chỗ lại cho khỏi đè component thật.", placeholder=n, layout=layout,
                  overlaps=list(dict.fromkeys(hit)), box=box)

    # ---- layers that cover each other (M9, user 05/12): the order is declared, the lower layer is whole
    from . import _plan_layers as PLY

    layer_pairs = {}
    for layout in sorted(map(str, by_layout)):
        f = _rel_file(kit, (by_layout[layout].get("image") or {}).get("path"))
        rgb = None
        if f is not None and f.is_file():
            import numpy as _np
            from PIL import Image as _Image

            with _Image.open(f) as im:
                rgb = _np.asarray(im.convert("RGB"))
        try:
            found = PLY.problems(plan, layout, rgb, params)
            layer_pairs[layout] = len(PLY.pairs(plan, layout, params))
        except (KeyError, TypeError, ValueError, IndexError):
            continue                                      # a malformed plan is reported by the checks above
        for q in found:
            P.add(q["code"], q["message"], **{k: v for k, v in q.items() if k not in ("code", "message")})

    # ---- coverage (B12): visible UI of a target that no component and no text claims
    cov_min = float(params.get("coverage_min_ratio", 0.92))
    cov_delta = float(params.get("coverage_ui_delta", 40))
    coverage = {}
    from . import _plan_coverage as PC                    # cheap: measured on a reduced copy

    for layout in sorted(map(str, by_layout)):
        f = _rel_file(kit, (by_layout[layout].get("image") or {}).get("path"))
        if f is None or not f.is_file():
            continue
        scene_parent = PC.scene_only_parent(plan, layout, canvas.get(layout))
        words = PC.shows_text(f) if scene_parent and params.get("coverage_parent_scene_ocr", True) else []
        m = PC.measure(f, plan, layout, cov_delta, scene_parent=scene_parent and not words)
        if words:
            m["parent_text"] = words[:10]
        coverage[layout] = m
        if m["ui_px"] and m["coverage"] < cov_min:
            P.add("PLAN_COVERAGE_LOW", f"màn {layout}: chỉ {m['coverage']:.0%} phần UI nhìn thấy nằm trong box của "
                  f"component/chữ; vùng bỏ sót lớn nhất quanh box {m['largest_gap']}. Thêm component hoặc mục texts "
                  "cho phần còn thiếu (icon, thanh, chữ... nằm trong panel cũng cần component riêng). Phần người dùng "
                  "muốn vẽ CHUNG một sprite với panel (dải tiêu đề gộp vào panel) thì khai `built_in` trên placement "
                  "của panel.",
                  layout=layout, coverage=m["coverage"], minimum=cov_min, largest_gap=m["largest_gap"])

    # ---- sheets and the image count (Q3)
    total = 0
    for name, sheet in sheets.items():
        members = sheet.get("components") if isinstance(sheet, dict) else None
        n = sheet.get("image_gen") if isinstance(sheet, dict) else None
        ok = (isinstance(members, list) and members and isinstance(n, int) and not isinstance(n, bool) and n >= 1
              and all(isinstance(comps.get(m), dict) and (comps[m].get("master") or {}).get("kind") == "generate"
                      and (comps[m].get("master") or {}).get("sheet") == name for m in members))
        if not ok:
            P.add("SHEET_INVALID", f"sheet {name}: cần components (đều là master generate của sheet này) và image_gen ≥ 1",
                  sheet=name)
        else:
            total += n
            over = _sheet_over_capacity(members, n, comps, params)
            if over and over["too_large"]:
                P.add("SHEET_OVER_CAPACITY", f"sheet {name}: phần tử {[t[0] for t in over['too_large']]} lớn hơn cả một ảnh gen "
                      f"(giả định {over['side_px']}x{over['long_side_px']} px trừ khoảng trống) nên thêm ảnh không giúp được. "
                      "Đo lại box; hoặc tách phần tử thành các component nhỏ hơn theo vai (thân, viền, trang trí).",
                      sheet=name, **over)
            elif over:
                P.add("SHEET_OVER_CAPACITY", f"sheet {name}: {n} ảnh không đủ chỗ cho {len(members)} phần tử ở cỡ đặt "
                      f"lớn nhất của chúng (ảnh gen giả định cạnh {over['side_px']} px). Tăng image_gen của sheet "
                      f"lên ít nhất {over['need_images']} (và image_gen_total), hoặc chia sheet.", sheet=name, **over)
    if plan.get("image_gen_total") != total:
        P.add("IMAGE_GEN_TOTAL_MISMATCH", f"image_gen_total phải bằng tổng các sheet ({total})",
              declared=plan.get("image_gen_total"), sheets=total)

    details = {"plan": plan_path.name, "components": len(comps), "layouts": sorted(map(str, by_layout)),
               "image_gen_total": total, "requested_states": requested, "compared_crops": len(hashes),
               "layer_pairs": layer_pairs,
               "placeholders": [{"layout": layout, "box": box, "kind": (raw_ph or [])[n].get("kind")}
                                for n, layout, box in held],
               "coverage": {k: {"coverage": v["coverage"], "largest_gap": v["largest_gap"],
                                **({"scene_only_parent": True} if v.get("scene_only_parent") else {}),
                                **({"parent_text": v["parent_text"]} if v.get("parent_text") else {})}
                            for k, v in coverage.items()}}
    if P.items:
        return GateResult.failed(*P.codes, problems=P.items[:200], **details)
    return GateResult.passed(**details)
