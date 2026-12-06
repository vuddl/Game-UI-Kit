"""CLI dispatch: parse, call one handler, print ONE JSON line, return the exit code.

Handlers live in one module per command group and return (payload, exit_code).
There is no `approve` command, no command that writes a report, and no free
`--params` (design 4.1).
"""

from __future__ import annotations

import argparse
import json
import sys

from ..kit.errors import EXIT_OK, EXIT_USAGE, GuiError

COMMANDS = ("setup", "wireframe", "mockup", "export")


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # argparse would print usage to stderr and exit 2
        raise GuiError("USAGE", f"Sai cách dùng: {message}", EXIT_USAGE, usage=self.format_usage().strip())


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--kit", help="đường dẫn kit; bỏ trống thì tìm theo project nguồn của thư mục làm việc")
    p.add_argument("--task", help=argparse.SUPPRESS)   # role `task` (phiên con); set by `task` commands


def build_parser() -> argparse.ArgumentParser:
    from . import ask_cmd, gate_cmd, info, kit_cmd, psd_cmd, question_cmd, reset, run_cmd

    parser = _Parser(prog="gui.py", description="game-ui-kit v2")
    groups = parser.add_subparsers(dest="group", required=True, parser_class=_Parser)
    kit_cmd.register(groups, _common)
    run_cmd.register(groups, _common, COMMANDS)
    ask_cmd.register(groups, _common)
    question_cmd.register(groups, _common)
    gate_cmd.register(groups, _common)
    info.register(groups, _common)
    reset.register(groups, _common)
    psd_cmd.register(groups, _common)
    return parser


def run(argv: list[str]) -> tuple[dict, int]:
    try:
        args = build_parser().parse_args(argv)
        payload, code = args.handler(args)
        return payload, code
    except GuiError as exc:
        return exc.payload(), exc.exit_code
    except SystemExit as exc:           # --help
        return {"ok": exc.code in (0, None), "code": "HELP"}, EXIT_OK if exc.code in (0, None) else EXIT_USAGE
    except Exception as exc:            # fail closed: a crash is never a success
        return {"ok": False, "code": "INTERNAL_ERROR",
                "message": f"Lỗi nội bộ: {type(exc).__name__}: {exc}"}, EXIT_USAGE


def main(argv: list[str] | None = None) -> int:
    # UTF-8 before anything prints: `--help` text is Vietnamese and a Windows
    # console defaults to cp1252, which cannot encode it.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")   # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    payload, code = run(list(sys.argv[1:] if argv is None else argv))
    line = json.dumps(payload, ensure_ascii=False, default=str)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()
    return code


def open_kit(args):
    """Resolve the kit of this call (design 3.1) with the role of the call."""
    from ..kit import registry

    task = getattr(args, "task", None)
    return registry.resolve(getattr(args, "kit", None), role="task" if task else "main", task_id=task)
