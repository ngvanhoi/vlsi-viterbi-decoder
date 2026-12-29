# 4. FUNCTIONAL VERIFICATION

Chương này trình bày kết quả kiểm chứng kiến trúc Baseline và phân tích ảnh hưởng của vị trí lỗi đến khả năng khôi phục bản tin. Mục 4.8 đối chiếu các yêu cầu trong VPlan với kết quả kiểm chứng của cả hai phiên bản.

## 4.1. Verification Approach

Nhóm dùng Directed Testbench viết bằng Verilog-2001 để kiểm chứng `viterbi_top`. Testbench tự động so sánh đầu ra của DUT với kết quả kỳ vọng của từng nhóm kiểm thử. Kiến trúc testbench tổng thể được minh họa trong Hình 4.1.

![Kiến trúc Directed Testbench (self-checking)](../diagrams/fig_4_1_testbench.png)

**Hình 4.1.** Kiến trúc Directed Testbench (self-checking)

Chức năng các thành phần trong Hình 4.1:

* Test Vectors: Quy ước đặt tên trong hai thư mục vector ngược nhau: tại `tb/tests/`, `output.txt` cung cấp 256 khung 16 bit cho DUT và `input.txt` chứa 256 bản tin kỳ vọng 8 bit (theo phía encoder); còn tại `tb/tests/instructor/`, `input.txt` là khung nhận 16 bit và `output.txt` là kết quả kỳ vọng 8 bit. Mỗi khung có 16 cách đảo một bit và $C_{16}^{2} = 16 \times 15 / 2 = 120$ cách đảo hai bit khác nhau. Với 256 khung, nhóm tạo $256 \times 16 = 4096$ mẫu lỗi 1 bit và $256 \times 120 = 30720$ mẫu lỗi 2 bit, tổng cộng 34816 mẫu.
* Stimulus Driver: Cấp xung nhịp, tín hiệu reset bất đồng bộ, xung `viterbi_enable` và khung `input_data[15:0]`, bảo đảm giữ ổn định đầu vào trong C1..C2 và tạo các trường hợp biên như kích hoạt lại khi đang bận, gửi hai yêu cầu giải mã cách nhau đúng 11 chu kỳ, thay đổi `input_data` sau C2 và reset giữa pha giải mã.
* Reference Model: Với mẫu lỗi trong `error_vectors.txt`, testbench hệ thống đọc khung nhận và đầu ra kỳ vọng đã tính trước; trong phép thử vét cạn 65536 khung (`tb_viterbi_exhaustive.v`), mô hình tham chiếu dùng PM 5 bit với `INIT = 16` để tính bản tin kỳ vọng 8 bit cho từng khung nhận. Khi hai tổng bằng nhau, `acsu` chọn nhánh từ trạng thái tiền nhiệm có chỉ số nhỏ hơn; nếu nhiều trạng thái cuối có cùng PM nhỏ nhất, `min_selector` chọn trạng thái có chỉ số nhỏ nhất.
* Output Monitor: Testbench RTL dùng chu kỳ `clk` 10 ns (100 MHz), còn ràng buộc SDC và mô phỏng GLS ở Chương 5–6 dùng 5,0 ns (200 MHz). Trong mô phỏng RTL không trễ, bộ giám sát kiểm tra `output_done` và `output_data` tại C11 sau `negedge clk` 4 ns (`#4`), tức 1 ns trước cạnh lên chốt dữ liệu.
* Scoreboard: So sánh từng bit `output_data[7:0]` với kết quả kỳ vọng của từng nhóm kiểm thử, báo FAIL ngay khi phát hiện sai khác.
* Code Coverage Collector: Thu thập trực tiếp 5 tiêu chí độ phủ RTL trên thực thể (instance) `dut` bằng Siemens QuestaSim 2021.2_1.

## 4.2. Test Cases and Expected Results

Bảng 4.1 tổng hợp 11 kịch bản kiểm thử mức hệ thống (TC-01 đến TC-11). Nhóm kiểm tra khả năng giải mã khung không lỗi, sửa lỗi 1–2 bit, quy tắc phá hòa `<=`, giới hạn 5 bit của PM và các trường hợp biên của tín hiệu điều khiển. Testbench cũng hỗ trợ kiểm thử hồi quy tự động theo tệp vector.

**Bảng 4.1.** Danh sách testcase kiểm chứng viterbi_top

