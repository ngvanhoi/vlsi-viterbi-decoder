# APPENDIX A. SIMULATION AND RESULT VERIFICATION

## A.1. Environment and Tool Versions

Thực nghiệm chuẩn hóa V1 đến V5 và layout năm khối macro cho V5 được thực hiện trên máy chủ lab (thư viện `sky130_scl_9T`) và máy cục bộ:

* Kiểm tra tĩnh và tổng hợp sớm: Verilator 5.032, Yosys 0.52.
* Mô phỏng RTL và Code Coverage: Siemens QuestaSim 2021.2_1 (`-voptargs="+acc" -coverage`).
* Tổng hợp logic giữ phân cấp: Cadence Genus 21.19-s055_1 (`auto_ungroup none`, mức `high`).
* Thiết kế vật lý phân cấp năm khối và tính công suất VCD: Cadence Innovus 21.19-s058_1.
* Mô phỏng mức cổng (GLS) có SDF: Cadence Xcelium 24.09-s013.

## A.2. RTL Verification and Code Coverage

Mỗi phiên bản V1 đến V5 đều được kiểm tra bằng Verilator lint (0 lỗi, 0 cảnh báo), Yosys (0 latch), bộ unit testbench (371 lượt PASS ở V5), testbench hệ thống 5 nhóm (36116 lượt PASS, gồm 13 mốc EF52, 256 khung không lỗi, 34816 khung lỗi 1 đến 2 bit, 6 phép thử biên và 1025 mẫu nhị phân do giảng viên cung cấp) và kiểm chứng vét cạn 65536 khung đầu vào 16 bit (0 FAIL, 0 OVERFLOW). Trong GLS, testbench bỏ qua 13 mốc theo dõi nội bộ EF52 và chạy 3 phép thử biên chính nên tổng số lượt là 36100 (`256 + 34816 + 3 + 1025`).

Để đo độ phủ mã nguồn của V5, chạy lệnh sau từ thư mục `viterbi_project/` trên QuestaSim 2021.2_1.

```bash
vsim -c -do sim/run_coverage.do
```

Script bật `+cover=sbcef` khi biên dịch các tệp RTL trong `sim/filelist.f`, sau đó biên dịch riêng `tb/tb_top/tb_viterbi_top.v`. Khi mô phỏng, QuestaSim dùng `-voptargs="+acc" -coverage`. Báo cáo chỉ tính độ phủ của DUT và các khối con tại `/tb_viterbi_top/dut`.

Với V1 (Baseline), báo cáo đạt 163/163 bin (100,00%). Với V5 (Output Gating), báo cáo đạt 169/172 bin (98,26% số bin, Total Coverage By Instance = 98,06%); 3 bin biểu thức chưa phủ chỉ nằm trong `min_selector` do ràng buộc trellis $K = 3$, và testbench đơn vị `tb_min_selector` độc lập đạt 100,00% (18/18 biểu thức, 11/11 câu lệnh).

## A.3. ACS Tie-Breaking and Error Position Analysis

Đoạn RTL sau trích từ `rtl/acsu.v` cho nút có trạng thái đích `00`. Khi hai tổng bằng nhau, phép so sánh trả về 0 nên bộ chọn giữ ứng viên A (trạng thái tiền nhiệm nhỏ hơn).

```verilog
assign sum_a0 = pm_s00 + {1'b0, bm_00};
assign sum_b0 = pm_s01 + {1'b0, bm_11};
assign surv_dec[0] = (sum_a0 > sum_b0);
assign pm_next_s00 = surv_dec[0] ? sum_b0 : sum_a0;
```

Để kiểm tra lại kết quả phân tích vị trí lỗi trên Hình 4.12, tìm bản tin gốc 8 bit `orig_msg` (cột đầu `tb/tests/error_vectors.txt`) trong `tb/tests/input.txt`, lấy từ mã 16 bit cùng dòng ở `tb/tests/output.txt`, rồi XOR từ mã này với `corrupt_cw` để xác định hai vị trí bit lỗi. Với mặt nạ 2 bit 1, dùng chỉ số bit lớn làm hàng và chỉ số nhỏ làm cột trong 120 ô; mỗi ô có đúng 256 mẫu và tổng số lượt khôi phục đúng trên cả bảng là 22784/30720.

## A.4. Synthesis, Layout and Verification Files

Các tệp có sẵn trong gói nộp `viterbi_project/` (chạy từ thư mục gốc `viterbi_project/`):

