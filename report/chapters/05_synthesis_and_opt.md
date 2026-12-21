# 5. LOGIC SYNTHESIS & PPA OPTIMIZATION

Chương 5 trình bày thiết lập ràng buộc `SDC` / `MMMC`, tổng hợp logic (`Cadence Genus 21.19`) cho kiến trúc Baseline, tối ưu vi kiến trúc xuống `57` Flip-Flop, tái kiểm chứng mã `RTL` tối ưu và tổng hợp netlist bàn giao cho công đoạn thiết kế vật lý tại Chương 6.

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
* `set_clock_uncertainty` (`-setup 0.15`, `-hold 0.05`): dự phòng jitter và lệch pha $t_{\text{unc,setup}} = 0{,}15\text{ ns}$, $t_{\text{unc,hold}} = 0{,}05\text{ ns}$.
* `set_clock_transition 0.10 [get_clocks clk]`: thời gian chuyển mức danh định của `clk` là $t_{\text{slew,clk}} = 0{,}10\text{ ns}$.
* `set_false_path -from [get_ports rstn]`: bỏ qua đường truyền từ chân reset bất đồng bộ `rstn` trong phân tích đồng bộ Setup/Hold.
* `set_input_delay 0.50` và `set_output_delay 0.50`: dành $0{,}50\text{ ns}$ cho mạch ngoại vi; ngân sách Setup cho logic nội còn $T_{\text{reg-reg}} = 5{,}0 - 0{,}15 = 4{,}85\text{ ns}$ và $T_{\text{io}} = 5{,}0 - 0{,}15 - 0{,}50 = 4{,}35\text{ ns}$.
* `set_driving_cell -lib_cell BUFX2`: mô hình mạch lái đầu vào (trừ `clk`) bằng cell `BUFX2`.
* `set_load 0.02 [all_outputs]`: tải điện dung ngoại vi $C_L = 0{,}02\text{ pF}$ ($20\text{ fF}$) trên 9 chân ra (`output_data[7:0]`, `output_done`).
* `set_max_transition 0.50 [current_design]`: giới hạn độ dốc chuyển mức toàn mạch $t_{\text{slew,max}} = 0{,}50\text{ ns}$.

Cấu hình `MMMC` trên nền `sky130_scl_9T_0.0.3` gồm 3 góc `PVT` và tệp trích xuất ký sinh trong Bảng 5.1.

**Bảng 5.1.** Cấu hình các góc phân tích MMMC trên SkyWater 130nm

