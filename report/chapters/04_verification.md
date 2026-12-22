# 4. FUNCTIONAL VERIFICATION

Toàn bộ các phép kiểm chứng từ phân tích tĩnh đến độ phủ mã nguồn trong Chương 4 được thực hiện trực tiếp trên **kiến trúc Baseline** đã thiết kế tại Chương 3.

## 4.1. Verification Approach

Quá trình kiểm chứng `viterbi_top` áp dụng **Directed Testbench** theo cơ chế tự kiểm (self-checking) bằng ngôn ngữ Verilog-2001 thuần, đối chiếu tự động đầu ra của DUT với dữ liệu chuẩn từ tệp `input.txt` và Reference Model. Kiến trúc testbench tổng thể được minh họa trong Hình 4.1.

![Kiến trúc Directed Testbench (self-checking)](../diagrams/fig_4_1_testbench.png)

**Hình 4.1.** Kiến trúc Directed Testbench (self-checking)

Chức năng các thành phần trong Hình 4.1:

* **Test Vectors:** Gồm tập 256 khung mã hóa sạch 16 bit theo thứ tự MSB-first trong `output.txt` đối chiếu với 256 bản tin gốc 8 bit trong `input.txt` (tên tệp đặt theo phía bộ mã hóa của đề bài), mở rộng thêm tập 34816 khung chèn lỗi 1–2 bit (`error_vectors.txt`) sinh toàn bộ tổ hợp lỗi có thể trên khung 16 bit.
* **Stimulus Driver:** Cấp xung nhịp, tín hiệu reset bất đồng bộ, xung `viterbi_enable` và khung `input_data[15:0]`, bảo đảm giữ ổn định đầu vào trong C1..C2 và tạo các trường hợp biên như kích hoạt lại khi đang bận, kích hoạt liên tiếp Initiation Interval (II = 11 chu kỳ), thay đổi `input_data` sau C2 và reset giữa pha giải mã.
* **Reference Model:** Mô hình tham chiếu giải mã Viterbi chính xác theo thuật toán đã đặc tả ($K = 3$, $R = 1/2$, khởi tạo `[0, 16, 16, 16]`, ưu tiên phá hòa nhánh nhỏ hơn ở cả `acsu` và `min_selector`) để xác định đầu ra kỳ vọng cho mọi mẫu có lỗi trên kênh truyền và trường hợp biên.
* **Output Monitor:** Theo dõi 2 cổng đầu ra của DUT, kiểm tra `output_done` lên mức 1 đúng 1 chu kỳ tại C11 (sau 9 chu kỳ kể từ cạnh lên lấy mẫu `viterbi_enable = 1`) và lấy mẫu `output_data[7:0]` tại cạnh lên cuối C11 (Frame Latency bằng 10 chu kỳ) để chuyển tới Scoreboard.
* **Scoreboard:** So sánh từng bit `output_data[7:0]` với kết quả kỳ vọng từ `input.txt` hoặc Reference Model, báo FAIL ngay khi phát hiện sai khác.
* **Code Coverage Collector:** Thu thập trực tiếp 5 tiêu chí độ phủ RTL trên thực thể (instance) `/tb_viterbi_top/dut` bằng Siemens QuestaSim 2021.2_1.

## 4.2. Test Cases & Expected Results

Danh sách 11 ca kiểm thử mức hệ thống (TC-01 tới TC-11) bao phủ giải mã khung không lỗi, sửa lỗi 1–2 bit trên kênh truyền, luật phá hòa <=, kiểm tra biên 5 bit PM, các trường hợp biên tín hiệu điều khiển và kiểm thử hồi quy (regression) tự động theo tệp vector được tổng hợp trong Bảng 4.1.

**Bảng 4.1.** Danh sách testcase kiểm chứng viterbi_top

