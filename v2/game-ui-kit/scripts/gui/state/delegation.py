"""Time-limited delegation (Q4, design 3.5.5): the user lets the runner skip some
OPERATIONAL questions until a deadline.

Where it comes from: ONLY the user's submit of the page `ask open delegate`
(forms/delegate.json). The form server writes one signed line of kind
`delegation` in the approval ledger, subject {"type": "run", "id": <run_id>},
with binds {"scope", "limits", "hours", "expires_at", "run_id"}; the deadline is
computed by the server at the moment of the submit. The newest line of that
(kind, subject) is the one in force: a later submit replaces it, a "reject"
line (the user ticked "thu hồi") ends it.

What it can cover: `scope` is a closed list in the policy (`delegation.scopes`;
the page offers `delegation.offered`). It never covers an approval kind that
blocks delivery (`delegation.forbidden_kinds`: demo, nineslice, sprite_review,
psd_review, export_source, export_brief, production_plan, ...).

Trust: the terms are read from the signed ledger, never from the state.
`state.delegations` is a mirror (`sync`) for `info` and the report; an entry
written there by hand allows nothing, and a larger limit typed there is
ignored. The only state change that counts is `revoke` (it can only narrow).
Expired -> `allows` returns None and the runner asks the user again.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..kit import io, paths
from ..kit.errors import GuiError
from ..policy import policy as P
from . import store

KIND = "delegation"
SUBJECT = "run"


def _now(at: datetime | str | None = None) -> datetime:
    if isinstance(at, datetime):
        return at
    return io.parse_time(at) or datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rules() -> dict:
    return P.load().delegation


# ------------------------------------------------------------------ terms

def check_terms(scope, limits: dict | None, expires_at, *, future: bool = True,
                at: datetime | str | None = None) -> tuple[list[str], dict, str]:
    """The terms of a delegation, checked against the policy -> (scope, limits, expires_at ISO UTC).
    Raises DELEGATION_SCOPE_FORBIDDEN | DELEGATION_SCOPE_UNKNOWN | DELEGATION_LIMIT_INVALID |
    DELEGATION_EXPIRY_INVALID."""
    r = rules()
    scope = list(dict.fromkeys(scope if isinstance(scope, list) else []))
    forbidden = [s for s in scope if s in r["forbidden_kinds"]]
    if forbidden:
        raise GuiError("DELEGATION_SCOPE_FORBIDDEN",
                       "Quyền tự quyết không bao giờ gồm lần duyệt chặn giao hàng.", scope=forbidden)
    unknown = [s for s in scope if not isinstance(s, str) or s not in r["scopes"]]
    if unknown or not scope:
        raise GuiError("DELEGATION_SCOPE_UNKNOWN", "Phạm vi quyền tự quyết không có trong policy.",
                       scope=unknown, allowed=r["scopes"])
    if limits is not None and not isinstance(limits, dict):
        raise GuiError("DELEGATION_LIMIT_INVALID", "Giới hạn của quyền tự quyết không hợp lệ.", limits=limits)
    bad = [k for k, v in (limits or {}).items()
           if k not in r["limit_keys"] or isinstance(v, bool) or not isinstance(v, int) or v < 0]
    if bad:
        raise GuiError("DELEGATION_LIMIT_INVALID", "Giới hạn của quyền tự quyết không hợp lệ.", limits=bad,
                       allowed=r["limit_keys"])
    expires = io.parse_time(expires_at)
    if expires is None or expires.tzinfo is None or (future and expires <= _now(at)):
        raise GuiError("DELEGATION_EXPIRY_INVALID",
                       "Quyền tự quyết cần thời hạn (expires_at, ISO-8601 UTC) ở tương lai.", expires_at=expires_at)
    return scope, dict(limits or {}), _iso(expires)


def expiry_after(hours: int, at: datetime | None = None) -> str:
    return _iso(_now(at) + timedelta(hours=hours))


def sentence(scope: list[str], hours: int, limits: dict) -> str:
    """The sentence the user agrees to on the page; also the quote kept as evidence."""
    labels = rules().get("labels") or {}
    what = "; ".join(labels.get(s, s) for s in scope)
    extra = limits.get("image_gen_extra")
    return (f"Cho phép agent tự quyết trong {hours} giờ: {what}"
            + (f"; tối đa {extra} ảnh gen thêm" if extra else "")
            + ". Không gồm bất kỳ lần duyệt nào (kế hoạch, 9-slice, sprite, PSD, ảnh nguồn).")


# ----------------------------------------------------------------- ledger

def _run_id(state: dict) -> str | None:
    run = (state.get("runs") or {}).get("export") or {}
    return run.get("run_id") if run.get("status") == "active" else None


def _from_record(rec: dict | None, run_id: str | None) -> dict | None:
    """The delegation a ledger line grants, or None when it grants nothing (reject, other run, bad terms)."""
    if not rec or rec.get("kind") != KIND or rec["answer"]["value"] != "approve" or not run_id:
        return None
    sub, binds = rec.get("subject") or {}, rec.get("binds") or {}
    if sub.get("type") != SUBJECT or sub.get("id") != run_id or binds.get("run_id") != run_id:
        return None
    try:
        scope, limits, expires = check_terms(binds.get("scope"), binds.get("limits"), binds.get("expires_at"),
                                             future=False)
    except GuiError:
        return None
    if io.parse_time(expires) <= io.parse_time(rec["at"]):
        return None
    note = str(rec["answer"].get("note") or "").strip()
    return {"id": f"dg_{rec['id']}", "scope": scope, "limits": limits, "run_id": run_id,
            "granted_at": rec["at"], "expires_at": expires, "hours": binds.get("hours"),
            "evidence": {"approval_id": rec["id"], "channel": rec.get("channel"),
                         "quote": rec["answer"].get("question", "") + (f" Ghi chú: {note}" if note else "")}}


def in_force(kit: paths.Kit, run_id: str | None) -> tuple[dict | None, dict | None]:
    """(the delegation line in force for the run, or None; the delegation it grants, or None)."""
    from ..ask import approvals as AP

    if not run_id:
        return None, None
    eff = AP.effective(kit.root)
    rec = eff["records"].get((KIND, SUBJECT, str(run_id))) if eff["ok"] else None
    return rec, _from_record(rec, run_id)


def is_active(d: dict, at: datetime | str | None = None) -> bool:
    expires = io.parse_time(d.get("expires_at"))
    return expires is not None and expires > _now(at) and not d.get("revoked_at") and not d.get("superseded_at")


def active(state: dict, at: datetime | str | None = None) -> list[dict]:
    """The mirror's view (for display). Not trusted: `allows` reads the ledger."""
    return [d for d in state.get("delegations") or [] if is_active(d, at)]