| Thành phần cấu hình | Tham số / Thư viện áp dụng | Điều kiện PVT và vai trò phân tích |
|---|---|---|
| `view_ss` (`Slow-Slow`) | `sky130_ss_1.62_125_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}62\text{ V}$, $T = 125\ ^\circ\text{C}$; kiểm tra Setup chậm nhất |
| `view_tt` (`Typical`) | `sky130_tt_1.8_25_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}80\text{ V}$, $T = 25\ ^\circ\text{C}$; đánh giá công suất danh định |
| `view_ff` (`Fast-Fast`) | `sky130_ff_1.98_0_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}98\text{ V}$, $T = 0\ ^\circ\text{C}$; kiểm tra Hold nhanh nhất và công suất góc nhanh |
| `rc_typ` (`RC Extraction`) | `qrcTechFile_RCgen` | Trích xuất $R, C$ ký sinh cho các lớp kim loại `met1..met5` |

## 5.2. Baseline Logic Synthesis & PPA Bottleneck

Kịch bản tổng hợp logic trên `Cadence Genus 21.19` sử dụng chuỗi lệnh Tcl sau:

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

* `set_db`, `read_hdl -v2001`: nạp thư viện chậm nhất `sky130_ss_1.62_125_nldm.lib`, tệp vật lý `.tlef`/`.lef` cho ước lượng dây nối (`PLE`) và 6 tệp mã Verilog-2001.
* `elaborate`, `check_design -unresolved`: dựng cây phân cấp từ `viterbi_top` và kiểm tra cổng hoặc module chưa liên kết.
* `read_sdc`, `syn_generic`, `syn_map`, `syn_opt`: áp `constraints.sdc` và chạy 3 bước tổng hợp ở chế độ tối ưu `high`.
* `report_*`, `write_hdl`, `write_sdc`: xuất báo cáo QoR, timing, diện tích, công suất và bàn giao netlist cùng SDC sang Innovus.

Kết quả tổng hợp **kiến trúc Baseline** ở mốc `200 MHz` được tổng hợp trong Bảng 5.2.

**Bảng 5.2.** Kết quả tổng hợp logic của kiến trúc Baseline

| Chỉ số đánh giá (Genus Synthesis) | Kết quả Baseline | Ngưỡng mục tiêu | Nhận định |
|---|---:|---:|---|
| Tổng số cell (`FF` / Tổ hợp) | `423` (`67` + `356`) | `<= 57` FF sau tối giản | Dư thanh ghi và logic MUX |
| Diện tích cell (`Cell Area`) | `6356,89 µm²` | Die $\le 7000\ \mu\text{m}^2$ | Đạt `90,8%` trần chip trước khi cộng Core/Ring/CTS |
| Setup Slack (`view_ss`) | `+5,9 ps` | $> 0\text{ ns}$ | Biên thời gian nhỏ (`+5,9 ps`) |
| Công suất (`SS` Vectorless) | `1,5523 mW` (`43,54%` Reg, `52,39%` Logic) | $\le 1{,}50\text{ mW}$ | Vượt ngưỡng `1,50 mW` ngay ở bước tổng hợp |

Số liệu Bảng 5.2 cho thấy kiến trúc Baseline chưa đạt yêu cầu công suất (`1,5523 mW > 1,50 mW`), sát giới hạn Setup (`+5,9 ps`) và gần chạm trần diện tích trước công đoạn `Place & Route`. *(Kết quả hậu layout của Baseline được đối chiếu riêng trong Bảng 6.8, Mục 6.4.)* Ba nguyên nhân ở mức `RTL`:

* `acsu` dùng `5` bit cho mỗi `PM` (`20` FF), kéo dài 8 bộ cộng/so sánh 5 bit trên đường găng `u_acsu_pm_s01_reg[0]/CK -> output_data[3]` (`4344 ps`).
* `smu_re` lưu đủ 8 bit cho cả 4 thanh ghi (`32` FF), dư `2` bit thấp luôn cố định theo chỉ số trạng thái.
* `min_selector` ghép 2 tầng so sánh nối tiếp và không khóa `output_data[7:0]` trong 8 chu kỳ giải mã, làm tăng trễ đầu ra và công suất chuyển mạch lên tải `20 fF`.

## 5.3. Microarchitecture PPA Optimization & Re-Verification

### 5.3.1. Microarchitecture Optimization

Hình 5.1 tóm tắt ba cải tiến vi kiến trúc giúp giảm số thanh ghi từ `73` bit `RTL` (`67` FF tổng hợp) xuống `57` Flip-Flop mà vẫn giữ nguyên hàm giải mã.

![Sơ đồ kiến trúc bản Tối ưu thể hiện 3 cải tiến PPA](../diagrams/fig_5_1_opt_arch.png)

**Hình 5.1.** Sơ đồ kiến trúc khối viterbi_top bản Tối ưu

Ba thay đổi được mô tả qua các phương trình sau:

1. **Thu gọn độ rộng Path Metric xuống `3` bit không dấu không tràn (`20 -> 12` FF):** Khởi tạo `pm_s00 = 3'd0`, `pm_s01..s11 = 3'd4` và giữ nguyên phép cộng/so sánh nguyên không dấu thông thường (không dùng số học modulo):

```math
\text{sum}_a = \text{pm}_a + \{1'\text{b}0, \text{bm}_a\}, \quad \text{sum}_b = \text{pm}_b + \{1'\text{b}0, \text{bm}_b\}, \quad \text{surv\_dec} = (\text{sum}_a > \text{sum}_b) \qquad \text{(5.1)}
```

Do $K = 3$ trên khung cố định 8 bước, sau bước $t_2$ các đường đi từ $S_{00}$ phủ đủ 4 trạng thái với $\text{PM} \le 4$; tổng ứng viên lớn nhất đạt $7 \le 2^3 - 1$, không tràn `3` bit (Hình 5.2).

![Kiến trúc nút ACS 3-bit bản Tối ưu](../diagrams/fig_5_2_opt_acsu_node.png)

**Hình 5.2.** Kiến trúc nút ACS 3-bit của khối acsu bản Tối ưu

2. **Rút gọn `smu_re` theo 2 bit trạng thái cố định (`32 -> 24` FF):** Từ phương trình (2.3), sau 2 bước giải mã, 2 bit thấp của mỗi `survivor path` trùng với chỉ số trạng thái nên chỉ cần lưu `h00..h11[7:2]` (`4 × 6 = 24` FF):

```math
\text{hist\_s00} = \{\text{h00}, 2'\text{b}00\},\ \text{hist\_s01} = \{\text{h01}, 2'\text{b}10\},\ \text{hist\_s10} = \{\text{h10}, 2'\text{b}01\},\ \text{hist\_s11} = \{\text{h11}, 2'\text{b}11\} \qquad \text{(5.2)}
```

Trong đó `next_h00 = {surv_dec[0] ? h01[6:2] : h00[6:2], surv_dec[0]}` (tương tự cho `h01..h11`, minh họa trong Hình 5.3).

![Kiến trúc khối smu_re 24 Flip-Flop bản Tối ưu](../diagrams/fig_5_3_opt_smu_re.png)

**Hình 5.3.** Kiến trúc Register Exchange của khối smu_re bản Tối ưu

3. **Làm phẳng `min_selector` 1 tầng và thêm `Output Gating`:** Thay cây 2 tầng bằng 6 bộ so sánh 3-bit song song $\text{le}_{ij}$ ($i < j$) giải mã sang 4 tín hiệu chọn one-hot:

```math
\text{le}_{ij} = (\text{pm}_{s_i} \le \text{pm}_{s_j}), \quad \text{sel}_{00} = \text{le}_{01} \land \text{le}_{02} \land \text{le}_{03} \qquad \text{(5.3)}
```

Tại `viterbi_top`, cổng đầu ra được khóa về `8'h00` khi giải mã để chặn chuyển mạch giả ra tải `20 fF` (Hình 5.4):

