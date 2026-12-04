"""Minimal schema checks: the `schema` tag plus required fields and their types.

A file with another schema tag is an error; fields are never guessed from
aliases (design principle 3).
"""

from __future__ import annotations

from typing import Any

from .errors import GuiError

_TYPES = {"str": str, "int": int, "dict": dict, "list": list, "bool": bool, "number": (int, float)}

# field -> type name; a trailing "?" allows null/absent.
SCHEMAS: dict[str, dict[str, str]] = {
    "gui.kit/2": {"kit_id": "str", "project": "dict", "canvas": "list?", "created": "str"},
    "gui.registry/2": {"projects": "dict"},
    "gui.state/2": {"rev": "int", "kit_id": "str", "current": "str?", "runs": "dict", "delegations": "list",
                    "writer": "dict"},
    "gui.question/2": {"id": "str", "channel": "str", "text": "str", "options": "list", "blocks": "dict",
                       "status": "str", "created": "str"},
    "gui.handoff/2": {"rev": "int", "current": "str?", "runs": "dict"},
    "gui.policy/2": {"version": "str", "gates": "dict", "thresholds": "list", "delegation": "dict"},
    "gui.brief.export/2": {"submission_id": "str", "submitted": "str", "formats": "list", "sources": "list",
                           "layouts": "list", "requested_states": "list"},
    "gui.export.sources/2": {"run_id": "str", "submission_id": "str", "layouts": "dict", "screens": "dict"},
    "gui.plan/2": {"run_id": "str", "targets": "dict", "components": "dict", "sheets": "dict",
                   "image_gen_total": "int"},
    "gui.plan_review/2": {"run_id": "str", "plan_sha256": "str", "approvals": "list", "image_gen_max": "int"},
    "gui.gen_request/2": {"id": "str", "run_id": "str", "method": "str", "prompt": "str", "references": "list",
                          "key_color": "str", "expect": "dict"},
    "gui.masters/2": {"run_id": "str", "components": "dict"},
    "gui.manifest/2": {"elements": "dict"},
    "gui.sprite_qa/2": {"run_id": "str", "components": "dict", "set": "dict"},
    "gui.nineslice_review/2": {"run_id": "str", "elements": "dict"},
    "gui.layout/2": {"layout": "str", "screen": "str", "size": "list", "items": "list", "texts": "list"},
    "gui.assemble/2": {"run_id": "str", "layouts": "dict", "components": "dict", "not_delivered": "list"},
    "gui.sprite_quality/2": {"run_id": "str", "elements": "dict"},
    "gui.delivery_report/2": {"run_id": "str", "formats": "list", "files": "list", "resources": "dict",
                              "gates": "list", "approvals_used": "list", "not_delivered": "list"},
}


def problems(value: Any, schema: str) -> list[str]:
    if schema not in SCHEMAS:
        return [f"schema không được hỗ trợ: {schema}"]
    if not isinstance(value, dict):
        return ["không phải object"]
    out = []
    if value.get("schema") != schema:
        out.append(f"schema là {value.get('schema')!r}, cần {schema!r}")
    for name, kind in SCHEMAS[schema].items():
        optional = kind.endswith("?")
        want = _TYPES[kind.rstrip("?")]
        v = value.get(name)
        if v is None:
            if not optional:
                out.append(f"thiếu trường {name}")
        elif not isinstance(v, want) or (isinstance(v, bool) and want is not bool):
            out.append(f"trường {name} phải là {kind.rstrip('?')}")
    return out


def check(value: Any, schema: str, where: str = "") -> Any:
    bad = problems(value, schema)
    if bad:
        raise GuiError("SCHEMA_INVALID", f"File sai schema {schema}" + (f" ({where})" if where else "") + ": "
                       + "; ".join(bad), schema=schema, problems=bad, path=where or None)
    return value
