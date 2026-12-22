# 6. PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION

Chương 6 trình bày quy trình thiết kế vật lý phân cấp 5 khối macro (*Top-Down Hierarchical Partitioning*) [8] trên Cadence Innovus 21.19 (SkyWater 130nm) từ netlist giữ phân cấp `viterbi_top_syn_hier.v` (340 cell, Chương 5), kèm kiểm tra DRC/Connectivity, mô phỏng sau layout với trễ SDF trên Cadence Xcelium 24.09, đánh giá PPA và 3 vấn đề vật lý đã khắc phục.

## 6.1. Hierarchical 5-Macro Physical Design Flow

Lưu đồ tổng quan 6 bước của quy trình thiết kế vật lý 5 khối macro từ netlist giữ phân cấp đến xuất tệp layout GDSII được trình bày trong Hình 6.1.

![Lưu đồ quy trình thiết kế vật lý 5 khối macro](../diagrams/fig_6_1_pd_macro_flow.png)

**Hình 6.1.** Lưu đồ quy trình thiết kế vật lý 5 khối macro

### 6.1.1. Layout Strategy, Floorplan & Power Planning

Quá trình thiết kế vật lý áp dụng 5 nguyên tắc cơ bản trên Cadence Innovus để đảm bảo diện tích Die dưới 7000 µm², tách riêng đủ 5 khối macro `.gds`/`.lef` và đạt 0 lỗi DRC:

1. **Khung Die dưới giới hạn 7000 µm²:** Tạo khung `88,78 × 78,66 = 6983,44 µm²` (vùng lõi `85,10 × 74,98 = 6380,80 µm²`, 100 hàng standard cell).
2. **Bố trí chân I/O theo chiều dữ liệu:** Đặt 19 chân vào ở cạnh trái và 9 chân ra ở cạnh phải trên lớp `met3` để rút ngắn đường dây nối từ `fsm_controller` đến `min_selector`.
3. **Mạng lưới nguồn dùng chung cho 5 khối macro:** Dựng vòng nguồn Power Ring (`met3`/`met4`) quanh lõi và các thanh nguồn Power Stripe dọc xuyên qua cả 5 khối không tạo vòng nguồn riêng để tiết kiệm diện tích.
4. **Phân chia 5 khối có khoảng trống đi dây:** Tạo 5 vùng ranh giới (`u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`) và chừa khoảng trống nhỏ giữa các khối để đặt pin biên và đi dây liên khối.
5. **Tổng hợp Clock Tree cho các khối tuần tự:** Cân bằng đường phân phối xung nhịp `clk` bằng cell `CLKBUFX*`/`CLKINVX*` tại tầng top và 3 khối có thanh ghi (`u_fsm`, `u_acsu`, `u_smu`).

Trích đoạn các lệnh chính dùng cho bước khởi tạo, Floorplan, Power Planning và chia 5 khối macro:

```tcl
# Trích đoạn các lệnh chính (không phải toàn bộ script chạy đầy đủ)
init_design
floorPlan -site CoreSite -d 88.64 78.52 2.0 2.0 2.0 2.0
editPin -side LEFT  -layer met3 -pin {clk rstn viterbi_enable input_data[0..15]}
editPin -side RIGHT -layer met3 -pin {output_done output_data[0..7]}
addRing   -nets {VDD VSS} -type core_rings -layer {top met3 bottom met3 left met4 right met4}
addStripe -nets {VDD VSS} -layer met4 -direction vertical
sroute -connect {corePin} -nets {VDD VSS}
createFence u_fsm ... ; createFence u_bmu ... ; createFence u_acsu ...
createFence u_smu ... ; createFence u_min_sel ...
definePartition -hinst $inst -coreSpacing {0.0 0.0 0.0 0.0}
place_design; earlyGlobalRoute; assignPtnPin; checkPinAssignment
partition; savePartition -dir ./asic/macro_flow/PTN
```

