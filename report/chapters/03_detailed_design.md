# 3. RTL ARCHITECTURE & DETAILED DESIGN

Chương 3 trình bày kiến trúc `RTL` của **kiến trúc cơ sở (`Baseline`)** theo cấu trúc đặc tả phần cứng chuẩn [6], từ 6 cổng tín hiệu cố định và sơ đồ khối tổng thể của `viterbi_top` đến thiết kế chi tiết 5 khối con (`fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`) cùng tổng hợp tài nguyên thanh ghi. Phân tích điểm nghẽn `PPA` sau tổng hợp và các bước tối ưu sang phiên bản rút gọn được trình bày tại Chương 5.

## 3.1. Top-Level Architecture & Interfaces

Khối `viterbi_top` hoạt động đồng bộ theo cạnh lên xung nhịp (`clk`) với tín hiệu reset bất đồng bộ tích cực mức thấp (`rstn`), gồm 5 khối chức năng bên trong và 6 cổng tín hiệu cố định bên ngoài.

### 3.1.1. Internal Block Diagram & Interconnects

Sơ đồ khối chi tiết bên trong `viterbi_top` gồm 5 khối chức năng `fsm_controller`, `bmu`, `acsu`, `smu_re` và `min_selector` được trình bày trong Hình 3.1.

![Sơ đồ khối chi tiết của viterbi_top](../diagrams/fig_1_2_top_block.png)

**Hình 3.1.** Sơ đồ khối chi tiết của viterbi_top

Chức năng của từng khối được tóm tắt trong Bảng 3.1.

**Bảng 3.1.** Tóm tắt chức năng các khối trong viterbi_top

| Khối | Loại mạch | Vai trò chính |
|---|---|---|
| `fsm_controller` | `FSM` (`Moore FSM`) | Nhận `viterbi_enable` và chốt `input_data[15:0]`, tách cặp bit `rx_pair[1:0]` theo từng bước, phát tín hiệu `init`/`en` và xung `output_done` |
| `bmu` | Tổ hợp | Tính 4 giá trị khoảng cách Hamming `bm_00..bm_11` cho cặp bit thu `rx_pair[1:0]` |
| `acsu` | Tuần tự + Tổ hợp | Cộng `BM` vào `PM` của 4 trạng thái, so sánh chọn `survivor path` tại mỗi nút để cập nhật `PM` mới và xuất `surv_dec[3:0]` |
| `smu_re` | Tuần tự | Lưu và cập nhật 4 chuỗi `survivor path` 8 bit `hist_s00..hist_s11` theo `surv_dec[3:0]` sau mỗi bước giải mã |
| `min_selector` | Tổ hợp | So sánh 4 giá trị `PM` ở bước cuối để chọn ra `output_data[7:0]` ứng với trạng thái có `PM` nhỏ nhất |

Quá trình giải mã một khung 16 bit diễn ra qua ba pha liên tiếp như sau:

* **Khởi tạo khung (`C2`):** Khi có yêu cầu bắt đầu (`viterbi_enable = 1`), `fsm_controller` chốt khung `input_data[15:0]` vào thanh ghi nội và phát xung `init` để đưa `acsu` cùng `smu_re` về trạng thái khởi tạo tại mốc $t_0$.
* **Giải mã 8 chu kỳ (`C3` tới `C10`):** Trong 8 chu kỳ tiếp theo (`en = 1`), `fsm_controller` lần lượt trích từng cặp 2 bit `rx_pair[1:0]` theo thứ tự `MSB-first` đưa tới `bmu` để tính `bm_00..bm_11`. Ở mỗi chu kỳ, `acsu` cộng các giá trị `BM` vào `PM` hiện tại, chọn `survivor path` cho từng trạng thái để cập nhật `PM` và xuất 4 bit quyết định `surv_dec[3:0]`, đồng thời `smu_re` cập nhật 4 thanh ghi `survivor path` 8 bit theo `surv_dec[3:0]`.
* **Xuất kết quả (`C11`):** Kết thúc bước thứ 8, `min_selector` so sánh 4 `PM` cuối cùng để xuất bản tin giải mã 8 bit ứng với trạng thái có `PM` nhỏ nhất ra `output_data[7:0]` và `fsm_controller` đưa `output_done` lên mức `1` báo hoàn tất.

Toàn bộ các dây nối giữa 5 khối con và 6 cổng vào/ra của `viterbi_top` được tổng hợp trong Bảng 3.2.

**Bảng 3.2.** Kết nối tín hiệu giữa các khối và cổng của viterbi_top

| Tín hiệu | Độ rộng (bit) | Nguồn phát | Đích nhận |
|---|---:|---|---|
| `clk`<br>`rstn` | 1 | Cổng `viterbi_top` | `fsm_controller`, `acsu`, `smu_re` |
| `viterbi_enable` | 1 | Cổng `viterbi_top` | `fsm_controller` |
| `input_data[15:0]` | 16 | Cổng `viterbi_top` | `fsm_controller` |
| `init`<br>`en` | 1 | `fsm_controller` | `acsu`, `smu_re` |
| `rx_pair[1:0]` | 2 | `fsm_controller` | `bmu` |
| `bm_00[1:0]`<br>`bm_01[1:0]`<br>`bm_10[1:0]`<br>`bm_11[1:0]` | 2 | `bmu` | `acsu` |
| `surv_dec[3:0]` | 4 | `acsu` | `smu_re` |
| `pm_s00[4:0]`<br>`pm_s01[4:0]`<br>`pm_s10[4:0]`<br>`pm_s11[4:0]` | 5 | `acsu` | `min_selector` |
| `hist_s00[7:0]`<br>`hist_s01[7:0]`<br>`hist_s10[7:0]`<br>`hist_s11[7:0]` | 8 | `smu_re` | `min_selector` |
| `output_done` | 1 | `fsm_controller` | Cổng `viterbi_top` |
| `output_data[7:0]` | 8 | `min_selector` | Cổng `viterbi_top` |

### 3.1.2. Pin Description

Các tín hiệu vào/ra của `viterbi_top` được mô tả trong Bảng 3.3.

**Bảng 3.3.** Mô tả các tín hiệu của viterbi_top

| Tín hiệu | Hướng | Độ rộng | Mức tích cực | Giá trị Reset | Mô tả |
|---|---|---:|:---:|:---:|---|
| `clk` | `input` | 1 | Cạnh lên | `-` | Xung nhịp hệ thống |
| `rstn` | `input` | 1 | Mức thấp | `-` | Reset bất đồng bộ tích cực mức thấp |
| `viterbi_enable` | `input` | 1 | Mức cao | `-` | Tín hiệu kích hoạt bắt đầu giải mã khung mới khi mạch ở trạng thái `ST_IDLE` |
| `input_data[15:0]` | `input` | 16 | `-` | `-` | Khung mã hóa 16 bit đầu vào (thứ tự `MSB-first`, 8 cặp 2 bit) |
| `output_data[7:0]` | `output` | 8 | `-` | `8'h00` | Bản tin 8 bit sau giải mã (hợp lệ khi `output_done = 1`) |
| `output_done` | `output` | 1 | Mức cao | `1'b0` | Xung báo hoàn tất giải mã (độ rộng đúng 1 chu kỳ `clk`) |

