# 3. RTL ARCHITECTURE AND DETAILED DESIGN

Chương 3 mô tả kiến trúc Baseline (V1) làm mốc so sánh, trình bày giao diện, chức năng và giản đồ thời gian của `viterbi_top` cùng 5 khối con (`fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`) theo bố cục đặc tả IP, kèm thống kê tài nguyên thanh ghi. Code RTL chính thức trong gói nộp là bản V5, gồm bốn thay đổi trình bày ở Chương 5.

## 3.1. Top-Level Architecture and Interfaces

Khối `viterbi_top` hoạt động đồng bộ theo cạnh lên xung nhịp (`clk`) với tín hiệu reset bất đồng bộ tích cực mức thấp (`rstn`), gồm 5 khối chức năng bên trong và 6 cổng tín hiệu cố định bên ngoài.

### 3.1.1. Internal Block Diagram and Interconnects

Sơ đồ khối chi tiết bên trong `viterbi_top` gồm 5 khối chức năng `fsm_controller`, `bmu`, `acsu`, `smu_re` và `min_selector` được trình bày trong Hình 3.1.

![Sơ đồ khối chi tiết của viterbi_top](../diagrams/fig_3_1_top_block.png)

**Hình 3.1.** Sơ đồ khối chi tiết của viterbi_top

Từ trái sang phải, `fsm_controller` cấp từng cặp bit cho `bmu`, `acsu` chọn nhánh để `smu_re` cập nhật survivor path, rồi `min_selector` chọn kết quả theo PM.

Chức năng của từng khối được tóm tắt trong Bảng 3.1.

**Bảng 3.1.** Tóm tắt chức năng các khối trong viterbi_top

| Khối | Loại mạch | Vai trò chính |
|---|---|---|
| `fsm_controller` | FSM (Moore FSM) | Nhận `viterbi_enable` và chốt `input_data[15:0]`, tách cặp bit `rx_pair[1:0]` theo từng bước, phát tín hiệu `init`/`en` và xung `output_done` |
| `bmu` | Tổ hợp | Tính 4 giá trị khoảng cách Hamming `bm_00..bm_11` cho cặp bit thu `rx_pair[1:0]` |
| `acsu` | Tuần tự + Tổ hợp | Cộng BM vào PM của 4 trạng thái, so sánh chọn survivor path tại mỗi nút để cập nhật PM mới và xuất `surv_dec[3:0]` |
| `smu_re` | Tuần tự | Lưu và cập nhật 4 chuỗi survivor path 8 bit `hist_s00..hist_s11` theo `surv_dec[3:0]` sau mỗi bước giải mã |
| `min_selector` | Tổ hợp | So sánh 4 giá trị PM ở bước cuối để chọn ra `output_data[7:0]` ứng với trạng thái có PM nhỏ nhất |

Quá trình giải mã một khung 16 bit diễn ra qua ba pha liên tiếp như sau:

* Khởi tạo khung (C2): Ở cạnh lên cuối C1, FSM nhận yêu cầu nếu `viterbi_enable = 1`. Trong C2, FSM đặt `init = 1`. Tại cạnh lên cuối C2, `fsm_controller` chốt `input_data[15:0]`, `acsu` khởi tạo PM và `smu_re` xóa lịch sử đường đi tại $t_0$.
* Giải mã 8 chu kỳ (C3 tới C10): Trong 8 chu kỳ tiếp theo (`en = 1`), `fsm_controller` lần lượt trích từng cặp 2 bit `rx_pair[1:0]` theo thứ tự MSB-first đưa tới `bmu` để tính `bm_00..bm_11`. Ở mỗi chu kỳ, `acsu` cộng các giá trị BM vào PM hiện tại, chọn survivor path cho từng trạng thái để cập nhật PM và xuất 4 bit quyết định `surv_dec[3:0]`, đồng thời `smu_re` cập nhật 4 thanh ghi survivor path 8 bit theo `surv_dec[3:0]`.
* Xuất kết quả (C11): Kết thúc bước thứ 8, `min_selector` so sánh 4 PM cuối cùng để xuất bản tin giải mã 8 bit ứng với trạng thái có PM nhỏ nhất ra `output_data[7:0]` và `fsm_controller` đưa `output_done` lên mức 1 báo hoàn tất.

Toàn bộ các dây nối giữa 5 khối và 6 cổng vào/ra của `viterbi_top` được tổng hợp trong Bảng 3.2.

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

| Tên tín hiệu | Hướng | Độ rộng | Mô tả chức năng |
|---|---|---:|---|
| `clk` | Input | 1 | Xung nhịp hệ thống kích hoạt cạnh lên |
| `rstn` | Input | 1 | Reset bất đồng bộ tích cực mức thấp |
| `viterbi_enable` | Input | 1 | Tín hiệu cho phép bắt đầu giải mã khung mới khi FSM ở `ST_IDLE` (tích cực mức cao) |
| `input_data[15:0]` | Input | 16 | Dữ liệu 16 bit đầu vào cần giải mã (MSB-first, 8 cặp 2 bit) |
| `output_data[7:0]` | Output | 8 | Dữ liệu 8 bit đã giải mã (hợp lệ khi `output_done = 1`; reset về `8'h00`) |
| `output_done` | Output | 1 | Xung báo hoàn tất giải mã (độ rộng 1 chu kỳ `clk`, tích cực mức cao; reset về `1'b0`) |

### 3.1.3. Interface Operation and Timing

Hoạt động theo từng chu kỳ `clk` của `viterbi_top` được minh họa trên Hình 3.2 với khung vào `0xEF52` cho kết quả `0x9A`.

![Timing diagram hoạt động của viterbi_top](../diagrams/fig_3_2_top_timing.png)

**Hình 3.2.** Timing diagram hoạt động của viterbi_top với khung 0xEF52

Trình tự hoạt động chuẩn từ C0 tới C12 gồm các giai đoạn sau:

* Reset (C0): Khi `rstn = 0`, mạch đưa ngay `output_done = 0` và `output_data = 8'h00`. Trong phép thử mẫu EF52 (`tb/tb_top/tb_viterbi_top.v`), `rstn` giữ mức 0 qua cạnh lên cuối C0 (5 ns) rồi lên mức 1 ở cạnh xuống 10 ns; mạch nhận `viterbi_enable = 1` ở cạnh lên 15 ns (cuối C1) và chốt `input_data` ở cạnh lên 25 ns (cuối C2).
* Kích hoạt và chốt khung (C1 tới C2): Tại cạnh lên cuối C1, FSM lấy mẫu `viterbi_enable = 1` và chuyển sang `ST_LOAD`. Bên gửi có thể hạ `viterbi_enable` trong C2 nhưng phải giữ `input_data[15:0]` (`0xEF52`) ổn định đến sau cạnh lên cuối C2 để mạch chốt đủ 16 bit. Từ C3, bên gửi có thể thay đổi dữ liệu trên bus đầu vào.
* Giải mã tuần tự 8 bước (C3 tới C10): Đầu C3, các thanh ghi PM chứa giá trị khởi tạo tại $t_0$. Trong C3, bộ giải mã xử lý cặp bit đầu tiên và chốt kết quả $t_1$ ở cạnh lên đầu C4. C4 xử lý cặp thứ hai để chuyển từ $t_1$ sang $t_2$. Tương tự, C10 xử lý cặp thứ tám và kết quả $t_8$ có ở đầu C11. Trong quá trình nạp và giải mã (C2 tới C10), `output_done = 0`, còn giá trị trên `output_data[7:0]` (01, 02, ..., 4D) ở kiến trúc Baseline là đầu ra tổ hợp trung gian và chưa hợp lệ.
* Xuất kết quả và Latency (C11 tới C12): Tại cạnh lên `clk` bắt đầu chu kỳ C11 (sau 9 chu kỳ kể từ cạnh cuối C1), mạch đưa `output_done` lên mức 1 trong đúng 1 chu kỳ (C11) và xuất bản tin hợp lệ `0x9A` trên `output_data[7:0]`. Mạch ngoài lấy mẫu `output_data[7:0]` tại cạnh lên cuối C11, tương ứng Frame Latency bằng 10 chu kỳ `clk` kể từ cạnh lên cuối C1. Sang C12, `output_done` trở về 0, còn `output_data[7:0]` tiếp tục giữ giá trị `0x9A` cho đến khi bắt đầu giải mã khung mới hoặc reset.

