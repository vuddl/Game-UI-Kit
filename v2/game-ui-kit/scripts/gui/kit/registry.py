"""project source <-> kit (design 3.1). One resolve order, no `.active` file:
--kit <path>  ->  registry.json by the source project of the working folder
->  ask the user (exit 3).

The registry lives OUTSIDE the kit and remembers every kit `kit init` made as
a v2 kit (`"v2": true`, its kit_id). A registered kit whose kit.json is gone
or names another kit, or whose approval ledger disappeared, is DOWNGRADED:
without kit.json the gates would read it as an old kit and accept approvals
from plain files. `downgraded()` is asked by the runner before every gate and
by `resolve`; the answer is fail-closed (KIT_DOWNGRADED).
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from . import boundary, io, paths, schema
from .errors import EXIT_GATE, EXIT_USER, GuiError

REGISTRY = "registry.json"


def _key(project: Path) -> str:
    return os.path.normcase(str(boundary.norm(project))).replace("\\", "/")


def load(home: Path | None = None) -> dict:
    home = home or paths.home()
    data = io.read_json_opt(home / REGISTRY)
    if data is None:
        return {"schema": "gui.registry/2", "projects": {}}
    return schema.check(data, "gui.registry/2", REGISTRY)


def _save(data: dict, home: Path) -> None:
    projects = [Path(p["path"]) for p in data["projects"].values() if p.get("path")]
    io.write_json(boundary.check_home_write(home / REGISTRY, home, projects), data)


STANDALONE = "standalone"          # registry entry of the kits made without a source project (mockup images only)


def init_kit(project: Path | str | None, name: str | None = None, kit_root: Path | str | None = None,
             canvas: list[int] | None = None, home: Path | None = None) -> tuple[paths.Kit, bool]:
    """Create (or reopen) the kit of a source project and register it. -> (kit, created).
    `project` None (docs note 7): a kit for someone who only has mockup images. It is found by
    --kit only (no working folder maps to it); nothing else changes."""
    home = boundary.norm(home or paths.home())
    project = boundary.norm(project) if project else None
    if project is not None and not project.is_dir():
        raise GuiError("PROJECT_NOT_FOUND", f"Không tìm thấy thư mục project nguồn: {project}", project=str(project))
    name = paths.slug(name or (project.name if project else "mockup"))
    root = boundary.norm(kit_root) if kit_root else (
        home / "workspaces" / (paths.slug(project.name) if project else "_mockup") / name)
    boundary.check_layout(root, project)
    if project is not None and boundary.inside(home, project):
        raise GuiError("KIT_INSIDE_PROJECT", "Thư mục game-ui-kit (GUI_KIT_HOME) phải nằm ngoài project game nguồn.",
                       home=str(home), project=str(project))
    meta_path = root / paths.KIT_FILE
    created = not meta_path.is_file()
    if created:
        if root.exists() and any(root.iterdir()):
            raise GuiError("KIT_DIR_NOT_EMPTY", f"Thư mục kit đã có file nhưng không có kit.json: {root}", kit=str(root))
        meta = {"schema": "gui.kit/2", "kit_id": "k_" + secrets.token_hex(4), "name": name,
                "project": ({"path": str(project).replace("\\", "/"), "name": project.name} if project
                            else {"path": None, "name": None}),
                "canvas": canvas, "created": io.now()}
        io.write_json(boundary.check_write(meta_path, root, project), meta)
    kit = paths.Kit(root)
    if (kit.project is None) != (project is None) or (project is not None and _key(kit.project) != _key(project)):
        raise GuiError("KIT_OTHER_PROJECT", "Kit này thuộc project nguồn khác.", kit=str(root),
                       project=str(kit.project))
    data = load(home)
    if project is None:
        entry = data["projects"].setdefault(STANDALONE, {"path": None, "kits": {}})
    else:
        entry = data["projects"].setdefault(_key(project), {"path": str(project).replace("\\", "/"), "kits": {}})
    entry["kits"][name] = {"path": str(root).replace("\\", "/"), "kit_id": kit.kit_id, "v2": True,
                           "schema": kit.meta["schema"], "registered": io.now()}
    entry["default"] = entry.get("default") or name
    _save(data, home)
    return kit, created


def find_for_cwd(cwd: Path | str | None = None, home: Path | None = None) -> dict | None:
    """Registry entry of the registered project that contains `cwd` (nearest one)."""
    data = load(home)
    here = boundary.norm(cwd or Path.cwd())
    best = None
    for entry in data["projects"].values():
        p = entry.get("path")
        if p and boundary.inside(here, p):
            if best is None or len(str(boundary.norm(p))) > len(str(boundary.norm(best["path"]))):
                best = entry
    return best


def registered(path: Path | str, home: Path | None = None) -> dict | None:
    """Registry record {"path", "kit_id", "v2", "root"} of the v2 kit that IS or CONTAINS `path`, or None."""
    data = load(home)
    for entry in data["projects"].values():
        for rec in (entry.get("kits") or {}).values():
            if isinstance(rec, dict) and rec.get("v2") and rec.get("path") and boundary.inside(path, rec["path"]):
                return dict(rec, root=boundary.norm(rec["path"]))
    return None


def downgraded(path: Path | str, home: Path | None = None) -> dict | None:
    """Why the registered v2 kit holding `path` no longer looks like one, or None when it is intact
    (or `path` is not in a registered kit: fixtures, old corpus kits)."""
    rec = registered(path, home)
    if rec is None:
        return None
    root, kit_id = rec["root"], rec.get("kit_id")
    meta = None
    try:
        meta = io.read_json_opt(root / paths.KIT_FILE)
    except GuiError:
        pass
    if not isinstance(meta, dict):
        return {"kit": str(root), "kit_id": kit_id, "reason": "kit_json_missing"}
    if meta.get("schema") != "gui.kit/2" or meta.get("kit_id") != kit_id:
        return {"kit": str(root), "kit_id": kit_id, "reason": "kit_json_changed", "found": meta.get("kit_id")}
    from ..runner import sign                      # the head beside the key says a ledger existed
    try:
        head_file = sign.head_path(kit_id, "approvals")
    except Exception:
        return {"kit": str(root), "kit_id": kit_id, "reason": "kit_id_invalid"}
    if head_file.is_file() and not (root / "approvals" / "ledger.jsonl").is_file():
        return {"kit": str(root), "kit_id": kit_id, "reason": "approvals_missing"}
    return None


def check_not_downgraded(path: Path | str, home: Path | None = None) -> None:
    why = downgraded(path, home)
    if why:
        raise GuiError("KIT_DOWNGRADED",
                       "Kit này đã đăng ký là kit v2 nhưng thiếu kit.json hoặc sổ duyệt (approvals). "
                       "Không dùng tiếp được; báo người dùng, không tự tạo lại file.", EXIT_GATE,
                       codes=["KIT_DOWNGRADED"], **why)


def resolve(kit_arg: str | None = None, cwd: Path | str | None = None, home: Path | None = None,
            role: str = "main", task_id: str | None = None) -> paths.Kit:
    if kit_arg:
        check_not_downgraded(kit_arg, home)
        return paths.Kit(kit_arg, role, task_id)
    entry = find_for_cwd(cwd, home)
    if entry and entry.get("kits"):
        name = entry.get("default") if entry.get("default") in entry["kits"] else sorted(entry["kits"])[0]
        check_not_downgraded(entry["kits"][name]["path"], home)
        return paths.Kit(entry["kits"][name]["path"], role, task_id)
    raise GuiError("KIT_UNRESOLVED",
                   "Chưa biết kit nào: thư mục làm việc không thuộc project đã đăng ký. "
                   "Hỏi người dùng project game nguồn rồi chạy `kit init --project <PROJECT_DIR>` (người chỉ có ảnh "
                   "mockup: `kit init --name <NAME>`, không cần project), hoặc truyền --kit.",
                   EXIT_USER, cwd=str(boundary.norm(cwd or Path.cwd())))
