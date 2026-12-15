# 7. CONCLUSION & FUTURE WORK

## 7.1. Conclusion

Đồ án đã hoàn thành chu trình thiết kế vi mạch số cho bộ giải mã Viterbi (`K = 3, R = 1/2`) trên công nghệ `SkyWater 130nm` (`sky130_scl_9T`), từ đặc tả kiến trúc, mô tả phần cứng `Verilog-2001 synthesizable`, kiểm chứng chức năng, tổng hợp logic, đặt và đi dây (`Place & Route`), kiểm tra `DRC`/`Connectivity` đến mô phỏng hậu layout kèm `SDF`. Phiên bản Sign-off đáp ứng đồng thời các yêu cầu chức năng, kiểm chứng và chỉ tiêu vật lý `PPA` của đề bài.

Ở mức `RTL`, khối `viterbi_top` giữ đúng 6 cổng giao diện cố định với các mốc thời gian `9` chu kỳ (`output_done`), `10` chu kỳ (`Frame Latency`) và khoảng cách khung tối thiểu `11` chu kỳ. Công cụ `Verilator 5.032` và `Yosys 0.52` xác nhận `0` lỗi cú pháp, `0` cảnh báo và `0` latch ở cả hai phiên bản. Toàn bộ 5 unit-testbench đạt `371/371 PASS` và testbench mức hệ thống đạt `35.091/35.091 PASS (0 FAIL)` trên các nhóm mẫu sạch, `34.816` mẫu lỗi 1–2 bit và các ca biên. Bản Tối ưu đạt `65.536/65.536 PASS` khi chạy vét cạn toàn không gian đầu vào 16 bit. Trên `Siemens QuestaSim 2021.2_1`, độ phủ mã nguồn trên `DUT` đạt `100,00%` ở cả kiến trúc Baseline (`179/179` bin) và bản Tối ưu (`138/138` bin trên toàn bộ các hạng mục phát sinh bin).

Ở giai đoạn hiện thực hóa vật lý, việc thu gọn `Path Metric` xuống `3` bit không dấu không tràn (`INIT = 4`), rút gọn bộ nhớ `smu_re` xuống `24` Flip-Flop, làm phẳng `min_selector` thành 1 tầng song song và bổ sung `Output Gating` giúp giảm tổng thanh ghi từ `73` bit xuống `57` Flip-Flop. Sau `Place & Route`, diện tích chip giảm `18,22%` từ `8322,23 µm²` xuống `6805,90 µm²` ($\le 7000\ \mu\text{m}^2$), công suất theo `VCD` ở góc danh định `TT` (`1,80V/25°C`) giảm `17,78%` từ `1,6167 mW` xuống `1,3293 mW` ($\le 1{,}50\text{ mW}$). Tại tần số Sign-off `200,0 MHz`, thiết kế đạt `Setup Slack = +0,950 ns` và `Hold Slack = +0,078 ns`, ghi nhận `0` vi phạm `DRC`, `0` lỗi `Connectivity` trên `Cadence Innovus 21.19` và `35.075/35.075 PASS` khi mô phỏng hậu layout kèm trễ `SDF` (`MAXIMUM`) trên `Cadence Xcelium 24.09`.

## 7.2. Limitations & Future Work

Bên cạnh các chỉ tiêu đạt được tại mốc `200,0 MHz`, thiết kế hiện tại còn ba giới hạn kỹ thuật:

1. **Thông lượng nối tiếp 8 bước:** Mỗi khung 16 bit cần tối thiểu `11` chu kỳ (`Initiation Interval = 11`, tương ứng `8/11` bit/chu kỳ hay `145,5 Mbps` tại `200 MHz`) để giữ diện tích Die $\le 7000\ \mu\text{m}^2$ và công suất $\le 1{,}50\text{ mW}$, thay cho kiến trúc giải mã song song trải phẳng (*unrolled*).
2. **Phạm vi khối lõi (`Core-only IP Block`):** Khối đã hoàn thiện ở mức standard cell (`met1..met5`) kèm kiểm tra `DRC`/`Connectivity` trên `Cadence Innovus`, chưa tích hợp vòng chân đệm `I/O Pad Ring` và chưa chạy kiểm tra `LVS` mức transistor độc lập trên tệp `GDSII`.
3. **Giới hạn khôi phục lỗi cuối khung khi thiếu `tail-bit`:** Do khung 16 bit không chứa bit đệm kết thúc đưa bộ mã hóa về $S_{00}$, lỗi rơi vào cặp bit cuối tạo trạng thái hòa điểm khiến tỷ lệ khôi phục bản tin gốc ở mẫu lỗi 1 bit dừng ở `93,75%` dù đầu ra khớp `100,00%` với bộ giải mã `ML` chuẩn.

Ba hướng phát triển tiếp theo:

1. **Tích hợp `Clock Gating` trên thư viện hỗ trợ cell `ICG`:** Do cell `ICGX1` trong bộ `sky130_scl_9T` hiện tại đang đặt trạng thái `dont_use`, mạng xung nhịp chưa thể chèn cổng ngắt clock tự động. Khi dùng thư viện hỗ trợ cell `ICG` chuẩn, ngắt xung nhịp cho thanh ghi `acsu`/`smu_re` ngoài pha giải mã giúp giảm phần công suất `Sequential` (`50,98%`) và `Clock` (`13,03%`), đưa công suất dải `225–250 MHz` về dưới `1,50 mW`.
2. **Nâng cấp giải mã `soft-decision` và giao diện chuẩn SoC:** Mở rộng đầu vào lượng tử hóa 3–4 bit để tăng thêm khoảng `2–3 dB` độ lợi mã hóa trên kênh nhiễu Gaussian, kết hợp bọc giao diện `AXI4-Stream` hoặc `APB` phục vụ tích hợp hệ thống.
3. **Hoàn thiện đóng gói cấp chip trước Tape-out:** Bổ sung vòng `I/O Pad Ring`, chạy kiểm tra `LVS` mức transistor (*Netgen/Calibre*) và phân tích `IR-Drop` tĩnh/động trên bản vẽ `GDSII`.