| Mã ca kiểm thử | Kịch bản / Đầu vào | Tính năng kiểm chứng | Kết quả kỳ vọng / Tiêu chí đạt |
|---|---|---|---|
| TC-01 | `rstn = 0` khi khởi động<br>`rstn = 1` trước cuối C0 | Async reset, `ST_IDLE` | `output_done = 0`, `output_data = 8'h00`, `state = ST_IDLE`, `pm_sXX = 5'd0`, `hist_sXX = 8'h00` |
| TC-02 | Quét đủ 256 bản tin không lỗi (`8'h00..8'hFF`)<br>Mẫu tiêu biểu: `0x0000`, `0xEF52`, `0xDAAA` | Giải mã khung không lỗi (0 bit lỗi) | Khớp 256/256 (`0x00`, `0x9A`, `0xFF`), C11: `output_done = 1` (1 chu kỳ), cuối C11 chốt `output_data` |
| TC-03 | Lỗi 1 bit (đảo bit 11 của `0xEF52`)<br>`input_data = 16'hE752` | Sửa lỗi 1 bit trên kênh truyền | `output_data = 8'h9A`, `best = 2'b01` ($S_{01}$), C11: `output_done = 1` |
| TC-04 | Lỗi 2 bit không liền kề (đảo bit 11, 6)<br>`input_data = 16'hE712` | Sửa lỗi 2 bit trên lưới trellis | `output_data = 8'h9A`, `best = 2'b01` ($S_{01}$), C11: `output_done = 1` |
| TC-05 | `input_data = 16'h0001`<br>`input_data = 16'hFFFF` | Luật tie-breaking <= (`acsu` nhánh A, `min_selector`) | `0x0001` -> `8'h00` (ưu tiên $S_{00}$)<br>`0xFFFF` -> `8'h92` (khớp luật <=) |
| TC-06 | Kiểm tra biên 5 bit PM<br>`input_data = 16'hEF52`, `16'hFFFF`, `16'h0000` | Khởi tạo PM = 16, không tràn 5 bit | $t_1$: max(PM) = 17, $t_2$: tổng trước `CMP` = 19 <= 31, không tràn 5 bit không dấu |
| TC-07 | Đang giải mã `0xEF52`<br>C6: `viterbi_enable = 1`, `input_data = 16'hAAAA` | Bỏ qua kích hoạt khi đang ở `ST_LOAD` / `ST_DECODE` | Bỏ qua xung kích hoạt tại C6, C11: `output_done = 1`, `output_data = 8'h9A` |
| TC-08 | C11 (`ST_DONE`): giữ/bật `viterbi_enable = 1`<br>C12 (`ST_IDLE`): bật `viterbi_enable = 1` | Initiation Interval tối thiểu 11 chu kỳ | C11: bỏ qua kích hoạt, cuối C11 về `ST_IDLE`, khung mới nhận từ C12, hoàn tất ở C22 |
| TC-09 | Cuối C2: chốt `input_data = 16'hEF52`<br>C3..C10: đổi `input_data = 16'hAAAA` | Giữ ổn định dữ liệu trong `in_shift_reg[15:0]` | Không ảnh hưởng bởi `input_data` sau C2, C11: `output_data = 8'h9A` |
| TC-10 | C6 (`ST_DECODE`) hoặc `ST_LOAD`: đặt `rstn = 0`<br>Sau đó `rstn = 1` và chạy khung mới | Async reset giữa khung và phục hồi | Khi `rstn = 0`: `output_done = 0`, `output_data = 8'h00`; sau khi kết thúc reset, khung mới giải mã đúng |
| TC-11 | Chạy kiểm thử hồi quy (regression) tự động `output.txt` / `input.txt` và 34816 vector lỗi | Kiểm chứng toàn bộ bộ vector kiểm thử | PASS 100% so với kết quả tham chiếu chuẩn, 0 sai khác |

*Quy ước tệp vector kiểm thử:* Mỗi dòng trong `output.txt` chứa một khung mã hóa 16 bit, mỗi dòng tương ứng trong `input.txt` chứa bản tin 8 bit kỳ vọng. Testbench chỉ báo PASS khi tỷ lệ khớp trên `output_data[7:0]` tại cạnh lên cuối chu kỳ `output_done = 1` đạt 100% (0 lỗi trên tất cả khung).

## 4.3. Static Lint & Latch-Free Verification

Trước khi mô phỏng, mã RTL của cả 6 module thuộc kiến trúc Baseline được kiểm tra tĩnh bằng Verilator 5.032 theo chuẩn IEEE 1364-2001 (`-Wall`) và tổng hợp sớm bằng Yosys 0.52 để xác nhận không tồn tại phần tử nhớ không mong muốn (`$dlatch*` / `$adlatch*`). Kết quả được tổng hợp trong Bảng 4.2.