def _revoked_in_state(state: dict, did: str) -> bool:
    return any(d.get("id") == did and d.get("revoked_at") for d in state.get("delegations") or [])


def allows(state: dict, scope: str, at: datetime | str | None = None, *, kit: paths.Kit | None = None) -> dict | None:
    """The active delegation that covers `scope`, read from the signed ledger; None otherwise (then the
    runner asks the user). Without `kit` nothing can be verified, so nothing is allowed."""
    r = rules()
    if kit is None or scope in r["forbidden_kinds"] or scope not in r["scopes"]:
        return None
    _, d = in_force(kit, _run_id(state))
    if d is None or not is_active(d, at) or scope not in d["scope"] or _revoked_in_state(state, d["id"]):
        return None
    return d


def verified_active(kit: paths.Kit, state: dict | None = None, at: datetime | str | None = None) -> list[dict]:
    state = state if state is not None else store.load(kit)
    _, d = in_force(kit, _run_id(state))
    return [d] if d and is_active(d, at) and not _revoked_in_state(state, d["id"]) else []


def granted_lines(kit: paths.Kit, run_id: str) -> dict[str, dict]:
    """Every delegation line ever signed for this run that granted something: {dg id: delegation}."""
    from ..ask import approvals as AP

    v = AP.verify_ledger(kit.root)
    out = {}
    for rec in v["records"] if v["ok"] else []:
        d = _from_record(rec, run_id)
        if d:
            out[d["id"]] = d
    return out


