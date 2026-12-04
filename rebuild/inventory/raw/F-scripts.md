# F — Kiểm kê mã nguồn `game-ui-kit/scripts/*.py`

Phạm vi: đọc toàn bộ 14 script trong `game-ui-kit/scripts/` (bản ở commit `5157a3e`, nhánh `rebuild/skill-v2`) và danh sách test trong `tests/`. Không sửa mã. Đường dẫn trong bảng viết tắt: `uikit` = `game-ui-kit/scripts/uikit.py`, tương tự cho các file khác. Số dòng theo file hiện tại (uikit.py thực tế 3706 dòng, ask.py 1163 dòng).

Kết quả chạy test (`py -3 -m unittest discover -s tests`, máy hiện tại, ~26 giây; pytest chưa cài): **125 test, 124 đạt, 1 lỗi** — `test_standalone_export.test_available_native_font_is_a_single_base_resource` hỏng ở `delivery.py:293` (`os.replace(stage, destination)` → `PermissionError [WinError 5]` trên Windows). Lần chạy này các test trình duyệt đều đạt (khác với audit ngày 04/12 ghi 7 failures + 12 errors do Chromium). Như vậy các test trình duyệt và `os.replace` phụ thuộc môi trường, có thể lúc đạt lúc hỏng.

---

## 1. Lệnh, chức năng, đầu vào và đầu ra theo từng script

### 1.1 `uikit.py` — CLI chính (24 subcommand, `main` ở uikit:3521-3702)

Mã thoát chung (docstring uikit:7): 0 = ok, 1 = lỗi dùng/đầu vào, 2 = kết quả cần sửa. Riêng `psd` dùng thêm 3 = cần người dùng chọn (uikit:3098, 3110, 3115). `die()` in `CODE: message` ra stderr (uikit:46-48).

| Lệnh | Hàm (file:dòng) | Đọc | Ghi | Ghi chú |
|---|---|---|---|---|
| `slice` | `cmd_slice` uikit:246-339 | ảnh sheet, `<sheet>.txt` (tên), `manifest.json` | `elements/<name>.png`, `preview/<sheet>_labeled.png`, `manifest.json` | Tách nền (alpha thật hoặc màu key), gom vùng, sắp theo dòng, căn canvas lên bội số 4. |
| `import` | `cmd_import` uikit:369-425 | thư mục/ảnh PNG/WebP, `--map` | `elements/…png` (PNG copy nguyên byte, WebP chuyển PNG), `manifest.json` | Không trim, không căn 4 (uikit:412-415). |
| `backdrop` | `cmd_backdrop` uikit:1110-1137 | layout của màn cha | `elements/backgrounds/bg_blur_<screen>.png`, manifest | Dựng lại màn từ layout rồi blur + dim. |
| `shapes` | `cmd_shapes` uikit:1189-1213 | manifest | `elements/shapes/shape_*.png` 256×256 | Hình trắng chuẩn, vẽ bằng PIL. |
| `palette` | `cmd_palette` uikit:587-624 | ảnh hoặc `--hex` | `style/palette.json` `{source, colors}`, `preview/palette.png` | Không ghi đè nếu thiếu `--force` (uikit:592-593). |
| `fonts` | `cmd_fonts` uikit:664-699 | `fonts/*.ttf|otf`, layouts | tải font + license từ GitHub raw vào `fonts/` | Thoát 2 nếu thiếu glyph (uikit:699). |
| `compare` | `cmd_compare` uikit:468-531 | `style/palette.json`, `style/style_anchor.png`, `style/references/`, sprite import | `compare_report.json`, `preview/compare.png` | Chỉ cảnh báo, luôn thoát 0. |
| `nineslice` | `cmd_nineslice` uikit:771-810 | sprite theo `--match` | `manifest.elements[].nine_slice`, `preview/nineslice/*.png` | Gợi ý viền tự động, luôn thoát 0. |
| `states` | `cmd_states` uikit:813-845 | sprite trạng thái normal | `elements/<base>_disabled.png`, `<base>_pressed.png`, manifest (`derived_from`) | **Sinh disabled** — xem mục 3. |
| `wireframe` | `cmd_wireframe` uikit:1758-1771 | `mockups/*.json`, `assets/wire_icons.json` | `preview/wireframes/<stem>.png` | HTML → chụp bằng Edge/Chrome headless, không có thì vẽ PIL thô. |
| `mockup` | `cmd_mockup` uikit:1444-1485 | layouts, manifest, sprite, font | `preview/mockups/<stem>.png`, `<stem>_vs_reference.png`, `<screen>_variants.png`, `mockup_report.json` | Thoát 2 nếu có element thiếu. |
| `choose` | `cmd_choose` uikit:1488-1498 | layouts | `mockups/chosen.json` `{screen: stem}` | |
| `confirm` | `cmd_confirm` uikit:3037-3061 | layouts | `mockups/confirmed.json` | Lưu hash layout; sửa layout sau đó làm mất xác nhận. |
| `vectorize` | `cmd_vectorize` uikit:2397-2409 | sprite | `style/vector/<name>.json` | Lượng tử màu + dò biên thành path phẳng. |
| `recipe` | `cmd_recipe` uikit:2331-2386 | `style/recipes/<name>.json` | recipe tự đoán (`--auto`), `preview/recipes/*.png`, `recipes_report.json` | Chấm điểm khác biệt Lab. |
| `psd` | `cmd_psd` uikit:3089-3188 | `briefs/export.json` (photoshop.path), `briefs/setup.json` (lề), layouts, recipes, vector | `export/psd/<key>.jsx`, `<key>.psd`, `assets/*.png`, `assets/<key>_check.png`, `export/psd_report.json` | Sinh JSX (uikit:2621-2997) rồi chạy Photoshop đã chọn. |
| `unity` | `cmd_unity` uikit:3239-3280 | layouts, manifest, background QA | `export/unity/<key>.json` | Cây node, anchor, 9-slice, text, onClick. |
| `resize-layout` | uikit:3283-3305 | layouts | ghi đè `mockups/*.json` | Scale đồng dạng, căn giữa. |
| `device` | uikit:3325-3358 | layouts, profile background | `preview/devices/<screen>.png` | Mô phỏng tỉ lệ màn khác. |
| `spec` | uikit:3361-3395 | layouts, palette | `export/spec/<screen>.md` | Bảng bàn giao. |
| `flow` | `cmd_flow` uikit:1873-1933 | layouts (`goto`) | `preview/flow.png`, `demo/index.html`, `flow_report.json` | Thoát 2 nếu có link gãy. |
| `export` | `cmd_export` uikit:1999-2045 | layouts đã confirm | `export/psd/*.psd` (PSD phẳng tự viết, uikit:1970-1996), `export/png/*.png`, `export/export_report.json` | Chữ thành pixel (uikit:2044). |
| `info` | `cmd_info` uikit:2048-2114 | nhiều report/brief | stdout JSON | Gợi ý bước kế tiếp bằng tên lệnh Codex `$setup`… |
| `qa` | `cmd_qa` uikit:3420-3518 | manifest, `sheets/*.txt`, `compare_report.json`, layouts, `style/sprite_quality.json` | `qa_report.json`, `preview/contact_sheet.png`, có thể `export/sprite_quality_numeric.json` | Thoát 2 chỉ khi có `errors`. |

Hàm lõi dùng chung trong uikit: `extract_alpha` (83-114), `clean_edges` (117-152), `label_regions` (155-177), `reading_order` (180-191), `read_names` (194-205), `icon_signature` (231-243), `read_layout` (918-970), `item_box` (1066-1081), `fit_sprite` (973-999), `text_layer` (1011-1051), `build_layers` (1242-1321), `flatten` (1324-1328), `render_nine_slice` (746-764), `nine_mapper`/`item_mapper` (2412-2446), `build_tree` (2465-2518), `psd_ops` (2542-2618), `unity_node` (3196-3236), `export_targets` (3064-3086).

### 1.2 `ask.py` — form trình duyệt trên localhost