Các trường hợp biên của `viterbi_top` được xử lý theo quy ước trong Bảng 3.4.

**Bảng 3.4.** Xử lý các trường hợp biên của viterbi_top

| Trường hợp biên | Cách xử lý của mạch |
|---|---|
| `viterbi_enable = 1` khi mạch đang bận (C2 tới C10, như xung tại C6 kèm `0xAAAA` trên Hình 3.2) | FSM bỏ qua yêu cầu mới trong C2–C10. Bên gửi vẫn phải giữ ổn định `input_data` đến cạnh lên cuối C2. |
| `viterbi_enable = 1` tại chu kỳ C11 (`output_done = 1`) hoặc giữ mức 1 liên tục | FSM bỏ qua yêu cầu trong C11 và trở về `ST_IDLE` ở cuối C11. Nếu `viterbi_enable` vẫn ở mức 1, FSM nhận yêu cầu tiếp theo tại cạnh lên cuối C12, cách lần nhận trước 11 chu kỳ. Mạch chốt dữ liệu mới tại cạnh lên cuối C13. |
| `rstn = 0` trong khi đang giải mã | Hủy khung đang giải mã (async reset), đưa ngay `output_done = 0` và `output_data = 8'h00` |
| Lấy mẫu `output_data[7:0]` khi `output_done = 0` | Dữ liệu trung gian trong C3 tới C10 chưa hợp lệ, mạch ngoài chỉ được đọc kết quả khi `output_done = 1` |
| Thay đổi `input_data[15:0]` từ C3 trở đi | Không ảnh hưởng kết quả do khung 16 bit đã được chốt xong tại cạnh lên cuối C2 |

## 3.2. fsm_controller

### 3.2.1. Function and Architecture

Khối `fsm_controller` điều khiển tuần tự quá trình giải mã bằng Moore FSM 4 trạng thái, kết hợp với bộ đếm bước 3 bit (Step Counter) và thanh ghi dịch 16 bit (Shift Register) để chốt dữ liệu và trích từng cặp bit `rx_pair[1:0]`. Sơ đồ chuyển trạng thái Moore FSM được trình bày trong Hình 3.3 và kiến trúc chi tiết của khối trong Hình 3.4.

![Sơ đồ chuyển trạng thái Moore FSM của fsm_controller](../diagrams/fig_3_3_fsm_states.png)

**Hình 3.3.** Sơ đồ chuyển trạng thái Moore FSM của fsm_controller

![Sơ đồ kiến trúc của fsm_controller](../diagrams/fig_3_4_fsm_datapath.png)

**Hình 3.4.** Sơ đồ kiến trúc của fsm_controller

### 3.2.2. Block Interface

Các tín hiệu vào/ra của khối `fsm_controller` được mô tả trong Bảng 3.5. Bộ đếm `step_cnt[2:0]` và thanh ghi `in_shift_reg[15:0]` chỉ dùng nội bộ.

**Bảng 3.5.** Mô tả các tín hiệu của khối fsm_controller

| Tên tín hiệu | Hướng | Độ rộng | Mô tả chức năng |
|---|---|---:|---|
| `clk` | Input | 1 | Xung nhịp hệ thống kích hoạt cạnh lên |
| `rstn` | Input | 1 | Reset bất đồng bộ tích cực mức thấp |
| `viterbi_enable` | Input | 1 | Tín hiệu yêu cầu bắt đầu giải mã khi FSM ở `ST_IDLE` |
| `input_data[15:0]` | Input | 16 | Khung mã hóa 16 bit đầu vào |
| `output_done` | Output | 1 | Đầu ra Moore báo hoàn tất khung (bằng 1 tại `ST_DONE`; reset về `1'b0`) |
| `init` | Output | 1 | Tín hiệu điều khiển khởi tạo (bằng 1 tại `ST_LOAD`; reset về `1'b0`) |
| `en` | Output | 1 | Tín hiệu cho phép giải mã 8 bước (bằng 1 tại `ST_DECODE`; reset về `1'b0`) |
| `rx_pair[1:0]` | Output | 2 | Cặp 2 bit trích từ `in_shift_reg[15:14]` đưa tới `bmu` (reset về `2'b00`) |

Các tín hiệu nội bộ (internal signals) của khối `fsm_controller` được liệt kê trong Bảng 3.6.

**Bảng 3.6.** Tín hiệu nội bộ của khối fsm_controller

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `state[1:0]` | 2 | `reg` | Trạng thái hiện tại của Moore FSM, reset về `ST_IDLE` |
| `next_state[1:0]` | 2 | `reg` (tổ hợp) | Trạng thái kế tiếp từ Next-State Logic |
| `step_cnt[2:0]` | 3 | `reg` | Bộ đếm bước giải mã 0..7, reset và `init` về `3'd0` |
| `in_shift_reg[15:0]` | 16 | `reg` | Thanh ghi chốt khung 16 bit và dịch trái 2 bit mỗi bước, reset về `16'h0000` |
| `cnt_done` | 1 | `wire` | Tín hiệu báo bước cuối (`step_cnt == 3'd7`) |

### 3.2.3. Operation and Logic

Khối `fsm_controller` dùng Moore FSM 3 khối tách biệt để tránh truyền trực tiếp glitch từ `viterbi_enable` tới các đầu ra điều khiển. Trong Bảng 3.6, `next_state` khai báo kiểu `reg` để gán trong `always @(*)` nhưng được gán trên mọi nhánh nên tổng hợp thành mạch tổ hợp.

* Thanh ghi trạng thái (State Reg [1:0]): Đặt về `ST_IDLE` bất đồng bộ khi `rstn = 0` và chuyển trạng thái đồng bộ tại cạnh lên `clk` khi `rstn = 1`.
* Đầu ra Moore: Ba tín hiệu điều khiển `output_done`, `init`, `en` được tạo trực tiếp bằng mạch tổ hợp chỉ phụ thuộc vào trạng thái hiện tại (Bảng 3.7).
* Hàm chuyển trạng thái: Quy tắc mã hóa `localparam [1:0]` được quy định trong Bảng 3.7 và hàm chuyển trạng thái theo đúng sơ đồ Hình 3.3 được đặc tả trong Bảng 3.8.

**Bảng 3.7.** Mã hóa trạng thái và đầu ra Moore của fsm_controller

| Trạng thái | Mã hóa | Ý nghĩa | `output_done` | `init` | `en` |
|---|:---:|---|:---:|:---:|:---:|
| `ST_IDLE` | `2'b00` | Chờ yêu cầu giải mã mới | 0 | 0 | 0 |
| `ST_LOAD` | `2'b01` | Nạp khung 16 bit và khởi tạo `acsu`, `smu_re` | 0 | 1 | 0 |
| `ST_DECODE` | `2'b10` | Giải mã tuần tự 8 bước (`step_cnt = 0..7`) | 0 | 0 | 1 |
| `ST_DONE` | `2'b11` | Báo hoàn tất khung trong 1 chu kỳ | 1 | 0 | 0 |

**Bảng 3.8.** Chuyển trạng thái của Moore FSM trong fsm_controller

