"""Slices 1-2: the CLI prints ONE JSON line and uses the exit codes of design 4.1."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from gui import cli
from gui.kit import paths
from gui.state import machine, store

GUI = Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts" / "gui.py"


def run(*argv):
    payload, code = cli.run([str(a) for a in argv])
    json.dumps(payload, ensure_ascii=False, default=str)          # always serialisable
    return payload, code


def proc(*argv, cwd=None, env=None):
    p = subprocess.run([sys.executable, str(GUI), *map(str, argv)], capture_output=True, cwd=cwd,
                       env={**os.environ, **(env or {})}, timeout=120)
    return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8", "replace")


# ------------------------------------------------------------ real processes
def test_help_prints_vietnamese_on_a_cp1252_console(home):
    # real run 2026-12-05: Codex called `export --help` and got INTERNAL_ERROR UnicodeEncodeError
    env = {"GUI_KIT_HOME": str(home), "PYTHONIOENCODING": "cp1252"}
    code, out, err = proc("export", "--help", env=env)
    assert code == 0 and err == ""
    assert "UnicodeEncodeError" not in out and "bản giao" in out
    assert json.loads(out.strip().splitlines()[-1])["code"] == "HELP"


def test_one_json_line_utf8_and_exit_codes(home, project, tmp_path):
    env = {"GUI_KIT_HOME": str(home), "PYTHONIOENCODING": "cp1252"}     # a hostile console encoding
    code, out, err = proc("kit", "init", "--project", project, "--canvas", "1080x1920", env=env)
    assert code == 0 and err == "" and out.count("\n") == 1
    created = json.loads(out)
    assert created["ok"] and created["status"] == "CREATED" and created["message"] == "Đã tạo kit."
    # resolve: by the working folder inside the source project, without --kit
    code, out, _ = proc("export", "begin", cwd=project / "Assets", env=env)
    assert code == 0 and json.loads(out)["status"] == "START"
    code, out, _ = proc("mockup", "begin", "--kit", created["kit"], env=env)
    # review 4 (small items): $setup / $wireframe / $mockup have no flow in this trial: said plainly
    assert code == 1 and json.loads(out)["code"] == "NOT_IMPLEMENTED" and out.count("\n") == 1
    code, out, _ = proc("export", "done", "--kit", created["kit"], env=env)
    assert code == 2 and json.loads(out)["codes"] == ["STAGE_NOT_PASSED"]
    code, out, err = proc("export", "frobnicate", env=env)
    assert code == 1 and json.loads(out)["code"] == "USAGE" and out.count("\n") == 1 and err == ""
    code, out, _ = proc("export", "begin", cwd=tmp_path, env=env)       # not inside a registered project
    assert code == 3 and json.loads(out)["code"] == "KIT_UNRESOLVED"
    assert sorted(p.name for p in project.rglob("*")) == ["Assets", "readme.txt"]


# ---------------------------------------------------------------- in process
def test_kit_commands(home, project, monkeypatch):
    payload, code = run("kit", "init", "--project", project, "--name", "Main Kit")
    assert code == 0 and payload["name"] == "main_kit" and payload["kit_id"].startswith("k_")
    assert run("kit", "init", "--project", project, "--name", "Main Kit")[0]["status"] == "EXISTS"
    assert run("kit", "init", "--project", project, "--canvas", "big")[0]["code"] == "CANVAS_INVALID"
    payload, code = run("kit", "init", "--project", project, "--kit", project / "kit")
    assert code == 1 and payload["code"] == "KIT_INSIDE_PROJECT"
    monkeypatch.chdir(project)
    payload, code = run("kit", "resolve")
    assert code == 0 and payload["role"] == "main" and payload["name"] == "main_kit"
    payload, code = run("kit", "doctor")
    assert code == 0 and payload["ok"] and payload["policy"]["thresholds"] > 200 and not payload["missing"]


def test_begin_done_question_flow(kit):
    k = ("--kit", kit.root)
    payload, code = run("export", "begin", "--from-mockup", "--screen", "shop", *k)
    assert code == 2 and payload["code"] == "MOCKUP_NOT_APPROVED"           # no approved demo of shop in the ledger
    assert run("export", "begin", *k)[0]["status"] == "START"               # (--from-mockup with a demo: test_export.py)
    assert run("export", "begin", *k)[0]["status"] == "CONTINUE"
    payload, code = run("question", "ask", "--text", "Thử lại hay dừng?", "--options", "retry=Thử lại",
                        "stop=Dừng", "--stage", "masters", *k)
    assert code == 3 and payload["question"]["id"] == "q_0001"
    payload, code = run("question", "ask", "--text", "Câu khác", "--options", "a", "b", *k)
    assert code == 3 and payload["code"] == "QUESTION_ALREADY_WAITING" and payload["question"]["id"] == "q_0001"
    assert run("question", "show", *k) == ({"ok": True, "status": "WAITING", "question": payload["question"],
                                            "message": "Đang chờ người dùng trả lời."}, 3)
    payload, code = run("export", "done", *k)
    assert code == 3 and payload["code"] == "DONE_WITH_PENDING_QUESTION"
    payload, code = run("question", "answer", "--id", "q_0001", "--value", "retry", *k)
    assert code == 1 and payload["code"] == "USAGE"                       # --evidence is required
    payload, code = run("question", "answer", "--id", "q_0001", "--value", "retry", "--evidence", "thử lại", *k)
    assert code == 0 and payload["status"] == "ANSWERED"
    payload, code = run("question", "ask", "--text", "Duyệt 9-slice?", "--options", "ok=Duyệt", "no=Không",
                        "--stage", "nineslice_review", *k)
    assert code == 5 and payload["code"] == "QUESTION_CHANNEL_FORBIDDEN"
    payload, code = run("export", "done", *k)
    assert code == 2 and payload["code"] == "STAGE_NOT_PASSED" and payload["fix"]


def test_task_role_gets_exit_5(kit):
    payload, code = run("export", "begin", "--kit", kit.root, "--task", "t_0001")
    assert code == 5 and payload["code"] == "ROLE_FORBIDDEN"
    assert not kit.path(paths.STATE).exists()


def test_info(kit):
    k = ("--kit", kit.root)
    payload, code = run("info", *k)
    assert code == 0 and payload["current"] is None and payload["message"] == "Kit mới, chưa chạy lệnh nào."
    machine.begin(kit, "export")
    kit.write_json(paths.BRIEF_EXPORT, {"schema": "gui.brief.export/2", "formats": ["sprites_png"],
                                        "requested_states": [], "sources": [
                                            {"screen": "shop", "layout": "shop__v1", "fidelity_mode": "standard",
                                             "size": [1080, 1920], "approval_id": "ap_0012"}]})
    kit.write_bytes("inputs/shop.png", b"v1")
    kit.write_bytes("work/a.txt", b"a")
    machine.set_stage(kit, "export", "intake", "passed", inputs=["inputs/shop.png"], outputs=["work/a.txt"])
    run("question", "ask", "--text", "Thử lại hay dừng?", "--options", "retry=Thử lại", "stop=Dừng", *k)
    rev = store.load(kit)["rev"]
    payload, code = run("info", *k)
    assert code == 0 and payload["kit"]["kit_id"] == kit.kit_id and payload["rev"] == rev
    r = payload["runs"]["export"]
    assert r["status"] == "active" and r["stage"] == "brief" and r["stages"]["intake"] == "passed"
    assert r["stages"]["report"] == "pending" and len(r["stages"]) == 15
    assert payload["question"]["text"] == "Thử lại hay dừng?" and payload["message"].startswith("Đang chờ")
    assert payload["briefs"]["export"]["formats"] == ["sprites_png"]
    assert payload["briefs"]["export"]["sources"][0]["layout"] == "shop__v1"
    assert payload["briefs"]["setup"] is None and payload["policy"]["sha256"]
    kit.write_bytes("inputs/shop.png", b"v2")
    payload, _ = run("info", *k)
    assert payload["runs"]["export"]["inputs_changed"]["stage"] == "intake"
    assert store.load(kit)["rev"] == rev                                 # info only reads


def test_reset_command(kit, tmp_path):
    k = ("--kit", kit.root)
    assert run("reset", *k)[0]["code"] == "NOTHING_TO_RESET"
    machine.begin(kit, "export")
    outside = tmp_path / "handed_over"
    outside.mkdir()
    (outside / "a.png").write_bytes(b"x")

    def write(tx):
        tx.write_bytes("elements/a.png", b"sprite")
        tx.external_copy(str(outside), "folder")
    store.update(kit, write, "write", "export")
    payload, code = run("reset", "--dry-run", *k)
    assert code == 0 and payload["status"] == "DRY_RUN" and payload["removed"] == ["elements/a.png"]
    assert kit.path("elements/a.png").exists()
    payload, code = run("reset", *k)
    assert code == 0 and payload["status"] == "RESET" and "KHÔNG bị xóa" in payload["message"]
    assert not kit.path("elements/a.png").exists() and (outside / "a.png").exists()
    assert store.load(kit)["runs"]["export"]["external"]["stale"][0]["target"] == str(outside)
    assert run("reset", "--command", "deploy", *k)[1] == 1


def test_gate_commands(kit, tmp_path):
    payload, code = run("gate", "list")
    names = [g["gate"] for g in payload["gates"]]
    assert code == 0 and "flow.state_consistent" in names and all(g["in_policy"] for g in payload["gates"])
    a = np.zeros((16, 16, 4), np.uint8)
    a[:, :12] = (200, 60, 60, 255)                                       # 4 px transparent margin
    png = tmp_path / "btn.png"
    Image.fromarray(a, "RGBA").save(png)
    payload, code = run("gate", "run", "sprite.trim_margin", "--input", png, "--kind", "png",
                        "--tighten", "max_margin_per_axis_px=10", "--tighten", "max_margin_per_edge_px=10")
    assert code == 2 and payload["codes"] == ["UNTRIMMED_MARGIN"] and len(payload["rejected"]) == 2
    payload, code = run("gate", "run", "sprite.trim_margin", "--input", png, "--tighten", "skip=true")
    assert code == 2 and payload["codes"] == ["PARAMS_NOT_ALLOWED"]
    payload, code = run("gate", "run", "flow.state_consistent", "--kit", kit.root)
    assert code == 2 and payload["codes"] == ["FLOW_STATE_MISSING"]
    machine.begin(kit, "export")
    rev = store.load(kit)["rev"]
    payload, code = run("gate", "run", "flow.state_consistent", "--kit", kit.root)
    assert code == 0 and payload["ok"] and payload["diagnostic"] and store.load(kit)["rev"] == rev


@pytest.mark.parametrize("argv", [["approve", "--kit", "x"], ["report", "write"], ["state", "set"],
                                  ["gate", "run", "sprite.trim_margin", "--params", "{}"],
                                  ["export", "step", "--text", "chờ trả lời"], []])
def test_there_is_no_approve_report_or_free_params_command(argv):
    payload, code = run(*argv)
    assert code == 1 and payload["code"] == "USAGE"


def test_internal_errors_fail_closed(kit, monkeypatch):
    monkeypatch.setattr(machine, "begin", lambda *a, **k: 1 / 0)
    payload, code = run("export", "begin", "--kit", kit.root)
    assert code == 1 and payload["code"] == "INTERNAL_ERROR" and not payload["ok"]
