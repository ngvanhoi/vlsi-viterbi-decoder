# 5. LOGIC SYNTHESIS AND PPA OPTIMIZATION

Nhóm thiết lập các ràng buộc SDC/MMMC và tổng hợp bản Baseline (V1) bằng Cadence Genus 21.19. Từ các nút thắt PPA của từng phiên bản, nhóm lần lượt triển khai và đánh giá bốn bước tối ưu tuần tự từ V2 đến V5, kiểm chứng lại RTL của bản chốt V5 và phân tích chi tiết netlist giữ phân cấp cho bước thiết kế vật lý ở Chương 6.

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
* `set_false_path -from [get_ports rstn]`: bỏ qua đường truyền từ chân reset bất đồng bộ `rstn` trong phân tích đồng bộ Setup/Hold. (Lưu ý: mô phỏng xác nhận mạch hủy khung khi reset, còn kết quả STA trình bày ở đây chưa xác nhận kiểm tra recovery/removal lúc nhả reset.)
* `set_input_delay` và `set_output_delay` dành 0,50 ns cho mạch ngoài ở mỗi đường vào hoặc ra. Quỹ thời gian giữa hai thanh ghi $T_{\text{reg-reg}} = 5{,}0 - 0{,}15 = 4{,}85\text{ ns}$ chưa trừ $T_{\text{setup}}$ của FF đích. Với đường qua một cổng I/O, $T_{\text{io}} = 4{,}85 - 0{,}50 = 4{,}35\text{ ns}$.
* `set_driving_cell -lib_cell BUFX2`: mô hình hóa driving cell đầu vào (trừ `clk`) bằng `BUFX2`.
* `set_load 0.02 [all_outputs]`: tải điện dung ngoại vi $C_L = 0{,}02\text{ pF}$ ($20\text{ fF}$) trên 9 chân ra (`output_data[7:0]`, `output_done`). Mức tải này mô phỏng điện dung dây và đầu vào mạch nhận.
* `set_max_transition 0.50 [current_design]`: giới hạn thời gian chuyển mức tối đa toàn mạch $t_{\text{slew,max}} = 0{,}50\text{ ns}$. Giới hạn bằng 10% chu kỳ giúp kiểm soát các cạnh tín hiệu quá chậm.

Bảng 5.1 liệt kê các góc PVT trong cấu hình MMMC của thư viện `sky130_scl_9T`.

**Bảng 5.1.** Cấu hình các góc phân tích MMMC trên SkyWater 130 nm

| Thành phần cấu hình | Tham số / Thư viện áp dụng | Điều kiện PVT và vai trò phân tích |
|---|---|---|
| `view_ss` (Slow-Slow) | `sky130_ss_1.62_125_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}62\text{ V}$, $T = 125\text{ °C}$; kiểm tra Setup ở điều kiện xấu nhất (góc chậm nhất) |
| `view_tt` (Typical) | `sky130_tt_1.8_25_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}80\text{ V}$, $T = 25\text{ °C}$; đánh giá công suất danh định |
| `view_ff` (Fast-Fast) | `sky130_ff_1.98_0_nldm.lib` + `rc_typ` | $V_{\text{DD}} = 1{,}98\text{ V}$, $T = 0\text{ °C}$; kiểm tra Hold ở góc nhanh nhất và công suất góc nhanh |
| `rc_typ` (RC Extraction) | `qrcTechFile_RCgen` | Trích xuất $R, C$ ký sinh cho các lớp kim loại `met1..met5` |

## 5.2. Baseline Synthesis and PPA Analysis (V1)

Quy trình tổng hợp logic từ code RTL Verilog-2001 sang netlist mức cổng cùng vòng lặp tối ưu khi chưa đạt chỉ tiêu PPA trước layout được thể hiện trong Hình 5.1.

![Quy trình tổng hợp logic từ RTL sang netlist cổng](../diagrams/fig_5_1_syn_flow.png)

**Hình 5.1.** Quy trình tổng hợp logic

Trên Hình 5.1, Cadence Genus 21.19 nạp thư viện góc chậm nhất SS (`sky130_ss_1.62_125_nldm.lib`), các tệp vật lý `.tlef`/`.lef`, 6 tệp RTL Verilog-2001 và `constraints.sdc`, giữ ranh giới năm khối bằng `auto_ungroup none` cho toàn bộ các phiên bản V1 đến V5. Công cụ lần lượt chạy `syn_generic` (tối ưu logic độc lập thư viện), `syn_map` (ánh xạ sang standard cell) và `syn_opt` (tối ưu sau ánh xạ) ở mức `high`, rồi xuất báo cáo QoR, timing, diện tích, công suất cùng `viterbi_top_syn_hier.v` và `viterbi_top_syn_hier.sdc` chuyển sang Innovus kiểm tra cả ba góc SS, TT và FF.

Bảng 5.2 trình bày kết quả tổng hợp Baseline (V1) ở 200 MHz.

**Bảng 5.2.** Kết quả tổng hợp logic của kiến trúc Baseline (V1)

| Chỉ số đánh giá (Genus Synthesis) | Kết quả Baseline | Giới hạn mục tiêu | Nhận định |
|---|---:|---:|---|
| Tổng số cell | 472 | - | 67 FF và 405 cell tổ hợp |
| Diện tích cell | 6711,11 µm² | Die $\le 7000\text{ µm}^{2}$ | 95,87% giới hạn die |
| Setup Slack (SS) | +9,7 ps | $\ge 0\text{ ns}$ | Đạt ở 200 MHz |
| Công suất (SS vectorless) | 1,64703 mW | $\le 1{,}50\text{ mW}$ | Vượt 0,14703 mW |

Diện tích cell của V1 sau tổng hợp là 6711,11 µm², bằng 95,87% giới hạn diện tích die. Phần chênh lệch 288,89 µm² chưa tính khoảng trống giữa các cell và các cell bổ sung khi layout. Vì vậy, chưa thể kết luận V1 đáp ứng yêu cầu diện tích sau layout. Đường chậm nhất đi từ `u_acsu/pm_s11_reg[1]/CK` qua `min_selector` đến `output_data[2]` (4340 ps), chỉ còn dư 9,7 ps trước khi đi dây. Công suất ước lượng vectorless tại SS đạt 1,64703 mW, vượt ngưỡng mục tiêu 1,50 mW.

Từ ba nút thắt trên, nhóm ưu tiên tối ưu theo thứ tự tác động lớn nhất: đầu tiên thu gọn độ rộng Path Metric trong `acsu` (nơi chi phối cả 20 FF, 8 bộ cộng và 4 bộ so sánh), tiếp theo loại bỏ bit dư trong `smu_re`, sau đó đánh giá lại timing trên `min_selector` và chuyển mạch ở đầu ra `output_data[7:0]`. Cả năm phiên bản V1 đến V5 đều được tổng hợp bằng cùng thư viện, `constraints.sdc`, `auto_ungroup none` và mức `high`; công suất Pre-Place VCD do Innovus đo trên cùng cửa sổ 256 khung không lỗi (`14,08 µs`, 100% annotation).

