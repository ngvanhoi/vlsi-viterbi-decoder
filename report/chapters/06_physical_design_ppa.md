# 6. PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION

Để đáp ứng yêu cầu layout tối thiểu 5 khối trong Bảng 1.2, nhóm dùng Top-Down Hierarchical Partitioning [8] trên Cadence Innovus 21.19 (SkyWater 130 nm). Netlist `viterbi_top_syn_hier.v` ở Chương 5 gồm 340 cell và giữ ranh giới của năm khối để triển khai từng macro. Sau khi lắp ghép, nhóm kiểm tra DRC và connectivity, mô phỏng với SDF trên Cadence Xcelium 24.09 và đánh giá PPA.

## 6.1. Floorplanning, Partitioning & Power Planning

### 6.1.1. Hierarchical Layout Strategy & Area Budget

Quy trình tổng quan 6 bước thiết kế vật lý 5 khối macro từ netlist giữ phân cấp đến xuất tệp layout GDSII được trình bày trong Hình 6.1.

![Quy trình thiết kế vật lý 5 khối macro](../diagrams/fig_6_1_pd_macro_flow.png)

**Hình 6.1.** Quy trình thiết kế vật lý 5 khối macro

Theo Hình 6.1, nhóm lập floorplan, bố trí mạng nguồn và gán pin biên. Sau khi đặt và đi dây từng khối, nhóm lắp ghép ở tầng top, kiểm tra kết nối, DRC và timing rồi xuất GDSII, netlist và SDF. Nhóm dùng netlist và SDF để mô phỏng sau layout. Mỗi macro có một cặp tệp `.gds` và `.lef` riêng.

Quá trình thiết kế vật lý áp dụng 5 nguyên tắc cơ bản trên Cadence Innovus:

1. **Giới hạn diện tích Die:** Chọn kích thước lõi và lề sao cho diện tích Die sau căn lưới không vượt 7000 µm².
2. **Bố trí chân I/O theo chiều dữ liệu:** Đặt 19 chân vào ở cạnh trái và 9 chân ra ở cạnh phải trên lớp `met3` để rút ngắn đường dây nối từ `fsm_controller` đến `min_selector`.
3. **Mạng nguồn dùng chung:** Các thanh nguồn dọc Power Stripes trên `met4` nối với đường nguồn ngang trên `met1` qua `sroute` xuyên suốt 5 khối macro.
4. **Phân chia 5 khối có khoảng trống đi dây:** Tạo 5 vùng ranh giới (`u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`) và chừa khoảng trống nhỏ giữa các khối để đặt pin biên và đi dây liên khối.
5. **Tổng hợp Clock Tree cho các khối tuần tự:** Cân bằng đường phân phối xung nhịp `clk` bằng cell `CLKBUFX*`/`CLKINVX*` tại tầng top và 3 khối có thanh ghi (`u_fsm`, `u_acsu`, `u_smu`).

Innovus tự căn kích thước trong lệnh `floorPlan -site CoreSite -d 88.64 78.52 2.0 2.0 2.0 2.0` theo lưới `CoreSite`, đưa lề mỗi biên từ 2,0 µm về 1,84 µm. Kích thước Die sau căn lưới là 88,78 × 78,66 µm (6983,44 µm²), còn Core là 85,10 × 74,98 µm (6380,80 µm²).

### 6.1.2. Macro Floorplanning & Pin Assignment

Trích đoạn lệnh chính dùng để khởi tạo, đặt chân I/O và chia 5 khối macro:

```tcl
init_design
floorPlan -site CoreSite -d 88.64 78.52 2.0 2.0 2.0 2.0
editPin -side LEFT  -layer met3 -pin {clk rstn viterbi_enable input_data[0..15]}
editPin -side RIGHT -layer met3 -pin {output_done output_data[0..7]}
createFence u_fsm ... ; createFence u_bmu ... ; createFence u_acsu ...
createFence u_smu ... ; createFence u_min_sel ...
definePartition -hinst $inst -coreSpacing {0.0 0.0 0.0 0.0}
place_design; earlyGlobalRoute; assignPtnPin; checkPinAssignment
partition; savePartition -dir $partition_dir
```

Lệnh `createFence`, `definePartition` và `assignPtnPin` định nghĩa ranh giới 5 khối và gán hợp lệ 182 / 182 pin (gồm 154 pin biên nội khối và 28 pin I/O, 0 pin lỗi). Lệnh `partition` tách thiết kế thành 6 cơ sở dữ liệu gồm 5 khối và `viterbi_top`. Kết quả floorplan sau lệnh `partition` được thể hiện trong Hình 6.2.

![Floorplan 5 khối sau lệnh partition cùng 182 pin trên Innovus](../diagrams/fig_6_3_macro_fp_committed.png)

**Hình 6.2.** Floorplan 5 khối sau lệnh partition cùng 182 pin

Trên Hình 6.2, `u_fsm` nằm bên trái, gần các chân nhận khung 16 bit. Khối `u_bmu` ở ngay dưới nhận từng cặp `rx_pair` từ `u_fsm` và chuyển bốn BM sang `u_acsu` ở nửa dưới của lõi. Khối `u_smu` nằm ngay trên `u_acsu` để hai khối dùng chung một biên khi truyền bốn bit `surv_dec`.

