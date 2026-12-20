# 6. PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION

Chương 6 trình bày quá trình đặt và đi dây (`Place & Route`) từ netlist tổng hợp bản Tối ưu ở Chương 5 trên `Cadence Innovus 21.19` (`SkyWater 130nm`), kiểm tra `DRC`/`Connectivity`, mô phỏng hậu layout kèm trễ `SDF` trên `Cadence Xcelium 24.09`, đánh giá `PPA`, khảo sát 4 mốc tần số và xử lý lỗi thực tế.

## 6.1. Layout Optimization Strategy & 5-Stage P&R Flow

### 6.1.1. Layout Optimization Strategy

Quy trình thiết kế vật lý áp dụng 6 biện pháp thiết kế trên `Cadence Innovus` để giữ diện tích Die dưới `7000 µm²` với `0` lỗi `DRC`:

1. **Mật độ lõi `85%`, lề vòng nguồn `2,0 µm`:** Thu gọn `Core`/`Die` trong khi vẫn chừa hành lang đặt vòng nguồn `VDD`/`VSS`.
2. **Định hướng chân I/O (`LEFT` inputs, `RIGHT` outputs trên `met3`):** Đặt 19 chân vào bên trái và 9 chân ra bên phải theo chiều datapath từ `fsm_controller` đến `min_selector` để rút ngắn dây tín hiệu.
3. **Lưới nguồn `offset = 0,55 µm`, rộng `0,50 µm`:** Giữ khe hở an toàn giữa vòng nguồn `met3`/`met4` với via `follow-pin`, bổ sung thanh nguồn dọc `met4` cách nhau `35 µm`.
4. **Cây xung nhịp giới hạn `CLKBUFX*`/`CLKINVX*`:** Ràng buộc `target_skew = 0,15 ns`, `target_max_trans = 0,30 ns` nhằm cân bằng xung nhịp và hạn chế chèn thừa buffer Hold.
5. **Định tuyến `routeWithTimingDriven` và `routeWithSiDriven`:** Tự động giảm trễ đường găng và tránh nhiễu xuyên âm điện dung.
6. **Phân tích `onChipVariation` kèm `ecoRoute -fix_drc`:** Sửa tự động các khe hở dây tín hiệu sau khi chèn `FILL1..FILL64`.

### 6.1.2. Design Import, Floorplan & Pin Placement

```tcl
setMultiCpuUsage -localCpu 8
set init_verilog "./asic/results/viterbi_top_syn.v"
set init_top_cell "viterbi_top"
set init_lef_file {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef \
                   /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set init_mmmc_file "./asic/mmmc.view"
set init_pwr_net "VDD"; set init_gnd_net "VSS"
init_design
setDesignMode -process 130
floorPlan -site CoreSite -r 1.0 0.85 2.0 2.0 2.0 2.0
editPin -pin {clk rstn viterbi_enable input_data[0] ... input_data[15]} \
  -side LEFT -layer met3 -pinWidth 0.30 -pinDepth 0.90 \
  -spreadType CENTER -unit MICRON -spacing 3.2 -snap TRACK -fixOverlap 1 -fixedPin 1
editPin -pin {output_done output_data[0] ... output_data[7]} \
  -side RIGHT -layer met3 -pinWidth 0.30 -pinDepth 0.90 \
  -spreadType CENTER -unit MICRON -spacing 6.0 -snap TRACK -fixOverlap 1 -fixedPin 1
```

* `setMultiCpuUsage`, `init_*`, `init_design`: bật chạy 8 luồng; nạp netlist, thư viện hình học `.lef`, tệp góc `mmmc.view` và gán tên lưới nguồn `VDD`/`VSS`.
* `setDesignMode -process 130`: áp luật thiết kế nút công nghệ `130 nm`.
* `floorPlan`: tạo lõi tỷ lệ `1.0`, mật độ `85%`, lề 4 phía `2,0 µm`.
* `editPin`: bố trí 19 chân vào ở cạnh `LEFT` (bước `3,2 µm`) và 9 chân ra ở cạnh `RIGHT` (bước `6,0 µm`) trên lớp `met3`, khóa cố định theo lưới track (`-snap TRACK -fixedPin 1`).

Kết quả Floorplan được thể hiện trong Hình 6.1.

![Floorplan và bố trí chân I/O trên Cadence Innovus](../diagrams/fig_6_1_floorplan.png)

