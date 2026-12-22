# OUTLINE CHÍNH THỨC BÁO CÁO BÀI TẬP LỚN THIẾT KẾ VLSI (CẤU TRÚC 7 CHƯƠNG)

## FRONT MATTER
- Phần đầu đánh số trang bằng chữ số La Mã thường (i, ii, iii).
- Trang bìa chính thức (kế thừa bố cục chuẩn từ `Bao_cao_HW2_Viterbi.docx`)
- Lời cảm ơn
- Mục lục tự động (`TOC`)
- Danh mục Hình vẽ (`TOF`)
- Danh mục Bảng biểu (`TOT`)
- `Bảng 0.1` định nghĩa thuật ngữ thuật toán, độ trễ và công cụ EDA, phân biệt FF (Flip-Flop) với góc nhanh FF trong các góc PVT.

---

## 1. PROJECT OVERVIEW
- `1.1. Problem Statement & Design Objectives`:
  - Giới thiệu bài toán bộ giải mã Viterbi `hard-decision` ($K = 3, R = 1/2$, $G_1 = x^2+x+1$, $G_2 = x^2+1$, đầu vào 16 bit `MSB-first`, đầu ra 8 bit, luồng thiết kế khép kín RTL-to-GDSII).
  - `Hình 1.1`: Sơ đồ khối của `viterbi_top` (6 cổng tín hiệu cố định).
  - `Bảng 1.1`: Yêu cầu chức năng của thiết kế.
  - `Bảng 1.2`: Yêu cầu phi chức năng (`PPA`: $F_{\text{clk}} \ge 200\text{ MHz}$, $\text{Die Area} \le 7000\ \mu\text{m}^2$, $\text{Power} \le 1{,}5\text{ mW}$) và tiêu chí kiểm chứng.
- `1.2. Project Scope`:
  - Phạm vi khối lõi số chuẩn `standard cell` (`digital core-only IP block`) trên công nghệ `SkyWater 130 nm`; xác định rõ các hạng mục cấp chip ngoài phạm vi triển khai của lõi IP (`I/O Pad Ring`, kiểm tra `LVS` mức transistor độc lập). Một miền `clk` duy nhất từ Baseline đến bản Tối ưu.
- `1.3. Report Organization`: Tóm tắt cấu trúc và vai trò của 7 chương xuyên suốt luồng thiết kế ASIC và phần REFERENCES.

---

## 2. THEORETICAL BACKGROUND & ASIC DESIGN FLOW
- `2.1. Convolutional Coding & Viterbi Algorithm`:
  - `2.1.1. Convolutional Encoder (K = 3, R = 1/2)`: Mô hình toán học bộ mã hóa 2 thanh ghi dịch $(S_0, S_1)$, hệ phương trình `(2.1)–(2.4)` và `Bảng 2.1` (8 chuyển trạng thái hợp lệ trên lưới trellis). Xem bộ mã hóa ở `Hình 2.1` và lưới trellis ở `Hình 2.2`.
  - `2.1.2. Viterbi Decoding Principle & Design Conventions`: Nguyên lý giải mã khoảng cách Hamming nhỏ nhất qua 8 bước $t_1..t_8$ và 4 quy ước thiết kế (`clk`/`rstn`, khởi tạo trellis $S_{00} = 0$ / ba trạng thái còn lại `PM = 16` ở kiến trúc Baseline, thứ tự bit `MSB-first`, luật phá hòa `<=` ưu tiên trạng thái nhỏ hơn).
- `2.2. ASIC Design Flow`:
  - `Hình 2.3` mô tả luồng ASIC từ đặc tả tới GDSII và vòng lặp tối ưu PPA sau tổng hợp.
- `2.3. EDA Toolchain & SkyWater 130 nm Technology`:
  - `Bảng 2.2`: Bộ công cụ EDA (`Verilator 5.032`, `Yosys 0.52`, `Siemens QuestaSim 2021.2_1`, `Cadence Genus 21.19`, `Cadence Innovus 21.19`, `Cadence Xcelium 24.09`), phân tách rõ bộ `PDK` và thư viện standard cell `sky130_scl_9T_0.0.3`.

---

## 3. RTL ARCHITECTURE & DETAILED DESIGN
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