| Chức năng | Vị trí | Đọc | Ghi |
|---|---|---|---|
| CLI `ask.py <form> <kit> --out briefs/x.json` (mặc định tự tách tiến trình rồi chờ) | `main` ask:1119-1159 | `forms/<form>.json`, `forms/form.html` | `.gui/ask.json`, `briefs/<out>` |
| `--detach`, `--wait`, `--replace`, `--foreground`, `--clean`, `--kind`, `--screens` | ask:1121-1135 | | |
| Nạp form và đổ option động | `load_form` ask:354-408, `options_for` ask:175-202 | `references/catalog.md`, `references/form_suggestions.json`, `briefs/project_screens.json`, layouts, danh sách Photoshop | |
| Chuẩn hóa câu trả lời thành brief | `apply_answers` ask:573-755 | | record `{form, submitted, answers, …}` |
| Tải file lên | `store_upload` ask:760-793 (+ `archives.unpack`) | | `inputs/<form>/<where>/<sha10>_<stem>.<ext>` |
| Server HTTP | `FormServer`/`Handler` ask:802-928: GET `/`, `/spec`, `/wait`, `/kitfile`; POST `/upload`, `/draft`, `/submit`, `/close`, `/prototype-prefill`, `/photoshop-config` | | `.gui/drafts/<hash>.json` |
| Tách tiến trình / chờ | `start_detached` ask:1019-1075, `wait_answers` ask:1078-1116, `serve` ask:935-1016 | `.gui/question.json` | `.gui/ask.json` |
| Gợi ý cá nhân | `remember_kit`/`history_kits`/`personal_suggestions` ask:418-513 | sqlite `$CODEX_HOME/game-ui-kit/form-history.sqlite3` | sqlite |
| Dọn file đính kèm | `clean_inputs` ask:528-548 | mọi `briefs/**/*.json`, `.gui/drafts` | **xóa** file trong `inputs/` không còn được tham chiếu |
| Prefill prototype | `prototype_prefill` ask:263-321 | `briefs/prototype_facts.json`, `setup.json` của kit khác, `ProjectSettings/ProjectSettings.asset` của Unity | |

Mã thoát: 0 SUBMITTED, 4 WAITING/CANCELLED/TIMEOUT/WAITING_FORM/WAITING_QUESTION, 1 NO_FORM/server không khởi động.

### 1.3 `state.py` — trạng thái lệnh `$setup/$wireframe/$mockup/$export`

| Hành động | Vị trí | Hành vi |
|---|---|---|
| `begin <cmd>` | state:104-128 | NEEDS_SETUP (thoát 3) nếu wireframe/mockup thiếu `briefs/setup.json`; START/RESUME/CONTINUE; chụp baseline (size, mtime) mọi file, sao lưu file `.json/.md/.txt` ≤ 5 MB vào `.gui/backup/<cmd>/` |
| `step "<text>"` | state:131-140 | ghi bước hiện tại |
| `done` | state:143-162 | chặn (thoát 4) nếu còn câu hỏi chờ hoặc form chưa xong |
| `reset` | state:165-202 | **xóa** mọi file tạo sau baseline, khôi phục file text nếu chỉ có 1 lượt, xóa thư mục rỗng, gọi `clean_inputs` |
| `show`, `summary` | state:205-324 | in JSON tổng hợp (summary đọc rất nhiều brief) |
Mỗi lần `save` gọi `workflow.checkpoint` → ghi `.gui/handoff.json` (state:54-58).

### 1.4 `workflow.py` — dự án, ảnh chốt, master component, hàng đợi Figma, câu hỏi

| Lệnh | Hàm | Ghi |
|---|---|---|
| `resolve <project>` | `resolve_project` workflow:98-102 | đọc `$CODEX_HOME/game-ui-kit/projects.json` |
| `catalog --file` | `catalog` workflow:145-158 | `briefs/project_screens.json` |
| `approve --screen --image --evidence` | `approve` workflow:185-260 | `style/approvals/<screen>/<sha>.png`, `style/concepts/<screen>__approved.png`, `style/style_anchor.png` (lần đầu), `briefs/mockup/demos.json`, `briefs/mockup/<screen>.json`, `style/reusable_components.json`, `briefs/project_sync.json`, copy ra `approved_demo_folder` |
| `sync-plan`, `mark-synced` | workflow:263-307 | `briefs/project_sync.json` |
| `component --id --source --box` | `component` workflow:340-370 | `style/components/<id>.png`, `reusable_components.json` |
| `compose --file --output` | `compose` workflow:373-403 | ảnh demo ghép từ master |
| `question`, `answer`, `cancel-question` | workflow:406-436 | `.gui/question.json` |
| `checkpoint` | workflow:439-449 | `.gui/handoff.json` |
Hàm thư viện: `write` ghi nguyên tử (workflow:33-44), `exact_copy` có kiểm hash (161-178), `archive_exported` (310-337, gọi từ delivery).

### 1.5 `delivery.py` — chuẩn bị nguồn và đóng gói

| Lệnh | Hàm | Đọc | Ghi |
|---|---|---|---|
| `add-source <kit> <file> [--screen]` | delivery:53-67 | file | `inputs/export/screens/…`, `briefs/export.json` với `draft: true` |
| `prepare <kit>` | delivery:70-103 | `briefs/export.json` (`source=provided`) | `briefs/export_sources.json` (`status: NEEDS_RECONSTRUCTION`), cập nhật `layouts` trong `export.json` theo `<screen>__vN` |
| `build <kit> [--force]` | delivery:172-304 | `export.json`, layouts, manifest, `briefs/export_folders.json`, `export/psd_report.json`, `export/unity/*.json`, `export/components_report.json`, `style/sprite_quality.json` | `export/delivery/{UI,PSD,Unity,Fonts}/…`, `report.json`, `UI_export.zip`, `export/delivery_report.json`, copy ra `exported_demo_folder` |

### 1.6 Các script nhỏ

| Script | Lệnh/hàm | Vào → ra |
|---|---|---|
| `sprite_quality.py` | CLI `sprite_quality.py <kit> [--repair]` (sq:214-275); thư viện `audit` (28-48), `repair_alpha` (51-79), `unmix` (82-92), `isolate_opaque` (103-136), `optical_fill` (139-152), `repair_mixed`/`repair_body` (174-211), `effect_alpha`/`effect_layer` (278-314), `proof_board` (317-335), `check_kit` (338-350), `validate_delivery` (353-369) | `style/sprite_quality.json` → `style/quality_repair/{clean,layers}/`, import lại vào kit, `export/sprite_quality_numeric.json` |
| `background.py` | `plan --source --target --out`, `check --profile [--layout]` (bg:192-219); `cover_geometry` (43-54), `expansion_plan` (57-72), `load_profile` (75-98), `check_profile` (113-174), `current_report` (177-189) | profile JSON → `preview/backgrounds/<name>__<suffix>.png`, `export/backgrounds/<name>.json` |
| `photoshop.py` | `discover_photoshop` (ps:97-104), `inspect_photoshop` (107-120), `script_config_path` (123-141), `disable_script_warning` (144-177), `prepare_script_preferences` (194-205), `run_photoshop` (208-243); `__main__` in danh sách bản cài | registry/PowerShell → `{path,label,version,product_name}`; sửa `%APPDATA%/Adobe/<ver>/…/PSUserConfig.txt` |
| `psd_recipe.py` | thư viện: `check_recipe` (42-79), `render_recipe` (446-453), `auto_recipe` (486-567), `to_photoshop` (572-619), `load_recipe` (633-641) | `style/recipes/<element>.json` |
| `native_ui.py` | `native_ui.py <kit> --spec <json> [--force]` (nu:162-195), `render` (71-159) | spec → `style/native_ui/renders/*__{sprite,body,mask,shadow,glow}.png`, import vào kit, `style/sprite_quality.json` |
| `layout_guides.py` | `layout_guides.py <setup.json> <measurement.json> [--image --output]` (lg:77-106), `review` (14-74) | in `{ui_bounds, ads, errors}`; vẽ ô quảng cáo lên bản sao ảnh |
| `archives.py` | `safe_name` (17-22), `read_members` (31-66), `unpack` (69-96) | ZIP/RAR → file trong `inputs/` |
| `generation_preflight.py` | `generation_preflight.py <request.json> [--max-references 5]`, `validate` (12-43) | in `{status: READY|INVALID, arguments}` |
| `update.py` | `update.py [--zip]` (up:19-70) | tải `github.com/vuddl/Game-UI-Kit` → `$CODEX_HOME/skills/<skill>`, ghi `skills/.game-ui-kit.json` |

### 1.7 Test hiện có (125 test)

