"""Review page: one page per review stage, images plus Duyệt / Yêu cầu sửa for
each item (Đ1). The answers become approval ledger lines, one per item.

The page is described by a spec (schema gui.review_page/2). In the finished
skill the spec is built by `review open --stage <stage>` from the kit state,
never written by the model; this module only checks and serves it.

    {"schema": "gui.review_page/2", "kind": "nineslice", "title": "Duyệt 9-slice",
     "intro": "...", "blocks": {"command": "export", "stage": "nineslice_review"},
     "run_id": "exp_...",
     "items": [{"subject": {"type": "element", "id": "panels/panel_main"},
                "title": "panel_main", "question": "Dùng 9-slice cho panel_main?",
                "verdict": "Máy đo: SSIM 0.91, ΔE 6.2 (cần bạn xem)",   # shown as text
                "text": "optional preformatted text: only what the user must read to decide",
                "details": "optional preformatted text the machine checked and found fine (a plan table...)",
                "details_title": "Máy đã kiểm (đạt)",   # shown folded; the user opens it only if they want to
                "images": [{"role": "demo", "path": "demos/shop/ab12.png", "label": "Demo"},
                           {"role": "build", "path": "mockups/render/shop__v1.png", "label": "Bản dựng"}],
                "binds": {"canvas_sha256": "..."},
                "inputs": [{"id": "retry_reserve", "type": "int", "label": "...",      # optional numbers the
                            "default": 1, "min": 0, "max": 2}],                     # user sets; on approve they
                "reject_label": "Không dùng 9-slice",                             # become binds of the line
                "kind": "nineslice",            # optional: the ledger kind of THIS item (default: the page's)
                "group": "check"}],             # optional: shown as a small card in that group, which has
     "groups": {"check": {"title": "...", "text": "...", "all_label": "Duyệt cả nhóm",   # one button for all;
                          "fold": True}}}                    # fold: its cards open on demand

An image with role "demo" or "reference" is shown for comparison (left side);
every other image is what the user approves (recorded in `approved`). All
images of an item must have been served to the browser before its answer is
accepted.
"""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import Any

from . import approvals
from ._util import IMAGE_TYPES, inside, sha256_file
from .forms import FormError

SCHEMA = "gui.review_page/2"
KINDS = ("demo", "wireframe", "production_plan", "nineslice", "sprite_review", "psd_review", "policy_override")
COMPARE_ROLES = ("demo", "reference")
FILE_TYPES = {".psd": "image/vnd.adobe.photoshop"}   # files the user opens in their own app (the PSD itself)


