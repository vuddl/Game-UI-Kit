# Rà soát độc lập các gate — lần 3 (HEAD c3aceee)

Script, kết quả và ảnh nằm ở `C:\Users\lanhl\AppData\Local\Temp\claude\s\486906692761\scratchpad\review3\`:
- `atk1.py`, `atk2.py`, `atk3.py`: các phép tấn công.
- `realfid.txt`, `realfid94.txt`: đo trên dữ liệu thật.
- `sprite_survey3.txt`, `psd_survey3.txt`: khảo sát ngoài ca.
- `dumpA.json`, `dumpB.json`: chạy hai lần, kết quả giống hệt.

Ký hiệu: [XM] đã chạy và xác minh, [ĐỌC] chỉ đọc code.

## Trạng thái lỗi lần 2

| Lỗi | Trạng thái |
|---|---|
| B2, B3, B5 | Đã sửa |
| B1 | Một phần (C2 dưới đây) |
| B4 | Một phần (S4) |
| N1, N2, N5, N7 | Đã sửa |
| N3 | Phần lớn (S6) |
| N4 (`pressed`) | Chờ người dùng |
| N6 | Một phần (C4) |

## CHẶN

**C1. Giả composite lưu trong PSD** [XM, `atk2.py f1`].
- Cách làm: ghi đè image data của PSD bằng demo đã làm mờ (dùng psd-tools `ImageData.set_data` + `save`), không đụng layer nào. after_psd làm tương tự.
- Kết quả: `quality_gate` và `qa_evidence` PASS (0.985), trong khi Card_09 thật chỉ đạt 0.73.
- Nguyên nhân: gate coi composite lưu trong file là sự thật (`_psd_delivery.py:315-326`).
- Phát hiện được bằng cách render lại từ layer bằng `composite(force=True)` của psd-tools rồi so theo component. Mức khớp trên dữ liệu thật:
  - guns__v2 0.986; AS94 0.953–0.966; PSD đồng nghiệp 0.943–0.997; defeat 0.862.
  - level_complete chỉ 0.652 (Smart Object bánh răng), nên ngưỡng phải nới cho SO/effects.
- Cách khác: chạy Photoshop trong runner tin cậy, không giao cho agent.

**C2. Bản ghi duyệt là tự khai** [XM, A1b/A1c].
- Thả render làm mờ vào `style/approvals/guns/` thì PASS (0.975). Xóa `demos.json` vẫn PASS.
- `approved_images` cộng sha của mọi file trong thư mục (`_psd_delivery.py:375-377`); `_approval_one` không báo lỗi khi không có entry (`data.py:487-495`).
- Chưa có code skill nào tạo bản ghi duyệt. Bản ghi cần trỏ tới bằng chứng hỏi–đáp (câu trả lời form/Question, thời điểm, sha ảnh đã cho người dùng xem) do bước khác ghi.
- `target_max_screen_ssim` 0.999 quá lỏng.

**C3. Trial "fill" hợp lệ dù thay đổi nhìn thấy không phải fill** [XM].
- F3: fill chỉ đổi +2 RGB nhưng opacity group = 0 → valid (ΔE 37.4).
- F4: component đang ẩn trong PSD giao, after_psd bật hiện → PASS.
- Nguyên nhân: `compare_trees` (`_psd_delivery.py:589-628`) chỉ ghi lại thay đổi visibility/opacity/blend bên trong component, không làm trial invalid. Cả hai kịch bản làm được bằng Photoshop thật.
- Sửa:
  - Component phải visible, opacity > 0.
  - Trial fill/text có thay đổi khác thuộc tính được nêu thì invalid.
  - Đo ΔE trên mask của layer đổi thuộc tính.
  - `fill_min_color_delta` 1.0 RGB quá nhỏ.

**C4. N6 đo bằng SSIM RGB không căn chỉnh chặn gần như mọi bản giao thật** [XM, đã xem ảnh `guns_demo_vs_psd.png`]. So demo đã duyệt với composite PSD giao, theo component:
- AS98 guns__v2 ("mẫu đúng"): 15/15 component < 0.80, median 0.43.
- guns__v1: 13/13; defeat: 8/9; level_complete: 15/16.
- AS94 album/no_ads/pause/reception: 2/3/2/1 dưới sàn, thêm 7/5/7/2 cần review.

guns__v2 cùng nội dung với demo nhưng lệch layout/vị trí; có thể demo là concept của v1 (N12). Ca pass duy nhất dùng demo do chính PSD xuất ra, nên ngưỡng chưa từng được thử trên demo thật. QĐ-01 đã đề xuất SSIM luma sau căn chỉnh + ΔE00 và hiệu chỉnh trên AS94/AS98. Cần căn chỉnh theo component và hiệu chỉnh trên các cặp thật.

## NÊN SỬA

- **S1.** Mọi ngưỡng là `params` của caller, nới tùy ý được: `min_trials 0`, `floor 0.5`, `sprite_params` nới đều làm ca lỗi PASS. Ngưỡng đã chốt phải là sàn, params chỉ được siết; runner không nhận params từ agent.
- **S2.** `qa_evidence` PASS khi `quality_gate` FAIL (A10b, F6). Phải chạy cả hai gate hoặc gộp làm một.
- **S3.** `data.export_quality_report` lệch delivery:
  - Kit không có `components` (tùy chọn theo docstring delivery) bị EXPORT_QA_MISSING.
  - Kit unity/zip thì PASS, trong khi delivery báo UNSUPPORTED.
- **S4.** Duyệt sprite bằng mắt vẫn tự khai: preview trỏ chính sprite, `reviewed_at: "x"`, không có `sprite_sha256` → PASS.
- **S5.** `near_duplicate_masters` báo PER_SCREEN_UNVERIFIED khi kit thiếu danh sách màn. Fail-closed là đúng, nhưng cần ghi rõ input bắt buộc.
- **S6.** Fail-open còn sót:
  - `data.approval_record` với screen không tồn tại → PASS.
  - `unrequested_states` với `requested_states="garbage"` (chuỗi bị coi như tập ký tự) → PASS ở SPR-001.
  - Cần kiểm kiểu params.
- **S7.** Layout chỉ nối với screen bằng tiền tố (`match_layout`, `_psd_evidence.py:208`). AS98 defeat__v1→defeat_reward, no_ads_offers__v1→no_ads, pre_fight_upgrades__v1→upgrades không khớp nên TARGET_NOT_APPROVED. Cần map screen↔layout trong brief, hoặc ép đặt tên.
- **S8.** Ca pass DLV-004/006/010 phụ thuộc PSD ngoài repo (`fixtures-v2/guns_trial`). Thiếu file thì skip, mất ca quan trọng mà không ai biết.
- **S9.** Component khai là group cha (A3b): chấp nhận được; rủi ro thật nằm ở C3.

## NHỎ
- `D.file_sha` cache theo (path, mtime_ns, size).
- Danh sách ngưỡng tự đặt trong docstring `_psd_delivery.py:61-65` còn thiếu.
- `decision` của các ca DLV ghi "ΔE ≥ 10" như đã chốt, nhưng SX-117 chỉ là đề xuất.
- OCR khoảng 1.4 s/sprite; composite_parts nhờ cache giảm từ 225 s xuống 4.6 s.

## Không thấy lỗi
- Dán demo raster đè layer native (F6, F6b): bị bắt.
- PSD đổi đuôi .zip, hoặc nằm ngoài `export/delivery`: fail.
- Không ca nào bị làm yếu. Không hard-code id ca hay tên file/layer.
- 4 PSD đồng nghiệp đạt mọi gate tĩnh. Test không gọi Photoshop.

## Ngưỡng tự đặt
Danh sách đầy đủ, có file:dòng và ảnh hưởng, nằm trong báo cáo của người rà. Gom thành nhóm:
- delivery: target/render/after SSIM, ΔE, overlap, min_trials, fill delta;
- PSD tĩnh: alpha, IoU material, rim, surface ratio, tỉ lệ effect;
- sprite: OCR, họ màu, cắt cụt, stretch 16;
- composite/layout: noise, shift 6, uniform scale 0.98.
