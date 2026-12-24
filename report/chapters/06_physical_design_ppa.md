# 6. PHYSICAL DESIGN, SIGN-OFF AND PPA EVALUATION

Để đáp ứng yêu cầu layout tối thiểu 5 khối trong Bảng 1.2, nhóm dùng Top-Down Hierarchical Partitioning [8] trên Cadence Innovus 21.19 (SkyWater 130 nm). Netlist `viterbi_top_syn_hier.v` ở Chương 5 gồm 340 cell và giữ ranh giới của năm khối để triển khai từng macro. Sau khi lắp ghép, nhóm kiểm tra DRC và connectivity, mô phỏng với SDF trên Cadence Xcelium 24.09 và đánh giá PPA.

## 6.1. Floorplanning, Partitioning and Power Planning

### 6.1.1. Hierarchical Layout Strategy and Area Budget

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

### 6.1.2. Macro Floorplanning and Pin Assignment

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

**Hình 6.3.** Power Grid dùng chung cho 5 macro

Trên Hình 6.3, các thanh dọc màu vàng trên `met4` và đường ngang màu xanh trên `met1` tạo mạng `VDD`/`VSS` chung xuyên qua 5 khối. Diện tích dây nguồn trên `met4` và `met1` lần lượt là 74,72 µm² và 474,672 µm², còn trên `met3` là 0 µm².

## 6.2. Macro Physical Implementation

### 6.2.1. Standard Cell Placement and Clock Tree Synthesis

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

Nhóm chọn `acsu` vì khối này có nhiều cell active nhất (123 cell). Hình 6.4 và Hình 6.5 lần lượt cho thấy vị trí các standard cell và Clock Tree của khối.

![Phân bố standard cell của khối acsu sau Place & Route](../diagrams/fig_6_acsu_cells_postpnr.png)

**Hình 6.4.** Phân bố standard cell khối acsu sau Place & Route

Trong `acsu`, 12 Flip-Flop lưu bốn giá trị PM, mỗi giá trị rộng 3 bit. Trên Hình 6.4, các Flip-Flop nằm dọc hai biên của khối, còn logic ACS phân bố ở giữa.

![Clock Tree nội khối của acsu trên Cadence Innovus](../diagrams/fig_6_acsu_cts.png)

**Hình 6.5.** Clock Tree nội khối của acsu trên Innovus

Trên Hình 6.5, đường xung nhịp `clk` đi từ pin cạnh trái qua bộ đệm trung tâm và tỏa sang cả hai cột thanh ghi ở biên trái và biên phải của `acsu`.

### 6.2.2. Routing and Post-Route Optimization

Mỗi khối được giới hạn đi dây nội khối tối đa trên lớp `met4` (`routeTopRoutingLayer 4`), dành riêng lớp `met5` cho kết nối liên khối ở tầng top. Sau đó, bước `optDesign -postRoute` tinh chỉnh timing và `addFiller` chèn cell filler nối liền vùng N-well và đường nguồn liên tục.

Mật độ của từng macro trong mục này và mục 6.2.3 là Placement Density do Innovus ghi nhận khi đi dây từng khối, trước khi lắp ghép. Với `acsu`, mật độ này đạt 97,17%, cao nhất trong 5 khối. Do diện tích hạn chế, nhật ký triển khai ghi nhận hiện tượng nghẽn đi dây trung gian trong lượt Early Global Route và một lượt Global Routing sau đó (`11,36% H` và `0,76% V` trước khi hoàn tất đi dây chi tiết). Quá trình đi dây chi tiết (`routeDesign -globalDetail`) và tối ưu sau đi dây (`optDesign -postRoute`) xử lý xong toàn bộ kết nối với 701 via và đạt 0 lỗi kết nối; tuy nhiên mật độ cao này để lại rất ít dư địa cho việc mở rộng thêm logic bên trong khối.

### 6.2.3. Macro Layout Results and Physical Abstracts

Bảng 6.1 tổng hợp thông số của năm macro. Layout từng khối được trình bày ở Hình 6.6 (`fsm_controller`), Hình 6.7 (`bmu`), Hình 6.8 (`acsu`), Hình 6.9 (`smu_re`) và Hình 6.10 (`min_selector`).