class ReviewPage:
    mode = "review"

    def __init__(self, kit: Path, spec: Any):
        self.kit = Path(kit)
        if not isinstance(spec, dict) or spec.get("schema") != SCHEMA:
            raise ValueError(f"review spec must have schema {SCHEMA}")
        if spec.get("kind") not in KINDS:
            raise ValueError(f"review kind must be one of {KINDS}")
        items = spec.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError("review spec has no items")
        self.kind, self.spec = spec["kind"], spec
        self.title = str(spec.get("title") or "Duyệt")
        self.blocks = spec.get("blocks") if isinstance(spec.get("blocks"), dict) else {}
        self.images: dict[str, str] = {}          # image key -> kit-relative path
        self.files: dict[str, str] = {}           # file key -> kit-relative path (opened, not drawn)
        # images the user pastes or uploads next to a note: inputs/review_<kind>/<id>/, one folder per page
        from .forms import Uploads
        self.uploads = Uploads(self.kit, f"review_{self.kind}", "r_" + secrets.token_hex(6))
        self.items: list[dict] = []
        seen = set()
        for n, it in enumerate(items):
            sub = it.get("subject") if isinstance(it, dict) else None
            if not (isinstance(sub, dict) and isinstance(sub.get("type"), str) and sub["type"]
                    and isinstance(sub.get("id"), str) and sub["id"]):
                raise ValueError(f"item {n}: subject needs type and id")
            if (sub["type"], sub["id"]) in seen:
                raise ValueError(f"item {n}: subject {sub['id']} appears twice")
            seen.add((sub["type"], sub["id"]))
            subject = dict(sub)
            if spec.get("run_id") and "run_id" not in subject:
                subject["run_id"] = spec["run_id"]
            images = []
            for m, img in enumerate(it.get("images") or []):
                rel = img.get("path") if isinstance(img, dict) else None
                f = inside(self.kit, rel)
                if f is None or not f.is_file() or f.suffix.lower() not in IMAGE_TYPES:
                    raise ValueError(f"item {n}: image {rel!r} is not an image inside the kit")
                key = f"i{n}_{m}"
                self.images[key] = f.relative_to(self.kit.resolve()).as_posix()
                images.append({"key": key, "role": str(img.get("role") or "build"), "wide": bool(img.get("wide")),
                               "label": str(img.get("label") or ""), "path": self.images[key]})
            files = []
            for m, fil in enumerate(it.get("files") or []):
                rel = fil.get("path") if isinstance(fil, dict) else None
                f = inside(self.kit, rel)
                if f is None or not f.is_file() or f.suffix.lower() not in FILE_TYPES:
                    raise ValueError(f"item {n}: file {rel!r} is not a PSD inside the kit")
                key = f"f{n}_{m}"
                self.files[key] = f.relative_to(self.kit.resolve()).as_posix()
                files.append({"key": key, "label": str(fil.get("label") or f.name), "name": f.name, "abs": str(f)})
            inputs = []
            for f in it.get("inputs") or []:
                if not (isinstance(f, dict) and isinstance(f.get("id"), str) and f.get("type") == "int"
                        and all(isinstance(f.get(k), int) and not isinstance(f.get(k), bool) for k in ("default", "min", "max"))
                        and f["min"] <= f["default"] <= f["max"]):
                    raise ValueError(f"item {n}: input needs id, type int, default/min/max")
                if f["id"] in (it.get("binds") or {}):
                    raise ValueError(f"item {n}: input {f['id']} would overwrite a bind")
                inputs.append({k: f[k] for k in ("id", "type", "default", "min", "max")} | {"label": str(f.get("label") or f["id"])})
            kind = it.get("kind") or spec["kind"]
            if kind not in KINDS:
                raise ValueError(f"item {n}: kind must be one of {KINDS}")
            group = it.get("group")
            if group is not None and not (isinstance(group, str) and group in (spec.get("groups") or {})):
                raise ValueError(f"item {n}: group {group!r} is not declared in the spec's groups")
            self.items.append({"id": f"item_{n}", "subject": subject, "title": str(it.get("title") or sub["id"]),
                               "kind": kind, "group": group,
                               "inputs": inputs,
                               "question": str(it.get("question") if it.get("question") is not None else f"Duyệt {sub['id']}?"),
                               "verdict": str(it.get("verdict") or ""), "text": str(it.get("text") or ""),
                               "details": str(it.get("details") or ""),
                               "details_title": str(it.get("details_title") or "Máy đã kiểm (đạt)"),
                               "images": images, "files": files, "binds": it.get("binds") if isinstance(it.get("binds"), dict) else {},
                               "approve_label": str(it.get("approve_label") or "Duyệt"),
                               "reject_label": str(it.get("reject_label") or "Yêu cầu sửa")})

    def add_upload(self, item_id: str, name: str, data: bytes) -> list[dict]:
        """An image (or ZIP/RAR of images) the user attaches to the note of one item. It becomes
        servable as an image of the page so the note can show it."""
        if item_id not in {it["id"] for it in self.items}:
            raise FormError("Mục này không nhận ảnh.")
        added = self.uploads.add({"id": item_id, "accept": list(IMAGE_TYPES)}, name, data)
        for f in added:
            self.images[f["key"]] = self.uploads.files[f["key"]]["path"]
        return added

    def note_images(self, it: dict, keys: Any) -> list[dict]:
        """The attached images of one item's decision: [{"path", "sha256", "name"}], moved into the page folder."""
        out = []
        for key in keys if isinstance(keys, list) else []:
            f = self.uploads.files.get(key) if isinstance(key, str) else None
            if f is None or f.get("question") != it["id"]:
                raise FormError("Ảnh ghi chú không còn. Tải lại trang.", {it["id"]: "Ảnh ghi chú không còn, thêm lại."})
            f = self.uploads.settle(key)
            out.append({"path": f["path"], "sha256": sha256_file(self.kit / f["path"]), "name": f["name"]})
        return out

    def public_spec(self) -> dict:
        groups = {str(k): {f: str(v.get(f) or "") for f in ("title", "text", "all_label")} | {"fold": bool(v.get("fold"))}
                  for k, v in (self.spec.get("groups") or {}).items() if isinstance(v, dict)}
        return {"mode": "review", "kind": self.kind, "title": self.title, "intro": str(self.spec.get("intro") or ""),
                "groups": groups,
                "items": [{k: it[k] for k in ("id", "title", "question", "verdict", "text", "details", "details_title",
                                              "approve_label", "reject_label", "inputs", "group")}
                          | {"images": [{"key": i["key"], "role": i["role"], "label": i["label"], "wide": i["wide"]}
                                        for i in it["images"]],
                             "files": it["files"]}
                          for it in self.items]}

    def entries(self, decisions: Any, shown: dict[str, dict]) -> list[dict]:
        """Ledger entries for the posted decisions {item id: {"value", "note"}}.
        Every item needs a decision; a reject needs a note."""
        if not isinstance(decisions, dict):
            raise FormError("Dữ liệu gửi lên không hợp lệ.")
        errors, out = {}, []
        for it in self.items:
            d = decisions.get(it["id"])
            value = d.get("value") if isinstance(d, dict) else None
            note = d.get("note") if isinstance(d, dict) and isinstance(d.get("note"), str) else ""
            note = note.strip()[:5000]
            if value not in approvals.VALUES:
                errors[it["id"]] = "Chưa chọn Duyệt hay Yêu cầu sửa."
                continue
            pics = self.note_images(it, d.get("images"))
            if value == "reject" and not note and not pics:
                errors[it["id"]] = "Ghi rõ cần sửa gì (hoặc dán ảnh mô tả)."
                continue
            if pics:
                # the note is what reaches the model on every path (fix actions, user_notes), so it names the images
                note = ((note or "(xem ảnh kèm)") + "\nẢnh kèm ghi chú (mở để xem): "
                        + "; ".join((self.kit / p["path"]).resolve().as_posix() for p in pics))
            binds = dict(it["binds"])
            if value == "approve" and it["inputs"]:
                # numbers the user sets on the page (the retry reserve of the plan, B4) become binds of the line;
                # an input the page did not post keeps the default the page showed
                posted = d.get("inputs") if isinstance(d.get("inputs"), dict) else {}
                bad = None
                for f in it["inputs"]:
                    v = posted.get(f["id"], f["default"])
                    if v is None:
                        v = f["default"]
                    if isinstance(v, float) and v.is_integer():
                        v = int(v)
                    if not (isinstance(v, int) and not isinstance(v, bool) and f["min"] <= v <= f["max"]):
                        bad = f"{f['label']}: nhập số nguyên từ {f['min']} đến {f['max']}."
                        break
                    binds[f["id"]] = v
                if bad:
                    errors[it["id"]] = bad
                    continue
            seen, approved = [], []
            for img in it["images"]:
                sha = sha256_file(self.kit / img["path"])
                rec = shown.get(sha)
                if rec is None:
                    errors[it["id"]] = "Ảnh của mục này chưa được hiển thị (hoặc đã đổi). Tải lại trang."
                    break
                seen.append(rec)
                if img["role"] not in COMPARE_ROLES:
                    approved.append({"path": img["path"], "sha256": sha})
            else:
                out.append({"kind": it["kind"], "subject": it["subject"], "approved": approved,
                            "binds": binds, "shown": seen,
                            "answer": {"question": it["question"], "value": value,
                                       "label": it["approve_label"] if value == "approve" else it["reject_label"],
                                       "note": note} | ({"images": pics} if pics else {})})
        if errors:
            raise FormError("Còn mục chưa quyết định.", errors)
        return out
