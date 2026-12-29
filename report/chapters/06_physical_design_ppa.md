# 6. PHYSICAL DESIGN, SIGN-OFF AND PPA EVALUATION

Để đáp ứng yêu cầu layout tối thiểu 5 khối trong Bảng 1.2, nhóm dùng Top-Down Hierarchical Partitioning trên Cadence Innovus 21.19 (thư viện SkyWater 130 nm 9T). Netlist `viterbi_top_syn_hier.v` của bản V5 (Chương 5) gồm 344 cell, 57 Flip-Flop `DFFRX1`, không sử dụng cell clock gating hay scan FF, và giữ nguyên ranh giới của năm khối để triển khai từng macro. Sau khi tích hợp 5 khối và thực hiện ECO để khắc phục vi phạm Max Transition, nhóm kiểm tra DRC, Antenna, Placement, Connectivity, STA đa góc, mô phỏng có SDF trên Cadence Xcelium 24.09 và đánh giá công suất theo VCD.

## 6.1. Floorplanning, Power Planning and Partitioning

### 6.1.1. Hierarchical Physical Design Flow

Hình 6.1 trình bày 6 bước thiết kế vật lý cho bộ giải mã Viterbi, từ netlist sau tổng hợp đến đánh giá công suất sau layout.

![Quy trình thiết kế vật lý 5 khối macro](../diagrams/fig_6_1_pd_macro_flow.png)

**Hình 6.1.** Quy trình thiết kế vật lý 5 khối macro

Nhóm xác định kích thước chip, bố trí chân I/O và xây dựng mạng nguồn chung trước khi chia thiết kế thành 5 khối. Sau khi đặt cell và đi dây riêng cho từng khối, nhóm tích hợp 5 khối vào tầng top, kiểm tra kết nối, quy tắc thiết kế và timing, sau đó mô phỏng và đánh giá công suất.

Mỗi khối có một cặp tệp `.gds` và `.lef` riêng. Sau khi tích hợp, cơ sở dữ liệu toàn chip chứa trực tiếp các standard cell của cả 5 khối nên `summary.rpt` ghi nhận `0` hard macro. Nhóm xuất GDSII, LEF, netlist và SDF cho từng góc PVT. Phạm vi bài tập lớn không bao gồm LVS mức transistor.

Nhóm áp dụng 5 nguyên tắc thiết kế trên Cadence Innovus.

1. Chọn kích thước lõi và lề theo lưới `CoreSite` để diện tích die không vượt quá 7000 µm².
2. Bố trí chân vào và chân ra theo hướng truyền dữ liệu từ `fsm_controller` đến `min_selector`.
3. Dùng chung mạng nguồn `VDD`/`VSS` cho cả 5 khối.
4. Đặt ranh giới từng khối theo lưới đặt cell, chừa khoảng trống giữa các khối để bố trí chân tín hiệu và đi dây.
5. Cân bằng độ trễ của `clk` đến 57 Flip-Flop `DFFRX1` bằng các cell `CLKBUFX*` và `CLKINVX*` ở tầng top và 3 khối tuần tự (`u_fsm`, `u_acsu`, `u_smu`).

### 6.1.2. Die Floorplanning and I/O Pin Assignment

Kích thước Die được chọn trên lưới `CoreSite` là 89,24 × 78,20 µm (6978,57 µm²) với lề 1,84 µm đều cả bốn phía, cho vùng Core 85,56 × 74,52 µm (186 site × 18 row, 6375,93 µm²).

Nhóm đặt 19 chân vào (`clk`, `rstn`, `viterbi_enable`, `input_data[15:0]`) ở cạnh trái và 9 chân ra (`output_done`, `output_data[7:0]`) ở cạnh phải. Cả 28 chân I/O đều nằm trên lớp `met3`.

### 6.1.3. Power Planning

Sau khi bố trí chân I/O, nhóm kết nối các chân nguồn với `VDD` và `VSS`. Trên lớp `met4`, nhóm đặt 4 cặp thanh nguồn dọc kéo dài đến biên die. Mỗi thanh rộng 0,50 µm, khoảng cách giữa hai thanh trong một cặp là 0,35 µm. Cặp đầu tiên cách biên trái 15,0 µm, các cặp kế tiếp có bước lặp 21,0 µm.

Lệnh `sroute` nối các đường nguồn ngang trên `met1` của từng hàng standard cell với các thanh dọc trên `met4`. Innovus có thể đổi hướng đi dây và dùng via để chuyển lớp trong phạm vi `met1..met5`. Kết quả kiểm tra mạng nguồn cho thấy 0 vi phạm DRC. Mạng nguồn trong Hình 6.2 cấp điện cho toàn bộ vùng lõi nên từng khối không cần vòng nguồn riêng.

![Mạng lưới nguồn VDD/VSS dùng chung trên 5 khối macro](../diagrams/fig_6_2_macro_power_grid.png)