| File test | Số test | Đối tượng chính |
|---|---|---|
| test_archive_folders.py | 4 | `ask.store_upload`, `ask.load_form` |
| test_background_multisize.py | 13 | `background.check_profile/current_report/cover_geometry`, `uikit.cmd_export/cmd_unity/cmd_psd` |
| test_batch_wireframe.py | 4 | `ask.apply_answers` (full/wireframe), `state.cmd_summary/cmd_begin` |
| test_form_attachments.py | 5 | `ask.store_upload`, `clean_inputs`, form trong trình duyệt |
| test_mockup_demo_progress.py | 7 | `ask.apply_answers`, `state.cmd_summary` |
| test_mockup_execution.py | 9 | `generation_preflight.validate`, `ask.wait_answers` |
| test_photoshop_export.py | 18 | `photoshop.*`, form export, `uikit.cmd_psd` |
| test_project_workflow.py | 19 | `workflow.*`, `ask.apply_answers` (setup/prototype) |
| test_setup_prefill.py | 6 | `ask.prototype_prefill`, draft |
| test_sprite_quality.py | 15 | `sprite_quality.*`, `native_ui.render`, `uikit.extract_alpha` |
| test_standalone_export.py | 19 | `delivery.build/prepare_sources`, `state`, `uikit.cmd_unity` |
| test_typography.py | 6 | `uikit.text_layer` |

**Không có test** cho: `uikit` `slice` (ngoài `extract_alpha`), `nineslice`, `states`, `mockup`, `qa`, `flow`, `recipe`/`vectorize`, `compare`, `import`; `psd_recipe.py` (chỉ gián tiếp); `layout_guides.py`; `update.py`.

---

## 2. Quy tắc và cổng kiểm tra mã THỰC SỰ thực thi

Cột "Mức": **Chặn** = dừng lệnh/thoát ≠ 0; **Cảnh báo** = chỉ in hoặc ghi report; **Ngầm** = tự sửa dữ liệu, không báo.

### 2.1 Sprite, alpha, kích thước

| Quy tắc | Vị trí | Mức | Phạm vi thật |
|---|---|---|---|
| Canvas sprite cắt từ sheet được nâng lên bội số 4, sprite đặt giữa | uikit:221-228, 294, 327 | Ngầm | Chỉ `slice`. `import`, `native_ui`, `workflow.component`, `delivery` không căn. |
| QA cảnh báo canvas không chia hết cho 4 | uikit:3445-3446 | Cảnh báo | Chỉ phần tử có `sheet` (từ `slice`), tức là đúng nhóm đã được tự căn; sprite import/native/component không bị kiểm. |
| Trim sát alpha | uikit:266-268 (bbox vùng), sq:254-259 (repair) | Ngầm | `slice` cắt theo bbox vùng; `sprite_quality --repair` trim + căn 4. **Không có cổng QA nào kiểm tra lề trong suốt thừa.** |
| Alpha: >2% pixel alpha<16 → dùng alpha thật, xóa alpha<8 | uikit:88-90 | Ngầm | `slice` |
| Nền không trong suốt phải phẳng ≥90% viền | uikit:99-103 `BACKGROUND_NOT_FLAT` | Chặn | `slice` |
| Gỡ màu key khỏi viền mềm | uikit:105-113, 117-152 | Ngầm | `slice` |
| Lọc đốm < `--min-area` 64 px | uikit:263-265 | Ngầm | `slice` |
| Số tên = số vùng; tên hợp lệ, không trùng | uikit:199-204, 274-278 | Chặn | `slice` |
| Không ghi đè nếu thiếu `--force` | uikit:282-283, 401-402, 1125-1126, 2016-2017, 3120-3121, 3247-3248; delivery:184-185 | Chặn | |
| Icon trùng sau lật/xoay | uikit:305-322 (`--canonical-icons`, chặn), 3452-3457 (qa, cảnh báo) | Chặn có điều kiện / Cảnh báo | Chặn chỉ khi truyền cờ. |
| Reward frame cố định 160×160 (thu/phóng `ImageOps.contain`) | uikit:43, 295-297 | Ngầm | Tên `rewards/reward_normal|special` — quy ước riêng của một dự án; có thể phóng to ảnh. |
| Fill/track loading bar cùng canvas | uikit:298-302, 325; qa 3483-3485 | Ngầm / Cảnh báo | Tên `bars/loading_bar_*_[ab]`. |
| Pattern phải 256×256 | uikit:3447-3448 | Cảnh báo | `backgrounds/pattern_*` |
| Sprite nhỏ < 48 px | uikit:3458-3459 | Cảnh báo | |
| Pixel gần màu key > 1% | uikit:3462-3467 | Cảnh báo | Chỉ sprite có `key_color`. |
| Các state cùng kích thước | uikit:3476-3481 | Cảnh báo | |
| Lõi đặc phải alpha 255 (`ACCIDENTAL_TRANSLUCENCY`), background phải đục | sq:40-43 | Lỗi trong `qa` chỉ khi có `style/sprite_quality.json` (uikit:3424-3426); chặn delivery chỉ khi `quality_required` (delivery:176-177) | |
| Delivery yêu cầu phân loại vật liệu, review mắt có hash mới | sq:353-369 | Chặn có điều kiện | Chỉ khi brief có `quality_required`. |

### 2.2 9-slice

| Quy tắc | Vị trí | Mức |
|---|---|---|
| Tự tìm dải co giãn dài nhất (p99 chênh lệch ≤ `--tolerance` 8, ≥ max(4, 8% cạnh)) | uikit:702-726 | Ngầm |
| Không tìm được → `nine_slice.status = needs_review` | uikit:785-790 | Cảnh báo (qa uikit:3469-3470) |
| Viền chiếm > 60% cạnh → `large_borders` | uikit:797-800 | Cảnh báo (qa 3471-3473) |
| Góc co lại khi đích nhỏ hơn viền; trục không cắt scale theo trục kia | uikit:729-743 | Ngầm |
| `mode: nine` mà không có viền → vẽ `fit` | uikit:989-990 | Cảnh báo |
| `mode: auto` + có viền `suggested` → luôn 9-slice | uikit:991-992, 2438-2439, 3215 | Ngầm — không có trạng thái "đã duyệt"; viền đoán tự động được dùng thẳng cho mockup, PSD, Unity. |
| PSD: 9-slice được raster sẵn ở kích thước cuối rồi nhúng Smart Object | uikit:2584-2590 | Ngầm |

### 2.3 Layout và mockup

| Quy tắc | Vị trí | Mức |
|---|---|---|
| Schema layout: chỉ các khóa `LAYOUT_KEYS`/`ITEM_KEYS`, size 1..8192, items không rỗng, anchor/role/mode/wf/align hợp lệ, `fill` 0..1 cần w,h, `text_color` hợp lệ | uikit:848-856, 918-970 | Chặn (`BAD_LAYOUT`) |
| Canvas ≠ 1920×1080 → cảnh báo | uikit:1249-1250 | Cảnh báo (mặc định ngang, dù setup dọc mặc định 1080×1920 ở ask:587) |
| Không có font kit → font hệ thống | uikit:1251-1252 | Cảnh báo |
| Element thiếu → ô hồng "MISSING" | uikit:1312-1317 | `mockup` thoát 2 (uikit:1485), `export` chặn (2008-2009), delivery chặn (236) |
| Sprite phóng > 1.5× | uikit:982-983, 996-997 | Cảnh báo |
| Ngoài màn, sát mép < 2% cạnh ngắn, vùng chạm < 7% cạnh ngắn, mép gần thẳng hàng 1-3 px | uikit:1084-1107 | Cảnh báo |
| Chữ không vừa → thu cỡ tới 8 px rồi cảnh báo; thiếu glyph cảnh báo | uikit:1024-1036 | Cảnh báo |
| `DETAIL_GAP` < 60% chi tiết của reference | uikit:1352-1355, 1397 | Cảnh báo |
| `PLAIN_SCREEN`: < 3 element riêng, nhiều text hơn art | uikit:1396, 1406-1441 | Cảnh báo |
| Nhiều biến thể phải `choose` trước khi export | uikit:896-901 (`NOT_CHOSEN`) | Chặn khi `strict` |
| Export chỉ màn đã `confirm` và layout không đổi hash | uikit:3064-3086 (`NOT_CONFIRMED`) | Chặn, trừ `--unconfirmed` hoặc `--layout` (bỏ qua hoàn toàn xác nhận, uikit:3068-3073) |
| `layout_guides`: size = setup, toạ độ/kích thước `ui_boxes` theo lưới 4, nằm trong vùng UI sau lề và quảng cáo, `equal_spacing` thẳng hàng cách đều | lg:21-22, 55-73 | Thoát 1 khi có lỗi; **không script nào gọi tự động**. |

### 2.4 Background