Dải bên phải dành cho `u_min_sel`, gần chín chân ra. Khối này nhận bốn PM 3 bit từ `u_acsu` và bốn survivor history 8 bit từ `u_smu`. Vị trí sát cả hai khối thuận lợi cho việc bố trí pin của hai nhóm bus. Đường từ thanh ghi PM qua `u_min_sel` đến cổng ra vẫn quyết định Setup Slack ở 200 MHz (mục 6.4.2).

### 6.1.3. Power Planning

Mạng lưới nguồn dùng chung được xây dựng trước bước `partition` bằng hai lệnh chính sau:

```tcl
addStripe -nets {VDD VSS} -layer met4 -direction vertical
sroute -connect {corePin} -nets {VDD VSS}
```

Lệnh `addStripe` tạo các thanh nguồn dọc trên `met4`, còn `sroute` kết nối các đường nguồn ngang trên `met1` với các thanh dọc này. Hình 6.3 minh họa mạng nguồn dùng chung cho cả 5 khối macro.

![Mạng lưới nguồn VDD/VSS dùng chung trên 5 khối macro](../diagrams/fig_6_2_macro_power_grid.png)

**Hình 6.3.** Mạng lưới Power Grid dùng chung trên 5 khối macro

Trên Hình 6.3, các thanh dọc màu vàng trên `met4` và đường ngang màu xanh trên `met1` tạo mạng `VDD`/`VSS` chung xuyên qua 5 khối. Diện tích dây nguồn trên `met4` và `met1` lần lượt là 74,72 µm² và 474,672 µm², còn trên `met3` là 0 µm².

## 6.2. Macro Physical Implementation

### 6.2.1. Standard Cell Placement & Clock Tree Synthesis

Nhóm thực hiện Place & Route riêng cho từng khối từ cơ sở dữ liệu các khối đã phân hoạch. Đoạn lệnh dưới đây minh họa quy trình cho một khối:

```tcl
restoreDesign ${partition_dir}/${blk}.enc.dat $blk
place_opt_design
if {$is_seq == 1} { ccopt_design; optDesign -postCTS; optDesign -postCTS -hold }
setNanoRouteMode -quiet -routeTopRoutingLayer 4
routeDesign -globalDetail; optDesign -postRoute
addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -fitGap
ecoRoute -fix_drc
write_lef_abstract $odir/${blk}.lef -stripePin -PGPinLayers {met1 met3 met4}
streamOut $odir/${blk}.gds -libName DesignLib -units 1000 -mode ALL
```

Để minh họa trực quan quy trình nội khối mà không lặp lại cho cả 5 khối, báo cáo chọn khối `acsu` (nhiều cell active nhất, 123 cell) làm đại diện. Hình 6.4 trình bày phân bố standard cell của `acsu` sau Place & Route (khi ẩn các lớp dây tín hiệu), và Hình 6.5 thể hiện Clock Tree nội khối của `acsu`.

![Phân bố standard cell của khối acsu sau Place & Route](../diagrams/fig_6_acsu_cells_postpnr.png)

**Hình 6.4.** Phân bố standard cell khối acsu sau Place & Route

Trên Hình 6.4, 12 thanh ghi PM (`pm_s00_reg[0..2]`..`pm_s11_reg[0..2]`) xếp dọc sát hai biên trong khi các cell logic ACS phân bố ở phần giữa để rút ngắn kết nối nội khối.

![Clock Tree nội khối của acsu trên Cadence Innovus](../diagrams/fig_6_acsu_cts.png)

**Hình 6.5.** Clock Tree nội khối của acsu trên Innovus

Trên Hình 6.5, đường xung nhịp `clk` đi từ pin cạnh trái qua bộ đệm trung tâm và tỏa sang cả hai cột thanh ghi ở biên trái và biên phải của `acsu`.

### 6.2.2. Routing & Post-Route Optimization

Mỗi khối được giới hạn đi dây nội khối tối đa trên lớp `met4` (`routeTopRoutingLayer 4`), dành riêng lớp `met5` cho kết nối liên khối ở tầng top. Sau đó, bước `optDesign -postRoute` tinh chỉnh timing và `addFiller` chèn cell filler nối liền vùng N-well và đường nguồn liên tục.

Mật độ của từng macro trong mục này và mục 6.2.3 là Placement Density do Innovus ghi nhận khi đi dây từng khối, trước khi lắp ghép. Với `acsu`, mật độ này đạt 97,17%, cao nhất trong 5 khối. Do diện tích hạn chế, nhật ký triển khai ghi nhận hiện tượng nghẽn đi dây trung gian trong lượt Early Global Route và một lượt Global Routing sau đó (`11,36% H` và `0,76% V` trước khi hoàn tất đi dây chi tiết). Quá trình đi dây chi tiết (`routeDesign -globalDetail`) và tối ưu sau đi dây (`optDesign -postRoute`) xử lý xong toàn bộ kết nối với 701 via và đạt 0 lỗi kết nối; tuy nhiên mật độ cao này để lại rất ít dư địa cho việc mở rộng thêm logic bên trong khối.