## 5.3. Architecture Optimization

### 5.3.1. Path Metric Width Reduction (V2)

Trong Baseline (V1), `acsu` dùng 20 FF để lưu bốn Path Metric 5 bit kèm `INIT = 16`, kéo theo toàn bộ tám bộ cộng và bốn bộ so sánh đều phải xử lý 5 bit. Điều này làm tăng đồng thời diện tích, độ trễ tổ hợp và công suất chuyển mạch ở `acsu`.

Nhóm giảm độ rộng PM từ 5 xuống 3 bit (chỉ còn 12 FF), khởi tạo `pm_s00 = 3'd0`, ba PM còn lại bằng `3'd4` và dùng phép cộng, so sánh không dấu theo (5.1)–(5.3). Trong (5.1) và (5.2), mỗi BM có 2 bit nên việc ghép `1'b0` vào bên trái giữ nguyên giá trị và đưa hai toán hạng về cùng độ rộng 3 bit. Theo quy tắc phá hòa ở Chương 3, nhánh B chỉ thắng khi tổng của nó nhỏ hơn tổng của nhánh A, nên (5.3) dùng dấu `>` để `surv_dec` bằng 0 khi hai tổng bằng nhau (chọn nhánh A).

```math
\mathrm{sum}_a = \mathrm{pm}_a + \{\text{1'b0}, \mathrm{bm}_a\} \qquad \text{(5.1)}
```

```math
\mathrm{sum}_b = \mathrm{pm}_b + \{\text{1'b0}, \mathrm{bm}_b\} \qquad \text{(5.2)}
```

```math
\text{surv\_dec} = (\mathrm{sum}_a > \mathrm{sum}_b) \qquad \text{(5.3)}
```

Mức phạt ban đầu phải đủ lớn để loại các đường xuất phát ngoài $S_{00}$. Theo Bảng 2.1, tại $t_1$ chỉ $S_{00}$ và $S_{10}$ có đường đi từ $S_{00}$. Hai trạng thái còn lại nhận các nhánh mang nhãn `01` hoặc `10` với PM ban đầu bằng 4. Tại $t_2$, mỗi đích có một ứng viên từ mỗi nhóm trạng thái. Vì BM nằm trong khoảng từ 0 đến 2, có thể xét hai trường hợp sau:

* Nếu cặp đầu là `00` hoặc `11`, hai PM hợp lệ tại $t_1$ là 0 và 2. Cả hai PM còn lại đều bằng 5. Ở $t_2$, ứng viên hợp lệ có tổng tối đa 4, còn ứng viên xuất phát sai có tổng ít nhất 5.
* Nếu cặp đầu là `01` hoặc `10`, hai PM hợp lệ tại $t_1$ đều bằng 1, hai PM còn lại đều bằng 4. Ở $t_2$, hai cận tương ứng là 3 và 4.

Hình 5.2 minh họa hai bước đầu của khung `16'hEF52`. Mỗi nút tròn ghi PM của một trạng thái. Nét liền chỉ đường xuất phát từ $S_{00}$, nét đứt chỉ đường xuất phát từ trạng thái khác. Sau cặp `11`, PM tại $S_{01}$ và $S_{11}$ đều bằng 5. Khi nhận tiếp `10`, cả bốn nút ACS đều chọn nhánh nét liền. Với `INIT = 4`, kết quả PM `[3, 0, 3, 2]` trùng với Baseline tại C5 ở mục 3.4.4.

![Trellis với INIT = 4](../diagrams/fig_5_3_init_trellis.png)

**Hình 5.2.** Hai bước đầu của trellis với INIT = 4 cho khung 16'hEF52

Để đảm bảo bộ cộng 3 bit không bao giờ bị tràn số, trước mỗi cạnh cập nhật PM testbench mở rộng toán hạng lên 4 bit và tính lại cả tám tổng ứng viên. Nếu tổng vượt 7, bit thứ tư sẽ báo tràn dù bộ cộng 3 bit trong DUT đã bỏ bit này. Trên toàn bộ 65536 đầu vào, không có tổng nào vượt 7 và mọi kết quả giải mã tại C11 đều khớp mô hình 5 bit dùng `INIT = 16`. Bảng 5.3 ghi giá trị lớn nhất ở từng bước của nút ACS trong Hình 5.3.

**Bảng 5.3.** PM và tổng ứng viên lớn nhất mỗi bước trên 65536 khung

| Chỉ số (3 bit, `INIT = 4`) | `t0` | `t1` | `t2` | `t3` | `t4` | `t5` | `t6` | `t7` | `t8` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `max(PM)` | 4 | 5 | 4 | 3 | 3 | 4 | 4 | 5 | 5 |
| `max(PM + BM)` | - | 6 | 7 | 6 | 5 | 5 | 6 | 6 | 7 |

Để đối chiếu hai cách khởi tạo, nhóm tính thêm hai dãy cực đại cho Baseline theo (2.6). Từ mỗi bộ bốn PM ở bước trước, nhóm lần lượt xét bốn cặp nhận `00`, `01`, `10` và `11`. Với `INIT = 16`, các cực đại PM từ `t0` tới `t8` lần lượt là `16, 17, 4, 3, 3, 4, 4, 5, 5`; cực đại tổng ứng viên từ `t1` tới `t8` là `18, 19, 6, 5, 5, 6, 6, 7`. Khi giảm `INIT` từ 16 xuống 4, giá trị lớn nhất của PM + BM giảm từ 18 xuống 6 ở `t1` và từ 19 xuống 7 ở `t2`. Từ `t2`, cả hai cách khởi tạo đều đã loại những đường xuất phát sai, nên bốn PM trùng nhau từ `t2` và tám tổng ứng viên trùng nhau từ `t3`.

Có thể giới hạn độ chênh giữa các PM mà không cần liệt kê mọi chuỗi nhận. Gọi $m_k$ là PM nhỏ nhất ở bước $k$. Từ trạng thái đạt $m_k$, hai bit vào tiếp theo đủ để đi tới bất kỳ đích nào vì chúng thay thế cả hai bit nhớ. Mỗi nhánh có BM tối đa bằng 2, nên tại bước $k+2$, mỗi đích có ít nhất một đường với tổng không quá $m_k+4$. Mặt khác, mọi BM đều không âm nên không đường nào có tổng nhỏ hơn $m_k$. Do đó, từ bước thứ hai, chênh lệch giữa PM lớn nhất và nhỏ nhất tại cùng một bước không vượt quá 4. Cận này giới hạn độ chênh, trong khi bộ cộng phải biểu diễn giá trị tuyệt đối của cả hai ứng viên, nên nhóm vẫn kiểm tra tổng trước phép chọn ở Bảng 5.3. Tại `t2` và `t8`, tổng ứng viên đạt đúng 7 (giá trị lớn nhất của 3 bit không dấu); cận này chỉ được kiểm chứng cho cấu hình khung 16 bit đang xét.