**Hình 6.1.** Sơ đồ Floorplan và phân bố chân I/O trên Innovus

### 6.1.3. Power Planning

```tcl
globalNetConnect VDD -type pgpin -pin VDD -inst * -override
globalNetConnect VSS -type pgpin -pin VSS -inst * -override
globalNetConnect VDD -type tiehi -inst *; globalNetConnect VSS -type tielo -inst *
addRing -nets {VDD VSS} -type core_rings -follow core \
  -layer {top met3 bottom met3 left met4 right met4} \
  -width {top 0.5 bottom 0.5 left 0.5 right 0.5} \
  -spacing {top 0.35 bottom 0.35 left 0.35 right 0.35} \
  -offset {top 0.55 bottom 0.55 left 0.55 right 0.55}
setAddStripeMode -extend_to_closest_target ring
addStripe -nets {VDD VSS} -layer met4 -direction vertical \
  -width 0.5 -spacing 0.35 -set_to_set_distance 35.0 -start_offset 15.0
sroute -connect {corePin} -layerChangeRange {met1 met5} \
  -blockPinTarget {nearestTarget} -corePinTarget {stripe} \
  -allowJogging 1 -crossoverViaLayerRange {met1 met5} -nets {VDD VSS}
editTrim -all
```

* `globalNetConnect`: nối logic toàn bộ chân `VDD`/`VSS` và chân hằng (`tiehi`/`tielo`) của standard cell vào lưới nguồn.
* `addRing`: dựng vòng nguồn quanh lõi (`met3` ngang, `met4` dọc), rộng `0,5 µm`, khe hở `0,35 µm`, cách lõi `0,55 µm`.
* `addStripe`: thêm 2 cặp thanh nguồn dọc `met4` (bước `35 µm`, điểm đầu `15 µm`) nối tới vòng nguồn.
* `sroute`, `editTrim -all`: nối lưới ray ngang `met1` (`follow-pin`) tới thanh/vòng nguồn và cắt bỏ đoạn dây dư.

Mạng lưới nguồn sau bước Power Planning được minh họa trong Hình 6.2.

![Mạng lưới Power Ring và Power Stripes trên Cadence Innovus](../diagrams/fig_6_2_power_grid.png)

**Hình 6.2.** Mạng lưới phân phối nguồn (Power Grid) trên Innovus

### 6.1.4. Placement & Pre-CTS Optimization

```tcl
setPlaceMode -fp false
place_opt_design
```

* `setPlaceMode -fp false`: chuyển sang chế độ đặt cell chính thức sau bước Floorplan.
* `place_opt_design`: đặt standard cell vào các hàng `CoreSite`, giảm chiều dài dây và tối ưu thời gian Pre-CTS (khi `clk` còn ở chế độ lý tưởng).

Kết quả đặt cell được thể hiện trong Hình 6.3.

![Kết quả đặt standard cell sau Placement trên Cadence Innovus](../diagrams/fig_6_3_placement.png)

**Hình 6.3.** Kết quả Placement của thiết kế trên Innovus

### 6.1.5. Clock Tree Synthesis & Pre-/Post-CTS Comparison

```tcl
set_ccopt_property buffer_cells {CLKBUFX2 CLKBUFX4 CLKBUFX8}
set_ccopt_property inverter_cells {CLKINVX1 CLKINVX2 CLKINVX4 CLKINVX8}
set_ccopt_property target_max_trans 0.30
set_ccopt_property target_skew 0.15
ccopt_design
optDesign -postCTS
optDesign -postCTS -hold
```

* `set_ccopt_property`: chỉ cho phép `CCOpt` dùng cell `CLKBUFX*`/`CLKINVX*`, đặt ngưỡng $t_{\text{slew,max}} = 0{,}30\text{ ns}$ và $t_{\text{skew,max}} = 0{,}15\text{ ns}$.
* `ccopt_design`: tổng hợp cây xung nhịp tới 57 Flip-Flop (`2 × CLKBUFX8`) và chuyển sang chế độ xung nhịp lan truyền (*propagated clock*).
* `optDesign -postCTS` và `-postCTS -hold`: cân chỉnh đường dữ liệu theo độ lệch và độ trễ cây xung nhịp thực tế.

