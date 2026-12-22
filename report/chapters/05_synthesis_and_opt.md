# 5. LOGIC SYNTHESIS & PPA OPTIMIZATION

Chương 5 trình bày thiết lập ràng buộc SDC / MMMC, tổng hợp logic (Cadence Genus 21.19) cho kiến trúc Baseline, tối ưu vi kiến trúc xuống 57 Flip-Flop, tái kiểm chứng mã RTL tối ưu và tổng hợp netlist dùng cho bước thiết kế vật lý tại Chương 6.

## 5.1. Timing Constraints & Multi-Corner Setup

Toàn bộ quá trình tổng hợp và thiết kế vật lý sử dụng tệp ràng buộc `constraints.sdc` sau:

```tcl
# Clock: 200 MHz (5.0 ns period)
create_clock -name clk -period 5.0 [get_ports clk]
set_clock_uncertainty -setup 0.15 [get_clocks clk]
set_clock_uncertainty -hold  0.05 [get_clocks clk]
set_clock_transition 0.10 [get_clocks clk]

# Asynchronous active-low reset
set_false_path -from [get_ports rstn]

# I/O timing budgets (0.5 ns external delay)
set_input_delay  0.50 -clock clk [remove_from_collection [all_inputs] [get_ports {clk rstn}]]
set_output_delay 0.50 -clock clk [all_outputs]

# Driving cell and output load (20 fF = 0.02 pF)
set_driving_cell -lib_cell BUFX2 [remove_from_collection [all_inputs] [get_ports clk]]
set_load 0.02 [all_outputs]
set_max_transition 0.50 [current_design]
```

Ý nghĩa từng ràng buộc trong tệp `constraints.sdc`:

* `create_clock -name clk -period 5.0 [get_ports clk]`: chu kỳ xung nhịp $T_{\text{clk}} = 5{,}0\text{ ns}$ ($F_{\text{clk}} = 200\text{ MHz}$).
* `set_clock_uncertainty` (`-setup 0.15`, `-hold 0.05`): dự phòng jitter và Clock Skew $t_{\text{unc,setup}} = 0{,}15\text{ ns}$, $t_{\text{unc,hold}} = 0{,}05\text{ ns}$.
* `set_clock_transition 0.10 [get_clocks clk]`: thời gian chuyển mức danh định của `clk` là $t_{\text{slew,clk}} = 0{,}10\text{ ns}$.
* `set_false_path -from [get_ports rstn]`: bỏ qua đường truyền từ chân reset bất đồng bộ `rstn` trong phân tích đồng bộ Setup/Hold. *(Lưu ý: ràng buộc này loại trừ kiểm tra timing đồng bộ trên đường reset khỏi STA, không thay thế kiểm tra đồng bộ hóa lúc kết thúc reset).*
* `set_input_delay 0.50` và `set_output_delay 0.50`: dành $0{,}50\text{ ns}$ cho mạch ngoại vi; quỹ thời gian Setup (timing budget) cho logic nội còn $T_{\text{reg-reg}} = 5{,}0 - 0{,}15 = 4{,}85\text{ ns}$ và $T_{\text{io}} = 5{,}0 - 0{,}15 - 0{,}50 = 4{,}35\text{ ns}$.
* `set_driving_cell -lib_cell BUFX2`: mô hình hóa driving cell đầu vào (trừ `clk`) bằng `BUFX2`.
* `set_load 0.02 [all_outputs]`: tải điện dung ngoại vi $C_L = 0{,}02\text{ pF}$ ($20\text{ fF}$) trên 9 chân ra (`output_data[7:0]`, `output_done`).
* `set_max_transition 0.50 [current_design]`: giới hạn thời gian chuyển mức tối đa toàn mạch $t_{\text{slew,max}} = 0{,}50\text{ ns}$.

Cấu hình phân tích đa góc MMMC trên nền `sky130_scl_9T_0.0.3` gồm 3 góc PVT (Bảng 5.1): góc chậm `SS` (điện áp thấp, nhiệt độ cao làm cổng trễ lớn nhất, dùng kiểm tra Setup), góc nhanh `FF` (điện áp cao, nhiệt độ thấp làm cổng chạy nhanh nhất, dùng kiểm tra Hold) và góc danh định `TT` (điều kiện hoạt động tiêu chuẩn, dùng đánh giá công suất).