**Bảng 4.2.** Kết quả kiểm tra tĩnh và tổng hợp sớm (0 latch) của Baseline

| Cổng kiểm tra | Công cụ | Kết quả đạt được | Thống kê tài nguyên RTL và mức cổng sau tổng hợp sớm |
|---|---|---|---|
| Cổng 1: Static Lint (Verilog-2001 -Wall) | Verilator 5.032 | **0 Error, 0 Warning** | 6 module phân cấp hợp lệ (`bmu`, `acsu`, `smu_re`, `min_selector`, `fsm_controller`, `viterbi_top`) |
| Cổng 2: Latch Check (`proc; opt; check`) | Yosys 0.52 | **0 Latch** (`$dlatch*` = 0, `$adlatch*` = 0) | Khai báo RTL: 73 bit thanh ghi |
| Cổng 2: Early Synthesis (`synth -top viterbi_top`) | Yosys 0.52 | Đạt (0 lỗi) | **519 cell**, gồm **67 Flip-Flop** (65 DFFE + 2 DFF) và 452 cổng tổ hợp/MUX |

*Giải thích chênh lệch 73 bit RTL so với 67 Flip-Flop tổng hợp sớm:* Trong khối `smu_re` của kiến trúc Baseline, Yosys loại bỏ 4 bit luôn bằng 0 (`hist_s00[0]`, `hist_s01[0]`, `hist_s00[1]`, `hist_s10[1]`) và gộp 2 cặp Flip-Flop có hành vi tương đương (`hist_s10[0] = hist_s11[0]` và `hist_s01[1] = hist_s11[1]`), qua đó giảm số phần tử lưu trữ của SMU từ 32 xuống 26 Flip-Flop và tổng số Flip-Flop toàn thiết kế từ 73 xuống 67.

## 4.4. Unit-Level Verification

Mỗi khối con (`fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`) đều được xây dựng testbench tự kiểm riêng để xác minh độc lập toàn bộ Bảng chân lý, quy tắc ưu tiên tín hiệu điều khiển, phép cộng/so sánh và các tổ hợp phá hòa trước khi ghép nối lên `viterbi_top`. Kết quả chạy mô phỏng được tổng hợp trong Bảng 4.3.

**Bảng 4.3.** Tổng hợp kết quả kiểm chứng mức đơn vị (5 khối Baseline)

| Testbench / Khối kiểm tra | Phạm vi kịch bản kiểm chứng | Số ca kiểm tra | Số PASS | Số FAIL |
|---|---|---:|---:|---:|
| `bmu` | `rx_pair[1:0]` $\in \lbrace 00..11 \rbrace$; kiểm tra `bm_00..11`, `s` | 4 | **4** | **0** |
| `acsu` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52`, phủ đủ 3 nhánh <, ==, > trên cả 4 nút ACS | 37 | **37** | **0** |
| `smu_re` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52` (`[98,9A,99,9B]`), `surv_dec` $\in \lbrace 4'\text{h}0..4'\text{hF} \rbrace$ | 30 | **30** | **0** |
| `min_selector` | 4 ca duy nhất, 10 ca hòa 2/3/4 nhánh, lưới $4^4 = 256$ mẫu trên $\lbrace 0, 1, 16, 31 \rbrace$ kiểm tra thứ tự ưu tiên phá hòa $S_{00}, S_{01}, S_{10}, S_{11}$ | 270 | **270** | **0** |
| `fsm_controller` | `rstn = 0`, giữ `ST_IDLE`, C0..C12, bỏ qua `viterbi_enable` khi bận, II = 11, reset giữa `ST_DECODE` | 30 | **30** | **0** |
| **Tổng mức đơn vị** | **Cả 5 khối con** | **371** | **371** | **0** |

Dạng sóng mô phỏng thực tế trên Siemens QuestaSim 2021.2_1 của cả 5 khối con thuộc kiến trúc Baseline gồm `fsm_controller` (Hình 4.2), `bmu` (Hình 4.3), `acsu` (Hình 4.4), `smu_re` (Hình 4.5) và `min_selector` (Hình 4.6).

![Waveform mô phỏng khối fsm_controller trên QuestaSim](../diagrams/fig_4_2_wave_fsm.png)

