# PHỤ LỤC A. SIMULATION AND RESULT VERIFICATION

## A.1. RTL Simulation and Verification on Linux

Sau khi giải nén, mở terminal tại `viterbi_project/`. Dùng một bản sao để chạy thử vì các công cụ ghi lại log và waveform. Lệnh dưới đây gọi Verilator và Yosys, sau đó chạy các testbench bằng Make và trình biên dịch C++.

```bash
bash sim/run_rtl.sh
```

Đối chiếu kết quả theo từng phạm vi. Năm unit testbench của bản Tối ưu có tổng cộng 371 lượt kiểm tra. Testbench hệ thống có 35091 lượt, gồm 13 mốc trên khung EF52, 256 khung không lỗi, 34816 khung có lỗi và 6 phép thử biên. Phép vét cạn kiểm tra riêng 65536 giá trị đầu vào và báo cả số lần tràn. Kết quả mong đợi là 0 FAIL và 0 OVERFLOW.

## A.2. Path Metric Width and ACS Decision Verification

Đoạn RTL sau trích từ `rtl/acsu.v` cho nút có trạng thái đích `00`. Khi hai tổng bằng nhau, phép so sánh trả về 0 nên bộ chọn giữ ứng viên A.

```verilog
assign sum_a0 = pm_s00 + {1'b0, bm_00};
assign sum_b0 = pm_s01 + {1'b0, bm_11};
assign surv_dec[0] = (sum_a0 > sum_b0);
assign pm_next_s00 = surv_dec[0] ? sum_b0 : sum_a0;
```

Mở waveform `sim/waves/viterbi_ef52.vcd` và tìm khung có `input_data = 16'hEF52`. Tại C5, hai tổng ở nút `00` là 5 và 0. Tín hiệu `surv_dec[0]` lên 1 trong C5, còn `pm_s00` nhận giá trị 0 ở cạnh đầu C6. Đối chiếu dữ liệu ra ở C11 với `8'h9A`. Thứ tự này giúp phân biệt phép tính tổ hợp với kết quả đã chốt trong Bảng 5.6.

## A.3. Error Position Analysis

Các tệp trong `tb/tests/` dùng hệ hex. Trong `input.txt`, mỗi dòng là bản tin 8 bit. Dòng tương ứng trong `output.txt` là từ mã 16 bit. Mỗi dòng của `error_vectors.txt` gồm bản tin gốc, khung nhận và kết quả tham chiếu. Với mỗi dòng, lấy từ mã của bản tin gốc XOR với khung nhận. Nếu mặt nạ có hai bit 1, dùng hai chỉ số đó làm hàng và cột của Hình 4.12, chỉ số lớn hơn đặt ở hàng. Tăng bộ đếm của ô nếu kết quả tham chiếu trùng bản tin gốc.

Ví dụ, `EF52` XOR `E712` cho `0840`, ứng với hai vị trí 11 và 6. Kiểm tra đủ 256 lượt cho mỗi ô trước khi tính tỷ lệ. Tổng số ô là 120 và tổng số lượt đúng trên toàn bộ các ô phải bằng 22784.

## A.4. Post-Synthesis and Post-Layout Verification

Có thể đối chiếu các số liệu đã lưu mà không cần chạy lại công cụ Cadence. Trong `synthesis/baseline/` và `synthesis/reports/`, mở báo cáo timing của V0 và V4. Đối chiếu startpoint và endpoint ở Bảng 5.11, sau đó kiểm tra cột Arrival trong Bảng 5.13 và Bảng 5.14.

Trong `synthesis/reports/steps/`, tệp `synthesis.csv` tổng hợp kết quả V0–V6. Đối chiếu Bảng 5.7 với QoR và công suất SS của Genus. Với Bảng 5.8, đọc hai báo cáo `reg2reg.rpt`, `reg2out.rpt` và công suất TT trong `controlled_tt.rpt` của từng phiên bản. Hai tệp `ex.log` và `system.log` ghi kết quả kiểm chứng RTL. Tệp `gate.out` ghi kết quả GLS sau tổng hợp không nạp SDF.

Để xem lại STA với propagated clock từ checkpoint đã lắp ghép, giữ nguyên cấu trúc thư mục và chạy từ thư mục gốc dự án trên máy lab.

```bash
m=physical_design/macro_flow
innovus -no_gui -files "$m/05b_prop_sta_check.tcl"
```

So sánh hai tệp `*_prop.rpt` vừa tạo trong `physical_design/macro_flow/reports/` với các tệp cùng tên đã lưu trong `physical_design/reports/`. Bảng 6.9 dùng dữ liệu `physical_design/sta_sweep/sweep.csv`. Tại chu kỳ 4,735 ns, kiểm tra cả trạng thái MET và giá trị slack hiển thị 0 ps. Tại 4,734 ns, kiểm tra đường kết thúc ở chân D của thanh ghi PM.

Để chạy GLS có SDF, dùng `bash sim/run_gls.sh` trên máy có Xcelium. Kiểm tra cờ `USE_SDF` trong lệnh chạy, số lượt PASS và số path delay, timing check được nạp. Tệp VCD mới nằm trong `sim/waves/`. VCD gốc ở `physical_design/macro_flow/results/` là dữ liệu đối chứng không SDF.

Trong `physical_design/reports/ppa/base/`, đối chiếu `post.out` với `zero/zero.log`. Hai lần phải cùng có 485/485 net và cửa sổ 14,08 µs. Các tệp `vcd_*.rpt` tại đây dùng SDF, còn các tệp cùng tên trong `zero/` dùng VCD không SDF. Kiểm tra Bảng 6.6 theo `hier_tt.rpt` và `hier_ff.rpt`. Tệp `physical.csv` tổng hợp bốn phương án ở Bảng 6.11, lần lượt là `base`, `route`, `up_site` và `buf_site`.