| Quy tắc | Vị trí | Mức |
|---|---|---|
| Cover đồng dạng, căn theo `alignment` | bg:43-54, 107-110 | Ngầm |
| Profile phải có `protected` (kể cả `[]`), rect trong ảnh, `max_crop` ∈ [0,1) | bg:86-97 | Chặn |
| QA cũ (hash ảnh/profile/layout đổi) → chặn export | bg:177-189; uikit:1230-1239 (`BACKGROUND_NEEDS_REVIEW`) | Chặn, chỉ khi layout có `background_profile` |
| Kích thước layout phải nằm trong `targets` của profile | uikit:3235-3236 | Chặn |
| Background bị phóng > 1.001× | uikit:1277-1278 | Cảnh báo |
| Canvas mở rộng căn bội số 4 | bg:65-66 | Ngầm |

### 2.5 PSD, Photoshop, Unity, delivery

| Quy tắc | Vị trí | Mức |
|---|---|---|
| Phải có `briefs/export.json.photoshop.path`, exe hợp lệ | uikit:3092-3101 | Chặn (thoát 3) |
| Background ảnh → bắt buộc `--background redraw|image` | uikit:3107-3110 | Chặn (thoát 3) |
| Có art (tên/role) → bắt buộc `--art` | uikit:3111-3115, 2126-2133 | Chặn (thoát 3) |
| Chạy đúng Photoshop đã chọn (`app.path` khớp), hết hạn thì dừng | ps:221-226 | Chặn |
| Cảnh báo script Photoshop phải tắt, Photoshop đang chạy từ trước phải mở lại | ps:194-205 | Chặn (`PHOTOSHOP_RESTART_REQUIRED`) |
| `difference_from_mockup` (Lab ΔE trung bình) | uikit:3181-3184 | **Chỉ ghi số**, không ngưỡng, không chặn |
| Font chưa cài → `fonts_not_installed` | uikit:3180 | Chỉ ghi |
| Guides theo lề setup | uikit:3156-3158, 2969-2973 | Chỉ khi `setup.size == layout.size` |
| Tên layer theo `function_description` | uikit:2496-2497 | Ghi chú |
| delivery `verify_psd`: đúng Photoshop, PSD tồn tại và hash khớp, layout không đổi; component master cần `verified` | delivery:157-169 | Chặn — nhưng **không kiểm fidelity/editability** |
| Unity JSON phải có hash layout hiện tại | delivery:248-251 | Chặn |
| `components_psd`: `resources` trong proof phải khớp hash tài nguyên hiện tại | delivery:271-273 | Chặn |
| Tên thư mục màn duy nhất, khác `Base`; tên file hợp lệ Windows | delivery:35-40, 179-181 | Chặn |
| Nguồn supplied ≤ 8192 px | delivery:84-85 | Chặn |
| Tài nguyên trùng pixel RGBA gộp làm một; dùng > 1 màn → `Base` | delivery:133-143, 195-196 | Ngầm |
| Form export: ít nhất một định dạng, không chỉ `zip`; chọn Photoshop + background khi có PSD | ask:717-754; delivery:43-50 | Chặn |

### 2.6 Form, quy trình, an toàn file

| Quy tắc | Vị trí | Mức |
|---|---|---|
| `--out` phải dưới `briefs/` | ask:1148-1149 | Chặn |
| Upload: đuôi cho phép, ≤ 300 MB, ZIP ≤ 3000 mục/1 GB, chặn path traversal/symlink, RAR có mật khẩu bị từ chối | ask:50-54, 760-793; archives:17-22, 38-51, 92-93 | Chặn |
| POST chỉ từ đúng origin `127.0.0.1:<port>` | ask:867-870 | Chặn |
| Không mở form mới khi còn câu hỏi chờ hoặc form khác chưa gửi | ask:1023-1044 | Chặn (thoát 4) |
| `state.py done` không chạy khi còn câu hỏi/form | state:144-150 | Chặn |
| Câu trả lời câu hỏi phải là một option và có `evidence` | workflow:415-416 | Chặn |
| Setup: kích thước ≥ 64; lề 36 hoặc 40; prototype cần đủ 4 trường; hai folder không trùng/lồng | ask:580-582, 591-594, 612-621 | Chặn |
| Mockup: 1..5 option; phải có wireframe nếu không phải prototype | ask:632-639 | Chặn |
| Ảnh chốt phải PNG, có evidence; copy nguyên byte, kiểm hash | workflow:186-198, 161-178 | Chặn |
| Component master chỉ lấy từ ảnh đã chốt, không ghi đè nếu thiếu `replace` | workflow:347-353 | Chặn |
| Compose: không kéo giãn background, chỉ scale đồng dạng khi `allow_scale`, master đổi hash thì dừng | workflow:379-396 | Chặn |
| Figma `mark-synced`: đúng file, hash ảnh hiện tại, node id dạng `\d+:\d+` | workflow:295-307 | Chặn |
| Preflight image_gen: chỉ 3 khóa, prompt không rỗng, ≤ 5 reference, ảnh mở được | gp:12-43 | Chặn |

---

## 3. Chỗ mã làm NGƯỢC quy tắc người dùng đã yêu cầu

Đối chiếu với các yêu cầu đã ghi trong `notes/audits/ra-soat-loi-2026-11-27-den-2026-12-04.md` (mã S/D/P/W/X). Bốn mục đầu là các mục đã biết, có xác nhận lại; các mục sau là phát hiện thêm.

