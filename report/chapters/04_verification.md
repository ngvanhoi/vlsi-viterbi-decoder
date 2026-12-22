# 4. FUNCTIONAL VERIFICATION

Toàn bộ các phép kiểm chứng từ phân tích tĩnh đến độ phủ mã nguồn trong Chương 4 được thực hiện trực tiếp trên **kiến trúc Baseline** đã thiết kế tại Chương 3.

## 4.1. Verification Approach

Quá trình kiểm chứng `viterbi_top` áp dụng **Directed Testbench** theo cơ chế tự kiểm (self-checking) bằng ngôn ngữ Verilog-2001 thuần, đối chiếu tự động đầu ra của DUT với dữ liệu chuẩn từ tệp `input.txt` và Reference Model. Kiến trúc testbench tổng thể được minh họa trong Hình 4.1.

![Kiến trúc Directed Testbench (self-checking)](../diagrams/fig_4_1_testbench.png)

**Hình 4.1.** Kiến trúc Directed Testbench (self-checking)

Chức năng các thành phần trong Hình 4.1:

* **Test Vectors.** Tên tệp theo phía bộ mã hóa nên `output.txt` cung cấp 256 khung 16 bit cho DUT, còn `input.txt` chứa các bản tin kỳ vọng 8 bit. Mỗi khung có 16 cách đảo một bit và $C_{16}^{2} = 16 \times 15 / 2 = 120$ cách đảo hai bit khác nhau. Với 256 khung, nhóm tạo $256 \times 16 = 4096$ mẫu lỗi 1 bit và $256 \times 120 = 30720$ mẫu lỗi 2 bit, tổng cộng 34816 mẫu.
* **Stimulus Driver:** Cấp xung nhịp, tín hiệu reset bất đồng bộ, xung `viterbi_enable` và khung `input_data[15:0]`, bảo đảm giữ ổn định đầu vào trong C1..C2 và tạo các trường hợp biên như kích hoạt lại khi đang bận, kích hoạt liên tiếp Initiation Interval (II = 11 chu kỳ), thay đổi `input_data` sau C2 và reset giữa pha giải mã.
* **Reference Model:** Mô hình tham chiếu giải mã Viterbi chính xác theo thuật toán đã đặc tả ($K = 3$, $R = 1/2$, khởi tạo `[0, 16, 16, 16]`, ưu tiên phá hòa nhánh nhỏ hơn ở cả `acsu` và `min_selector`) để xác định đầu ra kỳ vọng cho mọi mẫu có lỗi trên kênh truyền và trường hợp biên.
* **Output Monitor.** Testbench RTL dùng chu kỳ `clk` 10 ns (100 MHz), còn ràng buộc SDC và mô phỏng GLS ở Chương 5–6 dùng 5,0 ns (200 MHz). Trong mô phỏng RTL không trễ, bộ giám sát kiểm tra `output_done` và `output_data` tại C11 sau `negedge clk` 4 ns (`#4`), tức 1 ns trước cạnh lên chốt dữ liệu.
* **Scoreboard:** So sánh từng bit `output_data[7:0]` với kết quả kỳ vọng từ `input.txt` hoặc Reference Model, báo FAIL ngay khi phát hiện sai khác.
* **Code Coverage Collector:** Thu thập trực tiếp 5 tiêu chí độ phủ RTL trên thực thể (instance) `dut` bằng Siemens QuestaSim 2021.2_1.

## 4.2. Test Cases & Expected Results

Bảng 4.1 tổng hợp 11 kịch bản kiểm thử mức hệ thống (TC-01 đến TC-11). Nhóm kiểm tra khả năng giải mã khung không lỗi, sửa lỗi 1–2 bit, quy tắc phá hòa `<=`, giới hạn 5 bit của PM và các trường hợp biên của tín hiệu điều khiển. Testbench cũng hỗ trợ kiểm thử hồi quy tự động theo tệp vector.

**Bảng 4.1.** Danh sách testcase kiểm chứng viterbi_top

