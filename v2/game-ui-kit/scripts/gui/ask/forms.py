"""Forms described by <skill>/forms/<name>.json: loading, visibility, the
server-side check of answers, uploads. The browser page (forms/form.html)
applies the same rules, but the server never trusts it: `validate` runs on
every submit.

Question types: single, multi, text, checkbox, files.
  show_if   one condition or a list (all must hold): {"question", "in": [...]}
            or {"question", "not_in": [...]}. A condition on a hidden or
            unanswered question is false.
  required  the question must be answered while it is visible (checkbox: ticked).
  options_from  "host:photoshop" | "ledger:demo" (screens with an approved demo).
  remember  the answer this form last saved in its brief (any earlier run) is
            pre-selected as `default`, only while it is still one of the options;
            the user still sees it and sends it.
  more      shown inside the folded "Tùy chọn thêm" box at the end of the page.
Answers posted by the page: {question id: value}; single -> str, multi -> [str],
text -> str, checkbox -> bool, files -> [{"key", "fields": {...}}].
"""

from __future__ import annotations

import secrets
import shutil
from pathlib import Path
from typing import Any

from . import approvals, archives, hosts
from ._util import IMAGE_TYPES, read_json, slug

SKILL = Path(__file__).resolve().parents[3]
FORMS = SKILL / "forms"
TYPES = ("single", "multi", "text", "checkbox", "files")
MAX_UPLOAD = 300 * 1024 * 1024
MAX_TEXT = 5000


# B3 (review 4) / Đ7: choices the skill cannot deliver yet are not offered (a posted value is refused like
# any value outside the option list). THE ONE PLACE to turn them back on when their slice is done:
# remove the value here. A question left without options is not asked at all.
NOT_YET = {
    "export": {
        "format": ["components_psd", "zip"],                   # component PSD and the zip package (screen_psd: P5, 06/12)
        "requested_states": ["pressed", "disabled"],           # state sprites are not generated yet
    },
}


class FormError(ValueError):
    """A submit the server refuses. `fields` maps question id -> message (Vietnamese)."""

    def __init__(self, message: str, fields: dict | None = None):
        super().__init__(message)
        self.fields = fields or {}


# ------------------------------------------------------------------ loading

def _options_from(source: str, kit: Path) -> list[dict]:
    if source == "host:photoshop":
        return [{"value": i["path"], "label": i["label"], "hint": i["path"]} for i in hosts.photoshop_installs()]
    if source == "ledger:demo":
        eff = approvals.effective(kit)
        out = []
        for rec in eff["records"].values():
            if rec["kind"] == "demo" and rec["answer"]["value"] == "approve" and rec["approved"]:
                sub = rec["subject"]
                name = str(sub.get("layout") or sub["id"])
                out.append({"value": name, "label": name, "hint": f"đã duyệt lúc {rec['at'][:16].replace('T', ' ')} UTC"})
        return sorted(out, key=lambda o: o["value"])
    if source.startswith("policy:delegation_"):
        from ..policy import policy as P

        rules = P.load().delegation
        if source == "policy:delegation_scopes":            # Q4: only scopes this version has a question for
            labels = rules.get("labels") or {}
            return [{"value": s, "label": labels.get(s, s)} for s in rules.get("offered") or []
                    if s in rules["scopes"] and s not in rules["forbidden_kinds"]]
        if source == "policy:delegation_hours":
            return [{"value": str(h), "label": f"{h} giờ"} for h in rules.get("hours_options") or []]
        if source == "policy:delegation_image_extra":
            return [{"value": str(n), "label": f"{n} ảnh"} for n in rules.get("image_gen_extra_options") or []]
    raise ValueError(f"unknown options_from {source!r}")


def _last_answers(name: str, kit: Path) -> dict:
    """Answers of the brief this form last wrote in the kit, whatever run it belonged to ({} when none)."""
    brief = read_json(Path(kit) / "briefs" / f"{slug(name)}.json")
    answers = brief.get("answers") if isinstance(brief, dict) else None
    return answers if isinstance(answers, dict) else {}


