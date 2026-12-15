# 6. PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION

Chương 6 trình bày quá trình hiện thực hóa vật lý (`Place & Route`) từ netlist tổng hợp bản Tối ưu ở Chương 5 trên `Cadence Innovus 21.19` (`SkyWater 130nm`), kiểm tra vật lý `DRC`/`Connectivity`, mô phỏng hậu layout kèm trễ `SDF` trên `Cadence Xcelium 24.09`, đánh giá `PPA` chi tiết, khảo sát 4 mốc tần số và tổng hợp các lỗi thực tế đã khắc phục.

## 6.1. Layout Optimization Strategy & 5-Stage P&R Flow

### 6.1.1. Layout Optimization Strategy

Song song với tối ưu RTL, quy trình thực thi vật lý trên `Cadence Innovus` áp dụng 6 chiến lược tối ưu layout nhằm nén diện tích Die về dưới `7000 µm²` mà vẫn bảo toàn `0` DRC và biên timing an toàn:
1. **Đóng gói mật độ cao (`Core Utilization = 85%`, lề vòng nguồn `2,0 µm`):** Giữ diện tích Core/Die gọn tối đa trong khi vẫn chừa đủ hành lang cho vòng nguồn `VDD`/`VSS` không gây nghẽn định tuyến.
2. **Định hướng chân I/O theo luồng dữ liệu (`LEFT` inputs, `RIGHT` outputs trên `met3`):** Đặt toàn bộ 19 chân vào ở cạnh trái và 9 chân ra ở cạnh phải theo chiều xử lý từ `fsm_controller` qua `min_selector`, giúp dây dẫn thẳng và ngắn nhất.
3. **Thiết kế lưới nguồn gọn chống xung đột via:** Đặt khoảng cách vòng nguồn `offset = 0,55 µm` và chiều rộng `0,50 µm` (`met3` ngang / `met4` dọc) kèm thanh nguồn dọc cách `35 µm` vừa đảm bảo cấp dòng đủ vừa không chạm vào lưới follow-pin hay chân via.
4. **Cân bằng cây xung nhịp chặt (`target_skew = 0,15 ns`, `target_max_trans = 0,30 ns`):** Chỉ cho phép dùng các cell chuẩn `CLKBUFX*`/`CLKINVX*` để giảm công suất động trên nhánh clock và tránh sửa Hold quá đà.
5. **Đi dây dẫn hướng timing và xuyên âm (`routeWithTimingDriven`, `routeWithSiDriven`):** Tự động né ghép tụ ký sinh trên đường găng.
6. **Tối ưu biến thiên chip (`onChipVariation`) và vá DRC tự động sau filler (`ecoRoute -fix_drc`):** Đảm bảo không phát sinh lỗi hình học khi chèn `FILL1..FILL64`.

Quy trình Place & Route cho bản Tối ưu được thực hiện tuần tự qua 5 giai đoạn trên `Cadence Innovus 21.19`.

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

* **Giải thích từng câu lệnh:** `setMultiCpuUsage` kích hoạt chạy song song 8 nhân; khối `init_*` và `init_design` nạp netlist tổng hợp, thư viện hình học `.lef`, cấu hình góc `mmmc.view` và gắn tên lưới nguồn `VDD`/`VSS`; `setDesignMode -process 130` cấu hình luật thiết kế nút `130 nm`; `floorPlan` tạo lõi hình vuông tỷ lệ `1.0`, mật độ sử dụng `85%` và chừa lề `2,0 µm` bốn phía cho vòng nguồn; hai lệnh `editPin` sắp đều 19 chân đầu vào bên trái (bước `3,2 µm`) và 9 chân đầu ra bên phải (bước `6,0 µm`) trên lớp `met3`, khóa chặt vị trí vào lưới track (`-snap TRACK -fixedPin 1`). Kết quả Floorplan và phân bố chân được thể hiện ở Hình 6.1.

![Floorplan và bố trí chân I/O trên Cadence Innovus](../diagrams_v4/fig_5_6_floorplan.png)

**Hình 6.1.** Sơ đồ Floorplan và phân bố chân I/O (19 trái, 9 phải) trên Cadence Innovus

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

