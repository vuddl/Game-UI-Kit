"""`export next`: read the state, re-check the inputs, return ONE action (design 4.2).

Actions: run (call the CLI command given), author (write a file by its
schema, then hand it in), generate, ask_form / ask_review (open the page,
give the link, call `ask wait` again while it answers `wait_again`), ask_question, fix (a gate blocks: codes and
how to repair), stop_report (tell the user and stop), done.
Exit code of the action: 0 run/done, 2 fix, 3 ask_*/stop_report, 4 author/generate.

Stages the script can finish alone are finished inside `next` (a stage is
recorded only by these handlers and by the business commands; there is no
command that sets a stage). Slices 5-6 go to the end for the sprite formats
(sprites_png, ui_kit); the PSD stages are skipped with a reason, and a brief
that asks for PSD or zip stops before any image is generated.
"""

from __future__ import annotations

from pathlib import Path

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_MODEL, EXIT_OK, EXIT_ROLE, EXIT_USER, GuiError
from ..runner import specs
from ..runner.run_gate import run_gate
from ..state import machine, pending, store
from ..state import stages as S
from . import intake, plan, reviews
from . import masters as M

Action = tuple[dict, int]


GUI_PY = Path(__file__).resolve().parents[2] / "gui.py"


def cmd(kit: paths.Kit, text: str) -> str:
    """A command line that runs as it is (docs note 6): `py -3 "<abs gui.py>" <text> --kit "<kit>"`.
    Placeholders are short English words in angle brackets: <IMAGE_FILE>, <USER_WORDS>, <VALUE>."""
    return f'py -3 "{GUI_PY.as_posix()}" {text} --kit "{kit.root.as_posix()}"'


AUTO: list[str] = []        # Luồng (09/12): steps that passed with nothing for the user to decide, one line each


def _auto(text: str) -> None:
    AUTO.append(text)


def _status(run: dict, stage: str) -> str:
    return ((run.get("stages") or {}).get(stage) or {}).get("status", "pending")


def _first_open(run: dict) -> str | None:
    return next((n for n in S.order("export", run) if _status(run, n) not in ("passed", "skipped")), None)


# ------------------------------------------------------------------ waiting

def _waiting(kit: paths.Kit, q: dict) -> Action:
    from ..ask import server

    if q.get("channel") == "question":
        return {"action": "ask_question", "stage": (q.get("blocks") or {}).get("stage"),
                "question": pending.public(q),
                "then": cmd(kit, f'question answer --id {q["id"]} --value <VALUE> --evidence "<USER_WORDS>"'),
                "message": "Đang chờ người dùng trả lời câu hỏi này. Hỏi lại đúng câu đó bằng Question; "
                           "không tự chọn thay."}, EXIT_USER
    stage = (q.get("blocks") or {}).get("stage")
    review = q.get("form") == "review"
    reopen = cmd(kit, f"review open --stage {stage}" if review else f"ask open {q.get('form')}")
    out = {"action": "ask_review" if review else "ask_form", "stage": stage, "question": q.get("id"),
           "then": cmd(kit, "ask wait")}
    if server.alive(q):
        out.update(url=q.get("url"), open=reopen,
                   message="Trang đang mở và chờ người dùng. Nếu người dùng còn tab trang đó thì nhắc họ trả lời; nếu "
                           "không, chạy `open` (dùng lại đúng trang này, cho link mới) rồi gọi `ask wait` (trả `wait_again` thì gọi lại ngay, không kết thúc lượt); "
                           "không trả lời thay người dùng.")
    else:
        out.update(open=reopen, message="Trang đã đóng mà chưa có câu trả lời. Mở lại bằng lệnh `open`, "
                                        "đưa link cho người dùng rồi gọi `ask wait` (trả `wait_again` thì gọi lại ngay, không kết thúc lượt).")
    return out, EXIT_USER


# ------------------------------------------------------------------- stages

def _ask_form(kit: paths.Kit, stage: str, why: str) -> Action:
    waiting = intake.drafts(kit)
    return {"action": "ask_form", "stage": stage, "form": "export", "open": cmd(kit, "ask open export"),
            "then": cmd(kit, "ask wait"), "draft_images": waiting,
            "add_source": cmd(kit, "export add-source --file <CHAT_IMAGE>"),
            "message": why + " Ảnh người dùng dán trong chat: chép vào form bằng `export add-source` trước khi mở. "
                             "Mở form, đưa link cho người dùng, rồi gọi `ask wait` (trả `wait_again` thì gọi lại ngay, không kết thúc lượt). Không điền thay người dùng."}, EXIT_USER


def _intake(kit: paths.Kit, run: dict) -> Action | None:
    if intake.brief_of_run(kit, run) is None:
        return _ask_form(kit, "intake", "Cần người dùng gửi form export (ảnh mockup hoặc màn đã duyệt, định dạng xuất).")
    machine.set_stage(kit, "export", "intake", "passed", outputs=[paths.BRIEF_EXPORT],
                      step_text="form export đã gửi; đang kiểm brief")
    return None


def _brief(kit: paths.Kit, run: dict) -> Action | None:
    if intake.brief_of_run(kit, run) is None:
        return _ask_form(kit, "brief", "Brief export không còn hoặc thuộc lượt trước; cần gửi lại form export.")
    r = run_gate("data.brief_schema", {"kind": "kit", "path": kit.root})
    codes, details = list(r.codes), r.details
    if r.ok:
        brief = kit.read_json(paths.BRIEF_EXPORT)
        try:
            machine.set_stage(kit, "export", "brief", "passed",
                              inputs=[s["image"]["path"] for s in brief["sources"]], outputs=[paths.BRIEF_EXPORT],
                              brief_approvals=True, step_text="brief hợp lệ; ảnh nguồn đã được duyệt qua form")
            return None
        except GuiError as exc:
            if exc.code != "APPROVAL_NOT_SIGNED":
                raise
            codes, details = list(exc.extra.get("codes") or []), exc.extra.get("details") or {}
            from ..runner import approval as A

            if not A.check_brief(kit, run).ok:            # A2: the brief on disk is not the one the form signed
                codes = ["BRIEF_NOT_SIGNED"] + codes
    machine.set_stage(kit, "export", "brief", "blocked", reason="brief export chưa đạt",
                      extra={"codes": codes}, step_text="brief export chưa đạt")
    return {"action": "fix", "stage": "brief", "read": ["references/sprite.md#ma-loi"], "codes": codes, "problems": details.get("problems") or details,
            "open": cmd(kit, "ask open export"), "then": cmd(kit, "ask wait"),
            "message": "Brief export chưa đạt (" + ", ".join(codes) + "). Brief và bản ghi duyệt chỉ do form ghi: "
                       "mở lại form export để người dùng gửi lại; không sửa briefs/export.json bằng tay."}, EXIT_GATE


def _prepare(kit: paths.Kit, run: dict) -> Action | None:
    stop = _format_stop(kit, "prepare")
    if stop:
        return stop
    return {"action": "run", "stage": "prepare", "run": cmd(kit, "export prepare"),
            "then": cmd(kit, "export next"),
            "message": "Chạy lệnh `run` để đo ảnh nguồn và cấp layout cho từng màn, rồi gọi `export next`."}, EXIT_OK