| Trạng thái hiện tại | Điều kiện | Trạng thái kế tiếp |
|---|---|---|
| (Mọi trạng thái) | `rstn == 0` (async) | `ST_IDLE` |
| `ST_IDLE` | `viterbi_enable == 1` | `ST_LOAD` |
| `ST_IDLE` | `viterbi_enable == 0` | `ST_IDLE` |
| `ST_LOAD` | 1 (mặc định) | `ST_DECODE` |
| `ST_DECODE` | `step_cnt == 3'd7` | `ST_DONE` |
| `ST_DECODE` | `step_cnt < 3'd7` | `ST_DECODE` |
| `ST_DONE` | 1 (mặc định) | `ST_IDLE` |

Hai thanh ghi dữ liệu nội bộ của `fsm_controller` gồm bộ đếm bước `step_cnt[2:0]` (Cnt Reg) và thanh ghi dịch khung `in_shift_reg[15:0]` (Shift Reg) cập nhật theo thứ tự ưu tiên 1..4 qua các nhánh MUX 3:1 trên Hình 3.4, được đặc tả chi tiết trong Bảng 3.9.

**Bảng 3.9.** Thứ tự ưu tiên cập nhật hai thanh ghi dữ liệu trong fsm_controller

| Mức ưu tiên | Điều kiện | `step_cnt[2:0]` (<=) | `in_shift_reg[15:0]` (<=) |
|:---:|---|---|---|
| 1 | `rstn == 0` (async) | `3'd0` | `16'h0000` |
| 2 | `init == 1` (`ST_LOAD`) | `3'd0` | `input_data[15:0]` |
| 3 | `en == 1` (`ST_DECODE`) | `step_cnt + 3'd1` | `{in_shift_reg[13:0], 2'b00}` |
| 4 | Còn lại (`ST_IDLE`, `ST_DONE`) | `step_cnt` | `in_shift_reg` |

Cặp bit đầu ra `rx_pair[1:0]` đưa tới `bmu` được lấy trực tiếp từ 2 bit cao nhất `in_shift_reg[15:14]` (MSB-first). Khi `step_cnt = 7`, `cnt_done` lên 1 để báo mạch đang xử lý cặp bit thứ tám. Ở cạnh lên kết thúc bước này, FSM chuyển sang `ST_DONE` và đưa `output_done` lên 1 trong C11.

Trên Hình 3.5, `q1`, `q0` mã hóa trạng thái FSM và `c2`, `c1`, `c0` là ba bit của `step_cnt`. Mỗi `cnt_inc[k]` là bit thứ `k` của kết quả tăng bộ đếm thêm một. Khi `step_cnt = 7`, tín hiệu phản hồi `cnt_done` lên mức 1 để FSM chuyển từ `ST_DECODE` sang `ST_DONE` ở cạnh lên kế tiếp.

![Mạch điều khiển Moore và bộ đếm bước 3 bit](../diagrams/fig_3_5_fsm_ctrl_cnt.png)

**Hình 3.5.** Mạch điều khiển Moore và bộ đếm bước 3 bit

Hình 3.6 tách các bit lẻ và chẵn thành hai hàng để thể hiện đường dịch từ bit `k` đến bit `k + 2`. Ký hiệu `in[k]` và `Q[k]` lần lượt chỉ `input_data[k]` và `in_shift_reg[k]`. Khi dịch, hai bit thấp nhất nhận 0. Hai bit `Q[15]` và `Q[14]` cung cấp cặp bit `rx_pair[1:0]` cho `bmu`.

![Mạch dịch trái hai bit của thanh ghi đầu vào](../diagrams/fig_3_6_fsm_shift.png)

**Hình 3.6.** Mạch dịch trái hai bit của thanh ghi đầu vào

### 3.2.4. Timing

Hoạt động theo chu kỳ `clk` của `fsm_controller` với khung ví dụ `0xEF52` được minh họa trên Hình 3.7.

![Timing diagram hoạt động của khối fsm_controller](../diagrams/fig_3_5_fsm_timing.png)

**Hình 3.7.** Timing diagram của fsm_controller với khung 0xEF52

Hình 3.7 cho thấy hai đặc tính của `fsm_controller`:

* Hiệu lực đầu ra Moore: Trong mô phỏng RTL, khi `rstn` duy trì ở mức 1, các tín hiệu `init`, `en` và `output_done` ổn định trong từng chu kỳ sau khi FSM cập nhật trạng thái tại cạnh lên của `clk` (`init = 1` tại C2, `en = 1` từ C3 tới C10, `output_done = 1` tại C11).
* Bỏ qua kích hoạt khi đang bận: Khi đang ở `ST_DECODE` (như xung `viterbi_enable = 1` kèm `0xAAAA` tại C6), `fsm_controller` bỏ qua kích hoạt mới để `step_cnt` tiếp tục đếm từ 0 tới 7 và `in_shift_reg` dịch trái hết 8 cặp `rx_pair[1:0]`.

## 3.3. bmu

### 3.3.1. Function and Architecture

Khối `bmu` là mạch tổ hợp tính khoảng cách Hamming giữa cặp 2 bit nhận được `rx_pair[1:0]` và 4 nhãn nhánh kỳ vọng (expected symbol) 00, 01, 10, 11. Như Hình 3.8 minh họa, `bmu` dùng chung biểu thức $s = \mathrm{rx}_{1} \oplus \mathrm{rx}_{2}$ để giảm số cổng logic.

![Sơ đồ khối bmu](../diagrams/fig_3_6_bmu_arch.png)

**Hình 3.8.** Sơ đồ khối bmu

### 3.3.2. Block Interface

Khối `bmu` là mạch tổ hợp, không sử dụng clock và reset. Bảng 3.10 liệt kê các cổng vào, ra của khối.

**Bảng 3.10.** Mô tả các tín hiệu của khối bmu

| Tên tín hiệu | Hướng | Độ rộng | Mô tả chức năng |
|---|---|---:|---|
| `rx_pair[1:0]` | Input | 2 | Cặp 2 bit nhận được tại bước giải mã hiện tại (`rx1 = rx_pair[1]`, `rx2 = rx_pair[0]`) |
| `bm_00[1:0]` | Output | 2 | Khoảng cách Hamming ứng với expected symbol `2'b00` |
| `bm_01[1:0]` | Output | 2 | Khoảng cách Hamming ứng với expected symbol `2'b01` |
| `bm_10[1:0]` | Output | 2 | Khoảng cách Hamming ứng với expected symbol `2'b10` |
| `bm_11[1:0]` | Output | 2 | Khoảng cách Hamming ứng với expected symbol `2'b11` |

Các tín hiệu nội bộ (internal signals) tổ hợp của khối `bmu` được liệt kê trong Bảng 3.11.

**Bảng 3.11.** Tín hiệu nội bộ của khối bmu

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| rx1 | 1 | `wire` | Bit cao của cặp bit thu (`rx_pair[1]`) |
| rx2 | 1 | `wire` | Bit thấp của cặp bit thu (`rx_pair[0]`) |
| `s` | 1 | `wire` | Biểu thức `XOR` dùng chung (rx1 ^ rx2) quyết định bit `[0]` của `bm_00..bm_11` |

### 3.3.3. Operation and Logic

Gọi $\mathrm{rx}_{1}$ và $\mathrm{rx}_{2}$ lần lượt là `rx_pair[1]` và `rx_pair[0]`. Với nhãn nhánh $(c_1,c_2)$, đặt $e_1 = \mathrm{rx}_{1} \oplus c_1$ và $e_2 = \mathrm{rx}_{2} \oplus c_2$. Mỗi $e_i$ bằng 1 khi bit nhận được khác bit kỳ vọng ở vị trí tương ứng. Theo (2.5), khoảng cách Hamming là tổng số bit sai khác, nên $\mathrm{BM} = e_1 + e_2$.

