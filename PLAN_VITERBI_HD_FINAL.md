# Kế hoạch thực nghiệm chính thức — Viterbi Decoder trên SKY130 HD

> Chạy lại sạch toàn bộ `V1–V6` trên một thư viện duy nhất (`sky130_fd_sc_hd`) trong workspace mới `~/Documents/Viterbi_Final/`. Không chỉnh sửa 3 workspace cũ: `Viterbi_Decoder/`, `Viterbi_PPA_hMGT18/`, `Viterbi_HD_xGTSXxlq/`.

---

## 1. Mục tiêu & Ràng buộc chốt

| Hạng mục | Chỉ tiêu | Ghi chú |
|---|---|---|
| Công nghệ / Thư viện | SKY130 130 nm / `sky130_fd_sc_hd` | Một hệ quy chiếu duy nhất cho `V1–V6` |
| Tần số / Chu kỳ clock | 200 MHz / 5,00 ns | Giữ nguyên cho toàn bộ synthesis và layout |
| Diện tích die | ≤ 7000 µm² | Điểm xuất phát `V6`: 82,34 × 82,96 = 6830,93 µm² |
| Mật độ active cell | Active Cell Area / Die Area < 75% | Không tính filler và well-tap |
| Công suất `SS / TT / FF` | ≤ 1,50 mW tại từng corner | Bỏ mục tiêu nâng cao `< 1,2 mW` |
| Timing (Setup / Hold) | Slack ≥ 0 ns | Trên cả `SS`, `TT` (setup) và `FF` (hold) |
| Max Transition | ≤ 0,50 ns | Kiểm tra `report_constraint -all_violators` |
| Kiến trúc layout | 5 khối phân cấp | `u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel` |
| Đặc tả giao thức | 6 port, `MSB-first`, 9 / 10 / 11 chu kỳ | Giữ nguyên quy tắc tie-breaking |
| RTL System Test | 36116/36116 PASS | 5 nhóm, gồm 1025 lượt Group 5 |
| Exhaustive RTL | 65536/65536 PASS | So khớp golden model, thống kê riêng |
| GLS sau synthesis và sau layout | 36100/36100 PASS mỗi lượt | Báo riêng Group 5 và kiểm tra đủ số mẫu |
| DRC & Antenna | 0 vi phạm | Sau routing và bù filler |
| Connectivity & LVS | Kiểm tra đầy đủ, ghi rõ giới hạn PDK | Không sửa PDK gốc |
| Workspace cũ | Giữ nguyên 3 thư mục gốc | `Viterbi_Decoder`, `Viterbi_PPA_hMGT18`, `Viterbi_HD_xGTSXxlq` |

---

## 2. Chuẩn hóa chuỗi phiên bản V1–V6

| Version | Tên phương án | Thay đổi chính | Đối chứng trực tiếp |
|---|---|---|---|
| `V1` | Baseline | PM 5 bit (`INIT=16`), SMU 32 bit, comparator tree | — |
| `V2` | PM Width Reduction | PM 5 → 3 bit (`INIT=4`) | `V1` |
| `V3` | SMU Optimization | SMU 32 → 24 bit (bỏ 2 bit LSB suy từ trạng thái) | `V2` |
| `V4` | Parallel Comparator | Thay comparator tree bằng so sánh song song | `V3` |
| `V5` | Output Gating | Giữ `output_data` ở 0 trong reset, ST_LOAD và ST_DECODE | `V4` |
| `V6` | Automatic Clock Gating | Giữ nguyên RTL `V5`, bật Clock Gating trong Genus | `V5` |

```text
V1 ─► V2 ─► V3 ─► V4 ─► V5 ─► V6 (Clock Gating) ─► Layout 5 khối ─► P0 ─► P1 ─► P2
```

> **Lưu ý:** Toàn bộ `V1 → V6` là chuỗi 6 mốc tích lũy tuyến tính trên một thư viện duy nhất (`sky130_fd_sc_hd`). Báo cáo sẽ làm lại hoàn toàn trên thư viện này.

---

## 3. Tổng quan tiến độ & Phạm vi ưu tiên

