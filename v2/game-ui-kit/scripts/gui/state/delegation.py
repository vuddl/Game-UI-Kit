"""Time-limited delegation (Q4, design 3.5.5): state.delegations[].

A delegation lets the runner skip OPERATIONAL questions (retry, extra images
within a limit, the safer branch) until `expires_at`. It never covers an
approval that blocks delivery. Scopes are a closed list in the policy.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..kit import io, paths
from ..kit.errors import GuiError
from ..policy import policy as P
from . import store


def _now(at: datetime | str | None = None) -> datetime:
    if isinstance(at, datetime):
        return at
    return io.parse_time(at) or datetime.now(timezone.utc)


def is_active(d: dict, at: datetime | str | None = None) -> bool:
    expires = io.parse_time(d.get("expires_at"))
    return expires is not None and expires > _now(at) and not d.get("revoked_at")


def active(state: dict, at: datetime | str | None = None) -> list[dict]:
    return [d for d in state.get("delegations") or [] if is_active(d, at)]


def allows(state: dict, scope: str, at: datetime | str | None = None) -> dict | None:
    """The active delegation that covers `scope`, or None (then the runner asks the user)."""
    if scope in P.load().delegation["forbidden_kinds"]:
        return None
    for d in active(state, at):
        if scope in (d.get("scope") or []):
            return d
    return None


def grant(kit: paths.Kit, scope: list[str], expires_at: str, evidence: dict, limits: dict | None = None) -> dict:
    rules = P.load().delegation
    scope = list(dict.fromkeys(scope or []))
    forbidden = [s for s in scope if s in rules["forbidden_kinds"]]
    if forbidden:
        raise GuiError("DELEGATION_SCOPE_FORBIDDEN",
                       "Quyền tự quyết không bao giờ gồm lần duyệt chặn giao hàng.", scope=forbidden)
    unknown = [s for s in scope if s not in rules["scopes"]]
    if unknown or not scope:
        raise GuiError("DELEGATION_SCOPE_UNKNOWN", "Phạm vi quyền tự quyết không có trong policy.",
                       scope=unknown, allowed=rules["scopes"])
    bad = [k for k, v in (limits or {}).items()
           if k not in rules["limit_keys"] or isinstance(v, bool) or not isinstance(v, int) or v < 0]
    if bad:
        raise GuiError("DELEGATION_LIMIT_INVALID", "Giới hạn của quyền tự quyết không hợp lệ.", limits=bad,
                       allowed=rules["limit_keys"])
    expires = io.parse_time(expires_at)
    if expires is None or expires <= datetime.now(timezone.utc):
        raise GuiError("DELEGATION_EXPIRY_INVALID",
                       "Quyền tự quyết cần thời hạn (expires_at, ISO-8601 UTC) ở tương lai.", expires_at=expires_at)
    ev = evidence if isinstance(evidence, dict) else {}
    if not str(ev.get("quote") or "").strip() or not (ev.get("approval_id") or ev.get("question_id")):
        raise GuiError("EVIDENCE_MISSING",
                       "Quyền tự quyết cần bằng chứng: lời người dùng (quote) và approval_id hoặc question_id.")

    def mutate(tx: store.Tx) -> dict:
        n = tx.state["counters"].get("delegation", 0) + 1
        tx.state["counters"]["delegation"] = n
        d = {"id": f"dg_{n:02d}", "scope": scope, "limits": dict(limits or {}), "granted_at": io.now(),
             "expires_at": expires.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "evidence": {k: ev[k] for k in ("approval_id", "question_id", "quote") if ev.get(k)}}
        tx.state["delegations"].append(d)
        tx.data["delegation"] = d["id"]
        return d

    return store.update(kit, mutate, "delegation.grant").result


def revoke(kit: paths.Kit, delegation_id: str) -> dict:
    def mutate(tx: store.Tx) -> dict:
        for d in tx.state["delegations"]:
            if d.get("id") == delegation_id:
                d["revoked_at"] = io.now()
                return d
        raise GuiError("DELEGATION_NOT_FOUND", f"Không có quyền tự quyết {delegation_id}.")

    return store.update(kit, mutate, "delegation.revoke").result