| Mã TC | Kịch bản / Đầu vào | Tính năng kiểm chứng | Kết quả kỳ vọng / Tiêu chí đạt |
|---|---|---|---|
| TC-01 | `rstn = 0` qua C0<br>nhả `rstn = 1` ở cạnh xuống 10 ns | Async reset, `ST_IDLE` | `output_done = 0`, `output_data = 8'h00`, `state = ST_IDLE`, `pm_sXX = 5'd0`, `hist_sXX = 8'h00` |
| TC-02 | Quét đủ 256 bản tin không lỗi (`8'h00..8'hFF`)<br>Mẫu tiêu biểu: `0x0000`, `0xEF52`, `0xDAAA` | Giải mã khung không lỗi (0 bit lỗi) | Khớp 256/256 (`0x00`, `0x9A`, `0xFF`), C11: `output_done = 1` (1 chu kỳ), cuối C11 chốt `output_data` |
| TC-03 | Lỗi 1 bit (đảo bit 11 của `0xEF52`)<br>`input_data = 16'hE752` | Sửa lỗi 1 bit trên kênh truyền | `output_data = 8'h9A`, `best = 2'b01` ($S_{01}$), C11: `output_done = 1` |
| TC-04 | Lỗi 2 bit không liền kề (đảo bit 11, 6)<br>`input_data = 16'hE712` | Sửa lỗi 2 bit trên lưới trellis | `output_data = 8'h9A`, `best = 2'b01` ($S_{01}$), C11: `output_done = 1` |
| TC-05 | `input_data = 16'h0001`<br>`input_data = 16'hFFFF` | Luật tie-breaking <= (`acsu` nhánh A, `min_selector`) | `0x0001` -> `8'h00` (ưu tiên $S_{00}$)<br>`0xFFFF` -> `8'h92` (khớp luật <=) |
| TC-06 | Theo dõi PM 5 bit với `input_data = 16'hEF52` và phân tích giới hạn của bộ cộng | Khởi tạo PM = 16, không tràn 5 bit | Với `0xEF52`, max(PM) = 17 tại $t_1$. Tổng ứng viên lớn nhất trên mọi khung là 19 tại $t_2$, nhỏ hơn 31 (mục 5.3.1) |
| TC-07 | Đang giải mã `0xEF52`<br>C6: `viterbi_enable = 1`, `input_data = 16'hAAAA` | Bỏ qua yêu cầu mới trong `ST_DECODE` | Bỏ qua xung kích hoạt tại C6, C11: `output_done = 1`, `output_data = 8'h9A` |
| TC-08 | Giữ `viterbi_enable` ở mức 1 qua C11 và C12 | Initiation Interval tối thiểu 11 chu kỳ | C11: bỏ qua kích hoạt, cuối C11 về `ST_IDLE`, khung mới nhận từ C12, hoàn tất ở C22 |
| TC-09 | Giữ `0xEF52` đến cuối C2. Từ C3 đến C10, `input_data` luân phiên nhận `0xAAAA` và `0x5555` | Thay đổi dữ liệu đầu vào sau khi chốt khung | Mạch vẫn giải mã `0xEF52`. Tại C11, `output_done = 1` và `output_data = 8'h9A` |
| TC-10 | C6 (`ST_DECODE`) hoặc `ST_LOAD`: đặt `rstn = 0`<br>Sau đó `rstn = 1` và chạy khung mới | Async reset giữa khung và phục hồi | Khi `rstn = 0`: `output_done = 0`, `output_data = 8'h00`; sau khi kết thúc reset, khung mới giải mã đúng |
| TC-11 | Chạy kiểm thử hồi quy (regression) tự động `output.txt` / `input.txt`, 34816 vector lỗi và 1025 vector nhị phân của giảng viên | Kiểm chứng trên toàn bộ tập vector kiểm thử | PASS 100% so với kết quả tham chiếu chuẩn, 0 sai khác |

Trong Bảng 4.4, nhóm 1 theo dõi TC-01, TC-07 và các giá trị PM của khung `0xEF52` trong TC-06. Cận trên của tổng trước phép so sánh được xác định riêng ở mục 5.3.1. Nhóm 2 kiểm tra TC-02, nhóm 3 kiểm tra TC-03 đến TC-05. Nhóm 4 gồm TC-05 và TC-07 đến TC-10. Nhóm 5 kiểm tra 1025 vector nhị phân do giảng viên cung cấp (TC-11).

## 4.3. RTL Linting and Early Synthesis

Nhóm dùng Verilator 5.032 với tùy chọn `-Wall` để kiểm tra tĩnh sáu module RTL Baseline viết theo Verilog-2001. Nhóm dùng Yosys 0.52 để kiểm tra latch và tổng hợp sơ bộ (Bảng 4.2).