### 6.2.3. Macro Layout Results & Physical Abstracts

Thông số của 5 khối macro được tổng hợp trong Bảng 6.1; ảnh layout hoàn chỉnh của từng khối được trình bày lần lượt ở Hình 6.6 (`fsm_controller`), Hình 6.7 (`bmu`), Hình 6.8 (`acsu`), Hình 6.9 (`smu_re`) và Hình 6.10 (`min_selector`).

**Bảng 6.1.** Thông số layout của 5 macro

| Khối (Module) | Pin hợp lệ | Diện tích khối ($\mu\text{m}^2$) | Active sau lắp ghép (cell / $\mu\text{m}^2$) | Chiều dài dây ($\mu\text{m}$) | DRC trước lắp ghép | Connectivity | Tệp đầu ra |
|---|---:|---:|---:|---:|---:|:---:|---|
| `u_fsm` (`fsm_controller`) | 24 / 24 | 1493,05 | 75 / 1460,68 | 2420,57 | 6 | 0 lỗi | `fsm_controller.{gds,lef}` |
| `u_bmu` (`bmu`) | 10 / 10 | 91,41 | 9 / 72,37 | 66,93 | 0 | 0 lỗi | `bmu.{gds,lef}` |
| `u_acsu` (`acsu`) | 28 / 28 | 1816,80 | 123 / 1773,00 | 2721,51 | 6 | 0 lỗi | `acsu.{gds,lef}` |
| `u_smu` (`smu_re`) | 40 / 40 | 1816,80 | 96 / 1727,29 | 2900,54 | 6 | 0 lỗi | `smu_re.{gds,lef}` |
| `u_min_sel` (`min_selector`) | 52 / 52 | 666,54 | 66 / 634,17 | 1830,95 | 0 | 0 lỗi | `min_selector.{gds,lef}` |
| **Tổng 5 khối macro** | **154 / 154** | **5884,60** | **369 / 5667,50** | **9940,50** | **18** | **0 lỗi** | 5 cặp tệp |

154 pin khối + 28 pin I/O = 182 pin hợp lệ. Cộng thêm 23 cell tầng top (278,04 µm²), toàn chip có 392 cell active (5945,54 µm²). So với Bảng 5.10, số cell trong 5 khối tăng từ 330 lên 369 sau khi bổ sung buffer CTS, tối ưu timing và tăng khả năng dẫn dòng trong Place & Route.

Trước lắp ghép, `fsm_controller`, `acsu` và `smu_re` ghi nhận 6 vi phạm Out Of Die mỗi khối (tổng cộng 18 vi phạm) do thanh nguồn cắt qua ranh giới khối. Hai khối `bmu` và `min_selector` có 0 vi phạm.

![Layout khối fsm_controller trên Cadence Innovus](../diagrams/fig_6_4_macro_fsm.png)

**Hình 6.6.** Layout khối fsm_controller trên Innovus

Khối tuần tự `fsm_controller` có kích thước 22,54 × 66,24 µm. Với mật độ 95,54%, tổng chiều dài dây nối là 2420,57 µm.

![Layout khối bmu trên Cadence Innovus](../diagrams/fig_6_5_macro_bmu.png)

**Hình 6.7.** Layout khối bmu trên Innovus

Khối tổ hợp `bmu` chỉ chiếm 11,04 × 8,28 µm, có mật độ thấp nhất (79,17%) và 66,93 µm dây nối.

![Layout khối acsu trên Cadence Innovus](../diagrams/fig_6_6_macro_acsu.png)

**Hình 6.8.** Layout khối acsu trên Innovus

Khối `acsu` chứa các thanh ghi PM và logic ACS trong vùng 48,76 × 37,26 µm. Mật độ đạt 97,17% với 2721,51 µm dây nối.

![Layout khối smu_re trên Cadence Innovus](../diagrams/fig_6_7_macro_smu.png)

**Hình 6.9.** Layout khối smu_re trên Innovus

Cùng kích thước 48,76 × 37,26 µm, khối tuần tự `smu_re` có mật độ 95,07%. Tổng chiều dài dây 2900,54 µm lớn nhất trong 5 khối.

![Layout khối min_selector trên Cadence Innovus](../diagrams/fig_6_8_macro_min_sel.png)

**Hình 6.10.** Layout khối min_selector trên Innovus

Khối tổ hợp `min_selector` nằm trong dải 11,50 × 57,96 µm, có mật độ 95,14% và 1830,95 µm dây nối.

## 6.3. Top-Level Integration & Assembly

### 6.3.1. Inter-Macro Routing

Tầng top `viterbi_top` kết nối 5 khối macro cùng 23 standard cell (gồm cụm Output Gating, buffer Clock Tree và buffer tín hiệu liên khối) trên vùng trống quanh các macro trước khi lắp ghép. Hình 6.11 thể hiện đi dây liên khối ở tầng top trước bước `assembleDesign`.

![Đi dây liên khối tầng top trước lắp ghép trên Innovus](../diagrams/fig_6_top_intermacro_route.png)