**Hình 4.2.** Waveform mô phỏng khối fsm_controller trên QuestaSim

Theo Hình 4.2, `fsm_controller` chuyển trạng thái đúng trình tự `ST_IDLE -> ST_LOAD -> ST_DECODE (0..7) -> ST_DONE -> ST_IDLE`, dịch trái `in_shift_reg` từ `0xEF52` để xuất lần lượt `rx_pair` (`11, 10, 11, 11, 01, 01, 00, 10`), bỏ qua xung `viterbi_enable` tại `90–100 ns` và phát `output_done = 1` trong 1 chu kỳ (`135–145 ns`).

![Waveform mô phỏng khối bmu trên QuestaSim](../diagrams/fig_4_3_wave_bmu.png)

**Hình 4.3.** Waveform mô phỏng khối bmu trên QuestaSim

Theo Hình 4.3, cả 4 tổ hợp `rx_pair` (`00, 01, 10, 11`) lần lượt cho bit dùng chung `s = [0, 1, 1, 0]` và 4 giá trị `[bm_00, bm_01, bm_10, bm_11]` là `[0,1,1,2]`, `[1,0,2,1]`, `[1,2,0,1]` và `[2,1,1,0]`, khớp Bảng 3.12.

![Waveform mô phỏng khối acsu trên QuestaSim](../diagrams/fig_4_4_wave_acsu.png)

**Hình 4.4.** Waveform mô phỏng khối acsu trên QuestaSim

Theo Hình 4.4, `acsu` nạp `[0, 16, 16, 16]` khi `init = 1` (`15 ns`), giữ nguyên giá trị khi `en = 0`, đi qua trạng thái trung gian 5 bit `[2, 17, 0, 17]` và kết thúc 8 bước `0xEF52` tại `[3, 0, 3, 2]` (`106 ns`).

![Waveform mô phỏng khối smu_re trên QuestaSim](../diagrams/fig_4_5_wave_smu.png)

**Hình 4.5.** Waveform mô phỏng khối smu_re trên QuestaSim

Theo Hình 4.5, `smu_re` xóa 4 thanh ghi về `8'h00` khi `init = 1`, sau 8 bước dịch trái và chọn nhánh theo `surv_dec` đạt đúng `[98, 9A, 99, 9B]` tại `96 ns` và giữ nguyên giá trị khi `en = 0`.

![Waveform mô phỏng khối min_selector trên QuestaSim](../diagrams/fig_4_6_wave_min_selector.png)

**Hình 4.6.** Waveform mô phỏng khối min_selector trên QuestaSim

Theo Hình 4.6, trong 14 ca kiểm tra đầu tiên (`0–14 ns`), `min_selector` chọn đúng `best` và `output_data` cho 4 ca PM nhỏ nhất duy nhất (`0xA0, 0xB1, 0xC2, 0xD3`) và 10 ca hòa 2, 3, 4 nhánh theo thứ tự ưu tiên $S_{00}, S_{01}, S_{10}, S_{11}$.

## 4.5. System-Level Verification & Waveform Comparison

Kiểm chứng mức hệ thống trên `viterbi_top` thực hiện đồng thời trên cả Verilator 5.032 và QuestaSim 2021.2_1. Tổng hợp kết quả qua 4 nhóm kiểm thử được trình bày trong Bảng 4.4.

**Bảng 4.4.** Tổng hợp kết quả kiểm chứng mức hệ thống (Baseline)