## 4. FUNCTIONAL VERIFICATION
- `4.1. Verification Approach`: Chiến lược **Directed Testbench + Self-Checking** thuần Verilog-2001, kiến trúc testbench (`Hình 4.1`). Chu kỳ 10 ns, kiểm tra trước cạnh chốt 1 ns.
- `4.2. Test Cases & Expected Results`: Bảng 11 testcase hệ thống `TC-01..TC-11` (`Bảng 4.1`).
- `4.3. Static Lint & Latch-Free Verification`: `Verilator 5.032` (`0` Error/Warning), `Yosys 0.52` (`0` Latch, tổng hợp sớm `519` cell / `67` FF, giải thích rút gọn từ `73` bit RTL), `Bảng 4.2`.
- `4.4. Unit-Level Verification`: 5 testbench độc lập đạt **`371 / 371 PASS` (`0 FAIL`)**, `Bảng 4.3` và 5 ảnh waveform thô QuestaSim (`Hình 4.2–4.6`: `fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`).
- `4.5. System-Level Verification & Waveform Comparison`:
  - Kết quả **`35091 / 35091 PASS` (`0 FAIL`)** (`13 + 256 + 34816 + 6`), giải thích bản chất toán học tỷ lệ khôi phục bản tin gốc `93,75%` / `74,17%` do không có tail-bit (`Bảng 4.4`).
  - Đối chiếu song song WaveDrom đặc tả và ảnh mô phỏng QuestaSim (`Hình 4.7`), waveform khi có lỗi 1–2 bit và phá hòa (`Hình 4.8`), waveform khi kiểm tra `II = 11` và async reset (`Hình 4.9`), kèm ảnh chụp terminal chạy Verilator (`Hình 4.10`).
- `4.6. Code Coverage Results`:
  - Báo cáo QuestaSim trên thực thể `dut` (`Hình 4.11` & `Bảng 4.5`, đạt **`143 / 143` bin (`100,00%`)**: `Statements 78/78`, `Branches 45/45`, `Conditions 0 bin`, `Expressions 10/10`, `FSM 4/4 + 6/6`, khớp ảnh chụp `fig_4_11_cov_baseline.png`).

---

## 5. LOGIC SYNTHESIS & PPA OPTIMIZATION
- `5.1. Timing Constraints (SDC) & Multi-Corner Setup (MMMC)`:
  - Khung text nguyên bản tệp `constraints.sdc` kèm giải thích ngắn gọn từng ràng buộc bằng biểu thức.
  - `Bảng 5.1`: Cấu hình 3 góc phân tích `MMMC` (`view_ss`, `view_tt`, `view_ff`) và trích xuất `RC` (`rc_typ`).
- `5.2. Baseline Logic Synthesis & PPA Bottleneck`:
  - `Hình 5.1` (`fig_5_1_syn_flow.png`): lưu đồ quy trình tổng hợp logic tổng quát theo phong cách `fig_2_3_asic_flow.png`.
  - Liệt kê và giải thích từng nhóm lệnh kịch bản tổng hợp trên `Cadence Genus 21.19`.
  - `Bảng 5.2`: Kết quả tổng hợp Baseline (`423` cell / `67` FF, `Cell Area 6356,89 µm²`, `Setup Slack +5,9 ps`, `Genus SS Power 1,5523 mW`) và nhận định giới hạn diện tích/công suất kích hoạt vòng tối ưu `5.3`.
- `5.3. Microarchitecture PPA Optimization & Re-Verification`:
  - `5.3.1. Microarchitecture Optimization`: `Hình 5.2` (`fig_5_2_opt_arch.png`), `Hình 5.3` (`fig_5_3_init_trellis.png`, trellis với `INIT = 4`), `Bảng 5.3` (`max_pm` và `max_cand` theo `t0..t8` trên `65536` khung), `Hình 5.4` (`fig_5_3_opt_acsu_node.png`), `Hình 5.5` (`fig_5_4_opt_smu_re.png`) kèm ví dụ phục hồi 2 bit thấp trên `16'hEF52`, `Hình 5.6` (`fig_5_5_opt_min_selector.png`), phương trình `(5.1)–(5.14)`, `Bảng 5.4` (đối chiếu kết nối nội bộ) và `Bảng 5.5` (so sánh thanh ghi 73 bit RTL / 67 FF xuống 57 bit RTL / 57 FF).
  - `5.3.2. Re-Verification of Optimized RTL`: `Bảng 5.6` (diễn biến giải mã `16'hEF52` trên RTL bản Tối ưu), `Hình 5.7` (`fig_5_opt_wave_ef52.png`, waveform `16'hEF52` bản Tối ưu), trích đoạn `exhaustive_65536.log` (`65536/65536 PASS`, `0` tràn) và `Hình 5.8` (`fig_5_6_opt_cov.png`, `138/138 = 100,00%`).
- `5.4. Optimized Hierarchical Logic Synthesis & Submodule PPA`:
  - `5.4.1. Top-Level & Submodule Synthesis Metrics`: giữ phân cấp bằng `auto_ungroup none`, `Hình 5.9` và `Bảng 5.7` (`340` cell, `57` FF, `5311,37 µm²`, `+387,6 ps`, `1,2180 mW`), `Bảng 5.8` (so sánh công suất Internal/Switching), `Bảng 5.9` kèm trích đoạn timing report Baseline vs Optimized, `Hình 5.10` và `Bảng 5.10` (phân bổ PPA theo 5 khối).
  - `5.4.2. Post-Synthesis Gate-Level Schematics`: `Hình 5.11–5.16` (đủ 6 ảnh schematic ánh xạ `sky130_scl_9T` cho `viterbi_top` và 5 khối).

---

