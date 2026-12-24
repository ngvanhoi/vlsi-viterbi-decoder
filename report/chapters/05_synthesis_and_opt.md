# 5. LOGIC SYNTHESIS AND PPA OPTIMIZATION

Nhóm thiết lập các ràng buộc SDC/MMMC và tổng hợp bản Baseline bằng Cadence Genus 21.19. Dựa trên kết quả PPA, nhóm tối ưu kiến trúc, kiểm chứng lại RTL và tổng hợp netlist cho bước thiết kế vật lý ở Chương 6.

## 5.1. Timing Constraints and Multi-Corner Setup

Trong bước tổng hợp logic, Genus ánh xạ thiết kế RTL sang các standard cell trong thư viện công nghệ. Genus đọc RTL, đặc tính cell `.lib`, dữ liệu vật lý `.lef` và ràng buộc `.sdc`, sau đó xuất netlist cùng báo cáo timing, diện tích và công suất.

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
* `set_false_path -from [get_ports rstn]`: bỏ qua đường truyền từ chân reset bất đồng bộ `rstn` trong phân tích đồng bộ Setup/Hold. (Lưu ý: ràng buộc này loại trừ kiểm tra timing đồng bộ trên đường reset khỏi STA, không thay thế kiểm tra đồng bộ hóa lúc kết thúc reset).
* `set_input_delay` và `set_output_delay` dành 0,50 ns cho mạch ngoài ở mỗi đường vào hoặc ra. Quỹ thời gian giữa hai thanh ghi $T_{\text{reg-reg}} = 5{,}0 - 0{,}15 = 4{,}85\text{ ns}$ chưa trừ $T_{\text{setup}}$ của FF đích. Với đường qua một cổng I/O, $T_{\text{io}} = 4{,}85 - 0{,}50 = 4{,}35\text{ ns}$.
* `set_driving_cell -lib_cell BUFX2`: mô hình hóa driving cell đầu vào (trừ `clk`) bằng `BUFX2`.
* `set_load 0.02 [all_outputs]`: tải điện dung ngoại vi $C_L = 0{,}02\text{ pF}$ ($20\text{ fF}$) trên 9 chân ra (`output_data[7:0]`, `output_done`). Mức tải này mô phỏng điện dung dây và đầu vào mạch nhận.
* `set_max_transition 0.50 [current_design]`: giới hạn thời gian chuyển mức tối đa toàn mạch $t_{\text{slew,max}} = 0{,}50\text{ ns}$. Giới hạn bằng 10% chu kỳ giúp kiểm soát các cạnh tín hiệu quá chậm.

Bảng 5.1 liệt kê các góc PVT trong cấu hình MMMC của thư viện `sky130_scl_9T_0.0.3`.

**Bảng 5.1.** Cấu hình các góc phân tích MMMC trên SkyWater 130 nm

