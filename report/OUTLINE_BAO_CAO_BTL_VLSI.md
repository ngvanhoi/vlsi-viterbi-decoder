# OUTLINE CHÍNH THỨC BÁO CÁO BÀI TẬP LỚN THIẾT KẾ VLSI (CẤU TRÚC 7 CHƯƠNG)

## FRONT MATTER (Section 1 — Đánh số La Mã `i, ii, iii...`)
- Trang bìa chính thức (kế thừa bố cục chuẩn từ `Bao_cao_HW2_Viterbi.docx`)
- Lời cảm ơn
- Mục lục tự động (`TOC`)
- Danh mục Hình vẽ (`TOF`)
- Danh mục Bảng biểu (`TOT`)
- `CONVENTIONS & TERMINOLOGY`: Định nghĩa thống nhất toàn bộ thuật ngữ, ký hiệu viết tắt (`K`, `R`, `BM`, `PM`, `ACS`, `BMU`, `ACSU`, `SMU`, `RE`, `Tie-breaking`, `RTL`, `PPA`, `SDC`, `MMMC`, `STA`, `CTS`, `OCV`, `DRC`, `GLS`, `SDF`, `VCD`) và phân tách chỉ số bước $k$ khỏi mốc chu kỳ $C_0..C_{12}$ (`Bảng 0.1`)

---

## CHƯƠNG 1. PROJECT OVERVIEW *(Mục tiêu, Phạm vi & Cấu trúc báo cáo)*
- `1.1. Problem Statement & Design Objectives`:
  - Giới thiệu bài toán bộ giải mã Viterbi `hard-decision` ($K = 3, R = 1/2$, $G_1 = x^2+x+1$, $G_2 = x^2+1$, đầu vào 16 bit `MSB-first`, đầu ra 8 bit, luồng thiết kế khép kín RTL-to-GDSII).
  - `Hình 1.1`: Sơ đồ khối của `viterbi_top` (6 cổng tín hiệu cố định).
  - `Bảng 1.1`: Yêu cầu chức năng của thiết kế.
  - `Bảng 1.2`: Yêu cầu phi chức năng (`PPA`: $F_{\text{clk}} \ge 200\text{ MHz}$, $\text{Die Area} \le 7000\ \mu\text{m}^2$, $\text{Power} \le 1{,}5\text{ mW}$) và tiêu chí kiểm chứng.
- `1.2. Project Scope`:
  - Phạm vi khối lõi số chuẩn `standard cell` (`digital core-only IP block`) trên công nghệ `SkyWater 130nm`; xác định rõ các hạng mục cấp chip ngoài phạm vi thực thi của lõi IP (`I/O Pad Ring`, kiểm tra `LVS` mức transistor độc lập).
- `1.3. Report Organization`: Tóm tắt cấu trúc và vai trò của 7 chương xuyên suốt luồng thiết kế ASIC.

---

## CHƯƠNG 2. THEORETICAL BACKGROUND & ASIC DESIGN FLOW *(Cơ sở lý thuyết & Quy trình công cụ)*
- `2.1. Convolutional Coding & Viterbi Algorithm`:
  - `2.1.1. Convolutional Encoder (K = 3, R = 1/2)`: Mô hình toán học bộ mã hóa 2 thanh ghi dịch $(S_0, S_1)$, hệ phương trình `(2.1)–(2.3)` và `Bảng 2.1` (8 chuyển trạng thái hợp lệ trên lưới trellis).
  - `2.1.2. Viterbi Decoding Principle & Design Conventions`: Nguyên lý giải mã khoảng cách Hamming nhỏ nhất qua 8 bước $t_1..t_8$ và 4 quy ước thiết kế (`clk`/`rstn`, khởi tạo trellis $S_{00} = 0$ / ba trạng thái còn lại `PM = 16` ở kiến trúc Baseline, thứ tự bit `MSB-first`, luật phá hòa `<=` ưu tiên trạng thái nhỏ hơn).
- `2.2. ASIC Design Flow`:
  - `Hình 2.1`: Lưu đồ quy trình thiết kế ASIC khép kín 8 bước từ RTL tới GDSII kèm vòng lặp phản hồi tối ưu PPA (chuẩn `draw-diagram`, không chứa số đo thực nghiệm Chương 5–6).
- `2.3. EDA Toolchain & SkyWater 130nm Technology`:
  - `Bảng 2.2`: Bộ công cụ EDA (`Verilator 5.032`, `Yosys 0.52`, `Siemens QuestaSim 2021.2_1`, `Cadence Genus 21.19`, `Cadence Innovus 21.19`, `Cadence Xcelium 24.09`), phân tách rõ bộ `PDK` và thư viện standard cell `sky130_scl_9T_0.0.3`.