def load_form(name: str, kit: Path, origin: dict | None = None) -> dict:
    """The form with its option lists resolved for this kit and machine.
    `origin` is the run's origin: {"command": "mockup", "screens": [...]} (export
    begun with --from-mockup) fixes the source to the demos approved in the
    ledger, limited to those screens."""
    path = FORMS / f"{slug(name)}.json"
    form = read_json(path)
    if not isinstance(form, dict) or not isinstance(form.get("questions"), list):
        raise ValueError(f"no form {name!r} in {FORMS}")
    fixed: dict[str, Any] = {}
    by_id = {}
    hidden = NOT_YET.get(slug(name), {})
    for q in list(form["questions"]):
        if q.get("type") not in TYPES or not isinstance(q.get("id"), str):
            raise ValueError(f"form {name}: bad question {q.get('id')!r}")
        if q.get("options_from"):
            q["options"] = _options_from(q["options_from"], kit) + list(q.get("extra_options") or [])
        if hidden.get(q["id"]) and isinstance(q.get("options"), list):
            q["options"] = [o for o in q["options"] if o.get("value") not in hidden[q["id"]]]
            if not q["options"]:
                form["questions"].remove(q)
                continue
        by_id[q["id"]] = q
    last = _last_answers(name, kit)
    for q in form["questions"]:
        v = last.get(q["id"]) if q.get("remember") else None
        if isinstance(v, str) and v in {o.get("value") for o in q.get("options") or []}:
            q["default"] = v
    for q in form["questions"]:
        conds = q.get("show_if")
        conds = [conds] if isinstance(conds, dict) else list(conds or [])
        for c in conds:
            if c.get("not_in_from") == "host:photoshop_consented":
                c["not_in"] = [o["value"] for o in by_id[c["question"]].get("options") or []
                               if hosts.consent_for(o["value"], hosts.version_of(o["value"]))]
        q["show_if"] = conds
    # A choice whose only purpose is to reach an empty list is not asked.
    keep = []
    for q in form["questions"]:
        rule = q.get("skip_if_empty")
        if rule and not by_id[rule["question"]].get("options"):
            fixed[q["id"]] = rule["answer"]
            continue
        keep.append(q)
    if isinstance(origin, dict) and origin.get("command") == "mockup" and "layouts" in by_id and "source" in by_id:
        wanted = set(origin.get("screens") or [])
        if wanted:
            eff = approvals.effective(kit)
            names = {str(r["subject"].get("layout") or r["subject"]["id"]) for r in eff["records"].values()
                     if r["kind"] == "demo" and wanted & {str(r["subject"].get("screen")), str(r["subject"]["id"]),
                                                          str(r["subject"].get("layout"))}}
            by_id["layouts"]["options"] = [o for o in by_id["layouts"].get("options") or [] if o["value"] in names]
        fixed["source"] = "existing"
        keep = [q for q in keep if q["id"] not in ("source", "screens")]
    form["questions"] = keep
    form["fixed"] = fixed
    return form


# --------------------------------------------------------------- validation

def _as_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    return [] if value in (None, "", False) else [value]


def visible(q: dict, answers: dict, shown: dict[str, bool]) -> bool:
    for c in q.get("show_if") or []:
        ref = c.get("question")
        if not shown.get(ref, ref in answers and ref not in shown):
            return False
        got = [v for v in _as_list(answers.get(ref)) if isinstance(v, str)]
        if "in" in c and not set(got) & set(c["in"]):
            return False
        if "not_in" in c and (not got or set(got) & set(c["not_in"])):
            return False
    return True