| Thành phần cấu hình | Tham số / Thư viện áp dụng | Điều kiện PVT và vai trò phân tích |
|---|---|---|
| `view_ss` (Slow-Slow) | `sky130_ss_1.62_125_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}62\text{ V}$, $T = 125\text{ °C}$; kiểm tra Setup ở điều kiện xấu nhất (góc chậm nhất) |
| `view_tt` (Typical) | `sky130_tt_1.8_25_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}80\text{ V}$, $T = 25\text{ °C}$; đánh giá công suất danh định |
| `view_ff` (Fast-Fast) | `sky130_ff_1.98_0_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}98\text{ V}$, $T = 0\text{ °C}$; kiểm tra Hold ở góc nhanh nhất và công suất góc nhanh |
| `rc_typ` (RC Extraction) | `qrcTechFile_RCgen` | Trích xuất $R, C$ ký sinh cho các lớp kim loại `met1..met5` |

## 5.2. Baseline Synthesis and PPA Analysis

Quy trình tổng hợp logic từ mã RTL Verilog-2001 sang netlist mức cổng cùng vòng lặp tối ưu khi chưa đạt chỉ tiêu PPA trước layout được thể hiện trong Hình 5.1.

![Quy trình tổng hợp logic từ RTL sang netlist cổng](../diagrams/fig_5_1_syn_flow.png)

**Hình 5.1.** Quy trình tổng hợp logic

Trên Hình 5.1, `syn_generic` tối ưu logic chưa phụ thuộc thư viện, `syn_map` ánh xạ sang standard cell và `syn_opt` tối ưu mạch đã ánh xạ theo ràng buộc. Genus tổng hợp tại góc chậm nhất SS cho Setup, còn Innovus kiểm tra cả ba góc SS, TT và FF. Nhóm đặt `auto_ungroup none` cho cả Baseline và bản Tối ưu để giữ ranh giới năm khối và so sánh hai kiến trúc trong cùng điều kiện.

Kịch bản tổng hợp logic trên Cadence Genus 21.19 sử dụng chuỗi lệnh Tcl sau:

```tcl
set_db init_lib_search_path /PDK/sky130_scl_9T_0.0.3/lib
set_db init_hdl_search_path ./rtl
set_db library sky130_ss_1.62_125_nldm.lib
set_db lef_library {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef \
                    /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set_db max_cpus_per_server 8
set_db auto_ungroup none
read_hdl -v2001 {bmu.v acsu.v smu_re.v min_selector.v fsm_controller.v viterbi_top.v}
elaborate viterbi_top
check_design -unresolved
read_sdc ./asic/constraints.sdc
set_db syn_generic_effort high
set_db syn_map_effort high
set_db syn_opt_effort high
syn_generic; syn_map; syn_opt
report_qor; report_timing; report_area; report_power; report_gates
write_hdl > viterbi_top_syn_hier.v
write_sdc > viterbi_top_syn_hier.sdc
```

Chức năng từng nhóm lệnh:

* `set_db`, `read_hdl -v2001`: nạp thư viện chậm nhất `sky130_ss_1.62_125_nldm.lib`, tệp vật lý `.tlef`/`.lef` để ước lượng kích thước cell cùng dây nối và 6 tệp mã Verilog-2001.
* `elaborate`, `check_design -unresolved`: dựng cây phân cấp từ `viterbi_top` và kiểm tra cổng hoặc module chưa liên kết.
* `read_sdc`, `syn_generic`, `syn_map`, `syn_opt`: áp `constraints.sdc` và chạy 3 bước tổng hợp ở chế độ tối ưu high.
* `report_*`, `write_hdl`, `write_sdc`: xuất báo cáo chất lượng kết quả (Quality of Results, QoR), timing, diện tích, công suất và xuất netlist cùng SDC sang Innovus.

Bảng 5.2 trình bày kết quả tổng hợp Baseline ở 200 MHz.

**Bảng 5.2.** Kết quả tổng hợp logic của kiến trúc Baseline

| Chỉ số đánh giá (Genus Synthesis) | Kết quả Baseline | Giới hạn mục tiêu | Nhận định |
|---|---:|---:|---|
| Tổng số cell | 459 | - | 67 FF và 392 cell tổ hợp |
| Diện tích cell | 6705,39 µm² | Die $\le 7000\text{ µm}^{2}$ | 95,79% giới hạn die |
| Setup Slack (SS) | +8,0 ps | $\ge 0\text{ ns}$ | Đạt ở 200 MHz |
| Công suất (SS vectorless) | 1,61332 mW | $\le 1{,}50\text{ mW}$ | Vượt 0,11332 mW |

Riêng các cell đã chiếm 6705,39 µm². Nếu die có diện tích 7000 µm² thì chỉ còn 294,61 µm² cho khoảng trống và các cell bổ sung khi triển khai vật lý. Đường chậm nhất chỉ còn dư 8 ps trước khi đi dây. Công suất ước lượng tại SS cũng vượt mục tiêu. Từ các kết quả này, nhóm tập trung vào ba khối sau.

* `acsu` dùng 20 FF để lưu bốn PM 5 bit. Độ rộng PM cũng quyết định độ rộng của tám bộ cộng và bốn bộ so sánh. Đường chậm nhất đi từ `u_acsu/pm_s10_reg[1]/CK` qua 25 tầng logic trong `min_selector` đến `output_data[5]`, với tổng trễ 4342 ps.
* `smu_re` khai báo 32 bit RTL (26 FF sau tổng hợp), trong đó hai bit thấp mỗi hàng có thể suy ra từ trạng thái sau hai bước.
* `min_selector` ghép 2 tầng so sánh nối tiếp và không khóa `output_data[7:0]` trong 8 chu kỳ giải mã, nên dữ liệu trung gian có thể chuyển mạch trên tải 20 fF.

## 5.3. Architecture Optimization and RTL Verification

### 5.3.1. Architecture Optimization

Hình 5.2 minh họa bốn thay đổi trong kiến trúc bộ giải mã. Ở mức RTL, bản Baseline khai báo 73 bit thanh ghi. Sau tổng hợp, số FF giảm từ 67 ở bản Baseline xuống 57 ở bản Tối ưu.

![Sơ đồ kiến trúc bản Tối ưu thể hiện 4 thay đổi PPA](../diagrams/fig_5_2_opt_arch.png)

**Hình 5.2.** Sơ đồ kiến trúc khối viterbi_top bản Tối ưu

Theo luồng dữ liệu trên Hình 5.2, `acsu` chuyển sang PM 3 bit, `smu_re` lưu 6 bit mỗi hàng và `min_selector` so sánh song song trước cụm Output Gating.

1. **Giảm độ rộng Path Metric từ 5 xuống 3 bit.** Bốn thanh ghi PM chỉ còn 12 FF. Nhóm khởi tạo `pm_s00 = 3'd0`, ba PM còn lại bằng `3'd4` và dùng phép cộng, so sánh không dấu.

Trong (5.1) và (5.2), mỗi BM có 2 bit. Ghép `1'b0` vào bên trái BM giữ nguyên giá trị và đưa hai toán hạng về cùng độ rộng 3 bit. Theo quy tắc phá hòa ở Chương 3, nhánh B chỉ thắng khi tổng của nó nhỏ hơn tổng của nhánh A. Vì vậy, (5.3) dùng dấu `>` để `surv_dec` bằng 0 khi hai tổng bằng nhau, tức chọn nhánh A.

```math
\mathrm{sum}_a = \mathrm{pm}_a + \{\text{1'b0}, \mathrm{bm}_a\} \qquad \text{(5.1)}
```

```math
\mathrm{sum}_b = \mathrm{pm}_b + \{\text{1'b0}, \mathrm{bm}_b\} \qquad \text{(5.2)}
```

```math
\text{surv\_dec} = (\mathrm{sum}_a > \mathrm{sum}_b) \qquad \text{(5.3)}
```

Mức phạt ban đầu phải đủ lớn để loại các đường xuất phát ngoài $S_{00}$. Theo Bảng 2.1, tại $t_1$ chỉ $S_{00}$ và $S_{10}$ có đường đi từ $S_{00}$. Hai trạng thái còn lại nhận các nhánh mang nhãn `01` hoặc `10` với PM ban đầu bằng 4. Tại $t_2$, mỗi đích có một ứng viên từ mỗi nhóm trạng thái. Vì BM nằm trong khoảng từ 0 đến 2, có thể xét hai trường hợp sau.

* Nếu cặp đầu là `00` hoặc `11`, hai PM hợp lệ tại $t_1$ là 0 và 2. Cả hai PM còn lại đều bằng 5. Ở $t_2$, ứng viên hợp lệ có tổng tối đa 4, còn ứng viên xuất phát sai có tổng ít nhất 5.
* Nếu cặp đầu là `01` hoặc `10`, hai PM hợp lệ tại $t_1$ đều bằng 1, hai PM còn lại đều bằng 4. Ở $t_2$, hai cận tương ứng là 3 và 4.

Hình 5.3 minh họa hai bước đầu của khung `16'hEF52`. Mỗi nút tròn ghi PM của một trạng thái. Nét liền chỉ đường xuất phát từ $S_{00}$, nét đứt chỉ đường xuất phát từ trạng thái khác. Sau cặp `11`, PM tại $S_{01}$ và $S_{11}$ đều bằng 5. Khi nhận tiếp `10`, cả bốn nút ACS đều chọn nhánh nét liền. Với `INIT = 4`, kết quả PM `[3, 0, 3, 2]` trùng với Baseline tại C5 ở mục 3.4.4.

![Trellis với INIT = 4](../diagrams/fig_5_3_init_trellis.png)

**Hình 5.3.** Hai bước đầu của trellis với INIT = 4 cho khung 16'hEF52

Việc chọn độ rộng 3 bit còn phụ thuộc vào tổng PM và BM ở từng bước.

Trước mỗi cạnh cập nhật PM, testbench mở rộng toán hạng lên 4 bit và tính lại cả tám tổng ứng viên. Nếu tổng vượt 7, bit thứ tư sẽ báo tràn dù bộ cộng 3 bit trong DUT đã bỏ bit này. Trên 65536 đầu vào, không có tổng nào vượt 7 và mọi kết quả giải mã tại C11 đều khớp mô hình 5 bit dùng `INIT = 16`. Bảng 5.3 ghi giá trị lớn nhất ở từng bước của nút ACS trong Hình 5.4.

**Bảng 5.3.** PM và tổng ứng viên lớn nhất mỗi bước trên 65536 khung

| Chỉ số (3 bit, `INIT = 4`) | `t0` | `t1` | `t2` | `t3` | `t4` | `t5` | `t6` | `t7` | `t8` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `max(PM)` | 4 | 5 | 4 | 3 | 3 | 4 | 4 | 5 | 5 |
| `max(PM + BM)` | - | 6 | 7 | 6 | 5 | 5 | 6 | 6 | 7 |

Để đối chiếu hai cách khởi tạo, nhóm tính thêm hai dãy cực đại cho Baseline theo (2.6). Từ mỗi bộ bốn PM ở bước trước, nhóm lần lượt xét bốn cặp nhận `00`, `01`, `10` và `11`. Các bộ PM trùng nhau chỉ cần xét một lần vì tám tổng ở bước kế tiếp chỉ phụ thuộc vào bốn PM và cặp nhận mới. Phép tính dùng số nguyên đầy đủ trước khi lấy cực tiểu.

Với `INIT = 16`, các cực đại PM từ `t0` tới `t8` lần lượt là `16, 17, 4, 3, 3, 4, 4, 5, 5`. Cực đại tổng ứng viên từ `t1` tới `t8` là `18, 19, 6, 5, 5, 6, 6, 7`. Khi giảm `INIT` từ 16 xuống 4, giá trị lớn nhất của PM + BM giảm từ 18 xuống 6 ở `t1` và từ 19 xuống 7 ở `t2`. Từ `t2`, cả hai cách khởi tạo đều đã loại những đường xuất phát sai. Vì vậy, bốn PM trùng nhau từ `t2` và tám tổng ứng viên trùng nhau từ `t3`.

Có thể giới hạn độ chênh giữa các PM mà không cần liệt kê mọi chuỗi nhận. Gọi $m_k$ là PM nhỏ nhất ở bước $k$. Từ trạng thái đạt $m_k$, hai bit vào tiếp theo đủ để đi tới bất kỳ đích nào vì chúng thay thế cả hai bit nhớ. Mỗi nhánh có BM tối đa bằng 2, nên tại bước $k+2$, mỗi đích có ít nhất một đường với tổng không quá $m_k+4$. Mặt khác, mọi BM đều không âm nên không đường nào có tổng nhỏ hơn $m_k$.

Do đó, từ bước thứ hai, chênh lệch giữa PM lớn nhất và nhỏ nhất tại cùng một bước không vượt quá 4. Cận này giới hạn độ chênh, trong khi bộ cộng phải biểu diễn giá trị tuyệt đối của cả hai ứng viên. Vì vậy, nhóm vẫn kiểm tra tổng trước phép chọn ở Bảng 5.3.

Tại `t2` và `t8`, tổng ứng viên đạt đúng 7, giá trị lớn nhất của 3 bit không dấu. Cận này chỉ được kiểm chứng cho cấu hình khung đang xét.

![Kiến trúc nút ACS 3 bit bản Tối ưu](../diagrams/fig_5_3_opt_acsu_node.png)

**Hình 5.4.** Kiến trúc nút ACS 3 bit của khối acsu bản Tối ưu

Trong Hình 5.4, hai bộ cộng làm việc song song. Mạch chỉ chọn nhánh B khi tổng của nhánh A lớn hơn tổng của nhánh B. Nếu hai tổng bằng nhau, mạch chọn A.

2. **Giảm dung lượng lưu trữ trong `smu_re` từ 32 xuống 24 bit.** Theo (2.3) và (2.4), sau khi xử lý $u(k)$, trạng thái đích có $S_0^+ = u(k)$ và $S_1^+ = u(k-1)$. Trong khi đó, `smu_re` dịch trái history của nhánh thắng và ghi $u(k)$ vào bit thấp nhất. Sau ít nhất hai bước, `hist[0]` chứa $u(k)$ và `hist[1]` chứa $u(k-1)$.

Với mỗi trạng thái đích `S0S1`, hai bit `hist[1:0]` vì thế có thứ tự `{S1, S0}`. Chẳng hạn, từ bước thứ hai, mọi đường đến `S01` đều kết thúc bằng `10`. Mạch chỉ cần lưu sáu bit cao `h[7:2]` của mỗi hàng, tổng cộng $4 \times 6 = 24$ FF. Hai bit thấp được ghép lại theo (5.4)–(5.7).

```math
\mathrm{hist}_{00} = \{\mathrm{h}_{00}, \text{2'b00}\} \qquad \text{(5.4)}
```

```math
\mathrm{hist}_{01} = \{\mathrm{h}_{01}, \text{2'b10}\} \qquad \text{(5.5)}
```

```math
\mathrm{hist}_{10} = \{\mathrm{h}_{10}, \text{2'b01}\} \qquad \text{(5.6)}
```

```math
\mathrm{hist}_{11} = \{\mathrm{h}_{11}, \text{2'b11}\} \qquad \text{(5.7)}
```

Trong đó `next_h00 = {surv_dec[0] ? h01[6:2] : h00[6:2], surv_dec[0]}` (tương tự cho h01..h11, minh họa trong Hình 5.5).

![Kiến trúc khối smu_re 24 Flip-Flop bản Tối ưu](../diagrams/fig_5_4_opt_smu_re.png)

**Hình 5.5.** Kiến trúc Register Exchange của khối smu_re bản Tối ưu

Hình 5.5 cho thấy `hist_s00[1:0] = 2'b00` và `hist_s01[1:0] = 2'b10`. Khi dịch trái một bit, bit `[1]` của tiền nhiệm được chọn chuyển tới `[2]`. Giá trị này bằng 0 nếu chọn `S00` và bằng 1 nếu chọn `S01`, đúng bằng `surv_dec[0]`.

**Ví dụ phục hồi hai bit thấp của `smu_re` trên khung `16'hEF52`.** Trong Bảng 5.6, mỗi hàng ghi giá trị thanh ghi ở đầu chu kỳ. Tín hiệu tổ hợp `surv_dec` trong chu kỳ đó quyết định dữ liệu chốt ở cạnh lên tiếp theo.

Ở đầu C8 ($t_5$), cả bốn thanh ghi 6 bit đều bằng `000100`. Trong C8, `surv_dec[1] = 1` nên `next_h01` lấy `h11[6:2] = 00100` và ghép thêm `1`. Đầu C9 ($t_6$), `h01` nhận `001001`, tương ứng với `hist_s01 = 8'h26`.

Trong C9, `surv_dec[1] = 1` nên mạch ghép `h11[6:2] = 01001` với `1`. Đầu C10 ($t_7$), `h01` nhận `010011` và `hist_s01 = 8'h4E`. Trong C10, `surv_dec[1] = 0` nên mạch ghép `h10[6:2] = 10011` với `0`. Đầu C11 ($t_8$), `h01` nhận `100110`. Ghép thêm hậu tố `10` của trạng thái `S01`, ta được `hist_s01 = 8'b10011010` (`8'h9A`).

3. **So sánh song song trong `min_selector`.** Để rút ngắn đường từ thanh ghi PM tới đầu ra, nhóm thực hiện các phép so sánh độc lập trong cùng một tầng. Bốn PM tạo thành $C_4^2 = 6$ cặp khác nhau. Để so sánh đồng thời mọi cặp, nhóm thay cây hai tầng bằng sáu bộ so sánh 3 bit song song $\mathrm{le}_{ij}$ với $0 \le i < j \le 3$. Chỉ số 0, 1, 2, 3 của $\mathrm{pm}$ lần lượt ứng với các trạng thái $S_{00}, S_{01}, S_{10}, S_{11}$. Kết quả so sánh được giải mã thành bốn tín hiệu chọn one-hot.

Để ưu tiên chỉ số nhỏ hơn khi hòa, PM của trạng thái được chọn phải nhỏ hơn mọi PM có chỉ số thấp hơn và nhỏ hơn hoặc bằng mọi PM có chỉ số cao hơn. Chẳng hạn, để chọn $S_{01}$, cần $\mathrm{pm}_1 < \mathrm{pm}_0$ nhưng chỉ cần $\mathrm{pm}_1 \le \mathrm{pm}_2$ và $\mathrm{pm}_1 \le \mathrm{pm}_3$. Điều kiện đầu là phủ định của $\mathrm{le}_{01}$ trong (5.8), nên (5.10) dùng $\overline{\mathrm{le}_{01}}$ cùng với $\mathrm{le}_{12}$ và $\mathrm{le}_{13}$.

```math
\mathrm{le}_{ij} = (\mathrm{pm}_{i} \le \mathrm{pm}_{j}) \qquad \text{(5.8)}
```

```math
\mathrm{sel}_{00} = \mathrm{le}_{01} \land \mathrm{le}_{02} \land \mathrm{le}_{03} \qquad \text{(5.9)}
```

```math
\mathrm{sel}_{01} = \overline{\mathrm{le}_{01}} \land \mathrm{le}_{12} \land \mathrm{le}_{13} \qquad \text{(5.10)}
```

```math
\mathrm{sel}_{10} = \overline{\mathrm{le}_{02}} \land \overline{\mathrm{le}_{12}} \land \mathrm{le}_{23} \qquad \text{(5.11)}
```

```math
\mathrm{sel}_{11} = \overline{\mathrm{le}_{03}} \land \overline{\mathrm{le}_{13}} \land \overline{\mathrm{le}_{23}} \qquad \text{(5.12)}
```

4. **Output Gating tại `viterbi_top`.** Cổng đầu ra được khóa về `8'h00` khi giải mã để chặn chuyển mạch thừa ra tải 20 fF (Hình 5.6). Trong (5.14), `{8{min_en}}` lặp bit `min_en` tám lần. Mặt nạ `8'h00` buộc cả tám bit đầu ra về 0, còn `8'hFF` cho phép dữ liệu đi qua.

```math
\text{min\_en} = \text{rstn} \land \overline{\text{en} \lor \text{init}} \qquad \text{(5.13)}
```

```math
\text{output\_data} = \text{raw\_output\_data} \land \{8\{\text{min\_en}\}\} \qquad \text{(5.14)}
```

![Kiến trúc khối min_selector 1 tầng và Output Gating bản Tối ưu](../diagrams/fig_5_5_opt_min_selector.png)

**Hình 5.6.** Kiến trúc min_selector 1 tầng và Output Gating bản Tối ưu

Trong Hình 5.6, `min_en = rstn & ~(en | init)` khóa `output_data` về `8'h00` ở `ST_LOAD` và `ST_DECODE`. Khi `rstn = 1`, cổng mở ở `ST_DONE` và `ST_IDLE`, nên kết quả `0x9A` vẫn được giữ sau C11 cho tới khi nạp khung mới hoặc reset.

Bảng 5.4 tóm tắt các thay đổi kết nối nội bộ giữa kiến trúc Baseline (Chương 3) và bản Tối ưu; 6 cổng tín hiệu ngoài của `viterbi_top` giữ nguyên.

**Bảng 5.4.** Đối chiếu kết nối nội bộ giữa Baseline và bản Tối ưu

| Tín hiệu nội bộ | Nguồn -> Đích | Baseline | Bản Tối ưu |
|---|---|---|---|
| `pm_s00..pm_s11` | `acsu` -> `min_selector` | 4 bus × 5 bit | 4 bus × 3 bit |
| `h00..h11` (nội bộ `smu_re`) | Thanh ghi trong `smu_re` | 4 × 8 bit (`hist_sXX`) | 4 × 6 bit + ghép 2 bit cố định |
| `raw_output_data[7:0]` | `min_selector` -> `viterbi_top` | Nối thẳng ra `output_data` | Qua cụm AND với `min_en` |
| `min_en` | `viterbi_top` (từ `rstn`, `en`, `init`) | Không có | 1 bit khóa `output_data` |
| Các tín hiệu còn lại | `fsm_controller`, `bmu`, `acsu`, `smu_re` | `rx_pair`, `bm_XX`, `surv_dec`, `hist_sXX` | Giữ nguyên độ rộng |

Bảng 5.5 phân biệt số bit lưu trữ khai báo trong RTL với số FF mà Genus giữ lại sau tổng hợp.

**Bảng 5.5.** So sánh tài nguyên thanh ghi và Flip-Flop

| Khối | Baseline (RTL / FF) | Bản Tối ưu (RTL / FF) | Thay đổi |
|---|---:|---:|---:|
| `fsm_controller` | 21 / 21 | 21 / 21 | 0 |
| `acsu` | 20 / 20 | 12 / 12 | -8 (-40,0%) |
| `smu_re` | 32 / 26 | 24 / 24 | -8 RTL / -2 FF |
| `bmu`, `min_selector` | 0 / 0 | 0 / 0 | 0 |
| **Tổng `viterbi_top`** | **73 / 67** | **57 / 57** | **-16 RTL / -10 FF** |

Trong `acsu`, độ rộng mỗi thanh ghi PM giảm từ 5 xuống 3 bit. Với bốn thanh ghi, số FF sau tổng hợp giảm từ 20 xuống 12. Độ rộng của tám bộ cộng và bốn bộ so sánh cũng giảm tương ứng.

Trong `smu_re`, hai bit đã biết từ trạng thái hiện tại giúp giảm dung lượng lưu trữ từ 32 xuống 24 bit. Ở kiến trúc Baseline, Genus đã rút gọn 32 bit này còn 26 FF. Vì vậy, thay đổi trong `smu_re` chỉ giúp giảm thêm 2 FF sau tổng hợp.

Tính chung hai khối, số bit thanh ghi khai báo ở RTL giảm 16 và số FF sau tổng hợp giảm 10.

Nhóm lần lượt thay đổi độ rộng PM, dung lượng lưu trữ của `smu_re`, cách so sánh trong `min_selector` và cách điều khiển đầu ra. Sau mỗi bước, nhóm kiểm chứng lại chức năng và tổng hợp với cùng thư viện, SDC, cấu hình phân cấp và mức tối ưu. Mục 5.4.1 so sánh kết quả của từng bước.

### 5.3.2. Re-Verification of Optimized RTL

Bảng 5.6 ghi tín hiệu ngay sau cạnh lên đầu mỗi chu kỳ của khung `16'hEF52`. PM và survivor history là kết quả đã chốt. Khi `en = 1`, các tín hiệu tổ hợp `rx_pair`, BM và `surv_dec` quyết định giá trị ở hàng kế tiếp. Chẳng hạn, cặp `11` ở C3 tạo ra PM `[2,5,0,5]` tại C4. Đến C11, `en = 0` nên mạch giữ kết quả bước thứ tám.

Trong ví dụ này, bốn thanh ghi `h00..h11` trùng nhau ở từng chu kỳ nên bảng chỉ ghi một giá trị 6 bit. Cột kế bên ghi bốn chuỗi 8 bit sau khi ghép hai bit thấp, theo thứ tự S00, S01, S10, S11.

**Bảng 5.6.** Diễn biến giải mã khung 16'hEF52 trên RTL bản Tối ưu

| Chu kỳ | Cặp thu | BM | PM | `surv_dec` | h (6 bit) | History (hex) | `output_data` |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| C3 ($t_0$) | `11` | `2,1,1,0` | `[0,4,4,4]` | `0000` | `000000` | `[00,02,01,03]` | `00` |
| C4 ($t_1$) | `10` | `1,2,0,1` | `[2,5,0,5]` | `0000` | `000000` | `[00,02,01,03]` | `00` |
| C5 ($t_2$) | `11` | `2,1,1,0` | `[3,0,3,2]` | `1111` | `000000` | `[00,02,01,03]` | `00` |
| C6 ($t_3$) | `11` | `2,1,1,0` | `[0,3,2,3]` | `0000` | `000001` | `[04,06,05,07]` | `00` |
| C7 ($t_4$) | `01` | `1,0,2,1` | `[2,3,0,3]` | `0000` | `000010` | `[08,0A,09,0B]` | `00` |
| C8 ($t_5$) | `01` | `1,0,2,1` | `[3,2,3,0]` | `1111` | `000100` | `[10,12,11,13]` | `00` |
| C9 ($t_6$) | `00` | `0,1,1,2` | `[3,0,3,2]` | `1111` | `001001` | `[24,26,25,27]` | `00` |
| C10 ($t_7$) | `10` | `1,2,0,1` | `[2,3,0,3]` | `0000` | `010011` | `[4C,4E,4D,4F]` | `00` |
| C11 ($t_8$) | `00` | `0,1,1,2` | `[3,0,3,2]` | `1111` | `100110` | `[98,9A,99,9B]` | **`9A`** |

Từ C5, bốn PM khớp với Baseline ở Chương 3. Hình 5.7 cho thấy diễn biến các tín hiệu trên QuestaSim 2021.2_1.

![Waveform khung 16'hEF52 của RTL bản Tối ưu trên QuestaSim](../diagrams/fig_5_opt_wave_ef52.png)

**Hình 5.7.** Waveform khung 16'hEF52 của RTL bản Tối ưu trên QuestaSim

Ở đầu C3 (25 ns), bốn PM trên Hình 5.7 có giá trị `[0, 4, 4, 4]`. Tại 60 ns, testbench đặt `viterbi_enable = 1` và `input_data = 0xAAAA`. FSM bỏ qua yêu cầu mới vì đang giải mã khung `0xEF52`. Trong C2–C10, `min_en = 0` nên `output_data` giữ giá trị `0x00`. Đến C11 (105 ns), `min_en` lên 1, mạch xuất `output_data = 0x9A` và báo `output_done = 1`.

Kết quả kiểm chứng vét cạn toàn bộ $2^{16} = 65536$ khung (`16'h0000..16'hFFFF`) đối chiếu RTL bản Tối ưu (`INIT = 4`) với hàm tham chiếu 5 bit (`INIT = 16`) trên Verilator 5.032 được trích nguyên bản như sau:

```text
=== EXHAUSTIVE 65536 RTL VERIFICATION (3-bit INIT=4 vs 5-bit INIT=16) ===
TOTAL_FRAMES=65536 PASS=65536 FAIL=0 OVERFLOW=0
MAX_PM_BY_STEP (t0..t8):   [4, 5, 4, 3, 3, 4, 4, 5, 5]
MAX_CAND_BY_STEP (t0..t8): [0, 6, 7, 6, 5, 5, 6, 6, 7]
EXHAUSTIVE ALL PASSED
```

Verilator không báo lỗi hay cảnh báo. Yosys không phát hiện latch và ghi nhận 434 cell, trong đó có 57 FF (21 + 12 + 24). Năm testbench đơn vị đạt 371/371 PASS và testbench hệ thống đạt 35091/35091 PASS.

Nhóm đo lại Code Coverage của bản Tối ưu bằng QuestaSim (Hình 5.8).

![Báo cáo Code Coverage 100% của bản Tối ưu trên QuestaSim](../diagrams/fig_5_6_opt_cov.png)

**Hình 5.8.** Báo cáo Code Coverage của bản Tối ưu trên QuestaSim

QuestaSim ghi nhận 138/138 bin đạt yêu cầu. Statements đạt 79/79 (`u_fsm` 24, `u_bmu` 5, `u_acsu` 29, `u_smu` 21). Khối `u_min_sel` chỉ dùng `assign` nên không phát sinh bin Statements. Branches đạt 39/39, Expressions đạt 10/10 và FSM đạt 4/4 trạng thái cùng 6/6 chuyển trạng thái. Conditions có 0 bin do chỉ dùng điều kiện đơn.

Cả bảy phiên bản V0–V6 ở mục 5.4.1 đều vượt qua kiểm tra lint và không phát sinh latch. Mỗi phiên bản đạt 65536/65536 khung khi đối chiếu với mô hình PM 5 bit, không có tổng ứng viên bị tràn và đạt 35091/35091 lượt kiểm tra hệ thống. Với netlist sau tổng hợp, Xcelium ghi nhận 35075/35075 lượt đạt trên từng phiên bản khi chưa nạp SDF. Nhóm so sánh dữ liệu giải mã tại chu kỳ hợp lệ vì Output Gating có thể làm thay đổi giá trị ngoài chu kỳ này.

## 5.4. Hierarchical Synthesis and PPA Analysis

### 5.4.1. PPA Comparison across Optimization Steps

Bảng 5.7 bắt đầu từ Baseline (V0). Mỗi dòng tiếp theo chỉ ghi thay đổi mới và giữ lại các thay đổi trước đó. V4 là bản Tối ưu dùng cho layout. Chênh lệch giữa hai dòng liên tiếp bao gồm cả thay đổi do Genus ánh xạ lại logic, nên kết quả phụ thuộc vào thứ tự tối ưu.

Genus tổng hợp ở SS, 200 MHz với thư viện SkyWater 130 nm 9T và mức `high` cho cả ba bước ở mục 5.2. Cột SS dùng công suất vectorless của Genus. Cột TT do Innovus ước lượng trước placement, chưa có ký sinh trích xuất từ layout. Với mỗi netlist, Xcelium tạo VCD từ cùng 256 khung không lỗi, không nạp SDF. Nhóm so sánh các phiên bản trong từng cột vì cả góc PVT và cách xác định hoạt động chuyển mạch đều khác nhau giữa hai cột.

**Bảng 5.7.** Kết quả sau từng bước tối ưu ở 200 MHz

| Phiên bản | FF | Cell | Diện tích<br>(µm²) | SS (mW)<br>Vectorless | TT (mW)<br>VCD | Setup<br>(ps) |
|---|---:|---:|---:|---:|---:|---:|
| V0 · Baseline | 67 | 459 | 6705,39 | 1,61332 | 1,07584 | +8,0 |
| V1 · PM 3 bit | 59 | 342 | 5282,81 | 1,22539 | 0,96377 | +234,9 |
| V2 · SMU 24 bit | 57 | 323 | 5134,26 | 1,24220 | 0,94089 | +55,9 |
| V3 · Parallel Comparator | 57 | 328 | 5181,87 | 1,20697 | 0,95314 | +387,1 |
| V4 · Output Gating | 57 | 340 | 5311,37 | 1,21797 | 0,95358 | +387,6 |
| **V4 so với V0** | −14,93% | −25,93% | −20,79% | −24,51% | −11,36% | +379,6 |

**Độ rộng PM.** Từ V0 sang V1, diện tích giảm 1422,59 µm² và công suất SS giảm 0,38793 mW. Đây là bước giảm nhiều nhất ở cả hai chỉ tiêu. Ngoài tám FF được loại bỏ, các bộ cộng và bộ so sánh cũng xử lý ít bit hơn. Riêng `acsu` giảm từ 20 xuống 12 FF.

**Dung lượng của `smu_re`.** Từ V1 sang V2, diện tích toàn mạch giảm 148,54 µm². Genus đã rút gọn sáu bit ở bản dùng 32 bit lưu trữ nên việc bỏ tám bit ở RTL chỉ giảm thêm hai FF. Công suất TT theo VCD giảm 0,02288 mW, trong khi ước lượng SS vectorless tăng 0,01681 mW. Diện tích nhỏ hơn chưa đủ để kết luận công suất giảm ở mọi điều kiện.

**Parallel Comparator.** Từ V2 sang V3, sáu bộ so sánh song song làm diện tích tăng 47,61 µm². Setup Slack nhỏ nhất tăng từ 55,9 lên 387,1 ps. Để xác định đường nào được cải thiện, nhóm so sánh riêng hai nhóm đường trong Bảng 5.8. Các giá trị slack ở đây được làm tròn đến ps theo báo cáo timing, còn Bảng 5.7 dùng số liệu QoR.

**Bảng 5.8.** Đối chứng cách chọn PM, điều khiển đầu ra và đọc dữ liệu vào

| Phương án | Diện tích<br>(µm²) | Reg-to-Reg<br>(ps) | Reg-to-Output<br>(ps) | TT VCD<br>(mW) |
|---|---:|---:|---:|---:|
| V3 · So sánh song song, chưa khóa đầu ra | 5181,87 | +387 | +1513 | 0,95314 |
| V4 · So sánh song song và Output Gating | 5311,37 | +388 | +1455 | 0,95358 |
| V5 · Comparator Tree và Output Gating | 5279,00 | +388 | +18 | 0,94400 |
| V6 · V4 dùng Input Register và MUX | 5526,57 | +3 | +1467 | 0,95014 |

V5 và V6 là hai phương án độc lập, mỗi phương án thay đổi một phần của V4. V5 giữ Output Gating nhưng dùng lại cây so sánh hai tầng. Khi chuyển từ V5 sang V4, slack từ thanh ghi PM đến đầu ra tăng từ 18 lên 1455 ps. Slack giữa các thanh ghi vẫn là 388 ps. Do đó, dù đường ra dư thêm 1437 ps, đường giữa các thanh ghi mới là đường giới hạn tần số của V4.

**Output Gating.** Từ V3 sang V4, số lần đổi bit trên `output_data` giảm từ 7352 xuống 2840, tương ứng 61,37%. Phép đếm trên VCD bao gồm cả các lần đổi bit tại cùng một thời điểm. Sau khi thêm mạch điều khiển đầu ra, diện tích tăng 129,50 µm². Công suất TT toàn mạch gần như không đổi, từ 0,95314 lên 0,95358 mW. Nhóm giữ Output Gating để đầu ra ổn định trong lúc giải mã. Số liệu này chưa cho thấy lợi ích về công suất toàn mạch.

**Thanh ghi đầu vào.** V6 giữ nguyên 16 bit của khung và dùng `step_cnt` để chọn một trong tám cặp bit qua MUX. So với thanh ghi dịch ở V4, diện tích tăng 215,20 µm². Đường từ `step_cnt_reg[0]` tới `h01_reg[3]` trong `smu_re` chỉ còn dư 2,9 ps. Nhóm giữ thanh ghi dịch để tránh đưa logic chọn cặp bit vào đường này.

Ranpara [16] cũng giữ thanh ghi dịch sau khi thử thay bằng MUX. Diện tích khối tăng trong khi công suất của bộ giải mã thay đổi rất ít. Nghiên cứu đó xét đầu ra nối tiếp 20 bit, còn V6 chọn cặp bit đầu vào. Hai thiết kế khác nhau nên nhóm chỉ đối chiếu cách lựa chọn phương án.

### 5.4.2. Top-Level and Module-Level Synthesis Results

Nhóm dùng lệnh `set_db auto_ungroup none` trong Cadence Genus 21.19 để giữ phân cấp của năm khối RTL (`u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`). Nhờ đó, mỗi khối có thể triển khai thành một macro ở Chương 6. Genus xuất netlist `viterbi_top_syn_hier.v` và tệp ràng buộc `viterbi_top_syn_hier.sdc`. Hình 5.9 và Bảng 5.9 trình bày kết quả tổng hợp của bản Tối ưu.

![Kết quả tổng hợp logic giữ phân cấp bản Tối ưu trên Cadence Genus 21.19](../diagrams/fig_5_7_genus_term.png)

**Hình 5.9.** Kết quả tổng hợp logic bản Tối ưu trên Cadence Genus

Terminal Genus trong Hình 5.9 xác nhận 340 cell, diện tích 5311,37 µm², Setup Slack +387,6 ps và công suất SS Vectorless 1,2180 mW. Leakage là công suất do dòng rò, Internal là công suất tiêu thụ bên trong cell khi chuyển mức, còn Switching ứng với quá trình nạp và xả điện dung tải trên các net.

**Bảng 5.9.** Thống kê PPA tổng hợp của viterbi_top bản Tối ưu

| Nhóm mạch / Chỉ số | Số lượng / Diện tích | Leakage (mW) | Internal (mW) | Switching (mW) | Total Power (mW) | Tỷ trọng |
|---|---:|---:|---:|---:|---:|---:|
| Register (57 × DFFRX1) | 2171,02 µm² | 0,00042 | 0,4826 | 0,0943 | 0,5773 | 47,40% |
| Logic (283 cell tổ hợp) | 3140,36 µm² | 0,00022 | 0,2336 | 0,3530 | 0,5868 | 48,18% |
| Clock (Clock Tree ước lượng) | - | 0,00000 | 0,0000 | 0,0539 | 0,0539 | 4,42% |
| **Tổng `viterbi_top`** | **340 cell / 5311,37 µm²** | **0,00064** | **0,7162** | **0,5011** | **1,2180** | **100,00%** |

So với V0, V4 giảm 119 cell, trong đó có 10 FF. Cả hai bản đều giữ ranh giới năm khối khi tổng hợp. Chênh lệch về diện tích và công suất ở Bảng 5.7 vì thế được tính trên cùng cấu hình Genus.

Với mỗi đại lượng $X$, nhóm tính tỷ lệ thay đổi bằng $(X_{\mathrm{opt}}-X_{\mathrm{base}})/X_{\mathrm{base}}$ × 100%. Chẳng hạn, diện tích cell thay đổi (5311,37 − 6705,39)/6705,39 × 100% ≈ −20,79%. Dấu âm biểu thị mức giảm. Bảng 5.10 so sánh các thành phần công suất ở góc SS theo phương pháp vectorless.

**Bảng 5.10.** So sánh công suất tổng hợp Baseline và bản Tối ưu

| Thành phần công suất (Genus, SS) | Baseline (mW) | Bản Tối ưu (mW) | Thay đổi |
|---|---:|---:|---:|
| **Theo nhóm mạch** | | | |
| Register (Internal + Switching + Leakage) | 0,67470 | 0,57730 | −14,44% |
| Logic Switching | 0,55608 | 0,35298 | −36,52% |
| Logic Internal | 0,31897 | 0,23362 | −26,76% |
| Clock (ước lượng) | 0,06330 | 0,05385 | −14,93% |
| **Theo cơ chế tiêu thụ** | | | |
| Tổng Internal | 0,88085 | 0,71621 | −18,69% |
| Tổng Switching | 0,73171 | 0,50112 | −31,51% |
| Tổng Leakage | 0,0007667 | 0,0006403 | −16,49% |
| **Tổng công suất (`viterbi_top`)** | **1,61332** | **1,21797** | **−24,51%** |

Hai phần của Bảng 5.10 phân loại cùng một tổng công suất nên không cộng hai phần với nhau. Logic Switching và Register đóng góp nhiều nhất vào mức giảm, lần lượt khoảng 0,203 mW và 0,097 mW. Các tỷ lệ tính từ số liệu gốc trước khi làm tròn.

Bảng 5.11 so sánh critical path của hai phiên bản tại góc SS. Hai đoạn dưới bảng tóm tắt kết quả timing từ Genus.

**Bảng 5.11.** So sánh critical path tổng hợp giữa Baseline và bản Tối ưu

| Thông số critical path (Genus, SS) | Kiến trúc Baseline | Bản Tối ưu (giữ phân cấp) |
|---|---:|---:|
| Startpoint | `u_acsu/pm_s10_reg[1]/CK` | `u_fsm/`<br>`in_shift_reg_reg[15]/CK` |
| Endpoint | `output_data[5]` | `u_smu/h00_reg[7]/D` |
| Số tầng logic tổ hợp | 25 | 15 |
| Số cell trên đường dữ liệu, kể cả launch FF | 26 | 16 |
| Data Path Delay (ps) | 4342 | 4307 |
| Required Time (ps) | 4350 | 4694 |
| Setup Slack theo QoR (ps) | +8,0 | +387,6 |

```text
# Baseline critical path (Genus SS, output_delay = 500 ps)
Path 1: MET (8 ps) Late External Delay Assertion at pin output_data[5]
Startpoint: (R) u_acsu/pm_s10_reg[1]/CK  ->  Endpoint: (F) output_data[5]
Clock Edge: 5000 | Output Delay: -500 | Uncertainty: -150 | Required: 4350
Data Path: -4342 | Slack: +8 ps (QoR: +8.0 ps)
```

```text
# Optimized hierarchical critical path (Genus SS, internal reg-to-reg)
Path 1: MET (388 ps) Setup Check with Pin u_smu/h00_reg[7]/CK->D
Startpoint: (R) u_fsm/in_shift_reg_reg[15]/CK -> Endpoint: (R) u_smu/h00_reg[7]/D
Clock Edge: 5000 | Setup: -156 | Uncertainty: -150 | Required: 4694
Data Path: -4307 | Slack: +388 ps (QoR: +387.6 ps)
```

Theo Bảng 5.11, Setup Slack tăng từ +8,0 ps lên +387,6 ps. Độ trễ đường dữ liệu chỉ giảm 35 ps.

Ở kiến trúc Baseline, critical path kết thúc tại `output_data[5]`. Với `output_delay` bằng 500 ps, Required Time của đường này là 4350 ps.

Ở bản Tối ưu, critical path đi từ thanh ghi trong `fsm_controller` đến thanh ghi trong `smu_re`. Với setup time bằng 156 ps, Required Time tăng lên 4694 ps. Thay đổi này giải thích phần lớn mức tăng 379,6 ps của Setup Slack.

Hình 5.10 và Bảng 5.12 cho biết diện tích cell và công suất của từng khối sau tổng hợp phân cấp.

![Phân bổ diện tích và công suất theo 5 khối ở bước tổng hợp logic](../diagrams/fig_5_8_genus_submodules.png)

**Hình 5.10.** Phân bổ diện tích và công suất theo khối trên Genus

**Bảng 5.12.** Thống kê PPA tổng hợp theo từng khối của bản Tối ưu

| Module | Số cell | Area<br>($\text{µm}^{2}$) | Leakage (mW) | Internal (mW) | Switching (mW) | Total Power (mW) |
|---|---:|---:|---:|---:|---:|---:|
| `acsu` | 103 | 1601,60 | 0,00018 | 0,2086 | 0,1797 | **0,3885** |
| `smu_re` | 85 | 1573,03 | 0,00021 | 0,2569 | 0,0971 | **0,3542** |
| `fsm_controller` | 71 | 1352,12 | 0,00019 | 0,1877 | 0,0600 | **0,2479** |
| `min_selector` | 64 | 618,93 | 0,00003 | 0,0479 | 0,0755 | **0,1234** |
| `bmu` | 7 | 57,13 | 0,00001 | 0,0043 | 0,0088 | **0,0131** |

Hình 5.10 cho thấy `u_acsu` và `u_smu` đứng đầu cả về diện tích và công suất trong 5 khối, còn `u_bmu` nhỏ nhất.

Tổng 5 khối ở Bảng 5.12 là 330 cell, 5202,81 µm² và 1,1271 mW. Công suất của `viterbi_top` trong Bảng 5.9 cao hơn 0,0909 mW, gồm phần công suất của cụm Output Gating (10 cell, 108,56 µm²) và Clock Tree ước lượng (0,0539 mW).

### 5.4.3. Cell Delays along the Critical Paths

Bảng 5.13 và Bảng 5.14 liệt kê các cell theo thứ tự tín hiệu đi qua trên hai đường ở Bảng 5.11. Tầng 0 là Flip-Flop phát dữ liệu. Cột Arc chỉ cặp chân mà công cụ dùng để tính trễ. Delay là độ trễ tăng thêm tại từng tầng, còn Arrival là thời điểm tín hiệu tới đầu ra của tầng đó. Genus làm tròn từng giá trị tới ps nên cộng các số trong cột Delay có thể lệch vài ps so với Arrival cuối.

**Bảng 5.13.** Critical path của Baseline đến output_data[5] tại SS

| Tầng | Cell | Arc | Fanout | Delay (ps) | Arrival (ps) |
|---:|---|---|---:|---:|---:|
| 0 | DFFRX1 | CK->Q | 6 | 783 | 783 |
| 1 | INVX2 | A->Y | 1 | 118 | 901 |
| 2 | NAND2X1 | B->Y | 1 | 93 | 994 |
| 3 | NAND3X1 | A->Y | 1 | 162 | 1156 |
| 4 | NAND3X1 | C->Y | 1 | 144 | 1300 |
| 5 | NAND2X2 | B->Y | 1 | 112 | 1411 |
| 6 | NAND2X2 | B->Y | 1 | 107 | 1518 |
| 7 | NAND2X4 | B->Y | 7 | 148 | 1667 |
| 8 | NOR2X1 | B->Y | 1 | 160 | 1826 |
| 9 | AOI21X1 | B0->Y | 1 | 106 | 1932 |
| 10 | NAND2X1 | B->Y | 2 | 159 | 2091 |
| 11 | NOR2X2 | B->Y | 1 | 82 | 2174 |
| 12 | OAI21X1 | A1->Y | 1 | 176 | 2350 |
| 13 | NAND2X1 | B->Y | 2 | 198 | 2548 |
| 14 | AOI21X2 | A1->Y | 1 | 162 | 2710 |
| 15 | CLKINVX1 | A->Y | 2 | 126 | 2836 |
| 16 | NAND3X1 | B->Y | 1 | 131 | 2966 |
| 17 | NAND2X2 | B->Y | 1 | 134 | 3100 |
| 18 | NAND2X4 | B->Y | 4 | 117 | 3217 |
| 19 | CLKINVX2 | A->Y | 2 | 84 | 3301 |
| 20 | NAND2X2 | B->Y | 2 | 86 | 3387 |
| 21 | CLKINVX2 | A->Y | 7 | 125 | 3512 |
| 22 | AOI22X1 | A1->Y | 1 | 262 | 3774 |
| 23 | CLKINVX2 | A->Y | 1 | 115 | 3889 |
| 24 | AOI221X2 | C0->Y | 1 | 224 | 4112 |
| 25 | CLKINVX1 | A->Y | 1 | 230 | 4342 |

Ở Baseline, đầu ra Q của FF phát dữ liệu sau 783 ps và phải lái sáu tải. Tầng 22 dùng AOI22X1, có fanout bằng 1 nhưng trễ 262 ps, lớn nhất trong các tầng tổ hợp. Tầng cuối dùng CLKINVX1 để lái tải 21,8 fF, đưa thời gian tích lũy lên 4342 ps. Chỉ đếm fanout sẽ bỏ sót tầng tổ hợp chậm nhất.

**Bảng 5.14.** Critical path từ fsm_controller đến smu_re tại SS

| Tầng | Cell | Arc | Fanout | Delay (ps) | Arrival (ps) |
|---:|---|---|---:|---:|---:|
| 0 | DFFRX1 | CK->Q | 4 | 671 | 671 |
| 1 | INVX2 | A->Y | 2 | 110 | 781 |
| 2 | CLKAND2X2 | A->Y | 3 | 273 | 1054 |
| 3 | NOR2X1 | B->Y | 3 | 356 | 1411 |
| 4 | ADDHX1 | B->CO | 2 | 420 | 1830 |
| 5 | ADDFX1 | CI->S | 3 | 688 | 2518 |
| 6 | NOR2X1 | A->Y | 1 | 124 | 2642 |
| 7 | NOR2X1 | B->Y | 1 | 142 | 2783 |
| 8 | AOI21X1 | B0->Y | 2 | 129 | 2912 |
| 9 | NAND2X1 | B->Y | 1 | 121 | 3034 |
| 10 | NAND2X1 | B->Y | 1 | 108 | 3142 |
| 11 | OAI21X1 | B0->Y | 3 | 163 | 3305 |
| 12 | CLKINVX2 | A->Y | 3 | 151 | 3456 |
| 13 | NOR2X1 | B->Y | 5 | 388 | 3844 |
| 14 | AOI222X1 | A1->Y | 1 | 341 | 4185 |
| 15 | CLKINVX1 | A->Y | 1 | 121 | 4307 |

Ở bản Tối ưu, thời điểm tín hiệu đến đầu ra thanh ghi dịch trong `fsm_controller` là 671 ps và đến đầu ra `bmu` là 1411 ps. Như vậy, độ trễ qua ba tầng logic của `bmu` là khoảng 740 ps. Tín hiệu đi qua `acsu` từ tầng 4 đến tầng 12 và tới đầu ra ở 3456 ps. Ba tầng cuối trong `smu_re` đưa thời gian tích lũy lên 4307 ps.

Đoạn qua `acsu` có độ trễ 2045 ps. Hai tầng cộng liên tiếp ADDHX1 và ADDFX1 chiếm khoảng 1108 ps nên nhóm sẽ ưu tiên khảo sát hai tầng này nếu cần tối ưu thêm. Bảng 5.14 không tách riêng độ trễ dây nối giữa hai cell. Sau layout, tải dây và Clock Tree thay đổi nên cần xác định lại critical path.

### 5.4.4. Cell Distribution by Module

Nhóm đếm từng instance trong netlist phân cấp và đối chiếu tổng theo tên cell với thống kê của Genus. Bảng 5.15 gộp các biến thể có cùng chức năng nhưng khác khả năng lái. Cột ADD gồm ADDHX1 và ADDFX1, cột MUX đếm MX2X1, cột XOR đếm CLKXOR2X1. Cột khác gồm các cổng còn lại, trong đó có inverter, NAND và NOR.

**Bảng 5.15.** Số standard cell theo chức năng trong netlist giữ phân cấp

| Khối RTL | DFF | ADD | MUX | XOR | AOI và OAI | Khác | Tổng |
|---|---:|---:|---:|---:|---:|---:|---:|
| fsm_controller | 21 | 2 | 2 | 1 | 17 | 28 | 71 |
| bmu | 0 | 0 | 0 | 0 | 0 | 7 | 7 |
| acsu | 12 | 15 | 0 | 8 | 20 | 48 | 103 |
| smu_re | 24 | 0 | 4 | 0 | 20 | 37 | 85 |
| min_selector | 0 | 0 | 0 | 0 | 27 | 37 | 64 |
| Logic tầng top | 0 | 0 | 0 | 0 | 0 | 10 | 10 |
| Tổng | 57 | 17 | 6 | 9 | 84 | 167 | 340 |

Số cell mang tên một phép toán có thể khác số phép toán trong RTL. Chẳng hạn, `bmu` dùng XOR trong (3.1) nhưng Genus thực hiện hàm này bằng tổ hợp các cổng khác. Tương tự, `min_selector` chọn một trong bốn history mà không dùng cell MX2X1. Các biểu thức chọn được ánh xạ sang những cổng logic trong thư viện. Bảng 5.12 cho biết diện tích thực tế của từng khối sau ánh xạ.

### 5.4.5. Post-Synthesis Gate-Level Schematics

Hình 5.11 cho thấy cách kết nối năm khối trong `viterbi_top` sau `syn_opt`. Netlist gồm 340 cell (Bảng 5.9).

![viterbi_top sau tổng hợp trên Cadence Genus 21.19](../diagrams/fig_5_9_genus_sch_top.png)

**Hình 5.11.** viterbi_top sau tổng hợp trên Genus

Năm khối giữ nguyên phân cấp. Cụm Output Gating trước `output_data` gồm một `INVX2`, một `NOR3X1` và 8 cổng `CLKAND2X2`.

Các khối trong Bảng 5.12 sau ánh xạ sang thư viện `sky130_scl_9T` lần lượt xuất hiện ở Hình 5.12, Hình 5.13, Hình 5.14, Hình 5.15 và Hình 5.16.

![Sơ đồ khối fsm_controller sau tổng hợp trên Genus](../diagrams/fig_5_10_genus_sch_fsm.png)

**Hình 5.12.** Sơ đồ khối fsm_controller sau tổng hợp trên Genus

Trong 71 cell của `fsm_controller`, 21 FF lưu trạng thái 2 bit, `step_cnt` 3 bit và thanh ghi dịch 16 bit. Logic chuyển trạng thái nhận phản hồi từ thanh ghi trạng thái và bộ đếm.

![Sơ đồ khối bmu sau tổng hợp trên Genus](../diagrams/fig_5_11_genus_sch_bmu.png)

**Hình 5.13.** Sơ đồ khối bmu sau tổng hợp trên Genus

Khối `bmu` dùng 7 cell tổ hợp thuộc các loại `INVX2`, `CLKAND2X2` và `NOR2X1` để tính khoảng cách Hamming, không dùng FF.

![Sơ đồ khối acsu sau tổng hợp trên Genus](../diagrams/fig_5_12_genus_sch_acsu.png)

**Hình 5.14.** Sơ đồ khối acsu sau tổng hợp trên Genus

Bốn nhánh Add-Compare-Select song song trong `acsu` cập nhật 4 PM rộng 3 bit. Khối gồm 103 cell, trong đó có 12 FF.

![Sơ đồ khối smu_re sau tổng hợp trên Genus](../diagrams/fig_5_13_genus_sch_smu.png)

**Hình 5.15.** Sơ đồ khối smu_re sau tổng hợp trên Genus

Trong 85 cell của `smu_re`, 24 FF xếp thành 4 hàng, mỗi hàng 6 FF. Các MUX 2:1 chọn survivor path để cập nhật từng hàng.

![Sơ đồ khối min_selector sau tổng hợp trên Genus](../diagrams/fig_5_14_genus_sch_min_sel.png)

**Hình 5.16.** Sơ đồ khối min_selector sau tổng hợp trên Genus

Khối `min_selector` gồm 64 cell tổ hợp, không có FF. Một tầng so sánh song song tạo tín hiệu chọn chuỗi đầu ra.