| Mã TC | Kịch bản / Đầu vào | Tính năng kiểm chứng | Kết quả kỳ vọng / Tiêu chí đạt |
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
| TC-11 | Chạy kiểm thử hồi quy (regression) tự động `output.txt` / `input.txt` và 34816 vector lỗi | Kiểm chứng trên toàn bộ tập vector kiểm thử | PASS 100% so với kết quả tham chiếu chuẩn, 0 sai khác |

Trong Bảng 4.4, Nhóm 1 theo dõi TC-01, TC-06, TC-07 và TC-09 trên khung mẫu, Nhóm 2 kiểm tra TC-02, Nhóm 3 bao gồm TC-03 đến TC-05 và Nhóm 4 kiểm tra TC-05, TC-07, TC-08 và TC-10. TC-11 chạy hồi quy theo tệp cho Nhóm 2 và 3.

## 4.3. Static Lint & Latch-Free Verification

Trước khi mô phỏng, mã RTL của cả 6 module thuộc kiến trúc Baseline được kiểm tra tĩnh bằng Verilator 5.032 theo chuẩn IEEE 1364-2001 (`-Wall`) và tổng hợp sớm bằng Yosys 0.52 để xác nhận không tồn tại phần tử nhớ không mong muốn (`$dlatch*` / `$adlatch*`). Kết quả được tổng hợp trong Bảng 4.2.

**Bảng 4.2.** Kết quả kiểm tra tĩnh và tổng hợp sớm (0 latch) của Baseline

| Cổng kiểm tra | Công cụ | Kết quả đạt được | Thống kê tài nguyên RTL và mức cổng sau tổng hợp sớm |
|---|---|---|---|
| Cổng 1: Static Lint (Verilog-2001 -Wall) | Verilator 5.032 | **0 Error, 0 Warning** | 6 module phân cấp hợp lệ (`bmu`, `acsu`, `smu_re`, `min_selector`, `fsm_controller`, `viterbi_top`) |
| Cổng 2: Latch Check (`proc; opt; check`) | Yosys 0.52 | **0 Latch** (`$dlatch*` = 0, `$adlatch*` = 0) | Khai báo RTL: 73 bit thanh ghi |
| Cổng 2: Early Synthesis (`synth -top viterbi_top`) | Yosys 0.52 | Đạt (0 lỗi) | **519 cell**, gồm **67 Flip-Flop** (65 DFFE + 2 DFF) và 452 cổng tổ hợp/MUX |

**Giải thích chênh lệch 73 bit RTL so với 67 Flip-Flop tổng hợp sớm:** Trong khối `smu_re` của kiến trúc Baseline, Yosys loại bỏ 4 bit luôn bằng 0 (`hist_s00[0]`, `hist_s01[0]`, `hist_s00[1]`, `hist_s10[1]`) và gộp 2 cặp Flip-Flop có hành vi tương đương (`hist_s10[0] = hist_s11[0]` và `hist_s01[1] = hist_s11[1]`). Nhờ đó, số phần tử lưu trữ của SMU giảm từ 32 xuống 26 Flip-Flop và tổng số Flip-Flop toàn thiết kế từ 73 xuống 67.

Latch ngoài dự kiến có thể truyền dữ liệu trong cả khoảng mở, làm thay đổi hành vi cập nhật theo cạnh và gây khó khăn cho STA. Hai FF dùng chung ở bit `[0]` và `[1]` vẫn phải lưu giá trị 0 khi reset hoặc `init` trước khi nhận giá trị 1. Chương 5 suy ra trực tiếp hai bit thấp từ trạng thái, giảm `smu_re` từ 26 xuống 24 FF.

## 4.4. Unit-Level Verification

Nhóm viết testbench tự kiểm riêng cho từng khối trước khi tích hợp vào `viterbi_top`. Tùy chức năng của khối, testbench kiểm tra bảng chân lý, thứ tự ưu tiên của tín hiệu điều khiển, phép cộng, phép so sánh và quy tắc phá hòa. Bảng 4.3 tổng hợp kết quả mô phỏng.

**Bảng 4.3.** Tổng hợp kết quả kiểm chứng mức đơn vị (5 khối Baseline)