### 3.1.3. Interface Operation & Timing

Hoạt động theo từng chu kỳ `clk` của `viterbi_top` được minh họa trên Hình 3.2 với khung vào `0xEF52` cho kết quả `0x9A`.

![Timing diagram hoạt động của viterbi_top](../diagrams/fig_2_1_top_timing.png)

**Hình 3.2.** Timing diagram hoạt động của viterbi_top (khung vào 0xEF52, đầu ra 0x9A)

Trình tự hoạt động chuẩn từ `C0` tới `C12` gồm các giai đoạn sau:

* **Reset (`C0`):** Khi `rstn = 0`, mạch đưa ngay `output_done = 0` và `output_data = 8'h00`. Sau khi đưa `rstn` lên mức `1` (`deassert reset`) ổn định trước cạnh lên cuối `C0`, mạch sẵn sàng nhận lệnh kích hoạt ở `C1`.
* **Kích hoạt và chốt khung (`C1` tới `C2`):** Ở `C1`, mạch ngoài đặt `viterbi_enable = 1` cùng khung mã hóa `input_data[15:0]` (`0xEF52`). Cạnh lên cuối `C1` lấy mẫu `viterbi_enable = 1` để chuyển sang trạng thái nạp khung `ST_LOAD` (`C2`), sau đó cạnh lên cuối `C2` mới chốt `input_data[15:0]` vào thanh ghi nội. Vì vậy `input_data[15:0]` phải giữ ổn định trong cả `C1` và `C2`; từ `C3` trở đi bus đầu vào có thể thay đổi tự do (`Don't Care`).
* **Giải mã tuần tự 8 bước (`C3` tới `C10`):** Bộ giải mã xử lý tuần tự 8 cặp bit trong 8 chu kỳ `clk` liên tiếp. Trong quá trình nạp và giải mã (`C2` tới `C10`), `output_done = 0`, còn giá trị trên `output_data[7:0]` (`01`, `02`, ..., `4D`) ở kiến trúc Baseline là đầu ra tổ hợp trung gian và chưa hợp lệ.
* **Xuất kết quả và Latency (`C11` tới `C12`):** Tại cạnh lên `clk` bắt đầu chu kỳ `C11` (sau **9 chu kỳ** kể từ cạnh cuối `C1`), mạch đưa `output_done` lên mức `1` trong đúng 1 chu kỳ (`C11`) và xuất bản tin hợp lệ `0x9A` trên `output_data[7:0]`. Mạch ngoài lấy mẫu `output_data[7:0]` tại cạnh lên cuối `C11`, tương ứng `Frame Latency` bằng **10 chu kỳ** `clk` kể từ cạnh lên cuối `C1`. Sang `C12`, `output_done` trở về `0`, còn `output_data[7:0]` tiếp tục giữ giá trị `0x9A` cho đến khi bắt đầu giải mã khung mới hoặc reset.

Các trường hợp biên của `viterbi_top` được xử lý theo quy ước trong Bảng 3.4.

**Bảng 3.4.** Xử lý các trường hợp biên của viterbi_top

| Trường hợp biên | Cách xử lý của mạch |
|---|---|
| `viterbi_enable = 1` khi mạch đang bận (`C2` tới `C10`, như xung tại `C6` kèm `0xAAAA` trên Hình 3.2) | Bị bỏ qua hoàn toàn, khung đang giải mã không bị ghi đè hay gián đoạn |
| `viterbi_enable = 1` tại chu kỳ `C11` (`output_done = 1`) hoặc giữ mức `1` liên tục | Trong `C11`, `FSM` đang ở trạng thái `ST_DONE` nên bỏ qua yêu cầu kích hoạt mới. Tại cạnh lên kết thúc `C11`, `FSM` chuyển về `ST_IDLE`. Khung tiếp theo chỉ được nhận sớm nhất từ `C12` (`Initiation Interval` tối thiểu là **11 chu kỳ** `clk`) |
| `rstn = 0` trong khi đang giải mã | Hủy khung đang giải mã (`async reset`), đưa ngay `output_done = 0` và `output_data = 8'h00` |
| Lấy mẫu `output_data[7:0]` khi `output_done = 0` | Dữ liệu trung gian trong `C3` tới `C10` chưa hợp lệ, mạch ngoài chỉ được đọc kết quả khi `output_done = 1` |
| Thay đổi `input_data[15:0]` từ `C3` trở đi | Không ảnh hưởng kết quả do khung 16 bit đã được chốt xong tại cạnh lên cuối `C2` |

## 3.2. Block fsm_controller

### 3.2.1. Function & Diagram

Khối `fsm_controller` điều khiển tuần tự quá trình giải mã bằng máy trạng thái `Moore FSM` 4 trạng thái, kết hợp với bộ đếm bước 3 bit (`Step Counter`) và thanh ghi dịch 16 bit (`Shift Register`) để chốt dữ liệu và trích từng cặp bit `rx_pair[1:0]`. Sơ đồ chuyển trạng thái `Moore FSM` được trình bày trong Hình 3.3 và kiến trúc chi tiết của khối trong Hình 3.4.

![Sơ đồ chuyển trạng thái Moore FSM của fsm_controller](../diagrams/fig_3_1_fsm_states.png)

**Hình 3.3.** Sơ đồ chuyển trạng thái Moore FSM của fsm_controller

![Sơ đồ kiến trúc của fsm_controller](../diagrams/fig_3_2_fsm_datapath.png)

**Hình 3.4.** Sơ đồ kiến trúc của fsm_controller

### 3.2.2. Block Interface

Các tín hiệu vào/ra của khối `fsm_controller` được mô tả trong Bảng 3.5. Bộ đếm `step_cnt[2:0]` và thanh ghi `in_shift_reg[15:0]` chỉ dùng nội bộ.

**Bảng 3.5.** Mô tả các tín hiệu của khối fsm_controller