Cấu trúc cây xung nhịp sau tổng hợp được hiển thị trong Hình 6.4 và đối chiếu Pre-CTS vs Post-CTS trong Bảng 6.1.

![Cây xung nhịp Clock Tree Synthesis trên Cadence Innovus](../diagrams/fig_6_4_cts.png)

**Hình 6.4.** Cấu trúc cây xung nhịp sau CTS trên Innovus

**Bảng 6.1.** So sánh thông số Pre-CTS và Post-CTS

| Thông số (Vectorless) | Pre-CTS (`place_opt_design`) | Post-CTS (`ccopt` + `optDesign`) | Mức thay đổi / Ghi chú |
|---|---:|---:|---|
| Số lượng cell (`Instances`) | `351` | `353` | `+2` cell (`2 × CLKBUFX8`) |
| Diện tích standard cell ($\mu\text{m}^2$) | `5313,276` | `5351,364` | `+38,088` (`+0,72%`), cây clock chiếm `41,897 µm²` |
| Cấu trúc cây xung nhịp (`57` sinks) | Lý tưởng | `1` tầng đệm (`2 × CLKBUFX8`) | Độ sâu tối đa `1` |
| `Clock Skew` (`SS / TT / FF`) | `0,000 ns` *(ideal)* | **`0,004 / 0,003 / 0,002 ns`** | Nhỏ hơn `37,5×` ngưỡng `0,150 ns` |
| `Clock Latency` (`SS` Min/Max) | `0,000 ns` *(ideal)* | **`0,198 / 0,202 ns`** (TB `0,200 ns`) | `TT`: `0,124/0,127 ns`; `FF`: `0,088/0,090 ns` |
| Setup Slack (`view_ss`) | `+0,639 ns` | **`+0,800 ns`** | `+0,161 ns` (`+25,2%`) |
| Hold Slack (`view_ff`) | `+0,166 ns` | **`+0,170 ns`** | `+0,004 ns` (không cần chèn thêm buffer Hold) |
| Công suất góc `SS` *(phần Clock)* | `0,8045 mW` (`0,000 mW`) | **`0,9368 mW`** (`0,1447 mW` = `15,45%`) | **`+0,1322 mW` (`+16,44%`)** |
| Công suất góc `TT` *(phần Clock)* | `1,0726 mW` (`0,000 mW`) | **`1,2653 mW`** (`0,1785 mW` = `14,11%`) | **`+0,1927 mW` (`+17,97%`)** |

### 6.1.6. Routing, Post-Route Optimization & Final Layout

```tcl
setNanoRouteMode -quiet -routeWithTimingDriven true
setNanoRouteMode -quiet -routeWithSiDriven true
routeDesign -globalDetail
setAnalysisMode -analysisType onChipVariation
optDesign -postRoute; optDesign -postRoute -hold
addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -prefix FILLER -fitGap
ecoRoute -fix_drc
saveDesign viterbi_top_pnr.enc; saveNetlist viterbi_top_pnr.v
write_sdf -ideal_clock_network viterbi_top_pnr.sdf
streamOut viterbi_top.gds -libName DesignLib -units 1000 -mode ALL
```

* `setNanoRouteMode`, `routeDesign -globalDetail`: đi dây toàn cục và chi tiết trên 5 lớp `met1..met5` theo hướng ưu tiên timing và giảm xuyên âm.
* `setAnalysisMode -analysisType onChipVariation`, `optDesign -postRoute`: tối ưu lại Setup/Hold sau đi dây dựa trên ký sinh `RC` trích xuất thực tế và sai khác trên chip (`OCV`).
* `addFiller`, `ecoRoute -fix_drc`: chèn `85` cell `FILL1..FILL64` nối liên tục vùng N-well/ray nguồn và sửa các điểm chạm kim loại phát sinh.
* `saveDesign`, `saveNetlist`, `write_sdf`, `streamOut`: xuất cơ sở dữ liệu `.enc`, netlist cổng hậu P&R, tệp trễ `SDF` và tệp layout `GDSII`.

Ảnh layout hoàn chỉnh sau cùng được thể hiện trong Hình 6.5.

![Ảnh Layout hoàn chỉnh cuối cùng trên Cadence Innovus](../diagrams/fig_6_5_final_layout.png)

**Hình 6.5.** Layout hoàn chỉnh sau Routing và chèn Filler trên Innovus

## 6.2. Physical Verification & Post-Layout Simulation