**Hình 6.2.** Mạng nguồn VDD/VSS dùng chung cho 5 khối

### 6.1.4. Block Partitioning and Timing Budgeting

Nhóm xác định 5 vùng đặt cell (fence) cho `u_fsm`, `u_bmu`, `u_acsu`, `u_smu` và `u_min_sel`. Ranh giới mỗi vùng bám theo lưới có chiều rộng site 0,46 µm và chiều cao hàng 4,14 µm. Khoảng đệm bên trong mỗi khối bằng 0. Các chân biên ở cạnh trên và dưới dùng lớp `met2` và `met4`, còn các chân ở cạnh trái và phải dùng lớp `met3`.

Dựa trên kết quả đặt cell và đi dây sơ bộ, Innovus tự động gán chân tín hiệu trên biên từng khối. Kết quả kiểm tra cho thấy 182/182 chân hợp lệ, gồm 154 chân biên của 5 khối và 28 chân I/O toàn chip (0 chân lỗi).

Từ các ràng buộc thời gian của toàn chip, Innovus xác định độ trễ cho phép của các đường tín hiệu trong từng khối (Timing Budgeting). Sau đó, Innovus lưu thiết kế thành 6 cơ sở dữ liệu riêng, gồm 5 khối và tầng top `viterbi_top`. Hình 6.3 cho thấy vị trí của 5 khối sau bước này.

![Bố trí 5 khối sau khi phân chia trên Innovus](../diagrams/fig_6_3_macro_fp_committed.png)

**Hình 6.3.** Bố trí 5 khối sau khi phân chia trên Innovus

Khối `u_fsm` (23,92 × 66,24 µm) nằm bên trái, gần các chân nhận khung 16 bit. Khối `u_bmu` (11,04 × 8,28 µm) nằm ở góc dưới trái, nhận `rx_pair` từ `u_fsm` và chuyển bốn BM sang `u_acsu` (47,84 × 37,26 µm). Khối `u_smu` (47,84 × 37,26 µm) nằm ngay trên `u_acsu` để hai khối dùng chung đường biên truyền `surv_dec`. Dải bên phải dành cho `u_min_sel` (11,96 × 66,24 µm), sát chín chân ra.

## 6.2. Macro Physical Implementation

### 6.2.1. Standard Cell Placement and Clock Tree Synthesis

Nhóm triển khai Place and Route độc lập cho từng khối và kiểm tra kết quả trực tiếp trên giao diện đồ họa của Cadence Innovus. Cấu hình đặt cell bật chế độ tối ưu công suất (`powerEffort = high`, tắt `usefulSkew` để giữ độ lệch xung nhịp ổn định) và không cho phép chọn `DFFRX4` nhằm hạn chế tăng diện tích cell ở 3 khối tuần tự (`fsm_controller`, `acsu`, `smu_re`).

Với 3 khối tuần tự, bước Clock Tree Synthesis (CTS) sử dụng các bộ đệm `CLKBUFX2/4/8` và cổng đảo `CLKINVX1/2/4/8` với mục tiêu `target_max_trans = 0,16 ns` và `target_skew = 0,15 ns`. Sau CTS, nhóm tối ưu setup và hold để đáp ứng các ràng buộc timing trong từng khối. Khối `acsu` có số cell active cao nhất (119 cell sau tích hợp). Hình 6.4 và Hình 6.5 lần lượt minh họa phân bố standard cell và Clock Tree của khối này.

![Phân bố standard cell của khối acsu sau Place & Route](../diagrams/fig_6_acsu_cells_postpnr.png)

**Hình 6.4.** Phân bố standard cell khối acsu sau Place & Route

Trong `acsu`, 12 `DFFRX1` lưu bốn giá trị PM 3 bit, phối hợp cùng 8 cell `ADDFX1` và 4 cell `ADDHX1` thực hiện 8 phép cộng ứng viên song song và logic so sánh bốn nhánh trong ranh giới khối.

![Clock Tree nội khối của acsu trên Cadence Innovus](../diagrams/fig_6_acsu_cts.png)

**Hình 6.5.** Clock Tree nội khối của acsu trên Innovus

Trên Hình 6.5, Clock Tree phân phối `clk` qua các bộ đệm CTS tới 12 FF lưu PM trong `acsu`.

### 6.2.2. Routing and Post-Route Optimization

Nhóm đi dây trong từng khối có xét đến timing và tính toàn vẹn tín hiệu (`timing-driven` và `SI-driven`), giới hạn đi dây nội khối tối đa trên lớp `met4` để dành lớp `met5` cho các kết nối liên khối và mạng clock ở tầng top. Sau bước đi dây chi tiết, nhóm bật chế độ phân tích biến thiên trên chip (OCV) và thu gọn diện tích có xét đồng thời setup/hold trước khi tối ưu sau đi dây và xử lý DRC cục bộ. Cả 5 khối đều đạt 0 lỗi đặt cell, 0 lỗi kết nối và 0 lỗi DRC nội khối trước khi tích hợp.

