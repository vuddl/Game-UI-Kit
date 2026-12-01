"""Validate a saved built-in image_gen request locally; never generate or call an API."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from PIL import Image


def validate(request, base: Path, max_references=5):
    if not isinstance(request, dict):
        raise ValueError("Request must be a JSON object.")
    supported = {"prompt", "referenced_image_paths", "transparent_background"}
    if request.keys() - supported:
        raise ValueError(f"Unsupported arguments: {', '.join(sorted(request.keys() - supported))}")
    if not isinstance(request.get("prompt"), str) or not request["prompt"].strip():
        raise ValueError("prompt must contain the complete generation/edit instructions.")
    if "transparent_background" in request and type(request["transparent_background"]) is not bool:
        raise ValueError("transparent_background must be true or false.")
    if type(max_references) is not int or max_references < 1:
        raise ValueError("Reference limit must be a positive integer.")
    refs = request.get("referenced_image_paths", [])
    if not isinstance(refs, list) or any(not isinstance(p, str) or not p.strip() for p in refs):
        raise ValueError("referenced_image_paths must be a list of non-empty local paths.")
    if len(refs) > max_references:
        raise ValueError(f"{len(refs)} references exceed the tool limit of {max_references}. "
                         "Select by reference role or prepare a labeled board; update ImageN roles in prompt. "
                         "No references were silently removed.")
    arguments = dict(request)
    paths = []
    for ref in refs:
        path = (base / ref).resolve()
        with Image.open(path) as image:
            image.verify()
        paths.append(str(path))
    if "referenced_image_paths" in arguments:
        if paths:
            arguments["referenced_image_paths"] = paths
        else:
            del arguments["referenced_image_paths"]
    return arguments


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path, help="Saved tool arguments; relative images resolve beside this JSON")
    parser.add_argument("--max-references", type=int, default=5, help="Limit verified against the available tool")
    args = parser.parse_args()
    try:
        request = json.loads(args.request.read_text(encoding="utf-8-sig"))
        arguments = validate(request, args.request.resolve().parent, args.max_references)
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": "READY", "arguments": arguments}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