---

## CHƯƠNG 3. RTL ARCHITECTURE & DETAILED DESIGN *(Kiến trúc RTL & Thiết kế chi tiết Baseline)*
- `3.1. Top-Level Architecture & Interfaces`:
  - `3.1.1. Internal Block Diagram & Interconnects`: `Hình 3.1` (sơ đồ 5 khối nội bộ `viterbi_top`), `Bảng 3.1` vai trò từng khối, mô tả hoạt động 3 pha, và `Bảng 3.2` bảng nối dây giữa các khối và cổng.
  - `3.1.2. Pin Description`: `Bảng 3.3` mô tả chi tiết 6 cổng cố định (`clk`, `rstn`, `viterbi_enable`, `input_data[15:0]`, `output_data[7:0]`, `output_done`).
  - `3.1.3. Interface Operation & Timing`: `Hình 3.2` (WaveDrom đơn sắc chuẩn IEEE `C0..C12` cho khung `0xEF52 -> 0x9A`), mô tả 4 giai đoạn giao thức, khóa chặt 3 mốc timing (`9` / `10` / `11` chu kỳ) và `Bảng 3.4` xử lý các trường hợp biên.
- `3.2. Block fsm_controller`: `Function & Diagram` (`Hình 3.3`, `Hình 3.4`), `Block Interface` (`Bảng 3.5–3.6`), `Operation & Logic` (`Bảng 3.7–3.9`), `Timing` (`Hình 3.5` WaveDrom).
- `3.3. Block bmu`: `Function & Diagram` (`Hình 3.6`), `Block Interface` (`Bảng 3.10–3.11`), `Operation & Logic` (`Bảng 3.12`, phương trình `(3.1)–(3.5)`), `Timing`.
- `3.4. Block acsu`: `Function & Diagram` (`Hình 3.7`, `Hình 3.8`), `Block Interface` (`Bảng 3.13–3.14`), `Operation & Logic` (`Bảng 3.15–3.17`, chứng minh không tràn 5 bit với `PM = 16`, `max_cand = 19 <= 31`), `Timing` (`Hình 3.9` WaveDrom).
- `3.5. Block smu_re`: `Function & Diagram` (`Hình 3.10`), `Block Interface` (`Bảng 3.18–3.19`), `Operation & Logic` (`Bảng 3.20–3.21`), `Timing` (`Hình 3.11` WaveDrom).
- `3.6. Block min_selector`: `Function & Diagram` (`Hình 3.12`), `Block Interface` (`Bảng 3.22–3.23`), `Operation & Logic` (`Bảng 3.24–3.25`), `Timing`.
- `3.7. Timing & Performance`:
  - `Latency & Throughput` (`Bảng 3.26`: `9 / 10 / 11` chu kỳ, thông lượng `8/11` bit/chu kỳ).
  - `RTL Register Resources` (`Bảng 3.27`: tổng `73` bit thanh ghi khai báo RTL của kiến trúc Baseline).

---

## CHƯƠNG 4. FUNCTIONAL VERIFICATION *(Kiểm chứng chức năng kiến trúc Baseline)*
- `4.1. Verification Approach`: Chiến lược **Directed Testbench + Self-Checking** thuần Verilog-2001, kiến trúc testbench (`Hình 4.1`).
- `4.2. Test Cases & Expected Results`: Bảng 11 testcase hệ thống `TC-01..TC-11` (`Bảng 4.1`).
- `4.3. Static Lint & Latch-Free Verification`: `Verilator 5.032` (`0` Error/Warning), `Yosys 0.52` (`0` Latch, tổng hợp sớm `519` cell / `67` FF — giải thích rút gọn từ `73` bit RTL), `Bảng 4.2`.
- `4.4. Unit-Level Verification`: 5 testbench độc lập đạt **`371 / 371 PASS` (`0 FAIL`)**, `Bảng 4.3`.
- `4.5. System-Level Verification & Waveform Comparison`:
  - Kết quả **`35.091 / 35.091 PASS` (`0 FAIL`)** (`13 + 256 + 34.816 + 6`), giải thích bản chất toán học tỷ lệ khôi phục bản tin gốc `93,75%` / `74,17%` do không có tail-bit (`Bảng 4.4`).
  - Đối chiếu song song WaveDrom đặc tả và VCD mô phỏng thực (`Hình 4.2`), kèm ảnh chụp terminal chạy Verilator (`Hình 4.3`).
