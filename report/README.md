# Hướng dẫn Kiểm tra & Biên dịch Báo cáo (`report/`)

Thư mục này chứa toàn bộ mã nguồn Markdown, hình ảnh, dữ liệu đối chiếu và công cụ biên dịch báo cáo Bài tập lớn Thiết kế VLSI cho bộ giải mã Viterbi ($K = 3, R = 1/2$).

## 1. Cấu trúc thư mục

* `chapters/` (`00_conventions.md` – `08_references.md`): nội dung chính 7 chương kèm danh mục ký hiệu và tài liệu tham khảo.
* `diagrams/`: `30` ảnh PNG sử dụng trực tiếp trong báo cáo.
* `templates/hust_base.docx`: tệp khung chuẩn định dạng HUST (`84 KB`, gồm trang bìa, header/footer, style, multilevel numbering và vùng `TOC`/`TOF`/`TOT` độc lập hoàn toàn với các tệp mẫu gốc trong `spec/`).
* `data/`: `interfaces.json` (giao diện cổng chuẩn) và `golden_results.json` (vector đối chiếu).
* `scripts/`: `audit_chapter.py` (kiểm tra quy chuẩn từng chương), `build_docx.py` (biên dịch ra `.docx`), `gen_wavedrom.py`, `redraw_diagrams.py`, `golden_model.py`, `preview_pdf_and_count.py`.
* `OUTLINE_BAO_CAO_BTL_VLSI.md`: dàn ý chi tiết đã chốt cho toàn bộ 7 chương.
* `REPORT_AUDIT_GUIDE.md`: hướng dẫn kiểm định 2 tầng (quy tắc kiểm tra cơ học bằng script và 6 nhóm nguyên tắc soát ngữ nghĩa, chống dịch thô, chống văn phong AI).
* `nhom1_viterbi_spec_ver2.pdf`: tài liệu đặc tả RTL tham chiếu gốc.

## 2. Yêu cầu môi trường Python

```bash
pip install python-docx lxml latex2mathml mathml2omml
```

## 3. Kiểm tra quy chuẩn Markdown trước khi biên dịch

Chạy bộ kiểm tra tự động trên toàn bộ các chương:

```bash
python3 report/scripts/audit_chapter.py report/chapters/*.md
```

Tiêu chí đạt: `0 errors`, `0 warnings` trên cả 9 tệp. Các quy ước chính cần giữ khi chỉnh sửa:

* Viết công thức bằng LaTeX trong Markdown. Bản Word mặc định dùng OMML để chỉnh sửa trực tiếp. Dùng `--no-render-omml` nếu cần giữ mã LaTeX.
* Chỉ dùng thuật ngữ `Baseline` và `bản Tối ưu` / `Optimized` (không dùng nhãn nhánh nội bộ trong văn bản hay chú thích hình).
* Đặt hình minh họa trước bảng số liệu và phần mô tả chi tiết ở mỗi mục; mọi ảnh trong `chapters/` phải trỏ tới `../diagrams/`.
* Tiêu đề mục `##`/`###` viết bằng tiếng Anh không chứa backtick hoặc ký tự `$`.
* Chương 7 (`07_conclusion.md`) trình bày thuần văn xuôi (`0` bảng, `0` hình, `0` phương trình `$$...$$`).

## 4. Biên dịch ra tệp Word (`.docx`)

Chạy một lệnh duy nhất từ thư mục gốc repository:

```bash
python3 report/scripts/build_docx.py
```

Kết quả được xuất ra `report/Bao_cao_BTL_VLSI_Viterbi_Decoder.docx` (giữ công thức `$...$`/`$$...$$` nguyên bản; không bật `--render-omml`).

**Lưu ý khi mở tệp Word lần đầu:** nhấn `Ctrl+A` rồi bấm `F9` (chọn *Update entire table*) trong Microsoft Word để cập nhật lại toàn bộ số trang cho *Mục lục*, *Danh mục hình vẽ* và *Danh mục bảng biểu*.

*(Ghi chú: 49 ảnh trong `diagrams/` đã được xuất sẵn; chỉ chạy lại `redraw_diagrams.py` hoặc `gen_wavedrom.py` khi cần chỉnh sửa hình vẽ.)*