### 6.2.1. Physical Verification

Kiểm tra vật lý trên `Cadence Innovus` không phát sinh lỗi:

* `verify_drc`: `0` vi phạm quy tắc hình học kim loại/via trên `SkyWater 130nm` (*No DRC violations were found*).
* `verifyConnectivity -type all`: `0` lỗi và `0` cảnh báo hở/ngắn mạch trên toàn bộ `453` net (`Found no problems or warnings`). *(Thực hiện trong phạm vi lõi standard cell; `LVS` mức transistor từ `GDSII` thuộc phần hướng phát triển).*

### 6.2.2. Post-Layout SDF Gate-Level Simulation

Netlist hậu layout `viterbi_top_pnr.v` kèm tệp trễ góc chậm nhất `viterbi_top_pnr.sdf` (`MAXIMUM`, $T_{\text{clk}} = 5{,}0\text{ ns}$) được mô phỏng trên `Cadence Xcelium 24.09` (`xrun`), đồng thời xuất tệp `gls_activity.vcd` cho bước phân tích công suất. Kết quả chạy mô phỏng đạt `35.075 / 35.075 PASS` như trong Hình 6.6 và Bảng 6.2.

![Kết quả mô phỏng hậu layout kèm SDF trên Cadence Xcelium 24.09](../diagrams/fig_6_6_xcelium_term.png)

**Hình 6.6.** Kết quả mô phỏng hậu layout SDF GLS trên Cadence Xcelium

**Bảng 6.2.** Tổng hợp kết quả Physical Verification và SDF GLS

| Hạng mục Sign-off | Công cụ / Điều kiện | Kết quả thực tế | Kết luận |
|---|---|---|---|
| Kiểm tra quy tắc hình học (`DRC`) | Innovus `verify_drc` | `0` vi phạm | **`PASSED`** |
| Kiểm tra liên thông mạng (`Connectivity`) | Innovus `verifyConnectivity -type all` | `0` lỗi, `0` cảnh báo | **`PASSED`** |
| `SDF GLS` (Clean) | Cadence Xcelium `24.09` (`MAXIMUM`, `200 MHz`) | `256 / 256 PASS` | **`PASSED`** |
| `SDF GLS` (Error 1-2 bit) | Cadence Xcelium `24.09` (`MAXIMUM`, `200 MHz`) | `34.816 / 34.816 PASS` | **`PASSED`** |
| `SDF GLS` (Corner/Tie) | Reset, `viterbi_enable = 1` liên tục, `II = 11`, `16'hFFFF` | `3 / 3 PASS` | **`PASSED`** |

## 6.3. Post-Layout PPA Evaluation & Comparisons

### 6.3.1. Post-Layout Top & Submodule PPA

Kết quả đánh giá biên thời gian `STA` qua các giai đoạn và công suất đa góc `PVT` hậu layout ở mốc `200 MHz` được trực quan hóa trong Hình 6.7 và thống kê chi tiết trong Bảng 6.3.

![Biểu đồ STA và phân rã công suất đa góc hậu Layout](../diagrams/fig_6_7_sta_power.png)

**Hình 6.7.** Biên thời gian STA và phân rã công suất hậu layout

**Bảng 6.3.** Tổng hợp kết quả PPA hậu layout của viterbi_top