**Bảng 4.2.** Kết quả kiểm tra tĩnh và tổng hợp sớm (0 latch) của Baseline

| Phép kiểm tra | Công cụ | Kết quả đạt được | Thống kê tài nguyên RTL và mức cổng sau tổng hợp sớm |
|---|---|---|---|
| RTL Lint | Verilator 5.032 | 0 Error, 0 Warning | 6 module phân cấp hợp lệ (`bmu`, `acsu`, `smu_re`, `min_selector`, `fsm_controller`, `viterbi_top`) |
| Latch Detection (`proc; opt; check`) | Yosys 0.52 | 0 Latch (`$dlatch*` = 0, `$adlatch*` = 0) | Khai báo RTL: 73 bit thanh ghi |
| Early Synthesis (`synth -top viterbi_top`) | Yosys 0.52 | Đạt (0 lỗi) | 519 cell, gồm 67 Flip-Flop (65 DFFE + 2 DFF) và 452 cổng tổ hợp/MUX |

Giải thích chênh lệch 73 bit RTL so với 67 Flip-Flop tổng hợp sớm: Trong khối `smu_re` của kiến trúc Baseline, Yosys loại bỏ 4 bit luôn bằng 0 (`hist_s00[0]`, `hist_s01[0]`, `hist_s00[1]`, `hist_s10[1]`) và gộp 2 cặp Flip-Flop có hành vi tương đương (`hist_s10[0] = hist_s11[0]` và `hist_s01[1] = hist_s11[1]`). Nhờ đó, số phần tử lưu trữ của SMU giảm từ 32 xuống 26 Flip-Flop và tổng số Flip-Flop toàn thiết kế từ 73 xuống 67.

Latch ngoài dự kiến có thể truyền dữ liệu trong cả khoảng mở, làm thay đổi hành vi cập nhật theo cạnh và gây khó khăn cho STA. Hai FF dùng chung ở bit `[0]` và `[1]` vẫn phải lưu giá trị 0 khi reset hoặc `init` trước khi nhận giá trị 1. Chương 5 suy ra trực tiếp hai bit thấp từ trạng thái, giảm `smu_re` từ 26 xuống 24 FF.

## 4.4. Unit-Level Verification

Nhóm viết testbench tự kiểm riêng cho từng khối trước khi tích hợp vào `viterbi_top`. Tùy chức năng của khối, testbench kiểm tra bảng chân lý, thứ tự ưu tiên của tín hiệu điều khiển, phép cộng, phép so sánh và quy tắc phá hòa. Bảng 4.3 tổng hợp kết quả mô phỏng.

**Bảng 4.3.** Tổng hợp kết quả kiểm chứng mức đơn vị (5 khối Baseline)

| Testbench / Khối kiểm tra | Phạm vi kịch bản kiểm chứng | Số lượt | Số PASS | Số FAIL |
|---|---|---:|---:|---:|
| `bmu` | `rx_pair[1:0]` $\in \lbrace 00, 01, 10, 11 \rbrace$; kiểm tra `bm_00..11`, `s` | 4 | 4 | 0 |
| `acsu` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52`, phủ đủ 3 nhánh <, ==, > trên cả 4 nút ACS | 37 | 37 | 0 |
| `smu_re` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52` (`[98,9A,99,9B]`), `surv_dec` $\in \lbrace \text{4'h0}, \ldots, \text{4'hF} \rbrace$ | 30 | 30 | 0 |
| `min_selector` | 4 mẫu có một nhánh đạt PM nhỏ nhất, 10 mẫu hòa 2/3/4 nhánh, lưới $4^4 = 256$ mẫu trên $\lbrace 0, 1, 16, 31 \rbrace$ kiểm tra thứ tự ưu tiên phá hòa $S_{00}, S_{01}, S_{10}, S_{11}$ | 270 | 270 | 0 |
| `fsm_controller` | `rstn = 0`, giữ `ST_IDLE`, C0..C12, bỏ qua `viterbi_enable` khi bận, II = 11, reset giữa `ST_DECODE` | 30 | 30 | 0 |
| **Tổng mức đơn vị** | **5 khối** | **371** | **371** | **0** |

Nhóm mô phỏng 5 khối của bản Baseline trên Siemens QuestaSim 2021.2_1. Các waveform tương ứng với `fsm_controller` (Hình 4.2), `bmu` (Hình 4.3), `acsu` (Hình 4.4), `smu_re` (Hình 4.5) và `min_selector` (Hình 4.6).

Testbench của các khối tuần tự dùng clock có chu kỳ 10 ns. Với `bmu`, testbench giữ mỗi cặp bit đầu vào trong 1 ns (Hình 4.3).