## 6. PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION
- `6.1. Floorplanning, Partitioning & Power Planning`:
  - `6.1.1. Hierarchical Layout Strategy & Area Budget`: `Hình 6.1` (`fig_6_1_pd_macro_flow.png`), 5 nguyên tắc cơ bản và căn lưới `CoreSite` (`6983,44 µm²`).
  - `6.1.2. Macro Floorplanning & Pin Assignment`: lệnh `partition` và `Hình 6.2` (`fig_6_3_macro_fp_committed.png`, 5 khối cùng 182 pin).
  - `6.1.3. Power Planning`: `addStripe`/`sroute` và `Hình 6.3` (`fig_6_2_macro_power_grid.png`, Power Stripes `met4` + `met1` rails).
- `6.2. Macro Physical Implementation`:
  - `6.2.1. Standard Cell Placement & Clock Tree Synthesis`: lệnh P&R khối con, `Hình 6.4` (`fig_6_acsu_cells_postpnr.png`, phân bố cell `acsu` sau P&R) và `Hình 6.5` (`fig_6_acsu_cts.png`, Clock Tree nội khối `acsu`).
  - `6.2.2. Routing & Post-Route Optimization`: đi dây `met1..met4` nội khối, nhận xét mật độ `97,17%` và congestion trung gian `acsu`.
  - `6.2.3. Macro Layout Results & Physical Abstracts`: `Bảng 6.1` (cột DRC trước lắp ghép và hàng Tổng 5 khối), `Hình 6.6–6.10` (layout 5 khối macro).
- `6.3. Top-Level Integration & Assembly`:
  - `6.3.1. Inter-Macro Routing`: `Hình 6.11` (`fig_6_top_intermacro_route.png`, đi dây liên khối tầng top trước lắp ghép).
  - `6.3.2. Top-Level Optimization & Comparison`: `Bảng 6.2` (so sánh 2 lượt tầng top: `31 -> 23` active cell, `363,740 -> 278,042 µm²`, `-23,56%`, tách rõ `55` filler).
  - `6.3.3. Chip Assembly & Final Layout`: `assembleDesign`, `addFiller FILL1..FILL16`, `ecoRoute`, `Hình 6.12` (Clock Tree sau lắp ghép) và `Hình 6.13` (layout tổng + phân bố dây `met1..met5`).
- `6.4. Physical Verification & Post-Layout Simulation`:
  - `6.4.1. DRC & Connectivity Verification`: trích đoạn `verify_drc` / `verifyConnectivity` (`0` lỗi) và phạm vi đếm net (`484 / 485 / 526`).
  - `6.4.2. Static Timing Analysis`: `Hình 6.14` (`fig_6_macro_crit_path.png`, highlight critical path Setup SS), `Bảng 6.3` (nhóm 5 đoạn logic: 1 FF + 11 cell tổ hợp) và trích đoạn Setup/Hold STA.
  - `6.4.3. SDF Gate-Level Simulation`: `Hình 6.15` (full `16'hEF52`), `Hình 6.16` (zoom `C11`), `Hình 6.17` (terminal Xcelium) và `Bảng 6.4` (`35075` lượt kiểm tra, `Reset lúc khởi tạo`).
- `6.5. Post-Layout PPA Evaluation`:
  - `6.5.1. Area & Power Analysis`: `Hình 6.18` (`fig_6_14_sta_power.png`), `Bảng 6.5` (Top PPA), trích đoạn báo cáo công suất VCD TT (`VDD 1,8 V -> 1,291 mW`) và `Bảng 6.6` (5 khối + tầng top).
  - `6.5.2. Pre-Layout vs. Post-Layout Comparison`: `Bảng 6.7` (thay đổi PPA), `Bảng 6.8` (khảo sát STA trên layout 5 macro).
  - `6.5.3. Implementation Issues & Limitations`: tổng hợp các giới hạn còn tồn tại (mật độ, công suất FF, phạm vi lõi IP).

---

## 7. CONCLUSION & FUTURE WORK
- `7.1. Conclusion`: `Bảng 7.1` tổng kết mức độ hoàn thành các mục tiêu chức năng, kiểm chứng (`371/371` unit, `35091/35091` system, `65536/65536` vét cạn RTL, `100%` coverage cả hai phiên bản, `35075 lượt kiểm tra` SDF GLS). Phần này đối chiếu kết quả tổng hợp (`6356,89 -> 5311,37 µm²`, `1,5523 -> 1,2180 mW`) và các chỉ tiêu PPA của bản chốt phân cấp 5 khối macro (`200 MHz`, `6983,44 µm²`, `VCD TT 1,2908 mW`, `Setup +0,148 ns`, `Hold +0,176 ns`, `0 DRC`; ghi rõ góc FF `1,5587 mW`).
- `7.2. Limitations & Future Work`: Các giới hạn hiện tại (thông lượng `8/11` bit/chu kỳ, phạm vi khối lõi IP, không dùng tail-bit) và định hướng phát triển (`Clock Gating`, giải mã `soft-decision`, ghép `I/O Pad Ring` + `LVS` transistor cho Tape-out).

---

## REFERENCES
- Danh mục 11 tài liệu tham khảo chuẩn học thuật và tài liệu kỹ thuật chính hãng của công cụ EDA/PDK.
