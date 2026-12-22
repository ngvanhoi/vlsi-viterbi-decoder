# Hướng dẫn Kiểm định Báo cáo VLSI (`REPORT_AUDIT_GUIDE.md`)

Tài liệu này quy định quy trình kiểm định báo cáo thiết kế vi mạch số theo **2 tầng**: (1) kiểm tra cơ học bằng script tất định và (2) kiểm định ngữ nghĩa, kỹ thuật và văn phong bằng nguyên tắc tổng quát. Không mở rộng danh sách từ cấm thủ công; mọi lỗi mới phát sinh được phát hiện qua các phép thử tư duy bên dưới.

---

## 1. Quy trình 2 bước

1. **Tầng 1 — Kiểm tra tất định (`0 token`):** Chạy `python3 report/scripts/audit_chapter.py report/chapters/*.md` và xử lý sạch toàn bộ `errors` và `warnings` cơ học (cú pháp LaTeX/Markdown, đánh số, đường dẫn ảnh, đơn vị ISO 80000, trích dẫn `[n]` hai chiều).
2. **Tầng 2 — Soát ngữ nghĩa 2 lượt (`Two-Pass Audit`):**
   * *Lượt 1 (Lập bảng sự thật):* Trích xuất danh sách cố định tên module, cổng tín hiệu, độ rộng bit, tên tham số, chữ viết tắt và các mốc số liệu `RTL` / `Synthesis` / `Post-Layout` từ nguồn thiết kế chuẩn.
   * *Lượt 2 (Soát chéo toàn bài):* Đối chiếu từng chương (và giữa chữ – bảng – hình – Kết luận) theo 6 nhóm nguyên tắc `G1..G6` bên dưới.

---

## 2. Sáu nhóm nguyên tắc kiểm định (`G1..G6`)

### `G1` — Chuẩn thuật ngữ & Chống dịch thô (*Calque*)
* **Nguyên tắc:** Một khái niệm chỉ dùng một thuật ngữ thống nhất toàn bài (ISO 704). Không dịch ghép từng chữ từ tiếng Anh, không lặp nghĩa (*pleonasm*), không ghép nửa Anh–Việt tùy tiện.
* **Phép thử dịch ngược:** Đọc nhẩm cụm tiếng Việt xem có phải ghép chữ từ cụm tiếng Anh không; nếu nghe gượng hoặc tối nghĩa, giữ nguyên thuật ngữ tiếng Anh chuyên ngành hoặc diễn đạt trực tiếp bằng tiếng Việt tự nhiên.
* **Ví dụ đối chiếu:**
  * `hiện thực hóa vật lý` (*physical implementation*) $\to$ `thiết kế vật lý`
  * `giao diện cổng` / `cổng giao diện` (*port interface*) $\to$ `cổng tín hiệu`
  * `hạ tầng sớm` (*early lowering*) $\to$ `tổng hợp sớm`
  * `giếng N-well` (lặp nghĩa *well = giếng*) $\to$ `vùng N-well`
  * `ở mức nỗ lực high` (*high effort*) $\to$ `ở chế độ tối ưu high`

### `G2` — Trung tính khoa học & Định lượng
* **Nguyên tắc:** Nhận định kỹ thuật phải gắn số đo hoặc điều kiện biên cụ thể; loại bỏ tính từ cảm tính/phóng đại và từ mơ hồ đứng trơ trọi.
* **Phép thử lượng hóa:** Thử xóa tính từ/trạng từ trong câu — nếu nghĩa kỹ thuật giữ nguyên hoặc rõ hơn thì xóa hẳn; nếu thiếu cận định lượng thì thay bằng số đo thật.
* **Ví dụ đối chiếu:**
  * `trình bày trọn vẹn` / `đạt trọn vẹn 100%` $\to$ `trình bày` / `đạt 100%`
  * `lõi rộng khoảng 82 µm` $\to$ `diện tích lõi 6067,42 µm²`
  * `giảm -18,22%` $\to$ `giảm 18,22%` *(không dùng hai dấu trừ liền nhau)*

### `G3` — Văn phong học thuật & Chống dấu vết AI
* **Nguyên tắc:** Câu văn ngắn gọn, ưu tiên phương trình/biểu thức/bảng số liệu khi mô tả logic; tránh câu dài (`> 75` từ), tránh lặp khuôn mẫu liệt kê và bỏ dấu gạch ngang dài (`—`), emoji trang trí (`✅`, `❌`). Chương Kết luận trình bày thuần văn xuôi.
* **Phép thử khuôn mẫu:** Kiểm tra xem nhiều mục liên tiếp có lặp cùng cấu trúc `* **Nhãn in đậm:** ...`, câu mở/kết sáo rỗng hay danh sách đối xứng gượng ép (ví dụ 3 hạn chế đối 3 hướng phát triển ở phần Kết luận) không.
* **Ví dụ đối chiếu:**
  * Đoạn văn mô tả dài 4–5 dòng phép cộng/so sánh $\to$ công thức toán đánh số `\qquad \text{(X.Y)}` + 1 câu giải thích cận.
  * Hai danh sách đối xứng in đậm ở `7.2. Limitations & Future Work` $\to$ hai đoạn văn xuôi mạch lạc.