* **Giải thích từng câu lệnh:** `globalNetConnect` liên kết logic toàn bộ chân `VDD`/`VSS` và hằng mức cao/thấp của mọi standard cell vào lưới nguồn; `addRing` tạo vòng nguồn khép kín quanh lõi (`met3` ngang, `met4` dọc, rộng `0,5 µm`, khe hở `0,35 µm`, cách lõi `0,55 µm` để bảo toàn khoảng cách an toàn với pad via2); `addStripe` bổ sung hai cột thanh nguồn `met4` thẳng đứng (bước `35 µm`, bắt đầu tại `15 µm`) nối thẳng tới vòng nguồn nhờ `-extend_to_closest_target ring`; `sroute` nối các đường ray nguồn hàng ngang `met1` (`follow-pin`) của các dãy cell tới vòng/thanh nguồn, cuối cùng `editTrim -all` cắt gọn các đoạn dây thừa (Hình 6.2).

![Mạng lưới Power Ring và Power Stripes trên Cadence Innovus](../diagrams_v4/fig_5_7_power_grid.png)

**Hình 6.2.** Mạng lưới Power Ring, Power Stripes và đường ray follow-pin trên Cadence Innovus

### 6.1.4. Placement & Pre-CTS Optimization

```tcl
setPlaceMode -fp false
place_opt_design
```

* **Giải thích từng câu lệnh:** `setPlaceMode -fp false` chuyển bộ đặt cell sang chế độ chuẩn sau khi đã chốt mặt bằng; `place_opt_design` tự động đặt toàn bộ các standard cell vào các hàng `CoreSite` hợp lệ, tối ưu chiều dài dây nối, kiểm soát tắc nghẽn và chạy đợt tối ưu thời gian tiền cây xung nhịp (*Pre-CTS*, lúc này `clk` vẫn ở chế độ lý tưởng). Kết quả đặt cell được minh họa trong Hình 6.3.

![Kết quả đặt standard cell sau Placement trên Cadence Innovus](../diagrams_v4/fig_5_8_placement.png)

**Hình 6.3.** Kết quả đặt standard cell sau bước Placement trên Cadence Innovus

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

* **Giải thích từng câu lệnh:** Các lệnh `set_ccopt_property` giới hạn bộ tổng hợp cây xung nhịp (`CCOpt`) chỉ sử dụng các cell cân bằng độ dốc xung `CLKBUFX*`/`CLKINVX*`, đặt ngưỡng độ dốc tối đa `0,30 ns` và độ lệch tối đa `0,15 ns`; `ccopt_design` dựng cây phân phối `clk` tới cả 57 Flip-Flop với độ trễ cân bằng và chuyển sang mô hình propagated clock thực tế; hai lệnh `optDesign -postCTS` và `-postCTS -hold` khắc phục các đường dẫn phát sinh sai lệch Setup/Hold do clock skew và clock latency thực tế.

Bố cục cây xung nhịp thực tế sau khi tổng hợp (`2 × CLKBUFX8` cấp đều tới `57` chân `CK`) được hiển thị nổi bật trong Hình 6.4.

![Cây xung nhịp Clock Tree Synthesis trên Cadence Innovus](../diagrams_v4/fig_5_9_cts.png)

**Hình 6.4.** Cấu trúc cây xung nhịp sau CTS trên Cadence Innovus

Bảng 6.1 tổng hợp so sánh chi tiết các thông số đo thực nghiệm ngay trước bước CTS (`Pre-CTS`) và ngay sau bước CTS (`Post-CTS`).

**Bảng 6.1.** Bảng so sánh chi tiết Trước và Sau Clock Tree Synthesis (Pre-CTS vs Post-CTS, 200 MHz)