| Nhóm chỉ tiêu | Thông số chi tiết | Giá trị đo được | Ngưỡng mục tiêu |
|---|---|---:|:---:|
| **Diện tích & Dây nối** | Tổng số cell (`Active` + `Filler`) | `438` (`353` active + `85` filler) | - |
| | Diện tích Standard Cell (`Active`) | `5351,364 µm²` | - |
| | Diện tích Lõi (`Core Area` / mật độ `Pure Gate`) | `6067,418 µm²` (`88,20%`) | - |
| | **Diện tích Chip (`Chip / Die Area`)** | **`6805,902 µm²`** | **$\le 7000\ \mu\text{m}^2$ (Đạt)** |
| | Tổng chiều dài dây kim loại (`met1..met5`) | `8442,955 µm` | - |
| **Thời gian tĩnh (`STA`)** | Setup Slack (`view_ss`, `u_fsm_state_reg[0]/QN -> output_data[4]`) | **`+0,950 ns`** (`Arr 3,400`, `Req 4,350 ns`) | $> 0\text{ ns}$ (Đạt) |
| | Hold Slack (`view_ff`, `u_fsm_state_reg[1]/Q -> u_fsm_state_reg[0]/D`) | **`+0,078 ns`** (`Arr 0,228`, `Req 0,150 ns`) | $> 0\text{ ns}$ (Đạt) |
| **Công suất (`VCD TT`)** | `Internal` / `Switching` / `Leakage` | `0,8251` (`62,07%`) / `0,5040` (`37,91%`) / `0,00021 mW` (`0,02%`) | - |
| *(góc danh định 1,80 V / 25 °C)* | Phân rã nhóm `Seq` / `Comb` / `Clock` | `0,6777` (`50,98%`) / `0,4784` (`35,99%`) / `0,1732 mW` (`13,03%`) | - |
| | **Tổng công suất (`VCD TT Total Power`)** | **`1,3293 mW`** | **$\le 1{,}50\text{ mW}$ (Đạt)** |
| **Công suất đa góc PVT** | `VCD SS` (1,62 V / 125 °C) / `VCD FF` (1,98 V / 0 °C) | `1,0225 mW` / `1,5674 mW` | - |
| | `Vectorless SS` / `Vectorless TT` | `0,9356 mW` / `1,2584 mW` | - |

Lượt chạy giữ phân cấp trên `Cadence Innovus` (`0` lỗi `DRC`/`Connectivity`, `35.075/35.075` `SDF GLS`, gán `VCD` đạt `459/459 = 100%` net) cho phân rã 5 submodule trong Bảng 6.4.

**Bảng 6.4.** Thống kê PPA hậu layout theo từng submodule

| Khối con (`Instance`) | Post-Route Insts | Post-Route Area ($\mu\text{m}^2$) | VCD `view_ss` (mW / %) | VCD `view_tt` Internal (mW) | VCD `view_tt` Switching (mW) | VCD `view_tt` Total (mW / %) |
|---|---:|---:|---:|---:|---:|---:|
| `u_acsu` (`acsu`) | 113 | `1685,394` | `0,3473` (`32,16%`) | `0,2514` | `0,1870` | **`0,4385` (`31,39%`)** |
| `u_smu` (`smu_re`) | 94 | `1653,019` | `0,2772` (`25,66%`) | `0,2799` | `0,0934` | **`0,3734` (`26,73%`)** |
| `u_fsm` (`fsm_controller`) | 72 | `1359,742` | `0,2277` (`21,09%`) | `0,2466` | `0,0605` | **`0,3071` (`21,99%`)** |
| `u_min_sel` (`min_selector`) | 65 | `609,408` | `0,0641` (`5,93%`) | `0,0282` | `0,0485` | **`0,0767` (`5,49%`)** |
| `u_bmu` (`bmu`) | 7 | `60,941` | `0,0150` (`1,39%`) | `0,0055` | `0,0126` | **`0,0181` (`1,30%`)** |
| **Tổng phân cấp (`viterbi_top`)** *(gồm clock buffers & output gating)* | **366** | **5537,995** *(Die `7008,83`)* | **1,0801 (`100%`)** | **0,8623** | **0,5343** | **1,3969 (`100%`)** |

Trong tổng công suất `VCD` góc `TT` hậu layout, ba khối tuần tự (`u_acsu` `31,39%`, `u_smu` `26,73%`, `u_fsm` `21,99%`) chiếm `80,11%` tổng tiêu thụ điện năng và `84,83%` diện tích standard cell của `viterbi_top` (`4698,16 µm²`); khối `u_bmu` chỉ chiếm `1,30%` công suất (`60,941 µm²`), còn `13,10%` công suất còn lại thuộc về mạng đệm xung nhịp và cụm `Output Gating` tại `viterbi_top`. Tỷ trọng lớn của các khối tuần tự là cơ sở cho đề xuất tích hợp `Clock Gating` ở Chương 7.

### 6.3.2. Pre-Layout vs. Post-Layout Comparison

Bảng 6.5 đối chiếu tiền layout (`Genus`) và hậu layout (`Innovus`) trên cùng góc `SS` chế độ vectorless, tách riêng với giá trị gán `VCD` thực tế.

**Bảng 6.5.** So sánh PPA trước và sau layout của bản Tối ưu