### 6.2.3. Macro Layout and Abstract Generation

Bảng 6.1 tổng hợp thông số của 5 macro sau khi đi dây và xuất LEF abstract cùng GDSII.

**Bảng 6.1.** Thông số layout của 5 macro

| Khối (Module) | Kích thước<br>(µm × µm) | Diện tích<br>khối (µm²) | Sau khi đi dây<br>Số cell / diện tích (µm²) | Sau tích hợp<br>Số cell / diện tích (µm²) | Số net<br>nội khối | Lỗi kết nối / DRC |
|---|---:|---:|---:|---:|---:|:---:|
| `u_fsm` (`fsm_controller`) | 23,92 × 66,24 | 1584,46 | 77 / 1426,40 | 77 / 1422,59 | 123 | 0 / 0 |
| `u_bmu` (`bmu`) | 11,04 × 8,28 | 91,41 | 9 / 66,65 | 9 / 66,65 | 16 | 0 / 0 |
| `u_acsu` (`acsu`) | 47,84 × 37,26 | 1782,52 | 120 / 1715,86 | 119 / 1704,44 | 158 | 0 / 0 |
| `u_smu` (`smu_re`) | 47,84 × 37,26 | 1782,52 | 100 / 1734,91 | 98 / 1721,58 | 142 | 0 / 0 |
| `u_min_sel` (`min_selector`) | 11,96 × 66,24 | 792,23 | 69 / 683,68 | 66 / 643,69 | 115 | 0 / 0 |
| **Tổng 5 macro** | - | **6033,14** | **375 / 5627,50** | **369 / 5558,95** | **554** | **0 / 0** |

Với mỗi khối, nhóm dùng `write_lef_abstract` để xuất LEF abstract và `streamOut` để xuất GDSII. Cộng thêm 18 cell tầng top (196,15 µm², gồm cụm Output Gating và các bộ đệm clock/liên khối), toàn chip sau ECO có 387 cell active với tổng diện tích 5755,10 µm². Hình 6.6, Hình 6.7, Hình 6.8, Hình 6.9 và Hình 6.10 chụp từng khối ngay sau bước đi dây riêng (cột Sau khi đi dây ở Bảng 6.1), trong khi số cell ghi bên dưới mỗi hình là số liệu sau ECO toàn chip (cột Sau tích hợp).

![Layout khối fsm_controller trên Cadence Innovus](../diagrams/fig_6_4_macro_fsm.png)

**Hình 6.6.** Layout khối fsm_controller trên Innovus

Khối tuần tự `fsm_controller` có kích thước 23,92 × 66,24 µm, chứa 77 cell active (1422,59 µm²) và 123 net.

![Layout khối bmu trên Cadence Innovus](../diagrams/fig_6_5_macro_bmu.png)

**Hình 6.7.** Layout khối bmu trên Innovus

Khối tổ hợp `bmu` chỉ chiếm 11,04 × 8,28 µm, chứa 9 cell active (66,65 µm²) và 16 net.

![Layout khối acsu trên Cadence Innovus](../diagrams/fig_6_6_macro_acsu.png)

**Hình 6.8.** Layout khối acsu trên Innovus

Khối `acsu` chiếm 47,84 × 37,26 µm, chứa 119 cell active (1704,44 µm² sau ECO) và 158 net.

![Layout khối smu_re trên Cadence Innovus](../diagrams/fig_6_7_macro_smu.png)

**Hình 6.9.** Layout khối smu_re trên Innovus

Cùng kích thước 47,84 × 37,26 µm, khối `smu_re` chứa 98 cell active (1721,58 µm²) và 142 net.

![Layout khối min_selector trên Cadence Innovus](../diagrams/fig_6_8_macro_min_sel.png)

**Hình 6.10.** Layout khối min_selector trên Innovus

Khối tổ hợp `min_selector` nằm trong dải 11,96 × 66,24 µm, chứa 66 cell active (643,69 µm²) và 115 net.

## 6.3. Top-Level Integration and Assembly

### 6.3.1. Inter-Macro Routing

Tầng top `viterbi_top` đặt các cell còn lại (gồm cụm Output Gating và bộ đệm clock/tín hiệu) trong khoảng trống giữa các macro, cân bằng độ trễ clock tới 3 khối tuần tự (`u_fsm`: 0,195 ns, `u_acsu`: 0,173 ns, `u_smu`: 0,210 ns) trước khi đi dây liên khối. Hình 6.11 thể hiện tầng top trước khi tích hợp.

![Đi dây liên khối ở tầng top trước khi tích hợp](../diagrams/fig_6_top_intermacro_route.png)

**Hình 6.11.** Đi dây liên khối ở tầng top trước khi tích hợp

Trên Hình 6.11, các bus tín hiệu đi qua khoảng trống giữa 5 macro, kết nối ra 19 chân vào cạnh trái và 9 chân ra cạnh phải.