| Thông số (Vectorless) | Pre-CTS (`place_opt_design`) | Post-CTS (`ccopt` + `optDesign`) | Mức thay đổi / Nhận xét |
|---|---:|---:|---|
| Số lượng cell (`Instances`) | `351` | `353` | `+2` cell (thêm `2` buffer `CLKBUFX8` cho cây clock) |
| Diện tích standard cell ($\mu\text{m}^2$) | `5313,276` | `5351,364` | `+38,088` (`+0,72%`), gồm `41,897 µm²` phần cây clock |
| Cấu trúc cây xung nhịp (`57` sinks) | Lý tưởng | `1` tầng đệm (`2 × CLKBUFX8`) | Độ sâu tối đa = `1` |
| Độ lệch xung nhịp `Clock Skew` (`SS / TT / FF`) | `0,000 ns` *(ideal)* | **`0,004 / 0,003 / 0,002 ns`** | Siêu nhỏ, tốt hơn `37,5×` so với ngưỡng `0,150 ns` |
| Độ trễ xung nhịp `Clock Latency` (`SS` Min/Max) | `0,000 ns` *(ideal)* | **`0,198 / 0,202 ns`** (TB `0,200 ns`) | Tại `TT`: `0,124/0,127 ns`; tại `FF`: `0,088/0,090 ns` |
| Setup Slack (`view_ss`) | `+0,639 ns` | **`+0,800 ns`** | `+0,161 ns` (`+25,2%` nhờ tối ưu post-CTS) |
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

* **Giải thích từng câu lệnh:** Hai lệnh `setNanoRouteMode` kích hoạt bộ đi dây NanoRoute ưu tiên giảm trễ đường găng và tránh nhiễu xuyên âm điện dung giữa các dây song song; `routeDesign -globalDetail` chạy cả định tuyến toàn cục lẫn định tuyến chi tiết trên `5` lớp kim loại `met1..met5`; `setAnalysisMode -analysisType onChipVariation` bật phân tích sai khác trên chip cho cặp `optDesign -postRoute` tối ưu lại Setup/Hold theo ký sinh RC thực; `addFiller` lấp đầy các khoảng trống trên dãy `CoreSite` bằng `85` cell đệm (`FILL1..FILL64`) giúp liên tục giếng N-well và đường nguồn; `ecoRoute -fix_drc` tự động chỉnh sửa dây tín hiệu tránh chạm vào cell vừa chèn; cuối cùng xuất cơ sở dữ liệu `.enc`, netlist cổng sau P&R `.v`, tệp trễ `SDF` và tệp mặt nạ `GDSII`. Hình 6.5 cho thấy ảnh layout hoàn chỉnh cuối cùng.

![Ảnh Layout hoàn chỉnh cuối cùng trên Cadence Innovus](../diagrams_v4/fig_5_10_final_layout.png)

**Hình 6.5.** Ảnh Layout hoàn chỉnh sau Routing và chèn Filler (GDSII View) trên Cadence Innovus

## 6.2. Physical Verification & Post-Layout Simulation

### 6.2.1. Physical Verification

Khâu kiểm tra vật lý sử dụng hai lệnh chuẩn của `Cadence Innovus`:
* `verify_drc`: Kiểm tra toàn bộ quy tắc khoảng cách kim loại, độ rộng đường dây, kích thước via và mật độ lớp trên công nghệ `SkyWater 130nm` — kết quả ghi nhận **`0` vi phạm DRC** (*No DRC violations were found*).
* `verifyConnectivity -type all`: Kiểm tra hở mạch (`open`), ngắn mạch (`short`), chân lơ lửng hay sai nối lưới `VDD`/`VSS` cho toàn bộ 453 net — kết quả **`0` lỗi, `0` cảnh báo**. *(Phạm vi thực thi dừng ở mức lõi standard cell bằng Innovus; kiểm tra LVS mức transistor từ GDSII chiết xuất bằng công cụ độc lập được ghi nhận vào phần hướng phát triển).*

### 6.2.2. Post-Layout SDF Gate-Level Simulation