def validate(form: dict, raw: Any) -> dict:
    """Checked answers of the visible questions (plus form["fixed"]). Raises FormError."""
    if not isinstance(raw, dict):
        raise FormError("Dữ liệu gửi lên không hợp lệ.")
    answers: dict[str, Any] = dict(form.get("fixed") or {})
    shown: dict[str, bool] = {}
    errors: dict[str, str] = {}
    for q in form["questions"]:
        qid, kind = q["id"], q["type"]
        shown[qid] = visible(q, answers, shown)
        if not shown[qid]:
            continue
        v = raw.get(qid)
        values = {o["value"] for o in q.get("options") or []}
        if kind == "single":
            if v in (None, ""):
                v = None
            elif not isinstance(v, str) or v not in values:
                errors[qid] = "Lựa chọn không có trong danh sách."
                continue
        elif kind == "multi":
            v = _as_list(v)
            if not all(isinstance(x, str) and x in values for x in v):
                errors[qid] = "Lựa chọn không có trong danh sách."
                continue
            v = list(dict.fromkeys(v))
        elif kind == "text":
            v = "" if v is None else v
            if not isinstance(v, str) or len(v) > MAX_TEXT:
                errors[qid] = f"Nội dung phải là chữ, tối đa {MAX_TEXT} ký tự."
                continue
            v = v.strip()
        elif kind == "checkbox":
            if v not in (None, True, False):
                errors[qid] = "Giá trị không hợp lệ."
                continue
            v = bool(v)
        elif kind == "files":
            v = _as_list(v)
            ok = all(isinstance(f, dict) and isinstance(f.get("key"), str)
                     and isinstance(f.get("fields", {}), dict) for f in v)
            if not ok:
                errors[qid] = "Danh sách tệp không hợp lệ."
                continue
            defs = {d["id"]: d for d in q.get("file_fields") or []}
            clean = []
            for f in v:
                fields = {}
                for fid, d in defs.items():
                    x = (f.get("fields") or {}).get(fid)
                    if d.get("type") == "checkbox":
                        fields[fid] = x is True
                    else:
                        fields[fid] = x.strip()[:MAX_TEXT] if isinstance(x, str) else ""
                clean.append({"key": f["key"], "fields": fields})
            v = clean
        if q.get("required") and (v in (None, "", [], False)):
            errors[qid] = "Cần tick ô này để tiếp tục." if kind == "checkbox" else "Mục này bắt buộc."
            continue
        answers[qid] = v
    if errors:
        raise FormError("Còn mục bắt buộc chưa điền hoặc chưa hợp lệ.", errors)
    return answers


# ------------------------------------------------------------------ uploads

