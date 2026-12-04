"""Stand-alone entry for the form / review server, until the main CLI wires it:

    py -3 -m gui.ask open <form> --kit <kit> [--no-browser] [--keep 86400]
    py -3 -m gui.ask review --spec <page.json> --kit <kit> [--no-browser]
    py -3 -m gui.ask wait --kit <kit> [--timeout 30]
    py -3 -m gui.ask cancel --kit <kit> --evidence "lời người dùng"
    py -3 -m gui.ask verify --kit <kit>
    py -3 -m gui.ask serve form|review <arg> --kit <kit>      (the detached child; blocking)

Run from <skill>/scripts (or with it on PYTHONPATH). Prints one JSON line.
Exit codes: 0 done, 1 bad use, 3 waiting for the user.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    from . import approvals, server

    p = argparse.ArgumentParser(prog="gui.ask", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, serve_opts=False):
        sp.add_argument("--kit", required=True)
        if serve_opts:
            sp.add_argument("--keep", type=int, default=86400, help="seconds the page stays open")
            sp.add_argument("--no-browser", action="store_true")

    sp = sub.add_parser("open"); sp.add_argument("form"); common(sp, True)
    sp = sub.add_parser("review"); sp.add_argument("--spec", required=True); common(sp, True)
    sp = sub.add_parser("serve"); sp.add_argument("mode", choices=["form", "review"]); sp.add_argument("arg")
    common(sp, True); sp.add_argument("--page-id")
    sp = sub.add_parser("wait"); common(sp); sp.add_argument("--timeout", type=float, default=30)
    sp = sub.add_parser("cancel"); common(sp); sp.add_argument("--evidence", required=True)
    sp = sub.add_parser("verify"); common(sp)
    args = p.parse_args(argv)
    kit = Path(args.kit)
    if not kit.is_dir():
        code, out = 1, {"status": "ERROR", "message": f"kit folder not found: {kit}"}
    elif args.cmd == "open":
        code, out = server.open_detached(kit, "form", args.form, keep=args.keep, browser=not args.no_browser)
    elif args.cmd == "review":
        code, out = server.open_detached(kit, "review", str(Path(args.spec).resolve()), keep=args.keep,
                                         browser=not args.no_browser)
    elif args.cmd == "serve":
        try:
            page = server.make_page(kit.resolve(), args.mode, args.arg)
            out = server.serve(kit, page, keep=args.keep, browser=not args.no_browser, page_id=args.page_id)
            code = 0 if out["status"] == "SUBMITTED" else 3
        except Exception as exc:
            code, out = 1, {"status": "ERROR", "message": f"{type(exc).__name__}: {exc}"}
    elif args.cmd == "wait":
        code, out = server.wait(kit, args.timeout)
    elif args.cmd == "cancel":
        code, out = server.cancel(kit, args.evidence)
    else:
        v = approvals.verify_ledger(kit)
        eff = approvals.effective(kit) if v["ok"] else {"records": {}}
        out = {"status": "OK" if v["ok"] else "INVALID", "codes": v["codes"], "errors": v["errors"],
               "lines": v["count"],
               "in_force": [{"id": r["id"], "kind": r["kind"], "subject": r["subject"]["id"],
                             "value": r["answer"]["value"], "at": r["at"]} for r in eff["records"].values()]}
        code = 0 if v["ok"] else 2
    data = (json.dumps(out, ensure_ascii=False) + chr(10)).encode("utf-8")   # UTF-8 whatever the console is
    sys.stdout.flush()
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