![Waveform mô phỏng khối fsm_controller trên QuestaSim](../diagrams/fig_4_2_wave_fsm.png)

**Hình 4.2.** Waveform mô phỏng khối fsm_controller trên QuestaSim

Theo Hình 4.2, `fsm_controller` chuyển trạng thái đúng trình tự `ST_IDLE -> ST_LOAD -> ST_DECODE (0..7) -> ST_DONE -> ST_IDLE`, dịch trái `in_shift_reg` từ `0xEF52` để xuất lần lượt `rx_pair` (`11, 10, 11, 11, 01, 01, 00, 10`), bỏ qua xung `viterbi_enable` tại `90–100 ns` và phát `output_done = 1` trong 1 chu kỳ (`135–145 ns`).

![Waveform mô phỏng khối bmu trên QuestaSim](../diagrams/fig_4_3_wave_bmu.png)

**Hình 4.3.** Waveform mô phỏng khối bmu trên QuestaSim

Với cả bốn giá trị của `rx_pair`, bit dùng chung `s` và các BM trên Hình 4.3 đều khớp Bảng 3.12. Chẳng hạn, khi `rx_pair = 10`, `bm_10 = 0` vì cả hai bit đều khớp với nhãn `10`, còn `bm_01 = 2` vì cả hai bit đều khác nhãn `01`.

![Waveform mô phỏng khối acsu trên QuestaSim](../diagrams/fig_4_4_wave_acsu.png)

**Hình 4.4.** Waveform mô phỏng khối acsu trên QuestaSim

Tại 15 ns, `acsu` nạp `[0, 16, 16, 16]` khi `init = 1` và giữ nguyên giá trị khi `en = 0`. Trong quá trình giải mã `0xEF52`, các thanh ghi PM 5 bit đi qua trạng thái `[2, 17, 0, 17]` và đạt `[3, 0, 3, 2]` sau 8 bước tại 105 ns (Hình 4.4).

![Waveform mô phỏng khối smu_re trên QuestaSim](../diagrams/fig_4_5_wave_smu.png)

**Hình 4.5.** Waveform mô phỏng khối smu_re trên QuestaSim

Hình 4.5 cho thấy `smu_re` xóa 4 thanh ghi về `8'h00` khi `init = 1`, sau 8 bước dịch trái và chọn nhánh theo `surv_dec` đạt đúng `[98, 9A, 99, 9B]` tại `95 ns` và giữ nguyên giá trị khi `en = 0`.

![Waveform mô phỏng khối min_selector trên QuestaSim](../diagrams/fig_4_6_wave_min_selector.png)

**Hình 4.6.** Waveform mô phỏng khối min_selector trên QuestaSim

Trong 14 mẫu đầu tiên (0–14 ns), `min_selector` chọn đúng `best` và `output_data` (Hình 4.6). Bốn mẫu có một nhánh đạt PM nhỏ nhất cho kết quả lần lượt là `0xA0, 0xB1, 0xC2, 0xD3`. Với 10 mẫu có 2, 3 hoặc 4 nhánh hòa điểm, thứ tự ưu tiên là $S_{00}, S_{01}, S_{10}, S_{11}$.

Sau 14 mẫu trong hình, testbench kiểm tra thêm 256 mẫu trên lưới PM. Mỗi mẫu được giữ trong 1 ns.

## 4.5. System-Level Verification and Waveform Comparison

Bảng 4.4 tổng hợp kết quả kiểm thử `viterbi_top` theo 5 nhóm trên Verilator 5.032 và QuestaSim 2021.2_1.

**Bảng 4.4.** Tổng hợp kết quả kiểm chứng mức hệ thống (Baseline)

| Nhóm kiểm thử | Mô tả bộ vector & kịch bản | Kết quả (PASS / Tổng) | Tỷ lệ khôi phục bản tin gốc (nếu có) | Kết luận |
|---|---|---:|---:|---|
| Nhóm 1<br>(`16'hEF52`) | Theo dõi tín hiệu điều khiển, dữ liệu, PM và lịch sử đường đi từ C0 đến C12 | 13 / 13 | 100,00% (`8'h9A`) | Đạt |
| Nhóm 2<br>(0 lỗi) | Toàn bộ 256 khung mã hóa từ `8'h00..8'hFF` | 256 / 256 | 100,00% | Đạt |
| Nhóm 3<br>(Lỗi 1 bit) | Toàn bộ $256 \times 16 = 4096$ mẫu đảo 1 bit trên 16 vị trí | 4096 / 4096 | 3840 / 4096 (93,75%) | Đạt |
| Nhóm 3<br>(Lỗi 2 bit) | Toàn bộ $256 \times C_{16}^{2} = 30720$ mẫu đảo 2 bit | 30720 / 30720 | 22784 / 30720 (74,17%) | Đạt |
| Nhóm 4<br>(Biên & Tie) | Reset và kích hoạt lại khi bận, giữ enable, hai khung cách nhau 11 chu kỳ, phá hòa `16'hFFFF -> 8'h92` | 6 / 6 | - | Đạt |
| Nhóm 5<br>(Vector giảng viên) | 1025 mẫu kiểm thử nhị phân đầu vào 16 bit và đầu ra kỳ vọng 8 bit | 1025 / 1025 | - | Đạt |
| **Tổng kết (5 nhóm)** | **Toàn bộ 13 + 256 + 34816 + 6 + 1025 lượt kiểm tra** | **36116 / 36116** (0 FAIL) | - | **Đạt** |