* Kiểm tra RTL và vét cạn 65536 khung: `bash sim/run_rtl.sh` (dùng vector trong `tb/tests/`).
* Độ phủ mã nguồn V5. Gói nộp lưu kết quả gốc tại `cov_store/v5_dut.ucdb`. Khi chạy lại theo mục A.2, script ghi kết quả mới vào `sim/build/dut.ucdb` và cập nhật báo cáo trong `coverage_html/`.
* Tổng hợp logic V5 giữ phân cấp: `genus -no_gui -files synthesis/synthesis.tcl` (kết quả V1 đến V5 lưu trong `synthesis/reports/steps/`).
* Thiết kế vật lý 5 khối của V5: bộ script cấu hình tại `physical_design/macro_flow/` (`01_fp_ptn.tcl` đến `06_post.tcl`, `partitions.csv`, `clean.tcl`, `gates.tcl`, `power.tcl`, `extra_power.tcl`, `abstracts.tcl`, `audit.py`), LEF abstract và GDSII của từng khối tại `physical_design/abstracts/`, GDSII toàn chip tại `physical_design/viterbi.gds`, báo cáo sign-off và PPA tại `physical_design/reports/`.
* Checkpoint cuối cùng của V5: `physical_design/11_extracted.enc` và `11_extracted.enc.dat` (đã xác nhận mở lại bằng `restoreDesign` trên Innovus 21.19 tại máy chủ lab).
* Mô phỏng sau layout (GLS SDF cả ba góc `ss`, `tt`, `ff`): `bash sim/run_gls.sh` (dùng `tb/tb_top/tb_viterbi_gls.v`, `physical_design/viterbi_top_macro.v` và `physical_design/sdf/{ss,tt,ff}.sdf`).

* Đo công suất sau layout: Sau khi GLS hoàn tất, chạy `python3 sim/prepare_power.py` để lấy cửa sổ 256 khung không lỗi cho từng góc PVT. Từ thư mục `physical_design/macro_flow/`, chạy `innovus -files power.tcl`.

Dữ liệu thực nghiệm trung gian (không đưa vào gói nén để giữ gọn dung lượng) được lưu trên máy chủ lab, gồm các script chạy hàng loạt V1 đến V5 (`run_syn9.sh`, `gls9.sh`, `pre9.sh`) và các checkpoint trung gian (`03_power.enc.dat`, `top_pre_ptn.enc.dat`, `07_route.enc.dat`, `08_top.enc.dat`).

## A.5. GUI Workflow Summary

Nhóm lưu cấu hình Genus và Innovus bằng Tcl để dễ tái lập và bảo đảm nhất quán giữa các phiên bản, đồng thời dùng GUI để xem schematic, waveform, floorplan, Clock Tree và các đường timing trên bốn công cụ:

* QuestaSim GUI. Tạo project và thêm các tệp RTL trong `sim/filelist.f`. Để kiểm tra toàn hệ thống, thêm `tb/tb_top/tb_viterbi_top.v` và chọn `tb_viterbi_top` làm top mô phỏng. Để kiểm tra riêng từng khối, chọn testbench tương ứng trong `tb/tests/`. Khi đo độ phủ, dùng cấu hình ở mục A.2.
* Genus GUI: mở cửa sổ chính (`gui_show`), nạp thư viện `.lib`/`.lef`, RTL và `constraints.sdc`, giữ `auto_ungroup none`, chạy lần lượt `syn_generic`, `syn_map`, `syn_opt`, sau đó dùng `Tools -> Report` và tab Schematic để kiểm tra 5 khối và critical path.
* Innovus GUI: thực hiện kiểm tra trực quan theo từng giai đoạn gồm nhập thiết kế, cấu hình floorplan và chân I/O, dựng lưới nguồn `VDD`/`VSS`, chia thiết kế thành 5 khối, đặt cell và tổng hợp Clock Tree, định tuyến liên khối, kiểm tra hình học/kết nối/antenna, đọc báo cáo STA/Power và xuất tệp GDSII.
* SimVision GUI (Xcelium): sau khi chạy `bash sim/run_gls.sh`, mở `gls_ss.vcd`, `gls_tt.vcd` hoặc `gls_ff.vcd` trong `sim/waves/` để kiểm tra cạnh `clk`, `viterbi_enable`, `output_done` và `output_data[7:0]` ở từng góc PVT.

Các thiết lập ngắn như `set_propagated_clock [all_clocks]`, `set_ccopt_property`, `read_activity_file` và ECO một cell `ecoChangeCell -inst u_acsu/g1577__4319 -cell OAI21X2` có thể gõ trực tiếp trong khung lệnh phía dưới cửa sổ GUI của Innovus.