def counted_grants(kit: paths.Kit | None, run: dict) -> list[dict]:
    """The image grants of the run that count (Q3/Q4): an answer of the user (Question), or ONE grant per
    delegation whose signed line exists for this run, made before its deadline, within its limit."""
    out, used = [], set()
    lines = None
    for g in run.get("image_gen", {}).get("grants") or []:
        did = g.get("delegation")
        if not did:
            out.append(g)
            continue
        if kit is None or did in used:
            continue
        if lines is None:
            lines = granted_lines(kit, str(run.get("run_id")))
        d = lines.get(did)
        at = io.parse_time(g.get("at"))
        extra = g.get("extra")
        if (d and "exceed_image_budget" in d["scope"] and at is not None
                and io.parse_time(d["granted_at"]) <= at < io.parse_time(d["expires_at"])
                and isinstance(extra, int) and not isinstance(extra, bool)
                and 0 <= extra <= int(d["limits"].get("image_gen_extra", 0))):
            used.add(did)
            out.append(g)
    return out


def uses(kit: paths.Kit, run: dict) -> list[dict]:
    """Every time a delegation was used in the run (for the final report)."""
    return [{"delegation": g["delegation"], "scope": "exceed_image_budget", "at": g.get("at"),
             "detail": f"thêm {g.get('extra')} ảnh gen"}
            for g in counted_grants(kit, run) if g.get("delegation")]


# ------------------------------------------------------------------ mirror

def sync(kit: paths.Kit) -> list[dict]:
    """Mirror the ledger into state.delegations (for `info`, the handoff and the report). Adds the
    delegation in force, marks older ones of the run superseded and a withdrawn one revoked.
    -> the verified active delegations."""
    from ..ask import approvals as AP

    state = store.load(kit)
    run_id = _run_id(state)
    if not run_id or AP.status(kit.root)["status"] == "invalid":      # a damaged book changes nothing here
        return []
    rec, d = in_force(kit, run_id)
    mine = [x for x in state.get("delegations") or [] if x.get("run_id") == run_id]
    need = bool(d and not any(x.get("id") == d["id"] for x in mine))
    stale = [x for x in mine if (not d or x.get("id") != d["id"])
             and not x.get("superseded_at") and not x.get("revoked_at")]
    if need or stale:
        def mutate(tx: store.Tx) -> None:
            now = io.now()
            for x in tx.state["delegations"]:
                if x.get("run_id") == run_id and (not d or x.get("id") != d["id"]) \
                        and not x.get("superseded_at") and not x.get("revoked_at"):
                    if d is None and rec is not None and rec["answer"]["value"] == "reject":
                        x["revoked_at"], x["revoked_by"] = now, rec["id"]
                    else:
                        x["superseded_at"] = now
            if d and not any(x.get("id") == d["id"] for x in tx.state["delegations"]):
                tx.state["delegations"].append(dict(d))
                tx.data["delegation"] = d["id"]

        store.update(kit, mutate, "delegation.sync")
        state = store.load(kit)
    return verified_active(kit, state)


def revoke(kit: paths.Kit, delegation_id: str | None = None, evidence: str = "") -> list[dict]:
    """End the active delegation(s) now because the user said so (narrowing needs no signature).
    -> the entries revoked."""
    if not str(evidence or "").strip():
        raise GuiError("EVIDENCE_MISSING", "Thu hồi quyền tự quyết cần --evidence là lời người dùng.")
    sync(kit)

    def mutate(tx: store.Tx) -> list[dict]:
        done = []
        for d in tx.state["delegations"]:
            if (delegation_id is None or d.get("id") == delegation_id) and is_active(d):
                d["revoked_at"], d["revoked_by"] = io.now(), {"channel": "chat", "quote": str(evidence).strip()}
                done.append(dict(d))
        if not done:
            raise GuiError("DELEGATION_NOT_FOUND",
                           f"Không có quyền tự quyết đang hiệu lực{' ' + delegation_id if delegation_id else ''}.")
        return done

    return store.update(kit, mutate, "delegation.revoke").result