### 6.3.2. Top-Level Assembly and Final Layout

Sau khi hoàn tất cả 5 macro và tầng top, nhóm dùng lệnh `assembleDesign` trên Innovus để tích hợp 5 khối vào tầng top, nối lại đường nguồn `VDD`/`VSS` xuyên biên macro và chạy tối ưu setup/hold sau đi dây với biên mục tiêu `setupTargetSlack = 0,025 ns`. Tiếp đó, nhóm thực hiện một bước ECO cục bộ đổi cell `u_acsu/g1577__4319` từ `OAI21X1` sang `OAI21X2` để xóa vi phạm chuyển mức duy nhất (mục 6.5.4), đặt lại vị trí và đi dây sửa DRC cục bộ, chèn filler (`FILL64` đến `FILL1` theo chế độ điền kín khe trống), trích xuất ký sinh RC và xuất netlist cùng tệp GDSII (`physical_design/viterbi.gds` trong gói nộp, trùng từng byte với `viterbi_top_v5.gds`, độ phân giải `1000` dbu/µm). Các thiết lập đều được lưu lại bằng cấu hình Tcl để dễ tái lập và được kiểm tra trực quan trên GUI Innovus.

Toàn chip gồm 537 cell (387 active và 150 filler). Hình 6.12 thể hiện Clock Tree và Hình 6.13 thể hiện layout sau ECO.

![Đường đi Clock Tree sau tích hợp trên Cadence Innovus](../diagrams/fig_6_9_macro_cts.png)

**Hình 6.12.** Clock Tree toàn chip sau khi tích hợp trên Innovus

Do V5 không dùng clock gating, cả 57 FF `DFFRX1` đều thuộc một miền xung nhịp duy nhất. Theo `clocks_ss.rpt` ở góc SS, `max_launch_latency` toàn mạch là `0,362 ns` (`u_smu/h11_reg[7]/CK`) và `min_capture_latency` là `0,308 ns` (`u_acsu/pm_s10_reg[2]/CK`); cặp Flip-Flop giao tiếp có `max_skew` lớn nhất là `u_fsm/in_shift_reg_reg[15]/CK` (`0,316 ns`) và `u_acsu/pm_s11_reg[2]/CK` (`0,308 ns`), chênh đúng `0,008 ns` (`8 ps`).

![Layout của viterbi_top sau khi tích hợp 5 khối trên Innovus](../diagrams/fig_6_10_macro_top_assembled.png)

**Hình 6.13.** Layout của viterbi_top sau khi tích hợp 5 khối

Tổng chiều dài dây kim loại của layout ở Hình 6.13 là 10848,465 µm: `met1` chiếm 670,605 µm (6,18%), `met2` chiếm 4339,375 µm (40,00%), `met3` chiếm 3415,650 µm (31,49%), `met4` chiếm 1875,635 µm (17,29%) và `met5` chiếm 547,200 µm (5,04%).

## 6.4. Physical Verification, STA and Post-Layout Simulation

### 6.4.1. Physical Verification Checks

Toàn bộ các phép kiểm tra vật lý trên Innovus sau bước ECO và chèn filler (gồm Placement, DRC hình học, Process Antenna và Connectivity ở cả chế độ thường lẫn nghiêm ngặt `-noSoftPGConnect`) đều ghi nhận 0 vi phạm, 0 lỗi và 0 cảnh báo (chi tiết trong Bảng 6.3). Innovus kiểm tra kết nối ở mức standard cell. Tệp GDSII chứa thông tin bố trí và đi dây, trong đó các standard cell được tham chiếu theo tên. Để xem đầy đủ hình học bên trong từng cell, cần ghép thêm GDS của thư viện 9T tương ứng. Nhóm chưa thực hiện LVS độc lập ở mức transistor.

### 6.4.2. Static Timing Analysis

Phân tích thời gian tĩnh đa góc sau tích hợp với xung nhịp lan truyền (`propagated clock`, OCV) đạt 0 đường `VIOLATED` ở cả ba góc PVT tại 200 MHz:

* SS (1,62 V, 125 °C): Setup Slack = +0,118 ns (`u_fsm/in_shift_reg_reg[15]/Q` đến `u_smu/h11_reg[7]/D`).
* TT (1,80 V, 25 °C): Setup Slack = +2,048 ns.
* FF (1,98 V, 0 °C): Hold Slack = +0,177 ns (`u_fsm/state_reg[1]/Q` đến `u_fsm/state_reg[0]/D`).
* DRV và Clock Slew (cả 3 góc): 0 vi phạm `max_transition` (≤ 0,500 ns), 0 vi phạm `max_capacitance`, 0 vi phạm `pulse_width`. Slew lớn nhất trên cả 57 chân `CK` là 0,138 ns (SS), 0,093 ns (TT) và 0,068 ns (FF), đều thấp hơn giới hạn 0,150 ns.