| # | Quy tắc người dùng | Mã làm ngược (file:dòng) | Chi tiết |
|---|---|---|---|
| 1 | S11: bỏ sprite disabled | uikit:828, 3590 (help "Derive disabled…"); SKILL.md:379 vẫn gọi `states` | `cmd_states` luôn sinh `_disabled` (xám 80%) cho mọi element khớp `--match`. |
| 1b | (cùng S11) không tự sinh state không yêu cầu | uikit:829-830 | Element không phải button còn bị sinh thêm `_pressed` (tối 20%). Bộ lọc uikit:817-818 nhận mọi element không có hậu tố state, gồm cả icon/panel. |
| 2 | P09: PSD chưa đạt không được đóng gói | delivery:157-169, 241-247; uikit:3181-3184 | `verify_psd` chỉ kiểm Photoshop/hash/layout. `difference_from_mockup` được tính nhưng không ai đọc; `fidelity_verified` không có trong mã. |
| 3 | P10: sprite QA bắt buộc | delivery:176-177; uikit:3424 | Chỉ chạy khi brief có `quality_required` — không script nào ghi cờ này (ask:716-754 không ghi). `qa` chỉ kiểm alpha khi đã có `style/sprite_quality.json`. |
| 4 | W16 / D06: vai trò reference theo từng nguồn | ask:676; ask:336 | Prototype: gắn `reference_role: "function"` cho cả màn, kể cả file visual người dùng muốn làm giống. Mọi capture prototype cũng ghi note cứng "tham chiếu chức năng". |
| 5 | S02: rộng/cao chia hết cho 4 cho mọi sprite bàn giao | uikit:412-415 (import), workflow:361-365 (component), nu:177-180 (native), delivery:221-223 (copy vào delivery), uikit:3445 (qa chỉ khi `sheet`) | Chỉ `slice` và `sprite_quality --repair` căn 4. Delivery copy nguyên kích thước, không kiểm. |
| 6 | S02/S04: trim sát alpha, sạch pixel rác | toàn bộ `qa` (uikit:3420-3518), delivery:221-223 | Không có kiểm tra lề trong suốt thừa hay đốm alpha rời ở bất kỳ cổng nào; `--min-area` chỉ áp lúc `slice`. |
| 7 | S12/S04: component không còn nền chữ nhật | workflow:340-370 (`alpha_note: "Pixels retained; no inferred transparency."` dòng 368) | Master component cắt thẳng từ ảnh demo đã chốt, giữ nguyên nền, không trim, không alpha. Master này lại là nguồn cho `compose`. |
| 8 | D13: popup dim trực tiếp trên nền đã chốt, mặc định đen 80%, không blur cộng dồn | uikit:3549-3551 (mặc định `--blur 14`, `--dim 0.45`), uikit:1117 | Mặc định ngược quy tắc (SKILL.md:266 phải truyền `--dim 0.8 --blur 0` để chữa). Nền được dựng lại từ layout bằng `render_mockup`, không phải ảnh đã chốt. |
| 9 | D14: scale mặc định 1, nếu scale thì đồng tỷ lệ | uikit:993-994 (`mode: stretch` kéo méo), 1061 (`fill` không có 9-slice → stretch), 982-983/996-997 (phóng > 1.5× chỉ cảnh báo), 2600-2601; 297 (`ImageOps.contain` có thể phóng reward) | Kéo giãn không đồng dạng được phép; upscale chỉ cảnh báo. |
| 10 | D14: 9-slice chỉ ở trục cho phép, phải thử ở kích thước dùng thật | uikit:991-992, 2438, 3215 | Viền đoán tự động (`suggested`) được áp ngay cho mockup/PSD/Unity; không có trạng thái duyệt. |
| 11 | P01/P02: hiển thị phải do shape/effect chỉnh được, không do ảnh đóng sẵn | uikit:2565 (mặc định UI không có recipe → `vectorize_element`), 2249-2291 | Sprite UI không có recipe bị lượng tử 6-24 màu và dò biên thành hàng trăm path phẳng (≤ 6000 điểm). Không có effect, không sửa màu/kích thước được như hứa; khi điểm khác biệt > 6 thì rơi về ảnh Smart Object. |
| 12 | P01: native/editable | nu:193 + uikit:2489-2499, 2557 | `native_ui` đặt `imported_from = name + ".png"`; `psd_ops` coi đó là sprite của kit người dùng → giữ nguyên ảnh (`from_kit`), không dựng lại bằng shape. Đồng thời bị loại khỏi `compare` (uikit:495) và QA comparable (3488). |
| 13 | S05/P03: chữ là live text + font, không thành pixel | uikit:2037-2044 | `export` (PSD phẳng tự viết) ghi chữ thành pixel; vẫn là lệnh có sẵn (`export --png-only` còn được SKILL.md:443 nhắc). |
| 14 | P03: text chỉnh được phải hiển thị, font đúng | uikit:3180; uikit:2521-2539 | Font chưa cài chỉ được ghi `fonts_not_installed`, không chặn; `psd_font` rơi về `ArialMT` khi không đọc được tên. |
| 15 | D05: không thêm decor để đạt điểm | uikit:1352-1355 ("add the parts and decoration the reference shows"), 1433-1438 (PLAIN_SCREEN, "replace labels with icons or art") | Cảnh báo đẩy agent thêm chi tiết/đổi chữ thành icon theo điểm cạnh FIND_EDGES. |
| 16 | X13/D15: lề và guides theo setup | uikit:3156-3158; lg không được gọi | Guides chỉ thêm khi `setup.size == layout.size`; `layout_guides.review` không nằm trong pipeline nào và dùng schema layout khác (xem mục 6). |
| 17 | S10: chọn một master dùng chung, không khử trùng bằng hash thay cho việc chọn | delivery:133-143 | Gộp tài nguyên chỉ theo hash pixel; hai bản crop gần giống của cùng Close vẫn thành hai resource. |
| 18 | Mặc định canvas theo setup (setup mặc định dọc 1080×1920) | uikit:2125, 1249-1250; resize-layout mặc định `1920x1080` uikit:3663 | Mặc định cứng ngang 1920×1080, sinh cảnh báo sai cho mọi dự án dọc. |
| 19 | G07: quy ước riêng dự án không thành mặc định toàn skill | uikit:43, 295-297 (reward 160×160), nu:81-87, 132-139 (bảng màu kem, `chef_hat`, `cart`) | Hằng số và hình dạng của một game cụ thể nằm trong mã chung. |
| 20 | P09/W: báo cáo trung thực khi chưa chạy Photoshop | uikit:3169-3171 | `--no-run` → status 0 và `psd: null`; không chạy được Photoshop (`result is None`) → 2. Agent có thể nhầm "script only" là xong. |

---

## 4. Phụ thuộc Codex và môi trường

### 4.1 Phụ thuộc Codex / agent host

| Phụ thuộc | Vị trí | Ảnh hưởng |
|---|---|---|
| `CODEX_HOME` (mặc định `~/.codex`) | ask:49 (sqlite lịch sử form), workflow:79-80 (`projects.json` registry), up:23-24 (`skills/`) | Dữ liệu xuyên dự án nằm trong thư mục của Codex. |
| Cài skill vào `$CODEX_HOME/skills/<name>`, xóa `gui-*`, ghi `.game-ui-kit.json` | up:44-69 | Gắn với cơ chế skill của Codex; xóa thư mục skill cũ. |
| Nguồn cập nhật GitHub `vuddl/Game-UI-Kit` | up:16 | Kho cụ thể. |
| Tên lệnh `$setup/$wireframe/$mockup/$export/$info` trong thông báo | uikit:2080-2091; state:12, 107, 342; ask:371 | Văn bản gắn với lệnh slash của Codex. |
| Chuỗi "Codex" trong dữ liệu | state:291 `"(Codex đoán)"`; forms/mockup.json:15 | Nhỏ. |
| Công cụ `image_gen` built-in: chỉ 3 tham số `prompt`, `referenced_image_paths`, `transparent_background`, tối đa 5 ảnh | gp:15-30 | Giả định đúng chữ ký tool của Codex. |
| Mô hình "turn có thể kết thúc": server form tách tiến trình, thông báo "do not end the turn" | ask:7-8, 1019-1075, 1105-1108 | Thiết kế quanh vòng lặp agent. |
| Figma qua connector (script chỉ là hàng đợi) | workflow:1-4, 288-292 | Cần MCP/connector của host. |
| Question tool của host | workflow:406-436 (mô phỏng trạng thái chờ) | Logic chờ ở script, hiển thị ở host. |

### 4.2 Phụ thuộc môi trường

| Phụ thuộc | Vị trí | Ghi chú |
|---|---|---|
| Windows-only: Photoshop (PowerShell, registry, `Get-CimInstance`, `%APPDATA%`) | ps:15-83, 86-94, 98-99, 108-109, 125-127, 182-190 | Trên OS khác `discover` trả `[]`, `inspect` báo lỗi. |
| Sửa preference Photoshop `WarnRunningScripts 0` (có backup) | ps:144-177; gọi từ form ask:879-882 và `run_photoshop` ps:213 | Thay đổi cấu hình hệ thống của ứng dụng người dùng. |
| Photoshop chạy với `-r <jsx>`, ExtendScript | ps:230; uikit:2621-2997 | |
| Edge/Chrome/Chromium headless (`UIKIT_BROWSER`, Program Files, LOCALAPPDATA, macOS paths, `which`) | uikit:1676-1717 | Thiếu thì wireframe vẽ thô (uikit:1752-1754), không chặn. Test trình duyệt phụ thuộc. |
| Mở trình duyệt mặc định cho form | ask:980-984 | |
| Cờ tiến trình Windows `DETACHED_PROCESS`, `CREATE_BREAKAWAY_FROM_JOB` | ask:1060-1065 | Nhánh POSIX dùng `start_new_session`. |
| RAR: `rarfile` + `bsdtar`/`tar`, `C:/Program Files/WinRAR/UnRAR.exe`, `C:/Program Files/7-Zip/7z.exe` | archives:74-86 | Đường dẫn cứng Windows. |
| Tên file hợp lệ Windows (CON, PRN…) | delivery:35-40 | |
| `os.replace` thư mục trên Windows | delivery:293 | Đang làm hỏng 1 test (PermissionError). |
| Font hệ thống `arial.ttf`, `segoeui.ttf`, `DejaVuSans.ttf` | uikit:905-911 | Kết quả render khác máy. |
| Mạng: tải font từ `raw.githubusercontent.com/google/fonts` | uikit:627-639, 678-683 | |
| Đọc project Unity `ProjectSettings/ProjectSettings.asset` | ask:290-298 | |
| Python ≥ 3.11 (`hashlib.file_digest`, `Path.is_relative_to`), Pillow, numpy; tùy chọn `rarfile` | workflow:49; uikit:27-31 | |
| sqlite3 | ask:418-438 | |

---

## 5. Giữ / viết lại / bỏ

### 5.1 Giữ lại gần như nguyên (mã tốt, có test hoặc thuần tính toán)