**Hình 6.11.** Đi dây liên khối tầng top trước lắp ghép trên Innovus

Trên Hình 6.11, 23 standard cell tầng top tập trung ở khoảng trống góc dưới trái (giữa `u_bmu` và `u_acsu`) và góc dưới phải (dưới `u_min_sel`). Các bó dây liên khối chạy dọc theo hành lang ranh giới giữa `u_smu`/`u_acsu` và `u_min_sel` cùng biên ngoài tới 28 chân I/O.

### 6.3.2. Top-Level Optimization & Comparison

Ở lượt triển khai tầng top đầu tiên, việc cho phép công cụ tự tối ưu timing và chèn cell filler sớm tạo ra 31 standard cell active và 55 cell filler trong khoảng trống hẹp giữa các khối. Nhóm điều chỉnh quy trình bằng cách giữ tầng top tối giản, chưa chèn filler sớm và chỉ thực hiện tối ưu timing toàn chip sau bước lắp ghép. Bảng 6.2 đối chiếu hai lượt triển khai tầng top trước lắp ghép.

**Bảng 6.2.** So sánh hai lần triển khai tầng top trước lắp ghép

| Thông số tầng top | Lần triển khai đầu | Sau điều chỉnh tối giản | Thay đổi |
|---|---:|---:|---:|
| Số khối macro | 5 | 5 | 0 |
| Tổng số instance (gồm macro & filler) | 91 | 28 | -63 |
| Số cell filler | 55 | 0 | -55 |
| Standard cell active (loại filler) | 31 | 23 | -8 |
| Diện tích standard cell active ($\mu\text{m}^2$) | 363,740 | 278,042 | -23,56% |
| Tổng số net tầng top | 143 | 135 | -8 |

Cần lưu ý rằng phần lớn chênh lệch tổng số instance (91 xuống 28) đến từ việc tách bỏ 55 cell filler ở lần chạy đầu. Khi loại trừ filler để so sánh công bằng phần logic thực, số standard cell active giảm từ 31 xuống 23 và diện tích giảm 23,56% (363,740 xuống 278,042 µm²).

### 6.3.3. Chip Assembly & Final Layout

Sau khi hoàn tất cả 5 macro và tầng top tối giản, nhóm lắp ghép toàn chip bằng `assembleDesign`, nối lại đường nguồn qua ranh giới khối, tối ưu timing sau đi dây và chèn filler cuối cùng:

```tcl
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

Filler cell nối liền vùng N-well và các đường nguồn. Mật độ active 93,18% chỉ để lại các khe nhỏ nên trong danh sách cho phép, Innovus chỉ chèn 106 filler thuộc nhóm `FILL1..FILL16`. Bước `ecoRoute -fix_drc` xử lý toàn bộ 18 vi phạm biên Out Of Die phát sinh từ 3 khối trước lắp ghép. Hình 6.12 thể hiện Clock Tree toàn chip và Hình 6.13 trình bày layout hoàn chỉnh sau lắp ghép.

![Đường đi Clock Tree sau lắp ghép trên Cadence Innovus](../diagrams/fig_6_9_macro_cts.png)

**Hình 6.12.** Đường phân bố Clock Tree sau lắp ghép trên Innovus

Từ cạnh trái trên Hình 6.12, `clk` tỏa tới `u_fsm`, `u_acsu` và `u_smu`. CTS cân bằng phân phối xung tới 57 FF trong ba khối này, với Clock Network Latency 0,282 ns ở SS và 0,131 ns ở FF. Hai khối tổ hợp `bmu` và `min_selector` không cần CTS.

![Layout tổng viterbi_top sau lắp ghép 5 khối macro trên Innovus](../diagrams/fig_6_10_macro_top_assembled.png)

**Hình 6.13.** Layout tổng viterbi_top sau lắp ghép 5 khối macro

Trong 11427,135 µm dây nối của layout ở Hình 6.13, `met2` chiếm 4828,425 µm (42,25%), `met3` chiếm 3357,025 µm (29,38%), `met4` chiếm 2163,730 µm (18,94%) và `met1` chiếm 845,495 µm (7,40%). Lớp `met5` dành cho liên kết tầng top với 232,460 µm (2,03%).

## 6.4. Physical Verification & Post-Layout Simulation

### 6.4.1. DRC & Connectivity Verification

Kiểm tra vật lý toàn chip sau lắp ghép trên Cadence Innovus không phát sinh lỗi hình học hay kết nối:

```text
# Innovus verify_drc
Command: verify_drc -report macro_drc.rpt
No DRC violations were found

# Innovus verifyConnectivity -type all
Command: verifyConnectivity -type all -error 1000 -warning 50
Begin Summary
    Found no problems or warnings.
