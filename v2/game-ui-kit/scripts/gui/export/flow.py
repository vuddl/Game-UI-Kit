"""`export next`: read the state, re-check the inputs, return ONE action (design 4.2).

Actions: run (call the CLI command given), author (write a file by its
schema, then hand it in), generate, ask_form / ask_review (open the page,
give the link, call `ask wait`), ask_question, fix (a gate blocks: codes and
how to repair), stop_report (tell the user and stop), done.
Exit code of the action: 0 run/done, 2 fix, 3 ask_*/stop_report, 4 author/generate.

Stages the script can finish alone are finished inside `next` (a stage is
recorded only by these handlers and by the business commands; there is no
command that sets a stage). This slice goes up to plan_review (E5).
"""

from __future__ import annotations

from ..kit import paths
from ..kit.errors import EXIT_GATE, EXIT_MODEL, EXIT_OK, EXIT_ROLE, EXIT_USER, GuiError
from ..runner.run_gate import run_gate
from ..state import machine, pending, store
from ..state import stages as S
from . import intake, plan, reviews

Action = tuple[dict, int]
NOT_BUILT = ("masters", "sprites", "nineslice_review", "assemble", "sprite_review", "psd_build", "psd_qa",
             "psd_review", "package", "report")


def cmd(kit: paths.Kit, text: str) -> str:
    return f'gui.py {text} --kit "{kit.root.as_posix()}"'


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
                "then": cmd(kit, f'question answer --id {q["id"]} --value <giá trị> --evidence "<lời người dùng>"'),
                "message": "Đang chờ người dùng trả lời câu hỏi này. Hỏi lại đúng câu đó bằng Question; "
                           "không tự chọn thay."}, EXIT_USER
    stage = (q.get("blocks") or {}).get("stage")
    review = q.get("form") == "review"
    reopen = cmd(kit, f"review open --stage {stage}" if review else f"ask open {q.get('form')}")
    out = {"action": "ask_review" if review else "ask_form", "stage": stage, "question": q.get("id"),
           "then": cmd(kit, "ask wait")}
    if server.alive(q):
        out.update(url=q.get("url"), message="Trang đang mở và chờ người dùng. Đưa lại link này rồi gọi `ask wait`; "
                                             "không trả lời thay người dùng.")
    else:
        out.update(open=reopen, message="Trang đã đóng mà chưa có câu trả lời. Mở lại bằng lệnh `open`, "
                                        "đưa link cho người dùng rồi gọi `ask wait`.")
    return out, EXIT_USER


# ------------------------------------------------------------------- stages

def _ask_form(kit: paths.Kit, stage: str, why: str) -> Action:
    waiting = intake.drafts(kit)
    return {"action": "ask_form", "stage": stage, "form": "export", "open": cmd(kit, "ask open export"),
            "then": cmd(kit, "ask wait"), "draft_images": waiting,
            "add_source": cmd(kit, "export add-source --file <ảnh trong chat>"),
            "message": why + " Ảnh người dùng dán trong chat: chép vào form bằng `export add-source` trước khi mở. "
                             "Mở form, đưa link cho người dùng, rồi gọi `ask wait`. Không điền thay người dùng."}, EXIT_USER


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
    machine.set_stage(kit, "export", "brief", "blocked", reason="brief export chưa đạt",
                      extra={"codes": codes}, step_text="brief export chưa đạt")
    return {"action": "fix", "stage": "brief", "codes": codes, "problems": details.get("problems") or details,
            "open": cmd(kit, "ask open export"), "then": cmd(kit, "ask wait"),
            "message": "Brief export chưa đạt (" + ", ".join(codes) + "). Brief và bản ghi duyệt chỉ do form ghi: "
                       "mở lại form export để người dùng gửi lại; không sửa briefs/export.json bằng tay."}, EXIT_GATE


def _prepare(kit: paths.Kit, run: dict) -> Action | None:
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
                "user_notes": notes,
                "message": ("Người dùng yêu cầu sửa kế hoạch: sửa theo `user_notes`" if notes else
                            "Kế hoạch bị cổng data.component_plan chặn: sửa từng mục trong `problems`")
                           + f" trong {paths.PLAN_DRAFT}, rồi nộp lại bằng lệnh `then`."}, EXIT_GATE
    stale = st.get("stale_because")
    return {"action": "author", **common, "targets": targets, "requested_states": sources["requested_states"],
            "fields": plan.FIELDS, "rules": plan.RULES, "read": ["references/sprite.md#lap-ke-hoach"],
            "stale_because": stale,
            "message": ("Kế hoạch cũ không còn khớp đầu vào. " if stale else "")
                       + "Xem từng ảnh trong `targets`, viết kế hoạch component vào "
                       + f"{paths.PLAN_DRAFT} theo `fields` và `rules`, rồi nộp bằng lệnh `then`. "
                         "Chưa gen ảnh nào ở bước này."}, EXIT_MODEL