| Nhóm | Nội dung | Phạm vi | Công cụ | Quyết định |
|---|---|---|---|---|
| **A** | Chuẩn hóa workspace, PVT, SDC, PDK và script | Toàn bộ | Bash, Python | Bắt buộc |
| **B** | RTL Verification | `V1–V6` (tinh gọn theo bảng Mục 5) | Verilator, Yosys, QuestaSim | Bắt buộc |
| **C** | Hierarchical Logic Synthesis | `V1–V6` | Cadence Genus | Bắt buộc |
| **D** | Post-Syn GLS (unit-delay) & Pre-Place Power | `V1–V6` | Xcelium, Innovus | Bắt buộc |
| **E** | Hierarchical Physical Design (5 khối) | `V6` (chỉ `V6`) | Cadence Innovus | Bắt buộc |
| **F** | Post-Route Optimization (`P0 → P1 → P2`) | `V6` | Cadence Innovus | Bắt buộc |
| **G** | Kiểm chứng sau layout (STA, GLS SDF, DRC, LVS) | `V6-P0`, `V6-P1`, `V6-P2` (và `V6-Final`) | Innovus, Xcelium, Pegasus, KLayout | Bắt buộc |
| **H** | Checkpoint, hình ảnh nguồn & bảng tổng hợp | Toàn bộ | Cadence GUI, KLayout, Python | Bắt buộc |
| **I** | Full layout `V1–V5` | — | — | Không chạy. V1–V5 dừng sau GLS và đo power trước placement ở bước D. |
| **J** | Kiến trúc mới / PDK mới | — | — | Không thực hiện |
| **K** | Cập nhật báo cáo & đóng gói ZIP | — | — | Sau khi duyệt kết quả |

---

## 4. Giai đoạn A — Chuẩn hóa môi trường, PVT, SDC & PDK

### 4.1. Cấu trúc workspace `~/Documents/Viterbi_Final/`

| Thư mục | Nội dung |
|---|---|
| `common/{constraints,scripts,tb,config}/` | SDC, Tcl dùng chung, testbench, golden model, file cấu hình phiên bản |
| `common/tb/instructor/` | Sao chép nguyên bản `tb/instructor/input.txt` và `tb/instructor/output.txt` từ dự án. Đối chiếu SHA-256 và giữ đường dẫn `tb/instructor/` khi chạy RTL và GLS. |
| `V1_baseline/` … `V6_clock_gating/` | RTL, log verify, báo cáo synthesis, netlist/SDC, post-syn VCD |
| `physical_design/{V6_P0,V6_P1,V6_P2,V6_final}/` | Checkpoint `.enc.dat`, SDF, báo cáo P&R/STA/Power, GDS |
| `verification/` | Database coverage, log exhaustive, báo cáo KLayout và Pegasus LVS |
| `diagrams/`, `results/`, `README.md` | Hình ảnh GUI gốc, CSV tổng hợp, checksum đầu vào và phiên bản công cụ |

### 4.2. Điều kiện PVT & SDC thống nhất

| Corner | Process | Voltage | Temperature | Mục đích |
|---|---|---:|---:|---|
| `SS` | Slow-Slow | 1,60 V | 100 °C | Setup, Power |
| `TT` | Typical-Typical | 1,80 V | 25 °C | Nominal PPA |
| `FF` | Fast-Fast | 1,95 V | −40 °C | Hold, Power |

| Constraint SDC | Giá trị | Ghi chú |
|---|---|---|
| `create_clock` | 5,00 ns (200 MHz) | Chân `clk` |
| `clock_uncertainty` (setup / hold) | 0,15 ns / 0,05 ns | Dùng chung mọi phiên bản |
| `clock_transition` | 0,10 ns | Ideal trước CTS |
| `input_delay` / `output_delay` | 0,50 ns / 0,50 ns | Trừ `clk`, `rstn` ở đầu vào |
| `set_load` / `max_transition` | 20 fF / 0,50 ns | Toàn bộ output / current_design |
| `set_driving_cell` | `sky130_fd_sc_hd__buf_2` | Trừ `clk` |
| Reset (`rstn`) | `set_false_path -from [get_ports rstn]` | Rà soát thêm phạm vi recovery/removal |

### 4.3. Kiểm soát script & đặc thù PDK `sky130_fd_sc_hd`