Hình 6.14 đánh dấu critical path Setup ở góc SS trực tiếp trên layout hoàn chỉnh.

![Critical path Setup góc SS trên layout hoàn chỉnh](../diagrams/fig_6_macro_crit_path.png)

**Hình 6.14.** Critical path Setup góc SS trên layout hoàn chỉnh

Bảng 6.2 nhóm gọn các tầng logic trên critical path Setup góc SS (`view_ss`, propagated clock).

**Bảng 6.2.** Phân tích critical path Setup sau layout theo từng đoạn

| Thành phần trên critical path (`view_ss`) | Số phần tử | Độ trễ tích lũy (ns) |
|---|---:|---:|
| Launch Clock Network (`CLKBUFX8` top và `u_fsm`) | 2 | 0,314 |
| Launch FF `DFFRX1` (`u_fsm/in_shift_reg_reg[15]`) | 1 | 0,838 |
| Bộ đệm `rx_pair_1` (`CLKBUFX2`) và logic `u_bmu` | 4 | 1,607 |
| Logic cộng và chọn nhánh trong `u_acsu` | 10 | 4,045 |
| Logic chọn và cập nhật trong `u_smu` tới `h11_reg[7]/D` | 3 | 4,953 |
| Required Time (5,000 + 0,359 − 0,139 − 0,150; làm tròn STA) | - | 5,071 |
| **Setup Slack** | - | **+0,118** |

Các thành phần trên hiển thị đến 0,001 ns nên tổng tay có thể lệch 1 ps so với giá trị `Required Time = 5,071 ns` và slack `+0,118 ns` lấy trực tiếp từ STA. Với Hold tại góc FF (`view_ff`), dữ liệu từ `u_fsm/state_reg[1]/Q` qua `u_fsm/g958__2398` (`OAI22X1`) đến `u_fsm/state_reg[0]/D` lúc 0,377 ns, trong khi Required Time bằng 0,200 ns (0,139 + 0,011 + 0,050), cho Hold Slack = +0,177 ns.

Ràng buộc `set_false_path -from [get_ports rstn]` loại đường reset bất đồng bộ khỏi kiểm tra setup/hold dữ liệu; khả năng phục hồi sau reset giữa khung đã được xác nhận bằng mô phỏng RTL ở Chương 4.

### 6.4.3. Gate-Level Simulation with SDF

Nhóm xuất ba tệp SDF riêng với `propagated clock` cho từng góc (`ss.sdf`, `tt.sdf`, `ff.sdf`) và mô phỏng trên Cadence Xcelium 24.09 (cửa sổ ghi VCD 256 khung không lỗi liên tiếp dài 14,08 µs). Cả ba góc PVT đều đạt 36100/36100 lượt PASS (gồm 256 khung không lỗi, 34816 khung lỗi 1 đến 2 bit, 3 ca biên và 1025/1025 vector giảng viên), 0 lỗi timing, và nạp đủ 100,00% path delay (4192/4192) cùng 100,00% timing check (399/399).

Khi mô phỏng GLS, Xcelium dùng trường `MAXIMUM` của tệp SDF ở từng góc PVT. Hold Slack tại FF được xác định riêng bằng STA ở chế độ Early. Bảng 6.3 tổng hợp kết quả kiểm tra vật lý và mô phỏng sau layout của V5.

**Bảng 6.3.** Tổng hợp kết quả Physical Verification và SDF GLS

| Hạng mục Sign-off | Công cụ / Điều kiện | Kết quả thực tế | Kết luận |
|---|---|---|---|
| Placement / Fence | Innovus `checkPlace` | 0 vi phạm (537 instance đặt hợp lệ) | Đạt |
| DRC hình học | Innovus `verify_drc` | 0 vi phạm | Đạt |
| Process Antenna | Innovus `verifyProcessAntenna` | 0 vi phạm | Đạt |
| Connectivity (thường và nghiêm ngặt) | `verifyConnectivity` | 0 lỗi, 0 cảnh báo | Đạt |
| Max Transition / Cap / Pulse | STA ở SS, TT, FF | 0 vi phạm ở cả 3 góc | Đạt |
| Clock Max Slew | STA trên 57 chân `CK` | 0,138 / 0,093 / 0,068 ns (≤ 0,150 ns) | Đạt |
| GLS SDF (3 góc SS, TT, FF) | Xcelium, 200 MHz, 100% annot | 3/3 đạt 36100/36100 PASS (0 FAIL) | Đạt |

## 6.5. Post-Layout PPA Evaluation

### 6.5.1. Post-Layout PPA Summary and Power Analysis

Bảng 6.4 tổng hợp đầy đủ các chỉ tiêu PPA sau layout của V5 ở tần số danh định 200 MHz (cửa sổ VCD 256 khung dài 14,08 µs, gán hoạt động 477/477 net; lưu ý `verified.csv` nội bộ đặt ngưỡng tham khảo `Cell/Die < 75%`, còn đề bài chỉ yêu cầu Die ≤ 7000 µm²). Hình 6.15 đối chiếu Setup/Hold Slack qua các giai đoạn và công suất VCD khi không nạp hoặc có nạp SDF trên cả ba góc PVT.