Tổng này nhận một trong ba giá trị 0, 1 hoặc 2, tương ứng với `00`, `01` và `10`. Theo nguyên lý của Half Adder, bit thấp $\mathrm{BM}[0] = e_1 \oplus e_2$ bằng 1 khi đúng một bit sai khác, còn bit nhớ $\mathrm{BM}[1] = e_1 \land e_2$ bằng 1 khi cả hai bit đều sai khác.

Do đó, $\mathrm{BM}[0] = (\mathrm{rx}_{1} \oplus \mathrm{rx}_{2}) \oplus (c_1 \oplus c_2)$. Đặt $s = \mathrm{rx}_{1} \oplus \mathrm{rx}_{2}$.

Với nhãn `00` hoặc `11`, hai bit của nhãn giống nhau nên bit thấp bằng $s$. Với nhãn `01` hoặc `10`, bit thấp bằng $\overline{s}$. Thay từng nhãn vào biểu thức của bit nhớ rồi ghép hai bit theo thứ tự `{BM[1], BM[0]}` trong Verilog, ta thu được (3.2)–(3.5).

```math
s = \mathrm{rx}_{1} \oplus \mathrm{rx}_{2} \qquad \text{(3.1)}
```

```math
\mathrm{bm}_{00}[1:0] = \{\mathrm{rx}_{1} \land \mathrm{rx}_{2},\, s\} \qquad \text{(3.2)}
```

```math
\mathrm{bm}_{01}[1:0] = \{\mathrm{rx}_{1} \land \overline{\mathrm{rx}_{2}},\, \overline{s}\} \qquad \text{(3.3)}
```

```math
\mathrm{bm}_{10}[1:0] = \{\overline{\mathrm{rx}_{1}} \land \mathrm{rx}_{2},\, \overline{s}\} \qquad \text{(3.4)}
```

```math
\mathrm{bm}_{11}[1:0] = \{\overline{\mathrm{rx}_{1}} \land \overline{\mathrm{rx}_{2}},\, s\} \qquad \text{(3.5)}
```

Bảng chân lý cho 4 tổ hợp của `rx_pair[1:0]` được trình bày trong Bảng 3.12.

**Bảng 3.12.** Giá trị BM theo cặp bit nhận tại bmu

| `rx_pair[1:0]` | `s` | `bm_00[1:0]` | `bm_01[1:0]` | `bm_10[1:0]` | `bm_11[1:0]` |
|:---:|:---:|:---:|:---:|:---:|:---:|
| `2'b00` | 0 | `2'd0` (00) | `2'd1` (01) | `2'd1` (01) | `2'd2` (10) |
| `2'b01` | 1 | `2'd1` (01) | `2'd0` (00) | `2'd2` (10) | `2'd1` (01) |
| `2'b10` | 1 | `2'd1` (01) | `2'd2` (10) | `2'd0` (00) | `2'd1` (01) |
| `2'b11` | 0 | `2'd2` (10) | `2'd1` (01) | `2'd1` (01) | `2'd0` (00) |

Hình 3.9 cho thấy bốn nhánh dùng chung kết quả XOR `s` và tín hiệu đảo của `s` để tạo bit thấp của từng BM. Bit cao bằng 1 khi cả hai bit nhận được đều khác nhãn nhánh. Các ô `[1]` và `[0]` chỉ vị trí của từng bit trên bus đầu ra.

![Mạch tính bốn giá trị Branch Metric](../diagrams/fig_3_9_bmu_gate.png)

**Hình 3.9.** Mạch tính bốn giá trị Branch Metric

### 3.3.4. Timing

`bmu` tính bốn giá trị BM từ `rx_pair[1:0]` bằng logic tổ hợp. Trong cùng chu kỳ, `acsu` dùng các BM này để tính PM mới và chọn nhánh cho từng trạng thái. Tại cạnh lên cuối mỗi bước, `acsu` chốt PM và `smu_re` cập nhật lịch sử đường đi tương ứng.

## 3.4. acsu

### 3.4.1. Function and Architecture

Khối `acsu` cộng các giá trị BM từ `bmu` vào PM của 4 trạng thái hiện tại, so sánh hai đường đi hội tụ tại mỗi nút để chọn survivor path, cập nhật 4 thanh ghi Path Metric `pm_s00..pm_s11[4:0]` và xuất vector quyết định `surv_dec[3:0]`. Kiến trúc tổng thể gồm 2 cặp Butterfly (4 nút ACS, ký hiệu `ACS_Node` trên sơ đồ) được trình bày trong Hình 3.10 và chi tiết phần cứng của một nút ACS trong Hình 3.11.

![Kiến trúc 2 cặp Butterfly của khối acsu](../diagrams/fig_3_7_acsu_butterfly.png)

**Hình 3.10.** Kiến trúc 2 cặp Butterfly của khối acsu

![Sơ đồ chi tiết một nút ACS](../diagrams/fig_3_8_acs_node_detail.png)

**Hình 3.11.** Sơ đồ chi tiết một nút ACS

### 3.4.2. Block Interface

Các tín hiệu vào/ra của khối `acsu` được mô tả trong Bảng 3.13. Các thanh ghi `pm_s00[4:0]..pm_s11[4:0]` được đặt về `5'd0` khi `rstn = 0`, còn `surv_dec[3:0]` là đầu ra tổ hợp từ các bộ so sánh.

**Bảng 3.13.** Mô tả các tín hiệu của khối acsu

| Tên tín hiệu | Hướng | Độ rộng | Mô tả chức năng |
|---|---|---:|---|
| `clk` | Input | 1 | Xung nhịp hệ thống kích hoạt cạnh lên |
| `rstn` | Input | 1 | Reset bất đồng bộ tích cực mức thấp |
| `init` | Input | 1 | Xung khởi tạo giá trị PM khi bắt đầu giải mã |
| `en` | Input | 1 | Tín hiệu cho phép cập nhật 4 thanh ghi `pm_s00..pm_s11[4:0]` theo chu kỳ |
| `bm_00[1:0]` | Input | 2 | Giá trị BM ứng với expected symbol `2'b00` từ `bmu` |
| `bm_01[1:0]` | Input | 2 | Giá trị BM ứng với expected symbol `2'b01` từ `bmu` |
| `bm_10[1:0]` | Input | 2 | Giá trị BM ứng với expected symbol `2'b10` từ `bmu` |
| `bm_11[1:0]` | Input | 2 | Giá trị BM ứng với expected symbol `2'b11` từ `bmu` |
| `surv_dec[3:0]` | Output | 4 | Vector bit quyết định survivor path cho 4 trạng thái (`surv_dec[0..3]` ứng với $S_{00}, \ldots, S_{11}$) |
| `pm_s00[4:0]` | Output | 5 | Thanh ghi Path Metric của trạng thái $S_{00}$ (reset về `5'd0`) |
| `pm_s01[4:0]` | Output | 5 | Thanh ghi Path Metric của trạng thái $S_{01}$ (reset về `5'd0`) |
| `pm_s10[4:0]` | Output | 5 | Thanh ghi Path Metric của trạng thái $S_{10}$ (reset về `5'd0`) |
| `pm_s11[4:0]` | Output | 5 | Thanh ghi Path Metric của trạng thái $S_{11}$ (reset về `5'd0`) |

Các tín hiệu nội bộ (internal signals) tổ hợp của khối `acsu` được liệt kê trong Bảng 3.14.