**Bảng 6.1.** Thông số layout của 5 macro

| Khối (Module) | Pin hợp lệ | Diện tích<br>khối (µm²) | Cell active sau lắp ghép<br>(số cell / µm²) | Chiều dài dây (µm) | DRC trước lắp ghép | Lỗi kết nối |
|---|---:|---:|---:|---:|---:|:---: |
| `u_fsm` (`fsm_controller`) | 24 / 24 | 1493,05 | 75 / 1460,68 | 2420,57 | 6 | 0 |
| `u_bmu` (`bmu`) | 10 / 10 | 91,41 | 9 / 72,37 | 66,93 | 0 | 0 |
| `u_acsu` (`acsu`) | 28 / 28 | 1816,80 | 123 / 1773,00 | 2721,51 | 6 | 0 |
| `u_smu` (`smu_re`) | 40 / 40 | 1816,80 | 96 / 1727,29 | 2900,54 | 6 | 0 |
| `u_min_sel` (`min_selector`) | 52 / 52 | 666,54 | 66 / 634,17 | 1830,95 | 0 | 0 |
| **Tổng 5 macro** | **154/154** | **5884,60** | **369 / 5667,50** | **9940,50** | **18** | **0** |

Sau Place & Route, mỗi macro có hai tệp đầu ra, một tệp GDS và một tệp LEF.

154 pin khối + 28 pin I/O = 182 pin hợp lệ. Cộng thêm 23 cell tầng top (278,04 µm²), toàn chip có 392 cell active (5945,54 µm²). So với Bảng 5.12, số cell trong 5 khối tăng từ 330 lên 369 sau khi bổ sung buffer CTS, tối ưu timing và tăng khả năng dẫn dòng trong Place & Route.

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

## 6.3. Top-Level Integration and Assembly

### 6.3.1. Inter-Macro Routing

Tầng top `viterbi_top` kết nối 5 khối macro cùng 23 standard cell (gồm cụm Output Gating, buffer Clock Tree và buffer tín hiệu liên khối) trên vùng trống quanh các macro trước khi lắp ghép. Hình 6.11 thể hiện đi dây liên khối ở tầng top trước bước `assembleDesign`.

![Đi dây liên khối tầng top trước lắp ghép trên Innovus](../diagrams/fig_6_top_intermacro_route.png)

**Hình 6.11.** Đi dây liên khối tầng top trước lắp ghép trên Innovus

Trên Hình 6.11, 23 standard cell tầng top tập trung ở khoảng trống góc dưới trái (giữa `u_bmu` và `u_acsu`) và góc dưới phải (dưới `u_min_sel`). Các bó dây liên khối chạy dọc theo hành lang ranh giới giữa `u_smu`/`u_acsu` và `u_min_sel` cùng biên ngoài tới 28 chân I/O.

### 6.3.2. Top-Level Optimization and Comparison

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

Trước khi lắp ghép, tổng số instance ở tầng top giảm từ 91 xuống 28. Trong lần triển khai thứ hai, nhóm chuyển bước chèn filler sang sau khi lắp ghép. Vì vậy, trong 63 instance chênh lệch giữa hai lần triển khai, 55 là filler và 8 là standard cell active. Diện tích standard cell active giảm từ 363,740 xuống 278,042 µm², tương ứng 23,56%.

### 6.3.3. Chip Assembly and Final Layout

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

Filler cell nối liền vùng N-well và các đường nguồn. Mật độ active 93,18% chỉ để lại các khe nhỏ nên trong danh sách cho phép, Innovus chỉ chèn 106 filler thuộc nhóm `FILL1..FILL16`. Khi lắp ghép, các đường nguồn nằm ở biên macro được kiểm tra trong phạm vi die của toàn chip. Mục 6.4.1 phân biệt kết quả này với kiểm tra riêng từng macro. Hình 6.12 thể hiện Clock Tree toàn chip và Hình 6.13 trình bày layout hoàn chỉnh sau lắp ghép.

![Đường đi Clock Tree sau lắp ghép trên Cadence Innovus](../diagrams/fig_6_9_macro_cts.png)

**Hình 6.12.** Đường phân bố Clock Tree sau lắp ghép trên Innovus

