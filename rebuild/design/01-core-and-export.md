# Thiết kế 01 — Bộ khung (core) và lệnh `$export` của game-ui-kit v2

Ngày 04/12/2026, nhánh `rebuild/skill-v2`. Đây là bản thiết kế, chưa có mã. Nguồn: `rebuild/inventory/` (0, 2, 3, 5, raw/F), `rebuild/reviews/` (3 vòng rà soát gate), `v2/game-ui-kit/scripts/gui/gates/`, `v2/tests/regression/`, và bản cũ `game-ui-kit/`.

Ký hiệu: K/T/S/Q/N/M = mã quyết định trong `5-quyet-dinh.md`; G1–G19 = điểm gãy trong `3-quy-trinh.md` mục 2.2; C1–C4, S1–S9 (rà soát 3) viết là `R3-C1`, `R3-S1`… để khỏi lẫn với S1–S6 của người dùng.

---

## 1. Nguyên tắc

1. **Logic và cổng nằm trong script.** SKILL.md và `commands/*.md` chỉ dạy model vòng lặp "gọi `next` → làm đúng một việc được giao → gọi lệnh nộp". Model không tự quyết thứ tự bước, không tự ghi JSON của kit. (Kết luận 1 của `0-tong-quan.md`: lỗi cũ do quy tắc chỉ là lời văn.)
2. **Một CLI duy nhất** `py -3 <skill>/scripts/gui.py`. Mọi file có schema đều do CLI ghi; model chỉ ghi ba loại file: ảnh do `image_gen` tạo, file "tác giả" có schema (recipe, layout nháp, plan nháp) đặt trong thư mục nháp và được CLI kiểm rồi mới nhập, và file kết quả của phiên con trong `tasks/<id>/out/`.
3. **Mỗi bước đọc/ghi file có schema và version** (`"schema": "gui.<tên>/2"`). Đọc file sai schema là lỗi, không đoán bí danh trường (G17, F 6.9).
4. **Fail-closed.** Thiếu đầu vào, thiếu bằng chứng, thiếu chữ ký, gate crash, format chưa có gate: đều là "chưa đạt". Không có cờ bật/tắt QA (N9).
5. **Bằng chứng do script đo, duyệt do người dùng bấm** (M3). Agent không có lệnh nào để ghi "đã duyệt" hay "đã kiểm".
6. **Ngưỡng bị khóa trong skill**, agent chỉ được siết (M3, R3-S1).
7. **Một nơi ghi state** là phiên tổng (K6). Phiên con chỉ ghi trong `tasks/<id>/`.
8. **Chạy được không cần corpus của tác giả**, trên Windows, Python `py -3`; Photoshop chỉ cần khi người dùng chọn định dạng PSD; kit nằm ngoài project game nguồn và CLI từ chối mọi đường ghi vào project nguồn.

---

## 2. Cấu trúc thư mục

### 2.1 Skill (`v2/game-ui-kit/`)

```
v2/game-ui-kit/
  SKILL.md                    mỏng (≤ 120 dòng): phạm vi, 6 lệnh + $task, vòng lặp next, ranh giới quyền
  commands/
    setup.md wireframe.md mockup.md export.md info.md reset.md task.md   mỗi file ≤ 80 dòng
  references/                 KIẾN THỨC (không chứa quy trình): sprite.md, psd-construction.md,
                              recipes.md, nineslice.md, backgrounds.md, fonts.md, image-gen-prompts.md ...
  forms/
    form.html                 giao diện form (giữ của bản cũ)
    review.html               trang duyệt (mới): ảnh + nút chốt
    export.json setup.json mockup.json wireframe.json revise.json
  scripts/
    gui.py                    điểm vào CLI duy nhất (chỉ parse tham số, gọi gui.cli)
    gui/
      cli/                    một module cho mỗi nhóm lệnh con; in đúng 1 dòng JSON + mã thoát
      kit/                    paths.py (mọi đường dẫn kit ở MỘT chỗ), io.py (ghi nguyên tử, sha256),
                              schema.py (kiểm schema), registry.py (project ↔ kit), boundary.py (chặn ghi ra ngoài kit)
      state/                  machine.py (stage, điều kiện vào/ra), store.py (đọc/ghi state + journal),
                              pending.py (câu hỏi chờ), delegation.py (quyền tự quyết), reset.py
      policy/                 thresholds.json (ngưỡng đã khóa), policy.py (effective_params, luật "siết")
      runner/                 run_gate.py (cách DUY NHẤT gọi gate), specs.py (dựng spec/params từ dữ liệu kit),
                              evidence.py (sổ bằng chứng), sign.py (HMAC), retry.py (K8)
      ask/                    server.py (server form localhost, tách từ ask.py), normalize/<form>.py,
                              review.py (trang duyệt), approvals.py (sổ duyệt; chỉ server gọi phần ghi)
      tasks/                  protocol.py (task.json/result.json), scope.py (kiểm phạm vi ghi)
      sprite/                 slice.py normalize.py nineslice.py states.py quality.py (thư viện sprite_quality cũ)
      layout/                 model.py (schema layout), render.py, text.py
      psd/                    recipe.py (psd_recipe cũ), ops.py (layout+plan+recipe → ops JSON),
                              photoshop.py (adapter cũ), jsx/build.jsx jsx/render.jsx jsx/trial.jsx jsx/lib.jsx,
                              report.py (ghi psd_report)
      export/                 intake.py prepare.py plan.py assemble.py package.py unity.py report.py
      gates/                  (đã có, 950 test) + gate mới ở mục 3.4
  integrity.json              sha256 của mọi file trong scripts/ và policy (doctor kiểm)
```

`commands/*.md` chỉ chứa: khi nào dùng, lệnh `next` của lệnh đó, bảng "action trả về → model làm gì", và các câu trả lời người dùng bằng tiếng Việt. Không chứa ngưỡng hay quy tắc sản xuất.

### 2.2 Kit workspace

Gốc mặc định `%USERPROFILE%\.game-ui-kit\` (đổi bằng biến `GUI_KIT_HOME`), không phụ thuộc `$CODEX_HOME` (G15):

```
~/.game-ui-kit/
  registry.json                         project nguồn ↔ kit (một thứ tự resolve duy nhất, mục 3.1)
  keys/<kit_id>.key                     khóa HMAC của kit — NGOÀI kit
  consents.json                         đồng ý Photoshop theo từng bản cài (S6)
  workspaces/<project>/<kit>/           ← KIT