class Uploads:
    """Files of ONE submission: <kit>/inputs/<form>/<submission_id>/ (Q8).
    Images waiting in inputs/<form>/_draft/ (put there from chat) are offered
    as already attached; they are copied into the submission folder on submit."""

    def __init__(self, kit: Path, form_id: str, submission_id: str):
        self.kit, self.form_id, self.submission_id = Path(kit), slug(form_id), submission_id
        self.folder = self.kit / "inputs" / self.form_id / submission_id
        self.files: dict[str, dict] = {}     # key -> {"path", "name", "question", "size"}
        draft = self.kit / "inputs" / self.form_id / "_draft"
        self.draft_keys: list[str] = []
        if draft.is_dir():
            for f in sorted(draft.iterdir()):
                if f.is_file() and f.suffix.lower() in IMAGE_TYPES:
                    try:
                        self.draft_keys.append(self._register(f, f.name, None))
                    except FormError:
                        continue

    def _register(self, file: Path, name: str, question: str | None) -> str:
        from PIL import Image

        try:
            with Image.open(file) as im:
                size = [im.width, im.height]
                im.verify()
        except Exception as exc:
            raise FormError(f"Không đọc được ảnh {name}.") from exc
        key = secrets.token_hex(8)
        self.files[key] = {"path": file.relative_to(self.kit).as_posix(), "name": name,
                           "question": question, "size": size}
        return key

    def register_earlier(self, rel: str, fields: dict) -> str:
        """An image of the form sent earlier in this run: offered as already attached, with its fields."""
        f = (self.kit / rel).resolve()
        if self.kit.resolve() not in f.parents or not f.is_file() or f.suffix.lower() not in IMAGE_TYPES:
            raise FormError("Tệp không còn.")
        import re

        key = self._register(self.kit / rel, re.sub(r"^[0-9a-f]{10}_", "", f.name), None)
        self.files[key]["path"] = rel
        self.files[key]["fields"] = dict(fields or {})
        return key

    def public(self, key: str) -> dict:
        f = self.files[key]
        return {"key": key, "name": f["name"], "size": f["size"], **({"fields": f["fields"]} if f.get("fields") else {})}

    def add(self, question: dict, name: str, data: bytes) -> list[dict]:
        """Store one uploaded file (an image, or a ZIP/RAR of images). Returns the images added."""
        if len(data) > MAX_UPLOAD:
            raise FormError("File quá lớn (tối đa 300 MB).")
        try:
            rel = archives.safe_name(name or "file")
        except ValueError as exc:
            raise FormError("Tên tệp không hợp lệ.") from exc
        ext = rel.suffix.lower()
        accept = set(question.get("accept") or IMAGE_TYPES)
        stem = slug(rel.stem)[:80] or "file"
        from ._util import sha256_bytes

        digest = sha256_bytes(data)[:10]
        self.folder.mkdir(parents=True, exist_ok=True)
        if ext in (".zip", ".rar"):
            out = self.folder / f"{digest}_{stem}"
            try:
                members = archives.unpack(out, self.kit, data, kind=ext[1:])
            except Exception as exc:
                shutil.rmtree(out, ignore_errors=True)
                if isinstance(exc, ValueError):
                    raise FormError(str(exc)) from exc
                raise FormError("Không đọc được gói nén.") from exc
            keys = []
            for m in members:
                f = self.kit / m["path"]
                if f.suffix.lower() in accept:
                    keys.append(self._register(f, m["name"], question["id"]))
                else:
                    f.unlink(missing_ok=True)
            if not keys:
                raise FormError("Gói nén không có ảnh PNG, JPG hoặc WebP.")
            return [self.public(k) for k in keys]
        if ext not in accept:
            raise FormError(f"Chỉ nhận {', '.join(sorted(accept))}, ZIP hoặc RAR chứa các ảnh đó.")
        target = self.folder / f"{digest}_{stem}{ext}"
        if not target.is_file():
            target.write_bytes(data)
        try:
            key = self._register(target, str(rel), question["id"])
        except FormError:
            target.unlink(missing_ok=True)
            raise
        return [self.public(key)]

    def settle(self, key: str) -> dict:
        """The file of `key`, moved out of _draft into the submission folder if needed."""
        f = self.files[key]
        src = self.kit / f["path"]
        if self.folder.resolve() not in src.resolve().parents:      # a chat image (_draft) or one sent earlier
            self.folder.mkdir(parents=True, exist_ok=True)
            dst = self.folder / src.name
            shutil.copyfile(src, dst)
            f = dict(f, path=dst.relative_to(self.kit).as_posix())
        return f

    def cleanup(self, keep: set[str]) -> int:
        """Delete this submission's files that the answer does not use (Q8: only
        the folder of this submission is touched). Returns how many were removed."""
        removed = 0
        if not self.folder.is_dir():
            return 0
        for f in sorted(self.folder.rglob("*"), reverse=True):
            if f.is_file() and f.relative_to(self.kit).as_posix() not in keep:
                f.unlink(missing_ok=True)
                removed += 1
            elif f.is_dir() and not any(f.iterdir()):
                f.rmdir()
        if not any(self.folder.iterdir()):
            self.folder.rmdir()
        return removed

    def clear_draft(self) -> None:
        """After a submit: the chat images this page offered are sent or were
        removed by the user, so they are not offered again next time."""
        for key in self.draft_keys:
            (self.kit / self.files[key]["path"]).unlink(missing_ok=True)


def paths_in(value: Any) -> set[str]:
    """Every "path" string inside a brief."""
    out: set[str] = set()
    if isinstance(value, dict):
        if isinstance(value.get("path"), str):
            out.add(value["path"])
        for v in value.values():
            out |= paths_in(v)
    elif isinstance(value, list):
        for v in value:
            out |= paths_in(v)
    return out