Mỗi mốc từ C0 đến C12 trên khung `0xEF52` được tính là một trong 36116 lượt kiểm tra. Testbench kiểm tra reset, `output_done` và dữ liệu ra tại C11, C12. Nhóm đối chiếu `step_cnt`, PM và lịch sử đường đi trên waveform với Chương 3. Trong Corner 2, testbench giữ `viterbi_enable = 1` cả ở `ST_LOAD` và `ST_DECODE`, đồng thời thay đổi `input_data` từ C3 theo TC-09. Nhóm 5 nạp trực tiếp 1025 cặp mẫu nhị phân do giảng viên cung cấp và đối chiếu từng đầu ra 8 bit tại C11.

Mỗi vector lỗi gồm bản tin gốc, từ mã sau khi đảo bit và kết quả giải mã tham chiếu. Testbench so đầu ra với kết quả tham chiếu để xác định PASS, rồi so với bản tin gốc để tính tỷ lệ khôi phục. Trong 34816 lượt thử có 26880 giá trị đầu vào khác nhau. Chẳng hạn, cả `00` và `01` đều có thể cho chuỗi nhận `0001` (hệ hex) sau một lần đảo bit. Đầu ra `00` đạt PASS cho cả hai nhưng chỉ khôi phục đúng bản tin thứ nhất.

DUT khớp kết quả giải mã ML theo khoảng cách Hamming trên cả 34816 mẫu lỗi.

* Lỗi 1 bit. Khung không có tail-bit để ép trạng thái cuối về $S_{00}$. Nếu đảo một bit trong cặp mã cuối, khung nhận cách đều hai từ mã ứng với hai bản tin chỉ khác bit cuối. Luật phá hòa ưu tiên trạng thái nhỏ hơn nên chọn bit cuối bằng 0. Nếu bit cuối của bản tin gốc là 1, kết quả sẽ sai. Có $2 \times 128 = 256$ trường hợp như vậy trong 4096 mẫu, tương ứng tỷ lệ khôi phục 93,75%.
* Lỗi 2 bit. Với mỗi chuỗi nhận, nhóm tính khoảng cách Hamming đến cả 256 từ mã hợp lệ. Từ mã gốc luôn cách chuỗi nhận đúng 2 bit. Trong 7936 mẫu giải mã khác bản tin gốc, 2304 mẫu nằm gần một từ mã khác hơn từ mã gốc. Ở 5632 mẫu còn lại, khoảng cách nhỏ nhất bằng 2 và luật phá hòa chọn bản tin khác. Như vậy, nhóm khôi phục đúng 22784 trong 30720 mẫu (74,17%).
* Ví dụ, bản tin `8'h00` có từ mã `16'h0000`. Đảo hai bit cuối tạo ra `16'h0003`, đúng bằng từ mã của `8'h01`. Bộ giải mã chọn `8'h01` vì khoảng cách Hamming bằng 0.
* Hòa điểm. Trong 34816 mẫu lỗi, 33536 mẫu có hòa điểm tại ACS hoặc `min_selector` (Any-tie). Trong số đó, 10752 mẫu hòa tại `min_selector` (Min-tie). Với Baseline, testbench chỉ ghi nhận ACS tie khi hai tổng ứng viên tại cùng một nút bằng nhau và nhỏ hơn 16. Trên tập mẫu này, ACS tie xuất hiện từ $t_4$ đến $t_8$. Min-tie xảy ra khi ít nhất hai trạng thái cùng đạt PM nhỏ nhất tại C11. Mỗi mẫu chỉ được tính một lần trong từng tập. DUT khớp mô hình tham chiếu ở cả hai tập. Tỷ lệ khôi phục tương ứng là 26368/33536 (78,63%) và 4608/10752 (42,86%).