def _plan_review(kit: paths.Kit, run: dict) -> Action | None:
    d = reviews.decision(kit, run)
    if not d["ledger_ok"] and d["ledger_codes"] not in (["LEDGER_MISSING"], ["LEDGER_KEY_MISSING"]):
        return {"action": "stop_report", "stage": "plan_review", "code": "LEDGER_INVALID", "codes": d["ledger_codes"],
                "message": "Sổ duyệt của kit không còn hợp lệ (" + ", ".join(d["ledger_codes"]) + "). Dừng và báo "
                           "người dùng; không lần duyệt nào còn được tính."}, EXIT_USER
    if d["status"] == "rejected":
        notes = [f"{n['layout'] or 'tổng quan'}: {n['note']}" for n in d["notes"]]
        machine.set_stage(kit, "export", "plan", "blocked", reason="người dùng yêu cầu sửa kế hoạch",
                          extra={"codes": ["PLAN_REJECTED_BY_USER"], "review_notes": notes,
                                 "rejected_plan_sha256": d["plan_sha256"]},
                          step_text="người dùng yêu cầu sửa kế hoạch")
        return None
    if d["status"] == "approved":
        doc = {"schema": "gui.plan_review/2", "run_id": run["run_id"], "plan_sha256": d["plan_sha256"],
               "image_gen_max": d["image_gen_max"], "approvals": d["require"]}

        def mutate(tx: store.Tx) -> None:
            tx.write_json(paths.PLAN_REVIEW, doc)

        store.update(kit, mutate, "export.plan_review", "export")

        def budget(tx, run_, rec) -> None:
            run_["image_gen"]["approved_max"] = d["image_gen_max"]          # Q3

        machine.set_stage(kit, "export", "plan_review", "passed", inputs=[paths.PLAN], outputs=[paths.PLAN_REVIEW],
                          approvals=d["require"], tx_hook=budget,
                          step_text=f"người dùng đã duyệt kế hoạch ({d['image_gen_max']} ảnh)")
        return None
    plan_doc = kit.read_json(paths.PLAN)
    return {"action": "ask_review", "stage": "plan_review", "open": cmd(kit, "review open --stage plan_review"),
            "then": cmd(kit, "ask wait"), "summary": plan.summary(plan_doc),
            "message": f"Mở trang duyệt kế hoạch (số ảnh sẽ gen: {plan_doc['image_gen_total']}), đưa link cho người "
                       "dùng, rồi gọi `ask wait`. Trang do script dựng từ kế hoạch; chỉ người dùng bấm duyệt."}, EXIT_USER


HANDLERS = {"intake": _intake, "brief": _brief, "prepare": _prepare, "plan": _plan, "plan_review": _plan_review}


def next_action(kit: paths.Kit) -> Action:
    state = store.load(kit)
    run = state["runs"].get("export")
    if state.get("current") != "export" or not run or run.get("status") != "active":
        raise GuiError("RUN_NOT_ACTIVE", "Lệnh export chưa chạy; gọi `export begin` trước.", EXIT_ROLE,
                       current=state.get("current"), run=cmd(kit, "export begin"))
    stale = None
    if S.find_stale(kit.root, "export", run):          # an input or an output changed since a stage passed
        tx = store.update(kit, lambda tx: None, "export.next.stale", "export")
        stale = tx.data.get("stale", {}).get("export")
    q = pending.waiting(kit)
    if q:
        out, code = _waiting(kit, q)
    else:
        out, code = None, EXIT_OK
        for _ in range(len(S.EXPORT_STAGES) + 2):
            run = store.load(kit)["runs"]["export"]
            stage = _first_open(run)
            if stage is None:
                out = {"action": "done", "stage": None, "run": cmd(kit, "export done"),
                       "message": "Mọi bước đã xong. Gọi `export done`."}
                break
            handler = HANDLERS.get(stage)
            if handler is None:
                out, code = {"action": "stop_report", "stage": stage, "code": "STAGE_NOT_IMPLEMENTED",
                             "done_stages": [n for n in S.EXPORT_STAGES if _status(run, n) == "passed"],
                             "message": f"Đã xong tới bước duyệt kế hoạch. Bước {stage} (sản xuất sprite) chưa có "
                                        "trong bản skill này: báo người dùng và dừng; không tự gen ảnh ngoài quy trình."}, EXIT_USER
                break
            got = handler(kit, run)
            if got is not None:
                out, code = got
                break
        if out is None:
            raise GuiError("NEXT_LOOP", "`next` không tìm được bước tiếp theo.", EXIT_ROLE)
    run = store.load(kit)["runs"]["export"]
    out = {"ok": code != EXIT_GATE and out["action"] != "stop_report", **out, "run_id": run["run_id"],
           "stages": {n: _status(run, n) for n in S.EXPORT_STAGES if _status(run, n) != "pending"}}
    if stale:
        out["stale"] = stale
        out["message"] = (f"Đầu vào của bước {stale['stage']} đã đổi nên các bước {', '.join(stale['marked'])} "
                          "phải làm lại. ") + out["message"]
    return out, code
