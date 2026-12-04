"""Export form -> briefs/export.json (schema gui.brief.export/2, design 01 3.5.2 / 6.1).

Decisions applied here:
  K1/Đ4  sprites_png is "sprites only"; ui_kit already contains the sprites, so the two
         are not chosen together. zip needs at least one other format.
  Đ7     unity is not offered; a posted "unity" is not in the option list and is refused.
  M2     fidelity_mode is declared per source, only here.
  M4/K3  requested_states is empty unless the user ticks a state.
  Đ9     every mockup image sent with the form becomes an approved design target at
         submit: one `export_source` ledger line per image, and only for an image this
         server served to the browser in the submitting session.
  S6/Đ5  Photoshop script consent is a ledger line, once per install; nothing is
         configured from the form.
"""

from __future__ import annotations

from pathlib import Path

from .. import approvals, hosts
from .._util import now_iso, sha256_file, slug
from ..forms import FormError

SCHEMA = "gui.brief.export/2"
PSD = {"components_psd", "screen_psd"}
CONSENT_TEXT = ("Cho phép tắt cảnh báo chạy script của bản Photoshop này "
                "(đổi WarnRunningScripts trong PSUserConfig.txt, có bản sao lưu)")


def build(ctx) -> tuple[dict, list[dict]]:
    a, kit = ctx.answers, Path(ctx.kit)
    entries: list[dict] = []
    formats = list(a.get("format") or [])
    if "zip" in formats and len(formats) < 2:
        raise FormError("Chưa chọn loại file để đóng gói.", {"format": "ZIP cần đi cùng ít nhất một loại file khác."})
    if "sprites_png" in formats and "ui_kit" in formats:
        raise FormError("Chọn trùng.", {"format": "\"Bộ UI kit\" đã gồm sprite PNG; chỉ chọn một trong hai."})

    source = a.get("source") or "provided"
    sources: list[dict] = []
    if source == "provided":
        counts: dict[str, int] = {}
        for i, item in enumerate(a.get("screens") or []):
            if item["key"] not in ctx.uploads.files:
                raise FormError("Tệp không thuộc form này.", {"screens": "Có tệp không thuộc lần mở form này; thêm lại ảnh."})
            f = ctx.uploads.settle(item["key"])
            path = kit / f["path"]
            sha = sha256_file(path)
            seen = ctx.shown.get(sha)
            if not seen:
                raise FormError("Ảnh chưa được hiển thị.", {
                    "screens": f"Ảnh {f['name']} chưa được hiển thị trên form (hoặc đã bị đổi sau khi tải lên). Tải lại trang rồi thêm lại ảnh."})
            fields = item.get("fields") or {}
            screen = slug(fields.get("screen")) or slug(Path(f["name"]).stem) or f"screen_{i + 1}"
            counts[screen] = counts.get(screen, 0) + 1
            layout = f"{screen}__v{counts[screen]}"
            image = {"path": f["path"], "sha256": sha}
            sources.append({"screen": screen, "layout": layout, "label": fields.get("screen") or screen,
                            "note": fields.get("note") or "", "image": image, "size": f["size"],
                            "fidelity_mode": "redraw" if fields.get("fidelity_redraw") else "standard",
                            "approval_id": None})
            entries.append({"slot": ("sources", len(sources) - 1), "kind": "export_source",
                            "subject": {"type": "layout", "id": layout, "screen": screen,
                                        "submission_id": ctx.submission_id},
                            "approved": [image], "binds": {"size": f["size"]}, "shown": [seen],
                            "answer": {"question": f"Dùng ảnh {f['name']} làm bản chốt của màn {screen}?",
                                       "value": "approve", "label": "Gửi form export", "note": fields.get("note") or ""}})
        if not sources:
            raise FormError("Thiếu ảnh.", {"screens": "Thêm ít nhất một ảnh mockup để export."})
    else:
        eff = approvals.effective(kit)
        for layout in a.get("layouts") or []:
            got = approvals.approved_for(kit, layout, ("demo",), eff)
            rec = next((r for r in got["approved"] if r["approved"]), None)
            if rec is None:
                raise FormError("Màn chưa duyệt.", {"layouts": f"Màn {layout} không còn bản ghi duyệt demo có hiệu lực."})
            image = rec["approved"][0]
            path = kit / image["path"]
            if not path.is_file() or sha256_file(path) != image["sha256"]:
                raise FormError("Demo đã đổi.", {"layouts": f"Ảnh demo của {layout} đã đổi sau khi duyệt; cần duyệt lại."})
            from PIL import Image
            with Image.open(path) as im:
                size = [im.width, im.height]
            screen = str(rec["subject"].get("screen") or rec["subject"]["id"])
            sources.append({"screen": screen, "layout": layout, "label": screen, "note": "",
                            "image": {"path": image["path"], "sha256": image["sha256"]}, "size": size,
                            "fidelity_mode": "standard", "approval_id": rec["id"]})
        if not sources:
            raise FormError("Chưa chọn màn.", {"layouts": "Chọn ít nhất một màn."})

    photoshop = psd = None
    if PSD & set(formats):
        choice = a.get("photoshop")
        path = a.get("photoshop_path", "").strip().strip('"') if choice == "other" else choice
        exe = Path(path or "")
        if not path or not exe.is_absolute() or exe.name.lower() != "photoshop.exe" or not exe.is_file():
            raise FormError("Photoshop không hợp lệ.", {
                "photoshop_path" if choice == "other" else "photoshop":
                    "Chọn đường dẫn đầy đủ tới Photoshop.exe đang có trên máy."})
        path = str(exe).replace("\\", "/")
        version = hosts.version_of(path)
        photoshop = {"path": path, "version": version, "consent_id": None}
        old = hosts.consent_for(path, version)
        if a.get("photoshop_script_consent"):
            entries.append({"slot": ("photoshop",), "kind": "photoshop_script_consent",
                            "subject": {"type": "photoshop", "id": hosts.norm_path(path), "version": version},
                            "approved": [], "binds": {"path": path, "version": version}, "shown": [],
                            "answer": {"question": CONSENT_TEXT, "value": "approve", "label": "Đồng ý", "note": ""}})
        elif old:
            photoshop["consent_id"] = old["approval_id"]
            photoshop["consent_kit_id"] = old["kit_id"]
        else:
            raise FormError("Thiếu đồng ý.", {"photoshop_script_consent": "Cần tick ô này để tiếp tục."})
        psd = {"background": a.get("psd_background")}

    brief = {"schema": SCHEMA, "form": "export", "submission_id": ctx.submission_id, "submitted": now_iso(),
             "channel": "form", "formats": formats, "source": source, "sources": sources,
             "layouts": [s["layout"] for s in sources],
             "requested_states": list(a.get("requested_states") or []),
             "photoshop": photoshop, "psd": psd, "extra_request": a.get("extra_request") or "",
             "answers": a}
    return brief, entries


def bind(brief: dict, entry: dict, record: dict, kit_id: str) -> None:
    """Put the id of a written ledger line where its entry points."""
    slot = entry["slot"]
    if slot[0] == "sources":
        brief["sources"][slot[1]]["approval_id"] = record["id"]
    elif slot[0] == "photoshop":
        brief["photoshop"]["consent_id"] = record["id"]
        brief["photoshop"]["consent_kit_id"] = kit_id
        hosts.record_consent(brief["photoshop"]["path"], brief["photoshop"]["version"], record["id"],
                             kit_id, record["at"])