End Summary
```

Lệnh `verifyConnectivity` kiểm tra kết nối ở mức standard cell. LVS mức transistor đối chiếu netlist trích xuất từ hình học GDSII với netlist tham chiếu và nằm ngoài phạm vi đồ án.

Các báo cáo đếm net theo phạm vi khác nhau: kiểm tra kết nối xét 484 signal net (và 6 special net `VDD`/`VSS`), báo cáo gán hoạt động VCD ghi nhận 485/485 net, còn thống kê toàn thiết kế gồm 526 net tính cả net nội bộ, nguồn và net đặc biệt.

### 6.4.2. Static Timing Analysis

Phân tích thời gian tĩnh đa góc sau lắp ghép với xung nhịp lan truyền (`propagated clock`) đạt Setup Slack +0,148 ns tại góc chậm SS và Hold Slack +0,176 ns tại góc nhanh FF ở mốc 200 MHz. Với setup, dữ liệu phải đến trước hạn nên Setup Slack bằng Required Time trừ Arrival Time. Với hold, dữ liệu cũ phải được giữ đến hết khoảng thời gian yêu cầu nên Hold Slack bằng Arrival Time trừ Required Time. Ở góc SS, Setup Slack bằng 4,350 − 4,202 = 0,148 ns. Ở góc FF, Hold Slack bằng 0,370 − 0,194 = 0,176 ns.

Hình 6.14 đánh dấu trực tiếp critical path Setup trên layout hoàn chỉnh.

![Critical path Setup góc SS trên layout hoàn chỉnh](../diagrams/fig_6_macro_crit_path.png)

**Hình 6.14.** Critical path Setup góc SS trên layout hoàn chỉnh

Critical path xuất phát từ thanh ghi `u_acsu/pm_s00_reg[1]`, đi qua các buffer liên khối, mạch so sánh và chọn dữ liệu của `u_min_sel`, sau đó qua cổng `CLKAND2X2` của Output Gating đến chân `output_data[6]`. Bảng 6.3 nhóm gọn các tầng logic trên đường truyền này.

**Bảng 6.3.** Phân tích critical path Setup sau layout theo từng đoạn

| Thành phần trên critical path (`view_ss`) | Số phần tử | Độ trễ tích lũy (ns) |
|---|---:|---:|
| Clock Network Latency (propagated) | - | 0,282 |
| Launch FF `DFFRX1` (`u_acsu/pm_s00_reg[1]`) | 1 | 0,773 |
| Buffer liên khối (`acsu`, tầng top, `min_selector`) | 3 | 1,504 |
| Logic tổ hợp trong `min_selector` | 7 | 3,908 |
| Output Gating `CLKAND2X2` (`g106__5526`) | 1 | 4,202 |
| Required Time (5,0 − 0,50 − 0,15) | - | 4,350 |
| **Setup Slack** | - | **+0,148** |

Trích đoạn nguyên bản báo cáo Setup (góc SS) và Hold (góc FF) sau lắp ghép:

```text
# Setup STA (view_ss, propagated clock)
Beginpoint: u_acsu/pm_s00_reg[1]/Q (v) -> Endpoint: output_data[6] (^)
Phase Shift: 5.000 | External Delay: -0.500 | Uncertainty: -0.150
Required Time: 4.350 | Arrival Time: 4.202 | Slack Time: 0.148

