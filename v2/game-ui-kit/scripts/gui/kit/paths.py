"""Every kit path in ONE place, and the `Kit` object all writers go through."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from . import boundary, io, schema
from .errors import EXIT_ROLE, GuiError

KIT_FILE = "kit.json"
STATE = ".gui/state.json"
JOURNAL = ".gui/journal.jsonl"
QUESTION = ".gui/question.json"
HANDOFF = ".gui/handoff.json"
LOCK = ".gui/state.lock"
BACKUP_DIR = ".gui/backup"
BRIEF_SETUP = "briefs/setup.json"
BRIEF_EXPORT = "briefs/export.json"
TASKS = "tasks"
EXPORT_DRAFT_DIR = "inputs/export/_draft"       # chat images waiting for the export form
EXPORT_SOURCES = "export/sources.json"          # stage prepare: layout <-> screen, measured sizes
PLAN = "components/plan.json"
PLAN_DRAFT = "drafts/plan.json"                 # written by the model, imported by `export plan`
PLAN_REVIEW = "export/plan_review.json"         # stage plan_review: which approvals passed it
LEDGER = "approvals/ledger.jsonl"
REQUESTS_DIR = "export/requests"                # image requests for the model (design 6.3)
GEN_DIR = "components/gen"                      # images the model handed in with `export add-image`
MASTERS_DIR = "components/masters"
MASTERS = "components/masters.json"             # stage masters: which image every component is cut from
NINESLICE_DIR = "components/nineslice"          # 9-slice previews at the smallest / largest real placement
MANIFEST = "manifest.json"
ELEMENTS_DIR = "elements"
SPRITE_QA = "export/sprite_qa.json"             # stage sprites: gate results per component (script QA)
NINESLICE_REVIEW = "export/nineslice_review.json"
MOCKUPS_DIR = "mockups"
ASSEMBLE_REPORT = "export/assemble_report.json"
SPRITE_REPORT = "export/sprite_quality_report.json"   # read by the delivery gates
DELIVERY_DIR = "export/delivery"
DELIVERY_REPORT = "export/delivery_report.json"
REPORT_TEXT = "export/report.md"
SPRITE_FORMATS = ("sprites_png", "ui_kit")      # what this skill version can deliver (PSD, zip: later slices)


def home() -> Path:
    """Root of all kits: GUI_KIT_HOME or %USERPROFILE%/.game-ui-kit (not $CODEX_HOME, G15)."""
    env = os.environ.get("GUI_KIT_HOME")
    return Path(env) if env else Path.home() / ".game-ui-kit"


def ascii_slug(text) -> str:
    """THE slug of the skill: Vietnamese marks removed (đ -> d), lower case, a-z0-9 and _ ("" when nothing is left)."""
    import unicodedata

    text = unicodedata.normalize("NFD", str(text or "")).replace("đ", "d").replace("Đ", "D")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def slug(text: str) -> str:
    return ascii_slug(text) or "kit"


class Kit:
    """An opened kit. `write_*` refuse paths outside the allowed write root."""

    def __init__(self, root: Path | str, role: str = "main", task_id: str | None = None):
        self.root = boundary.norm(root)
        self.role = role
        self.task_id = task_id
        if role not in ("main", "task"):
            raise GuiError("ROLE_FORBIDDEN", f"Vai không hợp lệ: {role}", EXIT_ROLE)
        meta_path = self.root / KIT_FILE
        if not meta_path.is_file():
            raise GuiError("KIT_NOT_FOUND", f"Thư mục không phải kit (thiếu kit.json): {self.root}", kit=str(self.root))
        self.meta = schema.check(io.read_json(meta_path), "gui.kit/2", KIT_FILE)
        p = (self.meta.get("project") or {}).get("path")
        self.project = boundary.norm(p) if p else None
        boundary.check_layout(self.root, self.project)

    @property
    def kit_id(self) -> str:
        return self.meta["kit_id"]

    # ---- reading
    def path(self, rel: str) -> Path:
        """Absolute path of a kit-relative path; refuses to leave the kit."""
        target = boundary.norm(self.root / rel)
        if not boundary.inside(target, self.root):
            raise GuiError("PATH_OUTSIDE_KIT", "Đường dẫn phải nằm trong kit.", path=str(rel))
        return target

    def rel(self, path: Path | str) -> str:
        return boundary.norm(path).relative_to(self.root).as_posix()

    def read_json(self, rel: str, schema_name: str | None = None) -> Any:
        value = io.read_json(self.path(rel))
        return schema.check(value, schema_name, rel) if schema_name else value

    def read_json_opt(self, rel: str, schema_name: str | None = None) -> Any:
        return self.read_json(rel, schema_name) if self.path(rel).is_file() else None

    def sha(self, rel: str) -> str | None:
        return io.sha256_file(self.path(rel))

    # ---- writing (boundary first)
    def writable(self, rel_or_path: Path | str) -> Path:
        p = Path(rel_or_path)
        target = p if p.is_absolute() else self.root / p
        return boundary.check_write(target, self.root, self.project, self.role, self.task_id)

    def write_bytes(self, rel: Path | str, data: bytes) -> str:
        return io.write_bytes(self.writable(rel), data)

    def write_json(self, rel: Path | str, value: Any) -> str:
        return io.write_json(self.writable(rel), value)

    def append_line(self, rel: Path | str, value: Any) -> None:
        io.append_line(self.writable(rel), value)

    def copy_in(self, source: Path | str, rel: Path | str) -> str:
        return io.exact_copy(Path(source), self.writable(rel))

    def delete(self, rel: Path | str) -> None:
        target = self.writable(rel)
        if target.is_file():
            target.unlink()