Hình 4.7 đặt song song timing diagram theo specification (WaveDrom) và ảnh mô phỏng RTL trên Siemens QuestaSim 2021.2_1 cho khung mẫu `16'hEF52 -> 8'h9A`.

![Đối chiếu timing diagram theo specification và ảnh mô phỏng QuestaSim](../diagrams/fig_4_7_wave_compare.png)

**Hình 4.7.** Đối chiếu timing diagram với waveform trên QuestaSim

Vùng gạch chéo trên Hình 4.7(a) chỉ các khoảng mà giá trị `input_data` không ảnh hưởng đến kết quả giải mã. Hình 4.7(b) vẫn hiển thị giá trị do testbench cấp. FSM bỏ qua yêu cầu mới kèm `0xAAAA` tại C6 và đưa `output_done` lên 1 tại C11 với kết quả `0x9A`, đúng như đặc tả.

Hình 4.8 minh họa lỗi 1–2 bit và trường hợp hòa điểm (`TC-03`, `TC-04`, `TC-05`). Hình 4.9 minh họa hai tình huống điều khiển ở `TC-08` và `TC-10`.

![Waveform khi có lỗi 1-2 bit và phá hòa trên QuestaSim](../diagrams/fig_4_8_wave_err_tie.png)

**Hình 4.8.** Waveform khi có lỗi 1–2 bit và phá hòa trên QuestaSim

Theo Hình 4.8, cả hai mẫu lỗi `16'hE752` (lỗi 1 bit, PM cuối `[4, 1, 4, 3]`) và `16'hE712` (lỗi 2 bit, PM cuối `[4, 2, 4, 3]`) đều khôi phục đúng `0x9A`. Hai mẫu hòa điểm `16'h0001` (PM cuối `[1, 3, 1, 2]`, hòa 2 trạng thái $S_{00}$ và $S_{10}$) và `16'hFFFF` (PM cuối `[4, 3, 3, 3]`, ba trạng thái $S_{01}$, $S_{10}$ và $S_{11}$ cùng có PM nhỏ nhất) lần lượt chọn `0x00` ($S_{00}$) và `0x92` ($S_{01}$) đúng luật phá hòa.

![Waveform khi II = 11 và khi reset trên QuestaSim](../diagrams/fig_4_9_wave_corners.png)

**Hình 4.9.** Waveform khi II = 11 và khi reset trên QuestaSim

Theo Hình 4.9, khi giữ `viterbi_enable = 1` liên tục qua C11 và C12, tại mốc `600 ns` và `710 ns` tín hiệu `output_done` đang ở mức 1 (giữa chu kỳ C11 của từng khung), với `output_data` lần lượt là `0x9A` (`16'hEF52`) và `0xFF` (`16'hDAAA`). Hai cạnh lên liên tiếp của `output_done` cách nhau `110 ns`, đúng 11 chu kỳ RTL. Khi hạ `rstn = 0` giữa pha `ST_DECODE` tại `778 ns`, `fsm_state` lập tức về `ST_IDLE`, `step_cnt = 0`, `output_data = 0x00`, `output_done = 0`, và khung khôi phục kế tiếp (`16'hEF52`) xuất `output_done = 1` cùng `output_data = 0x9A` quanh mốc `900 ns`.

Ảnh chụp terminal chạy kiểm tra mức hệ thống trên Verilator 5.032 được trình bày trong Hình 4.10.

![Ảnh chụp terminal chạy mô phỏng mức hệ thống trên Verilator 5.032](../diagrams/fig_4_10_verilator_term.png)

**Hình 4.10.** Kết quả mô phỏng mức hệ thống kiến trúc Baseline trên Verilator

Hình 4.10 cho thấy kết quả chạy đầy đủ 5 nhóm kiểm thử mức hệ thống của kiến trúc Baseline (V1) trên Verilator 5.032 (36116 lượt PASS, 0 FAIL, bao gồm 1025 mẫu của giảng viên ở Nhóm 5), khớp với Bảng 4.4.

## 4.6. Code Coverage Results

Hình 4.11 và Bảng 4.5 trình bày báo cáo độ phủ của kiến trúc Baseline (V1) trên QuestaSim 2021.2_1 với tùy chọn `-voptargs="+acc"` và đầy đủ 5 nhóm vector (36116 lượt kiểm tra), ghi nhận 163/163 bin đạt 100,00% trên cả 5 chỉ số.

![Báo cáo Code Coverage 100% của Baseline trên QuestaSim](../diagrams/fig_4_11_cov_baseline.png)

