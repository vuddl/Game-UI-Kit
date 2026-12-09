"""The screen PSD inside `$export2` (plan P5): stages psd_build, psd_qa, psd_review.

Only when the signed export form asks for "screen_psd"; otherwise the three stages are skipped.

    psd_build   `export psd-build`: one PSD per assembled screen (psd/build.py) in the Photoshop the
                user chose in the form. Before it, the model may write shape recipes for structural UI
                (`psd recipe draft | check | add`); a component without a recipe is a Smart Object
                marked "chưa native" (K9). A failed build blocks with its codes.
    psd_qa      `export psd-qa`: render + edit trials + per-component fidelity against the assembled
                screen the user approved (psd/qa.py). Writes export/psd_qa.json (runner-written, like
                the assemble report): per layout the PSD's sha256, blocked and needs_review components.
                A blocked component goes back to the build (better recipe, or no recipe).
    psd_review  a review page: the approved assembled screen next to the PSD's render, and every
                component the measure asks a person to look at. Nothing to look at: skipped, said why.
"""

from __future__ import annotations

from pathlib import Path

from ..kit import paths
from ..kit.errors import EXIT_GATE, EXIT_OK, EXIT_USER, GuiError
from ..state import machine, store

FORMAT = "screen_psd"
QA_FILE = "export/psd_qa.json"
WORK_REVIEW = "export/work/psd_review"


def wanted(kit: paths.Kit) -> bool:
    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    return FORMAT in (brief.get("formats") or [])


def photoshop(kit: paths.Kit) -> tuple[dict, bool]:
    """(the Photoshop the user chose in the form, consent to turn off its script warning)."""
    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    ps = brief.get("photoshop") or {}
    if not ps.get("path"):
        raise GuiError("PHOTOSHOP_NOT_CHOSEN", "Form export chưa chọn bản Photoshop: mở lại form.", EXIT_USER)
    from ..psd import photoshop as PS

    try:                     # the exe itself says its label / product / version (the form keeps the year only)
        selected = PS.inspect_photoshop(ps["path"])
    except ValueError as exc:
        raise GuiError("PHOTOSHOP_NOT_FOUND", f"Bản Photoshop đã chọn trong form không dùng được: {exc} Mở lại form "
                       "để chọn lại; không tự chuyển sang bản khác.", EXIT_USER)
    return {**selected, "path": ps["path"]}, bool(ps.get("consent_id"))