| Tín hiệu | Hướng | Độ rộng | Giá trị Reset | Mô tả |
|---|---|---:|:---:|---|
| `clk` | `input` | 1 | `-` | Xung nhịp hệ thống (cạnh lên) |
| `rstn` | `input` | 1 | `-` | Reset bất đồng bộ tích cực mức thấp |
| `viterbi_enable` | `input` | 1 | `-` | Tín hiệu yêu cầu bắt đầu giải mã khi `FSM` ở `ST_IDLE` |
| `input_data[15:0]` | `input` | 16 | `-` | Khung mã hóa 16 bit đầu vào |
| `output_done` | `output` | 1 | `1'b0` | Đầu ra `Moore` báo hoàn tất khung (bằng `1` tại `ST_DONE`) |
| `init` | `output` | 1 | `1'b0` | Tín hiệu điều khiển khởi tạo (bằng `1` tại `ST_LOAD`) |
| `en` | `output` | 1 | `1'b0` | Tín hiệu cho phép giải mã 8 bước (bằng `1` tại `ST_DECODE`) |
| `rx_pair[1:0]` | `output` | 2 | `2'b00` | Cặp 2 bit trích từ `in_shift_reg[15:14]` đưa tới `bmu` |

Các `internal signals` của khối `fsm_controller` được liệt kê trong Bảng 3.6.

**Bảng 3.6.** Internal signals của khối fsm_controller

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `state[1:0]` | 2 | `reg` | Trạng thái hiện tại của `Moore FSM`, reset về `ST_IDLE` |
| `next_state[1:0]` | 2 | `reg` (tổ hợp) | Trạng thái kế tiếp từ `Next-State Logic` |
| `step_cnt[2:0]` | 3 | `reg` | Bộ đếm bước giải mã `0..7`, reset và `init` về `3'd0` |
| `in_shift_reg[15:0]` | 16 | `reg` | Thanh ghi chốt khung 16 bit và dịch trái 2 bit mỗi bước, reset về `16'h0000` |
| `cnt_done` | 1 | `wire` | Tín hiệu báo bước cuối (`step_cnt == 3'd7`) |

### 3.2.3. Operation & Logic

Máy trạng thái của `fsm_controller` hoạt động theo mô hình `Moore FSM` với ba thành phần chính:

* **Thanh ghi trạng thái (`State Reg [1:0]`):** Đặt về `ST_IDLE` bất đồng bộ khi `rstn = 0` và chuyển trạng thái đồng bộ tại cạnh lên `clk` khi `rstn = 1`.
* **Đầu ra `Moore`:** Ba tín hiệu điều khiển `output_done`, `init`, `en` được tạo trực tiếp bằng mạch tổ hợp chỉ phụ thuộc vào trạng thái hiện tại (Bảng 3.7).
* **Hàm chuyển trạng thái:** Quy tắc mã hóa `localparam [1:0]` được quy định trong Bảng 3.7 và hàm chuyển trạng thái theo đúng sơ đồ Hình 3.3 được đặc tả trong Bảng 3.8.

**Bảng 3.7.** Mã hóa trạng thái (localparam [1:0]) và đầu ra Moore của fsm_controller

| Trạng thái | Mã hóa | Ý nghĩa | `output_done` | `init` | `en` |
|---|:---:|---|:---:|:---:|:---:|
| `ST_IDLE` | `2'b00` | Chờ yêu cầu giải mã mới | `0` | `0` | `0` |
| `ST_LOAD` | `2'b01` | Nạp khung 16 bit và khởi tạo `acsu`, `smu_re` | `0` | `1` | `0` |
| `ST_DECODE` | `2'b10` | Giải mã tuần tự 8 bước (`step_cnt = 0..7`) | `0` | `0` | `1` |
| `ST_DONE` | `2'b11` | Báo hoàn tất khung trong 1 chu kỳ | `1` | `0` | `0` |

**Bảng 3.8.** Bảng chuyển trạng thái của Moore FSM trong fsm_controller

| Trạng thái hiện tại | Điều kiện | Trạng thái kế tiếp |
|---|---|---|
| *(Mọi trạng thái)* | `rstn == 0` *(async)* | `ST_IDLE` |
| `ST_IDLE` | `viterbi_enable == 1` | `ST_LOAD` |
| `ST_IDLE` | `viterbi_enable == 0` | `ST_IDLE` |
| `ST_LOAD` | `1` *(mặc định)* | `ST_DECODE` |
| `ST_DECODE` | `step_cnt == 3'd7` | `ST_DONE` |
| `ST_DECODE` | `step_cnt < 3'd7` | `ST_DECODE` |
| `ST_DONE` | `1` *(mặc định)* | `ST_IDLE` |

Hai thanh ghi dữ liệu nội bộ của `fsm_controller` gồm bộ đếm bước `step_cnt[2:0]` (`Cnt Reg`) và thanh ghi dịch khung `in_shift_reg[15:0]` (`Shift Reg`) cập nhật theo thứ tự ưu tiên `1..4` qua các nhánh `MUX 3:1` trên Hình 3.4, được đặc tả chi tiết trong Bảng 3.9.

**Bảng 3.9.** Bảng ưu tiên cập nhật hai thanh ghi dữ liệu trong fsm_controller

| Priority | Điều kiện | `step_cnt[2:0]` (`<=`) | `in_shift_reg[15:0]` (`<=`) |
|:---:|---|---|---|
| 1 | `rstn == 0` (`async`) | `3'd0` | `16'h0000` |
| 2 | `init == 1` (`ST_LOAD`) | `3'd0` | `input_data[15:0]` |
| 3 | `en == 1` (`ST_DECODE`) | `step_cnt + 3'd1` | `{in_shift_reg[13:0], 2'b00}` |
| 4 | Còn lại (`ST_IDLE`, `ST_DONE`) | `step_cnt` | `in_shift_reg` |

Cặp bit đầu ra `rx_pair[1:0]` đưa tới `bmu` được lấy trực tiếp từ 2 bit cao nhất `in_shift_reg[15:14]` (`MSB-first`). Tín hiệu báo hoàn tất 8 bước `cnt_done` được tạo bằng bộ so sánh `step_cnt == 3'd7`.

### 3.2.4. Timing

Hoạt động theo chu kỳ `clk` của `fsm_controller` với khung ví dụ `0xEF52` được minh họa trên Hình 3.5.

![Timing diagram hoạt động của khối fsm_controller](../diagrams/fig_3_3_fsm_timing.png)

**Hình 3.5.** Timing diagram hoạt động của khối fsm_controller với khung 0xEF52

Hoạt động theo từng chu kỳ `clk` của `fsm_controller` trên Hình 3.5 thể hiện hai đặc tính quan trọng:

* **Hiệu lực đầu ra `Moore`:** Các tín hiệu `init`, `en` và `output_done` chuyển mức ngay sau cạnh lên `clk` cập nhật `State Reg` và giữ ổn định trọn chu kỳ tương ứng (`init = 1` tại `C2`, `en = 1` từ `C3` tới `C10`, `output_done = 1` tại `C11`).
* **Bỏ qua kích hoạt khi đang bận:** Khi đang ở `ST_DECODE` (như xung `viterbi_enable = 1` kèm `0xAAAA` tại `C6`), `fsm_controller` bỏ qua kích hoạt mới để `step_cnt` tiếp tục đếm từ `0` tới `7` và `in_shift_reg` dịch trái hết 8 cặp `rx_pair[1:0]`.