**Bảng 3.14.** Tín hiệu nội bộ của khối acsu

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `sum_a0[4:0]`<br>`sum_a1[4:0]`<br>`sum_a2[4:0]`<br>`sum_a3[4:0]` | 5 | `wire` | Tổng nhánh A (`SumA` trên Hình 3.11) của ACS Node 0..3 ($S_{00}, \ldots, S_{11}$), mở rộng không dấu BM lên 5 bit |
| `sum_b0[4:0]`<br>`sum_b1[4:0]`<br>`sum_b2[4:0]`<br>`sum_b3[4:0]` | 5 | `wire` | Tổng nhánh B (`SumB` trên Hình 3.11) của ACS Node 0..3 ($S_{00}, \ldots, S_{11}$), mở rộng không dấu BM lên 5 bit |
| `pm_next_s00[4:0]`<br>`pm_next_s01[4:0]`<br>`pm_next_s10[4:0]`<br>`pm_next_s11[4:0]` | 5 | `wire` | Giá trị PM kế tiếp (`pm_next` trên Hình 3.11) sau MUX 2:1 cho 4 trạng thái $S_{00}, \ldots, S_{11}$ |

### 3.4.3. Operation and Logic

Từ (2.3) và (2.4), nếu trạng thái đích là $(a,b)$ thì bit vừa giải mã bằng $a$ và bit đầu của trạng thái trước bằng $b$. Bit còn lại của trạng thái trước đã bị dịch ra, nên hai tiền nhiệm có thể là $(b,0)$ và $(b,1)$. Thay lần lượt hai giá trị này vào (2.1) và (2.2) cho biết mỗi bộ cộng cần lấy BM nào.

Chẳng hạn, đích `01` có $a=0$ và $b=1$. Hai tiền nhiệm là `10` và `11`, với nhãn tương ứng `10` và `01`. Khi đích đổi thành `11`, bit vào đổi từ 0 thành 1 nên cả hai bit trên mỗi nhãn đều đảo. Hai tiền nhiệm vẫn giữ nguyên, còn hai BM đổi chỗ. Hai nút ACS dùng chung một cặp PM và nối chéo hai BM tạo thành một butterfly. Cặp đích `00` và `10` tạo butterfly còn lại với hai tiền nhiệm `00` và `01`, như minh họa trên Hình 3.12.

![Cấu trúc 2 cặp Butterfly và ánh xạ sang 4 nút ACS](../diagrams/fig_3_9_butterfly_pair.png)

**Hình 3.12.** Cấu trúc 2 cặp Butterfly và ánh xạ sang 4 nút ACS

Trong ví dụ ở mục 2.1.2, tại $t_3$, nút ACS của $S_{00}$ chọn nhánh từ $S_{01}$ nên `surv_dec[0] = 1`. Bảng 3.15 và Bảng 3.16 mô tả kết nối và quy tắc chọn nhánh cho cả bốn nút ACS:

* Cấu trúc nút ACS: Gồm hai bộ cộng không dấu 5 bit tính `SumA` và `SumB`, một bộ so sánh `SumA > SumB` và một MUX 2:1.
* Quy tắc chọn nhánh và phá hòa: Khi `SumA <= SumB`, bộ so sánh xuất `surv_dec[i] = 0` để chọn nhánh A (predecessor state nhỏ hơn) qua đầu vào 0 của MUX 2:1; khi `SumA > SumB`, đầu ra `surv_dec[i] = 1` chọn nhánh B qua đầu vào 1.

**Bảng 3.15.** Kết nối hai nhánh hội tụ trên 4 nút của khối acsu

| Nút | Trạng thái đích | Tổng nhánh A (`SumA`) | Tổng nhánh B (`SumB`) | Bit quyết định |
|:---:|:---:|---|---|---|
| ACS Node 0 | $S_{00}$ (00) | `pm_s00 + bm_00` | `pm_s01 + bm_11` | `surv_dec[0]` |
| ACS Node 1 | $S_{01}$ (01) | `pm_s10 + bm_10` | `pm_s11 + bm_01` | `surv_dec[1]` |
| ACS Node 2 | $S_{10}$ (10) | `pm_s00 + bm_11` | `pm_s01 + bm_00` | `surv_dec[2]` |
| ACS Node 3 | $S_{11}$ (11) | `pm_s10 + bm_01` | `pm_s11 + bm_10` | `surv_dec[3]` |

**Bảng 3.16.** Quy tắc so sánh và chọn nhánh của mỗi nút ACS

| Quan hệ (`SumA`, `SumB`) | Đầu ra `CMP` (`SumA > SumB`) / `surv_dec[i]` | Đầu ra `MUX` (`pm_next_sXX`) | Nhánh được chọn |
|:---:|:---:|:---:|---|
| `SumA < SumB` | 0 | `SumA` | Nhánh A (predecessor state nhỏ hơn) |
| `SumA == SumB` | 0 | `SumA` | Tie-breaking, ưu tiên nhánh A |
| `SumA > SumB` | 1 | `SumB` | Nhánh B |

Quy tắc cập nhật 4 thanh ghi `pm_s00[4:0]..pm_s11[4:0]` theo cạnh lên `clk` và reset bất đồng bộ tuân theo bảng ưu tiên trong Bảng 3.17.

**Bảng 3.17.** Thứ tự ưu tiên cập nhật thanh ghi Path Metric của acsu

| Mức ưu tiên | Điều kiện | Cập nhật thanh ghi (<=) |
|:---:|---|---|
| 1 | `rstn == 0` (async) | `pm_s00 <= 5'd0`<br>`pm_s01 <= 5'd0`<br>`pm_s10 <= 5'd0`<br>`pm_s11 <= 5'd0` |
| 2 | `init == 1` | `pm_s00 <= 5'd0`<br>`pm_s01 <= 5'd16`<br>`pm_s10 <= 5'd16`<br>`pm_s11 <= 5'd16` |
| 3 | `en == 1` | `pm_s00 <= pm_next_s00`<br>`pm_s01 <= pm_next_s01`<br>`pm_s10 <= pm_next_s10`<br>`pm_s11 <= pm_next_s11` |
| 4 | Còn lại | Giữ nguyên giá trị hiện tại của `pm_s00..pm_s11` |

Ở kiến trúc Baseline, việc chọn giá trị khởi tạo PM = 16 và độ rộng 5 bit dựa trên ba phân tích sau:

* Khởi tạo PM = 16 để cố định trạng thái xuất phát $S_{00}$: Bộ mã hóa luôn bắt đầu tại $S_{00}$ ở mốc $t_0$. Trong 8 bước giải mã, mỗi bước BM lớn nhất bằng 2 nên mọi đường đi xuất phát từ $S_{00}$ có tổng PM sau 8 bước không vượt quá $8 \times 2 = 16$. Khi khởi tạo `pm_s00 = 0` và 3 trạng thái còn lại bằng 16, mọi đường đi không hợp lệ (invalid paths, không xuất phát từ $S_{00}$) luôn có $\mathrm{PM} \ge 16$.
* Các đường đi không hợp lệ bị loại hoàn toàn sau bước $t_2$: Ở bước $t_1$, từ $S_{00}$ chỉ đi tới được $S_{00}$ và $S_{10}$, còn $S_{01}, S_{11}$ chỉ nhận đường đi từ các trạng thái có PM khởi tạo bằng 16 nên tại bước này có PM tối đa bằng 17. Với mọi cặp 2 bit thu `rx_pair[1:0]`, khoảng cách Hamming nhỏ nhất tới hai nhãn nhánh `2'b10` và `2'b01` không vượt quá 1. Tới bước $t_2$, các đường đi xuất phát từ $S_{00}$ đã đi tới đủ cả 4 trạng thái với $\mathrm{PM} \le 2 + 2 = 4 < 16$, nên toàn bộ đường đi không hợp lệ bị loại sau $t_2$.
* Vì sao 5 bit không bị tràn: Trước khi so sánh tại bước $t_2$, phép cộng trung gian lớn nhất có thể xảy ra là $17 + 2 = 19$ (`SumA` hoặc `SumB`). Tại bước $t_2$, giá trị PM của cả 4 trạng thái đều không vượt quá 4. Đến cuối khung, PM không vượt quá 16. Vì $2^4 - 1 = 15 < 19 \le 2^5 - 1 = 31$, cần ít nhất 5 bit không dấu để biểu diễn đầy đủ các tổng ứng viên của Baseline mà không cần mạch bão hòa (saturation).

