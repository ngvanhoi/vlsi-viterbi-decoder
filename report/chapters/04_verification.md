# 4. FUNCTIONAL VERIFICATION

Toàn bộ các phép kiểm chứng từ phân tích tĩnh đến độ phủ mã nguồn trong Chương 4 được thực hiện đồng bộ trực tiếp trên **kiến trúc Baseline** đã thiết kế tại Chương 3.

## 4.1. Verification Approach

Quá trình kiểm chứng `viterbi_top` áp dụng **Directed Testbench** theo cơ chế tự kiểm (`self-checking`) bằng ngôn ngữ Verilog-2001 thuần, đối chiếu tự động đầu ra của `DUT` với dữ liệu chuẩn từ tệp `input.txt` và `Reference Model`. Kiến trúc testbench tổng thể được minh họa trong Hình 4.1.

![Kiến trúc Directed Testbench (self-checking)](../diagrams/fig_4_1_testbench.png)

**Hình 4.1.** Kiến trúc Directed Testbench (self-checking)

Chức năng các thành phần trong Hình 4.1:

* **Test Vectors:** Gồm tập `256` khung mã hóa sạch 16 bit theo thứ tự `MSB-first` trong `output.txt` đối chiếu với `256` bản tin gốc 8 bit trong `input.txt`, mở rộng thêm tập `34.816` khung chèn lỗi 1–2 bit (`error_vectors.txt`) sinh toàn bộ tổ hợp lỗi có thể trên khung 16 bit.
* **Stimulus Driver:** Cấp xung nhịp, tín hiệu reset bất đồng bộ, xung `viterbi_enable` và khung `input_data[15:0]`, bảo đảm giữ ổn định đầu vào trong `C1..C2` và tạo các kịch bản biên như kích hoạt lại khi đang bận, kích hoạt liên tiếp `II = 11` chu kỳ, thay đổi `input_data` sau `C2` và reset giữa pha giải mã.
* **Reference Model:** Mô hình tham chiếu giải mã Viterbi chuẩn xác theo thuật toán đã đặc tả ($K = 3$, $R = 1/2$, khởi tạo `[0, 16, 16, 16]`, ưu tiên phá hòa nhánh nhỏ hơn ở cả `acsu` và `min_selector`) để xác định đầu ra kỳ vọng cho mọi mẫu có lỗi trên kênh truyền và ca biên.
* **Output Monitor:** Theo dõi 2 cổng đầu ra của `DUT`, kiểm tra `output_done` lên mức `1` đúng 1 chu kỳ tại `C11` (sau `9` chu kỳ kể từ cạnh lên lấy mẫu `viterbi_enable = 1`) và lấy mẫu `output_data[7:0]` tại cạnh lên cuối `C11` (`Frame Latency` bằng `10` chu kỳ) để chuyển tới `Scoreboard`.
* **Scoreboard:** So sánh từng bit `output_data[7:0]` với kết quả kỳ vọng từ `input.txt` hoặc `Reference Model`, báo `FAIL` ngay khi phát hiện sai khác.
* **Code Coverage Collector:** Thu thập trực tiếp 5 tiêu chí độ phủ `RTL` trên phân cấp thực thể `/tb_viterbi_top/dut` bằng `Siemens QuestaSim 2021.2_1`.

## 4.2. Test Cases & Expected Results

Danh sách `11` ca kiểm thử mức hệ thống (`TC-01` tới `TC-11`) bao phủ giải mã khung không lỗi, sửa lỗi 1–2 bit trên kênh truyền, luật phá hòa `<=`, kiểm tra biên 5 bit `PM`, các trường hợp biên tín hiệu điều khiển và `regression` tự động theo tệp vector được tổng hợp trong Bảng 4.1.

**Bảng 4.1.** Danh sách testcase kiểm chứng viterbi_top