Để bảo đảm netlist hậu layout kèm đầy đủ trễ thực tế của standard cell và dây nối kim loại hoạt động chính xác ở tần số `200 MHz`, testbench hậu layout được chạy trên **`Cadence Xcelium 24.09` (`xrun`)** với tệp trễ `viterbi_top_pnr.sdf` chú thích ở góc chậm nhất (`MAXIMUM`, `$sdf_annotate` tại chu kỳ xung nhịp `5,0 ns`). Kết quả kiểm chứng được tổng hợp trong Bảng 6.2 và minh họa trong Hình 6.6: toàn bộ **`35.075 / 35.075` ca kiểm thử đạt `PASS` (`0 FAIL`)**, đồng thời quá trình chạy trên 256 khung sạch tạo ra tệp hoạt động chuyển mạch thực `VCD` (`gls_activity.vcd`) cung cấp trực tiếp cho bước tính công suất hậu layout.

**Bảng 6.2.** Tổng hợp kết quả Physical Verification và Post-Layout SDF GLS (200 MHz)

| Hạng mục Sign-off | Công cụ / Điều kiện | Kết quả thực tế | Kết luận |
|---|---|---|---|
| Kiểm tra quy tắc hình học (`DRC`) | Innovus `verify_drc` | `0` vi phạm | **`PASSED`** |
| Kiểm tra liên thông mạng (`Connectivity`) | Innovus `verifyConnectivity -type all` | `0` lỗi, `0` cảnh báo | **`PASSED`** |
| Mô phỏng hậu Layout (`SDF GLS` — Clean) | Cadence Xcelium `24.09` (`MAXIMUM`, `200 MHz`) | `256 / 256 PASS` | **`PASSED`** |
| Mô phỏng hậu Layout (`SDF GLS` — Error 1–2b) | Cadence Xcelium `24.09` (`MAXIMUM`, `200 MHz`) | `34.816 / 34.816 PASS` | **`PASSED`** |
| Mô phỏng hậu Layout (`SDF GLS` — Corner/Tie) | Reset, `viterbi_enable = 1` liên tục, `II = 11`, `16'hFFFF` | `3 / 3 PASS` | **`PASSED`** |

![Transcript mô phỏng hậu Layout kèm SDF trên Cadence Xcelium 24.09](../diagrams_v4/fig_5_11_xcelium_gls.png)

**Hình 6.6.** Kết quả chạy mô phỏng hậu Layout kèm SDF (35.075/35.075 PASS) trên Cadence Xcelium 24.09

## 6.3. Post-Layout PPA Evaluation & Comparisons

### 6.3.1. Post-Layout Top & Submodule PPA

Kết quả đánh giá `PPA` hậu layout hoàn chỉnh của bản Tối ưu ở tần số Sign-off **`200 MHz`** (sử dụng đầy đủ các loại công suất `Internal`, `Switching`, `Leakage`, `Total` và phân rã theo nhóm `Sequential`, `Combinational`, `Clock` cùng dữ liệu `VCD` từ Xcelium) được tổng hợp trong Bảng 6.3 và trực quan hóa qua Hình 6.7.

**Bảng 6.3.** Tổng hợp kết quả PPA hậu layout khối Top của bản Tối ưu (200 MHz)

| Nhóm chỉ tiêu | Thông số chi tiết | Giá trị đo được | Ngưỡng mục tiêu |
|---|---|---:|:---:|
| **Diện tích & Dây nối** | Tổng số cell (`Active` + `Filler`) | `438` (`353` active + `85` filler) | — |
| | Diện tích Standard Cell (`Active`) | `5351,364 µm²` | — |
| | Diện tích Lõi (`Core Area` / `Pure Gate Density`) | `6067,418 µm²` (`88,20%`) | — |
| | **Diện tích Chip (`Chip / Die Area`)** | **`6805,902 µm²`** | **$\le 7000\ \mu\text{m}^2$** ✅ |
| | Tổng chiều dài dây kim loại (`5` lớp `met1..met5`) | `8442,955 µm` | — |
| **Thời gian tĩnh (`STA`)** | Setup Slack Worst-case (`view_ss`, `u_fsm_state[0]/QN -> output_data[4]`) | **`+0,950 ns`** (`Arr 3,400`, `Req 4,350 ns`) | $> 0\text{ ns}$ ✅ |
| | Hold Slack Worst-case (`view_ff`, `u_fsm_state[1]/Q -> u_fsm_state[0]/D`) | **`+0,078 ns`** (`Arr 0,228`, `Req 0,150 ns`) | $> 0\text{ ns}$ ✅ |
| **Công suất (`VCD TT` — Chính)** | `Internal` / `Switching` / `Leakage` | `0,8251` (`62,07%`) / `0,5040` (`37,91%`) / `0,00021 mW` (`0,02%`) | — |
| *(góc danh định `1,80V/25°C`)* | Phân rã nhóm `Seq` / `Comb` / `Clock` | `0,6777` (`50,98%`) / `0,4784` (`35,99%`) / `0,1732 mW` (`13,03%`) | — |
| | **Tổng công suất (`VCD TT Total Power`)** | **`1,3293 mW`** | **$\le 1{,}50\text{ mW}$** ✅ |
| **Công suất đa góc PVT** | `VCD SS` (`1,62V/125°C`) / `VCD FF` (`1,98V/0°C`) | `1,0225 mW` / `1,5674 mW` | — |
| | `Vectorless SS` / `Vectorless TT` | `0,9356 mW` / `1,2584 mW` | — |