| Nhóm kiểm thử | Mô tả bộ vector & kịch bản | Kết quả (PASS / Tổng) | Tỷ lệ khôi phục bản tin gốc (nếu có) | Kết luận |
|---|---|---:|---:|---|
| Nhóm 1 (`16'hEF52`) | Đối chiếu từng chu kỳ C0..C12 (`state`, `step_cnt`, `init`, `en`, `rx_pair`, `surv_dec`, pm, hist, `output_data`, `output_done`) | **13 / 13** | 100,00% (`8'h9A`) | Đạt |
| Nhóm 2 (Sạch 0 lỗi) | Toàn bộ 256 khung mã hóa sạch từ `8'h00..8'hFF` | **256 / 256** | 100,00% | Đạt |
| Nhóm 3 (Lỗi 1 bit) | Toàn bộ $256 \times 16 = 4096$ mẫu đảo 1 bit trên 16 vị trí | **4096 / 4096** | 3840 / 4096 (**93,75%**) | Đạt |
| Nhóm 3 (Lỗi 2 bit) | Toàn bộ $256 \times \binom{16}{2} = 30720$ mẫu đảo 2 bit | **30720 / 30720** | 22784 / 30720 (**74,17%**) | Đạt |
| Nhóm 4 (Biên & Tie) | Reset giữa `ST_DECODE`, reset giữa `ST_LOAD`, `viterbi_enable` khi bận, giữ `viterbi_enable = 1` liên tục, 2 khung II = 11, phá hòa `16'hFFFF -> 8'h92` | **6 / 6** | - | Đạt |
| **Tổng kết (4 nhóm)** | **Toàn bộ 13 + 256 + 34816 + 6 lượt kiểm tra** | **35091 / 35091** (0 FAIL) | - | **Đạt (100%)** |

Phân tích nguyên nhân tỷ lệ khôi phục bản tin gốc (93,75% với lỗi 1 bit và 74,17% với lỗi 2 bit):

* **Khớp 100% bộ giải mã ML chuẩn:** Đầu ra của DUT khớp **100,00% (34816 / 34816)** với kết quả giải mã Viterbi chuẩn theo tiêu chí giải mã hợp lý cực đại (Maximum Likelihood, ML) dựa trên khoảng cách Hamming.
* **Nguyên nhân tỷ lệ khôi phục 93,75% ở lỗi 1 bit (không có tail-bit):** Khung 16 bit đầu vào không sử dụng bit đệm kết thúc (*tail-bit*) để đưa bộ mã hóa về trạng thái $S_{00}$ ở bước cuối $t_8$. Khi bit lỗi duy nhất xảy ra tại cặp bit cuối (`bit[1:0]`, xác suất 2/16), nếu bit bản tin cuối bằng 1 (trạng thái đúng là $S_{10}$ hoặc $S_{11}$, xảy ra ở 128/256 bản tin), đường đi sai tới trạng thái có chỉ số nhỏ hơn ($S_{00}$ hoặc $S_{01}$) có cùng khoảng cách Hamming bằng 1 nên được luật phá hòa tại `min_selector` chọn thay thế; do đó xác suất không khôi phục đúng bản tin gốc là $(2/16) \times (128/256) = 256/4096$ (6,25%), tương ứng tỷ lệ khôi phục 93,75%.
* **Xác nhận kích hoạt luật phá hòa <=:** Trong tập 34816 mẫu lỗi, 33536 mẫu có hòa điểm ở ít nhất một nút ACS hoặc tại `min_selector` (Any-tie) và 10752 mẫu hòa điểm tại `min_selector` (Min-tie). Tất cả đều khớp 100% với Reference Model (33536 / 33536 và 10752 / 10752, 0 FAIL), chứng minh mạch tuân thủ đúng luật ưu tiên trạng thái nhỏ hơn; tỷ lệ khôi phục lại bản tin gốc trước khi chèn lỗi của hai tập con này lần lượt là 26368 / 33536 (78,63%) và 4608 / 10752 (42,86%).

Hình 4.7 đặt song song **timing diagram theo specification** (WaveDrom) và **ảnh mô phỏng RTL trên Siemens QuestaSim 2021.2_1** cho khung mẫu `16'hEF52 -> 8'h9A`.

![Đối chiếu timing diagram theo specification và ảnh mô phỏng QuestaSim](../diagrams/fig_4_7_wave_compare.png)

**Hình 4.7.** Đối chiếu timing diagram theo specification và mô phỏng QuestaSim

Theo Hình 4.7, mọi điểm chuyển trạng thái `ST_IDLE -> ST_LOAD -> ST_DECODE (0..7) -> ST_DONE -> ST_IDLE`, việc bỏ qua yêu cầu kích hoạt thử nghiệm kèm `0xAAAA` tại C6, xung `output_done = 1` tại C11 và kết quả `0x9A` đều trùng khớp đến từng chu kỳ.

Các ca lỗi 1–2 bit và phá hòa (`TC-03`, `TC-04`, `TC-05`) được minh họa trên Hình 4.8, còn các ca biên điều khiển (`TC-08` và `TC-10`) được minh họa trên Hình 4.9.