# Hold STA (view_ff, propagated clock)
Beginpoint: u_fsm/state_reg[1]/Q (^) -> Endpoint: u_fsm/state_reg[0]/D (v)
Other End Arrival: 0.134 | Hold: 0.010 | Uncertainty: 0.050
Required Time: 0.194 | Arrival Time: 0.370 | Slack Time: 0.176
```

Đối chiếu netlist trước và sau bước tối ưu sau đi dây cho thấy ba buffer trên critical path (`FE_OFC7_pm_s00_1`, `FE_OFC2_pm_s00_1`, `FE_OFC1_pm_s00_1`) đều đã có mặt từ bản netlist vừa lắp ghép. Vì vậy không quy việc chèn ba buffer này cho riêng lệnh `optDesign -postRoute`; kết quả STA cuối xác nhận Setup Slack đạt +0,148 ns tại SS và Hold Slack đạt +0,176 ns tại FF.

Ở 200 MHz, Innovus kiểm tra thêm ba giới hạn điện trên layout đã lắp ghép. Không có vi phạm Max Capacitance hoặc Max Fanout. Tại SS, một net do `u_acsu/pm_s11_reg[2]/Q` lái có 8 chân với thời gian chuyển mức 0,505 ns, vượt giới hạn Max Transition 0,500 ns đúng 5 ps. DRC hình học ở mục 6.4.1 kiểm tra một tập quy tắc khác. Nếu thay đổi buffer để giảm thời gian chuyển mức, cần kiểm tra lại timing, diện tích và công suất.

Ràng buộc `set_false_path` từ `rstn` giới hạn phạm vi STA. Setup và hold ở đây mô tả đường dữ liệu. Khi nhả reset bất đồng bộ, recovery quy định khoảng thời gian trước cạnh clock và removal quy định khoảng thời gian sau cạnh clock. Mô phỏng reset giữa khung ở Chương 4 xác nhận khả năng phục hồi chức năng. Nhóm chưa xác nhận riêng biên recovery và removal tại từng FF.

### 6.4.3. SDF Gate-Level Simulation

Netlist sau lắp ghép `viterbi_top_macro.v` kèm tệp trễ góc chậm nhất `viterbi_top_macro.sdf` (MAXIMUM, $T_{\text{clk}} = 5{,}0\text{ ns}$) được mô phỏng trên Cadence Xcelium 24.09 (`xrun` với cờ `-define USE_SDF`). So với mô phỏng RTL không trễ, GLS kèm SDF kiểm tra đồng thời chức năng logic và trễ cổng, dây sau layout. Hình 6.15 trình bày khung `16'hEF52 -> 8'h9A` từ mốc tham chiếu 8477,5 ns, còn Hình 6.16 phóng to C11 từ mốc tham chiếu 8522,5 ns.

![Waveform sau layout khung 16'hEF52 trên SimVision](../diagrams/fig_6_11_gls_wave_full.png)

**Hình 6.15.** Waveform sau layout khung 16'hEF52 trên SimVision

![Phóng to độ trễ SDF tại chu kỳ C11 trên SimVision](../diagrams/fig_6_12_gls_wave_zoom.png)

**Hình 6.16.** Phóng to độ trễ SDF tại chu kỳ C11 trên SimVision

Tính từ cạnh lên đầu C11 trên Hình 6.16, `output_done` lên 1 sau 0,923 ns và `output_data` ổn định ở `0x9A` sau 2,931 ns, sớm hơn 2,069 ns so với cạnh lấy mẫu kế tiếp tại 5,0 ns. So với Required Time 4,350 ns sau khi trừ `output_delay` 0,50 ns và `uncertainty` 0,15 ns, khoảng còn lại là 1,419 ns. Giá trị này chỉ áp dụng cho mẫu đang xét và chưa tính Clock Network Latency vì SDF dùng `-ideal_clock_network`.

Cờ `output_done` lên trước khi dữ liệu ổn định 2,008 ns. Testbench đọc đầu ra sau 4,5 ns từ đầu C11. Phía nhận dùng cờ này để cho phép chốt dữ liệu ở cạnh lên kế tiếp của `clk`. Chốt ngay tại cạnh lên của `output_done` có thể lấy nhầm dữ liệu đang chuyển mức.

Hình 6.17 và Bảng 6.4 tổng hợp 256 + 34816 + 3 = 35075 lượt kiểm tra qua 6 cổng ngoài. Lượt GLS này chỉ kiểm tra reset lúc khởi tạo, không thử reset bất đồng bộ giữa pha giải mã hay đối chiếu thanh ghi nội bộ từng chu kỳ như ở RTL.

![Kết quả mô phỏng mức cổng sau layout kèm SDF trên Cadence Xcelium 24.09](../diagrams/fig_6_13_xcelium_term.png)

**Hình 6.17.** Kết quả mô phỏng sau layout kèm SDF trên Xcelium

Hình 6.17 cho thấy Xcelium nạp SDF vào `tb_viterbi_gls.dut` với `USE_SDF`. Khi chạy lại ở 200 MHz với trễ MAXIMUM, cả 35075 lượt kiểm tra đều đạt. Xcelium nạp được 4169/4238 path delay (98,37%) và 342/399 timing check (85,71%).

Trong 195 cảnh báo khi nạp SDF, 138 cảnh báo `SDFNEP` liên quan đến đường IOPATH không khớp mô hình cell và 57 cảnh báo `SDFNG2` liên quan đến việc đưa giới hạn âm của RECREM về 0. Xcelium nạp đủ 114/114 mục SETUPHOLD, 171/171 mục WIDTH và 57/57 mục RECOVERY. Cả 57 mục HOLD riêng đều chưa được nạp. Kết quả PASS chỉ xác nhận đáp ứng với các trễ và phép kiểm tra đã nạp.

**Bảng 6.4.** Tổng hợp kết quả Physical Verification và SDF GLS

| Hạng mục Sign-off | Công cụ / Điều kiện | Kết quả thực tế | Kết luận |
|---|---|---|---|
| Kiểm tra quy tắc hình học (DRC) | Innovus `verify_drc` | 0 vi phạm | **Đạt** |
| Kiểm tra kết nối mạch (Connectivity) | Innovus `verifyConnectivity -type all` | 0 lỗi, 0 cảnh báo | **Đạt** |
| SDF GLS (Clean) | Cadence Xcelium 24.09 (MAXIMUM, 200 MHz) | 256 / 256 PASS | **Đạt** |
| SDF GLS (Error 1–2 bit) | Cadence Xcelium 24.09 (MAXIMUM, 200 MHz) | 34816 / 34816 PASS | **Đạt** |
| SDF GLS (Corner/Tie) | Reset lúc khởi tạo, `viterbi_enable = 1` liên tục, II = 11, `16'hFFFF` | 3 / 3 PASS | **Đạt** |

## 6.5. Post-Layout PPA Evaluation

### 6.5.1. Area & Power Analysis

Kết quả đánh giá Setup/Hold Slack qua các giai đoạn và phân bổ công suất đa góc PVT sau layout ở mốc 200,0 MHz được minh họa trong Hình 6.18 và thống kê chi tiết trong Bảng 6.5.

![Biểu đồ Setup/Hold Slack và phân bổ công suất đa góc sau layout](../diagrams/fig_6_14_sta_power.png)