| Phần | Vị trí | Lý do |
|---|---|---|
| `background.py` toàn bộ | bg:1-224 | Thuần hình học, kiểm đầu vào chặt, 13 test. |
| `archives.py` | archives:1-96 | An toàn path/symlink/kích thước, có test qua `store_upload`. Chỉ cần gom đường dẫn WinRAR/7-Zip vào cấu hình. |
| `photoshop.py` | ps:1-243 | Chọn đúng bản cài, guard `app.path`, timeout, 18 test. Giữ làm adapter riêng. |
| `sprite_quality.py` phần thư viện (`audit`, `repair_alpha`, `erode`, `unmix`, `isolate_opaque`, `envelope_mask`, `repair_body`, `effect_alpha`, `effect_layer`, `proof_board`, `check_kit`) | sq:12-211, 278-350 | Đúng toán học straight alpha, 15 test. Viết lại CLI (sq:214-275) vì gọn kiểu một dòng nhiều lệnh, khó đọc. |
| `psd_recipe.py` | toàn bộ | Schema recipe rõ, renderer xấp xỉ effect Photoshop, `to_photoshop` sạch. Cần thêm test trực tiếp. |
| `generation_preflight.py` | toàn bộ | Nhỏ, có test. Đưa giới hạn tham chiếu thành cấu hình. |
| Lõi `slice` của uikit: `extract_alpha`, `clean_edges`, `label_regions`, `reading_order`, `read_names`, `icon_signature`, `aligned_dimension` | uikit:83-243 | Thuật toán tốt (unmix viền theo hàng xóm thuần), có test cho `extract_alpha`. |
| 9-slice: `stretch_band`, `nine_scale`, `render_nine_slice`, `nine_mapper` | uikit:702-764, 2412-2428 | Đúng và nhất quán giữa mockup/PSD. |
| Chữ: `text_ink_bounds`, `text_layer`, `missing_glyphs`, `psd_font` | uikit:658-661, 1002-1051, 2521-2539 | 6 test typography. |
| `item_box`, `ANCHORS`, `read_layout` (logic kiểm tra) | uikit:854-855, 918-970, 1066-1081 | Giữ quy tắc, chuyển sang schema có version. |
| Wireframe HTML + `screenshot_html`; flow `flow_graph` + `DEMO_HTML` | uikit:1502-1717, 1774-1933 | Kết quả dùng được, độc lập art. |
| `unity_node`, `anchor_of`, phần background Unity | uikit:3191-3278 | Định dạng mapping rõ, có test. |
| JSX Photoshop (`PSD_JSX`) | uikit:2621-2997 | Giá trị lớn (shape, effect, text, smart object, guides) nhưng cần tách thành file `.jsx` riêng. |
| `workflow.write`, `digest`, `exact_copy`, `approve`, `sync_plan`, `mark_synced`, `question/answer/cancel`, `checkpoint` | workflow:22-307, 406-449 | Ghi nguyên tử, hash chặt, 19 test. |
| Cơ chế server form của `ask.py` (server, origin check, draft, detach/wait, `store_upload`) | ask:760-1116 | Đã chạy ổn qua nhiều lần sửa, có test. |
| `state.py` begin/step/done/reset | state:84-202 | Khái niệm đúng; chỉ sửa phần summary. |

### 5.2 Nên viết lại

| Phần | Vị trí | Lý do |
|---|---|---|
| `uikit.py` dạng một file 3700 dòng | toàn bộ | Tách module: manifest, slice, layout/render, wireframe, psd, unity, qa. Hiện hàm dùng chung bị import chéo bởi delivery/background/native_ui/sprite_quality. |
| `cmd_states` | uikit:813-845 | Bỏ disabled; chỉ tạo state có artwork được yêu cầu. |
| `cmd_qa` | uikit:3420-3518 | Đưa trim, chia hết 4, alpha lõi, đốm rời, viền key thành lỗi chặn cho mọi nguồn sprite (không chỉ `sheet`). |
| `cmd_import`, `workflow.component`, `native_ui` main | uikit:369-425; workflow:340-370; nu:162-195 | Cùng một bước chuẩn hóa sprite (trim + căn 4 + alpha). |
| `delivery.build` + `verify_psd` | delivery:157-304 | Cổng chất lượng bắt buộc theo định dạng (fidelity, editability, sprite QA) không phụ thuộc cờ tự khai. |
| `cmd_psd` | uikit:3089-3188 | Đọc lựa chọn background/art từ brief, khóa key theo layout, có ngưỡng fidelity, bỏ fallback vectorize mặc định. |
| `export_targets` và quy ước tên file export | uikit:3064-3086 | Thống nhất key = layout stem cho psd/unity/delivery. |
| `ask.apply_answers` | ask:573-755 | Một hàm 180 dòng với nhiều `if form_id == "wireframe"` lặp (ask:624, 629, 693); tách normalizer theo form có schema; ghi vai trò reference theo từng nguồn; chuẩn hóa cả `background`, `background_targets`, `kit`, `start` của form mockup (hiện agent phải đọc `answers` thô). Bỏ biến toàn cục `PREVIEW` (ask:172). |
| `state.cmd_summary`, `uikit.cmd_info` | state:241-324; uikit:2048-2114 | Hai bản tóm tắt trùng nhau, đọc khóa form thô, câu "next step" gắn tên lệnh Codex. |
| `cmd_backdrop` | uikit:1110-1137 | Lấy ảnh nền đã chốt, mặc định dim đen 80%, blur 0. |
| `layout_guides.review` | lg:14-74 | Giữ thuật toán, nhưng dùng chung schema với layout và được gọi trong pipeline. |
| `update.py` | toàn bộ | Phụ thuộc vị trí cài của Codex và repo cụ thể. |

### 5.3 Nên bỏ (hoặc chuyển thành tùy chọn tắt mặc định)

| Phần | Vị trí | Lý do |
|---|---|---|
| `export` PSD phẳng tự viết (`write_psd`, `psd_record`, `psd_block`) | uikit:1936-2045 | Chữ thành pixel, trái S05/P03; đã có `psd` qua Photoshop. Giữ riêng phần render PNG nếu cần. |
| `vectorize` / `trace_sprite` làm fallback mặc định cho PSD | uikit:2157-2307, 2565 | Tạo path phẳng lượng tử, không chỉnh được như hứa. Nếu giữ thì chỉ opt-in. |
| `richness_warnings`, `DETAIL_GAP` | uikit:1395-1441, 1352-1355 | Khuyến khích thêm decor theo điểm cạnh, trái D05. |
| Hằng số dự án riêng: `REWARD_FRAME_SIZE`, `LOADING_BAR_RE`, `FAMILY_FUNCTION` cứng, bảng màu/`chef_hat`/`cart` của native_ui | uikit:42-43, 295-302, 2117-2123; nu:33-56, 81-87, 132-139 | Thuộc về cấu hình kit, không phải mã chung. |
| `native_ui.py` dạng hiện tại | nu:1-199 | Gắn với một game (nền kem, nón đầu bếp); ghi đè `imported_from`. Nếu cần renderer tham số thì viết lại generic. |
| `compare` (so màu với reference) | uikit:428-569 | Chỉ cảnh báo, kết quả hay bị hiểu sai là "đạt style"; có thể giữ làm công cụ phụ. |
| `personal_suggestions` + sqlite lịch sử | ask:418-513 | Tính năng phụ, dữ liệu nằm trong thư mục Codex. Cân nhắc bỏ. |
| `shapes`, `device`, `spec`, `resize-layout` | uikit:1140-1213, 3283-3395 | Ít dùng, không test. Giữ nếu thiết kế mới cần, nếu không thì bỏ. |

---

## 6. Dữ liệu trung gian và schema thực tế

Ký hiệu: **W** = script ghi, **R** = script đọc. ⚠ = hai bên hiểu khác hoặc phải đoán.

### 6.1 `manifest.json` (gốc kit)

```
{"elements": {"<family/name>": {
   "file": "elements/<name>.png", "width": int, "height": int,
   "sheet"?: str, "sheet_box"?: [x0,y0,x1,y1],            # slice
   "imported_from"?: str, "has_transparency"?: bool,     # import, native_ui
   "derived_from"?: "<element>" | "screen:<screen>",     # states, backdrop
   "drawn_by"?: "shapes",
   "key_color": "#RRGGBB"|null, "touches_sheet_edge": bool,
   "nine_slice": null | {"status":"suggested","left","right","top","bottom","large_borders":[..]} | {"status":"needs_review"},
   "quality_source"?: "native_ui", "native_ui_spec"?: str }}}
```
W: uikit slice 328-335, import 416-420, backdrop 1129-1133, shapes 1205-1209, nineslice 787/796, states 840-841, native_ui 188-194 (qua import + sửa). R: hầu hết uikit, delivery 113-154, sprite_quality 223/341, background (qua uikit).