| Testbench / Khối kiểm tra | Phạm vi kịch bản kiểm chứng | Số lượt | Số PASS | Số FAIL |
|---|---|---:|---:|---:|
| `bmu` | `rx_pair[1:0]` $\in \lbrace 00, 01, 10, 11 \rbrace$; kiểm tra `bm_00..11`, `s` | 4 | **4** | **0** |
| `acsu` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52`, phủ đủ 3 nhánh <, ==, > trên cả 4 nút ACS | 37 | **37** | **0** |
| `smu_re` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52` (`[98,9A,99,9B]`), `surv_dec` $\in \lbrace \text{4'h0}, \ldots, \text{4'hF} \rbrace$ | 30 | **30** | **0** |
| `min_selector` | 4 mẫu có một nhánh đạt PM nhỏ nhất, 10 mẫu hòa 2/3/4 nhánh, lưới $4^4 = 256$ mẫu trên $\lbrace 0, 1, 16, 31 \rbrace$ kiểm tra thứ tự ưu tiên phá hòa $S_{00}, S_{01}, S_{10}, S_{11}$ | 270 | **270** | **0** |
| `fsm_controller` | `rstn = 0`, giữ `ST_IDLE`, C0..C12, bỏ qua `viterbi_enable` khi bận, II = 11, reset giữa `ST_DECODE` | 30 | **30** | **0** |
| **Tổng mức đơn vị** | **5 khối** | **371** | **371** | **0** |

Nhóm mô phỏng 5 khối của bản Baseline trên Siemens QuestaSim 2021.2_1. Các waveform tương ứng với `fsm_controller` (Hình 4.2), `bmu` (Hình 4.3), `acsu` (Hình 4.4), `smu_re` (Hình 4.5) và `min_selector` (Hình 4.6).

Testbench của các khối tuần tự dùng clock có chu kỳ 10 ns. Với `bmu`, testbench giữ mỗi cặp bit đầu vào trong 1 ns (Hình 4.3).

![Waveform mô phỏng khối fsm_controller trên QuestaSim](../diagrams/fig_4_2_wave_fsm.png)

**Hình 4.2.** Waveform mô phỏng khối fsm_controller trên QuestaSim

Theo Hình 4.2, `fsm_controller` chuyển trạng thái đúng trình tự `ST_IDLE -> ST_LOAD -> ST_DECODE (0..7) -> ST_DONE -> ST_IDLE`, dịch trái `in_shift_reg` từ `0xEF52` để xuất lần lượt `rx_pair` (`11, 10, 11, 11, 01, 01, 00, 10`), bỏ qua xung `viterbi_enable` tại `90–100 ns` và phát `output_done = 1` trong 1 chu kỳ (`135–145 ns`).

![Waveform mô phỏng khối bmu trên QuestaSim](../diagrams/fig_4_3_wave_bmu.png)

**Hình 4.3.** Waveform mô phỏng khối bmu trên QuestaSim

Theo Hình 4.3, cả 4 tổ hợp `rx_pair` (`00, 01, 10, 11`) lần lượt cho bit dùng chung `s = [0, 1, 1, 0]` và 4 giá trị `[bm_00, bm_01, bm_10, bm_11]` là `[0,1,1,2]`, `[1,0,2,1]`, `[1,2,0,1]` và `[2,1,1,0]`, khớp Bảng 3.12.

![Waveform mô phỏng khối acsu trên QuestaSim](../diagrams/fig_4_4_wave_acsu.png)

**Hình 4.4.** Waveform mô phỏng khối acsu trên QuestaSim

Tại 15 ns, `acsu` nạp `[0, 16, 16, 16]` khi `init = 1` và giữ nguyên giá trị khi `en = 0`. Trong quá trình giải mã `0xEF52`, các thanh ghi PM 5 bit đi qua trạng thái `[2, 17, 0, 17]` và đạt `[3, 0, 3, 2]` sau 8 bước tại 106 ns (Hình 4.4).

![Waveform mô phỏng khối smu_re trên QuestaSim](../diagrams/fig_4_5_wave_smu.png)