Trên Hình 3.13, `pa`, `pb` là PM của hai trạng thái tiền nhiệm, còn `ba`, `bb` là BM tương ứng. Hai bộ cộng tạo các tổng `sa` và `sb`. Bit `surv_dec` của nút chỉ bằng 1 khi `sa > sb`, nên nếu hai tổng bằng nhau, mạch chọn nhánh A. Khi `init = 1`, bốn bit thấp của PM nhận 0. Bit khởi tạo `init_b4` bằng 0 tại nút `00` và bằng 1 tại ba nút còn lại.

![Mạch cộng, so sánh và chọn tại một nút ACS](../diagrams/fig_3_13_acsu_node_gate.png)

**Hình 3.13.** Mạch cộng, so sánh và chọn tại một nút ACS

### 3.4.4. Timing

Trong C3, `acsu` dùng PM đã chốt tại $t_0$ để tính tổ hợp `surv_dec`; tại cạnh lên cuối C3, `acsu` chốt PM tại $t_1$ và `smu_re` cập nhật chuỗi bit theo nhánh vừa chọn. Hình 3.14 minh họa 4 giá trị thanh ghi `pm_s00..pm_s11[4:0]` và vector quyết định tổ hợp `surv_dec[3:0]` theo từng chu kỳ `clk` với khung `0xEF52` (trong đó `bm[00..11]` ghi gọn 4 chữ số theo thứ tự `bm_00, bm_01, bm_10, bm_11`).

![Timing diagram cập nhật Path Metric của khối acsu](../diagrams/fig_3_9_acsu_timing.png)

**Hình 3.14.** Timing diagram hoạt động của khối acsu với khung 0xEF52

Diễn biến cập nhật Path Metric trên Hình 3.14 qua từng pha:

* Tín hiệu quyết định tổ hợp (C3 tới C10): Vector `surv_dec[3:0]` được tính tổ hợp từ `pm_s00..pm_s11` và `bm_00..11` trong mỗi chu kỳ `en = 1`, sẵn sàng trước cạnh lên `clk` để `acsu` và `smu_re` cập nhật đồng thời.
* Cập nhật PM từ C3 đến C5. Đầu C3, `acsu` nạp PM theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$ với giá trị `[0, 16, 16, 16]`. Bước $t_1$ xử lý cặp `11`, nên BM của các nhãn `00, 01, 10, 11` lần lượt là `[2, 1, 1, 0]`. Với đích $S_{10}$, nút ACS chọn $\min(0+0,16+2)=0$. Đầu C4, bốn PM là `[2, 17, 0, 17]`.
* Ở $t_2$, cặp nhận là `10`. Hai nhánh đến $S_{01}$ từ $S_{10}$ và $S_{11}$ có nhãn `10` và `01`, nên PM mới là $\min(0+0,17+2)=0$. Tại C5, bốn PM là `[3, 0, 3, 2]` và mọi đường xuất phát sai đã bị loại. Tại C6, PM đổi thành `[0, 3, 2, 3]`. Trên waveform, kết quả bước $t_k$ xuất hiện ở đầu chu kỳ $C_{k+3}$ với $1 \le k \le 8$.
* Kết thúc khung (C11): Tại C11, khung kết thúc với trạng thái $S_{01}$ có PM nhỏ nhất (`pm_s01 = 0`).

## 3.5. smu_re

### 3.5.1. Function and Architecture

Khối `smu_re` áp dụng kiến trúc Register Exchange (RE) gồm 4 thanh ghi dịch 8 bit `REG_S00..REG_S11` và 4 MUX 2:1 7 bit để lưu trực tiếp chuỗi survivor path tương ứng 4 trạng thái. Sơ đồ khối của `smu_re` được trình bày trong Hình 3.15.

![Kiến trúc Register Exchange của khối smu_re](../diagrams/fig_3_10_smu_re_arch.png)

**Hình 3.15.** Kiến trúc Register Exchange của khối smu_re

### 3.5.2. Block Interface

Các tín hiệu vào/ra của khối `smu_re` được mô tả trong Bảng 3.18. Cả 4 thanh ghi survivor path được đặt về `8'h00` khi `rstn = 0`.

**Bảng 3.18.** Mô tả các tín hiệu của khối smu_re

| Tên tín hiệu | Hướng | Độ rộng | Mô tả chức năng |
|---|---|---:|---|
| `clk` | Input | 1 | Xung nhịp hệ thống kích hoạt cạnh lên |
| `rstn` | Input | 1 | Reset bất đồng bộ tích cực mức thấp |
| `init` | Input | 1 | Xung xóa 4 thanh ghi survivor path về `8'h00` khi bắt đầu giải mã |
| `en` | Input | 1 | Tín hiệu cho phép dịch và cập nhật survivor path mỗi bước |
| `surv_dec[3:0]` | Input | 4 | Vector bit quyết định survivor path từ khối `acsu` |
| `hist_s00[7:0]` | Output | 8 | Thanh ghi survivor path 8 bit của trạng thái $S_{00}$ (reset về `8'h00`) |
| `hist_s01[7:0]` | Output | 8 | Thanh ghi survivor path 8 bit của trạng thái $S_{01}$ (reset về `8'h00`) |
| `hist_s10[7:0]` | Output | 8 | Thanh ghi survivor path 8 bit của trạng thái $S_{10}$ (reset về `8'h00`) |
| `hist_s11[7:0]` | Output | 8 | Thanh ghi survivor path 8 bit của trạng thái $S_{11}$ (reset về `8'h00`) |

Các tín hiệu nội bộ (internal signals) tổ hợp của khối `smu_re` được liệt kê trong Bảng 3.19.

**Bảng 3.19.** Tín hiệu nội bộ của khối smu_re

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `next_hist_s00[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s00` sau MUX 2:1 và ghép bit `1'b0` |
| `next_hist_s01[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s01` sau MUX 2:1 và ghép bit `1'b0` |
| `next_hist_s10[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s10` sau MUX 2:1 và ghép bit `1'b1` |
| `next_hist_s11[7:0]` | 8 | `wire` | Đầu vào cập nhật cho `hist_s11` sau MUX 2:1 và ghép bit `1'b1` |

### 3.5.3. Operation and Logic

Với mỗi trạng thái đích, `surv_dec[i]` điều khiển MUX 2:1 để chọn lịch sử đường đi của một trong hai trạng thái tiền nhiệm. Khối `smu_re` lấy các bit `[6:0]` của lịch sử đã chọn và ghép bit mới ($u = 0$ cho $S_{00}, S_{01}$ và $u = 1$ cho $S_{10}, S_{11}$) vào vị trí `[0]` theo Bảng 3.20. Ở bước $t_3$ trong ví dụ tại mục 2.1.2, `surv_dec[0]` chọn lịch sử `10` của $S_{01}$, còn trạng thái đích $S_{00}$ xác định bit 0 ghép vào cuối chuỗi.

**Bảng 3.20.** Quy tắc chọn và dịch bit trong smu_re