**Bảng 5.1.** Cấu hình các góc phân tích MMMC trên SkyWater 130nm

| Thành phần cấu hình | Tham số / Thư viện áp dụng | Điều kiện PVT và vai trò phân tích |
|---|---|---|
| `view_ss` (Slow-Slow) | `sky130_ss_1.62_125_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}62\text{ V}$, $T = 125\ ^\circ\text{C}$; kiểm tra Setup ở điều kiện xấu nhất (góc chậm nhất) |
| `view_tt` (Typical) | `sky130_tt_1.8_25_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}80\text{ V}$, $T = 25\ ^\circ\text{C}$; đánh giá công suất danh định |
| `view_ff` (Fast-Fast) | `sky130_ff_1.98_0_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}98\text{ V}$, $T = 0\ ^\circ\text{C}$; kiểm tra Hold ở góc nhanh nhất và công suất góc nhanh |
| `rc_typ` (RC Extraction) | `qrcTechFile_RCgen` | Trích xuất $R, C$ ký sinh cho các lớp kim loại `met1..met5` |

## 5.2. Baseline Logic Synthesis & PPA Bottleneck

Quy trình tổng hợp logic từ mã RTL Verilog-2001 sang netlist mức cổng cùng vòng lặp tối ưu khi chưa đạt chỉ tiêu PPA trước layout được thể hiện trong Hình 5.1.

![Lưu đồ quy trình tổng hợp logic từ RTL sang netlist cổng](../diagrams/fig_5_1_syn_flow.png)

**Hình 5.1.** Lưu đồ quy trình tổng hợp logic

Kịch bản tổng hợp logic trên Cadence Genus 21.19 sử dụng chuỗi lệnh Tcl sau:

```tcl
set_db init_lib_search_path /PDK/sky130_scl_9T_0.0.3/lib
set_db init_hdl_search_path ./rtl
set_db library sky130_ss_1.62_125_nldm.lib
set_db lef_library {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef \
                    /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set_db max_cpus_per_server 8
read_hdl -v2001 {bmu.v acsu.v smu_re.v min_selector.v fsm_controller.v viterbi_top.v}
elaborate viterbi_top
check_design -unresolved
read_sdc ./asic/constraints.sdc
set_db syn_generic_effort high
set_db syn_map_effort high
set_db syn_opt_effort high
syn_generic; syn_map; syn_opt
report_qor; report_timing; report_area; report_power; report_gates
write_hdl > viterbi_top_syn.v
write_sdc > viterbi_top_syn.sdc
```

Chức năng từng nhóm lệnh:

* `set_db`, `read_hdl -v2001`: nạp thư viện chậm nhất `sky130_ss_1.62_125_nldm.lib`, tệp vật lý `.tlef`/`.lef` để ước lượng kích thước cell cùng dây nối và 6 tệp mã Verilog-2001.
* `elaborate`, `check_design -unresolved`: dựng cây phân cấp từ `viterbi_top` và kiểm tra cổng hoặc module chưa liên kết.
* `read_sdc`, `syn_generic`, `syn_map`, `syn_opt`: áp `constraints.sdc` và chạy 3 bước tổng hợp ở chế độ tối ưu high.
* `report_*`, `write_hdl`, `write_sdc`: xuất báo cáo chất lượng kết quả (Quality of Results, QoR), timing, diện tích, công suất và xuất netlist cùng SDC sang Innovus.

Kết quả tổng hợp **kiến trúc Baseline** ở mốc 200 MHz được tổng hợp trong Bảng 5.2.

**Bảng 5.2.** Kết quả tổng hợp logic của kiến trúc Baseline

| Chỉ số đánh giá (Genus Synthesis) | Kết quả Baseline | Giới hạn mục tiêu | Nhận định |
|---|---:|---:|---|
| Tổng số cell (FF / Tổ hợp) | 423 (67 + 356) | - | Dư thanh ghi và logic MUX |
| Diện tích cell (Cell Area) | 6356,89 µm² | Die $\le 7000\ \mu\text{m}^2$ | Chiếm 90,8% giới hạn diện tích chip trước khi cộng Core/Ring/CTS |
| Setup Slack (`view_ss`) | +5,9 ps | $> 0\text{ ns}$ | Setup Slack nhỏ (+5,9 ps) |
| Công suất (SS Vectorless) | 1,5523 mW (43,54% Reg, 52,39% Logic) | $\le 1{,}50\text{ mW}$ | Vượt giới hạn 1,50 mW ngay ở bước tổng hợp |

Số liệu Bảng 5.2 cho thấy kiến trúc Baseline chưa đạt yêu cầu công suất (1,5523 mW > 1,50 mW), Setup Slack rất nhỏ (+5,9 ps) và tiệm cận giới hạn diện tích 7000 µm² trước công đoạn Place & Route. Ba nguyên nhân ở mức RTL:

* `acsu` dùng 5 bit cho mỗi PM (20 FF) cùng 8 bộ cộng song song và 4 bộ so sánh 5 bit; trên critical path tổng hợp `u_acsu_pm_s01_reg[0]/CK -> output_data[3]` (4344 ps, 19 tầng tổ hợp), tín hiệu đi từ thanh ghi PM qua cây so sánh 2 tầng của `min_selector` tới cổng đầu ra.
* `smu_re` lưu đủ 8 bit cho cả 4 thanh ghi (32 FF), dư 2 bit thấp luôn cố định theo chỉ số trạng thái.
* `min_selector` ghép 2 tầng so sánh nối tiếp và không khóa `output_data[7:0]` trong 8 chu kỳ giải mã, làm tăng trễ đầu ra và công suất chuyển mạch lên tải 20 fF.

## 5.3. Microarchitecture PPA Optimization & Re-Verification

### 5.3.1. Microarchitecture Optimization

Hình 5.2 tóm tắt ba cải tiến vi kiến trúc giúp giảm số thanh ghi từ 73 bit RTL (67 FF tổng hợp) xuống 57 Flip-Flop mà vẫn giữ nguyên hàm giải mã.

![Sơ đồ kiến trúc bản Tối ưu thể hiện 3 cải tiến PPA](../diagrams/fig_5_2_opt_arch.png)

**Hình 5.2.** Sơ đồ kiến trúc khối viterbi_top bản Tối ưu

Ba thay đổi được mô tả qua các phương trình sau:

1. **Thu gọn độ rộng Path Metric xuống 3 bit không dấu không tràn (20 -> 12 FF):** Khởi tạo `pm_s00 = 3'd0`, `pm_s01..s11 = 3'd4` và giữ nguyên phép cộng/so sánh nguyên không dấu thông thường (không dùng số học modulo):

```math
\text{sum}_a = \text{pm}_a + \{1'\text{b}0, \text{bm}_a\} \qquad \text{(5.1)}
```

```math
\text{sum}_b = \text{pm}_b + \{1'\text{b}0, \text{bm}_b\} \qquad \text{(5.2)}
```

```math
\text{surv\_dec} = (\text{sum}_a > \text{sum}_b) \qquad \text{(5.3)}
```

Kiểm chứng vét cạn trên toàn bộ 65536 khung đầu vào 16 bit (Bảng 5.3) xác nhận đối với cấu hình khung 8 bit và `INIT = 4`, giá trị PM lớn nhất bằng 5 và tổng ứng viên trước phép so sánh đạt tối đa $7 = 2^3 - 1$ (0 lần tràn 3 bit), đồng thời cho kết quả giải mã trùng khớp 100% với mô hình tham chiếu 5 bit (`INIT = 16`, Hình 5.3).

**Bảng 5.3.** Giá trị PM và tổng ứng viên lớn nhất theo từng bước trên 65536 khung

| Chỉ số (3 bit, `INIT = 4`) | `t0` | `t1` | `t2` | `t3` | `t4` | `t5` | `t6` | `t7` | `t8` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `max(PM)` | 4 | 5 | 4 | 3 | 3 | 4 | 4 | 5 | 5 |
| `max(PM + BM)` | - | 6 | 7 | 6 | 5 | 5 | 6 | 6 | 7 |

![Kiến trúc nút ACS 3 bit bản Tối ưu](../diagrams/fig_5_3_opt_acsu_node.png)

**Hình 5.3.** Kiến trúc nút ACS 3 bit của khối acsu bản Tối ưu

2. **Rút gọn `smu_re` theo 2 bit trạng thái cố định (32 -> 24 FF):** Từ phương trình (2.3)–(2.4), sau 2 bước giải mã, 2 bit thấp của mỗi survivor path bằng `{S1, S0}` (đảo thứ tự 2 bit chỉ số trạng thái `{S0, S1}`: `S01` kết thúc bằng `2'b10`, `S10` kết thúc bằng `2'b01`) nên chỉ cần lưu `h00..h11[7:2]` (4 × 6 = 24 FF):

```math
\text{hist\_s00} = \{\text{h00}, 2'\text{b}00\} \qquad \text{(5.4)}
```

```math
\text{hist\_s01} = \{\text{h01}, 2'\text{b}10\} \qquad \text{(5.5)}
```

```math
\text{hist\_s10} = \{\text{h10}, 2'\text{b}01\} \qquad \text{(5.6)}
```

```math
\text{hist\_s11} = \{\text{h11}, 2'\text{b}11\} \qquad \text{(5.7)}
```

Trong đó `next_h00 = {surv_dec[0] ? h01[6:2] : h00[6:2], surv_dec[0]}` (tương tự cho h01..h11, minh họa trong Hình 5.4).

![Kiến trúc khối smu_re 24 Flip-Flop bản Tối ưu](../diagrams/fig_5_4_opt_smu_re.png)

**Hình 5.4.** Kiến trúc Register Exchange của khối smu_re bản Tối ưu

3. **Làm phẳng `min_selector` 1 tầng và thêm Output Gating:** Thay cây 2 tầng bằng 6 bộ so sánh 3 bit song song $\text{le}_{ij}$ ($i < j$) giải mã sang 4 tín hiệu chọn one-hot:

```math
\text{le}_{ij} = (\text{pm}_{s_i} \le \text{pm}_{s_j}) \qquad \text{(5.8)}
```

```math
\text{sel}_{00} = \text{le}_{01} \land \text{le}_{02} \land \text{le}_{03} \qquad \text{(5.9)}
```

Tại `viterbi_top`, cổng đầu ra được khóa về `8'h00` khi giải mã để chặn chuyển mạch thừa ra tải 20 fF (Hình 5.5):

```math
\text{min\_en} = \text{rstn} \land \overline{\text{en} \lor \text{init}} \qquad \text{(5.10)}
```

```math
\text{output\_data} = \text{raw\_output\_data} \land \{8\{\text{min\_en}\}\} \qquad \text{(5.11)}
```

![Kiến trúc khối min_selector 1 tầng và Output Gating bản Tối ưu](../diagrams/fig_5_5_opt_min_selector.png)

**Hình 5.5.** Kiến trúc min_selector 1 tầng và Output Gating bản Tối ưu

### 5.3.2. Re-Verification of Optimized RTL

Bản Tối ưu được kiểm chứng lại toàn bộ từ tĩnh đến độ phủ mã nguồn trên QuestaSim (Hình 5.6):

![Báo cáo Code Coverage 100% của bản Tối ưu trên QuestaSim](../diagrams/fig_5_6_opt_cov.png)

**Hình 5.6.** Báo cáo Code Coverage của bản Tối ưu trên QuestaSim

* **Vét cạn không gian vào (65536 / 65536):** Testbench vét cạn chạy bằng Verilator 5.032 trên toàn bộ $2^{16} = 65536$ khung (`16'h0000..16'hFFFF`) đối chiếu trực tiếp RTL bản Tối ưu (`INIT = 4`) với hàm tham chiếu 5 bit (`INIT = 16`), đạt 65536 / 65536 PASS, 0 sai khác, `max_pm = 5`, `max_cand = 7` và 0 lần tràn.
* **Kiểm tra tĩnh và chạy lại toàn bộ testbench:** Verilator 0 error/warning; Yosys 0 latch (434 cell, 57 FF = 21 + 12 + 24); 5 unit-testbench đạt 371 / 371 PASS; system testbench đạt 35091 / 35091 PASS.
* **Code Coverage (138 / 138 = 100,00%):** Statements = 79/79 (24 + 5 + 29 + 21), Branches = 39/39, Expressions = 10/10, FSM = 4/4 States & 6/6 Transitions (Conditions: N/A, 0 bin vì chỉ dùng điều kiện đơn và `min_selector` dùng toàn bộ phép gán `assign`).

## 5.4. Optimized Hierarchical Logic Synthesis & Submodule PPA

### 5.4.1. Top-Level & Submodule Synthesis Metrics

Để phục vụ trực tiếp quy trình thiết kế vật lý 5 khối macro tại Chương 6, kịch bản tổng hợp Cadence Genus 21.19 cho bản Tối ưu bật tùy chọn `set_db auto_ungroup none` nhằm giữ nguyên cây phân cấp 5 khối con (`u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`) và xuất cặp tệp `viterbi_top_syn_hier.v` / `viterbi_top_syn_hier.sdc`. Kết quả tổng hợp mức top được thể hiện trong Hình 5.7 và chi tiết trong Bảng 5.4.

![Kết quả tổng hợp logic giữ phân cấp bản Tối ưu trên Cadence Genus 21.19](../diagrams/fig_5_7_genus_term.png)

**Hình 5.7.** Kết quả tổng hợp logic bản Tối ưu trên Cadence Genus

**Bảng 5.4.** Thống kê PPA tổng hợp của viterbi_top bản Tối ưu

| Nhóm mạch / Chỉ số | Số lượng / Diện tích | Leakage (mW) | Internal (mW) | Switching (mW) | Total Power (mW) | Tỷ trọng |
|---|---:|---:|---:|---:|---:|---:|
| Register (57 × DFFRX1) | 2171,02 µm² | 0,00042 | 0,4826 | 0,0943 | 0,5773 | 47,40% |
| Logic (283 cell tổ hợp) | 3140,36 µm² | 0,00022 | 0,2336 | 0,3530 | 0,5868 | 48,18% |
| Clock (Clock Tree ước lượng) | - | 0,00000 | 0,0000 | 0,0539 | 0,0539 | 4,42% |
| **Tổng `viterbi_top`** | **340 cell / 5311,37 µm²** | **0,00064** | **0,7162** | **0,5011** | **1,2180** | **100,00%** |

So với Baseline (Bảng 5.2), bản Tối ưu giữ phân cấp giảm 19,62% số cell (423 -> 340), giảm 16,45% diện tích cell (6356,89 -> 5311,37 µm²), tăng Setup Slack thêm +381,7 ps (+5,9 -> +387,6 ps) và giảm 21,54% công suất ước lượng (1,5523 -> 1,2180 mW). Đối chiếu critical path tổng hợp tại góc SS được tóm tắt trong Bảng 5.5.

**Bảng 5.5.** So sánh critical path tổng hợp giữa Baseline và bản Tối ưu

| Thông số critical path (Genus, SS) | Kiến trúc Baseline | Bản Tối ưu (giữ phân cấp) |
|---|---:|---:|
| Startpoint | `u_acsu_pm_s01_reg[0]/CK` | `u_fsm/in_shift_reg_reg[15]/CK` |
| Endpoint | `output_data[3]` | `u_smu/h00_reg[7]/D` |
| Số tầng cổng tổ hợp (gồm launch FF) | 19 (20) | 15 (16) |
| Data Path Delay (ps) | 4344 | 4307 |
| Required Time (ps) | 4350 | 4694 |
| Setup Slack theo QoR (ps) | +5,9 | +387,6 |

Theo Bảng 5.5, phần lớn mức cải thiện Setup Slack (+381,7 ps) đến từ việc critical path chuyển từ đường thanh ghi ra cổng (`output_data[3]`, phải trừ `output_delay = 500 ps`) sang đường nội bộ giữa hai thanh ghi (`u_fsm/in_shift_reg_reg[15] -> u_smu/h00_reg[7]`), giúp Required Time tăng từ 4350 ps lên 4694 ps trong khi Data Path Delay giảm nhẹ 37 ps.

Phân bổ diện tích cell và công suất của 5 khối con từ chính netlist giữ phân cấp `viterbi_top_syn_hier.v` được minh họa trong Hình 5.8 và chi tiết trong Bảng 5.6.

![Phân bổ diện tích và công suất theo 5 khối con ở bước tổng hợp logic](../diagrams/fig_5_8_genus_submodules.png)

**Hình 5.8.** Phân bổ diện tích và công suất theo khối con trên Genus

**Bảng 5.6.** Thống kê PPA tổng hợp theo từng khối con của bản Tối ưu

| Khối con | Module | Số cell | Diện tích cell ($\mu\text{m}^2$) | Leakage (mW) | Internal (mW) | Switching (mW) | Total Power (mW) |
|---|---|---:|---:|---:|---:|---:|---:|
| `u_acsu` | `acsu` | 103 | 1601,60 | 0,00018 | 0,2086 | 0,1797 | **0,3885** |
| `u_smu` | `smu_re` | 85 | 1573,03 | 0,00021 | 0,2569 | 0,0971 | **0,3542** |
| `u_fsm` | `fsm_controller` | 71 | 1352,12 | 0,00019 | 0,1877 | 0,0600 | **0,2479** |
| `u_min_sel` | `min_selector` | 64 | 618,93 | 0,00003 | 0,0479 | 0,0755 | **0,1234** |
| `u_bmu` | `bmu` | 7 | 57,13 | 0,00001 | 0,0043 | 0,0088 | **0,0131** |

* `u_acsu` và `u_smu` chiếm tỷ trọng lớn nhất (1601,60 µm² / 0,3885 mW và 1573,03 µm² / 0,3542 mW); `u_bmu` nhỏ nhất (57,13 µm², 0,0131 mW).
* Tổng 5 khối con là 330 cell (5202,81 µm²), chênh 10 cell (108,56 µm²) so với tổng mức `viterbi_top` giữ phân cấp (340 cell, 5311,37 µm²); phần chênh lệch này là cụm cổng Output Gating đặt trực tiếp trong `viterbi_top`.

### 5.4.2. Post-Synthesis Gate-Level Schematics

Sơ đồ cổng mức top của netlist giữ phân cấp sau bước `syn_opt` (340 cell, tương ứng Bảng 5.6) được trích xuất từ Cadence Genus 21.19 như trong Hình 5.9. Sơ đồ thể hiện đúng 5 khối con giữ nguyên phân cấp (`fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`) cùng cụm cổng Output Gating gồm `INVX2`, `NOR3X1` và 8 cổng `CLKAND2X2` đặt trước `output_data[7:0]`.

![Sơ đồ cổng mức top viterbi_top sau tổng hợp trên Cadence Genus 21.19](../diagrams/fig_5_9_genus_sch_top.png)

**Hình 5.9.** Sơ đồ cổng mức top viterbi_top sau tổng hợp trên Genus

Sơ đồ cổng đã ánh xạ thư viện `sky130_scl_9T` của từng khối con tương ứng với Bảng 5.6 lần lượt được trình bày ở Hình 5.10 (`fsm_controller`, 71 cell gồm Moore FSM, bộ đếm và thanh ghi dịch 16 bit), Hình 5.11 (`bmu`, 7 cell gồm `INVX2`, `CLKAND2X2` và `NOR2X1`), Hình 5.12 (`acsu`, 103 cell triển khai 4 nút ACS 3 bit), Hình 5.13 (`smu_re`, 85 cell thể hiện rõ 4 hàng × 6 tầng thanh ghi, tổng 24 Flip-Flop) và Hình 5.14 (`min_selector`, 64 cell triển khai mạch so sánh 1 tầng song song).

![Sơ đồ cổng khối fsm_controller sau tổng hợp trên Genus](../diagrams/fig_5_10_genus_sch_fsm.png)

**Hình 5.10.** Sơ đồ cổng khối fsm_controller sau tổng hợp trên Genus

![Sơ đồ cổng khối bmu sau tổng hợp trên Genus](../diagrams/fig_5_11_genus_sch_bmu.png)

**Hình 5.11.** Sơ đồ cổng khối bmu sau tổng hợp trên Genus

![Sơ đồ cổng khối acsu sau tổng hợp trên Genus](../diagrams/fig_5_12_genus_sch_acsu.png)

**Hình 5.12.** Sơ đồ cổng khối acsu sau tổng hợp trên Genus

![Sơ đồ cổng khối smu_re sau tổng hợp trên Genus](../diagrams/fig_5_13_genus_sch_smu.png)

**Hình 5.13.** Sơ đồ cổng khối smu_re sau tổng hợp trên Genus

![Sơ đồ cổng khối min_selector sau tổng hợp trên Genus](../diagrams/fig_5_14_genus_sch_min_sel.png)

**Hình 5.14.** Sơ đồ cổng khối min_selector sau tổng hợp trên Genus
