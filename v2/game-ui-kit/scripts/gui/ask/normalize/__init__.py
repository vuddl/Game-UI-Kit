"""One normalizer per form: checked answers -> the brief the skill reads (G5).

A normalizer module has `build(ctx) -> (brief, entries)` and
`bind(brief, entry, record, kit_id)`. `entries` are the approval
ledger lines to write for this submit; each carries "slot", the place in the
brief that receives the id of the written line. The server appends the lines,
fills the ids in, then writes the brief.
"""

from __future__ import annotations

def get(form_id: str):
    """The normalizer module of a form (it has build and bind), or None."""
    if form_id == "export":
        from . import export
        return export
    if form_id == "delegate":
        from . import delegate
        return delegate
    return None


def output_path(form_id: str) -> str:
    return f"briefs/{form_id}.json"
