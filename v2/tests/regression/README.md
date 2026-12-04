# Bộ test hồi quy từ lỗi cũ

Mục đích: mọi lỗi người dùng đã chỉ ra ở bản cũ phải bị cổng kiểm tra (gate) của skill mới phát hiện, trước khi viết lệnh nào. Mỗi lỗi là một "ca". Ngoài ca lỗi còn có ca đạt (mẫu đúng), để cổng không chặn nhầm.

## Cấu trúc

```
v2/tests/regression/
  README.md            quy cách này
  cases/*.json         danh mục ca, mỗi file một nhóm (sprite, psd, data)
  fixtures/<nhóm>/...  mẫu nhỏ chép vào repo (PNG, JSON, cắt từ dữ liệu thật)
  test_regression.py   chạy toàn bộ ca qua các gate
```

Mẫu lớn (PSD, kit đầy đủ) không chép vào repo. Ca tham chiếu nó qua corpus: `corpus:<đường dẫn tương đối>`. Gốc corpus là biến môi trường `GUIKIT_CORPUS`, mặc định `C:\Users\lanhl\.codex\game-ui-kit\workspaces`. Ngoài gốc đó thì dùng đường dẫn tuyệt đối có tiền tố `abs:`. Ca dùng mẫu ngoài phải ghi `sha256` để phát hiện file gốc đã đổi; thiếu file thì test bị skip, không báo đạt. Riêng ca có `"required": true` (ca PASS quan trọng và ca tấn công C3 dựa trên `fixtures-v2`) thì thiếu file là FAIL, thông báo chỉ cách dựng lại (`fixtures/psd/make_trial_kit.py`, `--c3-only` cho file C3; corpus qua `GUIKIT_CORPUS`).

## Schema một ca

```json
{
  "id": "SPR-001",
  "title": "Kit vẫn có sprite disabled dù người dùng đã yêu cầu bỏ",
  "rules": ["SX-059"],
  "origin": "Audit S11; AS94 manifest",
  "gate": "sprite.unrequested_states",
  "input": {"kind": "kit", "path": "corpus:AS94/ui_art/as94", "sha256": null},
  "params": {"requested_states": []},
  "expect": "fail",
  "expect_codes": ["STATE_NOT_REQUESTED"],
  "evidence": "manifest.json có btn_mint_disabled, btn_yellow_disabled (đã đếm ngày 04/12)"
}
```

- `rules`: mã quy tắc trong `rebuild/inventory/1-thiet-ke.md`, `2-san-xuat.md`, `3-quy-trinh.md` (TK-/SX-/QT-).
- `gate`: tên cổng kiểm tra `<nhóm>.<tên>` mà skill mới sẽ cài đặt. Một cổng nhận `input` + `params`, trả về `{"ok": bool, "codes": [...], "details": ...}`.
- `input.kind`: `png`, `png_set`, `psd`, `json`, `kit`, `pair` (hai ảnh, ví dụ demo và bản ghép).
- `input.path`: một chuỗi, hoặc một danh sách với `pair` (phần tử đầu là ảnh cần kiểm, phần tử sau là ảnh tham chiếu) và `png_set`. `sha256` có cùng dạng; `null` thì bỏ qua kiểm hash (dùng cho thư mục kit).
- Đầu vào phụ: khóa dạng `{"path", "sha256"}` (ví dụ `full_reference`, `source_image`), và `context` là bảng tên → đường dẫn (ví dụ `{"setup": "fixtures/.../setup.json"}`). Đường dẫn fixture tính từ `v2/tests/regression`.
- Gắn file ngoài vào kit: trong `context`, khóa có dấu `/` là đường dẫn tương đối trong kit (ví dụ `export/delivery/PSD/guns__v2.psd`); giá trị trỏ tới file thật (thường là `corpus:`). Gate coi file đó như nằm trong kit; file gắn dưới `export/delivery/` được tính là file đã giao. Khóa `psd_source` (`{path, sha256}`) ghi PSD nguồn mà kit synthetic được dựng từ đó, để test phát hiện khi nguồn đổi.
- Kit giao PSD đạt (`fixtures/psd/synthetic_kit`) dựng bằng Photoshop thật: `fixtures/psd/make_trial_kit.py` + `.jsx` (Photoshop 2027, chạy trên bản sao PSD). PSD > 5 MB (after_psd của thử sửa, PSD không lưu composite) nằm ở `C:\Users\lanhl\.codex\game-ui-kit\tests\fixtures-v2\guns_trial\` (biến `GUIKIT_FIXTURES_V2`), ca gắn chúng vào kit qua `context` với `abs:` và ghi sha256 trong khóa `{path, sha256}` riêng (`after_psd_fill`, `after_psd_text`...). Quy cách report QA hợp lệ: docstring đầu `game-ui-kit/scripts/gui/gates/delivery.py`.
- `expect`: `fail` hoặc `pass`. Ca `fail` phải liệt kê `expect_codes`; cổng có thể trả thêm mã khác, nhưng phải có đủ các mã này.
- `evidence`: phép đo cụ thể chứng minh lỗi có thật trong mẫu, đo khi lập ca. Không ghi "có vẻ".
- `required` (tùy chọn, mặc định `false`): `true` thì thiếu file ngoài repo (`corpus:`/`abs:`) làm test FAIL thay vì skip.

## Nguyên tắc

1. Mỗi ca lỗi gắn với lời gốc người dùng hoặc lỗi đã xác minh trong bản rà soát, không bịa lỗi.
2. Mẫu cắt ra phải giữ nguyên pixel, không resize hay nén lại.
3. Mỗi cổng có ít nhất một ca `pass` từ mẫu đúng: AS98 `guns__v2.psd`, `D:\HONGLANH\AS94\Pause-screen.psd` (file đồng nghiệp), hoặc sprite sạch.
4. Khi cổng chưa được cài đặt, test báo `xfail` ("chưa có gate"), không báo đạt.

## Một định nghĩa report QA hợp lệ (rà soát 3, S2/S3)

- `delivery.quality_gate` là định nghĩa duy nhất của "report QA hợp lệ" (quy cách: docstring đầu `game-ui-kit/scripts/gui/gates/delivery.py`; phương pháp đo và ngưỡng tự đặt: `_psd_delivery.py`).
- `delivery.qa_evidence` tự chạy `quality_gate` với cùng spec và params, fail (`QUALITY_GATE_FAILED`) khi nó fail. Runner gọi gate nào cũng không lọt được bản giao dưới sàn; vẫn nên chạy cả hai để có đủ mã lỗi.
- `data.export_quality_report` cũng chạy chính `quality_gate` và đạt đúng khi nó đạt (trừ kit chưa giao gì: "chưa export"). `tests/test_one_verdict.py` đối chiếu ba gate trên mọi kit của các ca.