![Biểu đồ Setup/Hold Slack và phân bổ công suất đa góc sau layout](../diagrams/fig_6_14_sta_power.png)

**Hình 6.15.** Slack qua các bước thiết kế và công suất V5 theo góc PVT

**Bảng 6.4.** Tổng hợp kết quả PPA sau layout của viterbi_top (V5)

| Nhóm chỉ tiêu | Thông số chi tiết | Giá trị đo được | Giới hạn mục tiêu |
|---|---|---:|:---:|
| **Diện tích & Dây nối** | Tổng số cell (Active + Filler) | 537 (387 active + 150 filler) | - |
| | Diện tích Standard Cell (Active) | 5755,097 µm² | - |
| | Tỷ lệ Cell / Die (89,24 × 78,20 µm) | 82,47% | Tham khảo |
| | Diện tích Chip (Die Area) | 6978,568 µm² | ≤ 7000 µm² (Đạt) |
| | Tổng chiều dài dây kim loại (`met1..met5`) | 10848,465 µm | - |
| **Thời gian tĩnh (STA)** | Setup Slack (`view_ss`, propagated) | +0,118 ns | ≥ 0 ns (Đạt) |
| | Setup Slack (`view_tt`, propagated) | +2,048 ns | ≥ 0 ns (Đạt) |
| | Hold Slack (`view_ff`, propagated) | +0,177 ns | ≥ 0 ns (Đạt) |
| **Power** | SS (1,62 V, 125 °C) | 1,23870 mW | ≤ 1,50 mW (Đạt) |
| (VCD có SDF, 256 khung) | TT (1,80 V, 25 °C) | 1,57811 mW | ≤ 1,50 mW (Chưa đạt) |
| | FF (1,98 V, 0 °C) | 1,94367 mW | ≤ 1,50 mW (Chưa đạt) |

Diện tích cell active phân rã thành: Flip-Flop `2171,02 µm²`, CTS buffer `125,69 µm²`, bộ đệm khác `318,03 µm²` và logic tổ hợp `3140,36 µm²`. Tại góc TT (`1,57811 mW`), công suất Internal chiếm `0,9492 mW` (60,15%), Switching chiếm `0,6287 mW` (39,84%) và Leakage chiếm `0,00022 mW` (0,01%). Bảng 6.5 phân rã công suất sau layout theo ba nhóm cell trên cả ba góc PVT.

**Bảng 6.5.** Phân rã công suất sau layout theo nhóm cell tại ba góc PVT

| Thành phần | SS (mW) | TT (mW) | FF (mW) | Tỷ trọng tại FF |
|---|---:|---:|---:|---:|
| Sequential | 0,4586 | 0,6399 | 0,7918 | 40,74% |
| Combinational | 0,5372 | 0,6439 | 0,7935 | 40,83% |
| Clock | 0,2429 | 0,2942 | 0,3584 | 18,44% |
| **Tổng** | **1,2387** | **1,5781** | **1,9437** | **100,00%** |

Tổng các dòng thành phần tại TT lệch `0,0001 mW` do làm tròn 4 chữ số có nghĩa. Ở góc FF, hai nhóm `Sequential` và `Clock` chiếm `59,18%` tổng công suất (`1,1502 / 1,9437 mW`). Do cả 57 Flip-Flop `DFFRX1` nhận xung clock ở mỗi chu kỳ kể cả khi dữ liệu không đổi, các biện pháp chỉ giảm chuyển mạch trên đường dữ liệu có phạm vi cải thiện hạn chế.

Để lý giải mức tăng từ TT (`1,80 V`) lên FF (`1,98 V`), dựa trên biểu thức công suất động $P_{\mathrm{sw}} \approx \alpha C V_{\mathrm{DD}}^2 f$ đã nêu ở Chương 2, khi giữ nguyên tần số và giả sử $\alpha C$ gần như không đổi:

```math
\frac{P_{\mathrm{sw,FF}}}{P_{\mathrm{sw,TT}}} \approx (1{,}98 / 1{,}80)^2 = 1{,}21 \qquad \text{(6.1)}
```

Tỷ số (6.1) dự báo tăng điện áp nguồn `10,00%` làm Switching Power tăng khoảng `21,00%`. Kết quả đo thực tế tăng `20,68%` (từ `0,62867` lên `0,75868 mW`), gần sát mức dự báo theo bình phương điện áp; tổng công suất tăng `23,16%` (từ `1,57811` lên `1,94367 mW`) do công suất Internal và đặc tính cell đồng thời biến thiên theo góc PVT và nhiệt độ.

Bảng 6.6 liệt kê diện tích và công suất của từng khối ở TT và FF với VCD có SDF.