| Hạng mục | Rủi ro đã gặp | Phương án xử lý |
|---|---|---|
| Chạy thử (Pilot) `V6` trước | Phát hiện sớm lỗi Liberty/ICG/PDK trước khi chạy hàng loạt | Kiểm tra 6 tệp RTL của V6 trùng V5, chạy synthesis, đối chiếu hai chế độ GLS theo D1 và place thử `fsm_controller` để chốt cấu hình rồi mới chạy `V1–V6` |
| Cờ bật Clock Gating trong `syn.tcl` | Script cũ dựa vào tên thư mục nên đổi số phiên bản có thể làm mất ICG | Trong bản sao script, đặt `ENABLE_CG=0` cho V1–V5 và `ENABLE_CG=1` cho V6. Kiểm tra ICG trong netlist và báo cáo Genus trước khi chạy layout. |
| `sdfrtp_1` (`SCD/SCE`) ở `V6` | Phải tách Liberty tạm khi place `fsm_controller` | Kiểm tra trước: chọn giữ `sdfrtp_1` (kèm Liberty tạm có ghi chú) hoặc `dont_use sdfrtp*` (Liberty gốc) |
| Liberty CCS noise | Cảnh báo `TECHLIB-1173/1175/1256` | Ghi nhận cảnh báo khi đọc Liberty gốc; tách riêng bản chẩn đoán nếu cần |
| QRC & tech LEF | Cảnh báo width `met5` | Đối chiếu thông số metal giữa `.tlef` và `sky130qrc.tch` |
| Well tap & `VGND` connectivity | Các vùng `pwell` của `VNB` và tap trong LEF có thể rời nhau dù substrate liên tục trên GDS | Chèn `tapvpwrvgnd_1` ngay từ Floorplan; kiểm tra riêng soft PG và lớp kim loại |
| LVS model & GDS stream-out | `special_nfet_01v8`, đơn vị W/L, layer map | Kiểm tra checksum đầu vào, giữ PDK gốc, chỉ map model ở lượt chẩn đoán |

---

## 5. Giai đoạn B — RTL Verification (tinh gọn)

| Kiểm tra | `V1` | `V2, V3, V4` | `V5` | `V6` | Điều kiện đạt |
|---|:---:|:---:|:---:|:---:|---|
| B1. Verilator lint | ✓ | ✓ | ✓ | Đối chiếu `sha256sum` với `V5` | 0 error, 0 warning |
| B2. Yosys structural check | ✓ | ✓ | ✓ | — | 0 latch, 0 lỗi kết nối |
| B3. Unit testbench | ✓ | — | ✓ | — | 0 FAIL |
| B4. System testbench (Group 1–5) | ✓ | ✓ | ✓ | Theo V5 nếu RTL trùng | 36116 PASS, 0 FAIL |
| B5/B8. Exhaustive + Golden model | ✓ | ✓ | ✓ | — | 65536/65536 |
| B6. Kiểm tra PM overflow | — | `V2–V4` | ✓ | — | 0 overflow |
| B7. Protocol 9 / 10 / 11 chu kỳ | ✓ | ✓ | ✓ | — | Đúng chu kỳ |
| B9. Code coverage (5 loại) | ✓ | — | ✓ | — | Đủ Statement/Branch/FSM/Cond/Expr |
| B10. Waveform `16'hEF52 → 8'h9A` | ✓ | — | ✓ | — | Khớp đặc tả |

> Lưu thêm thống kê PM lớn nhất theo từng bước và các trường hợp tie-breaking của `V1`, `V5`.

### 5.1. Group 5 – Instructor Test Vectors

Giữ nguyên Group 1–4. Trong `tb_viterbi_top.v`, Group 5 dùng `run_single_frame` để kiểm tra `output_done` và `output_data`. Dùng cùng logic Group 5 cho các testbench có độ rộng PM và SMU khác nhau.

| Nhóm RTL | Nội dung | Số lượt |
|---|---|---:|
| 1 | Khung EF52, C0–C12 | 13 |
| 2 | Toàn bộ bản tin 8 bit không lỗi | 256 |
| 3 | Lỗi 1 bit và 2 bit | 34816 |
| 4 | Các trường hợp biên và FFFF | 6 |
| 5 | Bộ vector của giảng viên | 1025 |
| **Tổng** | **Mỗi lượt chạy RTL System Test** | **36116** |

Group 5 đọc theo từng cặp dòng nhị phân (`%b`). `input.txt` chứa khung nhận 16 bit, `output.txt` chứa kết quả kỳ vọng 8 bit. Giữ cả hai dòng cuối trùng nhau. Báo 1025 lượt kiểm tra trên 1024 đầu vào khác nhau. Giữ nguyên định dạng hex và chiều đọc file của Group 2.