**Hình 4.5.** Waveform mô phỏng khối smu_re trên QuestaSim

Hình 4.5 cho thấy `smu_re` xóa 4 thanh ghi về `8'h00` khi `init = 1`, sau 8 bước dịch trái và chọn nhánh theo `surv_dec` đạt đúng `[98, 9A, 99, 9B]` tại `96 ns` và giữ nguyên giá trị khi `en = 0`.

![Waveform mô phỏng khối min_selector trên QuestaSim](../diagrams/fig_4_6_wave_min_selector.png)

**Hình 4.6.** Waveform mô phỏng khối min_selector trên QuestaSim

Trong 14 mẫu đầu tiên (0–14 ns), `min_selector` chọn đúng `best` và `output_data` (Hình 4.6). Bốn mẫu có một nhánh đạt PM nhỏ nhất cho kết quả lần lượt là `0xA0, 0xB1, 0xC2, 0xD3`. Với 10 mẫu có 2, 3 hoặc 4 nhánh hòa điểm, thứ tự ưu tiên là $S_{00}, S_{01}, S_{10}, S_{11}$.

Sau 14 mẫu trong hình, testbench kiểm tra thêm 256 mẫu trên lưới PM. Mỗi mẫu được giữ trong 1 ns.

## 4.5. System-Level Verification & Waveform Comparison

Bảng 4.4 tổng hợp kết quả kiểm thử `viterbi_top` theo 4 nhóm trên Verilator 5.032 và QuestaSim 2021.2_1.

**Bảng 4.4.** Tổng hợp kết quả kiểm chứng mức hệ thống (Baseline)

| Nhóm kiểm thử | Mô tả bộ vector & kịch bản | Kết quả (PASS / Tổng) | Tỷ lệ khôi phục bản tin gốc (nếu có) | Kết luận |
|---|---|---:|---:|---|
| Nhóm 1<br>(`16'hEF52`) | Theo dõi một khung từ C0 đến C12 (`state`, `step_cnt`, `init`, `en`, `rx_pair`, `surv_dec`, pm, hist, `output_data`, `output_done`) | **13 / 13** | 100,00% (`8'h9A`) | Đạt |
| Nhóm 2<br>(0 lỗi) | Toàn bộ 256 khung mã hóa từ `8'h00..8'hFF` | **256 / 256** | 100,00% | Đạt |
| Nhóm 3<br>(Lỗi 1 bit) | Toàn bộ $256 \times 16 = 4096$ mẫu đảo 1 bit trên 16 vị trí | **4096 / 4096** | 3840 / 4096 (**93,75%**) | Đạt |
| Nhóm 3<br>(Lỗi 2 bit) | Toàn bộ $256 \times C_{16}^{2} = 30720$ mẫu đảo 2 bit | **30720 / 30720** | 22784 / 30720 (**74,17%**) | Đạt |
| Nhóm 4<br>(Biên & Tie) | Reset giữa `ST_DECODE`, reset giữa `ST_LOAD`, `viterbi_enable` khi bận, giữ `viterbi_enable = 1` liên tục, 2 khung II = 11, phá hòa `16'hFFFF -> 8'h92` | **6 / 6** | - | Đạt |
| **Tổng kết (4 nhóm)** | **Toàn bộ 13 + 256 + 34816 + 6 lượt kiểm tra** | **35091 / 35091** (0 FAIL) | - | **Đạt** |

Trong 35091 lượt kiểm tra, Nhóm 1 đóng góp 13 mốc thời gian trên cùng một khung. Testbench tự kiểm tra reset, thời điểm lên và xuống của `output_done` cùng dữ liệu ra tại C11 và C12. Nhóm đối chiếu các tín hiệu nội bộ như `step_cnt`, PM và lịch sử đường đi qua log và waveform với Chương 3.

Mỗi vector lỗi gồm bản tin gốc, từ mã sau khi đảo bit và kết quả giải mã tham chiếu. Testbench so đầu ra với kết quả tham chiếu để xác định PASS, rồi so với bản tin gốc để tính tỷ lệ khôi phục. Trong 34816 lượt thử có 26880 giá trị đầu vào khác nhau. Chẳng hạn, cả `00` và `01` đều có thể cho chuỗi nhận `0001` (hệ hex) sau một lần đảo bit. Đầu ra `00` đạt PASS cho cả hai nhưng chỉ khôi phục đúng bản tin thứ nhất.