**Bảng 6.6.** Diện tích và công suất từng khối sau layout với VCD có SDF

| Khối | Cell active | Diện tích (µm²) | TT (mW) | FF (mW) |
|---|---:|---:|---:|---:|
| `u_acsu` | 119 | 1704,438 | 0,5186 | 0,6432 |
| `u_smu` | 98 | 1721,578 | 0,4616 | 0,5650 |
| `u_fsm` | 77 | 1422,587 | 0,3761 | 0,4648 |
| `u_min_sel` | 66 | 643,687 | 0,09464 | 0,1148 |
| `u_bmu` | 9 | 66,654 | 0,01636 | 0,01993 |
| Logic tại top (ước tính phần còn lại) | 18 | 196,153 | 0,1108 | 0,1359 |
| **Toàn mạch** | **387** | **5755,097** | **1,57811** | **1,94367** |

Hai khối `u_acsu` (`33,09%` FF, `32,86%` TT) và `u_smu` (`29,07%` FF, `29,25%` TT) cộng lại chiếm `62,16%` công suất tại FF (`62,11%` tại TT). Xét theo kiến trúc RTL ở Chương 5, `u_acsu` chạy bốn nhánh ACS song song với PM 3 bit và BM 2 bit đã thu gọn phép cộng, nên giảm thêm bộ cộng dễ làm phát sinh logic chọn toán hạng. Khối `u_smu` dùng Register Exchange 24 FF phải cập nhật dữ liệu qua các MUX ở mỗi bước giải mã; `u_fsm` dịch thanh ghi 16 bit qua 8 chu kỳ; còn cụm Output Gating đặt tại `viterbi_top` chỉ cô lập các chân đầu ra chính trong khi bộ so sánh bên trong `u_min_sel` vẫn hoạt động.

Bảng 6.7 đối chiếu ba phương pháp ước lượng công suất trên cùng layout V5 (cửa sổ VCD 14,08 µs).

**Bảng 6.7.** Công suất toàn mạch theo phương pháp phân tích sau layout (mW)

| Phương pháp ước lượng | SS | TT | FF |
|---|---:|---:|---:|
| Vectorless | 1,10140 | 1,44606 | 1,77885 |
| VCD không SDF (359709 đổi giá trị) | 1,10624 | 1,41937 | 1,74293 |
| VCD có SDF từng góc (khoảng 486226 đến 488005 đổi giá trị) | 1,23870 | 1,57811 | 1,94367 |

Để xác định nhóm cell chịu ảnh hưởng mạnh nhất khi đưa trễ sau đi dây vào mô phỏng, Bảng 6.8 phân rã chênh lệch giữa VCD không SDF và có SDF tại hai góc vượt ngưỡng TT và FF.

**Bảng 6.8.** Phân rã mức tăng công suất khi nạp SDF tại TT và FF (µW)

| Nhóm cell | TT không SDF | TT có SDF | ΔTT | FF không SDF | FF có SDF | ΔFF |
|---|---:|---:|---:|---:|---:|---:|
| Sequential | 626,4 | 639,9 | +13,5 | 773,3 | 791,8 | +18,5 |
| Combinational | 498,8 | 643,9 | +145,1 | 611,3 | 793,5 | +182,2 |
| Clock | 294,2 | 294,2 | 0,0 | 358,3 | 358,4 | +0,1 |
| **Tổng** | **1419,4** | **1578,1** | **+158,7** | **1742,9** | **1943,7** | **+200,7** |

Tổng ba nhóm tại TT có SDF lệch `0,1 µW` do làm tròn báo cáo. Khi nạp SDF, tổng công suất tăng `+132,46 µW` ở SS, `+158,74 µW` ở TT và `+200,74 µW` ở FF, trong khi nhóm `Clock` hầu như không đổi (tối đa `+0,1 µW`). Nhóm `Combinational` chiếm `91,41%` mức tăng tại TT (`+145,1 µW`) và `90,76%` tại FF (`+182,2 µW`). Kết quả này cho thấy tác động của độ trễ tập trung ở logic tổ hợp, nơi chênh lệch thời điểm tín hiệu đến các ngõ vào có thể gây chuyển mạch trung gian trước khi đầu ra ổn định; tuy nhiên, quy trình đo hiện tại chưa tách riêng được phần công suất do glitch.

### 6.5.2. Pre-Layout vs. Post-Layout Comparison

Bảng 6.9 đối chiếu kết quả trước layout (Genus giữ phân cấp) và sau layout (Innovus 5 khối macro) của V5 tại 200 MHz.

**Bảng 6.9.** So sánh trước và sau layout của V5 tại 200 MHz

| Thông số | Trước layout (Genus / Pre-Place) | Sau layout (Innovus 5 macro) | Thay đổi |
|---|---:|---:|---:|
| Số cell active | 344 | 387 | +12,50% |
| Diện tích cell active (µm²) | 5279,00 | 5755,10 | +9,02% |
| Setup Slack góc SS (ps) | +513,0 | +118,0 | −395,0 ps |
| Power SS Vectorless (mW) | 1,21392 | 1,10140 | −9,27% |
| Power TT VCD không SDF (mW) | 0,94830 | 1,41937 | +49,67% |