## 3.3. Block bmu

### 3.3.1. Function & Diagram

Khối `bmu` là mạch tổ hợp tính khoảng cách Hamming giữa cặp 2 bit nhận được `rx_pair[1:0]` và 4 nhãn nhánh kỳ vọng (`expected symbol`) `00`, `01`, `10`, `11`. Sơ đồ mạch `gate-level` của `bmu` được trình bày trong Hình 3.6, dùng chung biểu thức $s = rx_1 \oplus rx_2$ để giảm số cổng logic.

![Sơ đồ mạch gate-level của khối bmu](../diagrams/fig_3_4_bmu_arch.png)

**Hình 3.6.** Sơ đồ mạch gate-level của khối bmu

### 3.3.2. Block Interface

Các tín hiệu vào/ra của khối `bmu` được mô tả trong Bảng 3.10. Vì `bmu` là mạch tổ hợp, khối không sử dụng xung nhịp và tín hiệu reset.

**Bảng 3.10.** Mô tả các tín hiệu của khối bmu

| Tín hiệu | Hướng | Độ rộng | Mô tả |
|---|---|---:|---|
| `rx_pair[1:0]` | `input` | 2 | Cặp 2 bit nhận được tại bước giải mã hiện tại (`rx1 = rx_pair[1]`, `rx2 = rx_pair[0]`) |
| `bm_00[1:0]` | `output` | 2 | Khoảng cách Hamming ứng với `expected symbol` `2'b00` |
| `bm_01[1:0]` | `output` | 2 | Khoảng cách Hamming ứng với `expected symbol` `2'b01` |
| `bm_10[1:0]` | `output` | 2 | Khoảng cách Hamming ứng với `expected symbol` `2'b10` |
| `bm_11[1:0]` | `output` | 2 | Khoảng cách Hamming ứng với `expected symbol` `2'b11` |

Các `internal signals` tổ hợp của khối `bmu` được liệt kê trong Bảng 3.11.

**Bảng 3.11.** Internal signals của khối bmu

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `rx1` | 1 | `wire` | Bit cao của cặp bit thu (`rx_pair[1]`) |
| `rx2` | 1 | `wire` | Bit thấp của cặp bit thu (`rx_pair[0]`) |
| `s` | 1 | `wire` | Biểu thức `XOR` dùng chung (`rx1 ^ rx2`) quyết định bit `[0]` của `bm_00..bm_11` |

### 3.3.3. Operation & Logic

Với $rx_1 =$ `rx_pair[1]` và $rx_2 =$ `rx_pair[0]`, biểu thức dùng chung $s = rx_1 \oplus rx_2$ quyết định bit thấp nhất `[0]` của cả 4 đầu ra `BM`. Bit cao `[1]` chỉ bằng `1` khi cả hai bit của `rx_pair[1:0]` đều sai khác với `expected symbol` tương ứng:

```math
s = rx_1 \oplus rx_2 \qquad \text{(3.1)}
```

```math
\text{bm\_00}[1:0] = \{rx_1 \land rx_2,\, s\} \qquad \text{(3.2)}
```

```math
\text{bm\_01}[1:0] = \{rx_1 \land \overline{rx_2},\, \overline{s}\} \qquad \text{(3.3)}
```

```math
\text{bm\_10}[1:0] = \{\overline{rx_1} \land rx_2,\, \overline{s}\} \qquad \text{(3.4)}
```

```math
\text{bm\_11}[1:0] = \{\overline{rx_1} \land \overline{rx_2},\, s\} \qquad \text{(3.5)}
```

`Truth Table` cho 4 tổ hợp của `rx_pair[1:0]` được trình bày trong Bảng 3.12.

**Bảng 3.12.** Truth Table của khối bmu

| `rx_pair[1:0]` | `s` | `bm_00[1:0]` | `bm_01[1:0]` | `bm_10[1:0]` | `bm_11[1:0]` |
|:---:|:---:|:---:|:---:|:---:|:---:|
| `2'b00` | `0` | `2'd0` (`00`) | `2'd1` (`01`) | `2'd1` (`01`) | `2'd2` (`10`) |
| `2'b01` | `1` | `2'd1` (`01`) | `2'd0` (`00`) | `2'd2` (`10`) | `2'd1` (`01`) |
| `2'b10` | `1` | `2'd1` (`01`) | `2'd2` (`10`) | `2'd0` (`00`) | `2'd1` (`01`) |
| `2'b11` | `0` | `2'd2` (`10`) | `2'd1` (`01`) | `2'd1` (`01`) | `2'd0` (`00`) |

### 3.3.4. Timing

Mạch `bmu` là mạch tổ hợp nên 4 giá trị `bm_00[1:0]..bm_11[1:0]` thay đổi theo `rx_pair[1:0]` sau trễ lan truyền tổ hợp (`combinational propagation delay`) và ổn định trong cùng chu kỳ `clk` để khối `acsu` lấy mẫu.

## 3.4. Block acsu

### 3.4.1. Function & Diagram

Khối `acsu` cộng các giá trị `BM` từ `bmu` vào `PM` của 4 trạng thái hiện tại, so sánh hai đường đi hội tụ tại mỗi nút để chọn `survivor path`, cập nhật 4 thanh ghi `Path Metric` `pm_s00..pm_s11[4:0]` và xuất vector quyết định `surv_dec[3:0]`. Kiến trúc tổng thể gồm 2 cặp Butterfly (4 nút `ACS_Node`) được trình bày trong Hình 3.7 và chi tiết phần cứng của một nút `ACS_Node` trong Hình 3.8.

![Kiến trúc 2 cặp Butterfly của khối acsu](../diagrams/fig_3_5_acsu_butterfly.png)

**Hình 3.7.** Kiến trúc 2 cặp Butterfly của khối acsu

![Sơ đồ chi tiết một nút ACS_Node](../diagrams/fig_3_6_acs_node_detail.png)

**Hình 3.8.** Sơ đồ chi tiết một nút ACS_Node

### 3.4.2. Block Interface

Các tín hiệu vào/ra của khối `acsu` được mô tả trong Bảng 3.13. Các thanh ghi `pm_s00[4:0]..pm_s11[4:0]` được đặt về `5'd0` khi `rstn = 0`, còn `surv_dec[3:0]` là đầu ra tổ hợp từ các bộ so sánh.

**Bảng 3.13.** Mô tả các tín hiệu của khối acsu