Với cả RTL và GLS, kiểm tra số dòng, độ rộng và ký tự nhị phân trước khi chạy. Chỉ ghi PASS khi đủ số lượt từng nhóm, không có lỗi và có tổng kết cuối. Lưu số dòng, đầu vào, kết quả kỳ vọng và kết quả DUT khi sai. Khi tạo workspace mới, kiểm tra từng testbench đã có Group 5 trước khi dùng.

---

## 6. Giai đoạn C & D — Logic Synthesis, Post-Syn GLS & Pre-Place Power

### 6.1. Cấu hình Genus thống nhất (Giai đoạn C)

| Thông số Genus | Giá trị |
|---|---|
| Mapping library / Mode | `sky130_fd_sc_hd__ss_100C_1v60.lib` / Hierarchical (`auto_ungroup none`) |
| Effort (`generic / map / opt`) | `high / high / high` |
| Automatic Clock Gating | Chỉ bật cho `V6` (`ENABLE_CG=1`, `lp_clock_gating_min_flops = 4`) |
| Báo cáo bắt buộc | `qor`, `area`, `power`, `gates`, `timing`, `reg2reg`, `reg2out`, `in2reg`, `check_timing_intent` (unconstrained paths), `clock_gating` + `cg_setup` + `cg_hold` (`V6`), netlist + SDC |

### 6.2. Đại lượng giải thích nguyên nhân (Mục C4)

| Phương pháp | Đại lượng cần trích xuất từ báo cáo |
|---|---|
| PM Width Reduction (`V1 → V2`) | FF của `u_acsu`, diện tích adder/comparator, số cell |
| SMU Optimization (`V2 → V3`) | FF thực tế sau mapping, diện tích và power `u_smu` |
| Parallel Comparator (`V3 → V4`) | Logic depth, `Reg-to-Output`, `Reg-to-Reg` |
| Output Gating (`V4 → V5`) | Số lần chuyển trạng thái đầu ra, power `u_min_sel` |
| Clock Gating (`V5 → V6`) | Số ICG, số gated FF, clock activity, area và power |

### 6.3. Post-Synthesis GLS & Pre-Place Power (Giai đoạn D)

| Hạng mục | Cấu hình chốt | Lưu ý quan trọng |
|---|---|---|
| Chế độ GLS (D1) | **Unit-delay** cho cả `V1–V6` (sau khi đối chiếu chẩn đoán) | Chạy đối chiếu zero-delay vs unit-delay trên `V6` ở bước pilot; không quy kết nguyên nhân trước khi kiểm chứng, ghi rõ kết quả thực tế nếu zero-delay sai/cảnh báo |
| Tiêu chí GLS (D1) | 36100 PASS, 0 FAIL trên từng netlist V1–V6, không X/Z khi chốt, đúng reset/enable và ICG nếu có | Group 5 phải đạt 1025/1025 |
| Workload `Continuous` (D2) | 256 khung liên tục, khoảng cách 11 chu kỳ | Chạy cho cả `V1–V6` |
| Workload `Idle` (D2) | `II = 22` chu kỳ (11 hoạt động + 11 nghỉ, duty cycle 50%, 256 khung) | Chỉ chạy cho `V5` và `V6` để đánh giá ICG |
| Đo power (D3) | VCD riêng từng netlist; tách Internal / Switching / Leakage và từng khối | Tách riêng cột `Genus_SS_vectorless` và `PrePlace_VCD_{SS,TT,FF}`; kiểm tra annotation coverage |

**Testbench GLS dùng chung cho D1 và G6.** Trước khi chạy, bổ sung Group 5 vào bản sao testbench GLS trong workspace mới. Sau các kiểm tra hiện có, gọi `run_frame` cho từng cặp vector ở mục 5.1. Kiểm tra qua các port của DUT, đếm PASS/FAIL riêng và cộng lỗi vào `total_fail`. Ghi đúng chế độ delay và corner trong log.

GLS kiểm tra 256 khung không lỗi, 34816 khung có lỗi, 3 trường hợp biên và 1025 vector của giảng viên, tổng cộng 36100 lượt. Chênh lệch 16 lượt so với RTL do GLS không đếm riêng 13 mốc EF52 và chỉ có 3 thay vì 6 kiểm tra biên.

**Cửa sổ power.** Chỉ thu activity của 256 khung thuộc workload đã chọn. Chạy Group 5 sau `$dumpoff` và giới hạn thời gian đọc VCD đúng cửa sổ đo. Không gộp Group 5 vào Continuous hoặc Idle. Lượt Idle phục vụ đo power, không cần lặp lại Group 5 riêng.

