#!/usr/bin/env python3
"""Ask the user a form in their browser, served from localhost, and save the answers in the kit.

    ask.py <form> <kit> --out briefs/<name>.json     open the form and wait for the answer
    ask.py <kit> --wait                              wait again, or collect an answer already given

The form server runs on its own, so it survives the calling command being cut off or the
turn ending, and keeps the answer until --wait collects it.

<form> is a file in the skill's forms/ folder: setup, wireframe, full, mockup, revise or export.
The revise form offers the images in preview/<--kind>/ of the --screens given.
For --kind concepts, pass one or more draft image stems in --screens to revise those concepts.
Prints a JSON line with the answers when the user submits. Attached files go to <kit>/inputs/.
Nothing else is written: no copy of the form, no logs. Files in inputs/ that no answer file
under <kit>/briefs/ refers to any more are deleted after every form.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import unicodedata
import webbrowser
import zipfile
import workflow
import archives
import urllib.request
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from photoshop import discover_photoshop, inspect_photoshop, prepare_script_preferences

SKILL = Path(__file__).resolve().parent.parent
FORMS = SKILL / "forms"
CATALOG = SKILL / "references" / "catalog.md"
FORM_SUGGESTIONS = SKILL / "references" / "form_suggestions.json"
FORM_HISTORY = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "game-ui-kit" / "form-history.sqlite3"
ALLOWED = {".png", ".jpg", ".jpeg", ".webp", ".psd", ".zip", ".rar"}
FROM_ZIP = {".png", ".jpg", ".jpeg", ".webp", ".psd"}
MAX_FILE = 300 * 1024 * 1024
MAX_UNZIPPED = 1024 * 1024 * 1024
MAX_MEMBERS = 3000
SERVE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}


def slug(text: str) -> str:
    text = unicodedata.normalize("NFD", text or "").replace("đ", "d").replace("Đ", "D")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_") or "item"


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# ---------- option lists ----------

def catalog_rows(heading: str) -> list[dict]:
    """Rows of a catalog table. The form shows the Vietnamese "Mô tả trên form" column and the reference games."""
    text = CATALOG.read_text(encoding="utf-8")
    part = text.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]
    rows, header = [], []
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "#":
            header = cells
        elif len(cells) >= 3 and cells[0].isdigit():
            row = dict(zip(header, cells))
            hint = row.get("Mô tả trên form") or cells[2]
            games = row.get("Reference games")
            rows.append({"value": slug(cells[1]), "label": cells[1], "hint": f"{hint} Ví dụ: {games}." if games else hint})
    return rows


def catalog_screens() -> list[dict]:
    text = CATALOG.read_text(encoding="utf-8").split("## Screens", 1)[1]
    options = []
    for line in text.splitlines():
        match = re.match(r"\s*-\s*\*\*(.+?):\*\*\s*(.+)", line)
        if match:
            for name in match.group(2).split(","):
                name = name.strip()
                if name:
                    options.append({"value": slug(name), "label": name, "group": match.group(1)})
    return options


VARIANT = re.compile(r"^(.*)__v(\d+)$")


def kit_layouts(kit: Path) -> list[str]:
    folder = kit / "mockups"
    if not folder.exists():
        return []
    return sorted(p.stem for p in folder.glob("*.json") if p.stem not in ("chosen", "confirmed"))


def screen_of(stem: str) -> str:
    match = VARIANT.match(stem)
    return match.group(1) if match else stem


def kit_screens(kit: Path) -> list[dict]:
    seen, options = set(), []
    for stem in kit_layouts(kit):
        screen = screen_of(stem)
        if screen not in seen:
            seen.add(screen)
            options.append({"value": screen, "label": screen.replace("_", " ").title(), "group": "Đã có trong kit"})
    return options


def screen_label(kit: Path, screen: str) -> str:
    """The name the user gave a screen in a form, else one made from its id."""
    for folder in ("wireframe", "mockup"):
        briefs = kit / "briefs" / folder
        for path in sorted(briefs.glob("*.json")) if briefs.exists() else []:
            record = read_json(path) or {}
            if record.get("screen") == screen and record.get("screen_label"):
                return record["screen_label"]
            for entry in record.get("screens") or []:
                if entry.get("screen") == screen and entry.get("label"):
                    return entry["label"]
    return screen.replace("_", " ").title()


def kit_previews(kit: Path, kind: str, screens: list[str]) -> list[dict]:
    """The rendered versions of the given screens, for the revise form, each with its image."""
    if kind == "concepts":
        folder = kit / "style" / "concepts"
        return [{"value": image.stem, "label": ("Demo đang chỉnh" if len(screens) == 1 else screen_label(kit, image.stem.split("__concept_", 1)[0])), "image": image.relative_to(kit).as_posix()}
                for image in folder.glob("*.png") if image.stem in screens and image.is_file()]
    folder = kit / "preview" / kind
    options = []
    for stem in kit_layouts(kit):
        if screens and screen_of(stem) not in screens:
            continue
        image = folder / f"{stem}.png"
        if not image.exists():
            continue
        match = VARIANT.match(stem)
        label = f"{screen_label(kit, screen_of(stem))}, bản {match.group(2) if match else 1}"
        options.append({"value": stem, "label": label, "image": image.relative_to(kit).as_posix()})
    return options


def kit_mockups(kit: Path) -> list[dict]:
    options = []
    for stem in kit_layouts(kit):
        match = VARIANT.match(stem)
        label = f"{screen_of(stem).replace('_', ' ').title()}, option {match.group(2) if match else 1}"
        image = f"preview/mockups/{stem}.png"
        options.append({"value": stem, "label": label, "image": image if (kit / image).exists() else None})
    return options


PREVIEW = {"kind": "mockups", "screens": []}  # set from --kind and --screens, for kit:previews


def options_for(source: str, kit: Path) -> list[dict]:
    actual = workflow.project_screens(kit)
    if actual and any(part in ("kit:screens", "catalog:screens") for part in source.split("+")):
        return actual
    options, seen = [], set()
    for part in source.split("+"):
        if part == "catalog:game_types":
            found = catalog_rows("Game types")
        elif part == "catalog:art_styles":
            found = catalog_rows("Art styles")
        elif part == "catalog:screens":
            found = catalog_screens()
        elif part == "kit:screens":
            found = kit_screens(kit)
        elif part == "kit:mockups":
            found = kit_mockups(kit)
        elif part == "kit:previews":
            found = kit_previews(kit, PREVIEW["kind"], PREVIEW["screens"])
        elif part == "host:photoshop":
            found = [{"value": item["path"], "label": f'{item["label"]} · {item["version"]}',
                      "hint": item["path"]} for item in discover_photoshop()]
        else:
            raise SystemExit(f"Unknown options_from: {part}")
        for option in found:
            if option["value"] not in seen:
                seen.add(option["value"])
                options.append(option)
    return options


def setup_size(kit: Path):
    setup = read_json(kit / "briefs" / "setup.json") or {}
    return setup.get("size"), setup.get("orientation")


def project_ad_choices(kit: Path) -> list[str]:
    ads = (read_json(kit / "briefs/setup.json", {}) or {}).get("ads", {})
    choices = [kind for kind in ("mrec", "banner") if ads.get(kind)]
    return ["none", *choices, *(["both"] if len(choices) == 2 else [])] if choices else []


def wireframe_prefill(kit: Path) -> dict:
    screens = {}
    files = (kit / "briefs/wireframe").glob("*.json")
    for path in sorted(files, key=lambda item: item.stat().st_mtime_ns):
        brief = read_json(path, {}) or {}
        if brief.get("screen"):
            note = (brief.get("answers", {}).get("function") or {}).get("value", "")
            rows = [dict(brief, note=note)]
        else:
            rows = brief.get("screens") or []
        for row in rows:
            if row.get("screen"):
                screens[row["screen"]] = {key: row[key] for key in ("note", "ads") if key in row}
    return screens


def screen_ads(kit: Path, entry: dict, inherited: dict | None = None) -> dict:
    choices = project_ad_choices(kit)
    if not choices:
        return {}
    settings = entry.get("ads", (inherited or {}).get("ads")) or {}
    placement = settings.get("placement")
    if placement not in choices:
        raise ValueError("Chọn quảng cáo cho từng màn.")
    result = {"placement": placement}
    if placement in ("banner", "both"):
        edge = settings.get("banner_edge", "bottom")
        if edge not in ("top", "bottom"):
            raise ValueError("Chọn vị trí banner Trên hoặc Dưới.")
        result["banner_edge"] = edge
    return {"ads": result}


def build_context(kit: Path) -> dict:
    size, orientation = setup_size(kit)
    context = {"kit": kit.resolve().name, "kit_path": str(kit.resolve()), "has_layouts": bool(kit_layouts(kit))}
    config = workflow.configuration(kit)
    context["ad_choices"] = project_ad_choices(kit)
    context["input_mode"] = config.get("input_mode", "idea")
    context["has_project_screens"] = bool(workflow.project_screens(kit))
    context["command"] = (read_json(kit / ".gui" / "state.json") or {}).get("current")
    if orientation:
        context["orientation"] = orientation
        context["summary"] = f"Setup: {orientation}, {size[0]} × {size[1]}" if size else f"Setup: {orientation}"
    return context


def prototype_prefill(kit: Path, project_path: str = "") -> dict:
    """Read inspected facts/saved setup; never guess genre from a project name."""
    configured = workflow.configuration(kit).get("project_path", "")
    survey = read_json(kit / "briefs/prototype_facts.json", {}) or {}
    project_path = project_path.strip().strip('"') or configured or survey.get("project_path", "")
    project = Path(project_path).expanduser().resolve() if project_path else None
    sources = []
    if project:
        registered = workflow.resolve_project(project)
        if registered:
            sources.append(Path(registered["kit"]))
        if configured and workflow.project_key(project) == workflow.project_key(configured):
            sources.append(kit)
        active = project / "ui_art/.active"
        if active.is_file():
            active_kit = (project / "ui_art" / active.read_text(encoding="utf-8").strip()).resolve()
            if active_kit.is_relative_to((project / "ui_art").resolve()):
                sources.append(active_kit)
    else:
        sources.append(kit)
    facts = {}
    # Fresh survey facts take precedence over prior setup, and must identify their project.
    if survey.get("project_path") and project and workflow.project_key(survey["project_path"]) == workflow.project_key(project):
        facts.update(survey)
    for source in sources:
        for key, value in (read_json(source / "briefs/setup.json", {}) or {}).items():
            facts.setdefault(key, value)
    settings = project / "ProjectSettings/ProjectSettings.asset" if project else None
    if not facts.get("size") and settings and settings.is_file():
        text = settings.read_text(encoding="utf-8", errors="replace")
        def setting(key):
            match = re.search(r"^\s*" + key + r":\s*(\d+)\s*$", text, re.M)
            return int(match[1]) if match else 0
        width, height = setting("defaultScreenWidth"), setting("defaultScreenHeight")
        if width and height:
            facts["size"] = [width, height]
    result = {}
    size = facts.get("size")
    if isinstance(size, list) and len(size) == 2 and all(isinstance(n, int) and n > 0 for n in size):
        choice = {(1080, 1920): "portrait", (1920, 1080): "landscape"}.get(tuple(size), "custom")
        value = {"choice": choice, "label": {"portrait": "Dọc", "landscape": "Ngang", "custom": "Tự nhập kích thước"}[choice]}
        if choice == "custom":
            value["fields"] = dict(width=size[0], height=size[1])
        result["orientation"] = {"value": value}
    elif facts.get("orientation") in ("portrait", "landscape"):
        choice = facts["orientation"]
        result["orientation"] = {"value": {"choice": choice, "label": "Dọc" if choice == "portrait" else "Ngang"}}
    genre = facts.get("game_type")
    if genre:
        options = options_for("catalog:game_types", kit)
        option = next((o for o in options if slug(o["label"]) == slug(genre) or o["value"] == genre), None)
        value = {"choice": option["value"] if option else "other", "label": option["label"] if option else genre}
        if facts.get("game_type_description"):
            value["note"] = facts["game_type_description"]
        result["game_type"] = {"value": value}
    if facts.get("gameplay"):
        result["gameplay"] = {"value": facts["gameplay"]}
    missing = [label for key, label in (("orientation", "kích thước/hướng màn"), ("game_type", "thể loại game")) if key not in result]
    return {"prefill": result, "message": "Chưa xác định được " + ", ".join(missing) + "; bạn có thể bổ sung hoặc sửa trực tiếp." if missing else "Đã điền thông tin từ prototype. Bạn có thể sửa trực tiếp."}


def prototype_captures(kit: Path) -> list[dict]:
    catalog = read_json(kit / "briefs/project_screens.json", {}) or {}
    rows = catalog if isinstance(catalog, list) else catalog.get("screens", [])
    sources = []
    for row in rows:
        screen_id = row.get("screen") or row.get("id")
        for case in row.get("cases", []):
            relative = case.get("path") or case.get("image")
            if relative and (kit / relative).is_file():
                sources.append({"path": relative, "name": Path(relative).name,
                                "screen": row.get("label") or row.get("name") or screen_id,
                                "screen_id": screen_id,
                                "note": "Screenshot prototype — tham chiếu chức năng"})
    return sources


def defaults_for(source: str, kit: Path):
    if source == "kit:wireframes":
        folder = kit / "preview" / "wireframes"
        files = sorted(folder.glob("*.png")) if folder.exists() else []
        # A screen whose wireframe variant was chosen offers only that variant.
        chosen = read_json(kit / "mockups" / "chosen.json", {}) or {}
        files = [p for p in files if screen_of(p.stem) not in chosen or chosen[screen_of(p.stem)] == p.stem]
        if files:
            return [{"path": p.relative_to(kit).as_posix(), "name": p.name,
                     "screen": screen_label(kit, screen_of(p.stem)), "note": "",
                     "screen_id": screen_of(p.stem)} for p in files]
        if workflow.configuration(kit).get("input_mode") == "prototype":
            return prototype_captures(kit)
        return []
    raise SystemExit(f"Unknown default_from: {source}")


def load_form(name: str, kit: Path) -> dict:
    path = FORMS / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"No form {name}. Forms: {sorted(p.stem for p in FORMS.glob('*.json'))}")
    form = read_json(path)
    if any("kit:screens" in str(q.get("options_from", "")) or "catalog:screens" in str(q.get("options_from", ""))
           for q in form["questions"]):
        # A screen picture in captures/ that the list does not know yet is added before the form opens.
        form["added_screens"] = workflow.reconcile_captures(kit)
    if name in ("setup", "wireframe", "mockup", "full"):
        form["description_suggestions"] = read_json(FORM_SUGGESTIONS, {})
        form["personal_suggestions"] = personal_suggestions(name, kit, form["description_suggestions"])
    if name == "mockup" or (name == "full" and build_context(kit)["command"] == "mockup"):
        form["screen_prefill"] = wireframe_prefill(kit)
    for question in form["questions"]:
        if (name, question["id"]) in {("wireframe", "screen"), ("full", "screens"),
                                       ("mockup", "prototype_screens")}:
            question["screen_details"] = True
    if name == "full":
        if build_context(kit)["command"] == "wireframe":
            form["title"] = "Tạo nhiều màn wireframe"
            form["intro"] = "Các màn dùng kích thước và hướng màn từ $setup. Có thể làm nhiều màn ngay từ đầu."
        else:
            form["title"] = "Làm tiếp demo các màn"
            form["intro"] = "Các demo được gen từ ảnh tham chiếu đã chốt, kế thừa style, hướng dẫn background và số option đã chọn. Chọn màn thực tế của dự án khi đã có danh mục. Chưa xuất file bàn giao ở bước này."
    if name == "mockup" and build_context(kit)["input_mode"] == "prototype":
        source = next(q for q in form["questions"] if q["id"] == "wireframe")
        source.update(title="Nguồn màn từ prototype / wireframe", required=False,
                      show_if_selected="prototype_screens",
                      hint="Các màn đã khảo sát được điền sẵn. Screenshot là tham chiếu chức năng; có thể chỉnh bố cục khi làm demo, không bắt buộc wireframe riêng.")
        picker = next(q for q in form["questions"] if q["id"] == "prototype_screens")
        form["questions"].remove(picker)
        form["questions"].insert(0, picker)
    for question in form["questions"]:
        if "options_from" in question:
            source = question.pop("options_from")
            if "kit:screens" in source or "catalog:screens" in source:
                question["options_live"] = source  # the open form asks /options again for this list
                question["options_static"] = list(question.get("options", []))
            try:
                question["options"] = question.get("options", []) + options_for(source, kit)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                if source != "host:photoshop":
                    raise
                question["options"] = []
                question["hint"] = "Không đọc được danh sách Photoshop. Nhập đường dẫn Photoshop.exe ở lựa chọn bên dưới."
            if source == "host:photoshop" and not question["options"]:
                question["hint"] += " Chưa tìm thấy bản Photoshop nào; nếu chưa cài, bỏ các mục PSD và chọn Bộ UI kit và ảnh demo (PNG) hoặc JSON Unity."
        for field in question.get("file_fields") or []:
            if "suggestions_from" in field:
                field["suggestions"] = [o["label"] for o in options_for(field.pop("suggestions_from"), kit)]
    if name == "revise" and PREVIEW["kind"] == "concepts":
        versions = next(q for q in form["questions"] if q["id"] == "versions")
        versions.update(title="Bạn muốn chỉnh gì ở demo?", hint="Ghi rõ phần cần đổi cho từng màn. Có thể đính kèm ảnh minh họa.")
        form.update(title="Sửa demo", intro="Bấm Hoàn thành để sửa phần được yêu cầu bằng ảnh tham chiếu đã chốt, giữ nhận diện và chi tiết của các component dùng lại. Chưa xuất file bàn giao.",
                    questions=[versions] if len(PREVIEW["screens"]) == 1 else form["questions"])
    if name == "export" and not kit_layouts(kit):
        source = next(q for q in form["questions"] if q["id"] == "source")
        source["options"] = [o for o in source["options"] if o["value"] != "existing"]
        source["hidden"] = True
        source["fixed_value"] = {"choice": "provided", "label": source["options"][0]["label"]}
    return form


# ---------- answers ----------

def answer_paths(kit: Path) -> list[Path]:
    briefs = kit / "briefs"
    return sorted(briefs.rglob("*.json")) if briefs.exists() else []


def remember_kit(kit: Path) -> None:
    """Index a kit after submission. The descriptions stay in its briefs."""
    try:
        FORM_HISTORY.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(FORM_HISTORY, timeout=0.5)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS kits (path TEXT PRIMARY KEY, used_at INTEGER NOT NULL)")
            db.execute("INSERT INTO kits VALUES (?, ?) ON CONFLICT(path) DO UPDATE SET used_at = excluded.used_at",
                       (str(kit.resolve()), time.time_ns()))
    except (OSError, sqlite3.Error):
        return


def history_kits(kit: Path) -> list[Path]:
    previous = []
    if FORM_HISTORY.is_file():
        try:
            with closing(sqlite3.connect(FORM_HISTORY, timeout=0.5)) as db:
                previous = [Path(path) for path, in db.execute("SELECT path FROM kits ORDER BY used_at DESC LIMIT 30")]
        except sqlite3.Error:
            pass
    return list(dict.fromkeys([kit.resolve(), *previous]))


def brief_descriptions(brief: dict):
    """Yield a suggestion source, context, area and text from a submitted brief."""
    answers = brief.get("answers") or {}
    kind = brief.get("form")
    if kind == "setup" and brief.get("game_type"):
        for text in (brief.get("gameplay"), brief.get("game_type_description")):
            yield "game_types", slug(brief["game_type"]), "", text
    if kind == "wireframe" and brief.get("screen"):
        screen = brief["screen"]
        yield "screens", screen, "", (answers.get("function") or {}).get("value")
        areas = (answers.get("areas") or {}).get("value") or {}
        for area, text in areas.items():
            yield "screens", screen, area, text
    if kind in ("mockup", "full"):
        for screen in brief.get("screens") or []:
            if screen.get("screen"):
                yield "screens", screen["screen"], "", screen.get("note")
    if kind == "mockup":
        style = (answers.get("ui_style") or {}).get("value") or {}
        style_name = style.get("label") if style.get("choice") == "other" else style.get("choice")
        context = slug(style_name) if style_name else ""
        for text in ((answers.get("style_note") or {}).get("value"), brief.get("ui_style_description")):
            yield "art_styles", context, "", text


def normalized_note(text: str) -> str:
    return " ".join(text.casefold().split())


def personal_suggestions(form: str, kit: Path, catalog: dict) -> dict:
    setup_path = Path("briefs/setup.json")
    current_genre = (read_json(kit / setup_path) or {}).get("game_type")
    if form != "setup" and not current_genre:
        return {}
    stock = {normalized_note(item["text"]) for group in ("game_types", "art_styles") for item in catalog.get(group, [])}
    for screen in catalog.get("screens", []):
        for region in screen["regions"]:
            stock.update((normalized_note(region["text"]), normalized_note(f"{region['label']}: {region['text']}")))

    groups = defaultdict(dict)
    for previous in history_kits(kit):
        setup = read_json(previous / setup_path) or {}
        genre = setup.get("game_type")
        if not genre or (form != "setup" and slug(genre) != slug(current_genre)):
            continue
        if form == "setup":
            briefs = [setup]
        else:
            briefs = [read_json(path) or {} for folder in ("wireframe", "mockup")
                      for path in (previous / "briefs" / folder).glob("*.json")]
        for brief in briefs:
            if not isinstance(brief, dict) or not brief.get("submitted"):
                continue
            for source, context, area, value in brief_descriptions(brief):
                if not isinstance(value, str):
                    continue
                text = re.sub(r"https?://\S+", "", value).strip()
                key = normalized_note(text)
                if not key or key in stock or all(normalized_note(line) in stock for line in text.splitlines() if line.strip()):
                    continue
                examples = groups[source, context, area]
                entry = examples.setdefault(key, {"text": text, "kits": set(), "latest": ""})
                entry["kits"].add(previous)
                entry["latest"] = max(entry["latest"], brief["submitted"])

    result = {}
    for (source, context, area), examples in groups.items():
        ranked = sorted(examples.values(), key=lambda item: (len(item["kits"]), item["latest"]), reverse=True)
        result.setdefault(source, {}).setdefault(context, {})[area] = [
            {"label": f"Mẫu bạn đã dùng · {len(item['kits'])} bộ UI", "text": item["text"]}
            for item in ranked[:4]
        ]
    return result


def referenced_files(value, found: set[str]) -> None:
    if isinstance(value, dict):
        path = value.get("path")
        if isinstance(path, str):
            found.add(path.replace("\\", "/"))
        for item in value.values():
            referenced_files(item, found)
    elif isinstance(value, list):
        for item in value:
            referenced_files(item, found)


def clean_inputs(kit: Path) -> int:
    """Delete files in inputs/ that no answer file refers to, and empty folders."""
    inputs = kit / "inputs"
    if not inputs.exists():
        return 0
    used: set[str] = set()
    for path in answer_paths(kit):
        referenced_files(read_json(path, {}), used)
    for path in (kit / ".gui/drafts").glob("*.json"):
        referenced_files(read_json(path, {}), used)
    removed = 0
    for path in sorted(inputs.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        rel = path.relative_to(kit).as_posix()
        if path.is_file() and rel not in used:
            path.unlink()
            removed += 1
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    if inputs.exists() and not any(inputs.iterdir()):
        inputs.rmdir()
    return removed


def wireframe_source(source: dict) -> dict:
    label = (source.get("screen") or "").strip()
    screen = {"screen": source.get("screen_id") or (slug(label) if label else ""), "label": label, "note": (source.get("note") or "").strip()}
    if "url" not in source:
        screen["file"] = source.get("path")
        return screen

    link = source["url"].strip() if isinstance(source["url"], str) else ""
    error = "Liên kết wireframe phải là URL hợp lệ bắt đầu bằng https:// hoặc http://."
    if not re.match(r"^https?://[^/\\?#\s]+", link, re.IGNORECASE) or re.search(r"[\s\\\x00-\x1f\x7f]", link):
        raise ValueError(error)
    try:
        url = urlparse(link)
        if not url.hostname or url.username is not None or url.password is not None:
            raise ValueError(error)
        _ = url.port
    except ValueError as exc:
        raise ValueError(error) from exc
    screen["url"] = link
    return screen


def apply_answers(form_id: str, kit: Path, answers: dict) -> dict:
    """Derive the fields the skill needs from the raw answers."""
    record = {"form": form_id, "submitted": datetime.now(timezone.utc).isoformat(timespec="seconds"), "answers": answers}
    if form_id == "full" and (answers.get("remove_screens") or {}).get("value"):
        names = [e.get("choice") for e in answers["remove_screens"]["value"] if isinstance(e, dict) and e.get("choice") != "other"]
        if names:
            workflow.exclude_screens(kit, names, "Bỏ khỏi danh sách trong form Làm tiếp demo các màn")
            record["excluded_screens"] = names
    if form_id == "setup":
        choice = (answers.get("orientation") or {}).get("value") or {}
        if choice.get("choice") == "custom":
            fields = choice.get("fields") or {}
            width, height = int(fields.get("width") or 0), int(fields.get("height") or 0)
            if width < 64 or height < 64:
                raise ValueError("Kích thước phải từ 64 px trở lên.")
            orientation = "portrait" if height > width else "landscape"
        elif choice.get("choice") == "landscape":
            width, height, orientation = 1920, 1080, "landscape"
        else:
            width, height, orientation = 1080, 1920, "portrait"
        record["size"], record["orientation"] = [width, height], orientation
        record["ads"] = {kind: (answers.get(f"{kind}_ads", {}).get("value") or {}).get("choice") == "yes"
                         for kind in ("mrec", "banner")}
        margin = int((answers.get("ui_margin", {}).get("value") or {}).get("choice", "40"))
        if margin not in (36, 40):
            raise ValueError("Chọn lề thiết kế 36 hoặc 40 px.")
        record["layout_guides"] = {"grid": 4, "margins": dict.fromkeys(("left", "top", "right", "bottom"), margin)}
        game = (answers.get("game_type") or {}).get("value") or {}
        record["game_type"] = game.get("label")
        if game.get("choice") == "other" and (game.get("note") or "").strip():
            record["game_type_description"] = game["note"].strip()
        record["gameplay"] = (answers.get("gameplay") or {}).get("value")
        mode = ((answers.get("input_mode") or {}).get("value") or {}).get("choice", "idea")
        config = {"input_mode": mode}
        for key in ("project_path", "figma_url", "approved_demo_folder", "exported_demo_folder"):
            raw = ((answers.get(key) or {}).get("value") or "").strip().strip('"')
            if raw:
                if key != "figma_url":
                    if not Path(raw).is_absolute():
                        raise ValueError("Dán đường dẫn đầy đủ trên máy cho project/folder, ví dụ D:\\MyGame\\demo; không dùng đường dẫn tương đối hoặc link web.")
                    raw = str(Path(raw).resolve())
                config[key] = raw
        if config.get("figma_url"):
            workflow.figma_key(config["figma_url"])
        if mode == "prototype":
            missing = [key for key in ("project_path", "figma_url", "approved_demo_folder", "exported_demo_folder") if not config.get(key)]
            if missing:
                raise ValueError("Điền project, một link Figma và hai folder có vai trò riêng trước khi tiếp tục.")
            if not Path(config["project_path"]).is_dir():
                raise ValueError("Đường dẫn project chưa tồn tại hoặc không truy cập được.")
        if config.get("approved_demo_folder") and config.get("exported_demo_folder"):
            first, second = Path(config["approved_demo_folder"]), Path(config["exported_demo_folder"])
            if first == second or first.is_relative_to(second) or second.is_relative_to(first):
                raise ValueError("Hai folder cần tách riêng, không trùng hoặc lồng nhau: demo chốt trong phiên và demo được xuất khi Export.")
        config["layout_workflow"] = ((answers.get("layout_workflow") or {}).get("value") or {}).get("choice", "during_mockup")
        record["project_workflow"] = config
    if form_id == "wireframe":
        screen = (answers.get("screen") or {}).get("value") or {}
        record["screen"] = screen.get("choice") if screen.get("choice") != "other" else slug(screen.get("label"))
        record["screen_label"] = screen.get("label")
        record.update(screen_ads(kit, screen))
    if form_id == "wireframe":
        record["options"] = int((answers.get("options") or {}).get("value") or 1)
    if form_id == "mockup":
        count = (answers.get("options") or {}).get("value", 1)
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 5:
            raise ValueError("Chọn từ 1 đến 5 option demo cho mỗi màn.")
        record["options"] = count
        sources = (answers.get("wireframe") or {}).get("value") or []
        prototype = workflow.configuration(kit).get("input_mode") == "prototype"
        if "wireframe" in answers and ((not sources and not prototype) or any(not ("url" in s or s.get("path")) for s in sources)):
            raise ValueError("Thêm ít nhất một tệp hoặc liên kết wireframe.")
        if prototype:
            capture_ids = {}
            for capture in prototype_captures(kit):
                if capture.get("screen_id"):
                    capture_ids.setdefault(capture["path"], set()).add(capture["screen_id"])
            resolved = []
            for source in sources:
                ids = capture_ids.get(source.get("path"), set())
                # Recover legacy drafts only when the capture identifies one screen.
                if not source.get("screen_id") and len(ids) == 1:
                    source = dict(source, screen_id=next(iter(ids)))
                resolved.append(source)
            sources = resolved
        saved = wireframe_prefill(kit)
        record["screens"] = [wireframe_source(source) for source in sources]
        if not prototype:
            for source, screen in zip(sources, record["screens"]):
                prior = saved.get(screen["screen"], {})
                if "note" not in source:
                    screen["note"] = prior.get("note", "")
                screen.update(screen_ads(kit, source, prior))
        if prototype:
            selections = (answers.get("prototype_screens") or {}).get("value") or []
            if not selections:
                raise ValueError("Chọn màn thực tế của prototype để làm trong lượt này.")
            known = {s["value"] for s in workflow.project_screens(kit)}
            screens = []
            for selection in selections:
                key = selection["choice"]
                if key == "other":
                    key = slug(selection.get("label", ""))
                elif key not in known:
                    raise ValueError("Màn đã chọn không có trong danh mục dự án.")
                screens.append({"screen": key, "label": selection.get("label") or key,
                                "note": selection.get("note", saved.get(key, {}).get("note", "")), "files": selection.get("files", []),
                                **screen_ads(kit, selection, saved.get(key)),
                                "reference_role": "function",
                                "function_references": [reference for source, reference in zip(sources, record["screens"])
                                    if reference.get("screen") == key or (not source.get("screen_id")
                                        and reference.get("label") == selection.get("label"))]})
            record["screens"] = screens
        style = (answers.get("ui_style") or {}).get("value") or {}
        if style.get("choice") == "other" and (style.get("note") or "").strip():
            record["ui_style_description"] = style["note"].strip()
    if form_id == "revise":
        record["kind"] = PREVIEW["kind"]
        versions = [{"layout": e["choice"], "label": e.get("label"), "change": (e.get("note") or "").strip(),
                     "files": e.get("files", [])} for e in (answers.get("versions") or {}).get("value") or []]
        if record["kind"] == "concepts":
            common = ((answers.get("common") or {}).get("value") or "").strip()
            if not versions or any(v["layout"] not in PREVIEW["screens"] or not (v["change"] or common) for v in versions):
                raise ValueError("Ghi rõ phần cần sửa ở từng demo đang chọn.")
        record["versions"] = versions
    if form_id == "wireframe":
        record["prototype"] = ((answers.get("prototype") or {}).get("value") or {}).get("choice") == "yes"
    if form_id == "full":
        record["screens"] = [{"screen": e["choice"] if e["choice"] != "other" else slug(e.get("label")),
                              "label": e.get("label"), "note": e.get("note", ""), "files": e.get("files", [])}
                             for e in (answers.get("screens") or {}).get("value") or []]
        wireframe_batch = build_context(kit)["command"] == "wireframe"
        saved = {} if wireframe_batch else wireframe_prefill(kit)
        for entry, screen in zip((answers.get("screens") or {}).get("value") or [], record["screens"]):
            prior = saved.get(screen["screen"], {})
            if "note" not in entry:
                screen["note"] = prior.get("note", "")
            screen.update(screen_ads(kit, entry, prior))
        if "options" in answers or wireframe_batch:
            count = (answers.get("options") or {}).get("value")
            if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 5:
                raise ValueError("Chọn từ 1 đến 5 option cho mỗi màn.")
            record["options"] = count
        if "prototype" in answers or wireframe_batch:
            choice = ((answers.get("prototype") or {}).get("value") or {}).get("choice")
            if choice not in ("yes", "no"):
                raise ValueError("Chọn có hoặc không tạo prototype mô phỏng luồng.")
            record["prototype"] = choice == "yes"
    if form_id == "export":
        record["formats"] = [e["choice"] for e in (answers.get("format") or {}).get("value") or []]
        formats = set(record["formats"])
        if not formats or formats - {"ui_kit", "components_psd", "screen_psd", "unity", "zip"}:
            raise ValueError("Chọn ít nhất một loại file trong danh sách export.")
        if formats == {"zip"}:
            raise ValueError("Chọn thêm ít nhất một loại file để đóng gói ZIP.")
        source = ((answers.get("source") or {}).get("value") or {}).get("choice")
        record["source"] = source
        if source == "existing":
            record["layouts"] = [e["choice"] for e in (answers.get("layouts") or {}).get("value") or []]
            if not record["layouts"] or set(record["layouts"]) - set(kit_layouts(kit)):
                raise ValueError("Chọn màn có trong kit, hoặc dùng ảnh mockup có sẵn.")
        elif source == "provided":
            files = (answers.get("screens") or {}).get("value") or []
            if not files:
                raise ValueError("Thêm ít nhất một ảnh mockup để export.")
            sources = []
            for file in files:
                path = (kit / file["path"]).resolve()
                if not path.is_relative_to(kit.resolve()) or not path.is_file() or path.suffix.lower() not in FROM_ZIP:
                    raise ValueError("Ảnh mockup phải là file PNG, JPG, WebP hoặc PSD đã thêm vào kit.")
                sources.append({"file": file["path"], "name": file.get("name", path.name),
                                "screen": slug(file["screen"]) if (file.get("screen") or "").strip() else "",
                                "label": (file.get("screen") or "").strip(), "note": file.get("note", "")})
            record.update(sources=sources, layouts=[])
        else:
            raise ValueError("Chọn nguồn ảnh mockup hoặc các màn đã làm trong kit.")
        if formats & {"components_psd", "screen_psd"}:
            choice = (answers.get("photoshop") or {}).get("value") or {}
            path = choice.get("label") if choice.get("choice") == "other" else choice.get("choice")
            if not path:
                raise ValueError("Chọn một bản Photoshop để tạo PSD trước khi hoàn thành.")
            record["photoshop"] = inspect_photoshop(path.strip().strip('"'))
        background = ((answers.get("background") or {}).get("value") or {}).get("choice")
        if formats & {"components_psd", "screen_psd"}:
            if background not in ("image", "redraw"):
                raise ValueError("Chọn cách xử lý background trong PSD.")
            record["background"] = background
    return record


# ---------- uploads ----------

def store_upload(kit: Path, form_id: str, where: str, name: str, data: bytes, *,
                 reference: bool = False, unpack: bool = False) -> list[dict]:
    original = archives.safe_name(name)
    filename = original.name or "file"
    ext = Path(filename).suffix.lower()
    include_fonts = form_id == "mockup" and where.split("/")[0] == "kit"
    allowed = ALLOWED | archives.FONTS if include_fonts else ALLOWED
    if not reference and ext not in allowed:
        raise ValueError(f"Chỉ nhận {', '.join(sorted(allowed))}")
    parts = [slug(p) for p in where.split("/") if p.strip()] or ["files"]
    folder = kit / "inputs" / slug(form_id) / Path(*parts)
    if len(original.parts) > 1:
        folder = folder.joinpath(*(slug(p) for p in original.parts[:-1]))
    digest = hashlib.sha256(data).hexdigest()[:10]
    stem = slug(Path(filename).stem)[:100]
    folder.mkdir(parents=True, exist_ok=True)
    if ext in (".zip", ".rar") and (not reference or unpack):
        try:
            files = archives.unpack(folder / f"{digest}_{stem}", kit, data, kind=ext[1:], artwork_only=reference and ext == ".zip", include_fonts=include_fonts)
        except zipfile.BadZipFile:
            if not reference:
                raise
            files = []
        if files:
            return files
        if not reference:
            raise ValueError("Gói nén không có ảnh, PSD hoặc font được hỗ trợ." if include_fonts else "Gói nén không có ảnh hoặc PSD được hỗ trợ.")

    ext = "." + slug(ext[1:])[:40] if ext else ""
    same = sorted(p for p in folder.glob(f"{digest}_*") if p.is_file() and p.suffix == ext) if len(original.parts) == 1 else []
    target = same[0] if same else folder / f"{digest}_{stem}{ext}"
    if not target.exists():
        target.write_bytes(data)
    return [{"path": target.relative_to(kit).as_posix(), "name": name}]


def unpack_artwork(out: Path, kit: Path, data: bytes, *, artwork_only: bool) -> list[dict]:
    return archives.unpack(out, kit, data, artwork_only=artwork_only)


# ---------- server ----------

class FormServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, kit: Path, form: dict, out: Path, prefill: dict):
        super().__init__(("127.0.0.1", 0), Handler)
        self.kit, self.form, self.out, self.prefill = kit, form, out, prefill
        self.result = None
        self.done = threading.Event()
        self.finished = threading.Event()
        self.lock = threading.RLock()
        self.cancelled = False


def draft_path(kit: Path, out: Path) -> Path:
    key = hashlib.sha256(str(out.resolve()).encode()).hexdigest()[:20]
    return kit / ".gui/drafts" / f"{key}.json"


class Handler(BaseHTTPRequestHandler):
    server: FormServer

    def log_message(self, *args):
        pass

    def send(self, code: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code: int, data) -> None:
        self.send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            self.send(200, (FORMS / "form.html").read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/spec":
            draft = draft_path(self.server.kit, self.server.out)
            self.send_json(200, {"form": self.server.form, "context": build_context(self.server.kit),
                                 "prefill": self.server.prefill, "draft_key": str(self.server.out.resolve()),
                                 "draft_updated": draft.stat().st_mtime * 1000 if draft.exists() else 0,
                                 "last_submitted": self.server.out.stat().st_mtime * 1000 if self.server.out.exists() else 0})
        elif url.path == "/options":
            # Screens added while the form is open: the list is read again, the answers stay in the page.
            workflow.reconcile_captures(self.server.kit)
            fresh = {}
            for question in self.server.form["questions"]:
                if question.get("options_live"):
                    fresh[question["id"]] = question.get("options_static", []) + options_for(question["options_live"], self.server.kit)
            self.send_json(200, {"options": fresh})
        elif url.path == "/wait":
            try:
                timeout = min(30, max(0, int((parse_qs(url.query).get("timeout") or ["30"])[0])))
            except ValueError:
                self.send_json(400, {"error": "Invalid wait timeout"})
                return
            self.send_json(200, {"finished": self.server.finished.wait(timeout)})
        elif url.path == "/kitfile":
            rel = (parse_qs(url.query).get("p") or [""])[0]
            kit = self.server.kit.resolve()
            path = (kit / rel).resolve()
            if kit not in path.parents or path.suffix.lower() not in SERVE_TYPES or not path.is_file():
                self.send_json(404, {"error": "not found"})
                return
            self.send(200, path.read_bytes(), SERVE_TYPES[path.suffix.lower()])
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        url = urlparse(self.path)
        origin = self.headers.get("Origin")
        if origin and origin != f"http://127.0.0.1:{self.server.server_port}":
            self.send_json(403, {"error": "Chỉ nhận thao tác từ form đang mở."})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_FILE:
            self.send_json(413, {"error": "File quá lớn (tối đa 300 MB)."})
            return
        data = self.rfile.read(length)
        try:
            if url.path == "/prototype-prefill" and self.server.form["id"] == "setup":
                self.send_json(200, prototype_prefill(self.server.kit, json.loads(data.decode("utf-8")).get("project_path", "")))
            elif url.path == "/photoshop-config" and self.server.form["id"] == "export":
                selected = inspect_photoshop(json.loads(data.decode("utf-8"))["path"])
                result = prepare_script_preferences(selected)
                self.send_json(200, result)
            elif url.path == "/upload":
                query = parse_qs(url.query)
                files = store_upload(self.server.kit, self.server.form["id"], (query.get("where") or ["files"])[0],
                                     (query.get("name") or ["file"])[0], data,
                                     reference=query.get("kind") == ["reference"], unpack=query.get("unpack") == ["1"])
                self.send_json(200, {"files": files})
            elif url.path == "/close":
                with self.server.lock:
                    if self.server.done.is_set():
                        self.send_json(409, {"error": "Form đã kết thúc."})
                        return
                    self.server.cancelled = True
                    self.send_json(200, {"ok": True, "draft_retained": True})
                    self.server.done.set()
            elif url.path == "/draft":
                with self.server.lock:
                    if self.server.done.is_set():
                        self.send_json(409, {"error": "Form đã gửi, không ghi đè bằng nháp."})
                        return
                    answers = json.loads(data.decode("utf-8"))["answers"]
                    workflow.write(draft_path(self.server.kit, self.server.out), {"answers": answers})
                    self.server.prefill = answers
                    self.send_json(200, {"ok": True, "draft": True})
            elif url.path == "/submit":
                with self.server.lock:
                    self.submit_answers(data)
            else:
                self.send_json(404, {"error": "not found"})
        except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
            self.send_json(400, {"error": str(exc)})

    def submit_answers(self, data):
        if self.server.done.is_set():
            self.send_json(409, {"error": "Form này đã được gửi."})
            return
        answers = json.loads(data.decode("utf-8"))["answers"]
        record = apply_answers(self.server.form["id"], self.server.kit, answers)
        workflow.write(self.server.out, record)
        draft_path(self.server.kit, self.server.out).unlink(missing_ok=True)
        if self.server.form["id"] == "setup":
            workflow.remember_project(self.server.kit)
        if "description_suggestions" in self.server.form:
            remember_kit(self.server.kit)
        self.server.result = record
        self.send_json(200, {"ok": True})
        self.server.done.set()


def wait_file(kit: Path) -> Path:
    return kit / ".gui" / "ask.json"


def starting_answers(form_name: str, kit: Path, out: Path) -> dict:
    """What a form opens with: its earlier answers, or the newer unsent draft.

    The mockup "next screens" form starts each round empty. Its record of the round before is a
    finished request: its ticked screens, notes, references and ad choices must not come back.
    """
    old = read_json(out, {}) or {}
    prefill = old.get("answers") or {}
    if form_name == "full" and old.get("submitted") and build_context(kit)["command"] == "mockup":
        prefill = {}
    draft = draft_path(kit, out)
    if draft.exists() and (not out.exists() or draft.stat().st_mtime >= out.stat().st_mtime):
        prefill = (read_json(draft, {}) or {}).get("answers") or prefill
    return prefill


def serve(args, kit: Path) -> int:
    form = load_form(args.form, kit)
    out = kit / args.out
    prefill = starting_answers(args.form, kit, out)
    if args.form == "setup":
        config = workflow.configuration(kit)
        survey = read_json(kit / "briefs/prototype_facts.json", {}) or {}
        project = config.get("project_path") or survey.get("project_path")
        if project:
            prefill.setdefault("project_path", {"value": project})
    if args.form == "export":
        prefill.pop("photoshop", None)  # require an explicit choice on every export, even for one install
        source = "existing" if kit_layouts(kit) else "provided"
        prefill.setdefault("source", {"value": {"choice": source}})
        if not kit_layouts(kit):
            prefill["source"] = {"value": {"choice": "provided"}}
        # Old saved choices are migrated into the new, reviewable multi-select form.
        aliases = {"psd": "screen_psd", "png": "ui_kit"}
        choices = next(q for q in form["questions"] if q["id"] == "format")["options"]
        labels = {o["value"]: o["label"] for o in choices}
        for entry in (prefill.get("format") or {}).get("value") or []:
            entry["choice"] = aliases.get(entry.get("choice"), entry.get("choice"))
            if entry["choice"] in labels:
                entry["label"] = labels[entry["choice"]]
    if args.form == "revise" and args.kind == "concepts":
        drafts = form["questions"][0]["options"]
        prefill.setdefault("versions", {"value": [{"choice": draft["value"], "label": draft["label"]} for draft in drafts]})
    for question in form["questions"]:
        if question.get("default_from") and question["id"] not in prefill:
            files = defaults_for(question["default_from"], kit)
            if files:
                prefill[question["id"]] = {"value": files}
    server = FormServer(kit, form, out, prefill)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    state = wait_file(kit)
    state.parent.mkdir(parents=True, exist_ok=True)
    workflow.write(state, {"url": url, "out": args.out, "form": args.form, "kind": args.kind,
                           "screens": args.screens, "pid": os.getpid(), "started": time.time()})
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"FORM_URL {url}", flush=True)
    if not args.no_browser:
        try:
            webbrowser.open_new_tab(url)
        except Exception:
            pass
    try:
        finished = server.done.wait(args.timeout)
    except KeyboardInterrupt:
        finished = False
    submitted = finished and not server.cancelled and server.result is not None
    removed = clean_inputs(kit) if submitted else 0
    if args.child:
        info = read_json(state, {}) or {}
        if info.get("pid") != os.getpid():  # a newer form owns the state now
            server.finished.set()
            server.shutdown()
            server.server_close()
            return 0
        info.update({"finished": True, "submitted": bool(submitted), "cancelled": server.cancelled,
                     "removed_unused_files": removed})
        workflow.write(state, info)
    else:
        try:
            state.unlink()
        except OSError:
            pass
    # Publish durable completion before waking the waiting command or closing HTTP.
    server.finished.set()
    server.shutdown()
    server.server_close()
    if not submitted:
        print(json.dumps({"status": "CANCELLED" if server.cancelled else "TIMEOUT", "message": "No submission. Draft and uploaded files were retained.",
                          "removed_unused_files": removed}, ensure_ascii=False), flush=True)
        return 4
    print(json.dumps({"status": "SUBMITTED", "out": args.out, "removed_unused_files": removed,
                      "record": server.result}, ensure_ascii=False), flush=True)
    return 0


def chat_answer(args, kit: Path) -> int:
    """Save a one-demo revision given in chat as the revise form would: same file, same record."""
    stems = PREVIEW["screens"]
    if args.form != "revise" or args.kind != "concepts" or len(stems) != 1:
        raise SystemExit("--chat is only for revise --kind concepts with one draft in --screens; open the form for more.")
    change = (args.chat or "").strip()
    if not change and not args.attach:
        raise SystemExit("--chat needs the requested change, or at least one --attach image.")
    option = kit_previews(kit, "concepts", stems)[0]
    files = []
    for attached in args.attach or []:
        source = Path(attached)
        if not source.is_file():
            raise SystemExit(f"No file {attached}")
        for stored in store_upload(kit, "revise", f"versions/{option['value']}", source.name, source.read_bytes(),
                                   reference=True):
            files.append({"path": stored["path"], "name": stored["name"], "note": ""})
    entry = {"choice": option["value"], "label": option["label"], "note": change}
    if files:
        entry["files"] = files
    answers = {"versions": {"value": [entry]}}
    try:
        record = apply_answers("revise", kit, answers)
    except ValueError as error:
        raise SystemExit(str(error))
    record.update(source="chat", quote=args.chat)  # the user's own words, as given in chat
    out = kit / args.out
    workflow.write(out, record)
    print(json.dumps({"status": "SUBMITTED", "out": args.out, "source": "chat", "record": record},
                     ensure_ascii=False), flush=True)
    return 0


def start_detached(args, kit: Path) -> int:
    """Start the form server in the background and return once its URL is known."""
    state = wait_file(kit)
    old = read_json(state)
    pending = workflow.pending_question(kit)
    if pending:
        print(json.dumps({"status": "WAITING_QUESTION", "question": pending,
                          "message": "Chờ người dùng gửi câu trả lời trước khi mở form."}, ensure_ascii=False))
        return 4
    if old and old.get("finished") and old.get("submitted") and not getattr(args, "replace", False):
        print(json.dumps({"status": "SUBMITTED_PENDING", "out": old["out"],
                          "message": "Collect the submitted form with --wait before opening another."}), flush=True)
        return 0
    if old and not old.get("finished") and old.get("pid"):
        try:
            if urlparse(old["url"]).hostname not in ("127.0.0.1", "localhost", "::1"):
                raise ValueError("Invalid local form URL")
            with urllib.request.urlopen(old["url"].rstrip("/") + "/spec", timeout=2) as response:
                live = json.load(response)
            same = (live["form"]["id"] == args.form and old.get("out") == args.out
                    and old.get("kind", args.kind) == args.kind and old.get("screens", args.screens) == args.screens)
            if not getattr(args, "replace", False):
                print(f"FORM_URL {old['url']}", flush=True)
                if not same:
                    print(json.dumps({"status": "WAITING_FORM", "message": "Form hiện tại chưa gửi; giữ form và dữ liệu, không đóng để mở form khác."}, ensure_ascii=False))
                    return 4
                return 0
            # Only an explicit user-requested replacement may close this server.
            request = urllib.request.Request(old["url"].rstrip("/") + "/close", data=b"{}", method="POST")
            with urllib.request.urlopen(request, timeout=2) as response:
                json.load(response)
            time.sleep(0.4)
        except (OSError, ValueError, KeyError):
            pass
    if state.exists():
        state.unlink()
    command = [sys.executable, str(Path(__file__).resolve()), args.form, str(kit), "--out", args.out,
               "--timeout", str(args.keep), "--child", "--kind", args.kind] + (["--no-browser"] if args.no_browser else [])
    if args.screens:
        command += ["--screens", args.screens]
    options = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(command, creationflags=flags | 0x01000000, **options)  # CREATE_BREAKAWAY_FROM_JOB
        except OSError:
            subprocess.Popen(command, creationflags=flags, **options)
    else:
        subprocess.Popen(command, start_new_session=True, **options)
    for _ in range(150):
        info = read_json(state)
        if info:
            print(f"FORM_URL {info['url']}", flush=True)
            return 0
        time.sleep(0.1)
    print("The form server did not start.", file=sys.stderr)
    return 1


def wait_answers(args, kit: Path) -> int:
    state = wait_file(kit)
    info = read_json(state)
    if not info:
        print(json.dumps({"status": "NO_FORM", "message": "No form is open for this kit."}))
        return 1
    out = kit / info["out"]
    deadline = time.monotonic() + args.timeout
    signal_url = info.get("url", "")
    use_signal = urlparse(signal_url).hostname in ("127.0.0.1", "localhost", "::1")
    while not info.get("finished") and time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        if use_signal:
            interval = min(30, max(1, int(remaining)))
            try:
                with urllib.request.urlopen(signal_url.rstrip("/") + f"/wait?timeout={interval}",
                                            timeout=interval + 2) as response:
                    json.load(response)
            except (OSError, ValueError):
                use_signal = False  # old servers and interrupted connections still use durable state
        else:
            time.sleep(min(0.25, max(0, remaining)))
        info = read_json(state, info) or info  # silent while waiting: nothing to report until it ends
    if not info.get("finished"):
        print(json.dumps({"status": "WAITING", "url": info.get("url"),
                          "message": "The form is still open. Run ask.py <kit> --wait again; do not end the turn."}))
        return 4
    state.unlink()
    if not info.get("submitted"):
        print(json.dumps({"status": "CANCELLED" if info.get("cancelled") else "TIMEOUT",
                          "message": "The form closed without a submission; the draft was retained."}))
        return 4
    print(json.dumps({"status": "SUBMITTED", "out": info["out"], "removed_unused_files": info.get("removed_unused_files", 0),
                      "record": read_json(out)}, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("form", nargs="?", help="setup, wireframe, full, mockup, revise or export")
    parser.add_argument("kit", help="Kit folder, such as ui_art/<kit>")
    parser.add_argument("--out", help="Answer file, relative to the kit, under briefs/")
    parser.add_argument("--timeout", type=int, default=1800, help="Seconds this command waits for the answer")
    parser.add_argument("--keep", type=int, default=86400, help="Seconds the form stays open")
    parser.add_argument("--no-browser", action="store_true", help="Only print the URL")
    parser.add_argument("--kind", choices=["wireframes", "mockups", "concepts"], default="mockups",
                        help="revise form: which images to offer")
    parser.add_argument("--screens", default="", help="Comma-separated screens to offer, or one concept image stem")
    parser.add_argument("--detach", action="store_true", help="Open the form and return at once, without waiting")
    parser.add_argument("--replace", action="store_true", help="Only for an explicit user request: replace the open form, keeping its draft")
    parser.add_argument("--foreground", action="store_true", help="Serve in this process, for testing")
    parser.add_argument("--wait", action="store_true", help="Wait for the form started with --detach")
    parser.add_argument("--clean", action="store_true", help="Only delete unused files in inputs/")
    parser.add_argument("--chat", help="revise --kind concepts with one draft: the change the user gave in chat; "
                        "saved like a form answer without opening the form")
    parser.add_argument("--attach", nargs="+", help="with --chat: images the user gave in chat")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    kit = Path(args.kit)
    PREVIEW.update(kind=args.kind, screens=[s.strip() for s in args.screens.split(",") if s.strip()])
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.clean:
        print(json.dumps({"removed_unused_files": clean_inputs(kit)}))
        return 0
    if args.wait:
        return wait_answers(args, kit)
    if not args.form or not args.out:
        parser.error("form and --out are required")
    if not args.out.replace("\\", "/").startswith("briefs/"):
        parser.error("--out must be under briefs/")
    if args.kind == "concepts" and (args.form != "revise" or not PREVIEW["screens"]
                                   or len(kit_previews(kit, args.kind, PREVIEW["screens"])) != len(set(PREVIEW["screens"]))):
        parser.error("--kind concepts requires the revise form and existing concept image stems in --screens")
    kit.mkdir(parents=True, exist_ok=True)
    if args.chat is not None or args.attach:
        return chat_answer(args, kit)
    if args.foreground or args.child:
        return serve(args, kit)
    started = start_detached(args, kit)
    if started or args.detach:
        return started
    return wait_answers(args, kit)


if __name__ == "__main__":
    raise SystemExit(main())