**Hình 6.18.** Setup/Hold Slack và phân bổ công suất sau layout

Trên Hình 6.18, Setup/Hold Slack đều dương ở các mốc kiểm tra. Ở mỗi góc SS, TT và FF, tổng công suất là $P_{\mathrm{total}} = P_{\mathrm{internal}} + P_{\mathrm{switching}} + P_{\mathrm{leakage}}$.

**Bảng 6.5.** Tổng hợp kết quả PPA sau layout của viterbi_top

| Nhóm chỉ tiêu | Thông số chi tiết | Giá trị đo được | Giới hạn mục tiêu |
|---|---|---:|:---:|
| **Diện tích & Dây nối** | Tổng số cell (Active + Filler) | 498 (392 active + 106 filler) | - |
| | Diện tích Standard Cell (Active) | 5945,537 µm² | - |
| | Diện tích Lõi (Core Area / Pure Gate Density) | 6380,798 µm² (93,18%) | - |
| | **Diện tích Chip (Chip / Die Area)** | **6983,435 µm²** | **$\le 7000\ \mu\text{m}^2$ (Đạt)** |
| | Tổng chiều dài dây kim loại (`met1..met5`) | 11427,135 µm | - |
| **Thời gian tĩnh (STA)** | Setup Slack (`view_ss`, `u_acsu/pm_s00_reg[1]/Q -> output_data[6]`) | **+0,148 ns** (Arr 4,202, Req 4,350 ns) | $\ge 0\text{ ns}$ (Đạt) |
| (propagated clock) | Hold Slack (`view_ff`, `u_fsm/state_reg[1]/Q -> u_fsm/state_reg[0]/D`) | **+0,176 ns** (Arr 0,370, Req 0,194 ns) | $\ge 0\text{ ns}$ (Đạt) |
| **Công suất (VCD TT)** | Internal / Switching / Leakage | 0,8808 (68,24%) / 0,4097 (31,74%) / 0,00024 mW (0,02%) | - |
| (1,80 V / 25 °C) | **Tổng công suất (VCD TT Total Power)** | **1,2908 mW** | **$\le 1{,}50\text{ mW}$ (Đạt tại TT)** |
| **Công suất đa góc PVT** | VCD SS (1,62 V / 125 °C) / VCD FF (1,98 V / 0 °C) | 1,0132 mW / 1,5587 mW | - |
| | Vectorless SS / Vectorless TT | 1,0074 mW / 1,3468 mW | - |

Trích đoạn nguyên bản báo cáo công suất VCD tại góc danh định TT (256 khung không lỗi, `485/485` net được gán chuyển mạch):

```text
Using Power View: view_tt.
Total Nets : 485/485 = 100%
Rail   Voltage   Internal   Switching     Leakage     Total   Pct
VDD    1.8       0.8808     0.4097        0.0002356   1.291   100%
Total instances in design: 392  (no power: 0, no activity: 0)
```

Sau lắp ghép, Pure Gate Density trong Bảng 6.5 tính trên toàn bộ core, kể cả logic tầng top. Chia diện tích cell active (không tính filler) cho diện tích core, ta được 5945,537 / 6380,798 × 100% ≈ 93,18%. Ở 200 MHz với VCD của 256 khung không lỗi, Internal chiếm 68,24% công suất TT, cao hơn Switching (31,74%), còn Leakage chỉ chiếm 0,02%. Công suất VCD FF 1,5587 mW vượt giới hạn 1,50 mW khoảng 3,91% và cao hơn VCD TT 1,2908 mW. Hai phép ước lượng khác nhau đồng thời về điện áp (1,98 V so với 1,80 V), đặc tính cell (góc nhanh FF so với TT) và nhiệt độ (0 °C so với 25 °C).

Phân bổ diện tích active và công suất VCD TT theo từng khối cùng phần logic tầng top được trình bày trong Bảng 6.6.

**Bảng 6.6.** Thống kê PPA sau layout theo 5 khối macro và tầng top

| Khối (Module) | Số cell active | Diện tích active ($\mu\text{m}^2$) | Công suất VCD TT (mW) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| `u_smu` (`smu_re`) | 96 | 1727,291 | 0,3866 | 29,95% |
| `u_acsu` (`acsu`) | 123 | 1772,996 | 0,3819 | 29,59% |
| `u_fsm` (`fsm_controller`) | 75 | 1460,675 | 0,3402 | 26,36% |
| `u_min_sel` (`min_selector`) | 66 | 634,165 | 0,0849 | 6,58% |
| `u_bmu` (`bmu`) | 9 | 72,367 | 0,0178 | 1,38% |
| Top-level logic (`viterbi_top`) | 23 | 278,043 | 0,0794 | 6,15% |
| **Tổng toàn chip** | **392** | **5945,537** | **1,2908** | **100,00%** |

Ba khối có thanh ghi (`u_smu`, `u_acsu`, `u_fsm`) chiếm 85,89% tổng công suất và 83,44% diện tích active của toàn chip; khối tổ hợp `u_bmu` chỉ chiếm 1,38% công suất. Theo Bảng 6.6, `u_smu` (24 FF) và `u_acsu` (12 FF) tiêu thụ gần bằng nhau, lần lượt 0,3866 mW và 0,3819 mW, dù diện tích active của `u_smu` nhỏ hơn (1727,291 µm² so với 1772,996 µm²).