**Hình 4.11.** Báo cáo Code Coverage của kiến trúc Baseline trên QuestaSim

Statements và Branches ghi nhận câu lệnh đã chạy và nhánh đã đi qua, còn FSM theo dõi trạng thái và chuyển trạng thái. Expressions và Conditions lần lượt đánh giá các tổ hợp logic của biểu thức và điều kiện rẽ nhánh. Bật `-voptargs="+acc"` giúp QuestaSim giữ đầy đủ cả các bin trong `min_selector` (10 Statement, 16 Branch, 1 Condition và 2 Expression).

**Bảng 4.5.** Tổng hợp Code Coverage theo từng module của Baseline

| Module (Instance) | Stmt. | Branch | Cond. | Expr. | FSM State | FSM Trans. | Độ phủ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fsm_controller` (`u_fsm`) | 24 / 24 | 15 / 15 | - | 4 / 4 | 4 / 4 | 6 / 6 | 100,00% |
| `bmu` (`u_bmu`) | 5 / 5 | - | - | 2 / 2 | - | - | 100,00% |
| `acsu` (`u_acsu`) | 29 / 29 | 12 / 12 | - | 4 / 4 | - | - | 100,00% |
| `smu_re` (`u_smu`) | 17 / 17 | 12 / 12 | - | - | - | - | 100,00% |
| `min_selector` (`u_min_sel`) | 10 / 10 | 16 / 16 | 1 / 1 | 2 / 2 | - | - | 100,00% |
| **Tổng (`viterbi_top`)** | **85 / 85** | **55 / 55** | **1 / 1** | **12 / 12** | **4 / 4** | **6 / 6** | **100,00% (163/163)** |

## 4.7. Error Position Analysis

Hai khung cùng bị đảo một bit có thể cho kết quả khác nhau tùy vị trí bit đó. Để tách ảnh hưởng của vị trí lỗi, nhóm giữ nguyên mặt nạ đảo bit và lần lượt áp dụng cho cả 256 bản tin. Với mỗi dòng dữ liệu, phép XOR giữa từ mã gốc và khung nhận cho biết vị trí đã đảo. Nhóm đếm một lần khôi phục đúng khi bản tin mà mô hình tham chiếu chọn trùng với bản tin gốc. Kết quả này áp dụng cho DUT vì toàn bộ 34816 đầu ra đã khớp mô hình ở Bảng 4.4.

### 4.7.1. Single-Bit Errors

Bảng 4.6 dùng chỉ số của `input_data[15:0]`. Trong từng cặp, bit có chỉ số lớn hơn ứng với đầu ra thứ nhất của bộ mã hóa. Mỗi cột kết quả xét riêng một vị trí lỗi.

**Bảng 4.6.** Số bản tin khôi phục đúng khi đảo từng bit trong khung nhận

| Bước | Bit thứ nhất | Đúng / 256 | Bit thứ hai | Đúng / 256 |
|---:|:---:|---:|:---:|---:|
| 1 | 15 | 256 | 14 | 256 |
| 2 | 13 | 256 | 12 | 256 |
| 3 | 11 | 256 | 10 | 256 |
| 4 | 9 | 256 | 8 | 256 |
| 5 | 7 | 256 | 6 | 256 |
| 6 | 5 | 256 | 4 | 256 |
| 7 | 3 | 256 | 2 | 256 |
| 8 | 1 | 128 | 0 | 128 |

Ở 14 vị trí đầu, cả 3584 lượt thử đều khôi phục đúng. Hai bản tin chỉ khác nhau ở bit cuối tạo ra hai từ mã chỉ khác nhau ở cặp bit cuối (bit 1 và bit 0). Đảo một trong hai bit của cặp này đưa chuỗi nhận tới đúng khoảng cách 1 với cả hai từ mã. Hai trạng thái đích có cùng bit thứ hai nên `min_selector` chọn trạng thái có bit đầu bằng 0. Trong 256 bản tin, đúng 128 bản tin có bit cuối bằng 0. Tổng số lần khôi phục đúng là $14 \times 256 + 2 \times 128 = 3840$.

### 4.7.2. Two-Bit Errors

Hình 4.12 biểu diễn 120 cách chọn hai vị trí khác nhau. Ô ở hàng $i$, cột $j$ cho biết số bản tin khôi phục đúng khi đảo đồng thời bit $i$ và bit $j$. Đổi thứ tự hai vị trí cho cùng một mặt nạ lỗi nên hình chỉ vẽ các ô có $i > j$.

![Số bản tin khôi phục đúng theo hai vị trí lỗi](../diagrams/fig_4_12_error_positions.png)

**Hình 4.12.** Số bản tin khôi phục đúng trên 256 bản tin cho từng cặp vị trí lỗi

Có 72 cặp cho kết quả đúng ở cả 256 bản tin, 29 cặp đúng 128 bản tin, 10 cặp đúng 64 bản tin và 9 cặp không khôi phục được bản tin nào. Chẳng hạn, đảo hai bit 11 và 6 như TC-04 cho kết quả đúng ở cả 256 bản tin. Đảo hai bit 3 và 2 lại làm sai cả 256 bản tin dù không chạm vào cặp mã cuối.

Bảng 4.7 nhóm các ô theo số bit lỗi thuộc cặp cuối. Mỗi bản tin có 91 cách chọn cả hai vị trí trong 14 bit đầu, 28 cách chọn một vị trí trong mỗi vùng và một cách đảo cả cặp cuối.

**Bảng 4.7.** Tỷ lệ khôi phục khi đảo hai bit theo vị trí so với cặp cuối

| Số lỗi ở cặp cuối | Số cặp vị trí | Số lượt thử | Khôi phục đúng | Tỷ lệ |
|---:|---:|---:|---:|---:|
| 0 | 91 | 23296 | 20032 | 85,99% |
| 1 | 28 | 7168 | 2752 | 38,39% |
| 2 | 1 | 256 | 0 | 0% |
| Tổng | 120 | 30720 | 22784 | 74,17% |

Khi đảo cả hai bit cuối, chuỗi nhận trở thành từ mã hợp lệ của bản tin chỉ khác bit cuối. Đường tương ứng có PM bằng 0, trong khi đường gốc có PM bằng 2. Bộ giải mã chọn bản tin khác ngay cả khi không xảy ra hòa ở kết quả cuối.

Trong 7936 lượt khôi phục sai, 4672 lượt có lỗi ở cặp cuối và 3264 lượt chỉ có lỗi ở 14 bit đầu. Các tỷ lệ trên ứng với phép quét đều mọi mặt nạ hai bit. Để suy ra tỷ lệ lỗi trên kênh thực, cần biết phân bố lỗi của kênh.

## 4.8. Requirements Traceability

Bảng 4.8 dùng mã mục trong VPlan. Riêng mục 2.3.3 và 4.2.2 chỉ áp dụng cho V5. Một phép thử có thể kiểm tra nhiều yêu cầu nên không cộng số lượt giữa các dòng.

**Bảng 4.8.** Truy vết các yêu cầu chính từ VPlan đến kết quả kiểm chứng

| Mục VPlan | Yêu cầu | Cách kiểm tra | Bằng chứng |
|---|---|---|---|
| 1.1.1–1.1.3 | Reset và nhận khung mới | Reset ban đầu, giữa ST_DECODE và ST_LOAD, sau đó chạy lại khung | TC-01, TC-10 và Corner 5, Bảng 4.4 |
| 1.2.1–1.2.5 | Thời điểm nhận và trả dữ liệu | Theo dõi EF52, đổi đầu vào khi bận, giữ enable và gửi hai khung liên tiếp | 13 mốc trên EF52 và các phép thử biên ở mục 4.5 |
| 2.1.1 | Khung không lỗi | Đối chiếu với 256 bản tin gốc | 256/256 đúng |
| 2.2.1–2.2.2 | Khung lỗi 1–2 bit | So với decoder tham chiếu, sau đó so riêng với bản tin gốc | 34816/34816 khớp tham chiếu, tỷ lệ khôi phục ở mục 4.7 |
| 2.3.1 | Ưu tiên khi hòa | Kiểm tra ACS, chọn trạng thái cuối và kết quả của khung `0xFFFF` | TC-05 và unit test ở Bảng 4.3 |
| 2.3.2–2.3.3 | Độ rộng PM bản Tối ưu | Tính lại tổng trên 4 bit và đối chiếu với mô hình 5 bit | 65536 khung, không tràn, mục 5.3.1 và 5.4 |
| 3.1–3.2 | Chức năng từng khối | Chạy năm unit testbench | Bảng 4.3 và mục 5.4 |
| 4.1–4.2.1 | Lint, latch và coverage | Verilator, Yosys và QuestaSim | Mục 4.3, 4.6 và 5.4 |
| 4.2.2 | Kiểm chứng sau layout | GLS với SDF và đối chiếu PPA | Bảng 6.3 và 6.4 (còn giới hạn công suất tại TT và FF) |
| 5.1.1 | Vector giảng viên | So sánh 1025 đầu ra với kết quả kỳ vọng | 1025/1025 đúng |