DUT khớp kết quả giải mã ML theo khoảng cách Hamming trên cả 34816 mẫu lỗi.

* **Lỗi 1 bit.** Khung không có tail-bit để ép trạng thái cuối về $S_{00}$. Khi đảo một trong hai bit của cặp cuối và bit bản tin cuối bằng 1, hai đường cùng có khoảng cách Hamming bằng 1. Luật phá hòa ưu tiên trạng thái nhỏ hơn nên chọn bit cuối bằng 0. Có $2 \times 128 = 256$ trường hợp như vậy trong 4096 mẫu, tương ứng tỷ lệ khôi phục 93,75%.
* **Lỗi 2 bit.** Với mỗi chuỗi nhận, nhóm tính khoảng cách Hamming đến cả 256 từ mã hợp lệ. Từ mã gốc luôn cách chuỗi nhận đúng 2 bit. Trong 7936 mẫu giải mã khác bản tin gốc, 2304 mẫu nằm gần một từ mã khác hơn từ mã gốc. Ở 5632 mẫu còn lại, khoảng cách nhỏ nhất bằng 2 và luật phá hòa chọn bản tin khác. Như vậy, nhóm khôi phục đúng 22784 trong 30720 mẫu (74,17%).
* Ví dụ, bản tin `8'h00` có từ mã `16'h0000`. Đảo hai bit cuối tạo ra `16'h0003`, đúng bằng từ mã của `8'h01`. Bộ giải mã chọn `8'h01` vì khoảng cách Hamming bằng 0.
* **Hòa điểm.** Trong 34816 mẫu lỗi, 33536 mẫu có hòa điểm tại ACS hoặc `min_selector` (Any-tie). Trong số đó, 10752 mẫu hòa tại `min_selector` (Min-tie). Testbench ghi nhận ACS tie khi hai tổng ứng viên của một nút ACS bằng nhau, trừ trường hợp hòa ở bước đầu với tổng từ `INIT = 4` trở lên. Trên tập mẫu này, các ACS tie được ghi nhận từ $t_3$ đến $t_8$. Min-tie xảy ra khi ít nhất hai trạng thái cùng đạt PM nhỏ nhất tại C11. Mỗi mẫu chỉ được tính một lần trong từng tập. DUT khớp mô hình tham chiếu ở cả hai tập. Tỷ lệ khôi phục tương ứng là 26368/33536 (78,63%) và 4608/10752 (42,86%).

Hình 4.7 đặt song song **timing diagram theo specification** (WaveDrom) và **ảnh mô phỏng RTL trên Siemens QuestaSim 2021.2_1** cho khung mẫu `16'hEF52 -> 8'h9A`.

![Đối chiếu timing diagram theo specification và ảnh mô phỏng QuestaSim](../diagrams/fig_4_7_wave_compare.png)

**Hình 4.7.** Đối chiếu timing diagram theo specification và mô phỏng QuestaSim

Theo Hình 4.7, mọi điểm chuyển trạng thái `ST_IDLE -> ST_LOAD -> ST_DECODE (0..7) -> ST_DONE -> ST_IDLE`, việc bỏ qua yêu cầu kích hoạt thử nghiệm kèm `0xAAAA` tại C6, xung `output_done = 1` tại C11 và kết quả `0x9A` đều trùng khớp đến từng chu kỳ.

Hình 4.8 minh họa lỗi 1–2 bit và trường hợp hòa điểm (`TC-03`, `TC-04`, `TC-05`). Hình 4.9 minh họa hai tình huống điều khiển ở `TC-08` và `TC-10`.

![Waveform khi có lỗi 1-2 bit và phá hòa trên QuestaSim](../diagrams/fig_4_8_wave_err_tie.png)

**Hình 4.8.** Waveform khi có lỗi 1–2 bit và phá hòa trên QuestaSim

