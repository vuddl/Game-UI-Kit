"""Persistent project workflow, exact approved images, sprite masters and Figma work queue.

This helper never drives the engine or calls Figma. A connector must perform and
verify remote writes before mark-synced is used. See references/prototype.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlparse

from PIL import Image


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".workflow-", suffix=".json", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def local_file(kit, relative):
    path = (kit / relative).resolve()
    if not path.is_relative_to(kit.resolve()):
        raise ValueError("Đường dẫn phải nằm trong kit.")
    return path


def identifier(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value):
        raise ValueError("Mã màn/component dùng chữ thường, số, _ hoặc -.")
    return value


def figma_key(url):
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")
    if (parsed.scheme != "https" or parsed.hostname not in ("figma.com", "www.figma.com")
            or parsed.username or parsed.password or len(parts) < 2
            or parts[0] not in ("design", "file", "board") or not parts[1]):
        raise ValueError("Cung cấp link file Figma của dự án: https://www.figma.com/design/…")
    return parts[1]


def configuration(kit):
    return (read(kit / "briefs/setup.json", {}) or {}).get("project_workflow") or {}


def registry_path():
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "game-ui-kit/projects.json"


def project_key(project):
    value = str(Path(project).resolve())
    return os.path.normcase(value)


def remember_project(kit):
    project = configuration(kit).get("project_path")
    if project:
        path = registry_path()
        records = read(path, {}) or {}
        records[project_key(project)] = {"project": str(Path(project).resolve()),
                                         "kit": str(kit.resolve()), "updated": now()}
        write(path, records)


def resolve_project(project):
    entry = (read(registry_path(), {}) or {}).get(project_key(project))
    if entry and (Path(entry["kit"]) / "briefs/setup.json").is_file():
        return entry
    return None


def project_screens(kit):
    """Actual project inventory wins over generic screen suggestions."""
    catalog = read(kit / "briefs/project_screens.json", {}) or {}
    rows = catalog if isinstance(catalog, list) else catalog.get("screens", []) if isinstance(catalog, dict) else []
    demos = read(kit / "briefs/mockup/demos.json", {}) or {}
    if not isinstance(demos, dict):
        demos = {}
    by_demo = {r["screen"]: r for r in demos.get("screens", []) if r.get("screen")}
    combined = list(rows)
    for folder in ("wireframe", "mockup"):
        for path in sorted((kit / "briefs" / folder).glob("*.json")):
            record = read(path, {}) or {}
            if not isinstance(record, dict):
                continue
            if path.stem not in ("full", "demos", "_new") and record.get("screen"):
                combined.append({"screen": record["screen"], "label": record.get("screen_label")})
            combined.extend(record.get("screens") or [])
    combined.extend(demos.get("screens") or [])
    for path in sorted((kit / "mockups").glob("*.json")):
        if path.stem not in ("chosen", "confirmed"):
            screen = re.sub(r"__v\d+$", "", path.stem)
            combined.append({"screen": screen, "label": screen.replace("_", " ").title()})
    result, seen = [], set()
    for row in combined:
        if not isinstance(row, dict):
            continue
        screen = row.get("screen") or row.get("id")
        if not screen or screen in seen:
            continue
        seen.add(screen)
        demo = by_demo.get(screen, {})
        # A draft image on disk counts as in progress even when the register has not listed it yet.
        drafted = demo.get("drafts") or demo.get("current_draft") or any(
            not path.stem.endswith("__approved") for path in (kit / "style/concepts").glob(f"{screen}__*.png"))
        status = "đã chốt" if demo.get("approved_demo") else ("đang sửa" if drafted else "chưa làm")
        result.append({"value": screen, "label": row.get("label") or row.get("name") or screen,
                       "group": row.get("group") or row.get("flow") or "Màn của dự án",
                       "hint": f"{status} · {row.get('function') or row.get('note') or ''}".rstrip(" ·"),
                       "status": status})
    return result


def catalog(kit, source):
    record = read(source)
    rows = record if isinstance(record, list) else (record or {}).get("screens", [])
    if not rows:
        raise ValueError("Danh mục phải chứa danh sách screens có mã và tên màn thực tế.")
    seen = set()
    for row in rows:
        key = identifier(row.get("screen") or row.get("id") or "")
        if key in seen:
            raise ValueError(f"Trùng mã màn: {key}")
        row["screen"] = key
        seen.add(key)
    write(kit / "briefs/project_screens.json", {"screens": rows, "updated": now()})
    return {"screens": project_screens(kit)}


def exact_copy(source, target):
    """Copy bytes without resampling/re-encoding, verify before atomic replacement."""
    source, target = Path(source), Path(target)
    expected = digest(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".image-", suffix=target.suffix, dir=target.parent)
    os.close(handle)
    try:
        shutil.copyfile(source, temporary)
        if digest(temporary) != expected:
            raise ValueError("Ảnh nguồn thay đổi trong khi copy.")
        os.replace(temporary, target)
        if digest(target) != expected:
            raise ValueError("Hash ảnh lưu không khớp nguồn.")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return expected


def queue(kit):
    return read(kit / "briefs/project_sync.json", {"version": 1, "approved": {}, "exported": {}})


def approve(kit, screen, image, label, group, evidence, filename=None):
    identifier(screen)
    if not evidence.strip():
        raise ValueError("Cần ghi lời xác nhận chốt đúng ảnh của người dùng.")
    source = Path(image).resolve()
    with Image.open(source) as img:
        if img.format != "PNG":
            raise ValueError("Ảnh chốt phải là PNG; không tự chuyển đổi ảnh đã duyệt.")
        img.verify()
    sha = digest(source)
    snapshot = kit / "style/approvals" / screen / f"{sha}.png"
    exact_copy(source, snapshot)
    canonical = kit / "style/concepts" / f"{screen}__approved.png"
    exact_copy(snapshot, canonical)
    relative = canonical.relative_to(kit).as_posix()
    register_path = kit / "briefs/mockup/demos.json"
    demos = read(register_path, {"screens": [], "sprite_production": {"requested": False}})
    entry = next((r for r in demos["screens"] if r.get("screen") == screen), None)
    if entry is None:
        entry = {"screen": screen, "label": label or screen, "drafts": []}
        demos["screens"].append(entry)
    if entry.get("approved_sha256") and entry["approved_sha256"] != sha:
        entry.setdefault("approval_history", []).append({"sha256": entry["approved_sha256"],
                                                        "image": entry.get("approval_snapshot")})
    entry.update(approved_demo=relative, approved_sha256=sha,
                 approval_snapshot=snapshot.relative_to(kit).as_posix(), evidence=evidence, group=group)
    if not demos.get("style_anchor"):
        exact_copy(snapshot, kit / "style/style_anchor.png")
        demos["style_anchor"] = "style/style_anchor.png"
    demos["internal_sprites"] = {"enabled": True, "registry": "style/reusable_components.json"}
    write(register_path, demos)
    brief_path = kit / "briefs/mockup" / f"{screen}.json"
    brief = read(brief_path, {"screen": screen, "screen_label": label or screen})
    # A form record for several screens is saved under its first screen's name:
    # the approval belongs to that screen's entry, not to the whole record.
    entries = [s for s in brief.get("screens") or [] if s.get("screen") == screen]
    for target in entries or [brief]:
        target.update(approved_concept=relative, approved_sha256=sha)
    write(brief_path, brief)
    components_path = kit / "style/reusable_components.json"
    components = read(components_path, {"components": {}, "approved_sources": {}})
    old_source = components.get("approved_sources", {}).get(screen)
    if old_source and old_source.get("sha256") != sha:
        components.setdefault("source_history", []).append(old_source)
    components.setdefault("approved_sources", {})[screen] = {
        "image": snapshot.relative_to(kit).as_posix(), "sha256": sha, "status": "inspect-and-extract"}
    write(components_path, components)

    config = configuration(kit)
    work = queue(kit)
    previous = work["approved"].get(screen, {})
    name = filename or previous.get("filename") or f"{screen}.png"
    if Path(name).name != name or not name.lower().endswith(".png") or "/" in name or "\\" in name:
        raise ValueError("Tên file lưu phải là tên PNG, không chứa đường dẫn.")
    target = Path(config["approved_demo_folder"]) / name if config.get("approved_demo_folder") else None
    same_remote = (previous.get("sha256") == sha and previous.get("figma_url") == config.get("figma_url")
                   and previous.get("group") == group and previous.get("label") == (label or screen))
    item = {**previous, "screen": screen, "label": label or screen, "group": group, "filename": name,
            "source": str(snapshot.resolve()), "sha256": sha, "figma_url": config.get("figma_url"),
            "remote_status": previous.get("remote_status", "pending") if same_remote else "pending",
            "folder_status": "pending" if target else "not-configured"}
    if previous.get("figma_url") != config.get("figma_url"):
        item.pop("node_id", None)
        item.pop("node_url", None)
    work["approved"][screen] = item
    write(kit / "briefs/project_sync.json", work)  # retain approval if a destination is unavailable
    if target:
        try:
            if target.exists() and digest(target) != sha:
                owned = previous.get("folder_path") == str(target.resolve())
                if not owned or digest(target) != previous.get("folder_sha256"):
                    raise ValueError("File đích chưa được ánh xạ hoặc đã sửa bên ngoài; cần đối chiếu trước khi thay.")
            exact_copy(snapshot, target)
            item.update(folder_status="verified", folder_path=str(target.resolve()), folder_sha256=sha)
            item.pop("folder_error", None)
        except (OSError, ValueError) as error:
            item.update(folder_status="error", folder_error=str(error))
    write(kit / "briefs/project_sync.json", work)
    checkpoint(kit)
    return item


def sync_plan(kit, namespace="approved"):
    work = queue(kit)
    config = configuration(kit)
    if namespace == "exported" and config.get("exported_demo_folder"):
        root = Path(config["exported_demo_folder"])
        if not root.is_dir():
            raise ValueError("Folder demo xuất file chưa tồn tại hoặc chưa truy cập được.")
        for source in sorted(root.rglob("*")):
            if not source.is_file() or source.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
                continue
            relative = source.relative_to(root).as_posix()
            key = relative.casefold()
            old = work[namespace].get(key, {})
            sha = digest(source)
            same = old.get("sha256") == sha and old.get("figma_url") == config.get("figma_url")
            work[namespace][key] = {**old, "source": str(source.resolve()), "relative": relative,
                "sha256": sha, "group": source.parent.parent.name if source.parent.name == "demo" else source.parent.name,
                "figma_url": config.get("figma_url"),
                "remote_status": old.get("remote_status", "pending") if same else "pending"}
    # Refresh a changed destination even when the approved pixels are unchanged.
    for item in work[namespace].values():
        if item.get("figma_url") != config.get("figma_url"):
            item.update(figma_url=config.get("figma_url"), remote_status="pending")
            item.pop("node_id", None)
    write(kit / "briefs/project_sync.json", work)
    return {"figma_url": config.get("figma_url"), "namespace": namespace,
            "section": "Demo chốt trong phiên" if namespace == "approved" else "Demo bản cuối sau Export",
            "items": [{"key": key, **item} for key, item in work[namespace].items()
                      if item.get("remote_status") != "verified"],
            "note": "Dùng connector để cập nhật và xem lại Figma. Đây chỉ là hàng đợi, chưa ghi remote."}


def mark_synced(kit, namespace, key, sha256, node_id, url):
    work = queue(kit)
    item = work[namespace][key]
    target = configuration(kit).get("figma_url")
    if not target or item.get("figma_url") != target or figma_key(url) != figma_key(target):
        raise ValueError("Node phải thuộc đúng file Figma được cấu hình.")
    if item["sha256"] != sha256 or digest(item["source"]) != sha256:
        raise ValueError("Ảnh đã thay đổi; không đánh dấu đồng bộ bằng hash cũ.")
    if not re.fullmatch(r"\d+:\d+", node_id):
        raise ValueError("Cần node ID đã xác minh trên Figma.")
    item.update(remote_status="verified", node_id=node_id, node_url=url, verified_at=now())
    write(kit / "briefs/project_sync.json", work)
    return item


def archive_exported(kit, files):
    config = configuration(kit)
    if not config.get("exported_demo_folder"):
        return {"status": "not-configured"}
    root = Path(config["exported_demo_folder"])
    records = read(kit / ".gui/export_copies.json", {})
    errors = []
    for relative in files:
        source = local_file(kit, relative)
        parts = Path(relative).parts
        if source.suffix.lower() != ".png" or "demo" not in parts:
            continue
        # Delivery's screen/demo path is retained; variants stay distinct.
        index = parts.index("demo")
        target = root / Path(*parts[index - 1:])
        key = target.relative_to(root).as_posix().casefold()
        try:
            expected = digest(source)
            if target.exists() and digest(target) not in (expected, records.get(key)):
                raise ValueError("File đích đã thay đổi ngoài lần xuất được ghi nhận.")
            exact_copy(source, target)
            records[key] = expected
        except (OSError, ValueError) as error:
            errors.append({"file": relative, "error": str(error)})
    write(kit / ".gui/export_copies.json", records)
    plan = sync_plan(kit, "exported")
    return {"status": "pending" if errors else "copied", "errors": errors,
            "figma_pending": len(plan["items"])}


def component(kit, name, source, box=None, replace=False):
    """Capture pixels once from the approved master; never regenerate or upscale."""
    identifier(name)
    source = local_file(kit, source)
    records_path = kit / "style/reusable_components.json"
    records = read(records_path, {"components": {}, "approved_sources": {}})
    master = kit / "style/components" / f"{name}.png"
    if name in records["components"] and not replace:
        raise ValueError("Component đã có master; dùng lại hoặc yêu cầu thay thiết kế rõ ràng.")
    source_hash = digest(source)
    approved_hashes = {row.get("sha256") for row in records.get("approved_sources", {}).values()}
    approved_hashes.update(row.get("sha256") for row in records.get("source_history", []))
    if source_hash not in approved_hashes:
        raise ValueError("Nguồn component phải là ảnh đã chốt được ghi nhận trong kit.")
    with Image.open(source) as image:
        image.load()
        if box:
            left, top, right, bottom = box
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
                raise ValueError("Vùng cắt nằm ngoài ảnh gốc.")
            image = image.crop(tuple(box))
        master.parent.mkdir(parents=True, exist_ok=True)
        if replace and master.exists():
            exact_copy(master, kit / "style/component_history" / name / f"{digest(master)}.png")
        image.save(master, format="PNG")
        size = list(image.size)
    records["components"][name] = {"master": master.relative_to(kit).as_posix(), "size": size,
        "sha256": digest(master), "source": source.relative_to(kit).as_posix(),
        "source_sha256": source_hash, "box": box, "alpha_note": "Pixels retained; no inferred transparency."}
    write(records_path, records)
    return records["components"][name]


FAMILIES = "briefs/mockup/components.json"
HEX = re.compile(r"#[0-9a-fA-F]{6}")
BOARD_COLOURS = ["#E6194B", "#3CB44B", "#4363D8", "#F58231", "#911EB4", "#42D4F4", "#F032E6", "#9A6324",
                 "#000075", "#808000"]


def check_families(components, sizes):
    """Errors of a components table: a variant is the same drawing as its base in other colours."""
    errors = []
    for cid, comp in components.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9_]*", cid):
            errors.append(f"{cid}: id chỉ gồm a-z, 0-9 và _")
        if not isinstance(comp, dict) or not isinstance(comp.get("role"), str) or not comp.get("role"):
            errors.append(f"{cid}: thiếu role")
            continue
        base_id = comp.get("variant_of")
        if base_id is None:
            if "colors" in comp:
                errors.append(f"{cid}: colors chỉ ghi ở biến thể (có variant_of)")
        else:
            base = components.get(base_id)
            if base_id == cid or not isinstance(base, dict):
                errors.append(f"{cid}: variant_of '{base_id}' không có trong bảng")
            elif base.get("variant_of") is not None:
                errors.append(f"{cid}: gốc '{base_id}' lại là biến thể; chỉ một cấp")
            elif base.get("role") != comp["role"]:
                errors.append(f"{cid}: role '{comp['role']}' khác role của gốc '{base_id}'")
            pairs = comp.get("colors")
            if (not isinstance(pairs, list) or not 1 <= len(pairs) <= 6
                    or not all(isinstance(p, list) and len(p) == 2 and all(isinstance(c, str) and HEX.fullmatch(c)
                                                                           for c in p) for p in pairs)):
                errors.append(f"{cid}: colors là 1–6 cặp [\"#rrggbb\", \"#rrggbb\"] (màu gốc → màu biến thể)")
        if "state" in comp and not (isinstance(comp["state"], str) and comp["state"]):
            errors.append(f"{cid}: state là một chuỗi")
        stretch = comp.get("stretchable")
        if stretch is not None and not (isinstance(stretch, dict) and stretch.get("axes") in ("x", "y", "xy")):
            errors.append(f"{cid}: stretchable là {{\"axes\": \"x\" | \"y\" | \"xy\"}}")
            stretch = None
        if base_id is not None and isinstance(components.get(base_id), dict) \
                and (stretch or {}).get("axes") != (components[base_id].get("stretchable") or {}).get("axes"):
            errors.append(f"{cid}: stretchable phải giống gốc '{base_id}'")
        apart = comp.get("not_same_as")
        if apart is not None and not (isinstance(apart, dict) and all(
                isinstance(v, str) and v.strip() for v in apart.values())):
            errors.append(f"{cid}: not_same_as là {{\"<id khác>\": \"lý do hình khác nhau\"}}")
        placements = comp.get("placements")
        if not isinstance(placements, list) or not placements:
            errors.append(f"{cid}: cần ít nhất một placement")
            continue
        for p in placements:
            box = p.get("box") if isinstance(p, dict) else None
            if (not isinstance(p, dict) or not isinstance(p.get("screen"), str) or not isinstance(box, list)
                    or len(box) != 4 or not all(isinstance(v, int) for v in box) or box[2] <= 0 or box[3] <= 0):
                errors.append(f"{cid}: placement là {{\"screen\": ..., \"box\": [x, y, w, h]}} số nguyên")
                continue
            size = sizes.get(p["screen"])
            if size and (box[0] < 0 or box[1] < 0 or box[0] + box[2] > size[0] or box[1] + box[3] > size[1]):
                errors.append(f"{cid}: box {box} vượt ảnh {p['screen']} {list(size)}")
            if "label" in p and not (isinstance(p["label"], str) and p["label"].strip()):
                errors.append(f"{cid}: label của placement là một chuỗi")
    # One drawing used at several sizes is one component stretched by 9-slice: it must say on which axes.
    for cid, comp in components.items():
        if not isinstance(comp, dict) or comp.get("variant_of") is not None:
            continue
        family = [c for i, c in components.items() if isinstance(c, dict) and (i == cid or c.get("variant_of") == cid)]
        boxes = [p["box"] for c in family for p in c.get("placements") or []
                 if isinstance(p, dict) and isinstance(p.get("box"), list) and len(p["box"]) == 4
                 and all(isinstance(v, int) for v in p["box"])]
        axes = (comp.get("stretchable") or {}).get("axes", "") if isinstance(comp.get("stretchable"), dict) else ""
        for axis, index in (("x", 2), ("y", 3)):
            seen = [b[index] for b in boxes]
            if seen and max(seen) - min(seen) > SAME_SIZE and axis not in (axes or ""):
                errors.append(f"{cid}: dùng ở nhiều cỡ theo trục {axis} ({min(seen)}–{max(seen)} px) nhưng "
                              f"chưa ghi stretchable có trục {axis}; khác hình thì tách component")
    return errors


FILL_GAP = 70          # brightness gap (0-255) between two fills that marks another build
INDICATOR_CONTROLS = {"select-one": "radio", "select-many": "checkbox", "toggle": "toggle"}
INDICATOR_ROLES = {"radio", "checkbox", "toggle", "switch", "indicator"}


def fill_level(image, box):
    """Median brightness of a component's face: dark translucent panel or solid bright fill."""
    import numpy as np

    x, y, w, h = box
    inset_x, inset_y = max(2, w // 6), max(2, h // 6)
    face = image.crop((x + inset_x, y + inset_y, x + w - inset_x, y + h - inset_y)).convert("HSV")
    return float(np.median(np.asarray(face, dtype=np.float32)[..., 2]))


SAME_SIZE = 6          # placements within this many px are the same size
SHAPE_MATCH = (0.65, 0.5)  # mean and weakest corner match for "the same 9-slice frame"


def same_shape(image, components, screen):
    """Pairs of separate components on this screen that look like one 9-slice frame.

    9-slice keeps the four corners at their pixel size and stretches only the middle, so the same
    frame at two sizes has the same corners. Each corner patch of one box is compared, as an edge
    map that ignores colour, with the same corner of the other, allowing a few px of offset.
    Returns {"components": [a, b], "match": n, "colour": "same" | "different"}; a pair the table
    already explains (one family, or not_same_as with a reason) is left out.
    """
    import numpy as np

    gray = np.asarray(image.convert("L"), dtype=np.float32)
    gy, gx = np.zeros_like(gray), np.zeros_like(gray)
    gy[1:-1], gx[:, 1:-1] = gray[2:] - gray[:-2], gray[:, 2:] - gray[:, :-2]
    edge = np.hypot(gx, gy)

    def ncc(a, b):
        a, b = a - a.mean(), b - b.mean()
        norm = float(np.linalg.norm(a) * np.linalg.norm(b))
        return float((a * b).sum() / norm) if norm > 1e-3 else 0.0

    def match(a, b):
        c = min(28, a[2] // 3, a[3] // 3, b[2] // 3, b[3] // 3)
        if c < 10:
            return None
        scores = []
        for k in range(4):
            ax, ay = a[0] + (a[2] - c) * (k % 2), a[1] + (a[3] - c) * (k // 2)
            bx, by = b[0] + (b[2] - c) * (k % 2), b[1] + (b[3] - c) * (k // 2)
            patch, best = edge[ay:ay + c, ax:ax + c], -1.0
            if float(patch.std()) < 2:
                return None  # a flat corner says nothing
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    other = edge[max(0, by + dy):by + dy + c, max(0, bx + dx):bx + dx + c]
                    if other.shape == patch.shape:
                        best = max(best, ncc(patch, other))
            scores.append(best)
        return float(np.mean(scores)), min(scores)

    def hue(box):
        x, y, w, h = box
        hsv = np.asarray(image.crop((x, y, x + w, y + h)).convert("HSV"), dtype=np.float32)
        inset = max(3, round(min(w, h) * 0.15))
        ring = np.ones(hsv.shape[:2], dtype=bool)
        ring[inset:h - inset, inset:w - inset] = False
        hsv = hsv[ring]
        weight = hsv[:, 1] * hsv[:, 2] / 255.0
        if weight.mean() < 20:
            return None
        angle = hsv[:, 0] / 255.0 * 2 * np.pi
        return float(np.degrees(np.arctan2((np.sin(angle) * weight).sum(), (np.cos(angle) * weight).sum())) % 360)

    def root(cid):
        return components[cid].get("variant_of") or cid

    shown = {cid: next((p["box"] for p in comp["placements"] if p["screen"] == screen), None)
             for cid, comp in components.items()}
    # Small controls (a radio dot, a + button) have no 9-slice corners to compare.
    ids = sorted(c for c, box in shown.items() if box and min(box[2], box[3]) >= 60)
    found = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if root(a) == root(b):
                continue
            if b in (components[a].get("not_same_as") or {}) or a in (components[b].get("not_same_as") or {}):
                continue
            score = match(shown[a], shown[b])
            if not score or score[0] < SHAPE_MATCH[0] or score[1] < SHAPE_MATCH[1]:
                continue
            if abs(fill_level(image, shown[a]) - fill_level(image, shown[b])) > FILL_GAP:
                continue  # a solid filled button and an outlined dark panel are different builds
            ha, hb = hue(shown[a]), hue(shown[b])
            differs = (ha is None) != (hb is None) or (ha is not None and abs((ha - hb + 180) % 360 - 180) >= 25)
            found.append({"components": [a, b], "match": round(score[0], 2),
                          "colour": "different" if differs else "same",
                          "role": "same" if components[a].get("role") == components[b].get("role") else "different"})
    return found


def suggest_variants(image, components, screen):
    """Pairs of bases on this screen drawn with the same frame in other colours.

    A 9-slice variant keeps its frame (corners, borders, bottom bar) and only stretches the
    middle, while the icon or text inside changes. So only the frame is compared: the outer
    strips at the left and right ends, as profiles of where edges fall from top to bottom,
    which ignore colour. The same profiles with a different hue in the frame ring suggest a
    colour variant; the narrower box is proposed as the base.
    """
    import numpy as np

    def caps(box):
        x, y, w, h = box
        if h < 16 or w < 16:
            return None
        strip = max(2, round(min(w, h) * 0.08))
        out = []
        for left in (x, x + w - strip):
            a = np.asarray(image.crop((left, y, left + strip, y + h)).convert("RGB"), dtype=np.float32)
            rows = a.mean(axis=1)                      # one colour per row
            edge = np.abs(np.diff(rows, axis=0)).max(axis=1)
            edge = np.interp(np.linspace(0, len(edge) - 1, 32), np.arange(len(edge)), edge)
            edge -= edge.mean()
            norm = float(np.linalg.norm(edge))
            out.append(edge / norm if norm > 1e-3 else None)
        return out if all(c is not None for c in out) else None

    def hue(box):
        x, y, w, h = box
        hsv = np.asarray(image.crop((x, y, x + w, y + h)).convert("HSV"), dtype=np.float32)
        inset = max(3, round(min(w, h) * 0.15))
        ring = np.ones(hsv.shape[:2], dtype=bool)
        ring[inset:h - inset, inset:w - inset] = False
        hsv = hsv[ring]
        weight = hsv[:, 1] * hsv[:, 2] / 255.0
        if weight.mean() < 20:
            return None  # grey frame: no main hue
        angle = hsv[:, 0] / 255.0 * 2 * np.pi
        return float(np.degrees(np.arctan2((np.sin(angle) * weight).sum(), (np.cos(angle) * weight).sum())) % 360)

    shown = {}
    for cid, comp in components.items():
        if comp.get("variant_of") is None:
            box = next((p["box"] for p in comp["placements"] if p["screen"] == screen), None)
            if box:
                shown[cid] = (box, caps(box), hue(box))
    found = []
    ids = sorted(shown)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            (box_a, caps_a, hue_a), (box_b, caps_b, hue_b) = shown[a], shown[b]
            if caps_a is None or caps_b is None or components[a].get("role") != components[b].get("role"):
                continue
            # Boxes are measured by eye: allow a few samples of offset and one weak side.
            match = max(max(float(caps_a[k] @ np.roll(caps_b[k], shift)) for shift in range(-3, 4))
                        for k in (0, 1))
            if match < 0.6:  # a suggestion to look at, not a decision
                continue
            if hue_a is None or hue_b is None:
                continue  # a grey frame: its picture, not its colour, tells them apart
            if abs(fill_level(image, box_a) - fill_level(image, box_b)) > FILL_GAP:
                continue  # another fill type is another build, not a colour variant
            gap = abs((hue_a - hue_b + 180) % 360 - 180)
            if gap < 25:
                continue
            base_id, variant = (a, b) if box_a[2] <= box_b[2] else (b, a)
            found.append({"base": base_id, "variant": variant, "frame_match": round(match, 2),
                          "hue_gap": round(gap)})
    return found


def candidates_sheet(kit, screen, board, components, pairs):
    """The look-alike components side by side at one scale, for one short question to the user."""
    from PIL import ImageDraw, ImageFont

    ids = sorted({c for p in pairs for c in p["components"]})
    crops = []
    for cid in ids:
        x, y, w, h = next(p["box"] for p in components[cid]["placements"] if p["screen"] == screen)
        crops.append((cid, board.crop((x, y, x + w, y + h))))
    pad, label_h = 16, 26
    width = max(c.width for _, c in crops) + 2 * pad
    sheet = Image.new("RGB", (width, sum(c.height + label_h + pad for _, c in crops) + pad), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        face = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        face = ImageFont.load_default(size=18)
    top = pad
    for cid, crop in crops:
        draw.text((pad, top), f"{cid} ({components[cid]['role']})", fill="black", font=face)
        sheet.paste(crop, (pad, top + label_h))
        top += crop.height + label_h + pad
    out = kit / "preview/components" / f"{screen}__candidates.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out.relative_to(kit).as_posix()


def families(kit, screen, draft=None, image=None):
    """Merge one screen's components into briefs/mockup/components.json and draw its labelled board.

    Runs only on the screen's approved demo: the board is made once, after Chốt demo, never on a
    draft under revision. The draft holds {"components": {id: {...}}} with this screen's
    placements only, measured on that exact image; placements of other screens are kept. The
    table records the image's sha256 per screen, and a board whose boxes were measured on another
    image is refused (STALE_BOARD) until the boxes are measured again.
    """
    identifier(screen)
    if image is not None:
        raise ValueError("Bảng component chỉ làm trên demo đã chốt (style/concepts/<screen>__approved.png), "
                         "sau Chốt demo; không làm trên bản nháp.")
    source = kit / "style/concepts" / f"{screen}__approved.png"
    if not source.exists():
        raise ValueError(f"Màn {screen} chưa chốt demo: chưa có {source.relative_to(kit).as_posix()}.")
    sha = digest(source)
    path = kit / FAMILIES
    table = read(path, {"components": {}}) or {"components": {}}
    components = table.setdefault("components", {})
    measured = table.setdefault("measured_on", {})
    if draft is None and measured.get(screen, {}).get("sha256") != sha:
        raise ValueError(f"STALE_BOARD: các khung của màn {screen} không được đo trên demo đã chốt hiện tại; "
                         "đo lại trên ảnh đã chốt và chạy lại với --file.")
    if draft is not None:
        measured[screen] = {"image": source.relative_to(kit).as_posix(), "sha256": sha}
        incoming = (read(Path(draft)) or {}).get("components")
        if not isinstance(incoming, dict):
            raise ValueError("File nháp cần {\"components\": {...}}.")
        for comp in components.values():
            comp["placements"] = [p for p in comp.get("placements", []) if p.get("screen") != screen]
        for cid, comp in incoming.items():
            if not isinstance(comp, dict):
                raise ValueError(f"{cid}: mỗi component là một object")
            mine = [{**p, "screen": screen} for p in comp.get("placements", []) if isinstance(p, dict)]
            kept = components.get(cid, {}).get("placements", [])
            components[cid] = {**{k: v for k, v in comp.items() if k != "placements"}, "placements": kept + mine}
        for cid in [c for c, comp in components.items() if not comp.get("placements")]:
            del components[cid]
    with Image.open(source) as img:
        board = img.convert("RGB")
    errors = check_families(components, {screen: board.size})
    if errors:
        raise ValueError("Bảng component sai: " + "; ".join(errors))
    alike = same_shape(board, components, screen)
    here = {c: next((p["box"] for p in comp["placements"] if p["screen"] == screen), None)
            for c, comp in components.items()}
    # A variant is its base's build in other colours or another state. Another fill type is another build.
    unlike = []
    for cid, comp in components.items():
        base_id = comp.get("variant_of")
        # A state variant (selected, disabled) may light or fill its face; a colour variant may not.
        if base_id and here.get(cid) and here.get(base_id) and not comp.get("state")                 and not comp.get("same_structure_as_base"):
            gap = abs(fill_level(board, here[cid]) - fill_level(board, here[base_id]))
            if gap > FILL_GAP:
                unlike.append((cid, base_id, round(gap)))
    # Small repeated controls are components of their own, not part of the row they sit in.
    spec = read(kit / "briefs/mockup/functions" / f"{screen}.json") or {}
    roles_here = {comp.get("role") for c, comp in components.items() if here.get(c)}
    controls = sorted({(e["id"], INDICATOR_CONTROLS[e["control"]]) for e in spec.get("elements", [])
                       if e.get("control") in INDICATOR_CONTROLS and not e.get("no_indicator")})
    missing = [] if roles_here & INDICATOR_ROLES else controls
    if draft is not None:
        problems = []
        must = [p for p in alike if p["role"] == "same"]
        unsure = [p for p in alike if p["role"] == "different"]

        def names(pairs):
            return "; ".join(f"{p['components'][0]} ~ {p['components'][1]} "
                             f"({'khác màu' if p['colour'] == 'different' else 'cùng màu'}, khớp {p['match']})"
                             for p in pairs)
        if must:
            problems.append(
                "SAME_SHAPE: cùng role, cùng kiểu nền và cùng góc 9-slice nhưng đang là component riêng: " + names(must)
                + ". Cùng màu: gộp thành MỘT gốc, mỗi chỗ dùng một placement (kèm label) và ghi stretchable. Khác màu "
                "hoặc trạng thái: variant_of + colors. Hình thật sự khác: not_same_as {\"<id kia>\": \"lý do\"}.")
        if unsure:
            sheet = candidates_sheet(kit, screen, board, components, unsure)
            problems.append(
                "UNSURE_SAME_SHAPE: khác role nhưng trông cùng một khung: " + names(unsure) + ". Đừng đoán: tự so cấu "
                "trúc (kiểu nền, cách dựng viền, góc, hiệu ứng). Nếu rõ thì gộp hoặc ghi not_same_as kèm lý do; nếu "
                f"không rõ, cho người dùng xem {sheet} và hỏi MỘT câu ngắn \"Các khung này là cùng một component hay "
                "khác nhau?\", rồi ghi câu trả lời (gộp, hoặc not_same_as với lời họ).")
        if unlike:
            problems.append(
                "VARIANT_STRUCTURE: biến thể có kiểu nền khác hẳn gốc: "
                + "; ".join(f"{c} ~ {b} (chênh sáng {g})" for c, b, g in unlike)
                + ". Nút đặc bóng không phải biến thể của khung tối viền mảnh: tách thành gốc riêng. Chỉ khi đúng là "
                "cùng cấu trúc (ví dụ trạng thái chọn làm sáng nền) mới ghi same_structure_as_base kèm lý do.")
        if missing:
            problems.append(
                "MISSING_CONTROL: màn có điều khiển " + ", ".join(f"{i} ({kind})" for i, kind in missing)
                + " nhưng bảng chưa có component nào role radio/checkbox/toggle. Nút tròn chọn, ô tick, công tắc, nút + "
                "lặp lại trong các hàng là component riêng với biến thể trạng thái (selected/normal), không gộp vào "
                "khung hàng. Đo box từng cái và thêm vào bảng.")
        if problems:
            raise ValueError(" ".join(problems) + " Bảng chưa được lưu.")
        write(path, table)

    from PIL import ImageDraw, ImageFont

    def font(size):
        for name in ("arial.ttf", "Arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                pass
        return ImageFont.load_default(size=size)

    # The board shows the approved demo untouched beside the labelled copy, so labels never hide
    # what the demo shows. Labels are small tags inside each box's top-left corner.
    clean = board.copy()
    overlay = Image.new("RGBA", board.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    line = max(2, board.width // 480)
    bases = [c for c, comp in components.items() if comp.get("variant_of") is None]
    shown = []
    for cid, comp in components.items():
        base = comp.get("variant_of") or cid
        colour = BOARD_COLOURS[bases.index(base) % len(BOARD_COLOURS)]
        rgb = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
        first = True
        for p in comp["placements"]:
            if p["screen"] != screen:
                continue
            x, y, w, h = p["box"]
            # The base is named once; its other uses are the same component at another size.
            if comp.get("variant_of"):
                label = f"{cid} = biến thể của {base}" if first else f"{cid} · {w}×{h}"
            else:
                label = f"{cid} (gốc)" if first else f"{cid} · {w}×{h}"
            if p.get("label"):
                label += f" · {p['label']}"
            first = False
            draw.rectangle([x, y, x + w - 1, y + h - 1], outline=rgb + (255,), width=line)
            size = max(10, board.width // 80)
            while size > 10 and draw.textbbox((0, 0), label, font=font(size))[2] > w - 8:
                size -= 1
            face = font(size)
            tw, th = draw.textbbox((0, 0), label, font=face)[2:]
            draw.rectangle([x + line, y + line, x + line + tw + 6, y + line + th + 6], fill=rgb + (200,))
            draw.text((x + line + 3, y + line + 2), label, fill=(255, 255, 255, 255), font=face)
            shown.append(cid)
    labelled = Image.alpha_composite(board.convert("RGBA"), overlay).convert("RGB")
    head = max(28, board.width // 40)
    gap = max(12, board.width // 100)
    # Below the pictures: each base once, with its sizes and colour variants.
    rows = []
    for b in bases:
        family = [(c, comp) for c, comp in components.items() if c == b or comp.get("variant_of") == b]
        here = [p["box"] for _, comp in family for p in comp["placements"] if p["screen"] == screen]
        if not here:
            continue
        sizes = sorted({(bx[2], bx[3]) for bx in here})
        axes = (components[b].get("stretchable") or {}).get("axes")
        text = f"{b} ({components[b]['role']}): {len(here)} chỗ dùng, {len(sizes)} cỡ"
        text += f", 9-slice trục {axes}" if axes else ", không giãn"
        variants = [c for c, comp in family if c != b]
        if variants:
            text += " · biến thể: " + ", ".join(variants)
        rows.append((b, text))
    title = font(max(14, head * 2 // 3))
    row_h = max(22, head * 3 // 4)
    legend = row_h * (len(rows) + 1) + gap
    canvas = Image.new("RGB", (board.width * 2 + gap, board.height + head + legend), "white")
    canvas.paste(clean, (0, head))
    canvas.paste(labelled, (board.width + gap, head))
    caption = ImageDraw.Draw(canvas)
    caption.text((8, board.height + head + gap // 2), f"{len(rows)} component gốc trên màn này:", fill="black",
                 font=title)
    for i, (b, text) in enumerate(rows):
        colour = BOARD_COLOURS[bases.index(b) % len(BOARD_COLOURS)]
        top = board.height + head + gap // 2 + row_h * (i + 1)
        caption.rectangle([8, top + 4, 8 + row_h - 8, top + row_h - 4], fill=colour)
        caption.text((8 + row_h, top), text, fill="black", font=font(max(12, row_h * 2 // 3)))
    caption.text((8, head // 6), f"Demo đã chốt: {source.name}", fill="black", font=title)
    caption.text((board.width + gap + 8, head // 6), "Component và biến thể", fill="black", font=title)
    out = kit / "preview/components" / f"{screen}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    groups = {b: [c for c, comp in components.items() if comp.get("variant_of") == b] for b in bases}
    return {"board": out.relative_to(kit).as_posix(), "table": FAMILIES, "on_screen": sorted(set(shown)),
            "families": {b: v for b, v in groups.items() if v},
            "suggested_variants": suggest_variants(board, components, screen), "same_shape": alike}


def compose(kit, layout, output):
    spec = read(layout)
    records = read(kit / "style/reusable_components.json", {}).get("components", {})
    canvas = Image.new("RGBA", tuple(spec["size"]), tuple(spec.get("color", [0, 0, 0, 0])))
    if spec.get("background"):
        with Image.open(local_file(kit, spec["background"])) as background:
            if background.size != canvas.size:
                raise ValueError("Background phải đúng kích thước canvas; không tự kéo giãn.")
            canvas.alpha_composite(background.convert("RGBA"))
    for item in spec.get("components", []):
        master = records[item["id"]]
        path = local_file(kit, master["master"])
        if digest(path) != master["sha256"]:
            raise ValueError(f"Master {item['id']} đã đổi ngoài bản ghi; dừng để tránh trôi chi tiết.")
        with Image.open(path) as image:
            image = image.convert("RGBA")
            size = (item.get("width", image.width), item.get("height", image.height))
            if size != image.size:
                if not item.get("allow_scale") or abs(size[0] / image.width - size[1] / image.height) > .001:
                    raise ValueError("Giữ nguyên sprite; chỉ scale đồng dạng từ master khi đã cho phép.")
                image = image.resize(size, Image.Resampling.NEAREST if item.get("pixel_art") else Image.Resampling.LANCZOS)
            x, y = int(item["x"]), int(item["y"])
            if x < 0 or y < 0 or x + image.width > canvas.width or y + image.height > canvas.height:
                raise ValueError("Component bị cắt khỏi canvas.")
            canvas.alpha_composite(image, (x, y))
    path = local_file(kit, output)
    if path.is_relative_to((kit / "style/components").resolve()):
        raise ValueError("Không ghi demo đè lên sprite master.")
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)
    return {"output": str(path), "components_reused": len(spec.get("components", []))}


def pending_question(kit):
    question = read(kit / ".gui/question.json", {})
    return question if question.get("status") == "waiting" else None


def question(kit, text=None, options=None, answer=None, evidence=None):
    path = kit / ".gui/question.json"
    entry = read(path, {})
    if answer is not None:
        if not pending_question(kit) or not evidence or answer not in entry.get("options", []):
            raise ValueError("Chỉ nhận lựa chọn đã được người dùng gửi; Skip/đóng bảng vẫn là chờ.")
        entry.update(status="answered", answer=answer, evidence=evidence, answered_at=now())
    elif text:
        if pending_question(kit):
            raise ValueError("Câu hỏi trước vẫn chờ trả lời; không thay bằng câu hỏi/form khác.")
        if not options:
            raise ValueError("Cần danh sách lựa chọn.")
        entry = {"text": text, "options": options, "status": "waiting", "created": now()}
    write(path, entry)
    checkpoint(kit)
    return entry


def cancel_question(kit, evidence):
    if not evidence or not pending_question(kit):
        raise ValueError("Cần yêu cầu đổi/hủy tác vụ rõ ràng từ người dùng để hủy câu đang chờ.")
    entry = read(kit / ".gui/question.json", {})
    entry.update(status="superseded", evidence=evidence, updated=now())
    write(kit / ".gui/question.json", entry)
    checkpoint(kit)
    return entry


def checkpoint(kit):
    commands = read(kit / ".gui/state.json", {})
    snapshot = {"updated": now(), "kit": str(kit.resolve()), "project_workflow": configuration(kit),
        "current": commands.get("current"),
        "runs": {k: {n: v for n, v in row.items() if n not in ("baseline", "created")}
                 for k, row in commands.get("runs", {}).items()},
        "pending_question": pending_question(kit), "form": read(kit / ".gui/ask.json"),
        "screens": project_screens(kit), "demo_register": "briefs/mockup/demos.json",
        "sprite_masters": "style/reusable_components.json", "sync_queue": "briefs/project_sync.json"}
    write(kit / ".gui/handoff.json", snapshot)
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["resolve", "catalog", "approve", "sync-plan", "mark-synced",
                                            "component", "components", "compose", "checkpoint", "question", "answer", "cancel-question"])
    parser.add_argument("kit", type=Path, help="Kit path; resolve takes the project path instead")
    parser.add_argument("--file", type=Path)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--screen")
    parser.add_argument("--label", default="")
    parser.add_argument("--group", default="")
    parser.add_argument("--evidence", default="")
    parser.add_argument("--filename")
    parser.add_argument("--namespace", choices=["approved", "exported"], default="approved")
    parser.add_argument("--key")
    parser.add_argument("--sha256")
    parser.add_argument("--node-id")
    parser.add_argument("--url")
    parser.add_argument("--id")
    parser.add_argument("--source")
    parser.add_argument("--box", type=int, nargs=4)
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--text")
    parser.add_argument("--options", nargs="+")
    parser.add_argument("--choice")
    args = parser.parse_args()
    if hasattr(__import__("sys").stdout, "reconfigure"):
        __import__("sys").stdout.reconfigure(encoding="utf-8")
    try:
        kit = args.kit.resolve()
        if args.command == "resolve": result = resolve_project(kit) or {"status": "NOT_REGISTERED"}
        elif args.command == "catalog": result = catalog(kit, args.file)
        elif args.command == "approve": result = approve(kit, args.screen, args.image, args.label, args.group, args.evidence, args.filename)
        elif args.command == "sync-plan": result = sync_plan(kit, args.namespace)
        elif args.command == "mark-synced": result = mark_synced(kit, args.namespace, args.key, args.sha256, args.node_id, args.url)
        elif args.command == "component": result = component(kit, args.id, args.source, args.box, args.replace)
        elif args.command == "components": result = families(kit, args.screen, args.file, args.image)
        elif args.command == "compose": result = compose(kit, args.file, args.output)
        elif args.command == "checkpoint": result = checkpoint(kit)
        elif args.command == "question": result = question(kit, args.text, args.options)
        elif args.command == "cancel-question": result = cancel_question(kit, args.evidence)
        else: result = question(kit, answer=args.choice, evidence=args.evidence)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "ERROR", "message": str(error)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