### 6.5.2. Pre-Layout vs. Post-Layout Comparison

Bảng 6.7 đối chiếu trước layout (Genus giữ phân cấp) và sau layout (Innovus 5 khối macro) trên cùng góc SS chế độ vectorless.

**Bảng 6.7.** So sánh trước và sau layout của bản Tối ưu tại góc SS

| Thông số | Trước layout (Genus) | Sau layout (Innovus) | Thay đổi |
|---|---:|---:|---:|
| Số cell active | 340 | 392 | +15,29% |
| Diện tích cell active ($\mu\text{m}^2$) | 5311,37 | 5945,54 | +11,94% |
| Setup Slack góc SS (ns) | +0,3876 | +0,1480 | −239,6 ps |
| Công suất SS Vectorless (mW) | 1,2180 | 1,0074 | −17,29% |

Sau layout, số cell active tăng khi triển khai Clock Tree và bổ sung bộ đệm. Setup Slack giảm nhưng vẫn dương tại 200 MHz. Khi so sánh SS Vectorless từ 1,2180 mW trên Genus xuống 1,0074 mW trên Innovus, cần tính đến cả khác biệt về mô hình ký sinh dây trước và sau layout lẫn giả định chuyển mạch mặc định của hai công cụ. Với VCD từ 256 khung không lỗi ở TT, công suất sau layout là 1,2908 mW.

Để khảo sát tần số, nhóm mở lại cùng layout 5 macro, trích RC sau đi dây và dùng propagated clock. Mỗi bản sao SDC chỉ thay chu kỳ và đặt cạnh xuống ở giữa chu kỳ. Bảng 6.8 liệt kê các điểm tiêu biểu với Setup Slack nhỏ nhất ở SS và Hold Slack nhỏ nhất ở FF.

**Bảng 6.8.** Khảo sát setup và hold trên cùng layout 5 macro

| Chu kỳ (ns) | Tần số (MHz) | Setup (ps) | Hold (ps) | Kết quả STA |
|---:|---:|---:|---:|---|
| 5,000 | 200,000 | +148 | +176 | Đạt |
| 4,950 | 202,020 | +98 | +176 | Đạt |
| 4,900 | 204,082 | +95 | +176 | Đạt |
| 4,800 | 208,333 | +65 | +176 | Đạt |
| 4,750 | 210,526 | +15 | +176 | Đạt |
| 4,736 | 211,149 | +1 | +176 | Đạt |
| 4,735 | 211,193 | 0 | +176 | Đạt (MET) |
| 4,734 | 211,238 | −1 | +176 | Vi phạm setup |
| 4,700 | 212,766 | −35 | +176 | Vi phạm setup |

Ở chu kỳ 5,000 ns, đường từ `u_acsu/pm_s00_reg[1]/Q` đến `output_data[6]` có Arrival Time 4,202 ns và Setup Slack +148 ps (Bảng 6.3). Tại 4,750 ns, Innovus báo Arrival Time của cùng đường này là 4,030 ns. Với Output Delay 0,500 ns và Clock Uncertainty 0,150 ns, Required Time bằng 4,100 ns nên đường này còn dư 70 ps.

Tại 4,750 ns, đường từ `u_fsm/in_shift_reg_reg[15]/Q` đến `u_acsu/pm_s00_reg[1]/D` có Setup Slack nhỏ nhất (+15 ps). Khi chu kỳ giảm còn 4,735 ns, slack của đường này bằng 0 ps, còn đường đến `output_data[6]` vẫn dư 55 ps. Do Arrival Time thay đổi giữa các điểm khảo sát, chỉ dùng slack tại 5 ns để suy ra chu kỳ nhỏ nhất sẽ cho kết quả khác với Bảng 6.8.

Chu kỳ ngắn nhất đạt cả setup và hold trong dãy khảo sát là 4,735 ns, tương ứng với tần số 1000 / 4,735 ≈ 211,193 MHz. Innovus báo MET tại 4,735 ns với slack hiển thị 0 ps, còn tại 4,734 ns đã thiếu 1 ps. Nhóm giữ 200 MHz làm mốc đánh giá PPA vì chưa đo lại công suất hoặc chạy GLS ở các tần số cao hơn. Khảo sát này cũng chưa xử lý vi phạm Max Transition ở mục 6.4.2.

### 6.5.3. Implementation Issues & Limitations

Die chiếm 6983,44 µm², tương ứng 99,76% giới hạn 7000 µm². Khoảng dư 16,56 µm² chỉ cho biết diện tích die còn được phép tăng. Khả năng chèn cell phụ thuộc vào vị trí trống và tài nguyên đi dây, nhất là ở `acsu` với mật độ 97,17%.

Ở FF, công suất vượt 1,5 mW khoảng 3,91%. Tại SS, một net vượt giới hạn chuyển mức 5 ps. Các kết quả chỉ áp dụng cho lõi IP, chưa bao gồm I/O Pad Ring và LVS mức transistor.
