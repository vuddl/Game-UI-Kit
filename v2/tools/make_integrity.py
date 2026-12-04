"""Developer tool: (re)write v2/game-ui-kit/integrity.json after the skill's scripts or forms changed.

    cd v2 && .venv/Scripts/python.exe tools/make_integrity.py [--check]

Not part of the skill CLI on purpose: the runner only reads integrity.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"))

from gui.kit import integrity, io  # noqa: E402

if __name__ == "__main__":
    if "--check" in sys.argv:
        r = integrity.check()
        print(r["status"], *(r["changed"] + r["missing"] + r["extra"]), sep="\n")
        sys.exit(0 if r["status"] == "ok" else 1)
    doc = integrity.document()
    io.write_json(integrity.FILE, doc)
    print(f"integrity.json: {len(doc['files'])} files, tree {doc['tree_sha256'][:12]}")