Bảng 6.4 trình bày phân rã diện tích và công suất VCD hậu layout của cả 5 khối con từ lượt chạy giữ phân cấp trên `Cadence Innovus` (`0` vi phạm DRC/Connectivity, `35.075/35.075` SDF GLS, chú thích hoạt động VCD đạt `459/459 = 100%` net).

**Bảng 6.4.** Thống kê PPA hậu layout phân rã theo 5 Submodule (lượt giữ phân cấp, 200 MHz)

| Khối con (`Instance`) | Post-Route Insts | Post-Route Area ($\mu\text{m}^2$) | VCD `view_ss` (mW / %) | VCD `view_tt` Internal (mW) | VCD `view_tt` Switching (mW) | VCD `view_tt` Total (mW / %) |
|---|---:|---:|---:|---:|---:|---:|
| `u_acsu` (`acsu`) | 113 | `1685,394` | `0,3473` (`32,16%`) | `0,2514` | `0,1870` | **`0,4385` (`31,39%`)** |
| `u_smu` (`smu_re`) | 94 | `1653,019` | `0,2772` (`25,66%`) | `0,2799` | `0,0934` | **`0,3734` (`26,73%`)** |
| `u_fsm` (`fsm_controller`) | 72 | `1359,742` | `0,2277` (`21,09%`) | `0,2466` | `0,0605` | **`0,3071` (`21,99%`)** |
| `u_min_sel` (`min_selector`) | 65 | `609,408` | `0,0641` (`5,93%`) | `0,0282` | `0,0485` | **`0,0767` (`5,49%`)** |
| `u_bmu` (`bmu`) | 7 | `60,941` | `0,0150` (`1,39%`) | `0,0055` | `0,0126` | **`0,0181` (`1,30%`)** |
| **Tổng Top phân cấp** *(gồm clock buffers & output gating)* | **366** | **5537,995** *(Die `7008,83`)* | **1,0801 (`100%`)** | **0,8623** | **0,5343** | **1,3969 (`100%`)** |

![Biểu đồ STA và phân rã công suất đa góc hậu Layout](../diagrams_v4/fig_5_12_sta_power.png)

**Hình 6.7.** Biên thời gian STA qua các giai đoạn và phân rã công suất hậu Layout qua các góc PVT

### 6.3.2. Pre-Layout vs. Post-Layout Comparison

Để đảm bảo so sánh chính xác tác động vật lý giữa tiền layout (`Genus`) và hậu layout (`Innovus`) trên cùng hệ quy chiếu, Bảng 6.5 đối chiếu trước hết ở **cùng góc chậm `SS` chế độ vectorless**, sau đó đối chiếu với các giá trị có gán dữ liệu hoạt động `VCD` thực tế.

**Bảng 6.5.** So sánh trực tiếp Trước Layout (Genus) và Sau Layout (Innovus) của bản Tối ưu (200 MHz)

