"""Developer tool: install the TRIAL of game-ui-kit v2 into the Codex skills folder, beside the old skill.

    cd v2 && .venv/Scripts/python.exe tools/install_codex.py [--dry-run] [--uninstall] [--codex-home <dir>]

Copies   v2/game-ui-kit        ->  <codex home>/skills/game-ui-kit-v2
         v2/commands/export2   ->  <codex home>/skills/export2      (and info2, reset2)

<codex home> is --codex-home, else %CODEX_HOME%, else ~/.codex. Only these four folders are ever
written or removed, and an existing one is replaced only when this tool made it (it carries the
marker file). The old skill and its commands (game-ui-kit, setup, wireframe, mockup, export, info,
reset) are never touched.

A folder is never rewritten in place. The new copy is built beside it (<skills>/.<name>.new.tmp) and
compared file by file (sha256) with its source and with integrity.json; only then the old folder is
renamed aside, the new one renamed into place, the result verified again, and the old one deleted.
If the old folder is in use (a review page / `gui.py` running from it), the install is refused with
code TARGET_IN_USE and the old install stays as it was; any later failure puts the old one back.
Prints one JSON document (also on unexpected errors); exit code 0 = ok, 1 = not.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
MAIN = "game-ui-kit-v2"
SOURCES = {MAIN: V2 / "game-ui-kit", "export2": V2 / "commands" / "export2",
           "info2": V2 / "commands" / "info2", "reset2": V2 / "commands" / "reset2"}
PROTECTED = ("game-ui-kit", "setup", "wireframe", "mockup", "export", "info", "reset")   # the old skill: never touched
MARKER = ".game-ui-kit-v2-trial.json"
_SKIP_DIRS = {"__pycache__", ".pytest_cache"}
_NEW, _OLD = ".new.tmp", ".old.tmp"     # <skills>/.<name>.new.tmp = the copy being built; .old.tmp = the one being replaced
_RETRY = (5, 0.2)                       # tries, seconds between them, for one rename
IN_USE_MESSAGE = ("Thư mục skill đang được một tiến trình dùng (trang duyệt đang mở?). "
                  "Đóng trang duyệt / dừng `gui.py` rồi cài lại. Bản cũ được giữ nguyên.")


class Refused(Exception):
    def __init__(self, code: str, message: str, **extra):
        super().__init__(message)
        self.payload = {"ok": False, "code": code, "message": message, **extra}


def codex_home(arg: str | None = None) -> Path:
    return Path(arg or os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser().resolve()


def files_of(root: Path) -> list[str]:
    return sorted(f.relative_to(root).as_posix() for f in root.rglob("*")
                  if f.is_file() and not (_SKIP_DIRS & set(f.relative_to(root).parts)) and f.suffix != ".pyc"
                  and f.name != MARKER)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frontmatter_name(skill_md: Path) -> str | None:
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    return None


def _integrity(skill: Path) -> dict:
    """integrity.json of a skill folder against the files in it (the skill's own checker)."""
    sys.path.insert(0, str(SOURCES[MAIN] / "scripts"))
    from gui.kit import integrity

    r = integrity.check(skill)
    return {k: r[k] for k in ("status", "changed", "missing", "extra", "files", "tree_sha256")}


def check_sources() -> None:
    assert not set(SOURCES) & set(PROTECTED)
    for name, src in SOURCES.items():
        md = src / "SKILL.md"
        if not md.is_file():
            raise Refused("SOURCE_MISSING", f"No SKILL.md in {src}", skill=name)
        if frontmatter_name(md) != name:
            raise Refused("SOURCE_NAME_MISMATCH", f"{md} must have `name: {name}` in its frontmatter",
                          skill=name, found=frontmatter_name(md))
    integ = _integrity(SOURCES[MAIN])
    if integ["status"] != "ok":
        raise Refused("SOURCE_INTEGRITY", "v2/game-ui-kit differs from its integrity.json; run tools/make_integrity.py "
                      "(after review) before installing.", integrity=integ)


def _ours(target: Path) -> bool:
    return (target / MARKER).is_file()


def plan(skills: Path, uninstall: bool = False) -> list[dict]:
    """What would be done, per folder. Raises Refused when a target exists that this tool did not make."""
    rows = []
    for name, src in SOURCES.items():
        target = skills / name
        exists = target.exists()
        if exists and not _ours(target):
            raise Refused("TARGET_NOT_OURS", f"{target} exists and was not installed by this tool; it is left as it is. "
                          "Move it away yourself if the trial should take this name.", skill=name, target=str(target))
        if uninstall:
            action = "remove" if exists else "absent"
        else:
            action = "replace" if exists else "create"
        row = {"skill": name, "action": action, "target": str(target).replace("\\", "/")}
        if not uninstall:
            row.update(source=str(src).replace("\\", "/"), files=len(files_of(src)))
        rows.append(row)
    return rows


def _copy(src: Path, target: Path) -> None:
    """Fill the NEW folder `target` (it must not exist) with the files of `src`, plus the marker."""
    target.mkdir(parents=True)
    (target / MARKER).write_text(json.dumps({"installed_by": "v2/tools/install_codex.py", "source": str(src)}),
                                 encoding="utf-8")
    for rel in files_of(src):
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, dest)