| Tín hiệu | Hướng | Độ rộng | Giá trị Reset | Mô tả |
|---|---|---:|:---:|---|
| `clk` | `input` | 1 | `-` | Xung nhịp hệ thống (cạnh lên) |
| `rstn` | `input` | 1 | `-` | Reset bất đồng bộ tích cực mức thấp |
| `init` | `input` | 1 | `-` | Xung khởi tạo giá trị `PM` khi bắt đầu giải mã |
| `en` | `input` | 1 | `-` | Tín hiệu cho phép cập nhật 4 thanh ghi `pm_s00..pm_s11[4:0]` theo chu kỳ |
| `bm_00[1:0]` | `input` | 2 | `-` | Giá trị `BM` ứng với `expected symbol` `2'b00` từ `bmu` |
| `bm_01[1:0]` | `input` | 2 | `-` | Giá trị `BM` ứng với `expected symbol` `2'b01` từ `bmu` |
| `bm_10[1:0]` | `input` | 2 | `-` | Giá trị `BM` ứng với `expected symbol` `2'b10` từ `bmu` |
| `bm_11[1:0]` | `input` | 2 | `-` | Giá trị `BM` ứng với `expected symbol` `2'b11` từ `bmu` |
| `surv_dec[3:0]` | `output` | 4 | `-` | Vector bit quyết định `survivor path` cho 4 trạng thái (`surv_dec[0..3]` ứng với $S_{00}..S_{11}$) |
| `pm_s00[4:0]` | `output` | 5 | `5'd0` | Thanh ghi `Path Metric` của trạng thái $S_{00}$ |
| `pm_s01[4:0]` | `output` | 5 | `5'd0` | Thanh ghi `Path Metric` của trạng thái $S_{01}$ |
| `pm_s10[4:0]` | `output` | 5 | `5'd0` | Thanh ghi `Path Metric` của trạng thái $S_{10}$ |
| `pm_s11[4:0]` | `output` | 5 | `5'd0` | Thanh ghi `Path Metric` của trạng thái $S_{11}$ |

Các `internal signals` tổ hợp của khối `acsu` được liệt kê trong Bảng 3.14.

**Bảng 3.14.** Internal signals của khối acsu

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `sum_a0[4:0]`<br>`sum_a1[4:0]`<br>`sum_a2[4:0]`<br>`sum_a3[4:0]` | 5 | `wire` | Tổng nhánh `A` (`SumA` trên Hình 3.8) của `ACS Node 0..3` ($S_{00}..S_{11}$), mở rộng không dấu `BM` lên 5 bit |
| `sum_b0[4:0]`<br>`sum_b1[4:0]`<br>`sum_b2[4:0]`<br>`sum_b3[4:0]` | 5 | `wire` | Tổng nhánh `B` (`SumB` trên Hình 3.8) của `ACS Node 0..3` ($S_{00}..S_{11}$), mở rộng không dấu `BM` lên 5 bit |
| `pm_next_s00[4:0]`<br>`pm_next_s01[4:0]`<br>`pm_next_s10[4:0]`<br>`pm_next_s11[4:0]` | 5 | `wire` | Giá trị `PM` kế tiếp (`pm_next` trên Hình 3.8) sau `MUX 2:1` cho 4 trạng thái $S_{00}..S_{11}$ |

### 3.4.3. Operation & Logic

Mỗi nút `ACS_Node` thực hiện phép toán `Add-Compare-Select` theo cấu trúc kết nối trellis ở Bảng 3.15 và quy tắc ở Bảng 3.16:

* **Cấu trúc nút `ACS_Node`:** Gồm hai bộ cộng không dấu 5 bit tính `SumA` và `SumB`, một bộ so sánh `SumA > SumB` và một bộ chọn `MUX 2:1`.
* **Quy tắc chọn nhánh và phá hòa:** Khi `SumA <= SumB`, bộ so sánh xuất `surv_dec[i] = 0` để chọn nhánh `A` (`predecessor state` nhỏ hơn) qua đầu vào `0` của `MUX 2:1`; khi `SumA > SumB`, đầu ra `surv_dec[i] = 1` chọn nhánh `B` qua đầu vào `1`.

**Bảng 3.15.** Kết nối hai nhánh hội tụ trên 4 nút của khối acsu

| Nút | Trạng thái đích | Tổng nhánh A (`SumA`) | Tổng nhánh B (`SumB`) | Bit quyết định |
|:---:|:---:|---|---|---|
| `ACS Node 0` | $S_{00}$ (`00`) | `pm_s00 + bm_00` | `pm_s01 + bm_11` | `surv_dec[0]` |
| `ACS Node 1` | $S_{01}$ (`01`) | `pm_s10 + bm_10` | `pm_s11 + bm_01` | `surv_dec[1]` |
| `ACS Node 2` | $S_{10}$ (`10`) | `pm_s00 + bm_11` | `pm_s01 + bm_00` | `surv_dec[2]` |
| `ACS Node 3` | $S_{11}$ (`11`) | `pm_s10 + bm_01` | `pm_s11 + bm_10` | `surv_dec[3]` |

**Bảng 3.16.** Quy tắc so sánh và chọn nhánh của mỗi nút ACS_Node

| Quan hệ (`SumA`, `SumB`) | Đầu ra `CMP` (`SumA > SumB`) / `surv_dec[i]` | Đầu ra `MUX` (`pm_next_sXX`) | Nhánh được chọn |
|:---:|:---:|:---:|---|
| `SumA < SumB` | `0` | `SumA` | Nhánh `A` (`predecessor state` nhỏ hơn) |
| `SumA == SumB` | `0` | `SumA` | `Tie-breaking`, ưu tiên nhánh `A` |
| `SumA > SumB` | `1` | `SumB` | Nhánh `B` |

Quy tắc cập nhật 4 thanh ghi `pm_s00[4:0]..pm_s11[4:0]` theo cạnh lên `clk` và reset bất đồng bộ tuân theo bảng ưu tiên trong Bảng 3.17.

**Bảng 3.17.** Bảng ưu tiên cập nhật thanh ghi Path Metric của acsu

| Priority | Điều kiện | Cập nhật thanh ghi (`<=`) |
|:---:|---|---|
| 1 | `rstn == 0` (`async`) | `pm_s00 <= 5'd0`<br>`pm_s01 <= 5'd0`<br>`pm_s10 <= 5'd0`<br>`pm_s11 <= 5'd0` |
| 2 | `init == 1` | `pm_s00 <= 5'd0`<br>`pm_s01 <= 5'd16`<br>`pm_s10 <= 5'd16`<br>`pm_s11 <= 5'd16` |
| 3 | `en == 1` | `pm_s00 <= pm_next_s00`<br>`pm_s01 <= pm_next_s01`<br>`pm_s10 <= pm_next_s10`<br>`pm_s11 <= pm_next_s11` |
| 4 | Còn lại | Giữ nguyên giá trị hiện tại của `pm_s00..pm_s11` |

Ở kiến trúc Baseline, việc chọn giá trị khởi tạo `PM = 16` và độ rộng 5 bit dựa trên ba phân tích sau:

* **Khởi tạo `PM = 16` để cố định trạng thái xuất phát $S_{00}$:** Bộ mã hóa luôn bắt đầu tại $S_{00}$ ở mốc $t_0$. Trong 8 bước giải mã, mỗi bước `BM` lớn nhất bằng `2` nên mọi đường đi xuất phát từ $S_{00}$ có tổng `PM` sau 8 bước không vượt quá $8 \times 2 = 16$. Khi khởi tạo `pm_s00 = 0` và 3 trạng thái còn lại bằng `16`, mọi đường đi không hợp lệ (`invalid paths`, không xuất phát từ $S_{00}$) luôn có $PM \ge 16$.
* **Các đường đi không hợp lệ bị loại hoàn toàn sau bước $t_2$:** Ở bước $t_1$, từ $S_{00}$ chỉ đi tới được $S_{00}$ và $S_{10}$, còn $S_{01}, S_{11}$ chỉ nhận đường đi từ các trạng thái có `PM` khởi tạo bằng `16` nên tại bước này có `PM` tối đa bằng `17` (vì với mọi cặp 2 bit thu `rx_pair[1:0]`, khoảng cách Hamming nhỏ nhất tới hai nhãn nhánh `2'b10` và `2'b01` không vượt quá `1`). Tới bước $t_2$, các đường đi xuất phát từ $S_{00}$ đã đi tới đủ cả 4 trạng thái với $PM \le 2 + 2 = 4 < 16$, nên toàn bộ đường đi không hợp lệ bị loại hoàn toàn sau $t_2$.
* **Vì sao 5 bit không bị tràn:** Trước khi so sánh tại bước $t_2$, phép cộng trung gian lớn nhất có thể xảy ra là $17 + 2 = 19$ (`SumA` hoặc `SumB`), còn sau $t_2$ giá trị `PM` của cả 4 trạng thái đều giảm xuống $\le 4$ rồi tăng tối đa không quá `16` tới cuối khung. Giá trị lớn nhất `19` nằm gọn trong dải số nguyên không dấu 5 bit (`0` tới `31`) nên không cần mạch bão hòa (`saturation`).

### 3.4.4. Timing

Hình 3.9 minh họa 4 giá trị thanh ghi `pm_s00..pm_s11[4:0]` và vector quyết định tổ hợp `surv_dec[3:0]` theo từng chu kỳ `clk` với khung `0xEF52` (trong đó `bm[00..11]` ghi gọn 4 chữ số theo thứ tự `bm_00, bm_01, bm_10, bm_11`).

![Timing diagram cập nhật Path Metric của khối acsu](../diagrams/fig_3_7_acsu_timing.png)

**Hình 3.9.** Timing diagram cập nhật Path Metric và surv_dec của khối acsu với khung 0xEF52

Diễn biến cập nhật `Path Metric` trên Hình 3.9 qua từng pha:

* **Tín hiệu quyết định tổ hợp (`C3` tới `C10`):** Vector `surv_dec[3:0]` được tính tổ hợp từ `pm_s00..pm_s11` và `bm_00..11` trong mỗi chu kỳ `en = 1`, sẵn sàng trước cạnh lên `clk` để `acsu` và `smu_re` cập nhật đồng thời.
* **Khởi tạo và loại đường không hợp lệ (`C3` tới `C5`):** `acsu` nạp `[0, 16, 16, 16]` tại đầu `C3` và đạt giá trị trung gian `[2, 17, 0, 17]` tại `C4`. Từ `C5`, các đường đi xuất phát từ trạng thái khác $S_{00}$ đã bị loại, 4 giá trị `PM` lần lượt là `[3, 0, 3, 2]`.
* **Kết thúc khung (`C11`):** Tại `C11`, khung kết thúc với trạng thái $S_{01}$ có `PM` nhỏ nhất (`pm_s01 = 0`).

## 3.5. Block smu_re

### 3.5.1. Function & Diagram

Khối `smu_re` áp dụng kiến trúc `Register Exchange` (`RE`) gồm 4 thanh ghi dịch 8 bit `REG_S00..REG_S11` và 4 bộ chọn `MUX 2:1` 7 bit để lưu trực tiếp chuỗi `survivor path` tương ứng 4 trạng thái. Sơ đồ khối của `smu_re` được trình bày trong Hình 3.10.

![Kiến trúc Register Exchange của khối smu_re](../diagrams/fig_3_8_smu_re_arch.png)

**Hình 3.10.** Kiến trúc Register Exchange của khối smu_re

### 3.5.2. Block Interface

Các tín hiệu vào/ra của khối `smu_re` được mô tả trong Bảng 3.18. Cả 4 thanh ghi `survivor path` được đặt về `8'h00` khi `rstn = 0`.

**Bảng 3.18.** Mô tả các tín hiệu của khối smu_re

| Tín hiệu | Hướng | Độ rộng | Giá trị Reset | Mô tả |
|---|---|---:|:---:|---|
| `clk` | `input` | 1 | `-` | Xung nhịp hệ thống (cạnh lên) |
| `rstn` | `input` | 1 | `-` | Reset bất đồng bộ tích cực mức thấp |
| `init` | `input` | 1 | `-` | Xung xóa 4 thanh ghi `survivor path` về `8'h00` khi bắt đầu giải mã |
| `en` | `input` | 1 | `-` | Tín hiệu cho phép dịch và cập nhật `survivor path` mỗi bước |
| `surv_dec[3:0]` | `input` | 4 | `-` | Vector bit quyết định `survivor path` từ khối `acsu` |
| `hist_s00[7:0]` | `output` | 8 | `8'h00` | Thanh ghi `survivor path` 8 bit của trạng thái $S_{00}$ |
| `hist_s01[7:0]` | `output` | 8 | `8'h00` | Thanh ghi `survivor path` 8 bit của trạng thái $S_{01}$ |
| `hist_s10[7:0]` | `output` | 8 | `8'h00` | Thanh ghi `survivor path` 8 bit của trạng thái $S_{10}$ |
| `hist_s11[7:0]` | `output` | 8 | `8'h00` | Thanh ghi `survivor path` 8 bit của trạng thái $S_{11}$ |

Các `internal signals` tổ hợp của khối `smu_re` được liệt kê trong Bảng 3.19.

**Bảng 3.19.** Internal signals của khối smu_re

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `next_hist_s00[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s00` sau `MUX 2:1` và ghép bit `1'b0` |
| `next_hist_s01[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s01` sau `MUX 2:1` và ghép bit `1'b0` |
| `next_hist_s10[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s10` sau `MUX 2:1` và ghép bit `1'b1` |
| `next_hist_s11[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s11` sau `MUX 2:1` và ghép bit `1'b1` |

### 3.5.3. Operation & Logic