| Chỉ tiêu so sánh | Trước Layout (`Genus`, `SS`) | Sau Layout (`Innovus`, `SS` Vectorless) | Chênh lệch (`%`) | Ghi nhận với `VCD` thực tế (`TT` / `SS`) |
|---|---:|---:|---:|---|
| Tổng số cell sử dụng | `329` (`57` FF + `272` Comb) | `353` active *(+ `85` filler)* | **`+24` (`+7,29%`)** | Không đổi số cell |
| Diện tích standard cell ($\mu\text{m}^2$) | `5141,880` | `5351,364` *(Die `6805,902`)* | **`+209,48` (`+4,07%`)** | Không đổi diện tích |
| Setup Slack (`view_ss`) | `+0,6747 ns` | **`+0,9500 ns`** | **`+0,2753 ns` (`+40,80%`)** | `0` vi phạm (`Hold FF +0,078 ns`) |
| `Internal Power` (góc `SS`) | `0,7028 mW` | `0,5650 mW` | `-0,1378 mW` (`-19,61%`) | `VCD SS: 0,6092` / `VCD TT: 0,8251 mW` |
| `Switching Power` (góc `SS`) | `0,4898 mW` | `0,3699 mW` | `-0,1199 mW` (`-24,48%`) | `VCD SS: 0,4126` / `VCD TT: 0,5040 mW` |
| `Leakage Power` (góc `SS`) | `0,00065 mW` | `0,00070 mW` | `+0,00005 mW` (`+8,00%`) | `VCD SS: 0,00066` / `VCD TT: 0,00021 mW` |
| **Tổng Công suất (`Total Power`)** | **`1,1932 mW`** | **`0,9356 mW`** | **`-0,2576 mW` (`-21,59%`)** | **`VCD SS: 1,0225` / `VCD TT: 1,3293 mW`** |

**Giải thích nguyên nhân các biến động (%) sau Layout:**
* **Số cell active tăng `+7,29%` (`+24` cell) và diện tích active tăng `+4,07%`:** Phát sinh từ việc `Innovus` chèn thêm `2` buffer cây xung nhịp `CLKBUFX8` (ở bước CTS như đã phân tích ở Mục 6.1.5) và chèn/thay kích thước các cell đệm (`BUFX2`, `INVX2`) trong quá trình tối ưu đường dài và chống nhiễu xuyên âm sau định tuyến. Tổng diện tích Die đạt `6805,902 µm²` bao gồm cả `85` filler và hành lang vòng nguồn `2,0 µm`.
* **Setup Slack cải thiện `+40,80%` (`+0,675 ns` → `+0,950 ns`):** Khi tổng hợp tiền layout, `Genus` phải sử dụng mô hình tải dây bảo thủ (`wire-load` / PLE ước lượng). Sau khi đi dây thực tế trên thiết kế gọn chỉ rộng ~`82 µm`, điện dung dây thực (`RCDB`) trên đường găng `u_fsm_state[0] -> output_data[4]` nhỏ hơn nhiều so với dự báo bảo thủ và được cân chỉnh thêm trong bước `optDesign -postRoute`.
* **Công suất vectorless cùng góc `SS` giảm `-21,59%` (`1,1932` → `0,9356 mW`), sau đó tăng `+9,29%` khi gán `VCD` (`0,9356` → `1,0225 mW` ở `SS`) và đạt `1,3293 mW` ở `TT`:** Sự sụt giảm ở so sánh chéo công cụ xuất phát từ việc `Genus` ước lượng điện dung dây cao và áp hệ số chuyển mạch mặc định lớn hơn mức trích xuất thực từ `RCDB` của `Innovus` (cần phân biệt rạch ròi với ảnh hưởng riêng của cây xung nhịp đã được cô lập trên cùng `Innovus` ở Mục 6.1.5: CTS làm công suất tăng thêm `+16,44%` tại `SS` và `+17,97%` tại `TT`). Khi thay giả định vectorless bằng chuyển mạch thực tế `VCD` từ Xcelium (nơi dữ liệu dịch liên tục qua từng chu kỳ giải mã), công suất chuyển mạch thực tế nhích lên tương ứng để cho con số sign-off trung thực là **`1,3293 mW`** tại góc `TT`.

### 6.3.3. Baseline vs. Optimized PPA Comparison