| Chỉ tiêu so sánh | Trước Layout (`Genus`, `SS`) | Sau Layout (`Innovus`, `SS` Vectorless) | Chênh lệch (`%`) | Ghi nhận với `VCD` thực tế (`TT` / `SS`) |
|---|---:|---:|---:|---|
| Tổng số cell sử dụng | `329` (`57` FF + `272` Comb) | `353` active *(+ `85` filler)* | **`+24` (`+7,29%`)** | Không đổi số cell |
| Diện tích standard cell ($\mu\text{m}^2$) | `5141,880` | `5351,364` *(Die `6805,902`)* | **`+209,48` (`+4,07%`)** | Không đổi diện tích |
| Setup Slack (`view_ss`) | `+0,6747 ns` | **`+0,9500 ns`** | **`+0,2753 ns` (`+40,80%`)** | `0` vi phạm (`Hold FF +0,078 ns`) |
| `Internal Power` (góc `SS`) | `0,7028 mW` | `0,5650 mW` | `-0,1378 mW` (`-19,61%`) | `VCD SS: 0,6092` / `VCD TT: 0,8251 mW` |
| `Switching Power` (góc `SS`) | `0,4898 mW` | `0,3699 mW` | `-0,1199 mW` (`-24,48%`) | `VCD SS: 0,4126` / `VCD TT: 0,5040 mW` |
| `Leakage Power` (góc `SS`) | `0,00065 mW` | `0,00070 mW` | `+0,00005 mW` (`+8,00%`) | `VCD SS: 0,00066` / `VCD TT: 0,00021 mW` |
| **Tổng Công suất (`Total Power`)** | **`1,1932 mW`** | **`0,9356 mW`** | **`-0,2576 mW` (`-21,59%`)** | **`VCD SS: 1,0225` / `VCD TT: 1,3293 mW`** |

Nguyên nhân biến động sau Layout trong Bảng 6.5:

* **Số cell `+7,29%` (`+24` cell) và diện tích active `+4,07%`:** Do `Innovus` chèn `2` buffer cây clock `CLKBUFX8` cùng các cell đệm/chỉnh cỡ (`BUFX2`, `INVX2`) khi tối ưu post-route; tổng diện tích Die `6805,902 µm²` đã bao gồm `85` filler và lề vòng nguồn `2,0 µm`.
* **Setup Slack `+40,80%` (`+0,675 -> +0,950 ns`):** Mô hình tải dây ước lượng (`PLE`) của `Genus` bảo thủ hơn so với điện dung dây thực trích xuất từ `RCDB` trên lõi có diện tích `6067,42 µm²` sau khi `optDesign -postRoute` cân chỉnh đường găng `u_fsm_state_reg[0] -> output_data[4]`.
* **Công suất vectorless góc `SS` giảm `21,59%`, sau đó tăng `9,29%` khi gán `VCD` (`0,9356 -> 1,0225 mW`):** `Genus` ước lượng điện dung dây cao hơn `RCDB` thực của `Innovus` (tác động riêng của cây clock trên cùng `Innovus` ở Mục 6.1.5 là `+16,44%` tại `SS` và `+17,97%` tại `TT`); khi áp hoạt động chuyển mạch thực `VCD` từ Xcelium, công suất đạt `1,0225 mW` (`SS`) và `1,3293 mW` (`TT`).

### 6.3.3. Baseline vs. Optimized PPA Comparison

Bảng 6.6 so sánh chi tiết giữa **Baseline** và **bản Tối ưu** ở cùng mốc `200 MHz` trên công nghệ `SkyWater 130nm`.

**Bảng 6.6.** So sánh PPA giữa kiến trúc Baseline và bản Tối ưu