![Kiến trúc nút ACS 3 bit bản Tối ưu](../diagrams/fig_5_3_opt_acsu_node.png)

**Hình 5.3.** Kiến trúc nút ACS 3 bit của khối acsu bản Tối ưu

Trong Hình 5.3, hai bộ cộng 3 bit làm việc song song; mạch chỉ chọn nhánh B khi tổng của nhánh A lớn hơn tổng của nhánh B, còn nếu bằng nhau thì giữ nhánh A.

Sau khi tổng hợp lại với cùng cấu hình Genus, V2 giảm đồng thời diện tích, công suất và tăng biên timing so với V1: số FF giảm từ 67 xuống 59, tổng số cell giảm từ 472 xuống 334, diện tích cell giảm 1475,91 µm² (−21,99%, từ 6711,11 xuống 5235,20 µm²), công suất SS vectorless giảm 0,40171 mW (−24,39%, từ 1,64703 xuống 1,24532 mW), công suất TT trước placement theo VCD giảm từ 1,07366 xuống 0,95765 mW và Setup Slack tăng từ +9,7 lên +281,7 ps. Đây là bước tối ưu hiệu quả nhất ở mức RTL vì thu gọn đồng thời cả thanh ghi lẫn các bộ cộng và bộ so sánh trong `acsu`. Tiếp theo, nhóm rà soát `smu_re` để loại bỏ các bit lưu trữ dư thừa.

### 5.3.2. Survivor Memory Reduction (V3)

Sau khi thu gọn `acsu`, khối `smu_re` ở V2 vẫn khai báo 32 bit thanh ghi (`4 × 8` bit) dù hai bit thấp của mỗi survivor path có thể suy ra trực tiếp từ chỉ số trạng thái đích.

Theo (2.3) và (2.4), sau khi xử lý $u(k)$, trạng thái đích có $S_0^+ = u(k)$ và $S_1^+ = u(k-1)$. Trong khi đó, `smu_re` dịch trái history của nhánh thắng và ghi $u(k)$ vào bit thấp nhất. Sau ít nhất hai bước, `hist[0]` chứa $u(k)$ và `hist[1]` chứa $u(k-1)$. Với mỗi trạng thái đích `S0S1`, hai bit `hist[1:0]` vì thế có thứ tự cố định `{S1, S0}`. Mạch chỉ cần lưu sáu bit cao `h[7:2]` của mỗi hàng ($4 \times 6 = 24$ FF) và ghép lại hai bit thấp theo (5.4)–(5.7).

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

Trong đó `next_h00 = {surv_dec[0] ? h01[6:2] : h00[6:2], surv_dec[0]}` (tương tự cho `h01..h11`, minh họa trong Hình 5.4).

![Kiến trúc khối smu_re 24 Flip-Flop bản Tối ưu](../diagrams/fig_5_4_opt_smu_re.png)

**Hình 5.4.** Kiến trúc Register Exchange của khối smu_re bản Tối ưu

Hình 5.4 cho thấy `hist_s00[1:0] = 2'b00` và `hist_s01[1:0] = 2'b10`. Khi dịch trái một bit, bit `[1]` của tiền nhiệm được chọn chuyển tới `[2]`; giá trị này bằng 0 nếu chọn `S00` và bằng 1 nếu chọn `S01`, đúng bằng `surv_dec[0]`.

Ví dụ phục hồi hai bit thấp trên khung `16'hEF52` (tham chiếu Bảng 5.8). Ở đầu C8 ($t_5$), bốn thanh ghi 6 bit đều bằng `000100`. Trong C8, `surv_dec[1] = 1` nên `next_h01` lấy `h11[6:2] = 00100` và ghép thêm `1`, cho `001001` (`hist_s01 = 8'h26`) ở C9. Tương tự, `surv_dec[1] = 1` ở C9 cho `010011` (`8'h4E`) ở C10, và `surv_dec[1] = 0` ở C10 ghép `h10[6:2] = 10011` với `0` thành `100110` ở C11. Ghép thêm hậu tố `10` của trạng thái `S01`, ta thu được đúng `hist_s01 = 8'b10011010` (`8'h9A`).

Mặc dù giảm 8 bit khai báo trong RTL (`32 -> 24`), số FF sau tổng hợp chỉ giảm từ 59 xuống 57 vì ở V2 bốn bit luôn bằng 0 và hai cặp bit có cùng giá trị từng chu kỳ (như phân tích ở mục 4.3), nên 32 bit khai báo chỉ cần 26 FF sau tổng hợp; sang V3 còn 24 FF, giảm thêm 2 FF. Bảng 5.4 so sánh nhanh V3 với V2.

**Bảng 5.4.** Đối chiếu nhanh giữa V2 và V3 tại 200 MHz

| Phiên bản | FF | Diện tích (µm²) | Pre TT VCD (mW) | Reg-to-Reg (ps) | Reg-to-Output (ps) | Setup Slack (ps) |
|---|---:|---:|---:|---:|---:|---:|
| V2: PM 3 bit | 59 | 5235,20 | 0,95765 | +436 | +282 | +281,7 |
| V3: SMU 24 bit | 57 | 5124,74 | 0,94579 | +490 | +6 | +6,4 |

So với V2, V3 giảm 110,46 µm² (2,11%) diện tích cell và 0,01186 mW công suất TT trước placement theo VCD. Slack `reg-to-reg` tăng từ +436 lên +490 ps. V3 vẫn đạt 200 MHz, nhưng Setup Slack chỉ còn +6,4 ps. Đường `reg-to-output` qua cây so sánh hai tầng của `min_selector` có slack +6 ps. Với biên thời gian này, trễ dây và Clock Skew sau layout có thể gây vi phạm setup. Vì vậy, nhóm thay đổi cấu trúc so sánh ở V4.

### 5.3.3. Parallel Comparator (V4)

Trên V3, nút thắt timing nằm ở đường `reg-to-output` đi qua cây so sánh hai tầng trong `min_selector` (`+6 ps` trước layout).

Để rút ngắn đường từ thanh ghi PM tới đầu ra, nhóm thay cây so sánh hai tầng bằng sáu bộ so sánh 3 bit song song tương ứng $C_4^2 = 6$ cặp PM ($\mathrm{le}_{ij}$ với $0 \le i < j \le 3$). Chỉ số 0, 1, 2, 3 lần lượt ứng với các trạng thái $S_{00}, S_{01}, S_{10}, S_{11}$. Kết quả so sánh được giải mã thành bốn tín hiệu chọn one-hot trong cùng một tầng logic theo (5.8)–(5.12). Để ưu tiên chỉ số nhỏ hơn khi hòa, PM của trạng thái được chọn phải nhỏ hơn mọi PM có chỉ số thấp hơn và nhỏ hơn hoặc bằng mọi PM có chỉ số cao hơn; chẳng hạn để chọn $S_{01}$, cần $\mathrm{pm}_1 < \mathrm{pm}_0$ ($\overline{\mathrm{le}_{01}}$) cùng $\mathrm{pm}_1 \le \mathrm{pm}_2$ và $\mathrm{pm}_1 \le \mathrm{pm}_3$.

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