```

| Đường dẫn trong kit | Nội dung | Ai ghi |
|---|---|---|
| `kit.json` | `schema`, `kit_id`, project nguồn (chỉ đọc), canvas | CLI `kit init` (phiên tổng) |
| `.gui/state.json`, `.gui/journal.jsonl` | state và nhật ký mọi lần ghi | CLI, chỉ ở vai `main` |
| `.gui/question.json` | câu hỏi/form đang chờ — MỘT bản ghi (Q2, G4) | CLI `ask`/`question` |
| `.gui/handoff.json` | bản tóm tắt dẫn xuất từ state (không ai sửa tay) | CLI, sinh lại sau mỗi lần ghi state |
| `briefs/setup.json`, `briefs/export.json` | brief đã chuẩn hóa | tiến trình form lúc người dùng gửi |
| `inputs/<form>/<submission_id>/` | file đính kèm của từng lần gửi (Q8) | tiến trình form; `export add-source` |
| `approvals/ledger.jsonl`, `approvals/shown/<sha>.png` | sổ duyệt có chữ ký + ảnh đã cho xem | CHỈ tiến trình form/trang duyệt |
| `wireframes/` | layout và preview wireframe (Q5, G1) | CLI của `$wireframe` |
| `demos/<screen>/<sha12>.png` | ảnh demo (nháp và chốt; "chốt" nằm trong sổ duyệt, không nằm ở tên file) | CLI `demo add` (nhận ảnh từ image_gen) |
| `mockups/<layout>.json`, `mockups/render/<layout>.png` | layout GHÉP TỪ SPRITE và ảnh render (không bao giờ chứa wireframe) | CLI `export assemble` |
| `components/plan.json` | component plan | CLI `export plan` |
| `components/masters/<id>.png`, `components/nineslice/<id>/{min,max}.png` | master và preview 9-slice | CLI nhập từ kết quả task |
| `manifest.json`, `elements/<family>/<name>.png` | sprite manifest và sprite đã chuẩn hóa (giữ đường dẫn gate đang đọc) | CLI `sprite ingest` |
| `recipes/<component>.json` | recipe shape đã qua kiểm | CLI `psd recipe add` |
| `fonts/`, `backgrounds/` | font, nền | CLI |
| `export/work/<layout>/` | PSD đang dựng, render, tree, thử sửa | CLI `psd *` (script gọi Photoshop) |
| `export/psd_report.json`, `export/sprite_quality_report.json`, `export/evidence.jsonl` | report QA và sổ bằng chứng | CHỈ runner |
| `export/delivery/{UI,PSD,Unity,Fonts}`, `export/delivery_report.json`, `export/UI_export.zip` | gói giao | CLI `export package` |
| `tasks/<task_id>/task.json` | việc giao | phiên tổng (`task create`) |
| `tasks/<task_id>/{out/, gen/, result.json, log.jsonl}` | kết quả | PHIÊN CON (nơi duy nhất phiên con được ghi) |
| `drafts/<kind>/` | file tác giả model viết trước khi nộp (plan nháp, layout nháp, recipe nháp) | model phiên tổng |

Giữ nguyên các đường dẫn `manifest.json`, `mockups/`, `briefs/export.json`, `export/*_report.json`, `export/delivery/`, `.gui/state.json`, `.gui/question.json` vì 950 test gate đang đọc đúng các chỗ đó. Chỗ đổi có chủ ý: wireframe ra `wireframes/` (Q5), demo ra `demos/`, bản ghi duyệt ra `approvals/` (R3-C2), dữ liệu gợi ý "mẫu đã dùng" vào `.gui/suggestions.json` trong kit (Q7).

---

## 3. State machine và giao kèo dữ liệu

### 3.1 Resolve kit và vai

Một thứ tự duy nhất (G15): tham số `--kit <path>` → `registry.json` theo project nguồn của thư mục làm việc → hỏi người dùng. Không có `.active`, không có thứ tự thứ hai.

Mỗi lần gọi CLI có một vai: `main` (mặc định) hoặc `task` (khi gọi qua `gui.py task …` với `--task <id>`). Lệnh ghi state từ chối ở vai `task` (`ROLE_FORBIDDEN`, mã thoát 5). Hai chat cùng là `main` (Q6): mỗi lần ghi state là đọc-lại-rồi-ghi nguyên tử kèm `rev`; lệnh `next` luôn đọc lại state và `.gui/question.json` trước khi trả action "hỏi", nên chat thứ hai không hỏi lại câu đã trả lời (G16). Chưa thêm khóa (đúng Q6).

### 3.2 Stage toàn quy trình

`setup → (wireframe) → mockup → export`, mỗi lệnh là một `run` trong state. Giữ ngữ nghĩa cũ đã đúng: `begin` trả `START | RESUME | CONTINUE | NEEDS_SETUP` (chỉ `wireframe`/`mockup` cần setup; `export` độc lập — QT-155), lệnh mới nhất thắng, lệnh cũ `paused`. Thay đổi:

- `done` chỉ thành công khi `.gui/question.json` không chờ **và** stage cuối của run đã `passed` (G4; gate `flow.no_done_with_pending_question`).
- Chuyển `$mockup` → `$export` là một lệnh `export begin --from-mockup`, ghi `runs.export.origin = {"command": "mockup", "screens": [...]}` trong cùng một lần ghi state (G11).
- `$mockup` kết thúc ở "demo đã chốt" (K1, G9). Mục menu "Tạo UI kit sprite" chỉ là gợi ý gọi `$export` với các màn đã chốt.
- `$reset` hoàn tác theo `journal.jsonl` (danh sách file CLI đã ghi trong run, kèm sha trước/sau), không theo mtime (G14). File đã copy ra folder ngoài và Figma chỉ bị đánh dấu `stale` trong state (Q1).
- `$info` có một nguồn duy nhất: `gui.py info` đọc state + brief đã chuẩn hóa (G13).

### 3.3 Stage của `$export`

| # | Stage | Vào khi | Việc | Ra khi (điều kiện `passed`) |
|---|---|---|---|---|
| E1 | `intake` | `export begin` | chép ảnh chat vào `inputs/export/_draft/` (không phải gửi form) | có form đang mở |
| E2 | `brief` | form export được gửi | chuẩn hóa brief; mỗi ảnh nguồn thành target đã duyệt (bản ghi duyệt `export_source`); đồng ý Photoshop nếu có PSD | `briefs/export.json` hợp lệ; mỗi layout có target đã ký |
| E3 | `prepare` | E2 | đo kích thước ảnh, cấp `layout` stem, kiểm canvas | mọi nguồn có `screen`, `layout`, `size`, `sha256` |
| E4 | `plan` | E3 | model viết plan nháp → CLI kiểm và nhập `components/plan.json` | gate `data.component_plan` đạt |
| E5 | `plan_review` | E4 | trang duyệt: danh sách component, số ảnh sẽ gen (Q3) | bản ghi duyệt `production_plan` |
| E6 | `masters` | E5 | task tạo master (image_gen); nhập master | mọi component có master hoặc `reuse` |
| E7 | `sprites` | E6 | cắt/chuẩn hóa sprite, đề xuất 9-slice, preview min/max | mọi gate sprite theo file đạt |
| E8 | `nineslice_review` | E7, có đề xuất 9-slice | trang duyệt preview min/max (S1) | mỗi 9-slice `approved` hoặc `rejected` |
| E9 | `assemble` | E8 | model viết layout nháp → CLI nhập, render, đo so target | gate composite/layout đạt; component review-band đã liệt kê |
| E10 | `sprite_review` | E9 | trang duyệt: bảng sprite + component ở mức "đưa bạn xem" | bản ghi duyệt `sprite_review` phủ mọi sprite giao |
| E11 | `psd_build` | E10, có định dạng PSD | recipe → ops → Photoshop dựng PSD | PSD lưu, tree đọc được, gate `psd.*` tĩnh đạt |
| E12 | `psd_qa` | E11 | Photoshop render lại, đo fidelity, thử sửa fill + chữ | không component nào `block`; đủ trial (M6) |
| E13 | `psd_review` | E12, có component review-band | trang duyệt ảnh so sánh | bản ghi duyệt `psd_review` |
| E14 | `package` | E10 hoặc E13 | dựng staging, chạy gate delivery, thay `export/delivery/`, zip, copy ngoài | `delivery.quality_gate` + `delivery.qa_evidence` đạt |
| E15 | `report` | E14 | sinh báo cáo tiếng Việt từ `delivery_report.json` | `export done` |

Chỉ chọn "chỉ sprite PNG" hoặc `ui_kit` thì bỏ E11–E13. Stage không áp dụng ghi `skipped` kèm lý do, không bỏ trống.

Mỗi stage lưu `inputs_sha` (sha của các file đầu vào). Khi `next` thấy đầu vào đổi (ví dụ sprite sửa sau khi đã dựng PSD) thì stage đó và mọi stage sau thành `stale`. Đây là cách tiếp tục sau gián đoạn và cách tránh QA cũ dính vào file mới (mã `QA_STALE` của gate).

### 3.4 Gate chạy ở đâu

| Stage | Gate hiện có (đúng tên trong registry) | Gate còn thiếu (cần viết) |
|---|---|---|
| mọi lần ghi state | `flow.single_question_record`, `flow.no_done_with_pending_question` | `flow.state_consistent` (stage `passed` phải có artifact đúng sha) |
| E2 `brief` | `data.approval_record`, `data.canvas_matches_setup` (N12), `data.reference_roles_per_source` | `data.brief_schema`; `data.approval_signed` (R3-C2) |
| E3 `prepare` | `data.export_key_consistent` (G10), `data.wireframe_path_separate` (G1) | — |
| E4 `plan` | — | `data.component_plan` (mục 3.5.7) |
| E6–E7 | `sprite.canvas_multiple_of_4`, `sprite.trim_margin` (N1), `sprite.alpha_specks` (N2), `sprite.opaque_background`, `sprite.composite_parts`, `sprite.truncated_by_mask`, `sprite.baked_text` (N10), `sprite.unrequested_states` (K3/M4), `sprite.near_duplicate_masters` (S3/N3), `sprite.optimal_size` (S2/N4) | `flow.task_scope` (phiên con ghi ngoài thư mục); `flow.retry_budget` (K8) |
| E8 | `sprite.nineslice_approved` (S1) | (dùng `data.approval_signed` cho `approval_id` của 9-slice) |
| E9 | `composite.region_fidelity` (M1), `composite.popup_backdrop` (T5/N13), `layout.same_component_same_size` (N8), `layout.ads_reserved` | — |
| E10 | — | `sprite.visual_review_signed` (R3-S4: review phải trỏ bản ghi duyệt có chữ ký) |
| E11 | `psd.hidden_editable_text`, `psd.material_over_shape` (N7), `psd.effects_baked`, `psd.smart_object_crop_only`, `psd.truncated_by_mask` | — |
| E12 | `psd.fidelity_component` (M1/M2) | `psd.render_matches_layers` (R3-C1: render Photoshop từ layer phải khớp composite lưu trong file) |
| E14 | `delivery.quality_gate`, `delivery.qa_evidence`, `delivery.background_scope` (S4), `data.export_quality_report` | `delivery.evidence_provenance` (mọi PSD/render/after_psd có dòng trong sổ bằng chứng, chữ ký đúng); `delivery.unity_data`, `delivery.zip_package` (hiện `unity`/`zip` rơi vào `UNSUPPORTED_FORMAT_UNVERIFIED`) |

Sửa gate hiện có (không phải viết mới):

- `_psd_delivery.approved_images` và `data._approval_one` đang cộng sha của mọi file trong `style/approvals/<screen>/` (R3-C2). Với kit có `kit.json` (`schema` ≥ 2) phải đọc `approvals/ledger.jsonl` qua một hàm đọc chung `gui.ask.approvals.approved_shas(kit, screen|layout)`, chỉ tính bản ghi có chữ ký đúng. Kit không có `kit.json` (corpus cũ trong test) vẫn đọc kiểu cũ để 950 test giữ nguyên; runner từ chối giao kit kiểu cũ.
- `E.match_layout` nối screen ↔ layout bằng tiền tố (R3-S7): thay bằng map tường minh `briefs/export.json.sources[].{screen, layout}`.
- `PSD_FORMATS`/`SPRITE_FORMATS`: thêm `sprites_png` vào `SPRITE_FORMATS`.

### 3.5 Schema

Mọi file có trường `schema`. Thời gian là ISO-8601 UTC. Đường dẫn là tương đối so với gốc kit, dấu `/`. Một tên trường cho một nghĩa: ảnh luôn là `{"path", "sha256"}` (bỏ `file|path|url|image|files[]` lẫn lộn — F 6.4).

#### 3.5.1 State — `.gui/state.json`

```json
{"schema": "gui.state/2", "rev": 41, "kit_id": "k_7f3a",
 "current": "export",
 "runs": {"export": {
   "run_id": "exp_20261204_01", "status": "active", "origin": {"command": "mockup", "screens": ["shop"]},
   "stage": "sprites", "step": "chờ task t_0003 (master nút)", "started": "...",
   "stages": {"plan": {"status": "passed", "inputs_sha": "…", "outputs": [{"path": "components/plan.json", "sha256": "…"}]},
              "sprites": {"status": "running", "units": {"btn_primary": {"status": "blocked",
                 "attempts": [{"n": 1, "method": "gen_sheet", "codes": ["TRIM_MARGIN"], "task": "t_0002"}]}}}},
   "image_gen": {"approved_max": 14, "used": 6},
   "external": {"stale": []}}},
 "delegations": [], "writer": {"role": "main", "at": "..."}}
```

Khác bản cũ: bỏ `baseline` size+mtime của mọi file (G14) — thay bằng `journal.jsonl`; thêm `stage`/`stages`/`units`/`attempts` (K8), `rev`, `origin` (G11), `image_gen` (Q3), `delegations` (Q4). Giữ `current`, `runs.<cmd>.status|step` để gate `flow.*` đọc được. `handoff.json` là bản chiếu chỉ đọc.

#### 3.5.2 Brief export — `briefs/export.json`

```json
{"schema": "gui.brief.export/2", "submission_id": "sub_91c2", "submitted": "...",
 "formats": ["sprites_png", "screen_psd", "zip"],
 "source": "provided",
 "sources": [{"screen": "shop", "layout": "shop__v1", "label": "Shop", "note": "",
              "image": {"path": "inputs/export/sub_91c2/shop.png", "sha256": "…"}, "size": [1080, 1920],
              "fidelity_mode": "standard", "approval_id": "ap_0012"}],
 "layouts": ["shop__v1"],
 "requested_states": [],
 "photoshop": {"path": "C:/Program Files/Adobe/Adobe Photoshop 2027/Photoshop.exe", "version": "28.0", "consent_id": "ap_0013"},
 "psd": {"background": "image"},
 "extra_request": "", "answers": {"…": "câu trả lời thô, chỉ để tra"}}
```

Khác bản cũ: `layout` là khóa DUY NHẤT cho psd/unity/delivery/report (G10); `psd.background` do script đọc thẳng, không còn cờ CLI (F 6.9 #2); lựa chọn "art" bỏ khỏi CLI — vai `art` nằm trong plan (F 6.9 #3); không còn `quality_required` (N9) và `draft` (G19: nháp nằm ở `inputs/export/_draft/` + `.gui/drafts/`, brief chỉ tồn tại khi đã gửi); `fidelity_mode` theo từng nguồn, là nơi duy nhất khai "vẽ lại" (M2); `requested_states` mặc định rỗng (K3, M4); `approval_id` ràng target với sổ duyệt. Form mở lại không bao giờ ghi đè trường do bước khác thêm, vì brief chỉ có form ghi và bản ghi duyệt nằm ở sổ riêng (G6).

#### 3.5.3 Bản ghi duyệt — một dòng của `approvals/ledger.jsonl`

```json
{"schema": "gui.approval/2", "id": "ap_0021", "kind": "nineslice",
 "subject": {"type": "element", "id": "panels/panel_main", "run_id": "exp_20261204_01"},
 "approved": [{"path": "components/nineslice/panel_main/max.png", "sha256": "…"}],
 "binds": {"canvas_sha256": "…", "borders": [48, 48, 56, 64]},
 "shown": [{"path": "approvals/shown/3fa1….png", "sha256": "3fa1…", "served_at": "…"}],
 "answer": {"question": "Dùng 9-slice cho panel_main?", "value": "approve", "label": "Duyệt", "note": ""},
 "channel": "review_page", "page_id": "rv_55", "nonce": "…",
 "at": "…", "prev": "sha256 của dòng trước", "mac": "HMAC-SHA256(key, dòng không gồm mac)"}
```

`kind`: `export_source`, `demo`, `wireframe`, `production_plan`, `nineslice`, `sprite_review`, `psd_review`, `photoshop_script_consent`, `policy_override`. Người ghi: chỉ tiến trình server form/trang duyệt, tại thời điểm trình duyệt gửi POST chốt (mục 4.4). `shown` là các ảnh server đã thật sự phục vụ cho trang đó trước lúc bấm; `approved[].sha256` phải thuộc `shown`. Từ chối cũng được ghi (`value: "reject"`). Không sửa/xóa dòng; duyệt lại là dòng mới, dòng có hiệu lực là dòng mới nhất của `(kind, subject)`.

Khác bản cũ: thay `demos.json.approved_*` + `style/approvals/<screen>/<sha>.png` + `briefs/mockup/<screen>.json.approved_concept` (ba nơi, agent ghi được, G2/G6/G7, R3-C2) bằng một sổ. Wireframe cũng có bản ghi (G2). N11 (ảnh chốt nhưng trạng thái in_review) không thể xảy ra vì trạng thái "đã chốt" được suy từ sổ, không lưu riêng.

#### 3.5.4 Câu hỏi chờ — `.gui/question.json`

```json
{"schema": "gui.question/2", "id": "q_0007", "channel": "form",
 "form": "review", "page_id": "rv_55", "url": "http://127.0.0.1:53124/",
 "text": "Duyệt 9-slice", "options": [], "blocks": {"command": "export", "stage": "nineslice_review"},
 "status": "waiting", "created": "…", "answer": null, "evidence": null, "pid": 18220}
```

`channel`: `form` (brief nhiều trường, trang duyệt) hoặc `question` (Question tool của Codex, 2–4 lựa chọn, Q2). `status`: `waiting | answered | cancelled | superseded`. Hủy cần `evidence` là lời người dùng (QT-047). Khác bản cũ: gộp `.gui/ask.json` và `.gui/question.json`; không còn câu hỏi chờ ghi bằng `state step` (G4).

#### 3.5.5 Quyền tự quyết — phần tử của `state.delegations`

```json
{"id": "dg_02", "scope": ["retry_generation", "reject_nineslice_to_fixed"], "limits": {"image_gen_extra": 4},
 "granted_at": "…", "expires_at": "2026-12-05T02:00:00Z",
 "evidence": {"approval_id": "ap_0030", "quote": "cứ tự làm tới sáng mai, thêm tối đa 4 ảnh"}}
```

`scope` là danh sách đóng do policy định nghĩa. Quyền tự quyết KHÔNG bao giờ gồm các `kind` duyệt chặn giao hàng (`demo`, `nineslice`, `sprite_review`, `psd_review`, `export_source`); nó chỉ cho phép bỏ qua câu hỏi vận hành (thử lại, vượt số ảnh trong giới hạn, chọn nhánh an toàn hơn). Hết hạn thì `next` quay lại hỏi (Q3, Q4). Được cấp qua form/trang duyệt nên có `approval_id`.

#### 3.5.6 Task và kết quả — `tasks/<id>/task.json`, `tasks/<id>/result.json`

```json
{"schema": "gui.task/2", "id": "t_0003", "kind": "master_gen", "run_id": "exp_20261204_01", "attempt": 1,
 "goal": "Tạo master cho 3 nút họ btn_* trên nền key #00FF00",
 "inputs": [{"role": "target_crop", "path": "tasks/t_0003/in/btn_primary_crop.png", "sha256": "…"},
            {"role": "style_anchor", "path": "tasks/t_0003/in/shop.png", "sha256": "…"}],
 "canonical": {"plan": {"path": "components/plan.json", "sha256": "…"}, "components": ["btn_primary", "btn_close", "btn_buy"]},
 "read": ["references/sprite.md", "references/image-gen-prompts.md"],
 "method": "gen_sheet", "budget": {"image_gen_max": 2},
 "done_when": {"outputs": ["out/btn_primary.png", "out/btn_close.png", "out/btn_buy.png"],
               "self_check": "gui.py task check --kit <kit> --task t_0003"},
 "write_root": "tasks/t_0003/", "expires_at": "…", "tree_sha_at_create": "…"}
```

```json
{"schema": "gui.task_result/2", "task": "t_0003", "status": "done",
 "outputs": [{"for": "btn_primary", "path": "tasks/t_0003/out/btn_primary.png", "sha256": "…"}],
 "images": [{"request": 1, "path": "tasks/t_0003/gen/1.png", "sha256": "…"}],
 "notes": "btn_buy có chữ trong demo, đã gen không chữ", "needs_user": null, "finished": "…"}
```

`inputs` được CLI chép vào `tasks/<id>/in/` lúc tạo, để phiên con không cần đọc phần còn lại của kit. `result.json` do `gui.py task finish` ghi (trong thư mục task). Phiên tổng không tin `status`: nó chạy lại gate trên `outputs`.

#### 3.5.7 Component plan — `components/plan.json`

```json
{"schema": "gui.plan/2", "run_id": "exp_20261204_01",
 "targets": {"shop__v1": {"sha256": "…", "size": [1080, 1920], "approval_id": "ap_0012"}},
 "components": {"btn_primary": {
    "role": "button", "layer": "base", "family": "buttons",
    "master": {"kind": "generate", "sheet": "controls_1"},
    "stretchable": {"axes": "x", "reason": "nút dài"},
    "nine_slice": {"status": "proposed"},
    "construction": "shape",
    "states": ["normal"], "text": "live",
    "placements": [{"layout": "shop__v1", "box": [120, 1540, 420, 132], "label": "BUY"},
                   {"layout": "shop__v1", "box": [560, 1540, 300, 132], "label": "INFO"}],
    "max_placement": [420, 132], "export_size": [200, 132]}},
 "sheets": {"controls_1": {"components": ["btn_primary", "btn_close"], "image_gen": 1}},
 "image_gen_total": 9, "reuse": [{"component": "icon_coin", "from": "elements/icons/icon_coin.png", "sha256": "…"}]}
```

`role`: `button | panel | frame | bar | tab | icon | item | art | lettering | background_ui | background_scene | backdrop`. `master.kind`: `generate | reuse | crop_clean | derived` (không gen lại master đã duyệt — K1). `construction`: `shape` (bắt buộc thử recipe), `smart_object_by_role` (icon/art/lettering — đúng thiết kế, không tính "chưa native"), `smart_object_fallback` (do runner đặt khi recipe thất bại — K9). `export_size`: theo S2 — component giãn được là bản gọn nhất, không giãn được là `max_placement`, cả hai chia hết cho 4.

`data.component_plan` (gate mới) kiểm: mọi vùng UI trong layout thuộc đúng một component; cùng `role`+`family` xuất hiện ở nhiều layout phải là một component (S3, luật tên N3); `states` ⊆ `normal` ∪ `brief.requested_states` (M4); `stretchable.axes` rỗng thì không có `nine_slice`; `export_size` đúng S2 và không vượt 1,5× `max_placement` (N4); `image_gen_total` = tổng các sheet; component `layer: base` có ≥ 2 placement hoặc có lý do.

#### 3.5.8 Sprite manifest — `manifest.json`

```json
{"schema": "gui.manifest/2", "elements": {"buttons/btn_primary": {
   "file": "elements/buttons/btn_primary.png", "width": 200, "height": 132,
   "component": "btn_primary", "role": "button",
   "pixel_sha256": "…", "has_transparency": true,
   "source": {"kind": "generated", "task": "t_0003", "original_name": null},
   "keep_as_image": false, "derived_from": null,
   "nine_slice": {"status": "approved", "left": 56, "right": 56, "top": 0, "bottom": 0,
                  "canvas_sha256": "…", "preview": {"min": "components/nineslice/btn_primary/min.png",
                  "max": "components/nineslice/btn_primary/max.png"}, "approval_id": "ap_0021"}}}}
```

Khác bản cũ (F 6.1): `imported_from` ba nghĩa tách thành `source.kind` (`generated | imported | user_kit | derived`), `source.original_name`, `keep_as_image`; `derived_from` chỉ là tên element; `nine_slice.status` có `proposed | approved | rejected` và ràng `canvas_sha256` (S1, khớp gate `sprite.nineslice_approved`); `has_transparency` luôn có; `width/height` luôn là canvas sau chuẩn hóa. Không ai sửa manifest bằng tay.

#### 3.5.9 PSD report — `export/psd_report.json` (đúng quy cách docstring `gates/delivery.py`)

```json
{"schema": "gui.psd_report/2", "shop__v1": {
   "psd_sha256": "…", "layout_sha256": "…", "photoshop": {"path": "…", "version": "28.0"},
   "fidelity": {"target": {"path": "inputs/export/sub_91c2/shop.png", "sha256": "…"},
                "render": {"path": "export/work/shop__v1/render.png", "sha256": "…"},
                "components": {"btn_primary": {"ssim": 0.971, "delta_e": 2.8, "verdict": "pass"}}},
   "editability": {"trials": [
      {"component": "popup/btn_primary/face", "property": "fill_color",
       "before": {"path": "export/work/shop__v1/render.png", "sha256": "…"},
       "after": {"path": "export/work/shop__v1/trial_fill.png", "sha256": "…"},
       "after_psd": {"path": "export/work/shop__v1/trial_fill.psd", "sha256": "…"}, "evidence_id": "ev_0044"},
      {"component": "popup/btn_primary/label", "property": "text", "expected_text": "EDIT 42", "…": "…"}]},
   "construction": {"btn_primary": "shape", "icon_coin": "smart_object_by_role", "ribbon_top": "smart_object_fallback"},
   "not_native": ["ribbon_top"], "fonts": [{"family": "Baloo 2", "installed": true}],
   "evidence_ids": ["ev_0041", "ev_0042", "ev_0044", "ev_0045"]}}
```

Khác bản cũ (F 6.6): khóa là layout stem; ghi theo từng layout (đọc-sửa-ghi, không ghi đè cả file); không còn cờ `status`/`fidelity_verified`/`verified`; con số trong report chỉ để người đọc — gate đo lại. `components.psd` dùng khóa `components` trong cùng file (bỏ `components_report.json` agent ghi tay). `export/sprite_quality_report.json` giữ quy cách gate: `{"elements": {name: {"pixel_sha256", "visual_review": {"preview": {path, sha256}, "reviewed_at", "sprite_sha256", "approval_id"}}}}`.

#### 3.5.10 Sổ bằng chứng và delivery report

`export/evidence.jsonl`, mỗi dòng do runner ghi ngay sau khi script chạy công cụ:

```json
{"id": "ev_0044", "kind": "ps_trial_fill", "layout": "shop__v1",
 "tool": {"photoshop": "…/Photoshop.exe", "app_version": "28.0", "jsx_sha256": "…", "runner": "2.0.0"},
 "inputs": [{"path": "export/work/shop__v1/shop__v1.psd", "sha256": "…"}],
 "outputs": [{"path": "export/work/shop__v1/trial_fill.psd", "sha256": "…"}, {"path": "…/trial_fill.png", "sha256": "…"}],
 "job": {"layer": "popup/btn_primary/face", "op": "fill", "from": "#3fbf5a", "to": "#bf3f9a"},
 "started": "…", "finished": "…", "prev": "…", "mac": "…"}
```

`export/delivery_report.json`:

```json
{"schema": "gui.delivery_report/2", "run_id": "exp_20261204_01", "formats": ["sprites_png", "screen_psd", "zip"],
 "files": [{"path": "export/delivery/PSD/shop__v1.psd", "sha256": "…", "layout": "shop__v1"}],
 "resources": {"buttons/btn_primary": {"path": "export/delivery/UI/Base/Controls/btn_primary.png", "pixel_sha256": "…", "used_by": ["shop__v1"]}},
 "gates": [{"gate": "delivery.quality_gate", "ok": true, "codes": [], "policy_sha256": "…"}],
 "approvals_used": ["ap_0012", "ap_0021", "ap_0027"],
 "not_native": {"shop__v1": ["ribbon_top"]}, "reviewed_by_user": {"shop__v1": ["panel_shop"]},
 "image_gen_used": 9, "limits": ["Font Baloo 2 chưa có bản Bold"], "external": {"copies": [], "pending": []}}
```

`files` liệt kê đúng mọi file dưới `export/delivery/` (gate `UNLISTED_DELIVERY_FILE`/`DELIVERED_FILE_MISSING`). `approvals_used` để báo cáo cuối nói rõ với người dùng "bạn đã duyệt gì, lúc nào" — đây là lớp kiểm cuối cùng chống bản ghi duyệt giả (mục 4.4).

---

## 4. Runner tin cậy (M3)

### 4.1 CLI

`py -3 <skill>/scripts/gui.py <nhóm> <lệnh> --kit <kit> [tham số]`. In đúng một dòng JSON ra stdout. Mã thoát: 0 xong; 1 sai cách dùng/đầu vào; 2 gate chặn (kèm `codes`, `fix`); 3 chờ người dùng; 4 chờ model làm việc ngoài script (image_gen, viết file tác giả); 5 sai vai/sai stage.

| Nhóm | Lệnh | Ghi chú |
|---|---|---|
| `kit` | `init`, `resolve`, `doctor` | `doctor`: Python, thư viện (psd-tools, opencv, rapidocr…), `integrity.json`, Photoshop (tùy chọn) |
| `<cmd>` = `setup|wireframe|mockup|export` | `begin`, `next`, `done` | `next` là lệnh chính (mục 4.2) |
| `ask` | `open <form>`, `wait [--timeout 30]`, `cancel --evidence "…"` | server form tách tiến trình; `wait` trả `SUBMITTED | WAITING | TIMEOUT` |
| `review` | `open --stage <stage>` | dựng trang duyệt từ state (model không chọn ảnh nào được đưa lên) |
| `question` | `ask --id … --text … --options …`, `answer --id … --value … --evidence "…"` | cho Question tool; chỉ dùng được cho câu hỏi không chặn giao hàng |
| `export` | `add-source`, `prepare`, `plan --from drafts/plan.json`, `assemble --from drafts/layouts/<layout>.json`, `package`, `report` | |
| `task` | `create`, `list`, `collect <id>`, `cancel <id>` (vai main); `claim`, `add-image`, `check`, `finish` (vai task) | |
| `sprite` | `ingest`, `nineslice propose`, `nineslice preview`, `qa` | |
| `psd` | `recipe draft|check|add`, `build --layout`, `render --layout`, `trial --layout`, `qa --layout` | mọi lệnh gọi Photoshop đều xếp hàng tuần tự |
| `gate` | `run <tên> [--tighten k=v]`, `list` | chẩn đoán; kết quả không ghi vào state |
| `info`, `reset` | | |

Không có lệnh `approve`, không có lệnh ghi report, không có tham số `--params` tự do.

### 4.2 Vòng lặp `next`

`gui.py export next` đọc state, kiểm lại `inputs_sha`, rồi trả MỘT action:

```json
{"action": "author", "stage": "plan", "write": "drafts/plan.json", "schema": "gui.plan/2",
 "read": ["references/sprite.md#lap-ke-hoach"], "then": "gui.py export plan --kit <kit> --from drafts/plan.json"}
```

Các `action`: `run` (chạy lệnh CLI được nêu), `author` (viết file tác giả theo schema rồi nộp), `generate` (gọi image_gen theo request rồi `task add-image`), `spawn` (danh sách task có thể giao phiên con; kèm lệnh chạy tuần tự tương đương), `ask_form`/`ask_review` (mở trang, đưa link, gọi `ask wait`), `ask_question` (Question tool), `fix` (gate chặn: mã lỗi, file, cách sửa, số lần thử còn lại), `stop_report` (hết lượt K8 — báo người dùng), `done`.

SKILL.md chỉ cần dạy bảng này. Model không thể "nhảy cóc" vì các lệnh nộp kiểm stage hiện tại (mã 5).

### 4.3 Khóa ngưỡng

`scripts/gui/policy/thresholds.json` là nơi duy nhất chứa ngưỡng runner dùng. Mỗi mục:

```json
{"id": "N6.floor", "gate": "delivery.quality_gate", "param": "floor", "value": 0.80,
 "rule": "min", "status": "decided", "decision": "N6/M1"}
```

Runner gọi gate qua `runner.run_gate(name, spec, tighten={})`. `policy.effective_params` làm ba việc: (1) nạp giá trị policy cho mọi param của gate; (2) với mỗi param agent xin siết, áp luật dưới và bỏ (ghi lại `rejected`) nếu là nới; (3) param không có trong policy → `PARAMS_NOT_ALLOWED`. Param là **dữ kiện** (ví dụ `requested_states`, `screens`, `max_placement`, `instance_groups`, `formats`) không nhận từ agent: `runner/specs.py` dựng từ brief, plan, manifest.

Định nghĩa "siết" = tập đầu vào bị gate chặn chỉ được lớn lên:

| `rule` | Áp cho | Giá trị hiệu lực | Ví dụ |
|---|---|---|---|
| `min` | ngưỡng "đo được phải ≥" | `max(policy, xin)` | `floor` 0.80, `review_below` 0.95 (N6/M1), `min_trials` 1, `min_region_delta_e` 10, `min_transparent_fraction` |
| `max` | ngưỡng "đo được phải ≤" | `min(policy, xin)` | `delta_e_block` 10, `delta_e_review` 5 (M1), `max_margin_per_axis_px` 3 (N1), `oversize_max_ratio` 1.5 (N4), dải đồng màu 32 px (M5), che shape 50% (N7), lệch layout max(4 px, 2%) (N8) |
| `detect_up` | ngưỡng phát hiện, lớn hơn = bắt nhiều hơn | `max(policy, xin)` | `phash_max_distance` 6 (S3/N3), `min_component_area_px` 64 và `speck_max_alpha` 32 (N2) |
| `detect_down` | ngưỡng phát hiện, nhỏ hơn = bắt nhiều hơn | `min(policy, xin)` | `min_ocr_confidence` 0.6 (N10), `min_len_ratio` của cut-edge |
| `superset` | tập bắt buộc | `policy ∪ xin` | `required_trial_kinds` {fill, text} (M6), `forbidden_states` {disabled, pressed} (M4), `roles_require_transparency` |
| `subset` | tập miễn trừ | `policy ∩ xin` | `exempt_roles` (N2) |
| `true_only` | cờ bật kiểm | `policy or xin` | `require_canvas_sha256_match`, `require_preview_min_max` (S1) |
| `exact` | tham số phương pháp đo | luôn là policy | M1: σ 1.5, ½ độ phân giải, căn ±4%, scale 0.95–1.05; ngưỡng redraw 0.45/25 (M2) |

Ngưỡng `status: "provisional"` (M7 — "chưa chốt") bị khóa y như ngưỡng đã chốt; đổi chúng là đổi bản skill, không đổi lúc chạy. Riêng mục có `project_tunable: true` (S5 cỡ icon pattern, K7 base set, T8) được đọc từ hồ sơ project trong `briefs/setup.json`, vốn chỉ form ghi; nếu giá trị project nới hơn mặc định thì cần bản ghi duyệt `policy_override`.

`fidelity_mode` không phải param: gate tự đọc từ `briefs/export.json` (M2), mà brief chỉ tiến trình form ghi.

### 4.4 Bằng chứng do script tạo

- **Render và thử sửa**: chỉ `gui.py psd build|render|trial` chạy Photoshop. Script tự sinh JSX từ `jsx/*.jsx` của skill + cấu hình `CFG`, không nhận JSX từ agent. Sau mỗi lần chạy: tính sha256 mọi file ra, ghi một dòng vào `export/evidence.jsonl` (có `prev` + `mac`), rồi mới cập nhật `psd_report.json`.
- **Ràng vào state**: `stages.psd_qa.outputs` giữ sha của `psd_report.json` và id bằng chứng. `delivery.evidence_provenance` (gate mới) kiểm: PSD giao, `render`, mỗi `after`/`after_psd` trong report đều là `outputs` của một dòng bằng chứng có chữ ký đúng; `inputs` của dòng render/trial là đúng PSD giao (sha); chuỗi `prev` không đứt. PSD bị sửa bằng psd-tools sau khi dựng (tấn công R3-C1) đổi sha → không còn dòng bằng chứng nào khớp → chặn.
- **R3-C1 trực tiếp**: `psd render` mở chính file PSD sẽ giao (chỉ đọc, đóng không lưu), xuất PNG; `psd.render_matches_layers` so PNG này với composite lưu trong file theo từng component. Fidelity đo trên render của Photoshop.
- **Policy**: mỗi kết quả gate ghi `policy_sha256`; `kit doctor` và `export package` so `integrity.json`.

### 4.5 Bản ghi duyệt chỉ sinh từ câu trả lời người dùng

Cơ chế:

1. `gui.py review open --stage nineslice_review` (hoặc `ask open export`) khởi động server localhost tách tiến trình. Server tự dựng nội dung trang từ state: agent không truyền được danh sách ảnh hay câu hỏi cho trang duyệt.
2. Server tự mở trình duyệt tới URL có token một lần; stdout chỉ in URL không token (để model đưa lại cho người dùng nếu trình duyệt không tự mở — trang đó yêu cầu người dùng bấm "Mở trang duyệt" để lấy phiên). Kiểm `Origin` như bản cũ.
3. Server ghi lại ảnh nào đã được trình duyệt tải (`shown[].served_at`), chép ảnh vào `approvals/shown/<sha>.png`.
4. Khi người dùng bấm nút chốt, chính tiến trình server ghi dòng sổ duyệt, ký HMAC bằng `~/.game-ui-kit/keys/<kit_id>.key`, rồi đặt `.gui/question.json` thành `answered`.
5. Gate `data.approval_signed`: chữ ký đúng, chuỗi `prev` liền, `approved ⊆ shown`, `served_at < at`, `subject` khớp thứ đang giao (sha canvas với 9-slice, sha target với demo/nguồn export, pixel sha với sprite review).

**Giới hạn phải nói thẳng**: agent có shell với quyền của người dùng. Nó đọc được file khóa, gọi được HTTP tới localhost, sửa được cả mã skill. Không có thiết kế nào trong phạm vi một máy, một tài khoản chống được agent cố tình giả mạo. Mục tiêu khả thi là: (a) không có đường "tiện tay" — làm theo SKILL.md không bao giờ ra được bản ghi duyệt nếu người dùng chưa bấm; (b) giả mạo đòi hành động rõ ràng là gian lận (đọc khóa, tự POST), không thể xảy ra do hiểu nhầm; (c) giả mạo để lại dấu vết người dùng nhìn thấy (`approvals_used` trong báo cáo cuối, `$info` liệt kê các lần duyệt kèm giờ).

| Phương án | Chặn được | Không chặn được | Chi phí |
|---|---|---|---|
| A. Lệnh CLI `approve --evidence "lời người dùng"` (như bản cũ) | không gì cả: agent tự gọi | R3-C2 nguyên vẹn | thấp |
| B. Server form ghi, không ký | thả file vào thư mục duyệt; ghi tay cẩu thả sai schema | agent ghi thêm một dòng JSONL đúng schema | thấp |
| **C. Server form ghi + HMAC khóa ngoài kit + `shown` + chuỗi `prev` (khuyến nghị)** | mọi cách "tiện tay": thả file, sửa JSON, chép bản ghi sang ảnh khác, sửa ảnh sau khi duyệt | agent cố ý đọc khóa hoặc tự lái HTTP | vừa (≈ 300 dòng + test) |
| D. Khóa do người dùng giữ (mật khẩu nhập trên trang mỗi lần duyệt) | cả việc đọc file khóa | agent lái HTTP nếu biết mật khẩu; phiền người dùng | cao về trải nghiệm |
| E. Dịch vụ ký chạy dưới tài khoản Windows khác | gần hết | — | rất cao, cài đặt phức tạp |

Khuyến nghị C. D có thể thêm sau nếu thực tế cho thấy model tìm cách lách.

**Question tool của Codex**: câu trả lời đi qua model nên luôn là tự khai. Vì vậy Question chỉ dùng cho lựa chọn KHÔNG chặn giao hàng (chọn màn tiếp theo, "thử lại hay dừng", cấp quyền tự quyết về vận hành); bản ghi của nó nằm ở `.gui/question.json` + journal, không vào sổ duyệt. Mọi duyệt chặn giao hàng đi qua trang duyệt, gom theo stage để người dùng chỉ mở một trang cho một lượt (toàn bộ 9-slice; toàn bộ sprite + component review-band). Đây là điểm cần người dùng xác nhận (mục 9, Đ1) vì Q2 nói Question dành cho lựa chọn 2–4 phương án.

---

## 5. Phiên tổng và phiên con (K6)

### 5.1 Giao thức

1. `next` trả `{"action": "spawn", "tasks": ["t_0003", "t_0004"], "sequential": "gui.py task claim …"}` khi stage có việc chia được. Task do `task create` (thường do `next` tự gọi) ghi `task.json`, chép đầu vào vào `tasks/<id>/in/`, ghi `tree_sha_at_create` (sha cây file ngoài `tasks/`).
2. Phiên tổng giao việc bằng `spawn_agent` với đúng một câu: "Chạy `$task <kit> <task_id>`". Không mô tả việc trong lời nhắn — mọi thứ nằm trong `task.json` (K6: đầu vào, nguồn chuẩn, tiêu chí xong).
3. Phiên con (`commands/task.md`): `gui.py task claim` (trả nội dung task + bước đầu) → đọc `read[]` → với mỗi yêu cầu gen: gọi `image_gen`, lưu ảnh, `gui.py task add-image --request n --file <ảnh>` → xử lý theo `method` → `gui.py task check` (chạy gate sprite trên `out/`, chỉ để tự sửa) → `gui.py task finish`.
4. Phiên tổng `wait_agent` rồi `gui.py task collect <id>`:
   - `flow.task_scope`: cây file ngoài `tasks/<id>/` phải bằng `tree_sha_at_create` cộng các thay đổi có trong journal của phiên tổng. Lệch → `TASK_WROTE_OUTSIDE`, kết quả bị từ chối, file lạ được liệt kê (không tự xóa).
   - sha đầu vào còn đúng (plan không đổi giữa chừng), ảnh trong `images[]` tồn tại và đếm vào `state.image_gen.used` (Q3).
   - chạy gate thật trên `outputs` bằng `runner.run_gate`; đạt thì `sprite ingest` vào `components/masters/` / `elements/` và cập nhật `units`.

### 5.2 Quy tắc ghi

- Vai `task`: mọi lệnh `task *` tự gắn gốc ghi là `tasks/<id>/`; đường dẫn ra ngoài bị `boundary.py` từ chối. Phiên con không có lệnh nào ghi state, manifest, plan, sổ duyệt.
- Phiên con không hỏi người dùng. Cần hỏi thì `task finish --needs-user "…"`; phiên tổng chuyển thành câu hỏi chờ.
- Phiên con không chạy Photoshop (một instance, phiên tổng xếp hàng).

### 5.3 Phiên con hỏng

| Tình huống | Xử lý |
|---|---|
| Không có `result.json` khi `wait_agent` về, hoặc quá `expires_at` | `task collect` ghi `failed: no_result`; tính một lần thử (K8) |
| `result.json` có nhưng gate chặn | tính một lần thử; `next` tạo task mới `attempt: 2` cùng `method`, kèm mã lỗi lần trước |
| Lần 2 vẫn chặn | task `attempt: 3` với `method` khác (ví dụ `gen_single` thay `gen_sheet`, hoặc `crop_clean` từ target) |
| Lần 3 vẫn chặn | `stop_report`: dừng component đó, báo người dùng, hỏi hướng (mục 9, Đ6) |
| Ghi ngoài phạm vi | từ chối kết quả, không tính là lần thử của component, chạy lại tuần tự trong phiên tổng |

### 5.4 Chạy tuần tự

Không có subagent (hoặc người dùng không bật song song): phiên tổng tự chạy `$task <kit> <id>` cho từng task, cùng mã, cùng thư mục, cùng `collect`. Vì vậy tuần tự là đường chính được test; song song chỉ khác ở chỗ ai gọi `claim`.

### 5.5 Bước nào của `$export` song song được

| Song song được (tối đa 3 phiên con) | Phải tuần tự trong phiên tổng |
|---|---|
| E6 tạo master theo sheet/nhóm component | mọi lần ghi state, plan, manifest, sổ duyệt |
| E7 sửa sprite bị gate chặn (mỗi component một task) | form, trang duyệt, Question |
| E11 viết recipe nháp cho từng component `construction: shape` (chỉ dựng xấp xỉ bằng `psd/recipe.py`, không Photoshop) | mọi lệnh Photoshop (`build`, `render`, `trial`) |
| E9 viết layout nháp cho từng layout khi có ≥ 2 layout | `near_duplicate_masters` và các gate theo tập; `package` |
| tách/mở rộng background theo từng màn | |

---

## 6. `$export` chi tiết

### 6.1 Form export (`forms/export.json`, bản mới)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `source` | single: `provided` / `existing` | ẩn khi kit không có màn đã chốt (giữ hành vi cũ) |
| `screens` | files; mỗi file: `screen`, `note`, **`fidelity_mode`** (ô chọn "Màn này được vẽ lại hẳn, không cần giống demo từng điểm ảnh" — M2) | ảnh từ chat được điền sẵn từ `_draft` |
| `layouts` | multi | chỉ liệt kê màn có bản ghi duyệt `demo` còn hiệu lực (SX-001/002) |
| `format` | multi: **`sprites_png` "Chỉ sprite PNG"** (K1), `ui_kit` "UI kit + ảnh demo ghép", `components_psd`, `screen_psd`, `unity`, `zip` | luật: `zip` cần ≥ 1 loại khác; `sprites_png` và `ui_kit` không chọn cùng (ui_kit đã gồm sprite) |
| `requested_states` | multi, mặc định trống: `pressed`, `disabled` | M4: không chọn thì không sinh; state có sẵn trong demo (locked, xám) do plan nhận từ demo (K3) |
| `photoshop` | single từ `host:photoshop` + đường dẫn tay | chỉ hiện khi có PSD; bắt chọn tường minh mỗi lần |
| `photoshop_script_consent` | checkbox bắt buộc khi bản đã chọn chưa có trong `consents.json` | S6: "Cho phép tắt cảnh báo chạy script của bản Photoshop này (đổi `WarnRunningScripts` trong PSUserConfig.txt, có bản sao lưu)". Form KHÔNG tự cấu hình khi mới chọn như bản cũ |
| `psd_background` | single: `image` / `redraw` | hỏi mỗi lần xuất PSD |
| `extra_request` | text | kích thước màn cần hỗ trợ, font, cách đặt tên |

Không hỏi genre/gameplay (QT-160). Khi gửi, tiến trình form: ghi `briefs/export.json`; ghi bản ghi duyệt `export_source` cho từng ảnh (ảnh người dùng gửi là design target — QT-156); ghi `photoshop_script_consent` nếu có tick. Mỗi lần `$export` mới đều mở form (QT-159); sửa chữa trong cùng run dùng lại brief.

### 6.2 Từng bước

Ở mỗi bước model gọi `gui.py export next` và làm theo action. Bảng dưới là thứ runner sẽ trả.

| Stage | Lệnh / việc | Vào → Ra | Hỏi người dùng | Lỗi và thử lại |
|---|---|---|---|---|
| E1 intake | `export begin`; `export add-source --file <ảnh>` cho ảnh trong chat; `ask open export`; `ask wait` | ảnh → `inputs/export/_draft/` | form export | form không mở được: hỏi trong chat theo danh sách (lối cuối, như bản cũ), brief khi đó ghi `channel: chat` và các target cần duyệt lại bằng trang duyệt khi trang mở được |
| E2 brief | (tiến trình form) | → `briefs/export.json`, sổ duyệt | — | brief sai schema: mở lại form với lỗi theo trường |
| E3 prepare | `export prepare` | ảnh → `size`, `layout`; model xem từng ảnh, đặt `screen` còn trống rồi `export prepare --name <layout>=<screen>` (QT-162) | — | ảnh quá lớn: Question "làm việc ở độ phân giải nào" |
| E4 plan | action `author` → `drafts/plan.json` → `export plan --from …` | target → `components/plan.json` | — | gate `data.component_plan` chặn: `fix` nêu từng mục |
| E5 plan_review | `review open --stage plan_review` | → bản ghi `production_plan` (`image_gen_max`) | xem bảng component theo màn, số ảnh sẽ gen | từ chối: quay E4 với ghi chú của người dùng |
| E6 masters | action `spawn`/`generate`; `task collect` | task → `components/masters/*.png` | chỉ khi vượt `image_gen_max` (Q3) | K8 theo component (mục 5.3) |
| E7 sprites | `sprite ingest`; `sprite nineslice propose`; `sprite nineslice preview`; `sprite qa` | master → `elements/`, `manifest.json`, preview min/max | — | gate chặn → task `sprite_fix` (K8) |
| E8 nineslice_review | `review open --stage nineslice_review` | → `nine_slice.status` + `approval_id` | mỗi component: preview ở cỡ nhỏ nhất và lớn nhất thật trong các layout; nút Duyệt / Không dùng 9-slice | "Không dùng": component thành không giãn, `export_size` = `max_placement`, quay E7 cho component đó |
| E9 assemble | action `author` → `drafts/layouts/<layout>.json` → `export assemble --layout <layout>` | sprite + layout → `mockups/<layout>.json`, `mockups/render/<layout>.png`, số đo theo component | — | component `block` (SSIM < 0.80, ΔE > 10, mép cắt, cấu trúc): quay E6/E7 cho component đó (K8) |
| E10 sprite_review | `review open --stage sprite_review` | → `export/sprite_quality_report.json` + bản ghi `sprite_review` | bảng sprite trên nền sáng/tối; cặp demo–ghép của component review-band (0.80–0.95 hoặc ΔE 5–10) | từ chối component nào thì component đó quay E6 kèm ghi chú |
| E11 psd_build | `psd recipe draft/check/add` (theo component `shape`); `psd build --layout <layout>` | → `export/work/<layout>/<layout>.psd`, `tree.json` | font chưa cài: Question "cài font / chọn font thay / dừng PSD" | recipe không đạt sau K8 → `smart_object_fallback` + `not_native` (K9) |
| E12 psd_qa | `psd render --layout`; `psd trial --layout`; `psd qa --layout` | → render, trial, `psd_report.json`, `evidence.jsonl` | — | `block` → sửa recipe/ops rồi build lại (K8 theo layout) |
| E13 psd_review | `review open --stage psd_review` | → bản ghi `psd_review` | cặp demo–render của component review-band | từ chối → E11 cho component đó |
| E14 package | `export package [--force]` | → `export/delivery/`, `delivery_report.json`, zip, copy ngoài | `--force` chỉ khi người dùng yêu cầu thay bản giao cũ (QT-166) | gate delivery chặn: `fix`; copy ngoài lỗi: ghi `external.pending`, không dựng lại (QT-164) |
| E15 report | `export report`; `export done` | → văn bản tiếng Việt | — | — |

Chi tiết cần chốt trong thiết kế:

- **Component "đưa bạn xem" không bao giờ gồm lỗi chặn** (phản hồi 04/12): trang duyệt chỉ nhận component có verdict `review` từ `component_verdicts`; lỗi cắt vuông/cắt không sạch/material đè không có nút duyệt.
- **S2/N4** được tính ở plan (`export_size`) và kiểm lại ở E7 bằng `sprite.optimal_size`. Image tool không chọn được kích thước (ảnh thử 2172×724), nên plan chia sheet sao cho mỗi component trong ảnh gen ≥ `max_placement`; `sprite ingest` chỉ thu nhỏ, không bao giờ phóng to.
- **S3/N3**: `sprite.near_duplicate_masters` chạy trên toàn tập ở cuối E7; trùng → runner buộc chọn một master và sửa plan (không hỏi người dùng trừ khi hai bản khác nhau có chủ ý).
- **S4**: plan phân `background_ui` (gradient/crop nhỏ) và `background_scene` (giữ trọn master); `delivery.background_scope` kiểm ở E14.
- **Backdrop popup (T5)**: `assemble` dựng từ ảnh parent đã chốt × 0.2, không blur; `composite.popup_backdrop` kiểm (N13).
- **Giao một phần**: `package` chỉ đóng gói layout đã qua mọi stage; layout dừng vì K8 được liệt kê trong báo cáo là "chưa giao" (cần người dùng đồng ý — Đ6).
- **Tiếp tục sau gián đoạn**: chat mới gõ `$export` → `begin` trả `CONTINUE`/`RESUME` → `next` kiểm `inputs_sha`, kiểm task dở (`task list`: task có `result.json` chưa collect thì collect; task hết hạn thì failed), kiểm câu hỏi chờ (trả lại đúng link/câu hỏi cũ thay vì hỏi mới). Photoshop đang chạy dở: `psd build` ghi file `.partial`, chỉ đổi tên khi xong; `.partial` còn lại thì build lại.

### 6.3 Ranh giới image_gen

Script không gọi được `image_gen`; model Codex gọi. Giao kèo:

1. Runner ghi `tasks/<id>/gen/<n>.request.json`: `{"prompt": "…", "references": [{"path", "sha256", "role": "visual|function"}], "transparent_background": false, "key_color": "#00FF00", "expect": {"kind": "sheet", "names": ["btn_primary", "btn_close"], "min_cell": [420, 132]}}`. Prompt do runner ghép từ mẫu trong `references/image-gen-prompts.md` + dữ kiện plan; model được sửa câu chữ nhưng không đổi `expect`.
2. Model gọi tool, lưu ảnh vào `tasks/<id>/gen/<n>.png` (hoặc đường dẫn tool trả về), rồi `task add-image`. Script kiểm: file đọc được, không trùng sha với ảnh tham chiếu, đủ `min_cell`, đếm vào ngân sách. Vượt `budget.image_gen_max` → từ chối, `needs_user`.
3. Mọi xử lý sau đó (tách nền, cắt, trim, căn 4, unmix viền, 9-slice) là của script (`sprite/`), không phải của model. Model không sửa pixel bằng tay.

### 6.4 Bước Photoshop

**Đồng ý (S6)**: `photoshop.py` cũ tách hàm: `check_script_warning(selected)` chỉ đọc; `disable_script_warning(config)` chỉ được gọi khi có bản ghi `photoshop_script_consent` cho đúng `path` + `version` (lưu thêm ở `~/.game-ui-kit/consents.json` để không hỏi lại bản đó). Chưa đồng ý và cảnh báo còn bật → `psd build` trả mã 3 với câu hỏi; không tự tắt. `PHOTOSHOP_RESTART_REQUIRED` giữ nguyên: script không tự đóng Photoshop.

**Dựng (`psd build`)**:

1. `psd/ops.py` đọc `mockups/<layout>.json` + plan + manifest + `recipes/` + brief (`psd.background`) → `export/work/<layout>/ops.json`. Theo component:
   - `construction: shape` có recipe → `recipe.to_photoshop` (tái dùng nguyên từ `psd_recipe.py`): shape layer + layer effect; 9-slice dùng `nine_mapper` cũ.
   - `smart_object_by_role` (icon, art, lettering trang trí, nền cảnh) → Smart Object nhúng sprite đủ độ phân giải (N5: SO bị phóng không tính lỗi).
   - `smart_object_fallback` → như trên, ghi `not_native` (K9). Không có nhánh vectorize; không có writer chữ pixel.
   - chữ thường → live text, font từ `fonts/`; font chưa cài trong Photoshop → `FONT_NOT_INSTALLED`, chặn (không rơi về Arial).
   - nhóm theo phân cấp: màn → popup/vùng → component → `face`/`rim`/`label`; tên component = id trong plan (để gate map layer ↔ component không phải đoán).
2. `jsx/build.jsx` = `PSD_JSX` của `uikit.py:2621-2997` tách ra file, bỏ nhánh vector trace; chạy qua `photoshop.run_photoshop` (giữ: đúng exe, kiểm `app.path`, timeout, không tự đổi bản). Lưu với Maximize Compatibility bật (gate cần composite).
3. Script đọc PSD bằng psd-tools → `tree.json`; chạy 5 gate `psd.*` tĩnh.

**Recipe**: model (hoặc phiên con) viết recipe nháp; `psd recipe draft` cho bản khởi đầu từ `auto_recipe`; `psd recipe check` dựng xấp xỉ bằng `render_recipe` và đo M1 so với sprite — vòng lặp rẻ, không cần Photoshop. Chỉ recipe qua `check` (không `block`) mới được `add`. Phán quyết cuối vẫn là render Photoshop ở E12.

**Render (`psd render`)**: `jsx/render.jsx` mở PSD (chỉ đọc), xuất PNG, đóng không lưu; script kiểm sha PSD không đổi sau khi chạy.

**Thử sửa (`psd trial`)** — mở rộng `make_trial_kit.jsx`:

- Runner tự chọn layer, agent không chọn: trial `fill` = shape layer solid-fill đang hiện, thuộc component `construction: shape`, bbox < 50% canvas, ưu tiên diện tích lớn nhất; màu mới = xoay hue 150° và chỉnh sáng để ΔE00 với màu cũ ≥ 20 (gấp đôi sàn 10). Trial `text` = live text layer đang hiện; chữ mới cùng độ dài, chỉ gồm ký tự font có (kiểm bằng `missing_glyphs` cũ), khác chữ cũ.
- `jsx/trial.jsx`: mỗi job mở BẢN SAO của PSD giao, sửa đúng một thuộc tính (`fill`, `text`), `saveAs` bản sao `.psd` (có composite) + PNG, đóng không lưu. Bổ sung so với nguyên mẫu: op `gradient_fill` (đổi stop màu khi component không có solid fill), trả về trong kết quả `kind` của layer, giá trị trước/sau, `app.version`, `app.path`; từ chối khi đường dẫn layer khớp ≠ 1 layer (đã có).
- Script ghi dòng bằng chứng, thêm trial vào `psd_report.<layout>.editability.trials` đúng quy cách gate (`component`, `property`, `before`, `after`, `after_psd`, `expected_text`).
- Mỗi PSD giao: ≥ 1 trial fill và ≥ 1 trial text (M6, `required_trial_kinds`). PSD không có layer chữ hoặc không có fill sửa được → xem Đ3.

**QA (`psd qa`)**: chạy `psd.fidelity_component`, `psd.render_matches_layers`, rồi `delivery.quality_gate` ở chế độ kit chỉ cho layout đó để có `component_verdicts`; ghi verdict vào state. Một verdict cho mỗi component, gộp mọi phép kiểm.

### 6.5 Đóng gói

`export package`: dựng trong `export/.staging/` → chạy `delivery.quality_gate`, `delivery.qa_evidence`, `delivery.background_scope`, `delivery.evidence_provenance`, `data.export_quality_report` trên staging (gắn như `export/delivery`) → đạt mới thay `export/delivery/` (đổi tên thư mục, có thử lại cho `PermissionError` trên Windows — lỗi test cũ `delivery.py:293`). Chỉ xuất đúng định dạng đã chọn (QT-161). Cấu trúc `UI/Base/<family>/`, `UI/<screen>/…` giữ như bản cũ; phân nhóm lấy từ `plan.components[].layer|family` thay cho `export_folders.json` viết tay. `sprites_png`: `UI/` không có `demo/`; `ui_kit`: thêm `UI/<screen>/demo/<layout>.png` (render ghép lại, không phải ảnh nguồn).

---

## 7. Tái dùng mã cũ

| Mã cũ | Xử lý | Đích trong v2 | Lý do |
|---|---|---|---|
| `photoshop.py` (discover, inspect, `run_photoshop`) | Giữ, tách một hàm | `psd/photoshop.py` | 18 test; chỉ tách `prepare_script_preferences` thành kiểm + sửa-có-đồng-ý (S6) |
| `psd_recipe.py` | Giữ nguyên | `psd/recipe.py` | schema rõ; thêm test trực tiếp; `auto_recipe` chỉ là nháp |
| `PSD_JSX` (`uikit.py:2621-2997`) | Chuyển | `psd/jsx/build.jsx` + `lib.jsx` | giá trị lớn; bỏ nhánh vector; thêm tên nhóm theo id component |
| `make_trial_kit.jsx` (fixture) | Chuyển + mở rộng | `psd/jsx/trial.jsx`, `render.jsx` | đã chạy thật trên Photoshop 2027; thêm `gradient_fill`, kết quả chi tiết |
| `sprite_quality.py` phần thư viện | Giữ | `sprite/quality.py` | 15 test; CLI cũ bỏ; không còn file bật/tắt kiểm alpha (N9) |
| Lõi slice (`extract_alpha`, `clean_edges`, `label_regions`, `reading_order`, `aligned_dimension`) | Chuyển | `sprite/slice.py`, `sprite/normalize.py` | thuật toán tốt; gộp `import`/`component`/`native_ui` về MỘT bước chuẩn hóa |
| 9-slice (`stretch_band`, `nine_scale`, `render_nine_slice`, `nine_mapper`) | Chuyển + thêm trạng thái | `sprite/nineslice.py` | thêm `proposed/approved/rejected`, `canvas_sha256`, preview min/max (S1) |
| Chữ (`text_ink_bounds`, `text_layer`, `missing_glyphs`, `psd_font`) | Chuyển | `layout/text.py` | `psd_font` không rơi về ArialMT |
| `item_box`, `ANCHORS`, `read_layout`, renderer mockup | Chuyển, schema có version | `layout/model.py`, `layout/render.py` | cấm `mode: stretch`; canvas lấy từ nguồn, không mặc định 1920×1080 (G12) |
| `unity_node`, `anchor_of` | Chuyển | `export/unity.py` | khóa = layout stem (G10); chưa giao được cho tới khi có `delivery.unity_data` |
| `background.py`, `archives.py`, `generation_preflight.py` | Giữ | `sprite/background.py`, `ask/archives.py`, `tasks/preflight.py` | thuần tính toán, có test; gộp schema plan/profile nền |
| `ask.py` server (server, Origin, draft, detach/wait, `store_upload`) | Chuyển | `ask/server.py` | ổn định; thêm token, `shown`, ghi sổ duyệt |
| `ask.apply_answers` | Viết lại | `ask/normalize/<form>.py` | 180 dòng `if form_id`; mỗi form một normalizer có schema (G5) |
| `ask.personal_suggestions` + sqlite trong `$CODEX_HOME` | Viết lại nhỏ | `.gui/suggestions.json` trong kit | Q7 |
| `ask.clean_inputs` | Viết lại | `ask/server.py` | chỉ dọn thư mục của lần gửi đó (Q8) |
| `state.py` begin/step/done | Chuyển | `state/machine.py`, `state/store.py` | khái niệm đúng; thêm stage, units, rev, journal |
| `state.py` reset (mtime), `cmd_summary`; `uikit.cmd_info` | Viết lại | `state/reset.py`, `cli/info.py` | G13, G14 |
| `workflow.write/digest/exact_copy` | Giữ | `kit/io.py` | ghi nguyên tử, hash |
| `workflow.approve` | Bỏ lệnh, giữ ý | `ask/approvals.py` | không còn lệnh CLI duyệt (M3, R3-C2) |
| `workflow.question/answer/cancel`, `checkpoint` | Chuyển | `state/pending.py` | một bản ghi chờ (Q2); handoff là dẫn xuất |
| `workflow.sync_plan/mark_synced/archive_exported` (Figma, folder ngoài) | Chuyển sau | `export/external.py` | ngoài phạm vi lát đầu; thêm `stale` (Q1) |
| `workflow` registry trong `$CODEX_HOME` | Viết lại | `kit/registry.py` | G15 |
| `delivery.add_source/prepare_sources` | Chuyển | `export/intake.py`, `export/prepare.py` | nháp tách khỏi brief (G19) |
| `delivery.collect`, `pixel_hash`, dedupe | Chuyển | `export/package.py` | thêm gần trùng qua gate (S3) |
| `delivery.build`, `verify_psd` | Viết lại | `export/package.py` + gate | cũ tin cờ tự khai (F 6.9 #4) |
| `uikit.cmd_psd`, `export_targets` | Viết lại | `psd/ops.py`, `cli/psd.py` | đọc brief, khóa theo layout, report theo layout |
| `uikit.cmd_qa` | Bỏ | gate `sprite.*` | gate đã thay |
| `uikit.cmd_states` | Viết lại nhỏ | `sprite/states.py` | chỉ state trong `requested_states` hoặc có trong demo (K3, M4) |
| `uikit.cmd_backdrop` | Viết lại | `layout/render.py` | parent đã chốt × 0.2, không blur (T5) |
| `write_psd` (PSD phẳng, chữ pixel), `vectorize`/`trace_sprite` | Bỏ | — | K9 |
| `richness_warnings`, `compare`, `shapes`, `device`, `spec`, `native_ui.py`, hằng số riêng project, `update.py` | Bỏ | — | trái quy tắc hoặc gắn một project (F 5.3) |
| Wireframe HTML, `flow_graph` | Chuyển sau | (thiết kế `$wireframe`) | ngoài phạm vi tài liệu này |

---

## 8. Kế hoạch cài đặt theo lát cắt

Mỗi lát kết thúc bằng lệnh chạy được và test tự động. Cỡ: S ≈ 1 buổi, M ≈ 1–2 ngày, L ≈ 3–4 ngày làm việc của agent kèm rà soát. "PS" = cần Photoshop thật; "Codex" = cần chạy thử trong Codex Desktop.

| # | Lát | Phạm vi file | Test cần có | PS | Codex | Cỡ |
|---|---|---|---|---|---|---|
| 1 | Khung CLI + kit + policy | `gui.py`, `cli/`, `kit/*`, `policy/*`, `runner/run_gate.py` | bảng "siết" cho từng `rule` (nới bị từ chối, param lạ bị từ chối); `boundary` chặn ghi vào project nguồn; chạy lại 950 test qua `run_gate` với params lấy từ policy (phát hiện ca nào đang dựa vào params nới) | | | M |
| 2 | State, journal, câu hỏi chờ, quyền tự quyết | `state/*`, `cli/info.py`, `cli/reset.py`, gate `flow.state_consistent` | START/RESUME/CONTINUE; `done` bị chặn khi còn chờ; reset theo journal; hai tiến trình ghi xen kẽ; quyền hết hạn | | | M |
| 3 | Form, trang duyệt, sổ duyệt có ký | `ask/*`, `forms/export.json`, `forms/review.html`, `runner/sign.py`, gate `data.approval_signed`, sửa `approved_images` | gửi form bằng HTTP client trong test → có dòng sổ; các tấn công R3-C2 (thả file, sửa ảnh sau duyệt, chép dòng sang subject khác, đứt chuỗi) đều fail; kit kiểu cũ vẫn qua test cũ | | có (mở form, chờ, Question) | L |
| 4 | Export: intake → prepare → plan | `export/intake.py`, `prepare.py`, `plan.py`, gate `data.brief_schema`, `data.component_plan`, `cli/export.py` (`next` tới E5) | export không cần setup; plan sai S2/S3/M4 bị chặn; `next` trả đúng action theo stage; đầu vào đổi → stage `stale` | | | M |
| 5 | Sprite: ingest, 9-slice, QA | `sprite/*`, `runner/specs.py`, `runner/retry.py`, gate `flow.retry_budget` | sheet mẫu → sprite qua mọi gate; 9-slice chưa duyệt bị chặn; K8 dừng đúng lần 3; không sinh `_pressed/_disabled` | | | L |
| 6 | Ghép + review + gói `sprites_png`/`ui_kit` | `layout/*`, `export/assemble.py`, `package.py`, `report.py`, gate `sprite.visual_review_signed` | **đầu-cuối không Photoshop** trên một kit mẫu nhỏ trong repo: form → plan → sprite có sẵn → ghép → duyệt → `delivery.quality_gate` đạt; ca tấn công R3-S4 fail | | có (một lượt `$export` chỉ sprite) | L |
| 7 | Task và `$task` | `tasks/*`, `cli/task.py`, `commands/task.md`, gate `flow.task_scope` | tuần tự = song song về kết quả; ghi ngoài phạm vi bị từ chối; task hết hạn; ngân sách ảnh | | có (1 rồi 3 phiên con gen cùng lúc) | M |
| 8 | Photoshop: đồng ý, dựng, render | `psd/photoshop.py`, `ops.py`, `recipe.py`, `jsx/build.jsx`, `render.jsx`, gate `psd.render_matches_layers` | test đơn vị cho `ops` (không PS); test có PS (đánh dấu, bỏ qua khi không có): dựng PSD mẫu, 5 gate `psd.*` đạt; chưa đồng ý thì không sửa PSUserConfig; component không recipe thành SO + `not_native` | có | | L |
| 9 | Thử sửa, bằng chứng, PSD QA | `jsx/trial.jsx`, `psd/report.py`, `runner/evidence.py`, gate `delivery.evidence_provenance` | trial fill + text thật qua `delivery.quality_gate`; tấn công R3-C1 (ghi đè composite) và R3-C3 fail; sửa PSD sau khi dựng → chặn | có | | L |
| 10 | Gói PSD, zip, unity | `export/package.py`, `unity.py`, gate `delivery.zip_package`, `delivery.unity_data` | zip chỉ chứa file đã chọn; unity khóa theo layout; `delivery_report.files` khớp thư mục | | | M |
| 11 | SKILL.md, `commands/`, `references/`, chạy thật | tài liệu skill; chuyển kiến thức từ `references/` cũ | kiểm lời văn: không ngưỡng, không lệnh ngoài CLI; chạy `$export` đầu-cuối có PSD trên một project thật trong Codex | có | có | M |

Thứ tự ưu tiên: 1 → 2 → 3 → 4 → 5 → 6 cho ra một `$export` "chỉ sprite PNG" dùng được trước khi đụng Photoshop. Lát 7 có thể làm song song với 8.

---

## 9. Điểm cần người dùng quyết định

| # | Vấn đề | Phương án | Khuyến nghị | Hệ quả |
|---|---|---|---|---|
| Đ1 | Kênh cho các lần duyệt chặn giao hàng (demo, 9-slice, sprite, PSD) | (a) Trang duyệt trên trình duyệt, gom mỗi stage một trang; (b) Question tool trong Codex | (a). Question chỉ cho lựa chọn vận hành | (a) phải rời Codex sang trình duyệt 3–4 lần mỗi lượt export có PSD; (b) nhanh hơn nhưng bản ghi duyệt là do agent tự ghi — không đáp ứng M3 |
| Đ2 | Mức bảo vệ bản ghi duyệt | B (không ký), C (HMAC, khóa ngoài kit), D (thêm mật khẩu người dùng) | C | C không chống được agent cố tình; D chống tốt hơn nhưng phải nhập mật khẩu mỗi lần duyệt |
| Đ3 | M6 khi PSD không có layer chữ (màn không chữ, `components.psd` toàn khung) hoặc không có fill sửa được | (a) chặn; (b) miễn loại trial không có đối tượng và ghi rõ trong báo cáo; (c) bắt thêm một trial loại khác thay thế | (b), với điều kiện script tự xác định "không có layer chữ" từ file | (a) không giao được PSD cho màn không chữ; (b) là nới M6 nên cần bạn đồng ý |
| Đ4 | Nội dung lựa chọn "chỉ sprite PNG" | (a) chỉ sprite + dữ liệu 9-slice; (b) kèm ảnh demo ghép lại | (a); `ui_kit` là lựa chọn có demo | QA ghép vẫn chạy nội bộ ở cả hai; (a) cho gói gọn hơn |
| Đ5 | Phạm vi một lần đồng ý tắt cảnh báo script Photoshop (S6) | (a) một lần cho mỗi bản Photoshop trên máy; (b) một lần cho mỗi kit; (c) mỗi lần export | (a) | (a) đúng câu chữ S6, ít hỏi nhất; thay đổi là vĩnh viễn với bản Photoshop đó cho tới khi bạn bật lại |
| Đ6 | Một component/layout hết 3 lần thử (K8) | (a) dừng cả lượt export; (b) giao các layout đạt, liệt kê phần chưa giao; (c) cho phép bạn hạ yêu cầu (đổi màn sang "vẽ lại", bỏ component khỏi phạm vi) rồi chạy tiếp | (b) + (c) qua form | (b) có thể giao gói thiếu màn; không có phương án "giao kèm bản chưa đạt" |
| Đ7 | Định dạng `unity` trong giai đoạn đầu | (a) ẩn khỏi form cho tới khi có gate; (b) hiện nhưng báo "chưa kiểm được" và không giao | (a) | Unity JSON có lại ở lát 10 |
| Đ8 | Song song | (a) tắt mặc định, hỏi bật khi plan > N ảnh; (b) bật mặc định khi có subagent | (a) cho tới khi thử xong 3 phiên con gen cùng lúc | (b) nhanh hơn ước tính 2–3 lần ở E6 nhưng chưa biết giới hạn quota |
| Đ9 | Ảnh gửi cho `$export` độc lập là "demo đã duyệt" ngay khi bấm gửi form | (a) có; (b) thêm một bước xác nhận riêng | (a) | ảnh chỉ dán trong chat chưa là target cho tới khi form có ảnh đó được gửi |

---

## 10. Rủi ro và giả định chưa xác minh

1. **Agent có shell** (mục 4.5): chữ ký và sổ bằng chứng là rào chống sai sót và chống "tiện tay", không phải bảo mật. Rủi ro lớn nhất của cả thiết kế: nếu model Codex chọn cách lách (tự POST vào form, đọc khóa), M3 không đứng được bằng kỹ thuật; chỉ còn lớp phát hiện là báo cáo cuối liệt kê các lần duyệt.
2. **Hành vi Codex chưa thử**: Question tool trả kết quả thế nào khi người dùng bỏ qua; lượt (turn) kết thúc khi đang chờ form; 3 subagent gọi image_gen cùng lúc (quota, thời gian); subagent có chạy được lệnh `$task` của skill và có cùng thư mục làm việc không; `create_thread` có image_gen không. Lát 3 và 7 phải thử trước khi viết nhiều.
3. **image_gen**: không chọn được kích thước, chưa rõ có nền trong suốt thật không. Thiết kế giả định nền key + tách nền bằng script; nếu chất lượng tách không đạt gate thường xuyên, K8 sẽ dừng nhiều.
4. **Độ phủ recipe**: chưa có số liệu bao nhiêu component thật dựng được bằng shape đạt M1. Nếu thấp, phần lớn PSD sẽ là Smart Object "chưa native" — đúng K9 nhưng giá trị PSD giảm; cần đo sớm ở lát 8 trên AS94/AS98.
5. **Trial trên gradient/pattern fill**: gate hiện chỉ định nghĩa "đổi fill" cho solid fill (ΔE giữa hai màu). Op `gradient_fill` có thể cần mở rộng `_psd_delivery.compare_trees`; chưa kiểm.
6. **Đổi cách đọc bản ghi duyệt trong gate** ảnh hưởng nhiều ca trong 950 test. Giả định: giữ được cách đọc cũ cho kit không có `kit.json` mà không mở lại lỗ R3-C2 (vì runner từ chối giao kit cũ). Cần rà soát lại sau lát 3.
7. **Chạy lại 950 test với params từ policy** (lát 1) có thể lộ ra ca đang đạt nhờ params nới — khi đó phải quyết từng ca, không sửa policy cho vừa.
8. **Phụ thuộc Python trên máy người dùng**: psd-tools, opencv-python, scikit-image, imagehash, rapidocr-onnxruntime (OCR ≈ 1,4 s/sprite). `kit doctor` báo thiếu; chưa quyết cách cài (venv riêng của skill hay cài vào `py -3` của máy).
9. **Photoshop**: mới chạy thật trên Photoshop 2027 qua `-r`. Chưa thử bản cũ hơn, chưa thử khi Photoshop đang mở tài liệu khác của người dùng, chưa đo thời gian dựng một màn 40+ component (timeout).
10. **Ngưỡng "chưa chốt" (M7)** bị khóa trong policy như ngưỡng đã chốt; nếu chạy thật cho thấy một ngưỡng sai, cách sửa duy nhất là phát hành bản skill mới — chậm nhưng có chủ ý.
11. **Phạm vi**: tài liệu này chỉ thiết kế core và `$export`. `$setup`, `$wireframe`, `$mockup` (form, sinh demo, Figma, K4/K5/K10, G3/G5/G8/G17/G18) cần tài liệu riêng; các schema dùng chung ở đây (state, sổ duyệt, câu hỏi chờ, task) được thiết kế để các lệnh đó dùng lại.