Theo Hình 4.8, cả hai mẫu lỗi `16'hE752` (lỗi 1 bit, PM cuối `[4, 1, 4, 3]`) và `16'hE712` (lỗi 2 bit, PM cuối `[4, 2, 4, 3]`) đều khôi phục đúng `0x9A`. Hai mẫu hòa điểm `16'h0001` (PM cuối `[1, 3, 1, 2]`, hòa 2 trạng thái $S_{00}$ và $S_{10}$) và `16'hFFFF` (PM cuối `[4, 3, 3, 3]`, hòa 3 nhánh) lần lượt chọn `0x00` ($S_{00}$) và `0x92` ($S_{01}$) đúng luật phá hòa.

![Waveform khi II = 11 và khi reset trên QuestaSim](../diagrams/fig_4_9_wave_corners.png)

**Hình 4.9.** Waveform khi II = 11 và khi reset trên QuestaSim

Theo Hình 4.9, khi giữ `viterbi_enable = 1` liên tục qua C11 và C12, khung `16'hEF52` kết thúc ở `600 ns` (`0x9A`) và khung `16'hDAAA` hoàn tất đúng 11 chu kỳ sau đó tại `710 ns` (`0xFF`). Khi hạ `rstn = 0` giữa pha `ST_DECODE` tại `778 ns`, `fsm_state` lập tức về `ST_IDLE`, `step_cnt = 0`, `output_data = 0x00`, `output_done = 0`, và khung khôi phục kế tiếp (`16'hEF52`) giải mã đúng `0x9A` tại `900 ns`.

Ảnh chụp terminal chạy kiểm tra mức hệ thống trên Verilator 5.032 được trình bày trong Hình 4.10.

![Ảnh chụp terminal chạy mô phỏng mức hệ thống trên Verilator 5.032](../diagrams/fig_4_10_verilator_term.png)

**Hình 4.10.** Kết quả mô phỏng mức hệ thống kiến trúc Baseline trên Verilator

Các dòng tổng kết trên terminal Verilator trong Hình 4.10 khớp với Bảng 4.4, gồm 35091 lượt PASS và 0 FAIL.

## 4.6. Code Coverage Results

Hình 4.11 và Bảng 4.5 trình bày kết quả QuestaSim 2021.2_1 trên DUT Baseline với 143/143 bin đạt yêu cầu (100,00%).

![Báo cáo Code Coverage 100% của Baseline trên QuestaSim](../diagrams/fig_4_11_cov_baseline.png)

**Hình 4.11.** Báo cáo Code Coverage của kiến trúc Baseline trên QuestaSim

Statements và Branches ghi nhận câu lệnh đã chạy và nhánh đã đi qua, còn FSM theo dõi trạng thái và chuyển trạng thái. Expressions và Conditions lần lượt đánh giá các tổ hợp logic của biểu thức và điều kiện rẽ nhánh. Conditions có 0 bin vì RTL chỉ dùng điều kiện đơn, dù phép đo đã bật và không có miễn trừ.

**Bảng 4.5.** Tổng hợp Code Coverage theo từng module của Baseline

| Module (Instance) | Stmt. | Branch | Cond. | Expr. | FSM State | FSM Trans. | Độ phủ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fsm_controller` (`u_fsm`) | 24 / 24 | 15 / 15 | - | 4 / 4 | 4 / 4 | 6 / 6 | **100,00%** |
| `bmu` (`u_bmu`) | 5 / 5 | - | - | 2 / 2 | - | - | **100,00%** |
| `acsu` (`u_acsu`) | 29 / 29 | 12 / 12 | - | 4 / 4 | - | - | **100,00%** |
| `smu_re` (`u_smu`) | 17 / 17 | 12 / 12 | - | - | - | - | **100,00%** |
| `min_selector` (`u_min_sel`) | 3 / 3 | 6 / 6 | - | - | - | - | **100,00%** |
| **Tổng (`viterbi_top`)** | **78 / 78** | **45 / 45** | **- (0 bin)** | **10 / 10** | **4 / 4** | **6 / 6** | **100,00% (143/143)** |