```math
\text{min\_en} = \text{rstn} \land \neg(\text{en} \lor \text{init}), \quad \text{output\_data} = \text{raw\_output\_data} \land \{8\{\text{min\_en}\}\} \qquad \text{(5.4)}
```

![Kiến trúc khối min_selector 1 tầng và Output Gating bản Tối ưu](../diagrams/fig_5_4_opt_min_selector.png)

**Hình 5.4.** Kiến trúc min_selector 1 tầng và Output Gating bản Tối ưu

### 5.3.2. Re-Verification of Optimized RTL

Bản Tối ưu được kiểm chứng lại toàn bộ từ tĩnh đến độ phủ mã nguồn trên `QuestaSim` (Hình 5.5):

![Báo cáo Code Coverage 100% của bản Tối ưu trên QuestaSim](../diagrams/fig_5_5_opt_cov.png)

**Hình 5.5.** Báo cáo Code Coverage của bản Tối ưu trên QuestaSim

* **Vét cạn không gian vào (`65.536 / 65.536`):** Mô phỏng toàn bộ $2^{16} = 65.536$ khung (`16'h0000..16'hFFFF`) đối chiếu mô hình tham chiếu 5-bit đạt `0` sai khác, `max_cand = 7`, `max_pm = 5`, `0` lần tràn.
* **Kiểm tra tĩnh & testbench đồng bộ:** `Verilator` `0` error/warning; `Yosys` `0` latch (`434` cell, `57` FF = `21 + 12 + 24`); 5 unit-testbench đạt `371 / 371 PASS`; system testbench đạt `35.091 / 35.091 PASS`.
* **Code Coverage (`138 / 138 = 100,00%`):** `Statements = 79/79` (`24 + 5 + 29 + 21`), `Branches = 39/39`, `Expressions = 10/10`, `FSM = 4/4` States & `6/6` Transitions (`Conditions = 0` bin vì chỉ dùng điều kiện đơn và `min_selector` dùng toàn bộ phép gán `assign`).