| Testcase ID | Scenario / Input | Mapped Feature | Expected Result / Pass Criteria |
|---|---|---|---|
| `TC-01` | `rstn = 0` khi khởi động<br>`rstn = 1` trước cuối `C0` | `Async reset`, `ST_IDLE` | `output_done = 0`, `output_data = 8'h00`, `state = ST_IDLE`, `pm_sXX = 5'd0`, `hist_sXX = 8'h00` |
| `TC-02` | Quét đủ `256` bản tin không lỗi (`8'h00..8'hFF`)<br>Mẫu tiêu biểu: `0x0000`, `0xEF52`, `0xDAAA` | Giải mã khung không lỗi (`0` bit lỗi) | Khớp `256/256` (`0x00`, `0x9A`, `0xFF`), `C11`: `output_done = 1` (1 chu kỳ), cuối `C11` chốt `output_data` |
| `TC-03` | Lỗi 1 bit (đảo bit 11 của `0xEF52`)<br>`input_data = 16'hE752` | Sửa lỗi 1 bit trên kênh truyền | `output_data = 8'h9A`, `best = 2'b01` ($S_{01}$), `C11`: `output_done = 1` |
| `TC-04` | Lỗi 2 bit không liền kề (đảo bit 11, 6)<br>`input_data = 16'hE712` | Sửa lỗi 2 bit trên lưới trellis | `output_data = 8'h9A`, `best = 2'b01` ($S_{01}$), `C11`: `output_done = 1` |
| `TC-05` | `input_data = 16'h0001`<br>`input_data = 16'hFFFF` | Luật `tie-breaking` `<=` (`acsu` nhánh `A`, `min_selector`) | `0x0001` -> `8'h00` (ưu tiên $S_{00}$)<br>`0xFFFF` -> `8'h92` (khớp luật `<=`) |
| `TC-06` | Kiểm tra biên 5 bit `PM`<br>`input_data = 16'hEF52`, `16'hFFFF`, `16'h0000` | Khởi tạo `PM = 16`, không tràn 5 bit | $t_1$: `max(PM) = 17`, $t_2$: tổng trước `CMP` = `19 <= 31`, không tràn 5 bit không dấu |
| `TC-07` | Đang giải mã `0xEF52`<br>`C6`: `viterbi_enable = 1`, `input_data = 16'hAAAA` | Bỏ qua kích hoạt khi đang ở `ST_LOAD` / `ST_DECODE` | Bỏ qua xung kích hoạt tại `C6`, `C11`: `output_done = 1`, `output_data = 8'h9A` |
| `TC-08` | `C11` (`ST_DONE`): giữ/bật `viterbi_enable = 1`<br>`C12` (`ST_IDLE`): bật `viterbi_enable = 1` | `Initiation Interval` tối thiểu `11` chu kỳ | `C11`: bỏ qua kích hoạt, cuối `C11` về `ST_IDLE`, khung mới nhận từ `C12`, hoàn tất ở `C22` |
| `TC-09` | Cuối `C2`: chốt `input_data = 16'hEF52`<br>`C3..C10`: đổi `input_data = 16'hAAAA` | Giữ ổn định dữ liệu trong `in_shift_reg[15:0]` | Không ảnh hưởng bởi `input_data` sau `C2`, `C11`: `output_data = 8'h9A` |
| `TC-10` | `C6` (`ST_DECODE`) hoặc `ST_LOAD`: đặt `rstn = 0`<br>Sau đó `rstn = 1` và chạy khung mới | `Async reset` giữa khung và phục hồi | Khi `rstn = 0`: `output_done = 0`, `output_data = 8'h00`; sau khi nhả reset, khung mới giải mã đúng |
| `TC-11` | Chạy `regression` tự động `output.txt` / `input.txt` và `34.816` vector lỗi | Kiểm chứng toàn bộ bộ vector kiểm thử | `PASS 100%` so với kết quả tham chiếu chuẩn, `0` sai khác |

