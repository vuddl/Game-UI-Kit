"""What this machine offers to a form: Photoshop installs, recorded consents.

Finding Photoshop here is a plain folder scan; the full inspection (product
version from the exe, script-warning state) belongs to psd/photoshop.py.
The form never changes a Photoshop setting (S6): it only records consent.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from ..runner import sign as S
from ._util import read_json, write_json

CONSENTS_SCHEMA = "gui.consents/2"


def photoshop_installs() -> list[dict]:
    """[{"path", "label", "version"}] for every Adobe Photoshop*/Photoshop.exe under Program Files."""
    found = {}
    for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        root = os.environ.get(var)
        adobe = Path(root) / "Adobe" if root else None
        if not adobe or not adobe.is_dir():
            continue
        for folder in sorted(adobe.glob("Adobe Photoshop*")):
            exe = folder / "Photoshop.exe"
            if exe.is_file():
                found[norm_path(str(exe))] = {"path": str(exe).replace("\\", "/"), "label": folder.name,
                                              "version": version_of(str(exe))}
    return sorted(found.values(), key=lambda i: i["label"])


def version_of(path: str) -> str:
    """Version label read from the install folder name ("Adobe Photoshop 2027" -> "2027")."""
    m = re.search(r"Photoshop\s+(?:CC\s+)?([0-9]{4}|\(Beta\)|[0-9.]+)", Path(path).parent.name, re.IGNORECASE)
    return m.group(1) if m else ""


def norm_path(path: str) -> str:
    return os.path.normcase(os.path.normpath(str(path).strip().strip('"')))


def consents_path() -> Path:
    return S.home() / "consents.json"


def consents() -> dict:
    """{normalised exe path: {"path", "version", "approval_id", "kit_id", "at"}} (Đ5: once per install)."""
    data = read_json(consents_path()) or {}
    installs = data.get("installs") if isinstance(data, dict) and data.get("schema") == CONSENTS_SCHEMA else None
    return installs if isinstance(installs, dict) else {}


def consent_for(path: str, version: str) -> dict | None:
    entry = consents().get(norm_path(path))
    return entry if isinstance(entry, dict) and entry.get("version") == version else None


def record_consent(path: str, version: str, approval_id: str, kit_id: str, at: str) -> None:
    installs = consents()
    installs[norm_path(path)] = {"path": path, "version": version, "approval_id": approval_id,
                                 "kit_id": kit_id, "at": at}
    write_json(consents_path(), {"schema": CONSENTS_SCHEMA, "installs": installs})