Bảng 6.6 tổng kết đầy đủ hiệu quả của vòng lặp tối ưu kiến trúc từ **Baseline** sang **bản Tối ưu** ở cùng mốc `200 MHz` trên công nghệ `SkyWater 130nm`.

**Bảng 6.6.** So sánh toàn diện PPA giữa Baseline và bản Tối ưu (200 MHz)

| Thông số đánh giá | Kiến trúc Baseline | Bản Tối ưu | Mức cải thiện (`%`) |
|---|---:|---:|---:|
| Số bit thanh ghi khai báo `RTL` | `73` bit | `57` bit | **`-16` bit (`-21,92%`)** |
| Số cell tổng hợp (Genus Leaf / FF) | `423` (`67` FF) | `329` (`57` FF) | **`-94` cells (`-22,22%`) / `-10` FF (`-14,93%`)** |
| Diện tích Cell tổng hợp (`Genus`) | `6356,887 µm²` | `5141,880 µm²` | **`-1215,01 µm²` (`-19,11%`)** |
| Setup Slack tổng hợp (`Genus view_ss`) | `+5,9 ps` | `+674,7 ps` | **`+668,8 ps`** *(tăng `114×`)* |
| Active Cells / Active Area (`Innovus`) | `445` / `6583,511 µm²` | `353` / `5351,364 µm²` | **`-92` cells / `-18,72%`** |
| `Core Area` ($\mu\text{m}^2$) | `7503,336` ❌ | `6067,418` ✅ | **`-1435,92 µm²` (`-19,14%`)** |
| **`Chip / Die Area` ($\le 7000\ \mu\text{m}^2$)** | **`8322,228` ❌** | **`6805,902` ✅** | **`-1516,33 µm²` (`-18,22%`)** |
| Tổng chiều dài dây (`Wirelength`) | `10383,46 µm` | `8442,96 µm` | **`-1940,50 µm` (`-18,69%`)** |
| Setup Slack (`view_ss`) / Hold (`view_ff`) | `+0,073 ns` / `+0,084 ns` | **`+0,950 ns`** / `+0,078 ns` | Setup **`+0,877 ns`** |
| `VCD Power` góc `SS` (`1,62V/125°C`) | `1,2715 mW` | **`1,0225 mW`** | **`-0,2490 mW` (`-19,58%`)** |
| **`VCD Power` góc `TT` ($\le 1{,}50\text{ mW}$)** | **`1,6167 mW` ❌** | **`1,3293 mW` ✅** | **`-0,2874 mW` (`-17,78%`)** |
| `VCD Power` góc `FF` (`1,98V/0°C`) | `1,8903 mW` | **`1,5674 mW`** | **`-0,3229 mW` (`-17,08%`)** |

## 6.4. Frequency Sweep Analysis & Design Debugging

Để xác định giới hạn tốc độ cực đại và điểm cân bằng tốt nhất cho bản Tối ưu, nhóm thực hiện quét 4 mức tần số từ `200 MHz` tới `266 MHz` trên cùng mã `RTL` và quy trình Genus/Innovus (Bảng 6.7 và Hình 6.8).

**Bảng 6.7.** Khảo sát đánh đổi PPA trên bản Tối ưu qua 4 mức tần số xung nhịp

| Tần số (Chu kỳ $T_{\text{clk}}$) | Active Cells | StdCell Area ($\mu\text{m}^2$) | Core Area ($\mu\text{m}^2$) | Chip / Die Area ($\mu\text{m}^2$) | Wire Length ($\mu\text{m}$) | Setup SS (ns) | Hold FF (ns) | VCD TT (mW) | VCD SS (mW) | VCD FF (mW) | DRC / Conn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **`200,0 MHz` (`5,00 ns`)*** | `353` | `5351,36` | `6067,42` | **`6805,90` ✅** | `8442,96` | **`+0,950`** | `+0,078` | **`1,329` ✅** | `1,023` | `1,567` | `0 / 0` |
| `225,2 MHz` (`4,44 ns`) | `349` | `5366,60` | `6135,98` | `6878,69` ✅ | `8292,73` | `+0,139` | `+0,078` | `1,516` ❌ | `1,164` | `1,786` | `0 / 0` |
| `250,0 MHz` (`4,00 ns`) | `361` | `5410,40` | `6204,54` | `6951,48` ✅ | `8505,68` | `+0,207` | `+0,086` | `1,731` ❌ | `1,336` | `2,030` | `0 / 0` |
| `266,0 MHz` (`3,76 ns`) | `386` | `5661,78` | `6259,76` | `7008,83` ❌ | `9635,64` | `+0,025` | `+0,111` | `1,957` ❌ | `1,550` | `2,281` | `0 / 0` |