- `4.6. Code Coverage Results`:
  - Báo cáo QuestaSim trên thực thể `/tb_viterbi_top/dut` (`Hình 4.4` & `Bảng 4.5`, đạt **`179 / 179` bin (`100,00%`)**: `Statements 85/85`, `Branches 71/71`, `Conditions 1/1`, `Expressions 12/12`, `FSM 4/4 + 6/6`, khớp ảnh chụp `fig_4_4_cov_baseline.png`).

---

## CHƯƠNG 5. LOGIC SYNTHESIS & PPA OPTIMIZATION *(Tổng hợp logic & Vòng lặp tối ưu PPA)*
- `5.1. Timing Constraints (SDC) & Multi-Corner Setup (MMMC)`:
  - Khung text nguyên bản tệp `constraints.sdc` kèm giải thích ngắn gọn từng ràng buộc bằng biểu thức.
  - `Bảng 5.1`: Cấu hình 3 góc phân tích `MMMC` (`view_ss`, `view_tt`, `view_ff`) và trích xuất `RC` (`rc_typ`).
- `5.2. Baseline Logic Synthesis & PPA Bottleneck`:
  - Liệt kê và giải thích từng nhóm lệnh kịch bản tổng hợp trên `Cadence Genus 21.19`.
  - `Bảng 5.2`: Kết quả tổng hợp Baseline (`423` cell / `67` FF, `Cell Area 6356,89 µm²`, `Setup Slack +5,9 ps`, `Genus SS Power 1,5523 mW`) và nhận định nút thắt diện tích/công suất kích hoạt vòng tối ưu `5.3` (dành số liệu P&R Baseline cho bảng đối chiếu hậu layout Mục `6.3`).
- `5.3. Microarchitecture PPA Optimization & Re-Verification`:
  - `5.3.1. Microarchitecture Optimization`: `Hình 5.1` (`fig_5_1_opt_arch.png`), `Hình 5.2` (`fig_5_2_opt_acsu_node.png`), `Hình 5.3` (`fig_5_3_opt_smu_re.png`), `Hình 5.4` (`fig_5_4_opt_min_selector.png`) và các phương trình `(5.1)–(5.4)` cho 3 cải tiến giảm `73 bit -> 57 FF` (`acsu` 3-bit không dấu không tràn với `INIT = 4`, `max_cand = 7 <= 7`; `smu_re` 32 → 24 FF theo trạng thái; `min_selector` 1 tầng song song kết hợp `Output Gating`).
  - `5.3.2. Re-Verification of Optimized RTL`: `Hình 5.5` (`fig_5_5_opt_cov.png`, **`138 / 138` = `100,00%`**) kèm kết quả vét cạn **`65.536 / 65.536 PASS` (`0` tràn, `max_pm = 5`, `0` sai khác Baseline)**, `Verilator`, `Yosys`, `371/371` unit-test và `35.091/35.091` system TB.
- `5.4. Optimized Logic Synthesis & Submodule PPA`:
  - `5.4.1. Top-Level & Submodule Synthesis Metrics`: `Hình 5.6` (`fig_5_6_genus_term.png`), `Bảng 5.3` (`329` cell / `57` FF, `Cell Area 5141,88 µm²`, `Setup +674,7 ps`, `SS Vectorless 1,1932 mW`), `Hình 5.7` (`fig_5_7_genus_submodules.png`) & `Bảng 5.4` (thống kê 5 khối con từ lượt giữ phân cấp `340` cell).
  - `5.4.2. Post-Synthesis Gate-Level Schematics`: `Hình 5.8–5.13` (ảnh schematic ánh xạ thư viện `sky130_scl_9T` sau `syn_opt` cho `viterbi_top` và 5 khối con `fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`).

---

## CHƯƠNG 6. PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION *(Thiết kế vật lý, Sign-off & Đánh giá PPA)*
- `6.1. Layout Optimization Strategy & 5-Stage P&R Flow`:
  - 6 chiến lược tối ưu layout vật lý (`Utilization 85%`, định hướng chân I/O trái/phải, lưới nguồn `offset 0,55 µm`, `Clock Tree` chỉ dùng `CLKBUFX*`/`CLKINVX*`, NanoRoute timing/SI-driven, OCV + `ecoRoute -fix_drc`).
  - Chi tiết kịch bản Tcl, giải thích từng câu lệnh và ảnh thật Innovus cho 5 bước:
    1. Design Import, Floorplan & Pin Placement (`Hình 6.1`)
    2. Power Planning (`Hình 6.2`)
    3. Placement & Pre-CTS Optimization (`Hình 6.3`)
    4. Clock Tree Synthesis (`CCOpt`) (`Hình 6.4`) & `Bảng 6.1` so sánh Pre-CTS vs Post-CTS
    5. Routing, Post-Route Optimization & Final Layout + Filler (`Hình 6.5`)