* `init_design`, `floorPlan`, `editPin`: nạp netlist `viterbi_top_syn_hier.v`, thư viện `.lef`, cấu hình 3 góc PVT (`SS`, `TT`, `FF`); tạo khung Die và đặt 28 chân I/O.
* `addRing`, `addStripe`, `sroute`: dựng Power Ring, Power Stripes và nối đường nguồn ngang `met1` dùng chung cho cả 5 khối macro.
* `createFence`, `definePartition`, `assignPtnPin`, `partition`: định nghĩa ranh giới 5 khối, gán 182 / 182 pin hợp lệ (0 pin lỗi) và tách thành 6 cơ sở dữ liệu (5 khối con và `viterbi_top`).

Mạng lưới nguồn dùng chung trên 5 khối macro được thể hiện trong Hình 6.2, và sơ đồ floorplan sau lệnh `partition` cùng toàn bộ 182 pin biên và pin I/O được trình bày trong Hình 6.3.

![Mạng lưới nguồn VDD/VSS dùng chung trên 5 khối macro](../diagrams/fig_6_2_macro_power_grid.png)

**Hình 6.2.** Mạng lưới Power Grid dùng chung trên 5 khối macro

![Floorplan 5 khối sau lệnh partition cùng 182 pin trên Innovus](../diagrams/fig_6_3_macro_fp_committed.png)

**Hình 6.3.** Floorplan 5 khối sau lệnh partition cùng 182 pin

### 6.1.2. Submodule Implementation & Macro Deliverables

Năm khối con được triển khai Place & Route riêng từ cơ sở dữ liệu đã tách trong `PTN/`. Trích đoạn các lệnh chính:

```tcl
# Trích đoạn các lệnh chính cho từng khối con
restoreDesign ./asic/macro_flow/PTN/${blk}.enc.dat $blk
place_opt_design
if {$is_seq == 1} { ccopt_design; optDesign -postCTS; optDesign -postCTS -hold }
setNanoRouteMode -quiet -routeTopRoutingLayer 4
routeDesign -globalDetail; optDesign -postRoute
addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -fitGap
ecoRoute -fix_drc
write_lef_abstract $odir/${blk}.lef -stripePin -PGPinLayers {met1 met3 met4}
streamOut $odir/${blk}.gds -libName DesignLib -units 1000 -mode ALL
```

* `place_opt_design` và `ccopt_design`: đặt standard cell và tổng hợp Clock Tree nội khối cho 3 khối tuần tự (`u_fsm`, `u_acsu`, `u_smu`).
* `routeTopRoutingLayer 4`, `routeDesign`: đi dây nội khối tối đa trên lớp `met4`, dành riêng lớp `met5` cho kết nối ở tầng top.
* `addFiller`, `write_lef_abstract`, `streamOut`: chèn cell filler nối liền vùng N-well và xuất từng cặp tệp vật lý `.lef`/`.gds`.

Thông số của 5 khối macro được tổng hợp trong Bảng 6.1; ảnh layout của từng khối được trình bày lần lượt ở Hình 6.4 (`fsm_controller`), Hình 6.5 (`bmu`), Hình 6.6 (`acsu`), Hình 6.7 (`smu_re`) và Hình 6.8 (`min_selector`).

**Bảng 6.1.** Thông số layout và tệp đầu ra của 5 khối macro

| Khối con (Module) | Pin hợp lệ | Diện tích khối ($\mu\text{m}^2$) | Active sau lắp ghép (cell / $\mu\text{m}^2$) | Chiều dài dây ($\mu\text{m}$) | Connectivity | Tệp đầu ra |
|---|---:|---:|---:|---:|:---:|---|
| `u_fsm` (`fsm_controller`) | 24 / 24 | 1493,05 | 75 / 1460,68 | 2420,57 | 0 lỗi | `fsm_controller.{gds,lef}` |
| `u_bmu` (`bmu`) | 10 / 10 | 91,41 | 9 / 72,37 | 66,93 | 0 lỗi | `bmu.{gds,lef}` |
| `u_acsu` (`acsu`) | 28 / 28 | 1816,80 | 123 / 1773,00 | 2721,51 | 0 lỗi | `acsu.{gds,lef}` |
| `u_smu` (`smu_re`) | 40 / 40 | 1816,80 | 96 / 1727,29 | 2900,54 | 0 lỗi | `smu_re.{gds,lef}` |
| `u_min_sel` (`min_selector`) | 52 / 52 | 666,54 | 66 / 634,17 | 1830,95 | 0 lỗi | `min_selector.{gds,lef}` |