*Quy ước tệp vector kiểm thử:* Mỗi dòng trong `output.txt` chứa một khung mã hóa 16 bit, mỗi dòng tương ứng trong `input.txt` chứa bản tin 8 bit kỳ vọng. Testbench chỉ báo `PASS` khi tỷ lệ khớp trên `output_data[7:0]` tại cạnh lên cuối chu kỳ `output_done = 1` đạt `100%` (`0` lỗi trên tất cả khung).

## 4.3. Static Lint & Latch-Free Verification

Trước khi mô phỏng, mã `RTL` của cả 6 module thuộc kiến trúc Baseline được kiểm tra tĩnh bằng `Verilator 5.032` ở chuẩn nghiêm ngặt `IEEE 1364-2001` (`-Wall`) và hạ tầng sớm bằng `Yosys 0.52` để xác nhận không tồn tại phần tử nhớ không mong muốn (`$dlatch*` / `$adlatch*`). Kết quả được tổng hợp trong Bảng 4.2.

**Bảng 4.2.** Kết quả kiểm tra tĩnh và tổng hợp sớm không Latch của Baseline

| Cổng kiểm tra | Công cụ | Kết quả đạt được | Thống kê tài nguyên RTL / Gate sớm |
|---|---|---|---|
| Cổng 1 — Static Lint (`Verilog-2001 -Wall`) | `Verilator 5.032` | **`0 Error`, `0 Warning`** | 6 module phân cấp hợp lệ (`bmu`, `acsu`, `smu_re`, `min_selector`, `fsm_controller`, `viterbi_top`) |
| Cổng 2 — Latch Check (`proc; opt; check`) | `Yosys 0.52` | **`0 Latch`** (`$dlatch*` = 0, `$adlatch*` = 0) | Khai báo RTL: `73` bit thanh ghi |
| Cổng 2 — Early Synthesis (`synth -top viterbi_top`) | `Yosys 0.52` | Tổng hợp sạch | **`519` cell**, gồm **`67` Flip-Flop** (`65` DFFE + `2` DFF) và `452` cổng tổ hợp/MUX |

*Giải thích chênh lệch `73` bit RTL so với `67` Flip-Flop tổng hợp sớm:* Ở `smu_re` của kiến trúc Baseline, sau bước dịch đầu tiên một số bit thấp của thanh ghi `survivor path` chứa hằng số suy ra trực tiếp từ trạng thái đích, nên bộ tối ưu logic của `Yosys` tự động rút gọn `6` bit hằng dư thừa từ `73` xuống `67` Flip-Flop.

## 4.4. Unit-Level Verification

Mỗi khối con (`fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`) đều được xây dựng testbench tự kiểm riêng để xác minh độc lập toàn bộ `Truth Table`, quy tắc ưu tiên tín hiệu điều khiển, phép cộng/so sánh và các tổ hợp phá hòa trước khi ghép nối lên `viterbi_top`. Kết quả chạy mô phỏng được tổng hợp trong Bảng 4.3.

**Bảng 4.3.** Tổng hợp kết quả kiểm chứng mức đơn vị (5 khối Baseline)

| Testbench / Khối kiểm tra | Phạm vi kịch bản kiểm chứng | Số ca kiểm tra | Số PASS | Số FAIL |
|---|---|---:|---:|---:|
| `bmu` | `rx_pair[1:0]` $\in \{00..11\}$; kiểm tra `bm_00..11`, `s` | 4 | **4** | **0** |
| `acsu` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52`, nhánh `<`, `==`, `>` trên 4 nút (`lt/eq/gt = 4'b1111`) | 37 | **37** | **0** |
| `smu_re` | `rstn = 0`, ưu tiên `init > en`, giữ trạng thái, 8 bước `0xEF52` (`[98,9A,99,9B]`), `surv_dec` $\in \{4'\text{h}0..4'\text{hF}\}$ | 30 | **30** | **0** |
| `min_selector` | 4 ca duy nhất, 10 ca hòa 2/3/4 nhánh, lưới $4^4 = 256$ mẫu trên $\{0, 1, 16, 31\}$ kiểm tra $S_{00} > S_{01} > S_{10} > S_{11}$ | 270 | **270** | **0** |
| `fsm_controller` | `rstn = 0`, giữ `ST_IDLE`, `C0..C12`, bỏ qua `viterbi_enable` khi bận, `II = 11`, reset giữa `ST_DECODE` | 30 | **30** | **0** |
| **Tổng mức đơn vị** | **Cả 5 module con** | **371** | **371** | **0** |