| Trường | Vấn đề |
|---|---|
| `imported_from` ⚠ | uikit import ghi tên file gốc người dùng (uikit:418); native_ui ghi `<name>.png` để giữ tên public (nu:193). Người đọc hiểu là "sprite từ kit người dùng": loại khỏi compare (uikit:495, 3488), giữ nguyên ảnh trong PSD (uikit:2140-2144, 2489-2499, 2557), đặt tên file delivery (delivery:137). → Một trường mang ba nghĩa. |
| `derived_from` ⚠ | Lúc là tên element, lúc là `screen:<x>` (uikit:841, 1131). Người đọc chỉ kiểm truthy. |
| `nine_slice.status` ⚠ | Chỉ có `suggested`/`needs_review`; không có "đã duyệt". Mọi người đọc (uikit:988, 1059, 2438, 3215, 3390; delivery:140) dùng `suggested` như giá trị cuối. |
| `has_transparency` | Chỉ import/backdrop/shapes ghi; slice không ghi. QA so `is False` (uikit:3474) nên thiếu trường = coi như ổn. |
| Kích thước | `width/height` của slice = canvas đã căn 4; của import = ảnh gốc. QA dựa `sheet` để biết có cần căn. |

### 6.2 Layout `mockups/<screen>[__vN].json`, `chosen.json`, `confirmed.json`

```
layout: {"size":[w,h], "title"?, "background"?: "#hex"|element|path, "background_profile"?: path,
         "reference"?: path, "font"?: path,
         "items":[{"element"|"text"|"wf", "x","y", "w"?,"h"?, "anchor"?, "mode"?: auto|nine|fit|stretch,
                   "border_scale"?, "opacity"?, "text_color"?, "text_size"?, "text_stroke"?, "fill"?, "group"?,
                   "goto"?, "label"?, "name"?, "role"?: ui|art, "wf"?, "icon"?, "sub"?, "badge"?, "selected"?, "align"?}]}
chosen.json: {"<screen>": "<stem>"}
confirmed.json: {"wireframe": {"<screen>": {"layout","hash"}}, "screens": {"<screen>": {"layout","hash"}}}
```
W: agent (tay), uikit resize-layout 3302, choose 1496, confirm 3043/3055-3058. R: uikit khắp nơi, ask kit_layouts 106-110, workflow.project_screens 123-126, delivery 74/114, background 123.

| Vấn đề | Vị trí |
|---|---|
| ⚠ "Layout" của `layout_guides` là schema khác: `size`, `safe_area`, `ads{placement,banner_edge,banner_size,mrec_size}`, `ui_boxes{name:[x,y,w,h]}`, `equal_spacing` (lg:19-73). `read_layout` từ chối các khóa này (uikit:928-930). Không thể dùng một file cho cả hai. |
| ⚠ Toạ độ: uikit dùng `x,y` + anchor + `w,h` float; layout_guides dùng `[x,y,w,h]` int theo lưới 4. |
| ⚠ `confirm wireframe <variant>`: tham số `variant` được truyền làm `screen` (uikit:3041). |
| Danh sách stem bị loại: uikit loại `chosen`, `confirmed` (871); workflow/state loại thêm `full`, `demos`, `_new` cho thư mục briefs (workflow:119, state:238); ask `screen_label` không loại (ask:130-138). |

### 6.3 `briefs/setup.json` (ask, form setup)

```
{"form":"setup","submitted":iso,"answers":{…raw…},
 "size":[w,h],"orientation":"portrait|landscape",
 "ads":{"mrec":bool,"banner":bool},
 "layout_guides":{"grid":4,"margins":{"left","top","right","bottom"}},
 "game_type":label,"game_type_description"?,"gameplay"?,
 "project_workflow":{"input_mode":"idea|prototype","project_path"?,"figma_url"?,"approved_demo_folder"?,"exported_demo_folder"?,"layout_workflow"}}
```
W: ask:576-623. R: state:100-101, 243-254; workflow.configuration 75-76; ask setup_size 205, project_ad_choices 210, personal_suggestions 471-484, prototype_prefill 288; uikit info 2075/2108, psd 3123-3158; layout_guides 17-28.

| Vấn đề | Vị trí |
|---|---|
| ⚠ `layout_guides` cần `banner_size`/`mrec_size` mà không brief nào ghi → agent phải tự đặt. |
| ⚠ `uikit psd` chỉ áp guides khi size layout = size setup (3157); layout mặc định 1920×1080 (uikit:2125) trong khi setup mặc định 1080×1920 (ask:587). |
| `game_type` lưu `label` hiển thị, so khớp bằng slug (ask:313, 484). |

### 6.4 Brief wireframe/mockup/full/revise (`briefs/wireframe/*.json`, `briefs/mockup/*.json`, `briefs/{wireframe,mockup}/full.json`)

```
wireframe: {form, submitted, answers, screen, screen_label, ads?{placement,banner_edge}, options:int, prototype:bool}
mockup:    {…, options:1..5, screens:[{screen,label,note,file|url,ads?}] | prototype:[{screen,label,note,files,ads?,
            reference_role:"function", function_references:[…]}], ui_style_description?}
full:      {…, screens:[{screen,label,note,files,ads?}], options?, prototype?}
revise:    {…, kind, versions:[{layout,label,change,files}]}
```
W: ask:624-715; workflow.approve ghi thêm `approved_concept`, `approved_sha256` vào `briefs/mockup/<screen>.json` (workflow:216-219). R: ask screen_label/wireframe_prefill/brief_descriptions (128-139, 216-229, 441-463), workflow.project_screens 114-121, state.cmd_summary 262-310.

| Vấn đề | Vị trí |
|---|---|
| ⚠ `reference_role: "function"` gắn cho cả màn (ask:676). |
| ⚠ Các câu `background`, `background_targets`, `kit`, `start`, `colors`, `theme`, `ui_style`, `style_note` của form mockup không được chuẩn hóa; `state.cmd_summary` (state:280-297) và agent phải đọc `answers.<id>.value` thô. |
| ⚠ Hai người ghi cùng một file: nếu ask được gọi với `--out briefs/mockup/<screen>.json` thì `workflow.write(out, record)` (ask:920) ghi đè toàn bộ, làm mất `approved_concept` do `approve` thêm vào. Chưa thấy SKILL dùng đường dẫn này nhưng không có gì ngăn. |
| ⚠ Trường ảnh: `file`/`path`/`url`/`files[]`/`image` đều xuất hiện (ask:331, 553-556, 674; workflow:331). |

### 6.5 `briefs/export.json`, `briefs/export_sources.json`, `briefs/export_folders.json`

```
export.json: {form:"export", submitted, answers, formats:[ui_kit|components_psd|screen_psd|unity|zip],
              source:"existing|provided", layouts:[stem], sources?:[{file,name,screen,label,note,(prepare:) layout,size,sha256,orientation}],
              photoshop?:{path,label,version,product_name}, background?:"image|redraw", draft?:true, quality_required?:bool}
```
W: ask:716-754; delivery.add_source 56-66 (`draft`), prepare 101-102 (`layouts`, `sources`). R: uikit psd 3093-3101, delivery 43-50/157-177, state 311-320, uikit info 2080.

| Trường | Vấn đề |
|---|---|
| `background` ⚠ | ask ghi (754), nhưng `uikit psd` bỏ qua và đòi cờ CLI `--background` (3108). Agent phải chép tay. |
| art choice ⚠ | Không có trong form; `uikit psd` đòi `--art` (3113); export.md:81 bảo luôn `--art image` → agent đoán. |
| `quality_required` ⚠ | Không script nào ghi; delivery đọc (176). Chỉ có trong tài liệu (sprite-quality.md:59). |
| `draft` | add_source đặt `true`; submit của ask ghi đè toàn bộ record nên mất `draft` — ngầm đúng nhưng dựa vào thứ tự. |
| `export_folders.json` ⚠ | Chỉ agent ghi tay; delivery đọc `screens`, `assets`, `families`, `base`, `screen_groups` (delivery:178-205). Không có schema/kiểm tra. |

### 6.6 Report export

