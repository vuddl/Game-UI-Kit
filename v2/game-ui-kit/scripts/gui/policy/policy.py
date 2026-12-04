"""effective_params: the only way gate params are built (design 4.3, M3).

1. every param of the gate gets its policy value;
2. a caller may ask to tighten a param; a request that loosens it is dropped
   and listed in `rejected`;
3. a param the policy does not know -> PARAMS_NOT_ALLOWED.
Facts (requested_states, screens, max_placement...) are not thresholds: they
come through `facts`, built by runner/specs.py from the brief, plan and
manifest, never through `tighten`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..kit import io, schema
from ..kit.errors import GuiError

POLICY_FILE = Path(__file__).resolve().parent / "thresholds.json"
RULES = ("min", "max", "detect_up", "detect_down", "superset", "subset", "true_only", "exact")
STATUSES = ("decided", "unconfirmed")


@dataclass
class Effective:
    gate: str
    params: dict = field(default_factory=dict)
    rejected: list[dict] = field(default_factory=list)      # loosening requests that were dropped
    not_allowed: list[str] = field(default_factory=list)    # params the policy does not know
    policy_sha256: str = ""

    @property
    def ok(self) -> bool:
        return not self.not_allowed


class Policy:
    def __init__(self, data: dict, sha256: str):
        schema.check(data, "gui.policy/2", "policy/thresholds.json")
        self.data = data
        self.sha256 = sha256
        self.version = data["version"]
        self.gates: dict[str, dict[str, dict]] = {g: {} for g in data["gates"]}
        seen = set()
        for e in data["thresholds"]:
            if not isinstance(e, dict) or not all(isinstance(e.get(k), str) for k in ("id", "gate", "param")):
                raise GuiError("POLICY_INVALID", f"Mục policy thiếu id/gate/param: {e!r}")
            if e["gate"] not in self.gates:
                raise GuiError("POLICY_INVALID", f"Mục {e['id']} trỏ gate không có trong policy.gates")
            if e["id"] in seen or e["param"] in self.gates[e["gate"]]:
                raise GuiError("POLICY_INVALID", f"Mục policy trùng: {e['id']}")
            seen.add(e["id"])
            if "alias_of" in e:
                pass
            elif e.get("rule") == "fact":
                pass
            elif e.get("rule") == "gates":
                if not isinstance(e.get("gates"), list):
                    raise GuiError("POLICY_INVALID", f"Mục {e['id']} thiếu danh sách gates")
            elif e.get("rule") not in RULES or e.get("status") not in STATUSES or "value" not in e:
                raise GuiError("POLICY_INVALID", f"Mục {e['id']} sai rule/status hoặc thiếu value")
            self.gates[e["gate"]][e["param"]] = e
        for g, entries in self.gates.items():
            for e in entries.values():
                if "alias_of" in e and e["alias_of"] not in entries:
                    raise GuiError("POLICY_INVALID", f"Mục {e['id']} là bí danh của param không có")
                for sub in e.get("gates") or []:
                    if sub not in self.gates:
                        raise GuiError("POLICY_INVALID", f"Mục {e['id']} trỏ gate con không có: {sub}")

    # ------------------------------------------------------------ lookups
    def knows(self, gate: str) -> bool:
        return gate in self.gates

    def entries(self, gate: str) -> dict[str, dict]:
        return self.gates[gate]

    def value(self, gate: str, param: str) -> Any:
        return self.gates[gate][param]["value"]

    @property
    def delegation(self) -> dict:
        return self.data["delegation"]

    def runner(self, name: str) -> Any:
        """A value the runner itself uses (cutting, 9-slice proposal, text fit...): the `runner`
        table of the policy file. Locked like every other threshold; an unknown name is an error."""
        table = self.data.get("runner") or {}
        if name not in table or "value" not in table[name]:
            raise GuiError("POLICY_INVALID", f"Policy không có giá trị runner: {name}")
        return table[name]["value"]

    # ---------------------------------------------------------- effective
    def effective_params(self, gate: str, tighten: dict | None = None, facts: dict | None = None) -> Effective:
        out = Effective(gate, policy_sha256=self.sha256)
        if gate not in self.gates:
            out.not_allowed.append(f"<gate {gate} không có trong policy>")
            return out
        entries = self.gates[gate]
        prefixes = {p.split(".", 1)[0] for p in entries if "." in p}
        nested = {name: {"tighten": {}, "facts": {}} for name, e in entries.items() if e.get("rule") == "gates"}

        # 1. policy values
        values = {name: e["value"] for name, e in entries.items()
                  if "alias_of" not in e and e.get("rule") not in ("fact", "gates")}

        # 2. tighten requests ({"cut_edge": {...}} is read as cut_edge.<leaf>)
        requests: list[tuple[str, Any]] = []
        for name, asked in (tighten or {}).items():
            if name in prefixes and name not in entries:
                if isinstance(asked, dict):
                    requests += [(f"{name}.{leaf}", v) for leaf, v in asked.items()]
                else:
                    out.not_allowed.append(f"{name} (phải là object)")
            else:
                requests.append((name, asked))
        for name, asked in requests:
            e = entries.get(name)
            if e is None:
                out.not_allowed.append(name)
                continue
            if "alias_of" in e:
                name, e = e["alias_of"], entries[e["alias_of"]]
            if e.get("rule") == "fact":
                out.not_allowed.append(f"{name} (dữ kiện: không nhận qua tighten)")
            elif e.get("rule") == "gates":
                self._nested_request(e, name, asked, nested[name]["tighten"], out)
            else:
                values[name], reason = tightened(e["rule"], values[name], asked)
                if reason:
                    out.rejected.append({"param": name, "asked": asked, "policy": e["value"], "rule": e["rule"],
                                         "reason": reason})

        # 3. facts
        fact_values: dict[str, Any] = {}
        for name, value in (facts or {}).items():
            e = entries.get(name)
            if e is None:
                out.not_allowed.append(name)
            elif e.get("rule") == "gates":
                self._nested_request(e, name, value, nested[name]["facts"], out)
            elif e.get("rule") != "fact":
                out.not_allowed.append(f"{name} (ngưỡng: không nhận qua facts)")
            elif value is not None:
                fact_values[name] = value

        for name, value in values.items():
            if value is None:              # null = the gate's own "not set"
                continue
            if "." in name:
                head, leaf = name.split(".", 1)
                out.params.setdefault(head, {})[leaf] = value
            else:
                out.params[name] = value
        out.params.update(fact_values)
        # nested gates ({gate: params}) always get their full policy params
        for name, req in nested.items():
            table = out.params.setdefault(name, {})
            for sub in entries[name]["gates"]:
                eff = self.effective_params(sub, req["tighten"].get(sub), req["facts"].get(sub))
                table[sub] = eff.params
                out.rejected += [{**r, "param": f"{name}.{sub}.{r['param']}"} for r in eff.rejected]
                out.not_allowed += [f"{name}.{sub}.{n}" for n in eff.not_allowed]
        return out

    @staticmethod
    def _nested_request(e: dict, name: str, table: Any, into: dict, out: Effective) -> None:
        if not isinstance(table, dict) or not all(isinstance(v, dict) for v in table.values()):
            out.not_allowed.append(f"{name} (phải là object {{tên gate: params}})")
            return
        for sub, params in table.items():
            if sub not in e["gates"]:
                out.not_allowed.append(f"{name}.{sub}")
            else:
                into[sub] = params


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _strs(v: Any) -> bool:
    return isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v)


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    return a == b


def tightened(rule: str, policy: Any, asked: Any) -> tuple[Any, str | None]:
    """(effective value, why the request was dropped or None).

    "Tighten" = the set of inputs the gate blocks can only grow.
    """
    if rule in ("min", "detect_up", "max", "detect_down"):
        if not _num(asked) or not _num(policy):
            return policy, "invalid"
        up = rule in ("min", "detect_up")
        if (asked < policy) if up else (asked > policy):
            return policy, "loosen"
        # keep the policy's number type (the gate casts anyway)
        return (type(policy)(asked) if float(type(policy)(asked)) == float(asked) else asked), None
    if rule == "superset":
        if not _strs(asked):
            return policy, "invalid"
        value = list(policy) + [x for x in dict.fromkeys(asked) if x not in policy]
        return value, ("loosen" if any(x not in asked for x in policy) else None)
    if rule == "subset":
        if not _strs(asked):
            return policy, "invalid"
        value = [x for x in policy if x in asked]
        return value, ("loosen" if any(x not in policy for x in asked) else None)
    if rule == "true_only":
        if not isinstance(asked, bool):
            return policy, "invalid"
        if policy and not asked:
            return policy, "loosen"
        return bool(policy or asked), None
    if rule == "exact":
        return policy, (None if _same(policy, asked) else "locked")
    raise GuiError("POLICY_INVALID", f"Luật không hợp lệ: {rule}")


@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> Policy:
    raw = Path(path).read_bytes()
    return Policy(io.read_json(Path(path)), io.sha256_bytes(raw))


def load(path: Path | None = None) -> Policy:
    p = Path(path or POLICY_FILE)
    if not p.is_file():
        raise GuiError("POLICY_MISSING", f"Thiếu file policy: {p}")
    return _load(str(p), p.stat().st_mtime)


def effective_params(gate: str, tighten: dict | None = None, facts: dict | None = None) -> Effective:
    return load().effective_params(gate, tighten, facts)