Ở mỗi bước giải mã, `MUX 2:1` của từng trạng thái chọn 7 bit thấp `[6:0]` của thanh ghi `predecessor state` theo `surv_dec[i]`, dịch trái 1 vị trí và ghép thêm bit giải mã mới ($u = 0$ cho $S_{00}, S_{01}$ và $u = 1$ cho $S_{10}, S_{11}$) vào vị trí `[0]` theo Bảng 3.20.

**Bảng 3.20.** Quy tắc chọn và dịch bit của các thanh ghi survivor path trong smu_re

| Thanh ghi | Bit điều khiển | Giá trị khi `surv_dec[i] = 0` | Giá trị khi `surv_dec[i] = 1` | Bit ghép vào `[0]` |
|:---:|:---:|---|---|:---:|
| `REG_S00` (`hist_s00`) | `surv_dec[0]` | `{hist_s00[6:0], 1'b0}` | `{hist_s01[6:0], 1'b0}` | `1'b0` |
| `REG_S01` (`hist_s01`) | `surv_dec[1]` | `{hist_s10[6:0], 1'b0}` | `{hist_s11[6:0], 1'b0}` | `1'b0` |
| `REG_S10` (`hist_s10`) | `surv_dec[2]` | `{hist_s00[6:0], 1'b1}` | `{hist_s01[6:0], 1'b1}` | `1'b1` |
| `REG_S11` (`hist_s11`) | `surv_dec[3]` | `{hist_s10[6:0], 1'b1}` | `{hist_s11[6:0], 1'b1}` | `1'b1` |

Quy tắc cập nhật tuần tự của `REG_S00..REG_S11` theo thứ tự ưu tiên được đặc tả trong Bảng 3.21.

**Bảng 3.21.** Bảng ưu tiên cập nhật thanh ghi survivor path trong smu_re

| Priority | Điều kiện | Cập nhật thanh ghi (`<=`) |
|:---:|---|---|
| 1 | `rstn == 0` (`async`) | `hist_s00 <= 8'h00`<br>`hist_s01 <= 8'h00`<br>`hist_s10 <= 8'h00`<br>`hist_s11 <= 8'h00` |
| 2 | `init == 1` | `hist_s00 <= 8'h00`<br>`hist_s01 <= 8'h00`<br>`hist_s10 <= 8'h00`<br>`hist_s11 <= 8'h00` |
| 3 | `en == 1` | Cập nhật `hist_s00..hist_s11` theo kết quả dịch trái và ghép bit trong Bảng 3.20 |
| 4 | Còn lại | Giữ nguyên giá trị hiện tại của `hist_s00..hist_s11` |

### 3.5.4. Timing

Quá trình cập nhật song song 4 thanh ghi `hist_s00..hist_s11[7:0]` theo `surv_dec[3:0]` với khung ví dụ `0xEF52` được minh họa trên Hình 3.11.

![Timing diagram cập nhật survivor path của khối smu_re](../diagrams/fig_3_9_smu_timing.png)

**Hình 3.11.** Timing diagram cập nhật 4 thanh ghi survivor path của khối smu_re với khung 0xEF52

Diễn biến cập nhật thanh ghi trên Hình 3.11 gồm hai giai đoạn:

* **Xóa đồng bộ (`C2` tới đầu `C3`):** Khi `init = 1` trong `C2`, cạnh lên `clk` cuối `C2` (đầu `C3`) xóa đồng bộ cả 4 thanh ghi về `8'h00`.
* **Dịch và ghép bit (`C3` tới `C11`):** Trong 8 chu kỳ `en = 1` (`C3` tới `C10`), mỗi thanh ghi dịch trái 1 bit và sao chép `survivor path` từ `predecessor state` theo `surv_dec[3:0]` (Hình 3.11), đưa bit giải mã đầu tiên (`k = 0`) tới `bit[7]` và bit cuối (`k = 7`) vào `bit[0]` để đạt `[98, 9A, 99, 9B]` tại `C11`.

## 3.6. Block min_selector

### 3.6.1. Function & Diagram

Khối `min_selector` là mạch tổ hợp so sánh 4 giá trị `pm_s00[4:0]..pm_s11[4:0]` để tìm trạng thái có `PM` nhỏ nhất và xuất chuỗi `survivor path` 8 bit tương ứng ra `output_data[7:0]`. Sơ đồ cây so sánh 2 tầng (`2-level comparator tree`) và bộ chọn `MUX 4:1` được trình bày trong Hình 3.12.

![Sơ đồ cây so sánh 2 tầng và bộ chọn của khối min_selector](../diagrams/fig_3_10_min_selector.png)

**Hình 3.12.** Sơ đồ cây so sánh 2 tầng và bộ chọn của khối min_selector

### 3.6.2. Block Interface

Các tín hiệu vào/ra của khối `min_selector` được mô tả trong Bảng 3.22. Khối là mạch tổ hợp nên không dùng `clk` hay `rstn`.

**Bảng 3.22.** Mô tả các tín hiệu của khối min_selector

| Tín hiệu | Hướng | Độ rộng | Mô tả |
|---|---|---:|---|
| `pm_s00[4:0]` | `input` | 5 | Giá trị `PM` của trạng thái $S_{00}$ nhận từ khối `acsu` |
| `pm_s01[4:0]` | `input` | 5 | Giá trị `PM` của trạng thái $S_{01}$ nhận từ khối `acsu` |
| `pm_s10[4:0]` | `input` | 5 | Giá trị `PM` của trạng thái $S_{10}$ nhận từ khối `acsu` |
| `pm_s11[4:0]` | `input` | 5 | Giá trị `PM` của trạng thái $S_{11}$ nhận từ khối `acsu` |
| `hist_s00[7:0]` | `input` | 8 | Chuỗi `survivor path` 8 bit của $S_{00}$ nhận từ `smu_re` |
| `hist_s01[7:0]` | `input` | 8 | Chuỗi `survivor path` 8 bit của $S_{01}$ nhận từ `smu_re` |
| `hist_s10[7:0]` | `input` | 8 | Chuỗi `survivor path` 8 bit của $S_{10}$ nhận từ `smu_re` |
| `hist_s11[7:0]` | `input` | 8 | Chuỗi `survivor path` 8 bit của $S_{11}$ nhận từ `smu_re` |
| `output_data[7:0]` | `output` | 8 | Bản tin giải mã 8 bit ứng với trạng thái có `PM` nhỏ nhất |

Các `internal signals` tổ hợp của khối `min_selector` được liệt kê trong Bảng 3.23.

