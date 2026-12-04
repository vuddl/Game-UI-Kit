"""Developer tool: install the TRIAL of game-ui-kit v2 into the Codex skills folder, beside the old skill.

    cd v2 && .venv/Scripts/python.exe tools/install_codex.py [--dry-run] [--uninstall] [--codex-home <dir>]

Copies   v2/game-ui-kit        ->  <codex home>/skills/game-ui-kit-v2
         v2/commands/export2   ->  <codex home>/skills/export2      (and info2, reset2)

<codex home> is --codex-home, else %CODEX_HOME%, else ~/.codex. Only these four folders are ever
written or removed, and an existing one is replaced only when this tool made it (it carries the
marker file). The old skill and its commands (game-ui-kit, setup, wireframe, mockup, export, info,
reset) are never touched. After copying, every file is compared with its source and the installed
skill is checked against its integrity.json. Prints one JSON document; exit code 0 = ok, 1 = not.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
MAIN = "game-ui-kit-v2"
SOURCES = {MAIN: V2 / "game-ui-kit", "export2": V2 / "commands" / "export2",
           "info2": V2 / "commands" / "info2", "reset2": V2 / "commands" / "reset2"}
PROTECTED = ("game-ui-kit", "setup", "wireframe", "mockup", "export", "info", "reset")   # the old skill: never touched
MARKER = ".game-ui-kit-v2-trial.json"
_SKIP_DIRS = {"__pycache__", ".pytest_cache"}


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
    """Replace `target` (ours, or absent) by the files of `src`. The marker is written first, so an
    interrupted copy is still ours and the next install replaces it; `verify` tells a partial copy."""
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    (target / MARKER).write_text(json.dumps({"installed_by": "v2/tools/install_codex.py", "source": str(src)}),
                                 encoding="utf-8")
    for rel in files_of(src):
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, dest)


def verify(skills: Path) -> dict:
    """Every installed file equals its source, nothing else is there, names match, integrity.json holds."""
    problems = []
    for name, src in SOURCES.items():
        target = skills / name
        want, got = files_of(src), files_of(target) if target.is_dir() else []
        if want != got:
            problems.append({"skill": name, "missing": sorted(set(want) - set(got)), "extra": sorted(set(got) - set(want))})
            continue
        changed = [rel for rel in want if _sha(src / rel) != _sha(target / rel)]
        if changed:
            problems.append({"skill": name, "changed": changed})
        if frontmatter_name(target / "SKILL.md") != name:
            problems.append({"skill": name, "name": frontmatter_name(target / "SKILL.md")})
    integ = _integrity(skills / MAIN) if (skills / MAIN).is_dir() else {"status": "missing"}
    return {"ok": not problems and integ["status"] == "ok", "problems": problems, "integrity": integ}


def run(home: Path, dry_run: bool = False, uninstall: bool = False) -> dict:
    skills = home / "skills"
    out = {"ok": True, "mode": ("uninstall" if uninstall else "install") + (" (dry run)" if dry_run else ""),
           "skills_dir": str(skills).replace("\\", "/"), "dry_run": dry_run}
    if not uninstall:
        check_sources()
    rows = plan(skills, uninstall)
    out["actions"] = rows
    out["left_untouched"] = sorted(p.name for p in skills.iterdir() if p.is_dir() and p.name not in SOURCES) \
        if skills.is_dir() else []
    if dry_run:
        out["message"] = "Dry run: nothing was written."
        return out
    if uninstall:
        for row in rows:
            if row["action"] == "remove":
                shutil.rmtree(skills / row["skill"])
        out["message"] = "Trial skills removed. The old game-ui-kit skill and its commands were not touched."
        return out
    skills.mkdir(parents=True, exist_ok=True)
    for name, src in SOURCES.items():
        _copy(src, skills / name)
    out["verify"] = verify(skills)
    out["ok"] = out["verify"]["ok"]
    out["next"] = f'py -3 "{(skills / MAIN / "scripts" / "gui.py").as_posix()}" kit doctor   (checks Python and the libraries)'
    out["message"] = ("Installed. Open a new Codex session and type $export2 (also $info2, $reset2). "
                      "The old $export is unchanged." if out["ok"] else
                      "Copied, but the installed files do not verify; see `verify`.")
    return out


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
    try:
        sys.stdout.reconfigure(encoding="utf-8")   # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