def _plan(kit: paths.Kit, run: dict) -> Action | None:
    st = (run.get("stages") or {}).get("plan") or {}
    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    targets = [{"layout": name, "screen": row["screen"], "image": kit.path(row["image"]["path"]).as_posix(),
                "size": row["size"], "fidelity_mode": row["fidelity_mode"], "note": row["note"]}
               for name, row in sources["layouts"].items()]
    then = cmd(kit, f"export plan --from {paths.PLAN_DRAFT}")
    common = {"stage": "plan", "write": paths.PLAN_DRAFT, "schema": plan.SCHEMA, "then": then}
    if st.get("status") == "blocked" and st.get("codes"):
        notes = st.get("review_notes")
        return {"action": "fix", **common, "codes": st["codes"], "problems": st.get("problems") or [],
                "user_notes": notes, "read": ["references/sprite.md#ma-loi"],
                "message": ("Người dùng yêu cầu sửa kế hoạch: sửa theo `user_notes`" if notes else
                            "Kế hoạch bị cổng data.component_plan chặn: sửa từng mục trong `problems`")
                           + f" trong {paths.PLAN_DRAFT}, rồi nộp lại bằng lệnh `then`."}, EXIT_GATE
    stale = st.get("stale_because")
    hints = plan.placeholder_hints(kit)                   # S5: where OCR reads the caption of an ad slot (a hint)
    return {"action": "author", **common, "targets": targets, "requested_states": sources["requested_states"],
            "fields": plan.FIELDS, "rules": plan.RULES, "example": plan.EXAMPLE,
            "read": ["references/sprite.md#lap-ke-hoach"],
            "stale_because": stale, **({"placeholder_hints": hints} if hints else {}),
            "message": ("Kế hoạch cũ không còn khớp đầu vào. " if stale else "")
                       + "Xem từng ảnh trong `targets`, viết kế hoạch component vào "
                       + f"{paths.PLAN_DRAFT} theo `fields` và `rules`, rồi nộp bằng lệnh `then`. "
                         "Chưa gen ảnh nào ở bước này."}, EXIT_MODEL


def _plan_review(kit: paths.Kit, run: dict) -> Action | None:
    d = reviews.decision(kit, run)
    if d["status"] == "rejected":
        notes = [f"{n['layout'] or 'tổng quan'}: {n['note']}" for n in d["notes"]]
        machine.set_stage(kit, "export", "plan", "blocked", reason="người dùng yêu cầu sửa kế hoạch",
                          extra={"codes": ["PLAN_REJECTED_BY_USER"], "review_notes": notes,
                                 "rejected_plan_sha256": d["plan_sha256"]},
                          step_text="người dùng yêu cầu sửa kế hoạch")
        return None
    if d["status"] == "approved":
        # Q3: the budget is NOT copied into the state; masters reads it from the signed record every time
        doc = {"schema": "gui.plan_review/2", "run_id": run["run_id"], "plan_sha256": d["plan_sha256"],
               "image_gen_max": d["image_gen_max"], "retry_reserve": d["retry_reserve"], "approvals": d["require"]}
        auto = d.get("auto")
        if auto:
            doc["auto"] = {k: v for k, v in auto.items() if k != "require"}

        def mutate(tx: store.Tx) -> None:
            tx.write_json(paths.PLAN_REVIEW, doc)

        store.update(kit, mutate, "export.plan_review", "export")
        machine.set_stage(kit, "export", "plan_review", "passed", inputs=[paths.PLAN], outputs=[paths.PLAN_REVIEW],
                          approvals=d["require"], **({"extra": {"auto": doc["auto"]}} if auto else {}),
                          step_text=(f"tự duyệt kế hoạch sửa giữa chừng ({len(auto['changed'])} component đổi box / cỡ "
                                     "/ co giãn, 0 ảnh gen thêm; giữ lần duyệt của người dùng)" if auto else
                                     f"người dùng đã duyệt kế hoạch ({d['image_gen_max']} ảnh, "
                                     f"dự phòng {d['retry_reserve']})"))
        if auto:
            _auto(f"Kế hoạch sửa giữa chừng: {len(auto['changed'])} component đổi box / cỡ / co giãn, không gen thêm ảnh, "
                  "máy kiểm đạt. Tự duyệt, làm tiếp.")
        return None
    from . import psd_stages as PSDS

    fam = PSDS.family_fix(kit, cmd)          # a plan reopened for review is never shown with an undeclared family
    if fam:
        return fam
    plan_doc = kit.read_json(paths.PLAN)
    return {"action": "ask_review", "stage": "plan_review", "open": cmd(kit, "review open --stage plan_review"),
            "then": cmd(kit, "ask wait"), "summary": plan.summary(plan_doc),
            "message": f"Mở trang duyệt kế hoạch (số ảnh sẽ gen: {plan_doc['image_gen_total']}), đưa link cho người "
                       "dùng, rồi gọi `ask wait` (trả `wait_again` thì gọi lại ngay, không kết thúc lượt). Trang do script dựng từ kế hoạch; chỉ người dùng bấm duyệt."}, EXIT_USER


def _fix_blocked(kit: paths.Kit, stage: str, st: dict, how: str, **more) -> Action:
    return {"action": "fix", "stage": stage, "codes": st.get("codes") or [], "problems": st.get("problems") or [],
            "read": ["references/sprite.md#ma-loi"], **more, "message": how}, EXIT_GATE


def _unsupported(kit: paths.Kit) -> list[str]:
    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    from . import psd_stages as PSDS

    return [f for f in brief["formats"] if f not in paths.SPRITE_FORMATS + (PSDS.FORMAT,)]


def _format_stop(kit: paths.Kit, stage: str) -> Action | None:
    """This skill version delivers the sprite formats only. A brief that asks for PSD or zip stops
    right after the form (and again before any image), so nothing is planned or generated for it."""
    other = _unsupported(kit)
    if not other:
        return None
    return {"action": "stop_report", "stage": stage, "code": "FORMAT_NOT_IMPLEMENTED", "formats": other,
            "message": "Bản skill này giao được \"Chỉ sprite PNG\", \"Bộ UI kit\" và \"PSD màn hình\". Định dạng "
                       + ", ".join(other) + " chưa làm được nên dừng trước khi lập kế hoạch hay gen ảnh: báo người "
                       "dùng; muốn xuất sprite thì chạy lại $export và chỉ chọn một trong hai định dạng đó."}, EXIT_USER


def _masters(kit: paths.Kit, run: dict) -> Action | None:
    stop = _format_stop(kit, "masters")
    if stop:
        return stop
    M.sync_units(kit)                                     # a plan handed in again keeps every image it can
    for _ in range(4):                                    # script methods (reuse, crop_clean) need no image
        if not M.run_script_methods(kit):
            break
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    M.sync_requests(kit)                                  # issued requests no longer needed stop counting
    reqs = M.open_requests(plan, M.units_of(store.load(kit)["runs"]["export"]))
    if reqs:
        ask = M.check_budget(kit)                         # ONE question for every image still missing (B4)
        if ask:
            q = ask["question"]
            return {"action": "ask_question", "stage": "masters", "question": pending.public(q),
                    "budget": M.budget(kit, store.load(kit)["runs"]["export"]),
                    "waiting_requests": [{"id": r["id"], "components": r["names"]} for r in reqs],
                    "then": cmd(kit, f'question answer --id {q["id"]} --value <allow|stop> --evidence "<USER_WORDS>"'),
                    "message": f"Đã hết số ảnh người dùng duyệt ở kế hoạch (Q3); còn {ask['need']} yêu cầu ảnh, thiếu "
                               f"{ask['short']} ảnh. Hỏi người dùng đúng câu này bằng Question (một câu cho cả phần "
                               "thiếu) rồi ghi câu trả lời kèm nguyên lời người dùng; không tự gen thêm."}, EXIT_USER
        run = store.load(kit)["runs"]["export"]
        reqs = M.open_requests(plan, M.units_of(run))
    if reqs:
        req = reqs[0]
        rel, doc = M.write_request(kit, run, plan, req)
        budget = M.issue(kit, req["id"])                  # counted when handed to the model, submitted or not
        run = store.load(kit)["runs"]["export"]
        units = M.units_of(run)
        from ..runner import retry
        return {"action": "generate", "stage": "masters", "request": req["id"], "method": req["method"],
                "attempt": req["attempt"], "request_file": kit.path(rel).as_posix(), "prompt": doc["prompt"],
                "references": [{"path": kit.path(r["path"]).as_posix(), "role": r["role"], "note": r["note"]}
                               for r in doc["references"]],
                "key_color": doc["key_color"], "expect": doc["expect"],
                "attempts_left": {cid: retry.left(units.get(cid)) for cid in req["names"]},
                "budget": budget, "open_requests": [r["id"] for r in reqs],
                "read": ["references/sprite.md#sinh-anh"],
                "then": cmd(kit, f"export add-image --request {req['id']} --file <IMAGE_FILE>"),
                "message": "Gọi image_gen MỘT lần với `prompt` và các ảnh trong `references` (demo đã duyệt + crop), "
                           "lưu ảnh rồi nộp bằng lệnh `then`. Được sửa câu chữ của prompt, không đổi `expect` và "
                           "màu nền khóa. Không sửa pixel bằng tay: tách nền, cắt, trim, 9-slice là việc của script."}, EXIT_MODEL
    if not M.finish(kit):
        raise GuiError("NEXT_LOOP", "Bước masters không kết thúc được.", EXIT_ROLE)
    return None