Sau khi áp dụng Parallel Comparator ở V4, slack `reg-to-output` tăng từ +6 lên +1472 ps. Đường giới hạn timing chuyển sang nhóm nội bộ `reg-to-reg`, nâng Setup Slack toàn mạch từ +6,4 lên +513,8 ps và giảm công suất SS vectorless từ 1,25302 xuống 1,21143 mW. Đổi lại, diện tích cell tăng nhẹ 36,18 µm² (từ 5124,74 lên 5160,92 µm²) và công suất Pre-Place TT VCD tăng nhẹ từ 0,94579 lên 0,95201 mW. V4 đã đạt PPA cân bằng tốt trước layout, song bus `output_data[7:0]` vẫn nối thẳng ra tải ngoài 20 fF và có thể chuyển mạch liên tục trong cả tám chu kỳ giải mã trung gian. Nhóm khảo sát thêm bước Output Gating ở V5.

### 5.3.4. Output Gating (V5)

Trong V4, dữ liệu đầu ra chỉ có hiệu lực ở `ST_DONE` và được giữ ở `ST_IDLE`, nhưng tín hiệu trung gian của `min_selector` vẫn có thể chuyển mạch trên 8 chân `output_data[7:0]` (gắn tải 20 fF mỗi chân) trong suốt pha `ST_LOAD` và 8 chu kỳ `ST_DECODE`.

Nhóm bổ sung tín hiệu cho phép `min_en` tại `viterbi_top` để khóa bus đầu ra về `8'h00` trong khi giải mã theo (5.13)–(5.14) (Hình 5.5). Trong (5.14), `{8{min_en}}` lặp bit `min_en` tám lần; mặt nạ `8'h00` buộc cả tám bit đầu ra về 0, còn `8'hFF` cho phép dữ liệu đi qua.

```math
\text{min\_en} = \text{rstn} \land \overline{\text{en} \lor \text{init}} \qquad \text{(5.13)}
```

```math
\text{output\_data} = \text{raw\_output\_data} \land \{8\{\text{min\_en}\}\} \qquad \text{(5.14)}
```

![Kiến trúc khối min_selector 1 tầng và Output Gating bản Tối ưu](../diagrams/fig_5_5_opt_min_selector.png)

**Hình 5.5.** Kiến trúc min_selector 1 tầng và Output Gating bản Tối ưu

Trong Hình 5.5, `min_en = rstn & ~(en | init)` khóa `output_data` về `8'h00` ở `ST_LOAD` và `ST_DECODE`. Khi `rstn = 1`, cổng mở ở `ST_DONE` và `ST_IDLE`, nên kết quả `0x9A` vẫn được giữ sau C11 cho tới khi nạp khung mới hoặc reset. Bảng 5.5 so sánh V4 và V5 tại 200 MHz.

**Bảng 5.5.** Đối chiếu đánh đổi giữa V4 và V5 tại 200 MHz

| Phiên bản | Diện tích (µm²) | SS Vectorless (mW) | Pre TT VCD (mW) | Reg-to-Output (ps) | Setup Slack (ps) |
|---|---:|---:|---:|---:|---:|
| V4: Parallel Comparator | 5160,92 | 1,21143 | 0,95201 | +1472 | +513,8 |
| V5: Output Gating | 5279,00 | 1,21392 | 0,94830 | +1310 | +513,0 |

Cụm Output Gating thêm 10 cell ở tầng top (`1` `CLKINVX2`, `1` `NOR3X4` và `8` `CLKAND2X2`, chiếm `108,55 µm²`); khi ánh xạ lại, `min_selector` bớt 1 cell nhưng tăng `9,52 µm²`, khiến toàn mạch V5 tăng ròng 9 cell và `118,07 µm²` (+2,29%). Trước placement, công suất TT theo VCD giảm `3,71 µW` (−0,39%), còn ước lượng SS vectorless tăng `2,49 µW` và slack `reg-to-output` giảm từ `+1472` xuống `+1310 ps` (Setup Slack toàn mạch đạt `+513,0 ps`). Nhóm chọn V5 để giữ đầu ra ở `8'h00` trong tám chu kỳ giải mã.

### 5.3.5. Optimized Architecture

Hình 5.6 tổng hợp toàn bộ bốn thay đổi kiến trúc từ V1 đến V5 trên sơ đồ `viterbi_top`.

![Sơ đồ kiến trúc bản Tối ưu thể hiện 4 thay đổi PPA](../diagrams/fig_5_2_opt_arch.png)

**Hình 5.6.** Sơ đồ kiến trúc khối viterbi_top bản Tối ưu (V5)

Theo luồng dữ liệu trên Hình 5.6, `acsu` chuyển sang PM 3 bit, `smu_re` lưu 6 bit mỗi hàng và `min_selector` so sánh song song trước cụm Output Gating tại `viterbi_top`. Bảng 5.6 tóm tắt các thay đổi kết nối nội bộ; sáu cổng tín hiệu ngoài của `viterbi_top` giữ nguyên.

**Bảng 5.6.** Đối chiếu kết nối nội bộ giữa Baseline (V1) và bản Tối ưu (V5)

| Tín hiệu nội bộ | Nguồn -> Đích | Baseline (V1) | Bản Tối ưu (V5) |
|---|---|---|---|
| `pm_s00..pm_s11` | `acsu` -> `min_selector` | 4 bus × 5 bit | 4 bus × 3 bit |
| `h00..h11` (nội bộ `smu_re`) | Thanh ghi trong `smu_re` | 4 × 8 bit (`hist_sXX`) | 4 × 6 bit + ghép 2 bit cố định |
| `raw_output_data[7:0]` | `min_selector` -> `viterbi_top` | Nối thẳng ra `output_data` | Qua cụm AND với `min_en` |
| `min_en` | `viterbi_top` (từ `rstn`, `en`, `init`) | Không có | 1 bit khóa `output_data` |
| Các tín hiệu còn lại | `fsm_controller`, `bmu`, `acsu`, `smu_re` | `rx_pair`, `bm_XX`, `surv_dec`, `hist_sXX` | Giữ nguyên độ rộng |

Bảng 5.7 phân biệt số bit thanh ghi khai báo trong RTL với số FF thực tế mà Genus giữ lại sau tổng hợp.

**Bảng 5.7.** So sánh tài nguyên thanh ghi và Flip-Flop giữa V1 và V5