Tại TT, khi dùng VCD không SDF, công suất tăng từ `0,94830 mW` trước layout lên `1,41937 mW` sau layout, chênh lệch `471,07 µW` (`49,67%`). Số cell active tăng từ 344 lên 387. Thiết kế sau layout có 39 bộ đệm và đã tính đến điện dung trích xuất từ `10848,47 µm` dây trên các lớp met1 đến met5. Tại TT, toàn bộ Clock Tree sau layout tiêu thụ `294,2 µW`. Phép so sánh này chưa tách riêng đóng góp của từng yếu tố vào mức tăng trên.

Khi chưa tính độ trễ theo SDF, công suất tại TT vẫn dưới `1,50 mW`, còn tại FF đã lên tới `1,74293 mW`. Khi dùng VCD từ mô phỏng có SDF, công suất tại TT tăng thêm `158,74 µW` lên `1,57811 mW`. Logic tổ hợp chiếm `91,41%` phần tăng thêm này (Bảng 6.8).

### 6.5.3. Block-Level Timing before Assembly

Khi triển khai riêng từng macro, Innovus tính đến độ trễ của phần đường truyền bên ngoài khối. Bảng 6.10 liệt kê diện tích cell và slack của từng khối trước khi tích hợp.

**Bảng 6.10.** Kết quả STA của từng khối trước khi tích hợp

| Macro | Diện tích (µm²) | Endpoint (Late, SS) | Late SS (ps) | Early FF (ps) |
|---|---:|---|---:|---:|
| `fsm_controller` | 1426,40 | `rx_pair[0]` | −298 | +92 |
| `bmu` | 66,65 | `bm_01[1]` | +46 | +367 |
| `acsu` | 1715,86 | `pm_s11[1]` | −386 | +77 |
| `smu_re` | 1734,91 | `h11_reg[3]/D` | −71 | +52 |
| `min_selector` | 683,68 | `output_data[5]` | +925 | +806 |

Các slack âm ở `fsm_controller`, `acsu` và `smu_re` được tính theo các ràng buộc tại biên khối do `deriveTimingBudget` xác định. Sau khi tích hợp và tối ưu toàn chip, thiết kế đạt Setup Slack nhỏ nhất +118,0 ps (SS) và Hold Slack nhỏ nhất +177,0 ps (FF, trên đường nội khối u_fsm).

### 6.5.4. ECO for Max Transition Violation

Sau lần tích hợp đầu tiên của V5, toàn bộ các phép kiểm tra hình học, kết nối, placement, antenna, setup, hold và 3/3 GLS đa góc đều đạt, nhưng `max_transition_ss` báo đúng một net do cell `u_acsu/g1577__4319` (`OAI21X1`) lái bị vượt 12 ps (`0,512 / 0,500 ns`). Nhóm thực hiện một ECO cục bộ nâng cell này lên `OAI21X2` và chạy lại toàn bộ sign-off. Bảng 6.11 so sánh trước và sau ECO.

**Bảng 6.11.** So sánh trước và sau ECO sửa vi phạm Max Transition

| Chỉ tiêu | Trước ECO (`OAI21X1`) | Sau ECO (`OAI21X2`) | Thay đổi |
|---|---:|---:|---:|
| Diện tích active (µm²) | 5749,38 | 5755,10 | +5,71 µm² |
| Vi phạm `max_transition_ss` | 1 net (`0,512 ns`) | 0 vi phạm | Đã xử lý |
| Setup Slack SS (ps) | +126,0 | +118,0 | −8,0 ps |
| Hold Slack FF (ps) | +177,0 | +177,0 | 0 ps |
| Power SS (mW) | 1,23483 | 1,23870 | +3,88 µW |
| Power TT (mW) | 1,56664 | 1,57811 | +11,47 µW |
| Power FF (mW) | 1,93089 | 1,94367 | +12,79 µW |

Sau khi thay `OAI21X1` bằng `OAI21X2` tại `u_acsu/g1577__4319`, nhóm hiệu chỉnh vị trí cell, đi dây lại và trích xuất lại RC. Thiết kế hết vi phạm chuyển mức và không phát sinh lỗi DRC, Antenna hay Placement. Setup Slack tại SS giảm từ `+126,0 ps` xuống `+118,0 ps`, diện tích tăng `5,71 µm²` và công suất tăng từ `3,88` đến `12,79 µW` tùy góc PVT. Các chênh lệch này phản ánh toàn bộ bước ECO. Kết quả đo chưa tách riêng ảnh hưởng của điện dung đầu vào cell và điện dung dây. GLS có SDF vẫn đạt 36100/36100 PASS ở cả ba góc với 100,00% annotation.
