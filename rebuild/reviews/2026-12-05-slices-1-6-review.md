# Rà soát độc lập lát 1–6 (HEAD ff1b371) và ghi nhận khi viết hướng dẫn

Người rà đóng vai agent Codex, kể cả agent gian lận. Mỗi lệnh là một tiến trình `gui.py` riêng, "người dùng" bấm qua HTTP, đường dẫn có dấu cách và Unicode. Script, log và ảnh nằm ở `C:\Users\lanhl\AppData\Local\Temp\claude\s\486906692761\scratchpad\review4\`: `c1.py`…`c9.py`, `run2.log`, thư mục `sprite\`.

## CHẶN

**A1. Sửa tay `.gui/state.json` thì bỏ qua được duyệt kế hoạch và tự đặt ngân sách ảnh** (`c4.py`, đã xác minh).
- Cách làm: đặt `stages.plan_review = passed` với `inputs_sha` đúng và `image_gen.approved_max = 50`; `package` và `done` đều exit 0.
- Nguyên nhân:
  - `export/package.py:_extra_approvals` lấy danh sách phải kiểm từ `state.stages[*].approval_require`.
  - `flow.py:_ledger_guard` bỏ qua stage không có `approval_require`.
  - `flow.state_consistent` không đòi stage duyệt phải có bản ghi trong sổ.
  - `approved_max` không được đối chiếu với `binds.image_gen_max` trong sổ.
- Sửa:
  - Ở `package`/`done`, dựng lại `require` của mọi stage duyệt từ dữ kiện kit (`reviews.subjects`, `nine_subjects`, `sprite_subjects`).
  - `flow.state_consistent`: stage thuộc `REVIEW_STAGES` đã `passed` phải có bản ghi còn hiệu lực.
  - `masters.allowed()` lấy `image_gen_max` từ bản ghi `production_plan` trong sổ.

**A2. `briefs/export.json` không được ký** (`c2.py` D, `c3.py` F).
- Agent sửa tay được `fidelity_mode` (hạ ngưỡng xuống mức redraw 0.45/25), `requested_states`, `formats`, `submitted`. Bản ghi `export_source` chỉ bind size và sha ảnh (`ask/normalize/export.py:63`).
- Lượt mới dùng lại được brief cũ mà không mở form.
- Trang duyệt kế hoạch không hiển thị chế độ "vẽ lại".
- Sửa:
  - Thêm dòng sổ `export_brief` bind sha của brief chuẩn hóa (formats, requested_states, từng `fidelity_mode`, `submission_id`, `run_id`), kiểm ở bước brief và ở `package`.
  - Trang duyệt kế hoạch hiện rõ "màn X: chế độ vẽ lại".

**A3. 9-slice compact cắt vào cung bo góc; không cổng nào bắt** (đã xem ảnh `sprite\nine_zoom.png`).
- `btn_mint` AS94 thành hình quả chanh; `popup_blue` có khấc ở 4 góc trong.
- Dựng ngược về cỡ master: `btn_mint` 5053 px lệch trên 32 mức; `popup_premium` 14588 px.
- Nguyên nhân: `sprite/nineslice.py:14-38` (`stretch_band`) chỉ so hai dòng kề nhau với tolerance 8, nên cung đổi chậm được coi là dải đều. `normalize.py:103-122` thay cả dải bằng dòng trung bình.
- Sửa:
  - Đo độ lệch tích lũy so với dòng giữa dải.
  - Tự kiểm bắt buộc: dựng lại ở cỡ master rồi so với master; không đạt thì `NINESLICE_NO_UNIFORM_BAND`.

**A4. Bóng/glow mềm trên nền key thành dải màu key đặc; không cổng nào bắt màu key sót** (ảnh `sprite\key\btn_mint__truth_new_old.png`; thử trên ảnh ghép tổng hợp, chưa có sheet gen thật).
- `slice.py:56-57` gọi với `ramp=0` nên alpha thành nhị phân: `btn_mint` có 4974 px còn màu key; `icon_music` qua mọi cổng với 33 px xanh key.
- `_key_color` (`masters.py:198-212`) mặc định #00FF00 kể cả với nút xanh lá.
- Sửa: giải trộn key→bóng sau `clean_edges`; thêm cổng `sprite.key_spill`; chọn màu key theo hue xa nội dung nhất.

## NÊN SỬA

1. **Server trang duyệt trả rỗng khi hai ảnh trùng byte tải cùng lúc.** `ask/approvals.py:237-239` dùng tên tmp trùng giữa hai thread; `do_GET` không có try/except. Xảy ra khi preview min bằng max.
2. **`package` không so `integrity.json`** (thiết kế 4.4); chỉ `kit doctor` kiểm.
3. **Form vẫn chào `screen_psd`, `components_psd`, `zip`, `pressed`, `disabled`** dù chưa hỗ trợ (dừng `FORMAT_NOT_IMPLEMENTED` sau khi gửi).
4. **Ngân sách ảnh:**
   - Câu trả lời tự khai không được ghi kèm câu trích trong báo cáo (`export/report.py:65`).
   - `check_budget(kit, 1)` hỏi từng ảnh một, 7 request thành 7 câu hỏi.
   - Ngân sách bằng đúng số ảnh kế hoạch nên lần thử lại đầu tiên luôn phải hỏi. Nên cho duyệt sẵn phần dự phòng ở trang kế hoạch.
   - Ngân sách chỉ đếm khi `add-image`; ảnh gen rồi bỏ không bị đếm.
5. **Nộp lại plan vừa bị từ chối:** `export plan` báo đạt, rồi `next` lặp `PLAN_REJECTED_BY_USER`. Nên từ chối ngay tại `export plan`.
6. **pHash 6/64 chặn nhầm và lọt:**
   - Chặn nhầm: AS98 `btn_close` đỏ vs `toggle_on` vàng d=2; AS39 `badges/hot` vs `badges/new` d=4; 152 cặp hình phẳng AS98.
   - Lọt: AS94 `icon_sound` vs `icon_sound_settings` d=8.
   - Không có lối khai "khác có chủ ý".
   - Đề xuất: thêm điều kiện tỷ lệ cạnh và ΔE màu; bỏ qua ảnh gần phẳng; cặp chỉ khác màu thì đưa người dùng xem.
7. **`UPSCALED_IN_PLACEMENT` không có dung sai** (`gates/sprite.py:864-871`), cộng `aspect_snap_ratio` 0.06. Master 390×396 vào ô 116×110 bị chặn. Đề xuất: so theo bbox alpha, mã riêng `ASPECT_MISMATCH`, dung sai khoảng 2%.
8. **Gán tên trên sheet theo thứ tự đọc** (`masters.py:341`) sai khi có phần tử cao. Đề xuất: đối chiếu `expect.cells`; không chắc thì `SHEET_ORDER_UNCERTAIN` và yêu cầu `--names`.
9. **Plan không kiểm sức chứa của sheet.**
10. **Khóa state:** `LOCK_STALE_S` = 60, trong khi `package` chạy toàn bộ cổng delivery bên trong khóa (suy đoán theo mã).
11. **Action `author` chưa đủ để model viết đúng:**
    - `fields.master` mô tả `derived` khác với plan mẫu.
    - Thiếu cách khai backdrop, `label_style`, các khóa của `texts`.
    - `export_size` của plan không ràng buộc kết quả.
12. **Plan bỏ sót component vẫn qua cổng** (bỏ 4/8).
13. **Gửi lại form giữa chừng:** form mở lại trống, phải nhập lại.
14. **Trang 9-slice khi chỉ có một cỡ đặt:** preview min bằng max, không cho thấy co giãn.

## Ghi nhận khi viết hướng dẫn (agent docs)

1. `DELIVERY_EXISTS` gây vòng lặp: `package` exit 5, `next` lại bảo chạy `package`. Nên là `ask_question`.
2. Request gen đưa quá 5 ảnh tham chiếu, vượt giới hạn image_gen.
3. Action `generate` và `fix` không có trường `read`.
4. Thông điệp `fix` ở stage sprites bảo "bỏ file trạng thái", trong khi model không được xóa file và không có lệnh nào làm việc đó.
5. `ask wait` mặc định 30 giây.
6. Chuỗi lệnh trong JSON thiếu `py -3 <skill>/scripts/`; placeholder viết tiếng Việt.
7. `kit init` bắt buộc `--project`; người chỉ có ảnh mockup chưa có lối đi.
8. `requested_states` chỉ thành dòng "giới hạn" trong báo cáo.
9. `REGION_MISALIGNED` luôn quay về gen lại, kể cả khi lỗi do box sai trong plan.
10. `py -3` hệ thống thiếu `imagehash`, `psd-tools`, `rapidocr-onnxruntime`; skill chưa có requirements.
11. Thiếu `agents/openai.yaml`.

## NHỎ
- `POST /session` không cần token.
- `add-source` slug không bỏ dấu ("Cửa hàng" thành `c_a_h_ng`).
- Hai `export sprites` hoặc hai `package` cùng lúc làm trùng việc.
- `reuse`/`crop_clean` thử lại lần 2 y nguyên.
- Sau `done`, sửa delivery không ai phát hiện.
- `setup/wireframe/mockup begin` chạy được dù chưa có luồng.
- Báo cáo không ghi component bị từ chối 9-slice.
- `run_id` dùng ngày UTC.
- `.gui/backup` không được dọn.
- Chữ trong ảnh ghép dùng font mặc định của Pillow.
- `N.fixed`/`N.compact` sập khi `master is None`.

## Đối chiếu quyết định
- **Đúng:** K1, K8, Q1, Q2, N13/T5, M5, Đ1, Đ2, Đ4, Đ6, Đ7 (riêng unity), Đ8, Đ9.
- **Lệch:**
  - K3/M4: state được yêu cầu chưa sinh được.
  - S2: compact làm hỏng góc.
  - S3/N3: pHash chặn nhầm và lọt.
  - M3: thủng do A1, A2 và B2.
  - Q3: xem mục ngân sách ảnh.
- **Chưa làm:** S4 (`delivery.background_scope` không chạy ở `package`), Q4 (không có nơi cấp quyền tự quyết).

Chưa có lần `assemble` nào đạt trên dữ liệu thật: AS94 Pause dừng `NOTHING_DELIVERABLE`.