| Thanh ghi | Bit điều khiển | Giá trị khi `surv_dec[i] = 0` | Giá trị khi `surv_dec[i] = 1` | Bit ghép vào `[0]` |
|:---:|:---:|---|---|:---:|
| `REG_S00` (`hist_s00`) | `surv_dec[0]` | `{hist_s00[6:0], 1'b0}` | `{hist_s01[6:0], 1'b0}` | `1'b0` |
| `REG_S01` (`hist_s01`) | `surv_dec[1]` | `{hist_s10[6:0], 1'b0}` | `{hist_s11[6:0], 1'b0}` | `1'b0` |
| `REG_S10` (`hist_s10`) | `surv_dec[2]` | `{hist_s00[6:0], 1'b1}` | `{hist_s01[6:0], 1'b1}` | `1'b1` |
| `REG_S11` (`hist_s11`) | `surv_dec[3]` | `{hist_s10[6:0], 1'b1}` | `{hist_s11[6:0], 1'b1}` | `1'b1` |

Quy tắc cập nhật tuần tự của `REG_S00..REG_S11` theo thứ tự ưu tiên được đặc tả trong Bảng 3.21.

**Bảng 3.21.** Thứ tự ưu tiên cập nhật thanh ghi survivor path trong smu_re

| Mức ưu tiên | Điều kiện | Cập nhật thanh ghi (<=) |
|:---:|---|---|
| 1 | `rstn == 0` (async) | `hist_s00 <= 8'h00`<br>`hist_s01 <= 8'h00`<br>`hist_s10 <= 8'h00`<br>`hist_s11 <= 8'h00` |
| 2 | `init == 1` | `hist_s00 <= 8'h00`<br>`hist_s01 <= 8'h00`<br>`hist_s10 <= 8'h00`<br>`hist_s11 <= 8'h00` |
| 3 | `en == 1` | Cập nhật `hist_s00..hist_s11` theo kết quả dịch trái và ghép bit trong Bảng 3.20 |
| 4 | Còn lại | Giữ nguyên giá trị hiện tại của `hist_s00..hist_s11` |

Trong Hình 3.16, `sd[k]` là `surv_dec[k]`. Các nhãn `h00`, `h01`, `h10`, `h11` lần lượt chỉ `hist_s00`, `hist_s01`, `hist_s10`, `hist_s11`. Khi cập nhật, bit 0 nhận bit mới của trạng thái đích. Các bit 1 đến 7 nhận dữ liệu từ lịch sử của trạng thái tiền nhiệm được chọn. Hình lược bớt các bit 2 đến 6 vì chúng có cùng cấu trúc với bit 1.

![Mạch cập nhật bốn thanh ghi lịch sử của smu_re](../diagrams/fig_3_16_smu_re_gate.png)

**Hình 3.16.** Mạch cập nhật bốn thanh ghi lịch sử của smu_re

### 3.5.4. Timing

Quá trình cập nhật song song 4 thanh ghi `hist_s00..hist_s11[7:0]` theo `surv_dec[3:0]` với khung ví dụ `0xEF52` được minh họa trên Hình 3.17.

![Timing diagram cập nhật survivor path của khối smu_re](../diagrams/fig_3_11_smu_timing.png)

**Hình 3.17.** Timing diagram hoạt động của khối smu_re với khung 0xEF52

Diễn biến cập nhật thanh ghi trên Hình 3.17 gồm hai giai đoạn:

* Xóa đồng bộ (C2 tới đầu C3): Khi `init = 1` trong C2, cạnh lên `clk` cuối C2 (đầu C3) xóa đồng bộ cả 4 thanh ghi về `8'h00`.
* Dịch và ghép bit (C3 tới C11): Trong C3–C10, `en = 1`. Cuối mỗi chu kỳ, `smu_re` ghép bit mới vào bên phải lịch sử do `surv_dec[3:0]` chọn (Hình 3.17). Đến đầu C11, bit đầu tiên (`k = 0`) nằm ở vị trí `[7]` và bit cuối (`k = 7`) nằm ở vị trí `[0]`. Bốn thanh ghi có giá trị `[98, 9A, 99, 9B]`.

Với khung `0xEF52`, bốn history tại C11 có chung tiền tố `100110`. Sáu bit cao này có thể khác nhau ở các khung khác.

Sau ít nhất hai bước giải mã, hai bit thấp của mỗi history luôn bằng `{S1, S0}` vì $S_0$ là bit mới nhất và $S_1$ là bit liền trước. Nhờ đó, `smu_re` trong bản Tối ưu ở Chương 5 chỉ cần lưu sáu bit cao của từng history và khôi phục hai bit thấp từ trạng thái tương ứng.

## 3.6. min_selector

### 3.6.1. Function and Architecture

Khối `min_selector` là mạch tổ hợp so sánh 4 giá trị `pm_s00[4:0]..pm_s11[4:0]` để tìm trạng thái có PM nhỏ nhất và xuất chuỗi survivor path 8 bit tương ứng ra `output_data[7:0]`. Sơ đồ cây so sánh 2 tầng (2-level comparator tree) và bộ chọn MUX 4:1 được trình bày trong Hình 3.18.

![Sơ đồ cây so sánh 2 tầng và bộ chọn của khối min_selector](../diagrams/fig_3_12_min_selector.png)

**Hình 3.18.** Sơ đồ cây so sánh 2 tầng và bộ chọn của khối min_selector

### 3.6.2. Block Interface

Các tín hiệu vào/ra của khối `min_selector` được mô tả trong Bảng 3.22. Khối là mạch tổ hợp nên không dùng `clk` hay `rstn`.

**Bảng 3.22.** Mô tả các tín hiệu của khối min_selector

| Tên tín hiệu | Hướng | Độ rộng | Mô tả chức năng |
|---|---|---:|---|
| `pm_s00[4:0]` | Input | 5 | Giá trị PM của trạng thái $S_{00}$ nhận từ khối `acsu` |
| `pm_s01[4:0]` | Input | 5 | Giá trị PM của trạng thái $S_{01}$ nhận từ khối `acsu` |
| `pm_s10[4:0]` | Input | 5 | Giá trị PM của trạng thái $S_{10}$ nhận từ khối `acsu` |
| `pm_s11[4:0]` | Input | 5 | Giá trị PM của trạng thái $S_{11}$ nhận từ khối `acsu` |
| `hist_s00[7:0]` | Input | 8 | Chuỗi survivor path 8 bit của $S_{00}$ nhận từ `smu_re` |
| `hist_s01[7:0]` | Input | 8 | Chuỗi survivor path 8 bit của $S_{01}$ nhận từ `smu_re` |
| `hist_s10[7:0]` | Input | 8 | Chuỗi survivor path 8 bit của $S_{10}$ nhận từ `smu_re` |
| `hist_s11[7:0]` | Input | 8 | Chuỗi survivor path 8 bit của $S_{11}$ nhận từ `smu_re` |
| `output_data[7:0]` | Output | 8 | Bản tin giải mã 8 bit ứng với trạng thái có PM nhỏ nhất |

Các tín hiệu nội bộ (internal signals) tổ hợp của khối `min_selector` được liệt kê trong Bảng 3.23.

**Bảng 3.23.** Tín hiệu nội bộ của khối min_selector

| Tín hiệu | Độ rộng | Loại | Mô tả |
|---|---:|---|---|
| `cmp_01` | 1 | `wire` | Kết quả so sánh tầng 1 `pm_s00 <= pm_s01` |
| `cmp_23` | 1 | `wire` | Kết quả so sánh tầng 1 `pm_s10 <= pm_s11` |
| `m01[4:0]` | 5 | `wire` | Giá trị PM nhỏ hơn giữa $S_{00}$ và $S_{01}$ |
| `m23[4:0]` | 5 | `wire` | Giá trị PM nhỏ hơn giữa $S_{10}$ và $S_{11}$ |
| `id01[1:0]` | 2 | `wire` | Mã trạng thái được chọn ở CMP L1-A (`2'b00` hoặc `2'b01`) |
| `id23[1:0]` | 2 | `wire` | Mã trạng thái được chọn ở CMP L1-B (`2'b10` hoặc `2'b11`) |
| `best[1:0]` | 2 | `wire` | Mã trạng thái chọn ở CMP L2, điều khiển MUX 4:1 |