Trong lượt kiểm tra riêng trước khi lắp ghép, `bmu` và `min_selector` đạt 0 vi phạm DRC; ba khối có thanh nguồn dọc `VDD`/`VSS` cắt qua biên (`fsm_controller`, `acsu`, `smu_re`) ghi nhận 6 vi phạm *Out Of Die* tại phần dây nguồn vượt quá ranh giới khối. Toàn bộ các vi phạm biên này được xử lý hết sau khi lắp ghép và nối lại đường nguồn ở cấp toàn chip (DRC = 0).

![Layout khối fsm_controller trên Cadence Innovus](../diagrams/fig_6_4_macro_fsm.png)

**Hình 6.4.** Layout khối fsm_controller trên Innovus

![Layout khối bmu trên Cadence Innovus](../diagrams/fig_6_5_macro_bmu.png)

**Hình 6.5.** Layout khối bmu trên Innovus

![Layout khối acsu trên Cadence Innovus](../diagrams/fig_6_6_macro_acsu.png)

**Hình 6.6.** Layout khối acsu trên Innovus

![Layout khối smu_re trên Cadence Innovus](../diagrams/fig_6_7_macro_smu.png)

**Hình 6.7.** Layout khối smu_re trên Innovus

![Layout khối min_selector trên Cadence Innovus](../diagrams/fig_6_8_macro_min_sel.png)

**Hình 6.8.** Layout khối min_selector trên Innovus

### 6.1.3. Top-Level Integration, Chip Assembly & Sign-Off Closure

Tầng top `viterbi_top` (23 cell gồm cụm Output Gating và các buffer Clock Tree) được đi dây kết nối 5 khối macro, sau đó lắp ghép toàn chip bằng `assembleDesign` để kiểm tra DRC, Connectivity, STA và xuất dữ liệu cuối cùng. Trích đoạn các lệnh chính:

```tcl
# Trích đoạn các lệnh chính lắp ghép và hoàn thiện toàn chip
assembleDesign -topDir viterbi_top_pnr.enc.dat -blockDir {fsm bmu acsu smu min_sel}
deleteFiller -prefix FILLER
sroute -connect {corePin} -nets {VDD VSS}
optDesign -postRoute; optDesign -postRoute -hold
addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -fitGap
ecoRoute -fix_drc
verify_drc; verifyConnectivity -type all
write_sdf -ideal_clock_network viterbi_top_macro.sdf
streamOut viterbi_top_macro.gds -libName DesignLib -units 1000 -mode ALL
```

* `assembleDesign`, `sroute`, `optDesign`: ghép 5 khối macro và tầng top thành layout thống nhất, nối liền đường nguồn qua ranh giới khối và tối ưu lại Setup/Hold sau đi dây.
* `addFiller`, `ecoRoute -fix_drc`, `verify_drc`, `write_sdf`, `streamOut`: chèn 106 cell filler (`FILL1..FILL16`), kiểm tra DRC/Connectivity và xuất tệp trễ SDF cùng layout GDSII.

Đường phân bố Clock Tree sau lắp ghép được thể hiện trong Hình 6.9 (từ chân `clk` cạnh trái tới 3 khối tuần tự `u_fsm`, `u_acsu`, `u_smu` với 57 Flip-Flop đích, Clock Network Latency `0,282 ns` ở SS và `0,131 ns` ở FF), và layout tổng thể hoàn chỉnh của `viterbi_top` được trình bày trong Hình 6.10.

![Đường đi Clock Tree sau lắp ghép trên Cadence Innovus](../diagrams/fig_6_9_macro_cts.png)

**Hình 6.9.** Đường phân bố Clock Tree sau lắp ghép trên Innovus

