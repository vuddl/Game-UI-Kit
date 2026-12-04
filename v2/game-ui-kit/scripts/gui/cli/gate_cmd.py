"""gate list | run — diagnosis only; results are never written to the state.

`gate run` goes through runner.run_gate: params come from the policy and
`--tighten k=v` can only tighten them. Facts are read from the kit by the
gates themselves; there is no free --params.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..kit.errors import EXIT_GATE, EXIT_OK, GuiError


def register(groups, common) -> None:
    g = groups.add_parser("gate", help="chạy cổng kiểm tra để chẩn đoán")
    sub = g.add_subparsers(dest="command", required=True, parser_class=type(g))
    p = sub.add_parser("list", help="liệt kê gate và số ngưỡng trong policy")
    p.set_defaults(handler=list_)
    p = sub.add_parser("run", help="chạy một gate với ngưỡng của policy")
    common(p)
    p.add_argument("name")
    p.add_argument("--input", action="append", default=[],
                   help="file/thư mục đầu vào (mặc định: kit); lặp lại cho cặp ảnh hoặc tập ảnh")
    p.add_argument("--kind", help="kit | png | png_set | pair | psd | json")
    p.add_argument("--tighten", action="append", default=[], metavar="K=V", help="siết một ngưỡng (JSON hoặc chuỗi)")
    p.add_argument("--full", action="store_true", help="in cả details của gate")
    p.set_defaults(handler=run)


def list_(args):
    from .. import gates
    from ..policy import policy as P

    pol = P.load()
    rows = [{"gate": n, "thresholds": sum(1 for e in pol.entries(n).values() if "value" in e)
             if pol.knows(n) else None, "in_policy": pol.knows(n)} for n in gates.names()]
    return {"ok": True, "gates": rows, "policy": {"version": pol.version, "sha256": pol.sha256}}, EXIT_OK


def _value(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return text


def run(args):
    from ..runner.run_gate import run_gate

    tighten = {}
    for item in args.tighten:
        key, sep, raw = item.partition("=")
        if not sep or not key:
            raise GuiError("USAGE", f"--tighten cần dạng k=v: {item}")
        tighten[key] = _value(raw)
    if args.input:
        inputs = [Path(p) for p in args.input]
        path = inputs if len(inputs) > 1 else inputs[0]
    else:
        from . import open_kit
        path = open_kit(args).root
    spec = {"path": path}
    if args.kind:
        spec["kind"] = args.kind
    r = run_gate(args.name, spec, tighten)
    payload = {"ok": r.ok, "gate": r.gate, "codes": r.codes, "rejected": r.rejected,
               "policy_sha256": r.policy_sha256, "diagnostic": True,
               "message": "Gate đạt." if r.ok else "Gate chặn: " + ", ".join(r.codes)}
    if args.full or not r.ok:
        payload["details"] = r.details
    if not r.ok:
        payload["fix"] = "Sửa file theo codes rồi chạy lại; kết quả lệnh này không ghi vào state."
    return payload, EXIT_OK if r.ok else EXIT_GATE