def _state_files(kit: paths.Kit, run: dict, st: dict) -> tuple[list[str], list[str]]:
    """Docs note (4): the PNGs named like a state the form did not ask for (sprite.unrequested_states).
    -> (files THIS run wrote itself, still as it wrote them: the script removes them; other files)."""
    names = {o.get("name") for p in st.get("problems") or [] if isinstance(p, dict)
             for o in p.get("offenders") or [] if isinstance(o, dict)}
    if not names:
        return [], []
    skip = {"inputs", "captures"}
    found = sorted(kit.rel(f) for f in kit.root.rglob("*.png")
                   if f.stem in names and not skip & {x.lower() for x in kit.rel(f).split("/")[:-1]}
                   and not kit.rel(f).startswith(".gui/"))
    wrote = {}
    for line in store.journal(kit):
        if line.get("run_id") == run.get("run_id"):
            for f in line.get("files") or []:
                wrote[f.get("path")] = f.get("after")
    own = [rel for rel in found if wrote.get(rel) is not None and wrote[rel] == kit.sha(rel)]
    return own, [rel for rel in found if rel not in own]


def _sprites(kit: paths.Kit, run: dict) -> Action | None:
    st = (run.get("stages") or {}).get("sprites") or {}
    run_cmd = cmd(kit, "export sprites")
    if st.get("status") == "blocked" and "STATE_NOT_REQUESTED" in (st.get("codes") or []):
        own, other = _state_files(kit, run, st)
        if own:                                           # the script made them: it removes them itself

            def drop(tx: store.Tx) -> None:
                for rel in own:
                    tx.delete(rel)

            store.update(kit, drop, "export.sprites.unrequested_removed", "export")
        if other:
            return {"action": "stop_report", "stage": "sprites", "code": "STATE_NOT_REQUESTED", "files": other,
                    "message": "Trong kit có ảnh mang tên trạng thái (pressed/disabled) mà form không yêu cầu, và "
                               "không phải do script tạo: " + ", ".join(other[:10]) + ". Báo người dùng chuyển các "
                               "file đó ra khỏi kit (không tự xóa), rồi gọi lại `export next`."}, EXIT_USER
        if own:
            return {"action": "run", "stage": "sprites", "run": run_cmd, "then": cmd(kit, "export next"),
                    "removed": own, "message": "Script đã tự bỏ các file trạng thái không được yêu cầu do chính nó "
                                               "tạo. Chạy lại lệnh `run` rồi gọi `export next`."}, EXIT_OK
    from . import triage as T

    if st.get("status") == "blocked" and st.get("codes") and not set(st["codes"]) <= set(T.PLAN_FIX_CODES):
        return _fix_blocked(kit, "sprites", st, "Tập sprite bị cổng chặn (" + ", ".join(st["codes"]) + "): sửa theo "
                            "`problems` (ví dụ gộp master trùng thành một component trong plan rồi nộp lại bằng "
                            "`export plan`), rồi chạy lệnh `then`. Không xóa hay sửa file trong kit bằng tay.",
                            write=paths.PLAN_DRAFT, then=run_cmd)
    return {"action": "run", "stage": "sprites", "run": run_cmd, "then": cmd(kit, "export next"),
            "message": "Chạy lệnh `run`: script cắt, chuẩn hóa kích thước (S2), đề xuất 9-slice và chạy mọi cổng sprite. "
                       "Rồi gọi `export next`."}, EXIT_OK


def _nine_doc(kit: paths.Kit, run: dict) -> dict:
    """export/nineslice_review.json of this run, keeping the 9-slices approved by the machine (nine_auto)."""
    old = kit.read_json_opt(paths.NINESLICE_REVIEW) or {}
    keep = {k: v for k, v in (old.get("elements") or {}).items() if isinstance(v, dict) and v.get("by") == "auto"}         if old.get("run_id") == run["run_id"] else {}
    return {"schema": "gui.nineslice_review/2", "run_id": run["run_id"], "elements": keep}


def _nine_auto_write(kit: paths.Kit, run: dict) -> int:
    """Luồng (09/12): the 9-slices nine_auto proves are written approved (approval_id "auto", with the
    evidence in export/nineslice_review.json), so S1 (sprite.nineslice_approved) holds without a page."""
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    auto = reviews.nine_auto(kit, run, manifest)
    todo = {k: ev for k, ev in auto.items()
            if manifest["elements"][k]["nine_slice"].get("status") != "approved"
            or manifest["elements"][k]["nine_slice"].get("approval_id") != "auto"}
    if not todo:
        return 0
    doc = _nine_doc(kit, run)
    for key, ev in auto.items():
        ns = manifest["elements"][key]["nine_slice"]
        ns["status"], ns["approval_id"] = "approved", "auto"
        doc["elements"][key] = {**ev, "approval_id": "auto", "borders": [ns["left"], ns["right"], ns["top"], ns["bottom"]]}

    def mutate(tx: store.Tx) -> None:
        rec = tx.write_json(paths.MANIFEST, manifest)
        tx.write_json(paths.NINESLICE_REVIEW, doc)
        _refresh_recorded(tx.state["runs"]["export"], paths.MANIFEST, rec["after"])

    store.update(kit, mutate, "export.nineslice_review.auto", "export")
    _auto(f"9-slice: {len(todo)} component co giãn đúng như kế hoạch bạn duyệt, máy dựng lại ở mọi cỡ khớp ảnh gốc. "
          "Tự duyệt.")
    return len(todo)