---

## 7. Giai đoạn E & F — Physical Design (`V6`) & Post-Route Opt

### 7.1. Phạm vi & Vá lỗi sẵn trong script E

| Hạng mục | Quy định chốt |
|---|---|
| Phiên bản chạy Full Layout | Chỉ **`V6`** (5 khối: `u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel`) |
| Vai trò đối chứng | Chương 5 đối chứng Front-End (`V1 → V6` trước layout) · Chương 6 đối chứng Back-End (`V6-P0 → V6-P1 → V6-P2` sau layout), không so sánh chéo 2 tầng |
| Tham số CTS & tối ưu | `usefulSkew = false`, buffer `{clkbuf_2/4/8/16}`, inverter `{clkinv_1/2/4/8}`, `target_max_trans = 0,30 ns`, `target_skew = 0,15 ns` |
| Chèn well-tap | Chèn `tapvpwrvgnd_1` ngay từ bước Floorplan/Partition (không để vá sau) |
| Xuất SDF sau layout | Dùng **propagated clock** thực (bỏ `-ideal_clock_network`) |
| Kiểm tra `addRing` | Đọc log `01_plan_and_partition.log`, yêu cầu 0 cảnh báo `IMPPP-220/4051`; chỉnh offset/margin hoặc bỏ ring ngay từ đầu để khớp hình thực tế |
| Kích thước die & 5 fence cho `V6` | `82,34 × 82,96 = 6830,93 µm² ≤ 7000 µm²`, phân bổ 5 fence cho `u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel` |

### 7.2. Chuỗi checkpoint bắt buộc (Giai đoạn E)

| ID | Bước | Checkpoint | ID | Bước | Checkpoint |
|---|---|---|---|---|---|
| E1 | Design Import | `00_init` | E7 | Block CTS | `06_cts` |
| E2 | Floorplanning & Well-tap | `01_floorplan` | E8 | Block Routing | `07_route` |
| E3 | Pin Assignment | `02_pins` | E9 | Top-Level Implementation | `08_top` |
| E4 | Power Planning | `03_power` | E10 | Chip Assembly | `09_assembly` |
| E5 | Partitioning (5 khối) | `04_partition` | E11 | Post-Route Optimization | `10_postroute` |
| E6 | Block Placement | `05_place` | E12 | RC Extraction & STA | `11_extracted` |

### 7.3. Post-Route Optimization trên `V6` (Giai đoạn F)

| Phiên bản | Thay đổi | Yêu cầu lưu / quyết định |
|---|---|---|
| `V6-P0` | Post-route reference | Xuất `report_ccopt_clock_trees` làm cơ sở chọn buffer |
| `V6-P1` | Clock Buffer Downsizing | Chọn buffer theo CTS thực tế của `V6-P0` (không mặc định 3 buffer cũ); xuất `report_ccopt_clock_trees` trước và sau |
| `V6-P2` | Post-Route Power Optimization | Tối ưu dynamic power bằng VCD và timing slack |

> **Tiêu chí chốt `V6-Final`:** Chạy G1–G7 cho từng mốc. Trong các bản đạt mục tiêu PPA và kiểm tra G1–G7, ưu tiên bản có max(Power SS, TT, FF) thấp nhất. Chạy G8–G10 trên bản được chọn. Nếu còn vi phạm, ghi rõ giới hạn và chưa kết luận sign-off.
> **Chỉ số ghi nhận cho `P0 / P1 / P2`:** Cell area, Die area, Setup/Hold WNS & TNS, Clock skew, Insertion delay, CTS+ICG / FF / Combinational / Total power (`SS/TT/FF`), Wirelength, Max transition violations, DRC, Antenna.

---

## 8. Giai đoạn G — Kiểm chứng sau layout & Quy chuẩn đo