### `G4` — Đúng bản chất kỹ thuật & Biên giới công đoạn
* **Nguyên tắc:** Phân định rạch ròi miền công việc và hệ quy chiếu số liệu (`RTL`, `Synthesis`, `Post-Layout Vectorless`, `Post-Layout VCD`), không gán nhầm tối ưu kiến trúc sang công đoạn vật lý và không bịa số liệu/nguồn.
* **Phép thử nguồn & công đoạn:** Kiểm tra mọi con số/tối ưu thuộc công đoạn nào, chạy ở góc `PVT` nào và chế độ nào (`Vectorless` vs `VCD`, `PLE` vs `RCDB`).
* **Năm cặp khái niệm không được nhầm:**
  * `PDK` (bộ dữ liệu công nghệ) $\ne$ `standard cell library` (thư viện cell chuẩn).
  * `RTL Register Bit Count` $\ne$ `Synthesized FF Count` (do tối ưu hằng/gộp thanh ghi).
  * `Estimated Logic Path` / `PLE` $\ne$ `STA Critical Path` / `RCDB` hậu định tuyến.
  * `Clock-to-Q` (không gọi là *thời gian mở chốt*).
  * Giao tiếp bất đồng bộ 1 xung nhịp (`UART`, reset bất đồng bộ) $\ne$ đa xung nhịp (`CDC`).

### `G5` — Kỷ luật trình bày & `Visual-First`
* **Nguyên tắc:** Đặt sơ đồ khối, lưu đồ, timing diagram hoặc biểu đồ ở đầu mục (sau 1–2 câu dẫn) **trước** bảng chi tiết và giải thích dài. Không dùng ký hiệu nội bộ trước khi định nghĩa. Thống nhất chuẩn số học và khoảng trắng đơn vị ISO 80000.
* **Phép thử thứ tự đọc:** Người đọc nhìn hình tổng quan trước khi đọc bảng chi tiết và không gặp ký hiệu lạ chưa được giới thiệu.
* **Ví dụ đối chiếu:**
  * `1,80V/25°C`, `4{,}096` lẫn `4.096` $\to$ `1,80 V / 25 °C`, viết liền `4096` (không dùng dấu chấm hàng nghìn, chỉ dùng `,` cho phần thập phân; giữ nguyên số phiên bản như `5.032`).

### `G6` — Truy vết & Nhất quán toàn cục
* **Nguyên tắc:** Tên tín hiệu, độ rộng bit, số liệu `PPA`, tên hình/bảng phải khớp 100% giữa văn bản, bảng, sơ đồ và chương Kết luận. Mọi tài liệu trong `References` phải được trích `[n]` và mọi chữ viết tắt phải được định nghĩa trước khi dùng.
* **Phép thử khớp chéo:** Đối chiếu ngược từ Kết luận và `References` về các chương nội dung xem có số lệch, tài liệu mồ côi hoặc chữ viết tắt chưa giải thích không.

---

## 3. Phân mức lỗi & Định dạng báo cáo

* **`P0` (Blocker):** Sai bản chất kỹ thuật/công đoạn, lệch số liệu hoặc tên tín hiệu, bịa số đo, tham khảo `[n]` mồ côi/gãy.
* **`P1` (Major):** Dịch thô (*calque*), lệch thuật ngữ giữa các chương, từ mơ hồ thiếu số liệu, vi phạm `Visual-First`, viết tắt chưa định nghĩa.
* **`P2` (Minor):** Từ phóng đại/cảm tính, dấu vết văn phong AI, câu dài khó đọc, lệch khoảng trắng/dấu số.
* **Định dạng 1 dòng:** `[P0|P1|P2] [G1..G6] [file:line] "Trích <= 1 dòng" -> Cách sửa cụ thể`.

---

## 4. Khối `Project Config` (cấu hình riêng của đồ án)

* **Tag nội bộ cấm lọt ra văn bản/hình vẽ/chú thích:** `v8`, `v9c`, `v10a`, `v10b`, `v10c`, `v11a`, `golden_model.py`.
* **Quy ước thuật ngữ dự án (ISO 704, khóa cứng tối đa 10 mục):**
  1. `hard-decision` / `soft-decision` *(không dịch thành quyết định cứng/mềm)*.
  2. `survivor path` *(không dịch thành đường sống sót)*.
  3. `PM nhỏ nhất` *(không dùng PM cực tiểu)*.
  4. `bộ PDK` tách riêng với `thư viện standard cell` *(không gộp thành thư viện công nghệ)*.
  5. `Place & Route` hoặc `đặt và đi dây (Place & Route)`.
  6. `internal signals` *(trong bảng đặc tả khối)*.
  7. `cổng tín hiệu` / `sơ đồ khối của viterbi_top` *(không dùng giao diện cổng, mức đỉnh)*.
  8. `Baseline` và `bản Tối ưu` / `Optimized` *(đặt trong bảng/chú thích thay cho tên nhánh git)*.
  9. `khối` / `khối con` *(không dùng phân khối)*.
  10. `lưới trellis` *(không dùng cấu trúc cánh bướm)*.
* **Quy ước định dạng riêng:** Tiêu đề `##`/`###` viết tiếng Anh không chứa backtick hoặc `$`; giữ công thức LaTeX `$...$`/`$$...$$` thô khi xuất Word (không bật `--render-omml`); dùng `critical path` (không dịch `đường găng`), không đưa đường dẫn nội bộ (`tb/`, `sim/`, `PTN/`, `.tcl`, `.rpt`, `.log`) vào văn xuôi, không dùng tỷ số `N×` cho `Setup Slack`, và không dùng dấu `.` phân tách hàng nghìn (chỉ dùng `,` cho phần thập phân).