def _nineslice_review(kit: paths.Kit, run: dict) -> Action | None:
    _nine_auto_write(kit, run)
    run = store.load(kit)["runs"]["export"]
    d = reviews.decision(kit, run, "nineslice_review")
    if d["subjects"] == 0:
        machine.set_stage(kit, "export", "nineslice_review", "skipped",
                          reason="không có 9-slice nào cần người dùng duyệt"
                                 + (f" ({len(d['auto'])} 9-slice máy đã kiểm, tự duyệt)" if d["auto"] else ""),
                          step_text=(f"{len(d['auto'])} 9-slice tự duyệt" if d["auto"] else "không có 9-slice cần duyệt"))
        return None
    from . import sprites as SP

    if reviews.nine_merged(run) or not SP.nineslice_records(kit, run):
        # Luồng (08/12): a run that has no 9-slice answer yet asks them on the sprite page, together with the
        # sprites; assemble may use a proposed 9-slice for the preview, package still needs the signed answer
        # (sprite.nineslice_approved). A run that already answered on this page goes on as before.
        def merge(tx: store.Tx) -> None:
            tx.state["runs"]["export"]["nine_merged"] = True

        store.update(kit, merge, "export.nineslice_review.merged", "export")
        machine.set_stage(kit, "export", "nineslice_review", "skipped",
                          reason="9-slice được hỏi trên trang duyệt sprite", extra={"merged_into": "sprite_review"},
                          step_text=f"{d['subjects']} 9-slice sẽ được hỏi trên trang duyệt sprite")
        return None
    if d["status"] == "rejected":                         # "Không dùng 9-slice": the component becomes a fixed sprite
        names = [n["subject"] for n in d["rejected"]]

        def back(tx: store.Tx) -> None:
            r = tx.state["runs"]["export"]
            machine.reopen(r, "export", "sprites", "người dùng không dùng 9-slice cho " + ", ".join(names))
            r["step"] = "xuất lại sprite cố định cho component không dùng 9-slice"

        store.update(kit, back, "export.nineslice.rejected", "export")
        return None
    if d["status"] == "none":
        return {"action": "ask_review", "stage": "nineslice_review",
                "open": cmd(kit, "review open --stage nineslice_review"), "then": cmd(kit, "ask wait"),
                "waiting": d["undecided"],
                "message": f"Mở trang duyệt 9-slice ({len(d['undecided'])} component), đưa link cho người dùng, rồi gọi "
                           "`ask wait` (trả `wait_again` thì gọi lại ngay, không kết thúc lượt). 9-slice chỉ được dùng sau khi người dùng duyệt preview nhỏ nhất/lớn nhất (S1)."}, EXIT_USER
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    doc = _nine_doc(kit, run)
    for key, approval_id in d["approved"].items():
        ns = manifest["elements"][key]["nine_slice"]
        ns["status"], ns["approval_id"] = "approved", approval_id
        doc["elements"][key] = {"approval_id": approval_id, "canvas_sha256": ns["canvas_sha256"],
                                "borders": [ns["left"], ns["right"], ns["top"], ns["bottom"]]}

    def mutate(tx: store.Tx) -> None:
        tx.write_json(paths.MANIFEST, manifest)
        tx.write_json(paths.NINESLICE_REVIEW, doc)

    store.update(kit, mutate, "export.nineslice_review", "export")
    # The layout files are written by assemble, which comes after this step: while assemble is not current
    # they are the last run's (AS94 Shop 07/12: panel_catalog merged with its title is no 9-slice now, the old
    # layout still drew it as one and this step sent the model to `export sprites` for ever). Assemble and
    # package check the layouts they write; here only the approvals themselves.
    layouts = specs.run_layouts(kit.read_json_opt(paths.PLAN)) if _status(run, "assemble") == "passed" else []
    r = run_gate("sprite.nineslice_approved", {"kind": "kit", "path": kit.root}, facts={"layouts": layouts})
    if not r.ok:
        machine.set_stage(kit, "export", "nineslice_review", "blocked", reason="9-slice chưa đạt cổng S1",
                          extra={"codes": r.codes, "problems": [r.details.get("elements")]})
        return {"action": "fix", "stage": "nineslice_review", "read": ["references/sprite.md#ma-loi"], "codes": r.codes, "problems": r.details.get("elements"),
                "run": cmd(kit, "export sprites"),
                "message": "9-slice đã duyệt không còn khớp sprite (" + ", ".join(r.codes) + "): chạy lại `export sprites`."}, EXIT_GATE
    files = [manifest["elements"][k]["file"] for k in d["approved"]] + [
        p for k in d["approved"] for p in manifest["elements"][k]["nine_slice"]["preview"].values()]
    machine.set_stage(kit, "export", "nineslice_review", "passed", inputs=files,
                      outputs=[paths.NINESLICE_REVIEW, paths.MANIFEST], approvals=d["require"],
                      step_text=f"người dùng đã duyệt {len(d['approved'])} 9-slice")
    return None


def _assemble(kit: paths.Kit, run: dict) -> Action | None:
    from . import assemble as A

    st = (run.get("stages") or {}).get("assemble") or {}
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    layouts, missing = A.deliverable(plan, M.units_of(run))
    run_cmd = cmd(kit, "export assemble")
    if st.get("status") == "blocked" and st.get("codes") and "NINESLICE_NOT_APPROVED" not in st["codes"]:
        return _fix_blocked(kit, "assemble", st, "Bản ghép chưa đạt (" + ", ".join(st["codes"]) + "): sửa plan theo "
                            "`problems` rồi nộp lại bằng `export plan`, hoặc chạy lại lệnh `then` sau khi sửa.",
                            write=paths.PLAN_DRAFT, then=run_cmd)
    return {"action": "run", "stage": "assemble", "run": run_cmd, "then": cmd(kit, "export next"),
            "layouts": layouts, "not_delivered": [m["layout"] for m in missing],
            "message": "Chạy lệnh `run`: script ghép lại từng màn từ sprite và chữ, rồi đo từng component so với demo. "
                       "Rồi gọi `export next`."}, EXIT_OK


def _refresh_recorded(run: dict, rel: str, sha: str) -> None:
    """Inside a state write: a file the script itself rewrote without changing what a passed stage used
    from it (the 9-slice status in the manifest) keeps that stage passed: its recorded sha follows."""
    for st in (run.get("stages") or {}).values():
        if not isinstance(st, dict) or st.get("status") != "passed":
            continue
        hit = False
        for kind in ("inputs", "outputs"):
            for item in st.get(kind) or []:
                if isinstance(item, dict) and item.get("path") == rel:
                    item["sha256"], hit = sha, True
        if hit and isinstance(st.get("inputs"), list):
            st["inputs_sha"] = S.inputs_sha(st["inputs"])


def _nine_merged_answers(kit: paths.Kit, run: dict) -> tuple[bool, dict | None]:
    """The 9-slice answers given on the sprite page (merged run): a "Không dùng 9-slice" sends the
    component back to `sprites` as a fixed sprite; approved ones are written to the manifest."""
    nine = reviews.decision(kit, run, "nineslice_review")
    if nine["subjects"] == 0:
        return False, None
    if nine["status"] == "rejected":
        names = [n["subject"] for n in nine["rejected"]]

        def back(tx: store.Tx) -> None:
            r = tx.state["runs"]["export"]
            machine.reopen(r, "export", "sprites", "người dùng không dùng 9-slice cho " + ", ".join(names))
            r["step"] = "xuất lại sprite cố định cho component không dùng 9-slice"

        store.update(kit, back, "export.nineslice.rejected", "export")
        return True, None
    return False, nine


def _nine_write(kit: paths.Kit, run: dict, nine: dict) -> Action | None:
    """Merged run, every 9-slice approved: the manifest says so (S1), checked by the gate."""
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    doc = _nine_doc(kit, run)
    for key, approval_id in nine["approved"].items():
        ns = manifest["elements"][key]["nine_slice"]
        ns["status"], ns["approval_id"] = "approved", approval_id
        doc["elements"][key] = {"approval_id": approval_id, "canvas_sha256": ns["canvas_sha256"],
                                "borders": [ns["left"], ns["right"], ns["top"], ns["bottom"]]}

    def mutate(tx: store.Tx) -> None:
        rec = tx.write_json(paths.MANIFEST, manifest)
        tx.write_json(paths.NINESLICE_REVIEW, doc)
        _refresh_recorded(tx.state["runs"]["export"], paths.MANIFEST, rec["after"])

    store.update(kit, mutate, "export.nineslice_review", "export")
    r = run_gate("sprite.nineslice_approved", {"kind": "kit", "path": kit.root},
                 facts={"layouts": specs.run_layouts(kit.read_json_opt(paths.PLAN))})
    if r.ok:
        return None
    return {"action": "fix", "stage": "sprite_review", "read": ["references/sprite.md#ma-loi"], "codes": r.codes,
            "problems": r.details.get("elements"), "run": cmd(kit, "export sprites"),
            "message": "9-slice đã duyệt không còn khớp sprite (" + ", ".join(r.codes) + "): chạy lại `export sprites`."}, EXIT_GATE