- `6.2. Hierarchical 5-Macro Physical Design`:
  - `6.2.1. Top-Down Partitioning Flow & Narrow Channel Planning`: quy trình `Top-Down Partitioning` 5 khối (`u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`) với kênh hẹp `0,92 µm`, `182 / 182` pin hợp lệ (`Hình 6.6` pre-partition `TU%`, `Hình 6.7` sau lệnh `partition`).
  - `6.2.2. Submodule Layouts & Macro Deliverables`: `Bảng 6.2` thông số 5 khối macro xuất `.gds`/`.lef` và `Hình 6.8–6.12` layout từng khối.
  - `6.2.3. Chip Assembly, Sign-Off & Flat vs. Hierarchical Comparison`: `Hình 6.13` layout tổng sau `assembleDesign` và `Bảng 6.3` so sánh `P&R phẳng (Flat)` vs `P&R phân cấp (5 macro)` (`Die 6805,90` vs `6983,44 µm²`, `Setup +0,950` vs `+0,148 ns`, `Hold +0,078` vs `+0,176 ns`, `VCD TT 1,3293` vs `1,2908 mW`).
- `6.3. Physical Verification & Post-Layout SDF Simulation`:
  - Kiểm tra `verify_drc` (`0` vi phạm) và `verifyConnectivity -type all` (`0` lỗi trên 453 net).
  - Mô phỏng sau layout kèm trễ `SDF` (`MAXIMUM`) trên **`Cadence Xcelium 24.09` (`xrun`)** đạt **`35.075 / 35.075 PASS`** ở cả hai quy trình P&R và xuất `VCD` thực tế (`Hình 6.14` `fig_6_14_xcelium_term.png` & `Bảng 6.4`).
- `6.4. Post-Layout PPA Evaluation & Comparisons`:
  - `Hình 6.15` (`fig_6_15_sta_power.png`), `Bảng 6.5` & `Bảng 6.6`: PPA khối Top (`Die 6805,90 µm²`, `Setup +0,950 ns`, `Hold +0,078 ns`, `VCD TT 1,3293 mW`) và thống kê 5 khối con sau layout.
  - `Bảng 6.7`: So sánh trực tiếp trước layout vs sau layout trên **cùng hệ quy chiếu góc `SS` Vectorless** (`1,1932 -> 0,9356 mW`, `-21,59%`) tách bạch với `VCD` (`SS 1,0225 / TT 1,3293 mW`) kèm giải thích chênh lệch (`%`).
  - `Bảng 6.8`: So sánh toàn diện **Baseline vs Bản Tối ưu** (`6356,89 -> 5141,88 µm²`, `Die 8322,23 -> 6805,90 µm² (-18,22%)`, `VCD TT 1,6167 -> 1,3293 mW (-17,78%)`).
- `6.5. Design Debugging`:
  - Phân tích 5 lỗi thực tế gặp phải (DRC vòng nguồn–followpin/filler, vượt trần PPA Baseline, `Hold Slack` nhỏ ở góc nhanh & đường găng đầu ra, nhánh chết trong code coverage, và chèn thừa buffer ở tầng top trước khi lắp ghép).

---

## CHƯƠNG 7. CONCLUSION & FUTURE WORK *(Thuần văn xuôi — 0 bảng, 0 biểu đồ, 0 phương trình)*
- `7.1. Conclusion`: Tổng kết mức độ hoàn thành các mục tiêu chức năng, kiểm chứng (`371/371` unit, `35.091/35.091` system, `65.536/65.536` vét cạn RTL, `100%` coverage cả hai phiên bản, `35.075/35.075` SDF GLS) và các chỉ tiêu PPA ở cả P&R phẳng (`200 MHz`, `6805,90 µm²`, `1,3293 mW`, `0 DRC`) lẫn P&R phân cấp 5 khối macro (`6983,44 µm²`, `1,2908 mW`, `0 DRC`).
- `7.2. Limitations & Future Work`: Các giới hạn hiện tại (thông lượng `8/11` bit/chu kỳ, phạm vi khối lõi IP, không dùng tail-bit) và định hướng phát triển (`Clock Gating` trên thư viện hỗ trợ cell `ICG`, giải mã `soft-decision`, ghép `I/O Pad Ring` + `LVS` transistor cho Tape-out).

---

## REFERENCES (`[1]–[10]`)
- Danh mục 10 tài liệu tham khảo chuẩn học thuật và tài liệu kỹ thuật chính hãng của công cụ EDA/PDK.
