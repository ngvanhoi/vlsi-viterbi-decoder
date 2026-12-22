# 1. PROJECT OVERVIEW

## 1.1. Problem Statement & Design Objectives

Trong truyền thông không dây và liên lạc vệ tinh, nhiễu có thể làm đảo một số bit trên kênh truyền. Bộ giải mã Viterbi khai thác quan hệ giữa các bit của mã tích chập để tìm bản tin có khả năng đã được gửi cao nhất [3].

Khối `viterbi_top` thực hiện bộ giải mã Viterbi hard-decision cho mã tích chập có độ dài ràng buộc $K = 3$ và tỷ lệ mã (code rate) $R = 1/2$, sử dụng cặp đa thức sinh $G_1(x) = x^2 + x + 1$ và $G_2(x) = x^2 + 1$. Bộ giải mã nhận khung mã hóa 16 bit theo thứ tự cặp 2 bit MSB-first, giải mã qua trellis 4 trạng thái dựa trên khoảng cách Hamming và xuất ra bản tin giải mã 8 bit. Báo cáo này trình bày toàn bộ quy trình thiết kế từ đặc tả kiến trúc, kiểm chứng RTL đến thiết kế vật lý ra tệp GDSII.

Sơ đồ khối của `viterbi_top` cùng 6 cổng tín hiệu cố định được trình bày trong Hình 1.1.

![Sơ đồ khối của viterbi_top](../diagrams/fig_1_1_top_black_box.png)

**Hình 1.1.** Sơ đồ khối của viterbi_top

Bên trái là 4 cổng vào `clk`, `rstn`, `viterbi_enable` và `input_data`. Trong giao thức bắt tay, bên gửi đặt `viterbi_enable` để yêu cầu giải mã, còn bên nhận đọc hai cổng bên phải, lấy `output_data` khi `output_done` có hiệu lực.

Các yêu cầu chức năng của bộ giải mã được liệt kê trong Bảng 1.1.

**Bảng 1.1.** Yêu cầu chức năng của thiết kế

| Hạng mục | Yêu cầu |
|---|---|
| Chuẩn mã hóa | Mã tích chập $K = 3$, $R = 1/2$, $G_1 = (111)_2$, $G_2 = (101)_2$ |
| Dữ liệu vào / ra | Khung mã hóa 16 bit (MSB-first, 8 cặp bit), bản tin giải mã 8 bit |
| Kiểu giải mã | Hard-decision (dùng trực tiếp mức logic nhị phân 0/1) |
| Kết quả giải mã | Giải mã mọi khung mã hóa 16 bit, xuất bản tin 8 bit ứng với đường đi có tổng khoảng cách Hamming nhỏ nhất |
| Điều khiển giải mã | Nhận yêu cầu bắt đầu qua `viterbi_enable` và báo hoàn tất bằng xung `output_done` (độ rộng 1 chu kỳ) |

Đề bài [12] quy định các chỉ tiêu PPA và yêu cầu kiểm tra đầu ra theo cặp tệp vector chuẩn. Nhóm bổ sung các mẫu lỗi 1–2 bit, các tình huống biên và mục tiêu Code Coverage trong Bảng 1.2. Với hạng mục không phát sinh bin, nhóm ghi N/A.

**Bảng 1.2.** Yêu cầu phi chức năng (PPA) và tiêu chí kiểm chứng

| Hạng mục | Yêu cầu mục tiêu |
|---|---|
| Tần số hoạt động ($F_{\text{clk}}$) | $\ge 200\text{ MHz}$ (chu kỳ $T_{\text{clk}} \le 5{,}0\text{ ns}$) |
| Diện tích chip (Die Area) | $\le 7000\text{ µm}^{2}$ |
| Công suất tiêu thụ (Power) | $\le 1{,}5\text{ mW}$ |
| Layout | Bố trí tối thiểu 5 khối chức năng trong `viterbi_top` |
| Kiểm chứng chức năng (Directed Test) | PASS 100% với cặp tệp vector chuẩn (`output.txt` / `input.txt`), tập mẫu lỗi 1–2 bit và các trường hợp biên |
| Độ phủ mã nguồn (Code Coverage) | Đạt 100% các tiêu chí trên DUT (Statement, Branch, FSM, Conditions, Expressions) |