def _sprite_review(kit: paths.Kit, run: dict) -> Action | None:
    from ..runner import retry

    if _nine_auto_write(kit, run):                        # a sprite made again after the 9-slice step: proved again
        run = store.load(kit)["runs"]["export"]
    merged = reviews.nine_merged(run)
    nine = None
    if merged:
        again, nine = _nine_merged_answers(kit, run)
        if again:
            return None
    d = reviews.decision(kit, run, "sprite_review")
    if d["status"] == "none" or (nine and nine["status"] == "none"):
        n9 = len(nine["undecided"]) if nine else 0
        return {"action": "ask_review", "stage": "sprite_review", "open": cmd(kit, "review open --stage sprite_review"),
                "then": cmd(kit, "ask wait"), "sprites": len(d["sprites"]),
                "needs_review": {name: row.get("needs_review") or [] for name, row in d["report"]["layouts"].items()},
                **({"nineslice": nine["undecided"]} if n9 else {}),
                "message": "Mở trang duyệt sprite (bảng sprite, từng màn ghép lại, các component máy đo thấy cần người "
                           "xem" + (f", và {n9} 9-slice" if n9 else "") + "), đưa link cho người dùng, rồi gọi `ask wait` "
                           "(trả `wait_again` thì gọi lại ngay, không kết thúc lượt). Chỉ người dùng bấm duyệt."}, EXIT_USER
    if d["status"] == "rejected":
        general = [n for n in d["notes"] if n["type"] != "component"]
        shown = {f"{lay}/{c}" for lay, row in d["report"]["layouts"].items() for c in row.get("shown") or []}
        refused = [n for n in d["notes"] if n["type"] == "component" and n["subject"] in shown]
        worded = [n for n in d["notes"] if (n.get("note") or "").strip()]
        if refused or worded:
            # M8 and the real run of 05/12: the user's words decide what to do with each refused component:
            # move / resize / stretch / re-layer it in the plan (no image), or draw it again (`redo`, one
            # image). A note on a whole screen or on the table names components too. Never regenerate
            # on a note that asks for a plan change ("ghép lại thôi, không gen lại hình").
            notes = [f"{n['component'] or n['subject']}: {n['note'] or '(không ghi chú)'}" for n in d["notes"]]
            why = {n["component"]: d["report"]["layouts"][n["layout"] or n["subject"].split("/")[0]]["components"]
                   [n["component"]].get("shown") for n in refused}
            code = "SHOWN_COMPONENT_REFUSED_BY_USER" if refused and not general else "SPRITES_REJECTED_BY_USER"
            named = sorted({n["component"] for n in d["notes"] if n["type"] == "component"})
            return {"action": "fix", "stage": "sprite_review",
                    "read": ["references/sprite.md#dua-ban-xem", "references/sprite.md#lop-truoc-sau"],
                    "codes": [code], "user_notes": notes, "shown": why,
                    "components": named or sorted(c["component"] for c in d["manifest"]["elements"].values()),
                    "write": paths.PLAN_DRAFT, "plan": paths.PLAN,
                    "plan_then": cmd(kit, f"export plan --from {paths.PLAN_DRAFT}"),
                    "then": cmd(kit, 'export redo --component <COMPONENT> --note "<USER_WORDS>"'),
                    "message": "Người dùng CHƯA chấp nhận (lời người dùng ở `user_notes`; ghi chú cho cả màn hay cả "
                               "bảng cũng nói về component cụ thể). Làm đúng theo từng ghi chú: đòi dời / đổi cỡ / kéo "
                               "dài (9-slice: stretchable.axes) / đổi lớp (z) / cho một phần nằm trước lớp khác "
                               "(`front` trên placement) thì sửa trong "
                               f"{paths.PLAN_DRAFT} (chép từ {paths.PLAN}) rồi nộp bằng lệnh `plan_then` (không tốn "
                               "ảnh); đòi vẽ lại thì gọi lệnh `then` cho component đó (tốn một lượt và một ảnh). Ghi chú "
                               "nói 'không gen lại' thì KHÔNG gọi `then`. Ghi chú không rõ thì hỏi lại người dùng; "
                               "không tự chọn, không tự duyệt thay."}, EXIT_GATE
        if not general:                                   # refused without a word: they go back (K8)
            def back(tx: store.Tx) -> None:
                r = tx.state["runs"]["export"]
                units = M.units_of(r)
                for n in d["notes"]:
                    if n["component"] in units and units[n["component"]]["status"] == "passed":
                        retry.fail(units[n["component"]], ["REJECTED_BY_USER"], "sprite_review", n.get("note") or "")
                machine.reopen(r, "export", "masters", "người dùng yêu cầu làm lại: "
                               + ", ".join(sorted({n["component"] for n in d["notes"]})))
                r["step"] = "làm lại component người dùng từ chối"

            store.update(kit, back, "export.sprite_review.rejected", "export")
            return None
        notes = [f"{n['subject']}: {n['note']}" for n in d["notes"]]
        return {"action": "fix", "stage": "sprite_review", "read": ["references/sprite.md#ma-loi"], "codes": ["SPRITES_REJECTED_BY_USER"], "user_notes": notes,
                "components": sorted(c["component"] for c in d["manifest"]["elements"].values()),
                "then": cmd(kit, 'export redo --component <COMPONENT> --note "<USER_WORDS>"'),
                "message": "Người dùng yêu cầu sửa (xem `user_notes`). Xác định component nào phải làm lại theo lời "
                           "người dùng rồi gọi lệnh `then` (lặp --component được); không tự duyệt thay."}, EXIT_GATE
    if nine:                                              # merged run: the 9-slice answers, all approved here
        bad = _nine_write(kit, run, nine)
        if bad:
            return bad
        d = reviews.decision(kit, store.load(kit)["runs"]["export"], "sprite_review")
    rec = d["set_record"]
    preview = next((a for a in rec["approved"]), None)
    doc = {"schema": "gui.sprite_quality/2", "run_id": run["run_id"], "approval_id": rec["id"], "elements": {}}
    for key, sha in d["sprites"].items():
        entry = d["manifest"]["elements"][key]
        doc["elements"][key] = {"file": entry["file"], "pixel_sha256": sha, "used_by": d["used"][key],
                                "visual_review": {"preview": preview, "reviewed_at": rec["at"], "sprite_sha256": sha,
                                                  "approval_id": rec["id"]}}

    def mutate(tx: store.Tx) -> None:
        tx.write_json(paths.SPRITE_REPORT, doc)

    store.update(kit, mutate, "export.sprite_review", "export")
    renders = [row["render"]["path"] for row in d["report"]["layouts"].values()]
    machine.set_stage(kit, "export", "sprite_review", "passed",
                      inputs=[d["manifest"]["elements"][k]["file"] for k in d["sprites"]] + renders,
                      outputs=[paths.SPRITE_REPORT] + ([paths.NINESLICE_REVIEW] if nine else []),
                      approvals=d["require"] + (nine["require"] if nine else []),
                      step_text=f"người dùng đã duyệt {len(d['sprites'])} sprite")
    return None


