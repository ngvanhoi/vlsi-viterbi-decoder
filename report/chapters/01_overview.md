# 1. PROJECT OVERVIEW

## 1.1. Problem Statement and Design Objectives

Trong truyền thông không dây và liên lạc vệ tinh, nhiễu có thể làm đảo một số bit trên kênh truyền. Với phương pháp hard-decision, bộ giải mã Viterbi chọn bản tin có từ mã khác khung nhận ở ít vị trí bit nhất [3].

`viterbi_top` giải mã một khung 16 bit để khôi phục bản tin 8 bit. Bộ giải mã sử dụng mã tích chập có độ dài ràng buộc $K = 3$, tỷ lệ mã $R = 1/2$ và hai đa thức sinh $G_1(x) = x^2 + x + 1$, $G_2(x) = x^2 + 1$.

Trên trellis 4 trạng thái, bộ giải mã so sánh từng cặp bit nhận được với nhãn của các nhánh. Đường có tổng khoảng cách Hamming nhỏ nhất xác định bản tin đầu ra.

Sơ đồ khối của `viterbi_top` cùng 6 cổng tín hiệu cố định được trình bày trong Hình 1.1.

![Sơ đồ khối của viterbi_top](../diagrams/fig_1_1_top_black_box.png)

**Hình 1.1.** Sơ đồ khối của viterbi_top

Ở trạng thái `ST_IDLE`, `viterbi_top` nhận yêu cầu khi `viterbi_enable = 1`. Tại cạnh lên của `clk` kết thúc `ST_LOAD`, `fsm_controller` chốt cả 16 bit của `input_data`. Trong tám chu kỳ `ST_DECODE`, khối này lần lượt đưa từng cặp bit tới `bmu` theo thứ tự MSB-first, từ `input_data[15:14]` đến `input_data[1:0]`.

Sau tám bước giải mã, `output_done` lên mức 1 trong một chu kỳ (C11 trên Hình 3.2). Phía nhận chốt `output_data` tại cạnh lên của `clk` kết thúc chu kỳ này.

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

PASS 100% nghĩa là mọi kết quả đều khớp với giá trị kỳ vọng. Với khung nhận có lỗi, testbench so sánh đầu ra của DUT với mô hình tham chiếu (Reference Model). Do bản tin 8 bit không có tail-bit, kết quả giải mã có thể khác bản tin gốc. Nhóm thống kê riêng tỷ lệ khôi phục đúng bản tin.

## 1.2. Project Scope

Nhóm thiết kế `viterbi_top` ở mức standard cell trên công nghệ SkyWater 130 nm. Sau khi xác định kiến trúc RTL, nhóm xây dựng testbench tự kiểm cho từng khối và toàn hệ thống, đồng thời đo Code Coverage theo 5 tiêu chí. Các bước tiếp theo gồm tổng hợp logic, Place & Route, kiểm tra DRC và kết nối, mô phỏng sau layout với SDF và xuất GDSII. Phạm vi thiết kế giới hạn ở lõi số, chưa bao gồm I/O Pad Ring và kiểm tra LVS độc lập ở mức transistor.

Thiết kế dùng một miền xung nhịp duy nhất `clk` trong suốt quá trình từ kiến trúc ban đầu (Baseline) đến bản Tối ưu.

## 1.3. Report Organization

Các chương tiếp theo trình bày lần lượt các bước thiết kế ASIC.

* **Chương 2 (THEORETICAL BACKGROUND AND ASIC DESIGN FLOW):** Trình bày cơ sở toán học mã tích chập ($K = 3, R = 1/2$), thuật toán giải mã Viterbi, quy ước thiết kế và bộ công cụ EDA trên SkyWater 130 nm.
* **Chương 3 (RTL ARCHITECTURE AND DETAILED DESIGN):** Đặc tả kiến trúc tổng thể, các cổng tín hiệu, giản đồ thời gian và thiết kế chi tiết 5 khối của kiến trúc Baseline (73 bit thanh ghi RTL).
* **Chương 4 (FUNCTIONAL VERIFICATION):** Trình bày testbench tự kiểm, kết quả kiểm tra tĩnh, kiểm chứng từng khối và toàn hệ thống, waveform và độ phủ mã nguồn của Baseline.
* **Chương 5 (LOGIC SYNTHESIS AND PPA OPTIMIZATION):** Trình bày các ràng buộc SDC/MMMC và phân tích kết quả PPA của bản Baseline. Từ đó, nhóm tối ưu kiến trúc, kiểm chứng lại RTL và tổng hợp logic giữ phân cấp cho bản Tối ưu.
* **Chương 6 (PHYSICAL DESIGN, SIGN-OFF AND PPA EVALUATION):** Triển khai quy trình P&R phân cấp 5 khối macro (Top-Down Partitioning) trên Cadence Innovus, kiểm tra DRC/Connectivity, mô phỏng sau layout kèm SDF, đánh giá PPA và phân tích các lỗi thiết kế đã khắc phục.
* **Chương 7 (CONCLUSION AND FUTURE WORK):** Đánh giá các chỉ tiêu thiết kế, nêu hạn chế và hướng phát triển.
* **REFERENCES** liệt kê các tài liệu về thuật toán, kiến trúc và công cụ thiết kế.
