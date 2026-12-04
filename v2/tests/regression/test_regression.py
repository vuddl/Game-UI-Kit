"""Run every regression case in cases/*.json through its gate.

A case whose gate is not implemented yet is reported as xfail, never as a pass.
A case whose external file is missing is skipped, unless the case says
"required": true (an important pass case: a skip would lose it silently), then
it fails with how to rebuild the file. One whose file changed (sha256
mismatch) fails, because the evidence no longer describes it.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SKILL_SCRIPTS = HERE.parents[1] / "game-ui-kit" / "scripts"
sys.path.insert(0, str(SKILL_SCRIPTS))

from gui import gates  # noqa: E402

CORPUS = Path(os.environ.get("GUIKIT_CORPUS", r"C:\Users\lanhl\.codex\game-ui-kit\workspaces"))
REQUIRED = {"id", "title", "rules", "origin", "gate", "input", "expect", "evidence"}


def load_cases() -> list[dict]:
    cases = []
    for file in sorted((HERE / "cases").glob("*.json")):
        for case in json.loads(file.read_text(encoding="utf-8")):
            case["_file"] = file.name
            cases.append(case)
    return cases


def resolve(path: str) -> Path:
    if path.startswith("corpus:"):
        return CORPUS / path[len("corpus:"):]
    if path.startswith("abs:"):
        return Path(path[len("abs:"):])
    return HERE / path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


REBUILD_HINT = (
    "Required external input. corpus: files come from the corpus (set GUIKIT_CORPUS). "
    "fixtures-v2 files (after_psd of the edit trials, C3 attack PSDs) are rebuilt with Photoshop: "
    "cd v2 && .venv/Scripts/python.exe tests/regression/fixtures/psd/make_trial_kit.py "
    "<corpus>/AS98/ui_art/as98/export/delivery/PSD/guns__v2.psd (see its docstring; env GUIKIT_FIXTURES_V2); "
    "the C3 attack PSDs with the same script and --c3-only.")


def _checked(raw: str, expected_sha: str | None, required: bool = False) -> Path:
    p = resolve(raw)
    if not p.exists():
        if raw.startswith(("corpus:", "abs:")):
            if required:
                pytest.fail(f"required external input missing: {p}" + chr(10) + REBUILD_HINT)
            pytest.skip(f"external input missing: {p}")
        pytest.fail(f"fixture missing: {p}")
    if expected_sha and p.is_file():
        actual = sha256(p)
        assert actual == expected_sha, f"input changed since the case was recorded: {p}"
    return p


def resolve_input(spec: dict, required: bool = False) -> dict:
    """Return the input spec with `path` resolved to a Path or a list of Paths.

    `path` is one string, or a list for `pair` (sprite first, reference second)
    and `png_set`. `sha256` mirrors its shape; null skips the hash check.
    """
    out = dict(spec)
    raw = spec.get("path")
    sha = spec.get("sha256")
    if isinstance(raw, list):
        shas = sha if isinstance(sha, list) else [None] * len(raw)
        out["path"] = [_checked(r, s, required) for r, s in zip(raw, shas)]
    elif raw is not None:
        out["path"] = _checked(raw, sha if isinstance(sha, str) else None, required)
    # Extra inputs: {"path", "sha256"} objects (full_reference, source_image...)
    # and `context`, a map of name -> fixture path (e.g. the setup brief).
    for key, value in spec.items():
        if key in ("path", "sha256", "kind"):
            continue
        if isinstance(value, dict) and "path" in value:
            out[key] = _checked(value["path"], value.get("sha256"), required)
        elif key == "context" and isinstance(value, dict):
            out[key] = {name: _checked(p, None, required) for name, p in value.items()}
    return out


CASES = load_cases()


def test_case_ids_unique():
    ids = [c["id"] for c in CASES]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    assert not dup, f"duplicate case ids: {dup}"


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_schema(case):
    missing = REQUIRED - case.keys()
    assert not missing, f"{case['id']} missing fields {sorted(missing)}"
    assert case["expect"] in ("pass", "fail")
    if case["expect"] == "fail":
        assert case.get("expect_codes"), f"{case['id']} expects fail but lists no codes"
    assert isinstance(case.get("required", False), bool), f"{case['id']} required must be true/false"


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_inputs(case):
    """Every input exists and still matches its recorded hash, gate or not."""
    resolve_input(case["input"], case.get("required", False))


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_gate(case):
    fn = gates.get(case["gate"])
    if fn is None:
        pytest.xfail(f"gate not implemented: {case['gate']}")
    spec = resolve_input(case["input"], case.get("required", False))
    result = fn(spec, case.get("params", {}))
    if case["expect"] == "pass":
        assert result.ok, f"{case['id']} should pass, got {result.codes}: {result.details}"
    else:
        assert not result.ok, f"{case['id']} should fail but the gate passed it: {result.details}"
        missing = set(case["expect_codes"]) - set(result.codes)
        assert not missing, f"{case['id']} missing codes {sorted(missing)}, got {result.codes}"