def _new_dir(skills: Path, name: str) -> Path:
    return skills / f".{name}{_NEW}"


def _old_dir(skills: Path, name: str) -> Path:
    return skills / f".{name}{_OLD}"


def _move(src: Path, dst: Path) -> None:
    """Rename a folder (same parent, so it is one step). On Windows this fails while any process holds a
    file in it open or has its working directory there; a virus scanner can hold a fresh copy for a
    moment, so it is retried briefly before the error is passed on."""
    tries, wait = _RETRY
    for attempt in range(tries):
        try:
            os.rename(src, dst)
            return
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(wait)


def _remove(path: Path) -> None:
    shutil.rmtree(path)          # errors are never ignored: the caller decides what a leftover means


def _recover(skills: Path) -> None:
    """Clean up after an install that was killed halfway: an unfinished new copy is dropped; an old
    folder that was moved aside is put back when nothing took its place, else dropped."""
    for name in SOURCES:
        new, old, target = _new_dir(skills, name), _old_dir(skills, name), skills / name
        try:
            if new.exists():
                _remove(new)
            if old.exists():
                if target.exists():
                    _remove(old)
                else:
                    _move(old, target)
        except OSError as exc:
            raise Refused("STALE_TEMP", f"Còn thư mục tạm của lần cài trước mà không dọn được: {exc}. "
                          "Đóng trang duyệt / dừng `gui.py`, xoá thư mục tạm đó rồi cài lại.",
                          skill=name, error=str(exc)) from exc


def _problems(name: str, src: Path, target: Path) -> list[dict]:
    """Why `target` is not a complete, identical copy of `src` (empty list = it is)."""
    want, got = files_of(src), files_of(target) if target.is_dir() else []
    if want != got:
        return [{"skill": name, "missing": sorted(set(want) - set(got)), "extra": sorted(set(got) - set(want))}]
    out = []
    changed = [rel for rel in want if _sha(src / rel) != _sha(target / rel)]
    if changed:
        out.append({"skill": name, "changed": changed})
    if frontmatter_name(target / "SKILL.md") != name:
        out.append({"skill": name, "name": frontmatter_name(target / "SKILL.md")})
    if not (target / MARKER).is_file():
        out.append({"skill": name, "missing": [MARKER], "extra": []})
    return out


def verify(skills: Path, dirs: dict[str, Path] | None = None) -> dict:
    """Every installed file equals its source (sha256), nothing else is there, names match, integrity.json
    holds. `dirs` says where each skill currently is (default: its final place, <skills>/<name>)."""
    dirs = dirs or {name: skills / name for name in SOURCES}
    problems = [p for name, src in SOURCES.items() for p in _problems(name, src, dirs[name])]
    integ = _integrity(dirs[MAIN]) if dirs[MAIN].is_dir() else {"status": "missing"}
    return {"ok": not problems and integ["status"] == "ok", "problems": problems, "integrity": integ}


def _put_back(skills: Path, placed: list[str], moved: list[str]) -> list[str]:
    """Undo a swap: take the new folders out again and put the old ones back. Returns what could not be undone."""
    errors = []
    for name in placed:
        try:
            _move(skills / name, _new_dir(skills, name))
        except OSError as exc:
            errors.append(f"{name}: {exc}")
    for name in moved:
        try:
            if not (skills / name).exists():
                _move(_old_dir(skills, name), skills / name)
        except OSError as exc:
            errors.append(f"{name}: {exc}")
    return errors


def _drop_new(skills: Path) -> list[str]:
    errors = []
    for name in SOURCES:
        try:
            if _new_dir(skills, name).exists():
                _remove(_new_dir(skills, name))
        except OSError as exc:
            errors.append(f"{_new_dir(skills, name)}: {exc}")
    return errors


def _set_aside(skills: Path) -> list[str]:
    """Move every existing trial folder aside (all or none). Refuses when one is in use; then all are back."""
    moved: list[str] = []
    for name in SOURCES:
        if not (skills / name).exists():
            continue
        try:
            _move(skills / name, _old_dir(skills, name))
            moved.append(name)
        except OSError as exc:
            back = _put_back(skills, [], moved)
            left = _drop_new(skills)
            if back:
                raise Refused("SWAP_FAILED", "Không chuyển được thư mục skill và cũng không khôi phục được hết bản cũ; "
                              f"xem `restore_errors`. Bản cũ nằm ở thư mục `.<tên>{_OLD}` trong {skills}.",
                              skill=name, error=str(exc), restore_errors=back, cleanup_errors=left) from exc
            raise Refused("TARGET_IN_USE", IN_USE_MESSAGE, skill=name, target=str(skills / name).replace("\\", "/"),
                          error=str(exc), cleanup_errors=left) from exc
    return moved


def _drop_old(skills: Path, moved: list[str]) -> list[str]:
    errors = []
    for name in moved:
        try:
            _remove(_old_dir(skills, name))
        except OSError as exc:
            errors.append(f"{_old_dir(skills, name)}: {exc}")
    return errors