| Khối | Baseline V1 (Bit RTL / FF tổng hợp) | Bản Tối ưu V5 (Bit RTL / FF tổng hợp) | Thay đổi |
|---|---:|---:|---:|
| `fsm_controller` | 21 / 21 | 21 / 21 | 0 |
| `acsu` | 20 / 20 | 12 / 12 | −8 (−40,0%) |
| `smu_re` | 32 / 26 | 24 / 24 | −8 RTL / −2 FF |
| `bmu`, `min_selector` | 0 / 0 | 0 / 0 | 0 |
| **Tổng `viterbi_top`** | **73 / 67** | **57 / 57** | **−16 RTL / −10 FF** |

Tính chung hai khối `acsu` và `smu_re`, số bit thanh ghi khai báo ở RTL giảm 16 bit và số FF sau tổng hợp giảm 10 FF (từ 67 xuống 57).

## 5.4. Verification of Optimized RTL

Bảng 5.8 ghi tín hiệu ngay sau cạnh lên đầu mỗi chu kỳ của khung `16'hEF52` trên RTL bản Tối ưu (V5). PM và survivor history là kết quả đã chốt. Khi `en = 1`, các tín hiệu tổ hợp `rx_pair`, BM và `surv_dec` quyết định giá trị ở hàng kế tiếp. Chẳng hạn, cặp `11` ở C3 tạo ra PM `[2,5,0,5]` tại C4. Đến C11, `en = 0` nên mạch giữ kết quả bước thứ tám. Trong ví dụ này, bốn thanh ghi `h00..h11` trùng nhau ở từng chu kỳ nên bảng chỉ ghi một giá trị 6 bit; cột kế bên ghi bốn chuỗi 8 bit sau khi ghép hai bit thấp theo thứ tự `S00, S01, S10, S11`.

**Bảng 5.8.** Diễn biến giải mã khung 16'hEF52 trên RTL bản Tối ưu (V5)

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
| C11 ($t_8$) | `00` | `0,1,1,2` | `[3,0,3,2]` | `1111` | `100110` | `[98,9A,99,9B]` | `9A` |

Từ C5, bốn PM khớp hoàn toàn với Baseline ở Chương 3. Hình 5.7 cho thấy diễn biến các tín hiệu trên QuestaSim 2021.2_1.