*\*Mốc `200,0 MHz` là điểm Sign-off chính được chọn vì đạt đồng thời cả 3 chỉ tiêu PPA ($\ge 200\text{ MHz}$, $\text{Die} \le 7000\ \mu\text{m}^2$, $\text{VCD TT Power} \le 1{,}50\text{ mW}$); mốc `266,0 MHz` là trần tốc độ cực đại sạch timing (`Setup +0,025 ns`).*

![Biểu đồ khảo sát PPA theo 4 mức tần số trên bản Tối ưu](../diagrams_v4/fig_5_13_ppa_sweep.png)

**Hình 6.8.** Biểu đồ đánh đổi Setup/Hold Slack, Diện tích Core/Die và Công suất VCD theo 4 mức tần số

**Phân tích các lỗi thực tế gặp phải và hướng khắc phục trong quá trình thực hiện:**
1. **Lỗi DRC tiếp xúc giữa vòng nguồn `VDD` và lưới `follow-pin` / filler:** Ở các lượt chạy P&R đầu tiên với khoảng đệm mặc định nhỏ, chân pad `via2` trên hàng `follow-pin` sát mép trên/dưới lõi va chạm với vòng nguồn `met3`, và bước chèn `FILL1..FILL64` làm hẹp khe hở kim loại với dây tín hiệu. *Khắc phục:* Tăng khoảng đệm `addRing` lên `offset = 0,55 µm` và bổ sung lệnh `ecoRoute -fix_drc` ngay sau `addFiller`, triệt tiêu hoàn toàn vi phạm về `0`.
2. **Nút thắt vượt ngân sách diện tích và công suất của kiến trúc Baseline:** Như chứng minh ở Bảng 5.2 và Bảng 6.6, Baseline bị dư `16` bit thanh ghi và không có `Output Gating`, dẫn đến Die Area (`8322,23 µm²`) và VCD TT Power (`1,617 mW`) đều vượt ngưỡng đề bài. *Khắc phục:* Tối ưu sang bản `57` Flip-Flop với `Output Gating` giúp giảm đồng thời `-18,22%` diện tích và `-17,78%` công suất.
3. **Rủi ro biên Hold góc nhanh và đường găng đầu ra `output_data`:** Đường tổ hợp từ `u_fsm_state_reg[0]` đi qua cây so sánh chọn đầu ra có nguy cơ thắt cổ chai ở dải tần $\ge 250\text{ MHz}$, còn nhánh chuyển `u_fsm_state_reg[1] -> u_fsm_state_reg[0]` ở góc `FF` rất ngắn. *Khắc phục:* Cấu trúc `min_selector` 1 tầng song song giúp tăng Setup Slack thêm `+0,877 ns`, kết hợp bật phân tích `OCV` và `optDesign -postRoute -hold` giữ Hold Slack dương ổn định (`+0,078 ns`).
4. **Nhánh chết và ca biên trong Code Coverage 100%:** Ở các lần đo đầu trên `QuestaSim`, chuyển trạng thái `ST_LOAD -> ST_IDLE` khi reset bất đồng bộ giữa pha nạp khung và nhánh `default:` thừa trong `case (state)` (vốn đã phủ đủ 4 giá trị 2 bit `2'b00..2'b11`) gây rớt Branch/FSM coverage xuống dưới 100%. *Khắc phục:* Bổ sung ca kiểm thử reset bất đồng bộ ngay tại chu kỳ `ST_LOAD` (`Corner 5`) và viết logic tổ hợp không tạo nhánh `default:` chết sau khi đã gán mặc định ở đầu khối `always @(*)`.