![Waveform các ca lỗi 1-2 bit và phá hòa trên QuestaSim](../diagrams/fig_4_8_wave_err_tie.png)

**Hình 4.8.** Waveform các ca lỗi 1–2 bit và phá hòa trên QuestaSim

Theo Hình 4.8, cả hai mẫu lỗi `16'hE752` (lỗi 1 bit, PM cuối `[4, 1, 4, 3]`) và `16'hE712` (lỗi 2 bit, PM cuối `[4, 2, 4, 3]`) đều khôi phục đúng `0x9A`; hai mẫu hòa điểm `16'h0001` (PM cuối `[1, 3, 1, 2]`, hòa 2 trạng thái $S_{00}$ và $S_{10}$) và `16'hFFFF` (PM cuối `[4, 3, 3, 3]`, hòa 3 nhánh) lần lượt chọn `0x00` ($S_{00}$) và `0x92` ($S_{01}$) đúng luật phá hòa.

![Waveform các ca biên II = 11 và reset trên QuestaSim](../diagrams/fig_4_9_wave_corners.png)

**Hình 4.9.** Waveform các ca biên II = 11 và reset trên QuestaSim

Theo Hình 4.9, khi giữ `viterbi_enable = 1` liên tục qua C11 và C12, khung `16'hEF52` kết thúc ở `600 ns` (`0x9A`) và khung `16'hDAAA` hoàn tất đúng 11 chu kỳ sau đó tại `710 ns` (`0xFF`). Khi hạ `rstn = 0` giữa pha `ST_DECODE` tại `778 ns`, `fsm_state` lập tức về `ST_IDLE`, `step_cnt = 0`, `output_data = 0x00`, `output_done = 0`, và khung khôi phục kế tiếp (`16'hEF52`) giải mã đúng `0x9A` tại `900 ns`.

Ảnh chụp terminal chạy kiểm tra mức hệ thống trên Verilator 5.032 được trình bày trong Hình 4.10.

![Ảnh chụp terminal chạy mô phỏng mức hệ thống trên Verilator 5.032](../diagrams/fig_4_10_verilator_term.png)

**Hình 4.10.** Kết quả mô phỏng mức hệ thống kiến trúc Baseline trên Verilator

## 4.6. Code Coverage Results

Độ phủ mã nguồn được đo trực tiếp bằng Siemens QuestaSim 2021.2_1 trên thực thể DUT `/tb_viterbi_top/dut`. Kết quả của kiến trúc Baseline đạt **100,00% (143 / 143 bin)** trên toàn bộ các hạng mục phát sinh bin (Statements, Branches, Expressions, FSM States và FSM Transitions; riêng hạng mục Conditions có 0 bin do toàn bộ điều kiện rẽ nhánh trong RTL là điều kiện đơn, không có biểu thức logic ghép), được minh họa trên báo cáo HTML của QuestaSim trong Hình 4.11 và thống kê chi tiết theo từng module trong Bảng 4.5.

![Báo cáo Code Coverage 100% của Baseline trên QuestaSim](../diagrams/fig_4_11_cov_baseline.png)

**Hình 4.11.** Báo cáo Code Coverage của kiến trúc Baseline trên QuestaSim

**Bảng 4.5.** Tổng hợp Code Coverage theo từng module của Baseline

| Module (Instance) | Statements | Branches | Conditions | Expressions | FSM States | FSM Transitions | Độ phủ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fsm_controller` (`u_fsm`) | 24 / 24 | 15 / 15 | - | 4 / 4 | 4 / 4 | 6 / 6 | **100,00%** |
| `bmu` (`u_bmu`) | 5 / 5 | - | - | 2 / 2 | - | - | **100,00%** |
| `acsu` (`u_acsu`) | 29 / 29 | 12 / 12 | - | 4 / 4 | - | - | **100,00%** |
| `smu_re` (`u_smu`) | 17 / 17 | 12 / 12 | - | - | - | - | **100,00%** |
| `min_selector` (`u_min_sel`) | 3 / 3 | 6 / 6 | - | - | - | - | **100,00%** |
| **Tổng (`viterbi_top`)** | **78 / 78** | **45 / 45** | **- (0 bin)** | **10 / 10** | **4 / 4** | **6 / 6** | **100,00% (143/143)** |