Từ cạnh trái trên Hình 6.12, `clk` tỏa tới `u_fsm`, `u_acsu` và `u_smu`. CTS cân bằng phân phối xung tới 57 FF trong ba khối này, với Clock Network Latency 0,282 ns ở SS và 0,131 ns ở FF. Hai khối tổ hợp `bmu` và `min_selector` không cần CTS.

![Layout tổng viterbi_top sau lắp ghép 5 khối macro trên Innovus](../diagrams/fig_6_10_macro_top_assembled.png)

**Hình 6.13.** Layout tổng viterbi_top sau lắp ghép 5 khối macro

Trong 11427,135 µm dây nối của layout ở Hình 6.13, `met2` chiếm 4828,425 µm (42,25%), `met3` chiếm 3357,025 µm (29,38%), `met4` chiếm 2163,730 µm (18,94%) và `met1` chiếm 845,495 µm (7,40%). Lớp `met5` dành cho liên kết tầng top với 232,460 µm (2,03%).

## 6.4. Physical Verification and Post-Layout Simulation

### 6.4.1. DRC and Connectivity Verification

Bảng 6.1 ghi nhận 18 vi phạm Out Of Die khi kiểm tra riêng từng macro. Ở bước kiểm tra này, ranh giới của mỗi khối giới hạn vùng hình học hợp lệ. Sau khi lắp ghép, Innovus kiểm tra cả các dây nối giữa các khối trên cùng một die.

Tại checkpoint toàn chip trước ECO, `verify_drc` ghi nhận 99 vi phạm. Nhóm đếm theo loại trong báo cáo gốc và đối chiếu tổng với dòng tổng kết của công cụ.

* 60 lỗi SHORT liên quan đến các hình kim loại thuộc các net khác nhau.
* 37 lỗi SPACING xuất hiện khi khoảng cách giữa các hình không đạt yêu cầu của lớp đi dây.
* 2 lỗi Minimum Area nằm trên lớp met3, ở các net `pm_s10[1]` và `FE_OFN29_rx_pair_0`.

Chẳng hạn, công cụ báo lỗi khoảng cách giữa dây `raw_output_data[3]` và một pin của filler trong `u_fsm` trên met1. Lỗi này chỉ ra vị trí cần kiểm tra ở biên giữa dây tầng top và hình học bên trong macro.

Quy trình hoàn thiện bao gồm nối lại nguồn, sửa dây, tối ưu sau đi dây và chèn filler. Ở lần kiểm tra cuối, số vi phạm DRC toàn chip bằng 0. Hai báo cáo cho phép so sánh kết quả hình học tại hai mốc, nhưng không tách được số lỗi do từng lệnh xử lý. Hai báo cáo timing trước ECO không tìm thấy đường có ràng buộc nên không có cơ sở tính mức thay đổi slack qua ECO.

Kết quả kiểm tra hình học và kết nối cuối cùng trên Innovus được trích dưới đây.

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

Trên cùng checkpoint, `verifyProcessAntenna` báo hai vi phạm ở lớp met4 trên `FE_OFN2_pm_s00_1` và `raw_output_data[0]`. Phép kiểm tra này xét tỷ lệ giữa diện tích kim loại có thể tích điện trong quá trình chế tạo và diện tích cổng transistor nối với dây. Lệnh `checkPlace` còn báo chín vi phạm Region/Fence liên quan đến vùng đặt cell. Hai phép kiểm tra này độc lập với DRC hình học và kiểm tra kết nối.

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

Hai đoạn dưới đây tóm tắt kết quả STA sau lắp ghép cho setup tại SS và hold tại FF.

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

### 6.4.3. Gate-Level Simulation with SDF

Netlist sau lắp ghép `viterbi_top_macro.v` kèm tệp trễ góc chậm nhất `viterbi_top_macro.sdf` (MAXIMUM, $T_{\text{clk}} = 5{,}0\text{ ns}$) được mô phỏng trên Cadence Xcelium 24.09 (`xrun` với cờ `-define USE_SDF`). So với mô phỏng RTL không trễ, GLS kèm SDF kiểm tra đồng thời chức năng logic và trễ cổng, dây sau layout. Hình 6.15 trình bày khung `16'hEF52 -> 8'h9A` từ mốc tham chiếu 8477,5 ns, còn Hình 6.16 phóng to C11 từ mốc tham chiếu 8522,5 ns.