| File | Ghi | Đọc | Vấn đề |
|---|---|---|---|
| `export/psd_report.json` `{key: {psd, photoshop, layout_sha256, script, rebuilt_from_recipes, redrawn_as_shapes, kept_as_images, kit_sprites_as_images, art_kept_as_images, live_text, font, font_source, warnings, status, psd_sha256?, layers?, fonts_not_installed?, difference_from_mockup?}}` | uikit:3162-3187 | delivery:243-244 | ⚠ key = tên màn (không `--layout`) hoặc layout stem (có `--layout`) (uikit:3068-3076); delivery tìm theo layout stem → lệch khi màn có `__vN`. ⚠ Ghi đè toàn file mỗi lần chạy (3187): chạy `--layout a` rồi `--layout b` làm mất proof của `a`. ⚠ `difference_from_mockup` không ai đọc. ⚠ `fidelity_verified` do agent tự thêm (theo audit AS94), không có trong mã. |
| `export/unity/<key>.json` `{version, screen, layout, source_layout_sha256, referenceResolution, canvasScaler, font, spritesRoot, background, nodes, backgroundRendering?}` | uikit:3257-3278 | delivery:249-266 | ⚠ Cùng vấn đề key; SKILL.md:444 ghi `<layout>.json`. |
| `export/components_report.json` `{verified, photoshop, psd_sha256, resources}` | **không script nào** (agent tay) | delivery:269-273 | ⚠ `verified: true` là lời tự khai. |
| `export/sprite_quality_report.json` `{elements:{name:{pixel_sha256, mode, body_mask_sha256, visual_reviewed}}}` | **agent tay** | sq:361-369 | ⚠ Phải chép đúng hash từ `check_kit`. |
| `export/sprite_quality_numeric.json` | uikit:3427-3428; sq:272-273 | không ai | Hai nơi ghi cùng file. |
| `export/backgrounds/<name>.json` | bg:150-173 | bg:177-189; uikit:1234, 3275 | Tên theo stem profile, có thể trùng nếu hai profile cùng tên ở thư mục khác. |
| `export/export_report.json` | uikit:2043 | không ai | |
| `export/delivery_report.json`, `export/delivery/report.json` | delivery:190, 281, 294-300 | state:312-320 | |
| `qa_report.json`, `compare_report.json`, `mockup_report.json`, `flow_report.json`, `recipes_report.json` (gốc kit) | uikit:3516, 526, 1467/1477, 1931, 2384 | uikit info 2066 (qa, compare) | Rải ở gốc kit, không version. |

### 6.7 Trạng thái phiên `.gui/`

| File | Schema | Ghi | Đọc |
|---|---|---|---|
| `.gui/state.json` | `{current, runs:{<cmd>:{status: active|paused|done, step, started, baseline:{rel:[size,mtime]}, created:[rel], periods, finished?}}}` | state:54-58 | state, ask build_context 256, workflow.checkpoint 440 |
| `.gui/ask.json` | `{url, out, form, kind, screens, pid, started, finished?, submitted?, cancelled?, removed_unused_files?}` | ask:975-976, 998-1000 | ask 1021-1116, state:147, workflow.checkpoint 445 |
| `.gui/question.json` | `{text, options, status: waiting|answered|superseded, created, answer?, evidence?, answered_at?, updated?}` | workflow:411-436 | ask:1023, state:144, workflow |
| `.gui/handoff.json` | `{updated, kit, project_workflow, current, runs (bỏ baseline/created), pending_question, form, screens, demo_register, sprite_masters, sync_queue}` | workflow:439-449 (mỗi `state.save`, `approve`, `question`) | agent |
| `.gui/drafts/<sha20>.json` | `{answers}` | ask:903 | ask:941-942, clean_inputs 536 |
| `.gui/backup/<cmd>/…` | bản sao file text | state:73-81 | state reset 183-189 |
| `.gui/export_copies.json` | `{relative_casefold: sha}` | workflow:334 | workflow:315 |

⚠ `state.json` lưu baseline mọi file (size + mtime) → lớn dần; `reset` dựa mtime nên copy giữ mtime (`copy2`) có thể làm lệch. ⚠ `pid` trong `ask.json` dùng để biết form nào "sở hữu" trạng thái (ask:993).

### 6.8 Dữ liệu dự án / component

| File | Schema | Ghi | Đọc | Vấn đề |
|---|---|---|---|---|
| `briefs/project_screens.json` | `{screens:[{screen|id, label|name, group|flow, function|note, cases:[{path|image}]}], updated}` | workflow.catalog 157 (chỉ chuẩn hóa `screen`) | ask 324-337, workflow 107-142 | ⚠ Nhiều bí danh trường, người đọc đoán lần lượt. |
| `briefs/prototype_facts.json` | `{project_path, size?, orientation?, game_type?, …}` | **agent tay** | ask:266, 945 | Không schema. |
| `briefs/mockup/demos.json` | `{screens:[{screen,label,drafts,current_draft?,approved_demo,approved_sha256,approval_snapshot,evidence,group,approval_history?}], style_anchor, internal_sprites:{enabled,registry}, sprite_production:{requested}}` | workflow.approve 200-215; agent (drafts/current_draft/sprite_production) | workflow 109-137, state 300-306 | ⚠ `drafts`/`current_draft` chỉ agent ghi nhưng quyết định trạng thái "đang sửa" (workflow:136-137). |
| `style/reusable_components.json` | `{components:{id:{master,size,sha256,source,source_sha256,box,alpha_note}}, approved_sources:{screen:{image,sha256,status}}, source_history:[…]}` | workflow 220-227, 366-369 | workflow 345-353, 375 | Master không có alpha (mục 3 #7). |
| `briefs/project_sync.json` | `{version, approved:{screen:{screen,label,group,filename,source,sha256,figma_url,remote_status,folder_status,folder_path?,folder_sha256?,folder_error?,node_id?,node_url?,verified_at?}}, exported:{key:{source,relative,sha256,group,figma_url,remote_status,…}}}` | workflow 245-258, 278-287, 305-306 | workflow, state 249 | ⚠ `group` của exported đoán từ tên thư mục cha (workflow:279). |
| `$CODEX_HOME/game-ui-kit/projects.json` | `{normcase(project): {project, kit, updated}}` | workflow:88-95 | workflow:98-102, ask:271 | Ngoài kit. |
| `style/sprite_quality.json` | `{elements:{name:{alpha_mode, body_mask?, repair?, repair_source?, edge_policy?, optical_regions?, shadow?, source?, effect_layers?}}}` | native_ui 182-183, sprite_quality 264-271, agent | sprite_quality 222-233, 339-347; uikit qa 3424 | ⚠ Sự có mặt của file bật/tắt cả kiểm tra alpha trong `qa`. |
| `style/palette.json` | `{source, colors:[#hex]}` | uikit:614 | uikit compare 475, spec 3367, info 2104 | |
| `style/recipes/<el>.json`, `style/vector/<el>.json` | recipe (psd_recipe:3-17); `{element, kind, score, size, shapes}` | uikit recipe 2348, vectorize 2306 | uikit psd_ops 2562-2565 | |
| background profile (vd `briefs/backgrounds/<name>.json`) | `{image, targets:[[w,h]], alignment?, protected:[{name, rect, max_crop?}]}` | **agent tay** (plan chỉ gợi ý, bg:57-72) | bg:75-98 | Plan và profile là hai schema khác (`canvasSize`, `originalFrame`… vs `image`, `targets`). |
| request image_gen | `{prompt, referenced_image_paths?, transparent_background?}` | agent | gp:12-43 | |

### 6.9 Tóm tắt các chỗ hai script hiểu khác nhau hoặc phải đoán

1. Key export: `uikit psd/unity` theo tên màn, `delivery` theo layout stem (uikit:3074-3076, 3162, 3278 vs delivery:242-250).
2. `background` của PSD: form ghi vào brief, `uikit psd` đòi CLI (ask:754 vs uikit:3108).
3. `art` của PSD: không có trong form, script đòi (uikit:3113).
4. `quality_required`, `verified` (components), `visual_reviewed`, `fidelity_verified`: chỉ do agent tự khai, delivery tin hoặc bỏ qua.
5. `imported_from`: ba nghĩa (tên file người dùng / tên public của native render / cờ "giữ ảnh").
6. Layout của uikit vs "layout" đo đạc của layout_guides: hai schema cùng tên, không tương thích.
7. Quảng cáo: brief chỉ có `placement`/`banner_edge`, layout_guides cần thêm kích thước.
8. Canvas mặc định: setup 1080×1920, uikit 1920×1080.
9. `project_screens.json` và capture: nhiều bí danh trường (`screen|id`, `label|name`, `path|image`, `function|note`, `group|flow`).
10. `demos.json` `drafts/current_draft` do agent ghi nhưng quyết định trạng thái hiển thị trong form.
11. Câu trả lời form mockup (`background`, `background_targets`, `kit`, `start`, `colors`, `theme`, `ui_style`, `style_note`) không chuẩn hóa — agent đọc thô.
12. `psd_report.json` bị ghi đè cả file mỗi lần chạy `psd`, mất proof của layout đã xuất trước.