### 3.6.3. Operation and Logic

Tầng thứ nhất so sánh song song hai cặp PM của các trạng thái $(S_{00}, S_{01})$ và $(S_{10}, S_{11})$. Tầng thứ hai so sánh hai giá trị nhỏ nhất của từng cặp. Khi hai PM bằng nhau, phép so sánh `<=` giúp `min_selector` chọn trạng thái có chỉ số nhỏ hơn (Bảng 3.24).

* Tầng 1 (CMP L1-A và CMP L1-B): CMP L1-A kiểm tra `pm_s00 <= pm_s01` để xuất (m01, id01) với `id01 = 2'b00` nếu đúng và `2'b01` nếu sai. Tương tự, CMP L1-B kiểm tra `pm_s10 <= pm_s11` để xuất (m23, id23) với `id23 = 2'b10` hoặc `2'b11`.
* Tầng 2 (CMP L2): So sánh `m01 <= m23` để chọn mã trạng thái cuối cùng `best[1:0] = (m01 <= m23) ? id01 : id23`. Do dùng phép <= ở cả hai tầng, khi xảy ra trường hợp bằng PM (tie), $S_{00}$ luôn được ưu tiên hơn $S_{01}$, $S_{10}$ ưu tiên hơn $S_{11}$, và cặp $\lbrace S_{00}, S_{01} \rbrace$ ưu tiên hơn $\lbrace S_{10}, S_{11} \rbrace$.

**Bảng 3.24.** Quy tắc so sánh của bộ CMP trong khối min_selector

| So sánh (A, B) | A <= B | PM đầu ra | Mã trạng thái đầu ra |
|:---:|:---:|:---:|---|
| A < B | 1 | A | Mã trạng thái của A |
| A == B | 1 | A | Mã trạng thái của A (tie-breaking, ưu tiên A) |
| A > B | 0 | B | Mã trạng thái của B |

MUX 4:1 chọn đầu ra `output_data[7:0]` theo `best[1:0]` như Bảng 3.25.

**Bảng 3.25.** Chọn đầu ra của MUX 4:1 trong min_selector

| `best[1:0]` | Điều kiện chọn | `output_data[7:0]` |
|:---:|---|---|
| `2'b00` | `(m01 <= m23) && (pm_s00 <= pm_s01)` | `hist_s00[7:0]` |
| `2'b01` | `(m01 <= m23) && (pm_s00 > pm_s01)` | `hist_s01[7:0]` |
| `2'b10` | `(m01 > m23) && (pm_s10 <= pm_s11)` | `hist_s10[7:0]` |
| `2'b11` | `(m01 > m23) && (pm_s10 > pm_s11)` | `hist_s11[7:0]` |

Hình 3.19 minh họa cách tạo mã trạng thái `best[1:0]` từ hai mã `id01` và `id23`. Bit `best[0]` điều khiển hai MUX chọn lịch sử trong từng cặp. Bit `best[1]` chọn một trong hai kết quả để đưa ra `output_data[7:0]`.

![Mạch chọn lịch sử theo trạng thái có PM nhỏ nhất](../diagrams/fig_3_19_min_sel_top_gate.png)

**Hình 3.19.** Mạch chọn lịch sử theo trạng thái có PM nhỏ nhất

Hình 3.20 trình bày một cách thực hiện phép so sánh `A <= B` trong Hình 3.19. Tại bit `k`, `eqk` cho biết hai bit bằng nhau, còn `ltk` bằng 1 khi `A[k] < B[k]`. Kết quả phụ thuộc vào bit khác nhau có trọng số lớn nhất. Nếu cả năm cặp bit đều bằng nhau, `eq_all` đưa `le_out` lên 1 để chọn đầu vào A.

![Mạch so sánh hai số không dấu 5 bit](../diagrams/fig_3_20_min_sel_cmp5_gate.png)

**Hình 3.20.** Mạch so sánh hai số không dấu 5 bit

### 3.6.4. Timing

`min_selector` là mạch tổ hợp nên `output_data[7:0]` thay đổi theo `hist_sXX[7:0]` của trạng thái có PM nhỏ nhất. Trong C11, `output_done` ở mức 1. Phía nhận chốt `output_data[7:0]` tại cạnh lên của `clk` kết thúc C11.

## 3.7. Timing, Throughput and RTL Resources

### 3.7.1. Latency and Throughput

Các thông số Latency và Throughput của `viterbi_top` được tổng hợp trong Bảng 3.26.

**Bảng 3.26.** Thông số Latency và Throughput của viterbi_top

| Thông số | Giá trị | Mốc đo / Công thức |
|---|---|---|
| Processing Latency | 9 chu kỳ | Từ cạnh lên lấy mẫu `viterbi_enable = 1` (cuối C1) tới đầu C11 (`output_done = 1`), gồm `1 ST_LOAD + 8 ST_DECODE` |
| Frame Latency | 10 chu kỳ | Từ cạnh lên lấy mẫu `viterbi_enable = 1` (cuối C1) tới cạnh lên cuối C11 khi mạch ngoài chốt `output_data[7:0]` |
| Initiation Interval | 11 chu kỳ | Khoảng cách tối thiểu giữa hai khung liên tiếp: `1 ST_IDLE + 1 ST_LOAD + 8 ST_DECODE + 1 ST_DONE` |
| Max Throughput | 145,5 Mbps | $8 / 11 \approx 0{,}727\text{ bit/chu kỳ}$ tại $F_{\text{clk}} = 200\text{ MHz}$ |

Với 8 bit hữu ích mỗi 11 chu kỳ, thông lượng tối đa là (8 / 11) × 200 MHz ≈ 145,5 Mbps.

### 3.7.2. RTL Register Summary

Tổng số bit thanh ghi mức RTL của kiến trúc Baseline trong `viterbi_top` được tổng hợp trong Bảng 3.27.

**Bảng 3.27.** Tổng hợp số bit thanh ghi RTL của kiến trúc Baseline

| Khối | Thanh ghi nội | Số bit RTL | Vai trò |
|---|---|---:|---|
| `fsm_controller` | `state[1:0]` (2 bit)<br>`step_cnt[2:0]` (3 bit)<br>`in_shift_reg[15:0]` (16 bit) | 21 | Điều khiển Moore FSM, nạp và dịch khung dữ liệu |
| `acsu` | `pm_s00[4:0]` (5 bit)<br>`pm_s01[4:0]` (5 bit)<br>`pm_s10[4:0]` (5 bit)<br>`pm_s11[4:0]` (5 bit) | 20 | Lưu Path Metric 4 trạng thái |
| `smu_re` | `hist_s00[7:0]` (8 bit)<br>`hist_s01[7:0]` (8 bit)<br>`hist_s10[7:0]` (8 bit)<br>`hist_s11[7:0]` (8 bit) | 32 | Lưu survivor path 4 trạng thái |
| `bmu`, `min_selector` | Mạch tổ hợp | 0 | Không dùng thanh ghi |
| **Tổng (`viterbi_top`)** | - | **73** | Tổng số bit thanh ghi mức RTL của Baseline |

Trong 73 bit thanh ghi RTL, `smu_re` chiếm 43,8%, `fsm_controller` chiếm 28,8% và `acsu` chiếm 27,4%. Chương 5 thống kê số Flip-Flop sau tổng hợp.