## 4.5. System-Level Verification & Waveform Comparison

Kiểm chứng mức hệ thống trên `viterbi_top` thực hiện đồng thời trên cả `Verilator 5.032` và `QuestaSim 2021.2_1`. Tổng hợp kết quả qua 4 nhóm kiểm thử được trình bày trong Bảng 4.4.

**Bảng 4.4.** Tổng hợp kết quả kiểm chứng mức hệ thống (Baseline)

| Nhóm kiểm thử | Mô tả bộ vector & kịch bản | Kết quả (PASS / Tổng) | Tỷ lệ khôi phục bản tin gốc (nếu có) | Kết luận |
|---|---|---:|---:|---|
| Nhóm 1 (`16'hEF52`) | Đối chiếu từng chu kỳ `C0..C12` (`state`, `step_cnt`, `init`, `en`, `rx_pair`, `surv_dec`, `pm`, `hist`, `output_data`, `output_done`) | **`13 / 13`** | `100,00%` (`8'h9A`) | `PASS` |
| Nhóm 2 (Sạch `0` lỗi) | Toàn bộ `256` khung mã hóa sạch từ `8'h00..8'hFF` | **`256 / 256`** | `100,00%` | `PASS` |
| Nhóm 3 (Lỗi `1` bit) | Toàn bộ $256 \times 16 = 4{,}096$ mẫu đảo 1 bit trên 16 vị trí | **`4.096 / 4.096`** | `3.840 / 4.096` (**`93,75%`**) | `PASS` |
| Nhóm 3 (Lỗi `2` bit) | Toàn bộ $256 \times \binom{16}{2} = 30{,}720$ mẫu đảo 2 bit | **`30.720 / 30.720`** | `22.784 / 30.720` (**`74,17%`**) | `PASS` |
| Nhóm 4 (Biên & Tie) | Reset giữa `ST_DECODE`, reset giữa `ST_LOAD`, `viterbi_enable` khi bận, giữ `viterbi_enable = 1` liên tục, 2 khung `II = 11`, phá hòa `16'hFFFF -> 8'h92` | **`6 / 6`** | `-` | `PASS` |
| **Tổng kết (4 nhóm)** | **Toàn bộ `13 + 256 + 34.816 + 6` lượt kiểm tra** | **`35.091 / 35.091`** (`0 FAIL`) | `-` | **`PASS 100%`** |

Phân tích nguyên nhân tỷ lệ khôi phục bản tin gốc (`93,75%` với lỗi 1 bit và `74,17%` với lỗi 2 bit):

* **Khớp 100% bộ giải mã ML chuẩn:** Đầu ra của `DUT` khớp **`100,00%` (`34.816 / 34.816`)** với kết quả giải mã Viterbi chuẩn (tối ưu hợp lý cực đại `ML` theo khoảng cách Hamming).
* **Nguyên nhân tỷ lệ khôi phục `93,75%` ở lỗi 1 bit (không có tail-bit):** Khung 16 bit đầu vào không sử dụng bit đệm kết thúc (*tail-bit*) để ép bộ mã hóa quay về trạng thái $S_{00}$ ở bước cuối $t_8$. Khi bit lỗi duy nhất rơi vào cặp bit cuối cùng (`bit[1:0]`), đường đi sai lệch kết thúc ở trạng thái khác có cùng khoảng cách Hamming bằng `1` với đường đi đúng, tạo ra trạng thái hòa (`tie`) tại nút cuối khiến kết quả tối ưu `ML` không trùng bản tin gốc với xác suất đúng bằng $1 / 16 = 6{,}25\%$.
* **Xác nhận kích hoạt luật phá hòa `<=`:** Các nhóm kiểm thử hòa điểm (`Any-tie`: `26.368/33.536 = 78,63%`, `Min-tie`: `4.608/10.752 = 42,86%`) đều đạt `PASS 100%`, chứng minh mạch thực thi đúng luật ưu tiên trạng thái nhỏ hơn.