| Thông số đánh giá | Kiến trúc Baseline | Bản Tối ưu | Mức cải thiện (`%`) |
|---|---:|---:|---:|
| Số bit thanh ghi khai báo `RTL` | `73` bit | `57` bit | **`-16` bit (`-21,92%`)** |
| Số cell tổng hợp (Genus Leaf / FF) | `423` (`67` FF) | `329` (`57` FF) | **`-94` cells (`-22,22%`) / `-10` FF (`-14,93%`)** |
| Diện tích Cell tổng hợp (`Genus`) | `6356,887 µm²` | `5141,880 µm²` | **`-1215,01 µm²` (`-19,11%`)** |
| Setup Slack tổng hợp (`Genus view_ss`) | `+5,9 ps` | `+674,7 ps` | **`+668,8 ps`** *(tăng `114×`)* |
| Active Cells / Active Area (`Innovus`) | `445` / `6583,511 µm²` | `353` / `5351,364 µm²` | **`-92` cells / `-18,72%`** |
| `Core Area` ($\mu\text{m}^2$) | `7503,336` (Vượt) | `6067,418` (Đạt) | **`-1435,92 µm²` (`-19,14%`)** |
| **`Chip / Die Area` ($\le 7000\ \mu\text{m}^2$)** | **`8322,228` (Vượt)** | **`6805,902` (Đạt)** | **`-1516,33 µm²` (`-18,22%`)** |
| Tổng chiều dài dây (`Wirelength`) | `10383,46 µm` | `8442,96 µm` | **`-1940,50 µm` (`-18,69%`)** |
| Setup Slack (`view_ss`) / Hold (`view_ff`) | `+0,073 ns` / `+0,084 ns` | **`+0,950 ns`** / `+0,078 ns` | Setup **`+0,877 ns`** |
| `VCD Power` góc `SS` (1,62 V / 125 °C) | `1,2715 mW` | **`1,0225 mW`** | **`-0,2490 mW` (`-19,58%`)** |
| **`VCD Power` góc `TT` ($\le 1{,}50\text{ mW}$)** | **`1,6167 mW` (Vượt)** | **`1,3293 mW` (Đạt)** | **`-0,2874 mW` (`-17,78%`)** |
| `VCD Power` góc `FF` (1,98 V / 0 °C) | `1,8903 mW` | **`1,5674 mW`** | **`-0,3229 mW` (`-17,08%`)** |

Nhận xét kết quả đối chiếu sau tối ưu hóa trong Bảng 6.6:

* **Diện tích và chiều dài dây:** Việc rút gọn `16` bit thanh ghi (`acsu` 3-bit và `smu_re` `24` FF) làm giảm `18,72%` diện tích active (`6583,51 -> 5351,36 µm²`), đưa diện tích Die giảm `18,22%` từ `8322,23 µm²` xuống `6805,90 µm²` (đạt ngưỡng $\le 7000\ \mu\text{m}^2$) và rút ngắn `18,69%` tổng chiều dài dây kim loại (`10383,46 -> 8442,96 µm`).
* **Biên thời gian `STA`:** Cấu trúc `min_selector` 1 tầng song song kết hợp bộ cộng/so sánh 3-bit giúp tăng `Setup Slack` hậu layout từ `+0,073 ns` lên `+0,950 ns` (`+0,877 ns`), đồng thời vẫn bảo toàn `Hold Slack = +0,078 ns` ở góc nhanh `FF`.
* **Công suất theo `VCD`:** Cắt giảm số lượng Flip-Flop kết hợp `Output Gating` đưa công suất `VCD TT` từ `1,6167 mW` xuống `1,3293 mW` (`-17,78%`, đạt $\le 1{,}50\text{ mW}$), đồng thời giảm `19,58%` ở góc `SS` và `17,08%` ở góc `FF`.

## 6.4. Frequency Sweep Analysis & Design Debugging

Khảo sát đánh đổi `PPA` của bản Tối ưu qua 4 mốc tần số (`200 / 225,2 / 250 / 266 MHz`) trên cùng mã `RTL` và quy trình Genus/Innovus được biểu diễn trong Hình 6.8 và thống kê trong Bảng 6.7.

![Biểu đồ khảo sát PPA theo 4 mức tần số trên bản Tối ưu](../diagrams/fig_6_8_ppa_sweep.png)

**Hình 6.8.** Biểu đồ đánh đổi PPA theo tần số xung nhịp

**Bảng 6.7.** Khảo sát đánh đổi PPA qua 4 mức tần số xung nhịp