def redo(kit: paths.Kit, components: list[str], note: str) -> dict:
    """The user refused the sprite table or a screen on the review page and the model names, from the
    user's words, the components to make again. Only while that refusal is the answer in force."""
    from ..runner import retry

    run = machine._active_run(store.load(kit), "export")
    machine.require_stage(run, "export", "sprite_review")
    d = reviews.decision(kit, run, "sprite_review")
    if d["status"] != "rejected":
        raise GuiError("NOT_REJECTED", "Không có yêu cầu sửa nào của người dùng đang hiệu lực trên trang duyệt sprite.",
                       EXIT_ROLE, fix="Gọi `export next`.")
    if not str(note or "").strip():
        raise GuiError("EVIDENCE_MISSING", "Cần --note là lời người dùng.")
    units = M.units_of(run)
    names = list(dict.fromkeys(components))
    unknown = [c for c in names if c not in units or units[c]["status"] != "passed"]
    if unknown:
        raise GuiError("COMPONENT_UNKNOWN", "Component không có sprite đang chờ duyệt: " + ", ".join(unknown),
                       components=sorted(c for c, u in units.items() if u["status"] == "passed"))
    status = {}

    def back(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        us = M.units_of(r)
        for cid in names:
            status[cid] = retry.fail(us[cid], ["REJECTED_BY_USER"], "sprite_review", str(note).strip())
        machine.reopen(r, "export", "masters", "người dùng yêu cầu làm lại: " + ", ".join(names))
        r["step"] = "làm lại component người dùng từ chối"

    store.update(kit, back, "export.redo", "export")
    return {"components": names, "status": status, "user_notes": [n["note"] for n in d["notes"]]}


def regen(kit: paths.Kit, components: list[str], note: str, evidence: str | None = None) -> dict:
    """The model looked at the sprite and the demo and says the IMAGE is wrong after all (another
    shape, other proportions than the fully visible object): components that wait for a plan fix
    go back to `generate`. This uses one attempt (K8) and one image each, like any failed image."""
    from ..runner import retry

    run = machine._active_run(store.load(kit), "export")
    machine.require_stage(run, "export", "masters")
    if not str(note or "").strip():
        raise GuiError("EVIDENCE_MISSING", "Cần --note: ảnh gen sai ở đâu so với demo.")
    waiting = {p["component"] for p in M.plan_fixes(kit, run)}
    names = list(dict.fromkeys(components))
    units_now = M.units_of(run)
    stopped = {cid for cid, u in units_now.items() if u.get("status") == "stopped"}
    # user 07/12: blocked at assemble by a skill fault fixed since (masks, font, drawn edges): opened again
    # with the user's words even before K8 stopped them, and measured again with the master they have
    at_assemble = {cid for cid, u in units_now.items() if u.get("status") == "retry" and u.get("attempts")
                   and u["attempts"][-1].get("stage") == "assemble"}
    if evidence is not None and str(evidence).strip():
        # user 06/12: K8 stopped a component because of a skill fault that is fixed now; the user's own
        # words open it again (the failed attempts stay, marked excused, and K8 starts over)
        bad = [c for c in names if c not in stopped | at_assemble]
        if bad:
            raise GuiError("COMPONENT_NOT_STOPPED", "--evidence chỉ dùng để mở lại component K8 đã dừng hoặc bị chặn "
                           "ở bước ghép: " + ", ".join(bad), components=sorted(stopped | at_assemble))
        index = (kit.read_json_opt(paths.MASTERS) or {}).get("components") or {}
        kept: list[str] = []
        # user 07/12: an image the cutter blocked by a fault fixed since (AS94 Shop panel_catalog: its navy
        # header line read as cyan, KEY_CONFLICT) is cut again from the image handed in: no new image
        run0 = store.load(kit)["runs"]["export"]
        recut = {}
        for cid in names:
            last = (units_now[cid].get("attempts") or [{}])[-1]
            if last.get("stage") == "masters":
                got = M._recut(kit, run0, cid, last)
                if got is not None:
                    recut[cid] = got

        def reopen(tx: store.Tx) -> None:
            r = tx.state["runs"]["export"]
            for cid in names:
                unit = M.units_of(r)[cid]
                last = unit["attempts"][-1] if unit.get("attempts") else {}
                retry.excuse(unit, str(evidence).strip(), str(note).strip())
                master = index.get(cid)
                if cid in recut:
                    att = unit["attempts"][-1]
                    att.pop("excused", None)
                    att["recheck"] = {"rule": "user", "quote": str(evidence).strip(),
                                      "codes": list(att.get("codes") or []), "at": io.now()}
                    att["codes"], att["stage"] = [], None
                    M._write_masters(tx, kit, r, {cid: recut[cid][0]}, recut[cid][1])
                    unit.pop("use", None)
                    unit.pop("stopped_because", None)
                    unit["status"] = "cut"
                    kept.append(cid)
                elif last.get("stage") == "assemble" and master and kit.sha(master["path"]) == master.get("sha256"):
                    # its sprite passed every sprite gate: assembled again from the master it has, no new image.
                    # The attempt in use is measured again (like M.recheck_assemble), not excused: it still counts
                    att = unit["attempts"][-1]
                    att.pop("excused", None)
                    att["recheck"] = {"rule": "user", "quote": str(evidence).strip(),
                                      "codes": list(att.get("codes") or []), "at": io.now()}
                    att["codes"], att["stage"] = [], None
                    n = master.get("attempt")
                    if isinstance(n, int) and n != len(unit["attempts"]):
                        unit["use"] = n
                    unit["status"] = "cut"
                    kept.append(cid)
            machine.reopen(r, "export", "masters", "người dùng mở lại K8: " + ", ".join(names))
            r["step"] = ("dùng lại ảnh / master sẵn có: " + ", ".join(kept)) if kept and len(kept) == len(names)                 else "gen lại component người dùng cho mở lại sau khi sửa skill"

        store.update(kit, reopen, "export.regen.reopened", "export")
        units = M.units_of(store.load(kit)["runs"]["export"])
        return {"components": names, "status": {c: units[c]["status"] for c in names},
                "reassembled_from_master": kept, "images_needed": [c for c in names if c not in kept],
                "attempts_left": {c: retry.left(units.get(c)) for c in names}, "excused_by": str(evidence).strip()}
    unknown = [c for c in names if c not in waiting]
    if unknown:
        raise GuiError("COMPONENT_UNKNOWN", "Component không ở trạng thái chờ sửa plan: " + ", ".join(unknown),
                       components=sorted(waiting),
                       fix="Gọi `export next`; `export regen` chỉ dùng cho component mà action `fix` sửa plan nêu.")
    status = {}

    def back(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        us = M.units_of(r)
        for cid in names:
            unit = us[cid]
            codes = list(unit["plan_fix"]["gate_codes"])
            unit.pop("plan_fix", None)
            for att in unit["attempts"]:
                att["triage"] = "image"                    # the model judged the image: `recover` never takes it again
            status[cid] = retry.fail(unit, codes, "regen", str(note).strip())
        machine.reopen(r, "export", "masters", "ảnh gen sai hình, gen lại: " + ", ".join(names))
        r["step"] = "gen lại component có ảnh sai hình so với demo"

    store.update(kit, back, "export.regen", "export")
    units = M.units_of(store.load(kit)["runs"]["export"])
    return {"components": names, "status": status, "attempts_left": {cid: retry.left(units.get(cid)) for cid in names}}


def _plan_fix(kit: paths.Kit, run: dict) -> Action | None:
    """Sprites that are clean but that the plan on disk does not describe (triage.py): the plan is
    corrected, nothing is generated again and no attempt is used. Checked before any production
    stage, so no image is asked for while the plan is known to be wrong."""
    from . import triage as T

    if not kit.path(paths.PLAN).is_file():
        return None
    problems = M.plan_fixes(kit, run)
    if not problems:
        return None
    st = (run.get("stages") or {}).get("sprites") or {}
    if st.get("status") == "blocked":                      # what the sprite SET needs of the plan, in the same round
        problems = problems + [p for p in st.get("problems") or [] if isinstance(p, dict) and p.get("gate")]
    codes = sorted({c for p in problems for c in p["codes"]})
    return {"action": "fix", "stage": "plan", "found_at": run.get("stage"), "codes": codes, "problems": problems,
            "write": paths.PLAN_DRAFT, "schema": plan.SCHEMA, "plan": paths.PLAN,
            "read": ["references/sprite.md#sua-plan-khi-sprite-sach", "references/sprite.md#ma-loi"],
            "then": cmd(kit, f"export plan --from {paths.PLAN_DRAFT}"),
            "regen": cmd(kit, 'export regen --component <COMPONENT> --note "<WHY>"'),
            "budget": M.budget(kit, run), "images_reused": True,
            "message": T.fix_action_text([p for p in problems if p.get("component")])
                       + (" Trong cùng lần sửa này xử lý luôn các mục còn lại của `problems` (theo `fix` của từng mục)."
                          if any(not p.get("component") for p in problems) else "")}, EXIT_GATE


def _withdraw_budget_question(kit: paths.Kit, q: dict) -> bool:
    """The question "may I generate N more images?" is taken back by the script when the images are
    not needed any more (the components were recovered from images already handed in, or their plan
    must be corrected first). An answered or other question is never touched."""
    run = store.load(kit)["runs"]["export"]
    asked = (run.get("image_gen") or {}).get("question") or {}
    if q.get("channel") != "question" or q.get("id") != asked.get("id") or not kit.path(paths.PLAN).is_file():
        return False
    M.sync_requests(kit)
    run = store.load(kit)["runs"]["export"]
    if not M.plan_fixes(kit, run) and M.shortfall(kit, run) > 0:
        return False
    pending.withdraw(kit, q["id"], "không còn cần gen thêm ảnh: dùng lại ảnh đã nộp / phải sửa plan trước")

    def forget(tx: store.Tx) -> None:
        tx.state["runs"]["export"]["image_gen"].pop("question", None)

    store.update(kit, forget, "export.image_budget.withdrawn", "export")
    return True


def _psd(stage: str):
    """Stages psd_build / psd_qa / psd_review (export/psd_stages.py): skipped when the form has no screen_psd."""
    def handler(kit: paths.Kit, run: dict) -> Action | None:
        from . import psd_stages as PSDS

        return {"psd_build": PSDS.next_build, "psd_qa": PSDS.next_qa, "psd_review": PSDS.next_review}[stage](kit, run, cmd)
    return handler


def _package(kit: paths.Kit, run: dict) -> Action | None:
    st = (run.get("stages") or {}).get("package") or {}
    from . import package as PK

    try:                                   # `export package` would refuse: say so now instead of sending the model there again
        PK.check_integrity()
    except GuiError as exc:
        return {"action": "stop_report", "stage": "package", "code": exc.code, "integrity": exc.extra.get("integrity"),
                "message": exc.message + " Dừng và báo người dùng; không sửa file của skill, không chạy lại "
                           "`export package`."}, EXIT_GATE
    old = PK.old_delivery(kit, run)        # another run's delivery: moved to export/archive by `export package`, no question
    run_cmd = cmd(kit, "export package")
    if st.get("status") == "blocked" and st.get("codes"):
        return _fix_blocked(kit, "package", st, "Gói giao bị cổng chặn (" + ", ".join(st["codes"]) + "); chưa có gì "
                            "được giao. Xem `problems`, sửa nguyên nhân rồi chạy lại lệnh `then`.", then=run_cmd)
    moved = (f" Bản giao cũ của lượt {old['run_id'] or 'trước'} ({old['files']} file) sẽ được chuyển sang "
             f"{PK.archive_dir(kit, old)}, không bị xóa; báo người dùng điều này." if old else "")
    return {"action": "run", "stage": "package", "run": run_cmd, "then": cmd(kit, "export next"),
            "message": "Chạy lệnh `run`: script dựng gói giao và chạy các cổng delivery. Rồi gọi `export next`." + moved}, EXIT_OK


def _report(kit: paths.Kit, run: dict) -> Action | None:
    from . import report

    report.write(kit)
    return None


HANDLERS = {"intake": _intake, "brief": _brief, "prepare": _prepare, "plan": _plan, "plan_review": _plan_review,
            "masters": _masters, "sprites": _sprites, "nineslice_review": _nineslice_review, "assemble": _assemble,
            "sprite_review": _sprite_review, "psd_build": _psd("psd_build"), "psd_qa": _psd("psd_qa"),
            "psd_review": _psd("psd_review"), "package": _package, "report": _report}
_PRODUCTION = ("masters", "sprites", "nineslice_review", "assemble", "sprite_review", "package")


def _ledger_guard(kit: paths.Kit, run: dict) -> tuple[Action | None, dict | None]:
    """At the start of every `next`: a damaged approval book stops the run; a review stage the state
    calls passed (or skipped) whose approvals are not in force is opened again. What each stage needs
    is rebuilt from the kit's files (export/required.py), never read from the state (review 4, A1).
    -> (action to return or None, what the reopening write found stale or None)."""
    from ..ask import approvals as AP
    from . import required

    book = AP.status(kit.root)
    if book["status"] == "invalid":
        return ({"action": "stop_report", "stage": run.get("stage"), "code": "LEDGER_INVALID", "codes": book["codes"],
                 "message": "Sổ duyệt của kit không còn hợp lệ (" + ", ".join(book["codes"]) + "). Dừng và báo "
                            "người dùng; không lần duyệt nào còn được tính."}, EXIT_USER), None
    hit = required.lost(kit, run)
    if hit:
        def back(tx: store.Tx) -> None:
            machine.reopen(tx.state["runs"]["export"], "export", hit["stage"],
                           "bản ghi duyệt không còn hiệu lực: " + ", ".join(hit["codes"]))

        tx = store.update(kit, back, "export.next.approval_lost", "export")
        return None, tx.data.get("stale", {}).get("export")
    return None, None


def _lost_layouts(plan: dict, units: dict) -> tuple[list[dict], list[str]]:
    """(screens that need a component K8 stopped, with the reason; the other layouts)."""
    from ..runner import specs

    stopped = {cid for cid, u in units.items() if u.get("status") == "stopped"}
    lost, kept = [], []
    for layout, target in plan["targets"].items():
        here = sorted({specs.source_of(plan, cid) for cid, c in plan["components"].items()
                       if layout in specs.layouts_of(c)} & stopped)
        if here:
            lost.append({"layout": layout, "screen": target["screen"], "components": here,
                         "reason": "; ".join(f"{c}: {', '.join(units[c].get('stopped_because') or [])}" for c in here)})
        else:
            kept.append(layout)
    return lost, kept


def _nothing_left(kit: paths.Kit, run: dict) -> Action | None:
    """Đ6: when every screen needs a stopped component there is nothing to deliver; the run cannot go on."""
    if not any(u.get("status") == "stopped" for u in M.units_of(run).values()):
        return None
    lost, kept = _lost_layouts(kit.read_json(paths.PLAN, "gui.plan/2"), M.units_of(run))
    if kept:
        return None
    return {"action": "stop_report", "stage": run.get("stage"), "code": "NOTHING_DELIVERABLE", "not_delivered": lost,
            "message": "Không còn màn nào đủ sprite đạt để giao (K8 đã dừng các component trong `not_delivered`). "
                       "Báo người dùng lý do từng màn và hỏi hướng: chạy lại $export với ảnh/phạm vi khác, hoặc "
                       "$reset. Không giao bản chưa đạt (Đ6)."}, EXIT_USER


def _stopped(kit: paths.Kit, run: dict) -> Action | None:
    """K8 / Đ6: a component that used its three attempts is reported ONCE, then the run goes on
    with the screens that do not need it."""
    units = M.units_of(run)
    fresh = sorted(cid for cid, u in units.items() if u.get("status") == "stopped" and not u.get("reported"))
    if not fresh:
        return None
    from ..runner import retry

    lost, kept = _lost_layouts(kit.read_json(paths.PLAN, "gui.plan/2"), units)

    def mark(tx: store.Tx) -> None:
        for cid in fresh:
            M.units_of(tx.state["runs"]["export"])[cid]["reported"] = True

    store.update(kit, mark, "export.stop_report", "export")
    plan_stuck = sorted(cid for cid in fresh if "PLAN_FIX_NOT_CONVERGED" in (units[cid].get("stopped_because") or []))
    return {"action": "stop_report", "stage": run.get("stage"), "code": "RETRY_BUDGET_USED",
            "components": {cid: {"codes": units[cid].get("stopped_because") or [],
                                 "attempts": retry.history(units[cid])} for cid in fresh},
            "not_delivered": lost, "still_in_progress": kept, "then": cmd(kit, "export next"),
            "message": "Đã thử đủ số lần (K8: lần 2 cùng cách, lần 3 đổi cách) mà các component trong `components` vẫn "
                       "không đạt: dừng làm chúng. Báo người dùng từng component kèm lý do. Các màn trong "
                       "`not_delivered` sẽ không được giao (Đ6); gọi `export next` để làm tiếp các màn còn lại."
                       + (" Riêng " + ", ".join(plan_stuck) + ": sprite sạch nhưng plan sửa nhiều vòng vẫn không khớp "
                          "(không tốn thêm ảnh); báo người dùng để cùng xem lại box / trục giãn." if plan_stuck else "")}, EXIT_USER


_NOTE_STAGES = ("plan", "masters", "sprites")
_NOTE_ACTIONS = ("run", "fix", "generate", "author")


def _carry_user_notes(kit: paths.Kit, run: dict, out: dict) -> None:
    """What the user typed when refusing on a review page goes with EVERY later action, word for
    word (`user_notes`: lines; `user_notes_from`: page, component, answer, approval id), for as long
    as it is in force (reviews.user_notes). While the production stage it sent the run back to is
    open, the message says to follow the note BEFORE the automatic proposal of the action: a note
    like "ads không cần xuất" next to "Không dùng 9-slice" means the plan must change, not that a
    fixed sprite must be built (real run AS94, 05/12)."""
    if out.get("action") in ("done", "stop_report"):
        return
    notes = reviews.user_notes(kit, run)
    if not notes:
        return
    have = [n for n in out.get("user_notes") or [] if isinstance(n, str)]
    out["user_notes"] = have + [n["text"] for n in notes if n["text"] not in have]
    out["user_notes_from"] = [{k: n[k] for k in ("page", "component", "answer", "note", "approval_id", "at")}
                              for n in notes]
    loud = out.get("stage") in _NOTE_STAGES and out.get("action") in _NOTE_ACTIONS
    if out.get("stage") == "plan_review" and out.get("action") == "ask_review":
        # the plan waiting for the user's approval still holds a component the user wrote a note about
        loud = True
        out["message"] = ("Kế hoạch đang chờ duyệt vẫn còn component mà người dùng đã ghi chú: nếu ghi chú đòi đổi kế "
                          "hoạch thì sửa và nộp lại TRƯỚC khi đưa trang duyệt (script tự đóng trang của kế hoạch cũ). "
                          ) + out["message"]
    if loud:
        out.setdefault("plan_write", paths.PLAN_DRAFT)
        out.setdefault("plan_then", cmd(kit, f"export plan --from {paths.PLAN_DRAFT}"))
        out["message"] = ("NGƯỜI DÙNG ĐÃ GHI CHÚ khi từ chối trên trang duyệt (nguyên văn trong `user_notes`, kèm "
                          "component). Làm theo ghi chú đó TRƯỚC, rồi mới tới đề xuất tự động của action này: ghi chú đòi "
                          "đổi kế hoạch (bỏ component, khai vùng giữ chỗ không xuất ở `placeholders`, đổi box...) thì "
                          f"sửa {paths.PLAN_DRAFT} và nộp bằng lệnh `plan_then` thay cho phần còn lại; ghi chú chỉ giải "
                          "thích lựa chọn thì làm tiếp như dưới đây. Không rõ ý thì hỏi lại người dùng, không tự đoán. "
                          ) + out["message"]


def next_action(kit: paths.Kit) -> Action:
    state = store.load(kit)
    run = state["runs"].get("export")
    if state.get("current") != "export" or not run or run.get("status") != "active":
        raise GuiError("RUN_NOT_ACTIVE", "Lệnh export chưa chạy; gọi `export begin` trước.", EXIT_ROLE,
                       current=state.get("current"), run=cmd(kit, "export begin"))
    from ..state import delegation

    granted = delegation.sync(kit)                 # Q4: the delegation in force, read from the signed ledger
    if M.units_of(run) and kit.path(paths.PLAN).is_file() and kit.path(paths.EXPORT_SOURCES).is_file():
        M.recover(kit)                             # an image already handed in is used before a new one is asked for
        M.recheck_assemble(kit)                    # M8: blocked at assemble by an older version: measured once more
    q = pending.waiting(kit)
    if q and _withdraw_budget_question(kit, q):
        q = None
    guard, stale = (None, None) if q else _ledger_guard(kit, run)   # first: a state claiming approvals it lacks
    if S.find_stale(kit.root, "export", store.load(kit)["runs"]["export"]):   # an input/output changed since a stage passed
        tx = store.update(kit, lambda tx: None, "export.next.stale", "export")
        stale = tx.data.get("stale", {}).get("export")
    if q:
        out, code = _waiting(kit, q)
    elif guard:
        out, code = guard
    else:
        out, code = None, EXIT_OK
        AUTO.clear()
        for _ in range(3 * len(S.EXPORT_STAGES)):
            run = store.load(kit)["runs"]["export"]
            stage = _first_open(run)
            if stage is None:
                out = {"action": "done", "stage": None, "run": cmd(kit, "export done"), "report": paths.REPORT_TEXT,
                       "message": "Mọi bước đã xong. Đọc báo cáo trong `report` cho người dùng rồi gọi `export done`."}
                break
            got = (_stopped(kit, run) or _nothing_left(kit, run) or _plan_fix(kit, run)) if stage in _PRODUCTION else None
            if got is None:
                got = HANDLERS[stage](kit, run)
            if got is not None:
                out, code = got
                break
        if out is None:
            raise GuiError("NEXT_LOOP", "`next` không tìm được bước tiếp theo.", EXIT_ROLE)
    run = store.load(kit)["runs"]["export"]
    out = {"ok": code != EXIT_GATE and out["action"] != "stop_report", **out, "run_id": run["run_id"],
           "stages": {n: _status(run, n) for n in S.EXPORT_STAGES if _status(run, n) != "pending"}}
    _carry_user_notes(kit, run, out)
    if AUTO:
        out["auto_passed"] = list(AUTO)
        out["message"] = ("Báo người dùng MỘT dòng cho mỗi mục `auto_passed` (bước tự qua, không có gì để quyết; không "
                          "mở trang). ") + out["message"]
        AUTO.clear()
    if granted:
        out["delegation"] = [{k: d.get(k) for k in ("id", "scope", "limits", "expires_at")} for d in granted]
    if stale:
        out["stale"] = stale
        out["message"] = (f"Đầu vào của bước {stale['stage']} đã đổi nên các bước {', '.join(stale['marked'])} "
                          "phải làm lại. ") + out["message"]
    return out, code