## 5.4. Optimized Logic Synthesis & Submodule PPA

### 5.4.1. Top-Level & Submodule Synthesis Metrics

Chạy lại kịch bản `Cadence Genus 21.19` cho bản Tối ưu thu được kết quả như trong Hình 5.6 và chi tiết trong Bảng 5.3.

![Kết quả tổng hợp logic bản Tối ưu trên Cadence Genus 21.19](../diagrams/fig_5_6_genus_term.png)

**Hình 5.6.** Kết quả tổng hợp logic bản Tối ưu trên Cadence Genus

Chi tiết diện tích và công suất từng nhóm mạch được hệ thống hóa trong Bảng 5.3.

**Bảng 5.3.** Thống kê PPA tổng hợp của viterbi_top bản Tối ưu

| Nhóm mạch / Chỉ số | Số lượng / Diện tích | Leakage (W) | Internal (mW) | Switching (mW) | Total Power (mW) | Tỷ trọng |
|---|---:|---:|---:|---:|---:|---:|
| `Register` (`57 × DFFRX1`) | `2171,02 µm²` | `4,237e-7` | `0,4814` | `0,0971` | `0,5789` | `48,51%` |
| `Logic` (`272` cell tổ hợp) | `2970,86 µm²` | `2,263e-7` | `0,2215` | `0,3388` | `0,5605` | `46,98%` |
| `Clock` (mạng xung nhịp ước lượng) | `-` | `0` | `0,0000` | `0,0539` | `0,0539` | `4,51%` |
| **Tổng `viterbi_top`** | **`329` cell / `5141,88 µm²`** *(Net `7666,37 µm²`)* | **`6,500e-7`** | **`0,7028`** | **`0,4898`** | **`1,1932`** | **`100,00%`** |

So với Baseline (`Bảng 5.2`), bản Tối ưu giảm `22,2%` số cell (`423 -> 329`), giảm `19,11%` diện tích cell (`6356,89 -> 5141,88 µm²`), tăng `Setup Slack` từ `+5,9 ps` lên `+674,7 ps` và giảm `23,13%` công suất ước lượng (`1,5523 -> 1,1932 mW`).

Để khảo sát tỷ trọng từng khối con, nhóm chạy thêm một lượt tổng hợp giữ phân cấp (`set_db auto_ungroup none`), cho kết quả minh họa trong Hình 5.7 và chi tiết trong Bảng 5.4.

![Phân bổ Diện tích và Công suất theo 5 Submodule ở bước Tổng hợp Logic](../diagrams/fig_5_7_genus_submodules.png)

**Hình 5.7.** Phân bổ diện tích và công suất theo submodule trên Genus

**Bảng 5.4.** Thống kê PPA tổng hợp theo từng submodule của bản Tối ưu

| Instance | Module | Cell Count | Cell Area ($\mu\text{m}^2$) | Net Area ($\mu\text{m}^2$) | Leakage (W) | Internal (mW) | Switching (mW) | Total Power (mW) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `u_acsu` | `acsu` | 103 | `1601,60` | `1820,19` | `1,817e-7` | `0,2086` | `0,1797` | **`0,3885`** |
| `u_smu` | `smu_re` | 85 | `1573,03` | `1196,95` | `2,105e-7` | `0,2569` | `0,0971` | **`0,3542`** |
| `u_fsm` | `fsm_controller` | 71 | `1352,12` | `1199,96` | `1,949e-7` | `0,1877` | `0,0600` | **`0,2479`** |
| `u_min_sel` | `min_selector` | 64 | `618,93` | `1074,44` | `3,446e-8` | `0,0479` | `0,0755` | **`0,1234`** |
| `u_bmu` | `bmu` | 7 | `57,13` | `38,83` | `7,468e-9` | `0,0043` | `0,0088` | **`0,0131`** |