| Tần số ($T_{\text{clk}}$) | Active Cells | StdCell ($\mu\text{m}^2$) | Core ($\mu\text{m}^2$) | Die ($\mu\text{m}^2$) | Wire ($\mu\text{m}$) | Setup SS (ns) | Hold FF (ns) | VCD TT (mW) | VCD SS (mW) | VCD FF (mW) | DRC / Conn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **`200,0 MHz` (`5,00 ns`)*** | `353` | `5351,36` | `6067,42` | **`6805,90` (Đạt)** | `8442,96` | **`+0,950`** | `+0,078` | **`1,329` (Đạt)** | `1,023` | `1,567` | `0 / 0` |
| `225,2 MHz` (`4,44 ns`) | `349` | `5366,60` | `6135,98` | `6878,69` (Đạt) | `8292,73` | `+0,139` | `+0,078` | `1,516` (Vượt) | `1,164` | `1,786` | `0 / 0` |
| `250,0 MHz` (`4,00 ns`) | `361` | `5410,40` | `6204,54` | `6951,48` (Đạt) | `8505,68` | `+0,207` | `+0,086` | `1,731` (Vượt) | `1,336` | `2,030` | `0 / 0` |
| `266,0 MHz` (`3,76 ns`) | `386` | `5661,78` | `6259,76` | `7008,83` (Vượt) | `9635,64` | `+0,025` | `+0,111` | `1,957` (Vượt) | `1,550` | `2,281` | `0 / 0` |

*\*Mốc `200,0 MHz` đạt đồng thời cả 3 chỉ tiêu ($\ge 200\text{ MHz}$, $\text{Die} \le 7000\ \mu\text{m}^2$, $\text{VCD TT} \le 1{,}50\text{ mW}$); mốc `266,0 MHz` là tần số lớn nhất còn sạch timing (`Setup +0,025 ns`).*

Khi tăng $F_{\text{clk}}$ từ `200,0 MHz` lên `266,0 MHz`, công suất `VCD TT` tăng gần tuyến tính theo tần số từ `1,329 mW` lên `1,957 mW` (`+47,25%`) và trở thành ngưỡng bị vượt đầu tiên ngay từ mốc `225,2 MHz` (`1,516 mW > 1,50 mW`). Trong khi đó, `Die Area` vẫn giữ dưới trần `7000 µm²` tới `250,0 MHz` (`6951,48 µm²`) và chỉ vượt ngưỡng tại `266,0 MHz` (`7008,83 µm²`) do công cụ phải chèn thêm buffer kích thước lớn (`+33` active cell so với `200 MHz`) để giữ `Setup Slack = +0,025 ns`; do đó `200,0 MHz` là điểm làm việc Sign-off tối ưu thỏa mãn đồng thời cả ba ràng buộc `PPA`.

Bốn lỗi thực tế đã phát hiện và khắc phục trong quá trình triển khai:

1. **Lỗi DRC giữa vòng nguồn `VDD`, lưới `follow-pin` và filler:** Khoảng đệm `addRing` nhỏ ban đầu làm chân `via2` trên `follow-pin` chạm vòng `met3`, còn `FILL1..FILL64` làm hẹp khe hở tới dây tín hiệu. *Khắc phục:* đặt `offset = 0,55 µm` trong `addRing` và chạy `ecoRoute -fix_drc` sau `addFiller`, đưa số vi phạm `DRC` về `0`.
2. **Baseline vượt ngưỡng diện tích và công suất:** Baseline có `Die Area = 8322,23 µm²` và `VCD TT Power = 1,6167 mW` đều vượt trần do dư `16` bit thanh ghi và thiếu `Output Gating`. *Khắc phục:* chuyển sang bản `57` FF với `Output Gating`, giảm `18,22%` diện tích Die và `17,78%` công suất.
3. **Đường găng `output_data` và biên Hold góc nhanh:** Đường tổ hợp từ `u_fsm_state_reg[0]` tới `output_data` giới hạn tần số, còn nhánh `u_fsm_state_reg[1] -> u_fsm_state_reg[0]` có biên Hold mỏng ở góc `FF`. *Khắc phục:* dùng `min_selector` 1 tầng song song tăng Setup Slack `+0,877 ns`, kết hợp phân tích `OCV` và `optDesign -postRoute -hold` giữ `Hold = +0,078 ns`.
4. **Nhánh chết trong Code Coverage:** Ở các lần đo đầu trên `QuestaSim`, chuyển trạng thái `ST_LOAD -> ST_IDLE` khi reset bất đồng bộ chưa được kích hoạt và nhánh `default:` dư trong `case (state)` (đã phủ `2'b00..2'b11`) làm coverage dưới `100%`. *Khắc phục:* thêm ca reset ngay tại `ST_LOAD` và bỏ nhánh `default:` thừa sau giá trị gán mặc định ở đầu `always @(*)`.