Hình 4.2 đặt song song **waveform vẽ đặc tả thiết kế** (`WaveDrom`) và **waveform trích trực tiếp từ tệp mô phỏng RTL thực tế** (`VCD`) cho khung mẫu `16'hEF52 -> 8'h9A`.

![Đối chiếu waveform đặc tả và waveform mô phỏng thực tế VCD khung EF52](../diagrams/fig_4_2_wave_compare.png)

**Hình 4.2.** Đối chiếu trực tiếp waveform đặc tả và waveform mô phỏng thực tế khung 16'hEF52 -> 8'h9A (C0..C12)

Theo Hình 4.2, mọi điểm chuyển trạng thái `ST_IDLE -> ST_LOAD -> ST_DECODE (0..7) -> ST_DONE -> ST_IDLE`, việc bỏ qua xung nhiễu `0xAAAA` tại `C6`, xung `output_done = 1` tại `C11` và kết quả `0x9A` đều trùng khớp đến từng chu kỳ. Ảnh chụp terminal thực thi kiểm tra mức hệ thống trên `Verilator 5.032` được trình bày trong Hình 4.3.

![Ảnh chụp terminal chạy mô phỏng mức hệ thống trên Verilator 5.032](../diagrams/fig_4_3_verilator_term.png)

**Hình 4.3.** Kết quả chạy mô phỏng mức hệ thống kiến trúc Baseline trên Verilator 5.032

## 4.6. Code Coverage Results

Độ phủ mã nguồn được đo trực tiếp bằng `Siemens QuestaSim 2021.2_1` trên toàn bộ thực thể DUT `/tb_viterbi_top/dut`. Kết quả thực tế của kiến trúc Baseline đạt trọn vẹn **`100,00%` (`179 / 179` bin)** trên đủ cả 5 tiêu chí bắt buộc (`Statement`, `Branch`, `FSM`, `Conditions`, `Expressions`), được minh họa trên báo cáo HTML của QuestaSim trong Hình 4.4 và thống kê chi tiết theo từng module trong Bảng 4.5.

![Báo cáo Code Coverage 100% của Baseline trên QuestaSim](../diagrams/fig_4_4_cov_baseline.png)

**Hình 4.4.** Báo cáo Code Coverage 100% (179/179 bin) của kiến trúc Baseline trên QuestaSim

**Bảng 4.5.** Tổng hợp kết quả Code Coverage chi tiết theo từng module của Baseline

| Module (`Instance`) | Statements | Branches | Conditions | Expressions | FSM States | FSM Transitions | Độ phủ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fsm_controller` (`u_fsm`) | `24 / 24` | `31 / 31` | `-` | `4 / 4` | `4 / 4` | `6 / 6` | **`100,00%`** |
| `bmu` (`u_bmu`) | `5 / 5` | `-` | `-` | `2 / 2` | `-` | `-` | **`100,00%`** |
| `acsu` (`u_acsu`) | `29 / 29` | `12 / 12` | `-` | `4 / 4` | `-` | `-` | **`100,00%`** |
| `smu_re` (`u_smu`) | `17 / 17` | `12 / 12` | `-` | `-` | `-` | `-` | **`100,00%`** |
| `min_selector` (`u_min_sel`) | `10 / 10` | `16 / 16` | `1 / 1` | `2 / 2` | `-` | `-` | **`100,00%`** |
| **Tổng (`viterbi_top`)** | **`85 / 85`** | **`71 / 71`** | **`1 / 1`** | **`12 / 12`** | **`4 / 4`** | **`6 / 6`** | **`100,00%` (`179/179`)** |