![Layout tổng viterbi_top sau lắp ghép 5 khối macro trên Innovus](../diagrams/fig_6_10_macro_top_assembled.png)

**Hình 6.10.** Layout tổng viterbi_top sau lắp ghép 5 khối macro

## 6.2. Physical Verification & Post-Layout Simulation

### 6.2.1. Physical Verification

Kiểm tra vật lý toàn chip sau lắp ghép trên Cadence Innovus không phát sinh lỗi:

* `verify_drc`: 0 vi phạm quy tắc hình học kim loại/via trên SkyWater 130nm (*No DRC violations were found*).
* `verifyConnectivity -type all`: 0 lỗi và 0 cảnh báo hở/ngắn mạch trên toàn bộ thiết kế (484 signal net và 6 special net `VDD`/`VSS`; *Found no problems or warnings*). *(Kiểm tra thực hiện trong phạm vi standard cell và không thay thế kiểm tra LVS mức transistor từ tệp GDSII).*

### 6.2.2. Post-Layout SDF Gate-Level Simulation

Netlist sau lắp ghép `viterbi_top_macro.v` kèm tệp trễ góc chậm nhất `viterbi_top_macro.sdf` (MAXIMUM, $T_{\text{clk}} = 5{,}0\text{ ns}$) được mô phỏng trên Cadence Xcelium 24.09 (`xrun` với cờ `-define USE_SDF`). Hình 6.11 trình bày waveform thực tế toàn bộ khung mẫu `16'hEF52 -> 8'h9A` trên SimVision (từ `Baseline = 8477,5 ns`). Phóng to tại chu kỳ xuất kết quả `C11` (`Baseline = 8522,5 ns`) trong Hình 6.12 cho thấy `output_done` lên mức `1` sau `0,923 ns` và `output_data` ổn định tại `8'h9A` sau `2,931 ns` kể từ cạnh lên `clk`, sớm hơn `2,069 ns` so với cạnh lấy mẫu kế tiếp. *(Lưu ý: tệp SDF được xuất với mạng clock lý tưởng nên waveform này minh họa độ trễ lan truyền của cổng logic và dây dẫn; độ trễ thực tế của Clock Tree được đánh giá riêng bằng STA).*