* `u_acsu` và `u_smu` chiếm tỷ trọng lớn nhất (`1601,60 µm²` / `0,3885 mW` và `1573,03 µm²` / `0,3542 mW`); `u_bmu` nhỏ nhất (`57,13 µm²`, `0,0131 mW`).
* Tổng 5 khối con là `330` cell (`5202,81 µm²`), chênh `10` cell (`108,56 µm²`) so với tổng mức `viterbi_top` giữ phân cấp (`340` cell, `5311,37 µm²`); phần chênh lệch này là cụm cổng `Output Gating` đặt trực tiếp trong `viterbi_top`.

### 5.4.2. Post-Synthesis Gate-Level Schematics

Sơ đồ cổng mức top của netlist giữ phân cấp sau bước `syn_opt` (`340` cell, tương ứng Bảng 5.4) được trích xuất từ `Cadence Genus 21.19` như trong Hình 5.8. Sơ đồ thể hiện đúng 5 khối con giữ nguyên phân cấp (`fsm_controller`, `bmu`, `acsu`, `smu_re`, `min_selector`) cùng cụm cổng `Output Gating` gồm `INVX2`, `NOR3X1` và 8 cổng `CLKAND2X2` đặt trước `output_data[7:0]`.

![Sơ đồ cổng mức top viterbi_top sau tổng hợp trên Cadence Genus 21.19](../diagrams/fig_5_8_genus_sch_top.png)

**Hình 5.8.** Sơ đồ cổng mức top viterbi_top sau tổng hợp trên Genus

Sơ đồ cổng đã ánh xạ thư viện `sky130_scl_9T` của từng khối con tương ứng với Bảng 5.4 lần lượt được trình bày từ Hình 5.9 đến Hình 5.13: `u_fsm` (`71` cell, Hình 5.9) gồm Moore FSM, bộ đếm và thanh ghi dịch 16 bit; `u_bmu` (`7` cell, Hình 5.10) gồm `INVX2`, `CLKAND2X2` và `NOR2X1`; `u_acsu` (`103` cell, Hình 5.11) triển khai 4 nút ACS 3-bit; `u_smu` (`85` cell, Hình 5.12) thể hiện rõ 4 hàng × 6 tầng thanh ghi (`24` Flip-Flop); và `u_min_sel` (`64` cell, Hình 5.13) triển khai cây so sánh 1 tầng bằng các cổng `OAI221X1`, `AOI22X1`, `NAND`, `NOR` và `OR`.

![Sơ đồ cổng khối fsm_controller sau tổng hợp trên Genus](../diagrams/fig_5_9_genus_sch_fsm.png)

**Hình 5.9.** Sơ đồ cổng khối fsm_controller sau tổng hợp trên Genus

![Sơ đồ cổng khối bmu sau tổng hợp trên Genus](../diagrams/fig_5_10_genus_sch_bmu.png)

**Hình 5.10.** Sơ đồ cổng khối bmu sau tổng hợp trên Genus

![Sơ đồ cổng khối acsu sau tổng hợp trên Genus](../diagrams/fig_5_11_genus_sch_acsu.png)

**Hình 5.11.** Sơ đồ cổng khối acsu sau tổng hợp trên Genus

![Sơ đồ cổng khối smu_re sau tổng hợp trên Genus](../diagrams/fig_5_12_genus_sch_smu.png)

**Hình 5.12.** Sơ đồ cổng khối smu_re sau tổng hợp trên Genus

![Sơ đồ cổng khối min_selector sau tổng hợp trên Genus](../diagrams/fig_5_13_genus_sch_min_sel.png)

**Hình 5.13.** Sơ đồ cổng khối min_selector sau tổng hợp trên Genus
