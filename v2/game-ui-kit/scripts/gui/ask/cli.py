"""Entry of the detached form / review server process. Internal: the main CLI
(`gui.py ask open`, `gui.py review open --stage`) starts it; nobody else should.

    py -3 -m gui.ask serve form  <form name>   --kit <kit> [--keep s] [--page-id id] [--no-browser]
    py -3 -m gui.ask serve stage <review stage> --kit <kit> ...
    py -3 -m gui.ask serve review <spec file>  --kit <kit> ...   (internal tests only, see server.make_page)

Blocking. Prints one JSON line when the page ends.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    from . import server

    p = argparse.ArgumentParser(prog="gui.ask", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("serve")
    sp.add_argument("mode", choices=["form", "stage", "review"])
    sp.add_argument("arg")
    sp.add_argument("--kit", required=True)
    sp.add_argument("--keep", type=int, default=86400, help="seconds the page stays open")
    sp.add_argument("--no-browser", action="store_true")
    sp.add_argument("--page-id")
    args = p.parse_args(argv)
    kit = Path(args.kit)
    import os

    token = os.environ.pop(server.TOKEN_ENV, None) or None      # set by open_detached, never on the command line
    secret = os.environ.pop(server.SECRET_ENV, None) or None
    try:
        page = server.make_page(kit.resolve(), args.mode, args.arg)
        out = server.serve(kit, page, keep=args.keep, browser=not args.no_browser, page_id=args.page_id,
                           token=token, secret=secret)
        code = 0 if out["status"] == "SUBMITTED" else 3
    except Exception as exc:
        code, out = 1, {"status": "ERROR", "message": f"{type(exc).__name__}: {exc}"}
    data = (json.dumps(out, ensure_ascii=False) + chr(10)).encode("utf-8")   # UTF-8 whatever the console is
    sys.stdout.flush()
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