![Waveform sau layout khung 16'hEF52 trên SimVision](../diagrams/fig_6_11_gls_wave_full.png)

**Hình 6.11.** Waveform sau layout khung 16'hEF52 trên SimVision

![Phóng to độ trễ SDF tại chu kỳ C11 trên SimVision](../diagrams/fig_6_12_gls_wave_zoom.png)

**Hình 6.12.** Phóng to độ trễ SDF tại chu kỳ C11 trên SimVision

Kết quả kiểm thử hàng loạt trên Cadence Xcelium 24.09 đạt 35075 / 35075 PASS (0 FAIL) như trong Hình 6.13 và Bảng 6.2. *(Netlist mức cổng kiểm tra qua 6 cổng tín hiệu ngoài mà không đọc thanh ghi nội bộ ở 13 chu kỳ `0xEF52`, đồng thời gộp các trường hợp biên thành 3 ca nên tổng là 256 + 34816 + 3 = 35075 khung.)*

![Kết quả mô phỏng mức cổng sau layout kèm SDF trên Cadence Xcelium 24.09](../diagrams/fig_6_13_xcelium_term.png)

**Hình 6.13.** Kết quả mô phỏng sau layout kèm SDF trên Xcelium

**Bảng 6.2.** Tổng hợp kết quả Physical Verification và SDF GLS

| Hạng mục Sign-off | Công cụ / Điều kiện | Kết quả thực tế | Kết luận |
|---|---|---|---|
| Kiểm tra quy tắc hình học (DRC) | Innovus `verify_drc` | 0 vi phạm | **Đạt** |
| Kiểm tra kết nối mạch (Connectivity) | Innovus `verifyConnectivity -type all` | 0 lỗi, 0 cảnh báo | **Đạt** |
| SDF GLS (Clean) | Cadence Xcelium 24.09 (MAXIMUM, 200 MHz) | 256 / 256 PASS | **Đạt** |
| SDF GLS (Error 1–2 bit) | Cadence Xcelium 24.09 (MAXIMUM, 200 MHz) | 34816 / 34816 PASS | **Đạt** |
| SDF GLS (Corner/Tie) | Reset, `viterbi_enable = 1` liên tục, II = 11, `16'hFFFF` | 3 / 3 PASS | **Đạt** |

## 6.3. Post-Layout PPA Evaluation & Comparisons

### 6.3.1. Post-Layout Top & Submodule PPA

Kết quả đánh giá Setup/Hold Slack qua các giai đoạn và phân bổ công suất đa góc PVT sau layout ở mốc 200,0 MHz được minh họa trong Hình 6.14 và thống kê chi tiết trong Bảng 6.3.

![Biểu đồ Setup/Hold Slack và phân bổ công suất đa góc sau layout](../diagrams/fig_6_14_sta_power.png)

**Hình 6.14.** Setup/Hold Slack và phân bổ công suất sau layout

**Bảng 6.3.** Tổng hợp kết quả PPA sau layout của viterbi_top

| Nhóm chỉ tiêu | Thông số chi tiết | Giá trị đo được | Giới hạn mục tiêu |
|---|---|---:|:---:|
| **Diện tích & Dây nối** | Tổng số cell (Active + Filler) | 498 (392 active + 106 filler) | - |
| | Diện tích Standard Cell (Active) | 5945,537 µm² | - |
| | Diện tích Lõi (Core Area / Pure Gate Density) | 6380,798 µm² (93,18%) | - |
| | **Diện tích Chip (Chip / Die Area)** | **6983,435 µm²** | **$\le 7000\ \mu\text{m}^2$ (Đạt)** |
| | Tổng chiều dài dây kim loại (`met1..met5`) | 11427,135 µm | - |
| **Thời gian tĩnh (STA)** | Setup Slack (`view_ss`, `u_acsu/pm_s00_reg[1]/Q -> output_data[6]`) | **+0,148 ns** (Arr 4,202, Req 4,350 ns) | $> 0\text{ ns}$ (Đạt) |
| *(propagated clock)* | Hold Slack (`view_ff`, `u_fsm/state_reg[1]/Q -> u_fsm/state_reg[0]/D`) | **+0,176 ns** (Arr 0,370, Req 0,194 ns) | $> 0\text{ ns}$ (Đạt) |
| **Công suất (VCD TT)** | Internal / Switching / Leakage | 0,8808 (68,24%) / 0,4097 (31,74%) / 0,00024 mW (0,02%) | - |
| *(1,80 V / 25 °C)* | **Tổng công suất (VCD TT Total Power)** | **1,2908 mW** | **$\le 1{,}50\text{ mW}$ (Đạt tại TT)** |
| **Công suất đa góc PVT** | VCD SS (1,62 V / 125 °C) / VCD FF (1,98 V / 0 °C) | 1,0132 mW / 1,5587 mW | - |
| | Vectorless SS / Vectorless TT | 1,0074 mW / 1,3468 mW | - |

Công suất sau layout được ước lượng tại góc danh định TT (1,80 V, 25 °C), tần số 200 MHz, sử dụng dữ liệu chuyển mạch VCD thu từ mô phỏng 256 khung không lỗi (485/485 net được gán hoạt động). Tại góc nhanh FF (1,98 V, 0 °C), tổng công suất đạt 1,5587 mW (vượt giới hạn 1,50 mW khoảng 3,91%).

Phân bổ diện tích active và công suất VCD TT theo từng khối con cùng phần logic tầng top được trình bày trong Bảng 6.4.

**Bảng 6.4.** Thống kê PPA sau layout theo 5 khối macro và tầng top

| Khối con (Module) | Số cell active | Diện tích active ($\mu\text{m}^2$) | Công suất VCD TT (mW) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| `u_smu` (`smu_re`) | 96 | 1727,291 | 0,3866 | 29,95% |
| `u_acsu` (`acsu`) | 123 | 1772,996 | 0,3819 | 29,59% |
| `u_fsm` (`fsm_controller`) | 75 | 1460,675 | 0,3402 | 26,36% |
| `u_min_sel` (`min_selector`) | 66 | 634,165 | 0,0849 | 6,58% |
| `u_bmu` (`bmu`) | 9 | 72,367 | 0,0178 | 1,38% |
| Top-level logic (`viterbi_top`) | 23 | 278,043 | 0,0794 | 6,15% |
| **Tổng toàn chip** | **392** | **5945,537** | **1,2908** | **100,00%** |

Ba khối có thanh ghi (`u_smu`, `u_acsu`, `u_fsm`) chiếm 85,89% tổng công suất và 83,44% diện tích active của toàn chip; khối tổ hợp `u_bmu` chỉ chiếm 1,38% công suất.

### 6.3.2. Pre-Layout vs. Post-Layout Comparison

Bảng 6.5 đối chiếu trước layout (Genus giữ phân cấp) và sau layout (Innovus 5 khối macro) trên cùng góc SS chế độ vectorless.

**Bảng 6.5.** So sánh trước và sau layout của bản Tối ưu tại góc SS

| Thông số | Trước layout (Genus) | Sau layout (Innovus) |
|---|---:|---:|
| Số cell active | 340 | 392 |
| Diện tích cell active ($\mu\text{m}^2$) | 5311,37 | 5945,54 |
| Setup Slack góc SS (ns) | +0,3876 | +0,1480 |
| Công suất SS Vectorless (mW) | 1,2180 | 1,0074 |

Sau layout, số cell và diện tích active tăng do bổ sung các bộ đệm và triển khai Clock Tree; Setup Slack giảm nhưng vẫn dương tại 200 MHz do chịu thêm trễ dây nối và độ trễ Clock Tree thực tế. Công suất ước lượng SS Vectorless có sự chênh lệch do sự khác nhau giữa mô hình dây nối trước và sau layout. Khi sử dụng hoạt động chuyển mạch từ mô phỏng VCD trên 256 khung không lỗi tại góc danh định TT (1,80 V, 25 °C), tổng công suất đạt 1,2908 mW.

## 6.4. Implementation Issues & Solutions

Ba vấn đề thiết kế vật lý gặp phải và hướng khắc phục trong quá trình triển khai:

1. **Vi phạm DRC dây nguồn tại biên khối macro trước lắp ghép:** Khi kiểm tra riêng trước khi lắp ghép, ba khối có thanh nguồn `VDD`/`VSS` cắt qua ranh giới (`fsm_controller`, `acsu`, `smu_re`) ghi nhận 6 vi phạm *Out Of Die*. *Khắc phục:* xóa cell filler tạm sau khi lắp ghép `assembleDesign`, nối lại đường nguồn bằng `sroute`, chèn lại 106 filler và chạy `ecoRoute -fix_drc`, đưa vi phạm DRC toàn chip về 0.
2. **Chèn thừa buffer ở tầng top gây khó đi dây giữa các khối:** Ở lần thử đầu tiên, việc tối ưu timing riêng cho tầng top trước khi lắp ghép làm công cụ chèn quá nhiều buffer vào khoảng trống giữa các khối. *Khắc phục:* giữ tầng top tối giản (23 standard cell gồm Output Gating và buffer Clock Tree), sau đó mới tối ưu timing toàn chip sau bước `assembleDesign`.
3. **Critical path đi qua ranh giới giữa các khối sau đi dây:** Đường truyền `u_acsu/pm_s00_reg[1]/Q -> output_data[6]` đi qua hai ranh giới khối và chịu thêm trễ dây nối cùng Clock Tree thực tế. *Khắc phục:* tối ưu đặt cell, đi dây và chèn các bộ đệm dẫn dòng (`BUFX2`, `BUFX8`) trong bước `optDesign -postRoute`, giúp giữ Setup Slack = +0,148 ns (SS) và Hold Slack = +0,176 ns (FF) tại 200 MHz.