![Waveform khung 16'hEF52 của RTL bản Tối ưu trên QuestaSim](../diagrams/fig_5_opt_wave_ef52.png)

**Hình 5.7.** Waveform khung 16'hEF52 của RTL bản Tối ưu trên QuestaSim

Ở đầu C3 (25 ns), bốn PM trên Hình 5.7 có giá trị `[0, 4, 4, 4]`. Tại 60 ns, testbench đặt `viterbi_enable = 1` và `input_data = 0xAAAA`; FSM bỏ qua yêu cầu mới vì đang giải mã khung `0xEF52`. Trong C2–C10, `min_en = 0` nên `output_data` giữ giá trị `0x00`. Đến C11 (105 ns), `min_en` lên 1, mạch xuất `output_data = 0x9A` và báo `output_done = 1`.

Kết quả kiểm chứng vét cạn toàn bộ $2^{16} = 65536$ khung (`16'h0000..16'hFFFF`) đối chiếu RTL bản Tối ưu (`INIT = 4`) với hàm tham chiếu 5 bit (`INIT = 16`) trên Verilator 5.032 được trích nguyên bản như sau:

```text
=== EXHAUSTIVE 65536 RTL VERIFICATION (3-bit INIT=4 vs 5-bit INIT=16) ===
TOTAL_FRAMES=65536 PASS=65536 FAIL=0 OVERFLOW=0
MAX_PM_BY_STEP (t0..t8):   [4, 5, 4, 3, 3, 4, 4, 5, 5]
MAX_CAND_BY_STEP (t0..t8): [0, 6, 7, 6, 5, 5, 6, 6, 7]
EXHAUSTIVE ALL PASSED
```

Verilator không báo lỗi hay cảnh báo. Yosys không phát hiện latch và ghi nhận 434 cell, trong đó có 57 FF (`21 + 12 + 24`). Năm testbench đơn vị đạt 371/371 PASS và testbench hệ thống 5 nhóm đạt 36116/36116 PASS (bao gồm 1025 vector nhị phân của giảng viên).

Bảng 5.9 tổng hợp kết quả Code Coverage của bản V5 đo trên QuestaSim 2021.2_1 với tùy chọn `-voptargs="+acc"` trên đầy đủ 5 nhóm kiểm thử (`36116` lượt PASS).

**Bảng 5.9.** Kết quả Code Coverage của V5 trên QuestaSim

| Nhóm độ phủ | Số bin đạt / Tổng | Tỷ lệ | Ghi chú |
|---|---:|---:|---|
| Statements | 92 / 92 | 100,00% | `u_fsm` 24, `u_bmu` 5, `u_acsu` 29, `u_smu` 21, `u_min_sel` 11, `viterbi_top` 2 |
| Branches | 39 / 39 | 100,00% | Đạt toàn bộ nhánh điều khiển |
| FSM States | 4 / 4 | 100,00% | Đủ 4 trạng thái (`ST_IDLE`, `ST_LOAD`, `ST_DECODE`, `ST_DONE`) |
| FSM Transitions | 6 / 6 | 100,00% | Đủ 6 cung chuyển trạng thái hợp lệ |
| Conditions | 0 / 0 | N/A | Không phát sinh bin điều kiện riêng |
| Expressions | 28 / 31 | 90,32% | 3 bin chưa phủ đều nằm trong `min_selector` |
| **Tổng thể** | **169 / 172** | **98,26%** | Trung bình 5 nhóm do QuestaSim hiển thị là 98,06% |

Từ V1 sang V5, tổng số bin tăng từ 163 lên 172 do cấu trúc so sánh song song trong `min_selector` (mục 5.3.3) và cụm Output Gating (mục 5.3.4). V5 phủ 169/172 bin (98,26% theo tổng bin; trung bình 5 nhóm do QuestaSim hiển thị là 98,06%). Ba bin chưa phủ đều là các tổ hợp bất khả đạt ở mức hệ thống do ràng buộc trellis.

Ba tổ hợp chưa phủ (gồm `(1, 1, 0)` ở `sel_10`, `(0, 1, 1)` và `(1, 1, 0)` ở `sel_11`, tính trên ba toán hạng sau phép đảo) đều đòi hỏi $\mathrm{pm}_{11} < \mathrm{pm}_{01}$ đồng thời $\mathrm{pm}_{00} \ne \mathrm{pm}_{10}$. Tuy nhiên, khi nhận cặp `00` hoặc `11`, hai nhãn `01` và `10` đều có khoảng cách Hamming bằng 1; do trạng thái đích `01` và `11` dùng chung cặp tiền nhiệm nên sau bước ACS luôn có $\mathrm{pm}_{01} = \mathrm{pm}_{11}$. Tương tự, khi nhận `01` hoặc `10` thì $\mathrm{pm}_{00} = \mathrm{pm}_{10}$, còn tại bước khởi tạo $\mathrm{pm}_{01} = \mathrm{pm}_{11} = 4$. Do đó không tổ hợp nào trong ba tổ hợp trên xuất hiện ở các giá trị PM đã chốt trên mọi đầu vào 16 bit. Khi kích thích độc lập các PM trong `tb_min_selector` (270/270 PASS), toàn bộ 18/18 bin Expressions và 11/11 bin Statements đều đạt 100,00%.

Cả năm phiên bản V1–V5 đều vượt qua kiểm tra lint và không phát sinh latch; mỗi phiên bản đạt 65536/65536 khung khi đối chiếu mô hình PM 5 bit (0 tràn), đạt 36116/36116 lượt kiểm tra hệ thống (gồm 1025 vector giảng viên) và đạt 36100/36100 lượt GLS trên Xcelium khi chưa nạp SDF.

## 5.5. Synthesis Results and PPA Analysis

### 5.5.1. PPA Comparison across V1–V5

Bảng 5.10 tổng hợp toàn bộ kết quả PPA từ V1 đến V5 trên cùng điều kiện tổng hợp (Genus SS vectorless) và cùng cửa sổ VCD trước placement (Innovus Pre-Place VCD SS/TT/FF). Hai nhóm số liệu công suất dùng mô hình hoạt động khác nhau nên chỉ đối chiếu trong cùng một cột giữa các phiên bản.

**Bảng 5.10.** Kết quả sau từng bước tối ưu tuần tự V1 đến V5 ở 200 MHz

| Phiên bản | FF | Cell | Diện tích<br>(µm²) | SS (mW)<br>Vectorless | Pre SS<br>(mW) | Pre TT<br>(mW) | Pre FF<br>(mW) | Setup<br>(ps) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1: Baseline | 67 | 472 | 6711,11 | 1,64703 | 0,82887 | 1,07366 | 1,28012 | +9,7 |
| V2: PM 3 bit | 59 | 334 | 5235,20 | 1,24532 | 0,73418 | 0,95765 | 1,15018 | +281,7 |
| V3: SMU 24 bit | 57 | 330 | 5124,74 | 1,25302 | 0,72628 | 0,94579 | 1,13266 | +6,4 |
| V4: Parallel Comparator | 57 | 335 | 5160,92 | 1,21143 | 0,73154 | 0,95201 | 1,14081 | +513,8 |
| V5: Output Gating | 57 | 344 | 5279,00 | 1,21392 | 0,72858 | 0,94830 | 1,13649 | +513,0 |
| **V5 so với V1** | −14,93% | −27,12% | −21,34% | −26,30% | −12,10% | −11,68% | −11,22% | +503,3 |

Bảng 5.11 tách riêng hai nhóm đường `reg-to-reg` và `reg-to-output` xuyên suốt năm phiên bản để minh họa trực quan sự dịch chuyển của đường giới hạn timing từ cổng ra (V1–V3) về thanh ghi nội bộ (V4–V5).

**Bảng 5.11.** So sánh slack Reg-to-Reg và Reg-to-Output từ V1 đến V5

| Phiên bản | Diện tích<br>(µm²) | Reg-to-Reg<br>(ps) | Reg-to-Output<br>(ps) | Pre TT VCD<br>(mW) |
|---|---:|---:|---:|---:|
| V1: Baseline | 6711,11 | +26 | +10 | 1,07366 |
| V2: PM 3 bit | 5235,20 | +436 | +282 | 0,95765 |
| V3: SMU 24 bit | 5124,74 | +490 | +6 | 0,94579 |
| V4: Parallel Comparator | 5160,92 | +514 | +1472 | 0,95201 |
| V5: Output Gating | 5279,00 | +513 | +1310 | 0,94830 |

Qua Bảng 5.10 và Bảng 5.11, V2 đóng góp mức giảm diện tích và công suất lớn nhất, V3 đạt diện tích nhỏ nhất (5124,74 µm²) và Pre TT VCD thấp nhất (0,94579 mW), V4 đạt Setup Slack cao nhất (+513,8 ps) và SS Vectorless thấp nhất (1,21143 mW), còn V5 được chọn triển khai layout 5 khối để giữ `output_data[7:0]` ở `8'h00` trong tám chu kỳ giải mã với chi phí diện tích chấp nhận được (+118,07 µm² so với V4). Tính chung từ V1 sang V5, diện tích giảm 21,34%, công suất SS vectorless giảm 26,30%, công suất Pre TT VCD giảm 11,68% và Setup Slack tăng 503,3 ps.

### 5.5.2. Top-Level and Module-Level Results

Nhóm dùng lệnh `set_db auto_ungroup none` trong Cadence Genus 21.19 để giữ phân cấp của năm khối RTL (`u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`). Nhờ đó, mỗi khối có thể triển khai thành một macro ở Chương 6. Genus xuất netlist `viterbi_top_syn_hier.v` và tệp ràng buộc `viterbi_top_syn_hier.sdc`.

Bảng 5.12 thống kê chi tiết PPA tổng hợp của bản V5 trên thư viện 9T: 344 cell (57 tuần tự, 287 tổ hợp), diện tích 5279,00 µm², Setup Slack +513,0 ps (`TNS = 0`, 0 vi phạm), `Net Area = 7815,32 µm²`, fanout cực đại 57 (`clk`) và công suất SS Vectorless 1,21392 mW. Leakage là công suất do dòng rò, Internal là công suất tiêu thụ bên trong cell khi chuyển mức, còn Switching ứng với quá trình nạp và xả điện dung tải trên các net.

**Bảng 5.12.** Thống kê PPA tổng hợp của viterbi_top bản V5

| Nhóm mạch / Chỉ số | Số lượng / Diện tích | Leakage (mW) | Internal (mW) | Switching (mW) | Total Power (mW) | Tỷ trọng |
|---|---:|---:|---:|---:|---:|---:|
| Register (57 × DFFRX1) | 2171,02 µm² | 0,00042 | 0,4811 | 0,0941 | 0,5756 | 47,42% |
| Logic (287 cell tổ hợp) | 3107,98 µm² | 0,00021 | 0,2294 | 0,3564 | 0,5859 | 48,27% |
| Clock (Clock Tree ước lượng) | - | 0,00000 | 0,0000 | 0,0524 | 0,0524 | 4,32% |
| **Tổng `viterbi_top`** | **344 cell / 5279,00 µm²** | **0,00063** | **0,7105** | **0,5028** | **1,2139** | **100,00%** |

So với V1, V5 giảm 128 cell, trong đó có 10 FF. Cả hai bản đều giữ ranh giới năm khối khi tổng hợp với cùng cấu hình Genus và `constraints.sdc`. Chênh lệch về diện tích cell đạt (5279,00 − 6711,11)/6711,11 × 100% ≈ −21,34%. Bảng 5.13 so sánh các thành phần công suất ở góc SS theo phương pháp vectorless.

**Bảng 5.13.** So sánh công suất tổng hợp V1 (Baseline) và V5 (Tối ưu)

| Thành phần công suất (Genus, SS) | V1 (mW) | V5 (mW) | Thay đổi |
|---|---:|---:|---:|
| **Theo nhóm mạch** | | | |
| Register (Internal + Switching + Leakage) | 0,68058 | 0,57560 | −15,43% |
| Logic Switching | 0,57357 | 0,35635 | −37,87% |
| Logic Internal | 0,33110 | 0,22937 | −30,72% |
| Clock (ước lượng) | 0,06152 | 0,05238 | −14,85% |
| **Theo cơ chế tiêu thụ** | | | |
| Tổng Internal | 0,89578 | 0,71049 | −20,68% |
| Tổng Switching | 0,75049 | 0,50280 | −33,00% |
| Tổng Leakage | 0,0007659 | 0,0006338 | −17,25% |
| **Tổng công suất (`viterbi_top`)** | **1,64703** | **1,21392** | **−26,30%** |

Hai phần của Bảng 5.13 phân loại cùng một tổng công suất nên không cộng hai phần với nhau. Logic Switching và Register đóng góp nhiều nhất vào mức giảm (khoảng 0,217 mW và 0,105 mW).

Bảng 5.14 so sánh critical path của V1 và V5 tại góc SS.

**Bảng 5.14.** So sánh critical path tổng hợp giữa V1 và V5

| Thông số critical path (Genus, SS) | V1 (Baseline) | V5 (Tối ưu) |
|---|---:|---:|
| Startpoint | `u_acsu/pm_s11_reg[1]/CK` | `u_fsm/`<br>`in_shift_reg_reg[14]/CK` |
| Endpoint | `output_data[2]` | `u_smu/h11_reg[7]/D` |
| Số tầng logic tổ hợp | 20 | 15 |
| Số cell trên đường dữ liệu, kể cả launch FF | 21 | 16 |
| Data Path Delay (ps) | 4340 | 4179 |
| Required Time (ps) | 4350 | 4692 |
| Setup Slack theo QoR (ps) | +9,7 | +513,0 |

Theo Bảng 5.14, Setup Slack tăng từ +9,7 ps lên +513,0 ps (+503,3 ps). Độ trễ đường dữ liệu giảm 161 ps, đồng thời điểm kết thúc chuyển từ `output_data[2]` (`Required Time = 4350 ps`) về thanh ghi nội bộ `u_smu/h11_reg[7]/D` (`Required Time = 4692 ps`).

Hình 5.8 và Bảng 5.15 cho biết diện tích cell và công suất của từng khối sau tổng hợp phân cấp của V5.

![Phân bổ diện tích và công suất theo 5 khối ở bước tổng hợp logic](../diagrams/fig_5_8_genus_submodules.png)

**Hình 5.8.** Phân bổ diện tích và công suất theo khối trên Genus

**Bảng 5.15.** Thống kê PPA tổng hợp theo từng khối của bản V5

| Module | Số cell | Area<br>(µm²) | Leakage (mW) | Internal (mW) | Switching (mW) | Total Power (mW) |
|---|---:|---:|---:|---:|---:|---:|
| `acsu` | 106 | 1563,51 | 0,00017 | 0,2017 | 0,1794 | 0,3813 |
| `smu_re` | 85 | 1573,03 | 0,00021 | 0,2578 | 0,0996 | 0,3577 |
| `fsm_controller` | 71 | 1352,12 | 0,00019 | 0,1870 | 0,0600 | 0,2473 |
| `min_selector` | 63 | 615,12 | 0,00003 | 0,0487 | 0,0751 | 0,1238 |
| `bmu` | 9 | 66,65 | 0,00001 | 0,0044 | 0,0100 | 0,0143 |

Hình 5.8 cho thấy `u_acsu` và `u_smu` đứng đầu cả về diện tích lẫn công suất trong 5 khối, còn `u_bmu` nhỏ nhất. Tổng 5 khối ở Bảng 5.15 là 334 cell, 5170,44 µm² và 1,1243 mW. Phần chênh lệch so với `viterbi_top` (Bảng 5.12) gồm cụm Output Gating tầng top (10 cell, 108,55 µm²) và phần Clock Tree ước lượng (0,0524 mW).

### 5.5.3. Critical Path Analysis

Bảng 5.16 và Bảng 5.17 liệt kê các cell theo thứ tự tín hiệu đi qua trên hai đường ở Bảng 5.14. Tầng 0 là Flip-Flop phát dữ liệu. Cột Arc chỉ cặp chân mà công cụ dùng để tính trễ. Delay là độ trễ tăng thêm tại từng tầng, còn Arrival là thời điểm tín hiệu tới đầu ra của tầng đó. Genus làm tròn từng giá trị tới ps nên cộng các số trong cột Delay có thể lệch vài ps so với Arrival cuối.

**Bảng 5.16.** Critical path của Baseline (V1) đến output_data[2] tại SS

| Tầng | Cell | Arc | Fanout | Delay (ps) | Arrival (ps) |
|---:|---|---|---:|---:|---:|
| 0 | DFFRX1 | CK->Q | 6 | 746 | 746 |
| 1 | CLKINVX2 | A->Y | 3 | 162 | 908 |
| 2 | AOI22X1 | A1->Y | 1 | 228 | 1135 |
| 3 | OAI21X1 | B0->Y | 1 | 181 | 1317 |
| 4 | NAND2X1 | B->Y | 1 | 135 | 1452 |
| 5 | NAND2X2 | B->Y | 1 | 139 | 1591 |
| 6 | NAND2X4 | B->Y | 5 | 132 | 1723 |
| 7 | INVX4 | A->Y | 6 | 103 | 1826 |
| 8 | OAI21X1 | A1->Y | 2 | 274 | 2099 |
| 9 | CLKINVX2 | A->Y | 1 | 113 | 2213 |
| 10 | AOI22X1 | B1->Y | 1 | 177 | 2390 |
| 11 | NAND2X1 | B->Y | 2 | 193 | 2583 |
| 12 | AOI21X1 | A1->Y | 1 | 196 | 2779 |
| 13 | OAI22X1 | A0->Y | 1 | 194 | 2973 |
| 14 | CLKAND2X2 | B->Y | 5 | 311 | 3284 |
| 15 | NAND2X2 | B->Y | 3 | 128 | 3412 |
| 16 | CLKINVX2 | A->Y | 6 | 132 | 3544 |
| 17 | AOI22X1 | A1->Y | 1 | 222 | 3766 |
| 18 | CLKINVX1 | A->Y | 1 | 115 | 3880 |
| 19 | AOI21X1 | B0->Y | 1 | 171 | 4052 |
| 20 | NAND2X1 | B->Y | 1 | 289 | 4340 |

Ở Baseline (V1), đầu ra Q của `u_acsu/pm_s11_reg[1]/Q` phát sau 746 ps và phải lái sáu tải. Tầng 14 dùng `CLKAND2X2` có fanout 5 với trễ 311 ps, lớn nhất trong các tầng tổ hợp. Tầng cuối (tầng 20) dùng `NAND2X1` để lái tải 21,8 fF, đưa thời gian tích lũy lên 4340 ps. Chỉ đếm fanout sẽ bỏ sót các tầng có cell trễ lớn hoặc tải đầu ra nặng.

**Bảng 5.17.** Critical path của V5 từ fsm_controller đến smu_re tại SS

| Tầng | Cell | Arc | Fanout | Delay (ps) | Arrival (ps) |
|---:|---|---|---:|---:|---:|
| 0 | DFFRX1 | CK->Q | 4 | 685 | 685 |
| 1 | NAND2X1 | B->Y | 2 | 225 | 910 |
| 2 | CLKAND2X2 | A->Y | 3 | 326 | 1236 |
| 3 | INVX2 | A->Y | 2 | 106 | 1342 |
| 4 | ADDHX1 | B->CO | 2 | 286 | 1628 |
| 5 | ADDFX1 | CI->S | 3 | 696 | 2324 |
| 6 | NOR2X1 | A->Y | 1 | 128 | 2452 |
| 7 | NOR2X1 | B->Y | 1 | 145 | 2596 |
| 8 | AOI21X1 | B0->Y | 2 | 133 | 2729 |
| 9 | NAND2X1 | B->Y | 1 | 125 | 2854 |
| 10 | NAND2X1 | B->Y | 1 | 112 | 2966 |
| 11 | OAI21X1 | B0->Y | 3 | 179 | 3145 |
| 12 | CLKINVX2 | A->Y | 3 | 163 | 3308 |
| 13 | NOR2X1 | B->Y | 5 | 399 | 3707 |
| 14 | AOI222X1 | A1->Y | 1 | 349 | 4056 |
| 15 | CLKINVX1 | A->Y | 1 | 123 | 4179 |

Ở bản V5, tín hiệu rời `u_fsm/in_shift_reg_reg[14]/Q` lúc 685 ps, qua hai cell `bmu` đến 1236 ps, đi qua 10 cell trong `acsu` (từ tầng 3 đến tầng 12, 1236 đến 3308 ps, trong đó `ADDHX1` và `ADDFX1` chiếm 982 ps) rồi qua ba cell cuối trong `smu_re` tới `u_smu/h11_reg[7]/D` lúc 4179 ps. Sau layout, tải dây và Clock Tree làm critical path thay đổi như phân tích ở mục 6.4.2.

### 5.5.4. Cell Distribution by Module

Nhóm đếm từng instance trong netlist phân cấp `viterbi_top_syn_hier.v` của V5. Bảng 5.18 gộp các biến thể có cùng chức năng nhưng khác khả năng lái. Cột ADD gồm `ADDHX1` và `ADDFX1`, cột MUX đếm `MX2X1`, cột XOR đếm `CLKXOR2X1`.

**Bảng 5.18.** Số standard cell theo chức năng trong netlist V5 giữ phân cấp

| Khối RTL | DFF | ADD | MUX | XOR | AOI và OAI | Khác | Tổng |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fsm_controller` | 21 | 2 | 2 | 1 | 17 | 28 | 71 |
| `bmu` | 0 | 0 | 0 | 0 | 0 | 9 | 9 |
| `acsu` | 12 | 12 | 0 | 8 | 23 | 51 | 106 |
| `smu_re` | 24 | 0 | 4 | 0 | 20 | 37 | 85 |
| `min_selector` | 0 | 0 | 0 | 0 | 27 | 36 | 63 |
| Logic tầng top | 0 | 0 | 0 | 0 | 0 | 10 | 10 |
| **Tổng** | **57** | **14** | **6** | **9** | **87** | **171** | **344** |

Số cell mang tên một phép toán có thể khác số phép toán trong RTL do Genus gộp hoặc biến đổi Boole khi ánh xạ sang thư viện `sky130_scl_9T`.

### 5.5.5. Post-Synthesis Schematics

Hình 5.9 minh họa cách kết nối năm khối trong `viterbi_top` sau `syn_opt`. Netlist V5 gồm 344 cell (Bảng 5.12).

![viterbi_top sau tổng hợp trên Cadence Genus 21.19](../diagrams/fig_5_9_genus_sch_top.png)

**Hình 5.9.** viterbi_top sau tổng hợp trên Genus

Năm khối giữ nguyên phân cấp. Cụm Output Gating trước `output_data` gồm một `CLKINVX2`, một `NOR3X4` và 8 cổng `CLKAND2X2`.

Các khối trong Bảng 5.15 sau ánh xạ sang thư viện `sky130_scl_9T` được trình bày theo thứ tự luồng dữ liệu tại Hình 5.10 (`fsm_controller`), Hình 5.11 (`bmu`), Hình 5.12 (`acsu`), Hình 5.13 (`smu_re`) và Hình 5.14 (`min_selector`).

![Sơ đồ khối fsm_controller sau tổng hợp trên Genus](../diagrams/fig_5_10_genus_sch_fsm.png)

**Hình 5.10.** Sơ đồ khối fsm_controller sau tổng hợp trên Genus

Trong 71 cell của `fsm_controller`, 21 FF lưu trạng thái 2 bit, `step_cnt` 3 bit và thanh ghi dịch 16 bit. Logic chuyển trạng thái nhận phản hồi từ thanh ghi trạng thái và bộ đếm.

![Sơ đồ khối bmu sau tổng hợp trên Genus](../diagrams/fig_5_11_genus_sch_bmu.png)

**Hình 5.11.** Sơ đồ khối bmu sau tổng hợp trên Genus

Khối `bmu` dùng 9 cell tổ hợp để tính khoảng cách Hamming.

![Sơ đồ khối acsu sau tổng hợp trên Genus](../diagrams/fig_5_12_genus_sch_acsu.png)

**Hình 5.12.** Sơ đồ khối acsu sau tổng hợp trên Genus

Bốn nhánh Add-Compare-Select song song trong `acsu` cập nhật 4 PM rộng 3 bit. Khối gồm 106 cell, trong đó có 12 FF.

![Sơ đồ khối smu_re sau tổng hợp trên Genus](../diagrams/fig_5_13_genus_sch_smu.png)

**Hình 5.13.** Sơ đồ khối smu_re sau tổng hợp trên Genus

Trong 85 cell của `smu_re`, 24 FF xếp thành 4 hàng, mỗi hàng 6 FF. Các MUX 2:1 chọn survivor path để cập nhật từng hàng.

![Sơ đồ khối min_selector sau tổng hợp trên Genus](../diagrams/fig_5_14_genus_sch_min_sel.png)

**Hình 5.14.** Sơ đồ khối min_selector sau tổng hợp trên Genus

Khối `min_selector` gồm 63 cell tổ hợp, không có FF. Một tầng so sánh song song tạo tín hiệu chọn chuỗi đầu ra.