**Bảng 3.23.** Internal signals của khối min_selector

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `cmp_01` | 1 | `wire` | Kết quả so sánh tầng 1 `pm_s00 <= pm_s01` |
| `cmp_23` | 1 | `wire` | Kết quả so sánh tầng 1 `pm_s10 <= pm_s11` |
| `m01[4:0]` | 5 | `wire` | Giá trị `PM` nhỏ hơn giữa $S_{00}$ và $S_{01}$ |
| `m23[4:0]` | 5 | `wire` | Giá trị `PM` nhỏ hơn giữa $S_{10}$ và $S_{11}$ |
| `id01[1:0]` | 2 | `wire` | Mã trạng thái được chọn ở `CMP L1-A` (`2'b00` hoặc `2'b01`) |
| `id23[1:0]` | 2 | `wire` | Mã trạng thái được chọn ở `CMP L1-B` (`2'b10` hoặc `2'b11`) |
| `best[1:0]` | 2 | `wire` | Mã trạng thái chọn ở `CMP L2`, điều khiển `MUX 4:1` |

### 3.6.3. Operation & Logic

Cây so sánh 2 tầng gồm hai bộ so sánh tầng 1 chạy song song và tầng 2 chọn từ kết quả tầng 1, nhằm giảm số tầng logic nối tiếp và bảo đảm luật `tie-breaking` theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$ bằng phép so sánh `<=` theo Bảng 3.24:

* **Tầng 1 (`CMP L1-A` và `CMP L1-B`):** `CMP L1-A` kiểm tra `pm_s00 <= pm_s01` để xuất `(m01, id01)` với `id01 = 2'b00` nếu đúng và `2'b01` nếu sai. Tương tự, `CMP L1-B` kiểm tra `pm_s10 <= pm_s11` để xuất `(m23, id23)` với `id23 = 2'b10` hoặc `2'b11`.
* **Tầng 2 (`CMP L2`):** So sánh `m01 <= m23` để chọn mã trạng thái cuối cùng `best[1:0] = (m01 <= m23) ? id01 : id23`. Do dùng phép `<=` ở cả hai tầng, khi xảy ra trường hợp bằng `PM` (`tie`), $S_{00}$ luôn được ưu tiên hơn $S_{01}$, $S_{10}$ ưu tiên hơn $S_{11}$, và cặp $\lbrace S_{00}, S_{01} \rbrace$ ưu tiên hơn $\lbrace S_{10}, S_{11} \rbrace$.

**Bảng 3.24.** Quy tắc so sánh của bộ CMP trong khối min_selector

| So sánh (`A`, `B`) | `A <= B` | `PM` đầu ra | Mã trạng thái đầu ra |
|:---:|:---:|:---:|---|
| `A < B` | `1` | `A` | Mã trạng thái của `A` |
| `A == B` | `1` | `A` | Mã trạng thái của `A` (`tie-breaking`, ưu tiên `A`) |
| `A > B` | `0` | `B` | Mã trạng thái của `B` |

Bộ chọn `MUX 4:1` chọn đầu ra `output_data[7:0]` theo `best[1:0]` như Bảng 3.25.

**Bảng 3.25.** Bảng chọn đầu ra của bộ MUX 4:1 trong min_selector

| `best[1:0]` | Điều kiện chọn | `output_data[7:0]` |
|:---:|---|---|
| `2'b00` | `(m01 <= m23) && (pm_s00 <= pm_s01)` | `hist_s00[7:0]` |
| `2'b01` | `(m01 <= m23) && (pm_s00 > pm_s01)` | `hist_s01[7:0]` |
| `2'b10` | `(m01 > m23) && (pm_s10 <= pm_s11)` | `hist_s10[7:0]` |
| `2'b11` | `(m01 > m23) && (pm_s10 > pm_s11)` | `hist_s11[7:0]` |

### 3.6.4. Timing

Do là mạch tổ hợp, `output_data[7:0]` luôn xuất giá trị `hist_sXX[7:0]` ứng với trạng thái có `PM` hiện tại nhỏ nhất, và chỉ hợp lệ từ đầu chu kỳ `C11` khi `output_done = 1`.

## 3.7. Timing & Performance

### 3.7.1. Latency & Throughput

Các thông số `Latency` và `Throughput` của `viterbi_top` được tổng hợp trong Bảng 3.26.

**Bảng 3.26.** Thông số Latency và Throughput của viterbi_top

| Thông số | Giá trị | Mốc đo / Công thức |
|---|---|---|
| Processing Latency | 9 chu kỳ | Từ cạnh lên lấy mẫu `viterbi_enable = 1` (cuối `C1`) tới đầu `C11` (`output_done = 1`), gồm `1 ST_LOAD + 8 ST_DECODE` |
| Frame Latency | 10 chu kỳ | Từ cạnh lên lấy mẫu `viterbi_enable = 1` (cuối `C1`) tới cạnh lên cuối `C11` khi mạch ngoài chốt `output_data[7:0]` |
| Initiation Interval | 11 chu kỳ | Khoảng cách tối thiểu giữa hai khung liên tiếp: `1 ST_IDLE + 1 ST_LOAD + 8 ST_DECODE + 1 ST_DONE` |
| Max Throughput | `145,5 Mbps` | $8 / 11 \approx 0{,}727\text{ bit/cycle}$ tại $F_{\text{clk}} = 200\text{ MHz}$ |

### 3.7.2. RTL Register Resources

Tổng số bit thanh ghi mức `RTL` của kiến trúc Baseline trong `viterbi_top` được tổng hợp trong Bảng 3.27.

**Bảng 3.27.** Tổng hợp số bit thanh ghi RTL của kiến trúc Baseline

| Khối | Thanh ghi nội | Số bit RTL | Vai trò |
|---|---|---:|---|
| `fsm_controller` | `state[1:0]` (2 bit)<br>`step_cnt[2:0]` (3 bit)<br>`in_shift_reg[15:0]` (16 bit) | 21 | Điều khiển `Moore FSM`, nạp và dịch khung dữ liệu |
| `acsu` | `pm_s00[4:0]` (5 bit)<br>`pm_s01[4:0]` (5 bit)<br>`pm_s10[4:0]` (5 bit)<br>`pm_s11[4:0]` (5 bit) | 20 | Lưu `Path Metric` 4 trạng thái |
| `smu_re` | `hist_s00[7:0]` (8 bit)<br>`hist_s01[7:0]` (8 bit)<br>`hist_s10[7:0]` (8 bit)<br>`hist_s11[7:0]` (8 bit) | 32 | Lưu `survivor path` 4 trạng thái |
| `bmu`, `min_selector` | Mạch tổ hợp | 0 | Không dùng thanh ghi |
| **Tổng (`viterbi_top`)** | `-` | **73** | Tổng số bit thanh ghi mức `RTL` của Baseline |

*Ghi chú:* Số liệu trong Bảng 3.27 tính trực tiếp từ khai báo thanh ghi mức `RTL` (`RTL Register Bit Count`), chưa phải số Flip-Flop sau tổng hợp (`Synthesized FF Count`).