![Waveform sau layout khung 16'hEF52 trên SimVision](../diagrams/fig_6_11_gls_wave_full.png)

**Hình 6.15.** Waveform sau layout khung 16'hEF52 trên SimVision

![Phóng to độ trễ SDF tại chu kỳ C11 trên SimVision](../diagrams/fig_6_12_gls_wave_zoom.png)

**Hình 6.16.** Phóng to độ trễ SDF tại chu kỳ C11 trên SimVision

Phía nhận dùng `output_done` để cho phép chốt `output_data` tại cạnh lên kế tiếp của `clk`. Nếu chốt ngay khi `output_done` lên 1, phía nhận có thể đọc sai dữ liệu.

Với khung `0xEF52` trên Hình 6.16, tính từ đầu C11, `output_done` lên 1 sau 0,923 ns và `output_data` ổn định ở `0x9A` sau 2,931 ns. Dữ liệu ổn định muộn hơn cờ báo hoàn tất 2,008 ns và sớm hơn cạnh lấy mẫu 2,069 ns. Testbench đọc đầu ra sau 4,5 ns từ đầu C11.

So với Required Time 4,350 ns sau khi trừ `output_delay` 0,50 ns và `uncertainty` 0,15 ns, khoảng còn lại là 1,419 ns. Giá trị này chỉ áp dụng cho mẫu đang xét và chưa tính Clock Network Latency vì SDF dùng `-ideal_clock_network`.

Hình 6.17 và Bảng 6.4 tổng hợp 256 + 34816 + 3 = 35075 lượt kiểm tra qua 6 cổng ngoài. Lượt GLS này chỉ kiểm tra reset lúc khởi tạo, không thử reset bất đồng bộ giữa pha giải mã hay đối chiếu thanh ghi nội bộ từng chu kỳ như ở RTL.

![Kết quả mô phỏng mức cổng sau layout kèm SDF trên Cadence Xcelium 24.09](../diagrams/fig_6_13_xcelium_term.png)

**Hình 6.17.** Kết quả mô phỏng sau layout kèm SDF trên Xcelium

Hình 6.17 cho thấy Xcelium nạp SDF vào `tb_viterbi_gls.dut` với `USE_SDF`. Khi chạy lại ở 200 MHz với trễ MAXIMUM, cả 35075 lượt kiểm tra đều đạt. Xcelium nạp được 4169/4238 path delay (98,37%) và 342/399 timing check (85,71%).

Trong 195 cảnh báo khi nạp SDF, 138 cảnh báo `SDFNEP` liên quan đến đường IOPATH không khớp mô hình cell và 57 cảnh báo `SDFNG2` liên quan đến việc đưa giới hạn âm của RECREM về 0. Xcelium nạp đủ 114/114 mục SETUPHOLD, 171/171 mục WIDTH và 57/57 mục RECOVERY. Cả 57 mục HOLD riêng đều chưa được nạp. Kết quả PASS chỉ xác nhận đáp ứng với các trễ và phép kiểm tra đã nạp.

Để tính công suất, nhóm chạy Xcelium hai lần trên cùng netlist sau layout, một lần không nạp SDF và một lần bật `USE_SDF` với trễ MAXIMUM. Mỗi lần chỉ ghi VCD trong 256 khung không lỗi liên tiếp. Ở 200 MHz, mỗi khung cách nhau 11 chu kỳ nên cửa sổ ghi kéo dài 256 × 11 × 5 ns = 14,08 µs. Các lượt kiểm tra có chèn lỗi và trường hợp biên vẫn được tính trong kết quả GLS ở Bảng 6.4.

**Bảng 6.4.** Tổng hợp kết quả Physical Verification và SDF GLS

| Hạng mục Sign-off | Công cụ / Điều kiện | Kết quả thực tế | Kết luận |
|---|---|---|---|
| DRC hình học | Innovus `verify_drc` | 0 vi phạm | **Đạt** |
| Connectivity | `verifyConnectivity -type all` | 0 lỗi, 0 cảnh báo | **Đạt** |
| Max Transition | STA tại SS, giới hạn 0,500 ns | 0,505 ns tại 8 chân của 1 net | **Chưa đạt** |
| Process Antenna | Innovus, lớp met4 | 2 vi phạm | **Chưa đạt** |
| Region/Fence | Innovus `checkPlace` | 9 vi phạm | **Chưa đạt** |
| GLS, không lỗi | Xcelium, MAXIMUM, 200 MHz | 256 / 256 PASS | **Đạt** |
| GLS, lỗi 1–2 bit | Xcelium, MAXIMUM, 200 MHz | 34816 / 34816 PASS | **Đạt** |
| GLS, biên và hòa | Reset lúc khởi tạo, `viterbi_enable = 1` liên tục, II = 11, `16'hFFFF` | 3 / 3 PASS | **Đạt** |

## 6.5. Post-Layout PPA Evaluation

### 6.5.1. Area and Power Analysis

Bảng 6.5 tổng hợp kết quả của layout 5 macro ở 200 MHz. Nhóm dùng VCD có SDF để đánh giá công suất vì dữ liệu này phản ánh các độ trễ đã nạp trong mô phỏng. Hình 6.18 đối chiếu slack qua các bước thiết kế và công suất khi có hoặc không có SDF.

![Biểu đồ Setup/Hold Slack và phân bổ công suất đa góc sau layout](../diagrams/fig_6_14_sta_power.png)

**Hình 6.18.** Slack qua các bước thiết kế và công suất sau layout theo góc PVT

Trên Hình 6.18, công suất tăng ở cả ba góc khi dùng VCD có SDF. Ở mỗi góc SS, TT và FF, tổng công suất là $P_{\mathrm{total}} = P_{\mathrm{internal}} + P_{\mathrm{switching}} + P_{\mathrm{leakage}}$.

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
| **Công suất TT** | Internal / Switching / Leakage (mW) | 0,98109 / 0,51622 / 0,00024 | - |
| VCD có SDF | Tổng tại TT (1,80 V, 25 °C) | **1,49755 mW** | ≤ 1,50 mW (Đạt) |
| | Tổng tại SS (1,62 V, 125 °C) | 1,18533 mW | Đạt |
| | Tổng tại FF (1,98 V, 0 °C) | 1,79531 mW | Chưa đạt |

Diện tích cell active không tính filler. Chia 5945,537 µm² cho diện tích core 6380,798 µm², ta được tỷ lệ Cell/Core là 93,18%. Nếu tính trên toàn bộ die, tỷ lệ Cell/Die là 85,14%. Hai tỷ lệ dùng cùng diện tích cell nhưng khác diện tích tham chiếu. Mức 93,18% cho biết phần diện tích trong core đã dành cho cell active.

Ở TT, Internal chiếm 65,51% tổng công suất, Switching chiếm 34,47% và Leakage chiếm 0,02%. Công suất chỉ thấp hơn giới hạn 1,50 mW khoảng 2,45 µW. Ở FF, tổng công suất vượt giới hạn 0,29531 mW, tương ứng 19,69%. Bảng 6.6 cho biết khối nào đóng góp nhiều nhất vào công suất ở hai góc này.

**Bảng 6.6.** Diện tích và công suất từng khối sau layout với VCD có SDF

| Khối | Cell active | Diện tích (µm²) | TT (mW) | FF (mW) |
|---|---:|---:|---:|---:|
| `acsu` | 123 | 1772,996 | 0,5227 | 0,6162 |
| `smu_re` | 96 | 1727,291 | 0,4332 | 0,5235 |
| `fsm_controller` | 75 | 1460,675 | 0,3417 | 0,4218 |
| `min_selector` | 66 | 634,165 | 0,09784 | 0,1103 |
| `bmu` | 9 | 72,367 | 0,01782 | 0,02014 |
| Logic tại top | 23 | 278,043 | 0,0843 | 0,1034 |
| **Toàn mạch** | **392** | **5945,537** | **1,49755** | **1,79531** |

Công suất của logic tại top được ước tính bằng cách trừ tổng năm khối đã làm tròn khỏi công suất toàn mạch. Với VCD có SDF, `acsu` chiếm 34,90% công suất ở TT và 34,32% ở FF. Khối này chỉ có 12 FF, bằng một nửa số FF của `smu_re`, nhưng phải cập nhật đồng thời tám tổng ứng viên và so sánh bốn cặp tổng ở mỗi bước giải mã.

Bảng 6.7 đối chiếu ba cách ước lượng trên cùng checkpoint. Hai VCD đều có dữ liệu cho 485/485 net. Innovus ghi nhận 369472 lần đổi giá trị khi không nạp SDF và 500135 lần khi nạp SDF. Như vậy, cùng tỷ lệ net có dữ liệu vẫn có thể cho số lần chuyển mạch khác nhau.

**Bảng 6.7.** Công suất toàn mạch theo điều kiện phân tích sau layout (mW)

| Dữ liệu chuyển mạch | SS | TT | FF |
|---|---:|---:|---:|
| Vectorless | 1,00744 | 1,31401 | 1,59199 |
| VCD không SDF | 1,01318 | 1,29077 | 1,55871 |
| VCD có SDF MAXIMUM | 1,18533 | 1,49755 | 1,79531 |

SDF được tạo tại SS với `ideal_clock_network`. Với mỗi dòng VCD, Innovus dùng chung một tập hoạt động chuyển mạch để tính công suất theo thư viện SS, TT và FF. Nhóm chưa mô phỏng trễ riêng ở từng góc. Kết quả setup và hold ở Bảng 6.5 lấy từ STA với propagated clock.

Tại TT, khi nạp SDF, công suất tăng 0,20678 mW. Riêng `acsu` tăng từ 0,3819 lên 0,5227 mW. Tại FF, công suất của khối này cũng tăng từ 0,4541 lên 0,6162 mW. Các nhánh logic đến ở những thời điểm khác nhau có thể tạo xung ngắn. Số lần đổi giá trị trong VCD chưa cho biết bao nhiêu trong số đó là glitch.

Ở lần phân tích vectorless ban đầu, Innovus báo 1,34675 mW tại TT. Sau khi mở lại checkpoint, kết quả là 1,31401 mW. Chênh lệch nằm ở Internal, từ 0,93753 xuống 0,90479 mW. Do chưa xác định được nguyên nhân, nhóm dùng số liệu sau khi mở lại checkpoint cho cả ba góc trong Bảng 6.7.

### 6.5.2. Pre-Layout vs. Post-Layout Comparison

Bảng 6.8 đối chiếu trước layout (Genus giữ phân cấp) và sau layout (Innovus 5 khối macro) trên cùng góc SS chế độ vectorless.

**Bảng 6.8.** So sánh trước và sau layout của bản Tối ưu tại góc SS

| Thông số | Trước layout (Genus) | Sau layout (Innovus) | Thay đổi |
|---|---:|---:|---:|
| Số cell active | 340 | 392 | +15,29% |
| Diện tích cell active ($\mu\text{m}^2$) | 5311,37 | 5945,54 | +11,94% |
| Setup Slack góc SS (ns) | +0,3876 | +0,1480 | −239,6 ps |
| Công suất SS Vectorless (mW) | 1,2180 | 1,0074 | −17,29% |

Sau layout, số cell active tăng khi triển khai Clock Tree và bổ sung bộ đệm. Setup Slack giảm nhưng vẫn dương tại 200 MHz. Khi so sánh SS Vectorless từ 1,2180 mW trên Genus xuống 1,0074 mW trên Innovus, cần tính đến cả khác biệt về mô hình ký sinh dây trước và sau layout lẫn giả định chuyển mạch mặc định của hai công cụ. Ở TT, công suất theo VCD không SDF tăng từ 0,95358 mW trước placement lên 1,29077 mW sau layout. Khi dùng thêm trễ SDF trong mô phỏng sau layout, giá trị này tăng lên 1,49755 mW.

Để khảo sát tần số, nhóm mở lại cùng layout 5 macro, trích RC sau đi dây và dùng propagated clock. Mỗi bản sao SDC chỉ thay chu kỳ và đặt cạnh xuống ở giữa chu kỳ. Bảng 6.9 liệt kê các điểm tiêu biểu với Setup Slack nhỏ nhất ở SS và Hold Slack nhỏ nhất ở FF.

**Bảng 6.9.** Khảo sát setup và hold trên cùng layout 5 macro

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

Tại 4,750 ns, đường từ `u_fsm/in_shift_reg_reg[15]/Q` đến `u_acsu/pm_s00_reg[1]/D` có Setup Slack nhỏ nhất (+15 ps). Khi chu kỳ giảm còn 4,735 ns, slack của đường này bằng 0 ps, còn đường đến `output_data[6]` vẫn dư 55 ps. Do Arrival Time thay đổi giữa các điểm khảo sát, chỉ dùng slack tại 5 ns để suy ra chu kỳ nhỏ nhất sẽ cho kết quả khác với Bảng 6.9.

Chu kỳ ngắn nhất đạt cả setup và hold trong dãy khảo sát là 4,735 ns, tương ứng với tần số 1000 / 4,735 ≈ 211,193 MHz. Innovus báo MET tại 4,735 ns với slack hiển thị 0 ps, còn tại 4,734 ns đã thiếu 1 ps. Nhóm giữ 200 MHz làm mốc đánh giá PPA vì chưa đo lại công suất hoặc chạy GLS ở các tần số cao hơn. Khảo sát này cũng chưa xử lý vi phạm Max Transition ở mục 6.4.2.

### 6.5.3. Implementation Issues and Limitations

Die chiếm 6983,44 µm², tương ứng 99,76% giới hạn 7000 µm². Khoảng dư 16,56 µm² chỉ cho biết diện tích die còn được phép tăng. Khả năng chèn cell phụ thuộc vào vị trí trống và tài nguyên đi dây, nhất là ở `acsu` với mật độ 97,17%.

Ở FF, công suất vượt 1,5 mW khoảng 19,69% khi dùng VCD có SDF. Tại SS, một net vượt giới hạn chuyển mức 5 ps. Các kết quả chỉ áp dụng cho lõi IP, chưa bao gồm I/O Pad Ring và LVS mức transistor.

### 6.5.4. Macro Timing Budgets and Full-Chip Timing

Khi triển khai riêng một macro, Innovus phải dành một phần chu kỳ cho logic nằm ngoài khối. Chẳng hạn, đường đi từ thanh ghi dịch đến `rx_pair[1]` kết thúc tại chân ra của `fsm_controller`, nhưng trên toàn chip tín hiệu còn đi qua `bmu` và `acsu`. Bảng 6.10 tổng hợp mật độ cell khi đi dây và slack của đường đầu tiên trong báo cáo timing của từng macro. Cột Late dùng góc SS và cột Early dùng góc FF.

**Bảng 6.10.** Placement Density và slack tại biên phân tích của từng macro

| Macro | Mật độ | Đích của đường Late | Late (ps) | Early (ps) |
|---|---:|---|---:|---:|
| fsm_controller | 95,54% | rx_pair[1] | −62 | +174 |
| bmu | 79,17% | bm_01[1] | +125 | +309 |
| acsu | 97,17% | pm_s00_reg[1]/D | +61 | +180 |
| smu_re | 95,07% | h01_reg[3]/D | −54 | +140 |
| min_selector | 95,14% | output_data[5] | +54 | +653 |

Mỗi cột slack lấy từ một báo cáo riêng. Đích của đường Early có thể khác đích ghi ở cột Late. Với `bmu` và `min_selector`, hai phép kiểm tra áp dụng cho đường tổ hợp qua biên khối theo ràng buộc External Delay. Hai khối này không chứa Flip-Flop.

Ở `fsm_controller`, công cụ dành 4,218 ns cho phần sau chân ra. Sau khi trừ thêm 0,150 ns uncertainty khỏi chu kỳ 5 ns, thời điểm yêu cầu tại `rx_pair[1]` còn 0,632 ns. Dữ liệu đến lúc 0,694 ns nên đường này trễ 62 ps so với ngân sách của khối.

Ở `smu_re`, đường chậm nhất bắt đầu tại `surv_dec[1]`. Báo cáo đã tính 3,792 ns Input Delay cho phần trước chân vào. Arrival Time tại `h01_reg[3]/D` là 4,759 ns, muộn hơn Required Time 4,705 ns đúng 54 ps. Cả hai vi phạm đều liên quan đến đường đi qua biên macro. Trong khi đó, `acsu` có mật độ cao nhất nhưng vẫn còn 61 ps ở phép kiểm tra Late. Chỉ dựa vào mật độ chưa thể xác định khối nào vi phạm timing.

Khi phân tích toàn chip, công cụ tính cả đường truyền qua các khối và độ trễ Clock Tree. Các chân nội bộ không còn là điểm kết thúc hoặc bắt đầu do phân vùng đặt ra. Vì vậy, không cộng các slack âm trong Bảng 6.10 để suy ra slack toàn chip. Kết quả dùng để đối chiếu yêu cầu 200 MHz là +148 ps cho setup và +176 ps cho hold ở mục 6.4.2.

### 6.5.5. Transition Time and ECO Results

Ở góc SS, báo cáo Max Transition liệt kê tám chân cùng có thời gian chuyển mức 0,505 ns. Đối chiếu với netlist cho thấy một chân là đầu ra Q của `u_acsu/pm_s11_reg[2]`, ba chân là đầu vào logic trong `u_acsu` và bốn chân còn lại thuộc `u_min_sel`. Như vậy, một bit PM vừa đi vào phép tính ở bước kế tiếp vừa tham gia chọn kết quả cuối. Tám dòng trong báo cáo cùng mô tả một net có bảy chân nhận tải.

Mặc dù setup và hold đều đạt, thời gian chuyển mức trên net này vượt giới hạn 0,500 ns đúng 5 ps. Nhóm thử hai thay đổi cục bộ (Engineering Change Order, ECO) trên các bản sao của cùng checkpoint. Phương án thứ nhất thay DFFRX1 bằng DFFRX4 để tăng khả năng lái. Phương án thứ hai chèn BUFX2 để tách bốn tải thuộc `u_min_sel` khỏi ba tải còn lại.

Để phân biệt ảnh hưởng của việc đi dây lại với ảnh hưởng của việc thay cell, nhóm chạy thêm một bản chỉ đi dây lại. Bảng 6.11 ghi thời gian chuyển mức tại chân Q đang xét, Setup Slack tại SS, Hold Slack tại FF và công suất TT từ VCD có SDF của từng phương án.

**Bảng 6.11.** Ảnh hưởng của ECO đến timing, diện tích và công suất

| Phương án ECO | Cell Area<br>(µm²) | Slew<br>(ns) | Setup<br>(ps) | Hold<br>(ps) | TT VCD<br>(mW) |
|---|---:|---:|---:|---:|---:|
| Layout hiện tại | 5945,54 | 0,505 | +148 | +176 | 1,49755 |
| Chỉ đi dây lại | 5945,54 | 0,506 | +152 | +176 | 1,49786 |
| Thay bằng DFFRX4 | 5958,87 | 0,163 | +152 | +176 | 1,50745 |
| Chèn BUFX2 | 5953,15 | 0,328 | +152 | +176 | 1,50312 |

Chỉ đi dây lại đã làm Setup Slack tăng 4 ps nhưng cả tám chân vẫn vi phạm Max Transition. Hai phương án thay đổi cell đều khắc phục được vi phạm này. So với layout hiện tại, BUFX2 tăng diện tích 7,62 µm² và công suất TT khoảng 5,57 µW. Với DFFRX4, hai mức tăng tương ứng là 13,33 µm² và 9,90 µW. Các chênh lệch được tính trước khi làm tròn.

Cả bốn bản đều đạt 35075/35075 lượt GLS có SDF, không có lỗi DRC hình học hoặc kết nối. Ba bản đi dây lại đều còn một vi phạm antenna và chín vi phạm Region/Fence. Vì vậy, chưa thể quy việc giảm một vi phạm antenna cho riêng BUFX2 hoặc DFFRX4.

BUFX2 làm tăng diện tích và công suất ít hơn DFFRX4, nhưng cả hai đều đưa công suất TT vượt 1,50 mW. Nhóm giữ layout hiện tại làm kết quả chính và ghi nhận vi phạm Max Transition còn lại. Muốn dùng BUFX2, nhóm cần giảm thêm công suất ở các khối khác và kiểm tra lại toàn mạch.