| ID | Kiểm tra | `V6-P0` | `V6-P1` | `V6-P2` |
|---|---|:---:|:---:|:---:|
| G1 | Placement (`checkPlace`) | ✓ | ✓ | ✓ |
| G2 | DRC (`verify_drc`) | ✓ | ✓ | ✓ |
| G3 | Antenna (`verifyProcessAntenna`) | ✓ | ✓ | ✓ |
| G4 | Connectivity (mặc định & `-noSoftPGConnect`) | ✓ | ✓ | ✓ |
| G5 | STA (`SS / TT / FF`, OCV, propagated clock) | ✓ | ✓ | ✓ |
| G6 | GLS SDF tại SS, TT, FF. Mỗi corner cần 36100/36100 PASS, gồm 1025/1025 Group 5. Kiểm tra cả path và timing-check annotation. | ✓ | ✓ | ✓ |
| G7 | Power (`SS / TT / FF`, VCD riêng từng corner) | ✓ | ✓ | ✓ |
| G8 | Export GDS *(chỉ trên `V6-Final`)* | *(nếu chọn)* | *(nếu chọn)* | *(nếu chọn)* |
| G9 | KLayout kiểm tra rail & well *(chỉ trên `V6-Final`)* | *(nếu chọn)* | *(nếu chọn)* | *(nếu chọn)* |
| G10 | Pegasus LVS nguyên bản + alias chẩn đoán *(chỉ trên `V6-Final`)* | *(nếu chọn)* | *(nếu chọn)* | *(nếu chọn)* |

> **Quy tắc đo power sau layout (G11):** Extract RC postRoute · propagated clock · SDF riêng từng corner · GLS riêng từng corner (kiểm tra đủ `% path annotation` và `% timing-check annotation` ở cả `SS / TT / FF`) · VCD riêng từng phiên bản và từng corner (256 khung, cùng thời gian đo) · kiểm tra activity annotation coverage. **Connectivity & LVS (G12):** Giữ PDK gốc, ghi rõ giới hạn `VGND`/pwell và `special_nfet_01v8` nếu vẫn xuất hiện.

---

## 9. Giai đoạn H — Hình ảnh nguồn & Bảng kết quả đầu ra

### 9.1. Danh mục hình ảnh nguồn (gọn 13 hình chính)

| STT | Nội dung hình | Phiên bản | Công cụ |
|---|---|---|---|
| 1 | Schematic Baseline | `V1` | Genus |
| 2 | Schematic viterbi_top và 5 khối | `V6` | Genus |
| 3 | ICG và kết nối thực tế sau mapping | `V6` | Genus |
| 4 | Floorplan, I/O Pin & Partition 5 khối *(gộp)* | `V6` | Innovus |
| 5 | Power Grid (có well-tap) | `V6` | Innovus |
| 6 | Placement (sau `place_opt_design`) | `V6` | Innovus |
| 7 | Clock Tree (CTS) | `V6` | Innovus |
| 8 | Layout chi tiết từng khối (5 khối) | `V6` | Innovus |
| 9 | Top-Level Inter-Macro Routing | `V6` | Innovus |
| 10 | Final Chip Assembly (5 khối) | `V6-Final` | Innovus |
| 11 | Highlight Critical Path (`SS`) | `V6-Final` | Innovus |
| 12 | Waveform GLS SDF `16'hEF52 → 8'h9A` | `V6-Final` | SimVision |
| 13 | Layout GDSII cuối cùng | `V6-Final` | KLayout |

### 9.2. Danh mục bảng kết quả đầu ra (`T1–T12`)

| ID | Nội dung bảng | Chương dự kiến |
|---|---|---|
| `T1` | Cấu hình thư viện, PVT và SDC | Chương 5 |
| `T2` | Kết quả RTL theo 5 nhóm, exhaustive riêng. Ghi rõ nếu V6 kế thừa RTL V5. | Chương 4–5 |
| `T3` | Synthesis PPA V1–V6, tách vectorless và pre-place VCD. Ghi kết quả GLS và Group 5 từng netlist. | Chương 5 |
| `T4` | Critical Path theo từng phiên bản | Chương 5 |
| `T5` | Area và Power từng module | Chương 5 |
| `T6` | Hiệu quả Clock Gating (`V5` vs `V6`, Continuous & Idle) | Chương 5 |
| `T7` | Floorplan và phân bố diện tích 5 khối (`V6`) | Chương 6 |
| `T8` | Post-layout PPA `V6-P0 → V6-P1 → V6-P2` (kèm CTS trước/sau `P1` và chốt `V6-Final`) | Chương 6 |
| `T9` | Thành phần Power `V6-Final` theo `SS / TT / FF` | Chương 6 |
| `T10` | Physical Verification và GLS SDF theo mốc V6-P0/P1/P2 và corner, gồm kết quả riêng Group 5 | Chương 6 |
| `T11` | Kết quả Connectivity & LVS trên `V6-Final` (kèm giới hạn PDK) | Chương 6 |
| `T12` | Đối chiếu `V6-Final` với yêu cầu đề bài | Chương 7 |