def _install(skills: Path, out: dict) -> dict:
    """Build beside, verify there, swap, verify in place. The old install is deleted only at the very end;
    any failure before that puts it back exactly as it was."""
    skills.mkdir(parents=True, exist_ok=True)
    _recover(skills)
    staged = {name: _new_dir(skills, name) for name in SOURCES}
    try:
        for name, src in SOURCES.items():
            _copy(src, staged[name])
        check = verify(skills, staged)
    except OSError as exc:
        left = _drop_new(skills)
        raise Refused("COPY_FAILED", f"Không chép được bản mới: {exc}. Bản cũ được giữ nguyên.",
                      error=str(exc), cleanup_errors=left) from exc
    if not check["ok"]:
        left = _drop_new(skills)
        raise Refused("COPY_INCOMPLETE", "Bản chép mới không đầy đủ hoặc khác nguồn (xem `verify`); chưa thay gì. "
                      "Bản cũ được giữ nguyên.", verify=check, cleanup_errors=left)
    moved = _set_aside(skills)
    placed: list[str] = []
    try:
        for name in SOURCES:
            _move(staged[name], skills / name)
            placed.append(name)
    except OSError as exc:
        back = _put_back(skills, placed, moved)
        left = _drop_new(skills)
        raise Refused("SWAP_FAILED", f"Không đưa được bản mới vào chỗ: {exc}. " +
                      ("Bản cũ đã được khôi phục nguyên vẹn." if not back else
                       f"KHÔNG khôi phục được hết bản cũ (xem `restore_errors`); bản cũ nằm ở `.<tên>{_OLD}` trong {skills}."),
                      error=str(exc), restore_errors=back, cleanup_errors=left) from exc
    out["verify"] = verify(skills)
    if not out["verify"]["ok"]:
        back = _put_back(skills, placed, moved)
        left = _drop_new(skills)
        out.update(ok=False, code="VERIFY_FAILED", restore_errors=back, cleanup_errors=left,
                   message="Sau khi thay, thư mục skill không khớp nguồn (xem `verify`). " +
                   ("Bản cũ đã được khôi phục." if not back else "KHÔNG khôi phục được hết bản cũ (xem `restore_errors`)."))
        return out
    left = _drop_old(skills, moved)
    if left:
        out.update(ok=False, code="OLD_NOT_REMOVED", cleanup_errors=left,
                   message="Bản mới đã vào chỗ và khớp nguồn, nhưng không xoá được thư mục bản cũ (xem `cleanup_errors`). "
                   "Đóng tiến trình đang dùng nó rồi cài lại để dọn.")
        return out
    out["next"] = f'py -3 "{(skills / MAIN / "scripts" / "gui.py").as_posix()}" kit doctor   (checks Python and the libraries)'
    out["message"] = ("Installed. Open a new Codex session and type $export2 (also $info2, $reset2). "
                      "The old $export is unchanged.")
    return out


def _uninstall(skills: Path, out: dict) -> dict:
    if skills.is_dir():
        _recover(skills)
        left = _drop_old(skills, _set_aside(skills))     # in use -> refused, nothing removed
        if left:
            out.update(ok=False, code="OLD_NOT_REMOVED", cleanup_errors=left,
                       message="Đã gỡ khỏi chỗ cài nhưng không xoá được thư mục tạm (xem `cleanup_errors`).")
            return out
    out["message"] = "Trial skills removed. The old game-ui-kit skill and its commands were not touched."
    return out


def run(home: Path, dry_run: bool = False, uninstall: bool = False) -> dict:
    skills = home / "skills"
    out = {"ok": True, "mode": ("uninstall" if uninstall else "install") + (" (dry run)" if dry_run else ""),
           "skills_dir": str(skills).replace("\\", "/"), "dry_run": dry_run}
    if not uninstall:
        check_sources()
    rows = plan(skills, uninstall)
    out["actions"] = rows
    temp = {d.name for name in SOURCES for d in (_new_dir(skills, name), _old_dir(skills, name))}
    out["left_untouched"] = sorted(p.name for p in skills.iterdir()
                                   if p.is_dir() and p.name not in SOURCES and p.name not in temp) \
        if skills.is_dir() else []
    if dry_run:
        out["message"] = "Dry run: nothing was written."
        return out
    return _uninstall(skills, out) if uninstall else _install(skills, out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--codex-home", help="Codex home (default: %%CODEX_HOME%% or ~/.codex)")
    p.add_argument("--dry-run", action="store_true", help="only say what would be copied or removed")
    p.add_argument("--uninstall", action="store_true", help="remove the four trial folders this tool installed")
    args = p.parse_args(argv)
    try:
        out = run(codex_home(args.codex_home), args.dry_run, args.uninstall)
    except Refused as exc:
        out = exc.payload
    except OSError as exc:                         # never a bare traceback: the caller reads JSON
        out = {"ok": False, "code": "OS_ERROR", "message": f"Lỗi hệ thống tệp khi cài: {exc}", "error": str(exc)}
    try:
        sys.stdout.reconfigure(encoding="utf-8")   # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