Theo yêu cầu của bài tập 8, nhóm giữ phân cấp của năm khối khi tổng hợp để triển khai mỗi khối thành một macro ở Chương 6. Nhóm dùng 200 MHz làm mốc đánh giá PPA và khảo sát thêm các chu kỳ ngắn hơn ở mục 6.5.2. Đề bài không quy định góc PVT hay dữ liệu đầu vào khi đo công suất. Nhóm chọn TT làm góc danh định và đối chiếu với SS và FF ở mục 6.5.1. Công suất ở FF vượt giới hạn 1,5 mW.

PASS 100% nghĩa là mọi đầu ra đều khớp kết quả kỳ vọng. Với mẫu có lỗi, nhóm dùng mô hình tham chiếu (Reference Model) vì khung 8 bit không có tail-bit nên có thể giải mã khác bản tin gốc.

## 1.2. Project Scope

Phạm vi của đồ án tập trung vào thiết kế hoàn chỉnh khối lõi số (digital core-only IP block) `viterbi_top` ở mức standard cell trên công nghệ SkyWater 130 nm. Nhóm thực hiện đầy đủ các công đoạn: đặc tả vi kiến trúc, xây dựng testbench tự kiểm mức đơn vị và mức hệ thống kèm đo độ phủ mã nguồn trên cả 5 tiêu chí, tổng hợp logic, đặt và đi dây (Place & Route), kiểm tra DRC/Connectivity và mô phỏng sau layout kèm SDF. Phạm vi đề tài chưa bao gồm việc tích hợp I/O Pad Ring và thực hiện LVS độc lập ở mức transistor.

Thiết kế dùng một miền xung nhịp duy nhất `clk` trong suốt quá trình từ kiến trúc ban đầu (Baseline) đến bản Tối ưu.

## 1.3. Report Organization

Các chương tiếp theo trình bày lần lượt các bước thiết kế ASIC.

* **Chương 2 (THEORETICAL BACKGROUND & ASIC DESIGN FLOW):** Trình bày cơ sở toán học mã tích chập ($K = 3, R = 1/2$), thuật toán giải mã Viterbi, quy ước thiết kế và bộ công cụ EDA trên SkyWater 130 nm.
* **Chương 3 (RTL ARCHITECTURE & DETAILED DESIGN):** Đặc tả kiến trúc tổng thể, các cổng tín hiệu, giản đồ thời gian và thiết kế chi tiết 5 khối của kiến trúc Baseline (73 bit thanh ghi RTL).
* **Chương 4 (FUNCTIONAL VERIFICATION):** Trình bày testbench tự kiểm, kết quả kiểm tra tĩnh, kiểm chứng từng khối và toàn hệ thống, waveform và độ phủ mã nguồn của Baseline.
* **Chương 5 (LOGIC SYNTHESIS & PPA OPTIMIZATION):** Trình bày ràng buộc SDC/MMMC, tổng hợp logic Baseline phát hiện điểm nghẽn PPA, tối ưu vi kiến trúc xuống 57 Flip-Flop, tái kiểm chứng và tổng hợp logic giữ phân cấp cho bản Tối ưu.
* **Chương 6 (PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION):** Triển khai quy trình P&R phân cấp 5 khối macro (Top-Down Partitioning) trên Cadence Innovus, kiểm tra DRC/Connectivity, mô phỏng sau layout kèm SDF, đánh giá PPA và phân tích các lỗi thiết kế đã khắc phục.
* **Chương 7 (CONCLUSION & FUTURE WORK):** Đánh giá các chỉ tiêu thiết kế, nêu hạn chế và hướng phát triển.
* **REFERENCES** liệt kê các tài liệu về thuật toán, kiến trúc và công cụ thiết kế.