def layouts(kit: paths.Kit) -> list[str]:
    return sorted(kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")["layouts"])


def no_recipe(kit: paths.Kit) -> list[str]:
    """Structural components (shape roles) that have no checked recipe: candidates for `psd recipe`."""
    from ..psd import ops as O
    from ..psd import recipe as R
    from ..runner import specs

    plan = kit.read_json(paths.PLAN)
    out = []
    for cid, comp in plan["components"].items():
        if (comp.get("master") or {}).get("kind") == "variant":
            continue                       # a colour variant takes its base's recipe in its own colours
        if comp.get("role") in O.SHAPE_ROLES and specs.source_of(plan, cid) == cid and R.load_recipe(kit, cid) is None:
            out.append(cid)
    return sorted(out)


def old_recipes(kit: paths.Kit) -> list[str]:
    """Components whose recipe was taken before the user's way of building (recipe.is_old): written again."""
    from ..psd import recipe as R

    plan = kit.read_json(paths.PLAN)
    return sorted(cid for cid in plan["components"] if R.is_old(kit.read_json_opt(R.recipe_path(kit, cid))))


RECIPE_WAY = ("Viết theo cách người dùng dựng (references/psd.md#cach-dung): MỘT shape thân (góc bậc pixel trong path), "
              "viền = stroke ngoài, mặt = gradient_overlay, dải sáng trên / dải dày dưới = inner_shadow size 0 (danh sách "
              "nhiều cái), gờ cứng = drop_shadow size 0, mảnh ghép liền nhau = group có hiệu ứng trên group, góc gấp = "
              "shape clip, hoa văn = MỘT layer texture (clip + mask), không chép nhiễu của ảnh AI. Chất lượng trước, "
              "cần thêm shape thì thêm. ")


# ------------------------------------------------------------------ commands
def build_all(kit: paths.Kit) -> dict:
    from ..psd import build as B

    run = store.load(kit)["runs"]["export"]
    machine.require_stage(run, "export", "psd_build")
    if ((run.get("stages") or {}).get("psd_build") or {}).get("status") in ("passed", "blocked"):
        store.update(kit, lambda tx: machine.reopen(tx.state["runs"]["export"], "export", "psd_build",
                                                    "dựng lại PSD"), "export.psd_build.again", "export")
    selected, consent = photoshop(kit)
    out, problems, psds = {}, [], []
    for layout in layouts(kit):
        r = B.build_layout(kit, layout, selected, consent)
        out[layout] = {k: r.get(k) for k in ("ok", "code", "error", "psd", "gates", "not_native", "construction",
                                              "font_substituted", "problems", "evidence_id")}
        if r.get("ok"):
            psds.append(r["psd"])
        else:
            bad = [n for n, g in (r.get("gates") or {}).items() if not g["ok"]]
            problems.append({"layout": layout, "code": r.get("code") or "PSD_GATE_FAILED", "error": r.get("error"),
                             "gates": {n: r["gates"][n]["codes"] for n in bad}, "problems": r.get("problems")})
    if problems:
        codes = sorted({p["code"] for p in problems} | {c for p in problems for cs in (p["gates"] or {}).values() for c in cs})
        machine.set_stage(kit, "export", "psd_build", "blocked", reason="PSD chưa dựng được",
                          extra={"codes": codes, "problems": problems}, step_text="PSD chưa dựng được")
        return {"ok": False, "layouts": out, "codes": codes, "problems": problems}
    machine.set_stage(kit, "export", "psd_build", "passed", inputs=[paths.PLAN, paths.MANIFEST, paths.ASSEMBLE_REPORT],
                      outputs=psds, step_text=f"đã dựng {len(psds)} PSD")
    return {"ok": True, "layouts": out, "psds": psds}


def qa_all(kit: paths.Kit) -> dict:
    from ..psd import qa as Q

    run = store.load(kit)["runs"]["export"]
    machine.require_stage(run, "export", "psd_qa")
    selected, consent = photoshop(kit)
    rows, problems = {}, []
    for layout in layouts(kit):
        r = Q.qa_layout(kit, layout, selected, consent)
        rows[layout] = {"ok": r.get("ok"), "code": r.get("code"), "psd_sha256": kit.sha(f"export/work/{layout}/psd/{layout}.psd"),
                        "render": r.get("target") and f"{Q.qa_dir(layout)}/render.png",
                        "target": r.get("target"), "blocked": r.get("blocked") or [],
                        "needs_review": r.get("needs_review") or [], "trials": r.get("trials"),
                        "waived_trial_kinds": r.get("waived_trial_kinds"), "evidence_ids": r.get("evidence_ids"),
                        "verdicts": {n: {"verdict": v.get("verdict"), "reasons": v.get("reasons")}
                                     for n, v in (r.get("component_verdicts") or {}).items()}}
        if not r.get("ok"):
            problems.append({"layout": layout, "code": r.get("code") or "PSD_QA_FAILED",
                             "blocked": r.get("blocked"), "missing_trial_kinds": r.get("missing_trial_kinds"),
                             "fidelity_measured": r.get("fidelity_measured"),
                             "editability_verified": r.get("editability_verified"),
                             **({"why_not_measured": _why_not_measured(r.get("gate_details_fidelity") or {})}
                                if r.get("fidelity_measured") is False else {})})
    doc = {"schema": "gui.psd_qa/1", "run_id": run["run_id"], "layouts": rows}
    store.update(kit, lambda tx: tx.write_json(QA_FILE, doc), "export.psd_qa", "export")
    if problems:
        codes = sorted({p["code"] for p in problems} | ({"PSD_COMPONENT_BLOCKED"} if any(p["blocked"] for p in problems) else set()))
        machine.set_stage(kit, "export", "psd_qa", "blocked", reason="QA PSD chưa đạt",
                          extra={"codes": codes, "problems": problems}, step_text="QA PSD chưa đạt")
        return {"ok": False, "layouts": rows, "codes": codes, "problems": problems}
    machine.set_stage(kit, "export", "psd_qa", "passed", inputs=[r["render"] for r in rows.values() if r.get("render")]
                      + [f"export/work/{l}/psd/{l}.psd" for l in rows], outputs=[QA_FILE, "export/psd_report.json"],
                      step_text="QA PSD đạt")
    return {"ok": True, "layouts": rows}


def _why_not_measured(fid: dict) -> list[dict]:
    """Why the PSD's fidelity was not taken as measured, in words the model can act on (AS94 Shop 07/12:
    a render that differed from the saved composite was reported only as `fidelity_measured: false`, and
    the model was told to fix recipes no component needed)."""
    out = []
    if fid.get("render_not_of_psd"):
        r = fid["render_not_of_psd"]
        out.append({"code": "RENDER_NOT_OF_PSD", "components": r.get("components_below") or {},
                    "detail": "Photoshop mở lại PSD vẽ khác composite lưu trong file ở các component này (lỗi dựng "
                              "PSD của skill, vd. cỡ hiệu ứng): báo người dùng, không sửa recipe cho qua"})
    if fid.get("stale"):
        out.append({"code": "PSD_EVIDENCE_STALE", "files": fid["stale"],
                    "detail": "bằng chứng QA cũ hơn PSD: chạy `rebuild` rồi `then`"})
    if fid.get("measured") is False:
        out.append({"code": "PSD_FIDELITY_NOT_MEASURED", "detail": "không đo được (xem references/psd.md#ma-loi)"})
    if fid.get("target_approved") is False:
        out.append({"code": "PSD_TARGET_NOT_APPROVED", "detail": "màn đích không phải màn ghép đã được duyệt"})
    if fid.get("target_is_render"):
        out.append({"code": "TARGET_IS_RENDER", "detail": "; ".join(fid["target_is_render"])})
    if fid.get("composite_missing"):
        out.append({"code": "PSD_COMPOSITE_MISSING", "detail": "PSD lưu không có composite (Maximize Compatibility)"})
    return out


# ------------------------------------------------------------------ `export next`
def family_fix(kit: paths.Kit, cmd) -> tuple[dict, int] | None:
    """User 08/12: a family of components (one shape, other colours) shares one layer structure in the PSD. A plan
    approved before that rule, with such a pair planned as two drawings (VARIANT_NOT_DECLARED), goes back to the
    plan before any PSD is built or shown: the variants cost no image, their sprites are the base recoloured."""
    from ..runner.run_gate import run_gate

    r = run_gate("data.component_plan", {"kind": "kit", "path": kit.root})
    found = [p for p in r.details.get("problems") or [] if p.get("code") == "VARIANT_NOT_DECLARED"]
    if not found:
        return None
    return {"action": "fix", "stage": "plan", "codes": ["VARIANT_NOT_DECLARED"], "problems": found,
            "write": paths.PLAN_DRAFT, "plan": paths.PLAN, "plan_then": cmd(kit, f"export plan --from {paths.PLAN_DRAFT}"),
            "read": ["references/sprite.md#bien-the"],
            "message": f"Kế hoạch còn họ component chưa khai (người dùng 08/12: cùng hình, cùng cỡ, chỉ khác màu là MỘT "
                       f"họ, dùng chung cấu trúc layer). Chép {paths.PLAN} sang {paths.PLAN_DRAFT}, với mỗi mục trong "
                       "`problems` ghi component `suggest.variant` là master {\"kind\": \"variant\", \"of\": "
                       "<suggest.base>, \"colors\": [[\"#màu_gốc\", \"#màu_mới\"], ...]} (đo các màu chính trên "
                       "demo), bỏ nó khỏi sheet, rồi nộp bằng `plan_then`. Biến thể không tốn ảnh: sprite của nó là "
                       "sprite gốc đổi màu. Không đổi gì khác."}, EXIT_GATE


def next_build(kit: paths.Kit, run: dict, cmd) -> tuple[dict, int] | None:
    if not wanted(kit):
        machine.set_stage(kit, "export", "psd_build", "skipped", reason="form không chọn PSD màn hình")
        return None
    fam = family_fix(kit, cmd)
    if fam:
        return fam
    st = (run.get("stages") or {}).get("psd_build") or {}
    then = cmd(kit, "export psd-build")
    if st.get("status") == "blocked":
        return {"action": "fix", "stage": "psd_build", "codes": st.get("codes") or [], "problems": st.get("problems") or [],
                "read": ["references/psd.md#ma-loi"], "then": then,
                "message": "PSD chưa dựng được (xem `problems`). Font Photoshop không có, `front` sai thứ tự hay cổng "
                           "psd.* chặn: sửa đúng nguyên nhân (plan, recipe) rồi chạy lại lệnh `then`. Không sửa file PSD "
                           "bằng tay."}, EXIT_GATE
    missing = no_recipe(kit)
    old = [c for c in old_recipes(kit) if c in missing]
    return {"action": "run", "stage": "psd_build", "run": then, "then": cmd(kit, "export next"),
            "recipes_missing": missing, "recipes_old": old, "read": ["references/psd.md#recipe", "references/psd.md#cach-dung"],
            "recipe_cmds": {"draft": cmd(kit, "psd recipe draft --component <COMPONENT>"),
                            "check": cmd(kit, "psd recipe check --component <COMPONENT>"),
                            "add": cmd(kit, "psd recipe add --component <COMPONENT>")},
            "message": ("Trước khi chạy `run`, viết recipe shape cho UI khung trong `recipes_missing` (references/psd.md#recipe): "
                        "`draft`, sửa file nháp theo sprite, `check` cho tới khi không còn block, rồi `add`. " + RECIPE_WAY
                        + ("Các recipe trong `recipes_old` là kiểu cũ (chồng shape, chép nhiễu): viết LẠI từ đầu theo cách "
                           "trên, không sửa vá. " if old else "")
                        + "Tối đa 3 lần `check` mỗi component; không đạt thì bỏ qua: component đó thành Smart Object "
                          "\"chưa native\". " if missing else "")
                       + "Chạy lệnh `run`: script dựng PSD từng màn trong bản Photoshop người dùng đã chọn, rồi gọi "
                         "`export next`."}, EXIT_OK


def next_qa(kit: paths.Kit, run: dict, cmd) -> tuple[dict, int] | None:
    if not wanted(kit):
        machine.set_stage(kit, "export", "psd_qa", "skipped", reason="form không chọn PSD màn hình")
        return None
    st = (run.get("stages") or {}).get("psd_qa") or {}
    if st.get("status") == "blocked":
        return {"action": "fix", "stage": "psd_qa", "codes": st.get("codes") or [], "problems": st.get("problems") or [],
                "read": ["references/psd.md#ma-loi"], "rebuild": cmd(kit, "export psd-build"),
                "then": cmd(kit, "export psd-qa"),
                "message": "QA PSD chưa đạt (xem `problems`). Component bị chặn (`blocked`): sửa recipe của nó "
                           "(`psd recipe check`) hoặc xóa recipe (về Smart Object), chạy `rebuild` rồi `then`. Không có "
                           "component bị chặn mà `why_not_measured` có lý do: làm theo `detail` của từng lý do, không sửa "
                           "recipe cho qua. Không tự duyệt thay người dùng."}, EXIT_GATE
    return {"action": "run", "stage": "psd_qa", "run": cmd(kit, "export psd-qa"), "then": cmd(kit, "export next"),
            "message": "Chạy lệnh `run`: Photoshop render lại PSD, thử đổi fill và đổi chữ trên bản sao, rồi đo từng "
                       "component so với màn ghép người dùng đã duyệt. Rồi gọi `export next`."}, EXIT_OK


def next_review(kit: paths.Kit, run: dict, cmd) -> tuple[dict, int] | None:
    from . import reviews

    if not wanted(kit):
        machine.set_stage(kit, "export", "psd_review", "skipped", reason="form không chọn PSD màn hình")
        return None
    subs = reviews.psd_subjects(kit, run)
    if not subs:
        machine.set_stage(kit, "export", "psd_review", "skipped", reason="QA PSD không có component nào cần người xem")
        return None
    fam = family_fix(kit, cmd)
    if fam:
        return fam
    d = reviews.psd_decision(kit, run)
    if d["status"] == "none":
        return {"action": "ask_review", "stage": "psd_review", "open": cmd(kit, "review open --stage psd_review"),
                "then": cmd(kit, "ask wait"),
                "message": "Mở trang duyệt PSD (màn ghép đã duyệt cạnh render của PSD, và từng component máy đo cần "
                           "người xem), đưa link cho người dùng, rồi gọi `ask wait` (trả `wait_again` thì gọi lại ngay, "
                           "không kết thúc lượt). Chỉ người dùng bấm duyệt."}, EXIT_USER
    if d["status"] == "rejected":
        notes = [f"{n['component'] or n['subject']}: {n['note'] or '(không ghi chú)'}" for n in d["notes"]]
        missing = no_recipe(kit)
        return {"action": "fix", "stage": "psd_review", "codes": ["PSD_REJECTED_BY_USER"], "user_notes": notes,
                "recipes_missing": missing, "recipes_old": [c for c in old_recipes(kit) if c in missing],
                "recipe_cmds": {"draft": cmd(kit, "psd recipe draft --component <COMPONENT>"),
                                "check": cmd(kit, "psd recipe check --component <COMPONENT>"),
                                "add": cmd(kit, "psd recipe add --component <COMPONENT>")},
                "read": ["references/psd.md#ma-loi", "references/psd.md#cach-dung"], "rebuild": cmd(kit, "export psd-build"),
                "then": cmd(kit, "export psd-qa"),
                "message": "Người dùng chưa chấp nhận PSD (lời người dùng ở `user_notes`). Sửa theo đúng ghi chú: recipe "
                           "của component (shape, effect, màu) hoặc bỏ recipe; viết các recipe trong `recipes_missing` ("
                           "`recipes_old`: kiểu cũ, viết lại từ đầu). " + RECIPE_WAY + "Rồi `rebuild`, `then` và `export next`. "
                           "Ghi chú không rõ thì hỏi lại người dùng; không tự duyệt thay."}, EXIT_GATE
    machine.set_stage(kit, "export", "psd_review", "passed", inputs=[QA_FILE], outputs=[QA_FILE],
                      approvals=d["require"], step_text="người dùng đã duyệt PSD")
    return None
