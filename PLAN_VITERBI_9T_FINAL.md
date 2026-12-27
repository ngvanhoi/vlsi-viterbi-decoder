# Kế hoạch thực nghiệm Viterbi Decoder trên SKY130 SCL 9T

> **Đã chuẩn bị đợt 4A. Chờ duyệt 4B.** V1–V5 dùng 9T nguyên bản. V6 kế thừa netlist Pilot có 3 `ICGPRECX1`. Chỉ layout V6. Kích thước ở mục 7 là đề xuất, chưa chạy P&R.

Dùng bộ thư viện giảng viên cung cấp trong `pdk130.zip` và `sky130_scl_9T.v`. Tên `sky130_scl_9T_2025_10` là quy ước nội bộ theo tháng tạo Liberty. Chưa xác định mã release chính thức.

Giữ nguyên [kế hoạch HD](PLAN_VITERBI_HD_FINAL.md), workspace HD `~/Documents/Viterbi_Final/` và các thư mục cũ `Viterbi_Decoder/`, `Viterbi_PPA_hMGT18/`, `Viterbi_HD_xGTSXxlq/`. Mọi thay đổi khi thực nghiệm chỉ nằm trong workspace 9T mới.

---

## 1. Mục tiêu và ràng buộc

| Hạng mục | Chỉ tiêu | Ghi chú |
|---|---|---|
| Công nghệ / Thư viện | SKY130 130 nm / `sky130_scl_9T` | Một hệ quy chiếu duy nhất cho `V1–V6` |
| Tần số / Chu kỳ clock | 200 MHz / 5,00 ns | Giữ nguyên cho toàn bộ synthesis và layout |
| Diện tích die | ≤ 7000 µm² | Tính lại theo cell area và kích thước site của 9T |
| Mật độ active cell | Active Cell Area / Die Area < 75% | Không tính filler và well-tap |
| Công suất `SS / TT / FF` | ≤ 1,50 mW tại từng corner | Đánh giá sau routing với Continuous. Mục tiêu kỳ vọng ≤ 1,20 mW tại từng corner |
| Timing (Setup / Hold) | Slack ≥ 0 ns | Setup tại SS, TT và hold tại FF, kể cả kiểm tra enable của ICG |
| Max Transition | ≤ 0,50 ns theo SDC | Áp dụng giới hạn chặt hơn của Liberty, đặc biệt CK ≤ 0,15 ns |
| Kiến trúc layout | 5 khối phân cấp | `u_fsm`, `u_bmu`, `u_acsu`, `u_smu`, `u_min_sel` |
| Đặc tả giao thức | 6 port, `MSB-first`, 9 / 10 / 11 chu kỳ | Giữ nguyên quy tắc tie-breaking |
| RTL System Test | 36116/36116 PASS | 5 nhóm, gồm 1025 lượt Group 5 |
| Exhaustive RTL | 65536/65536 PASS | So khớp golden model, thống kê riêng |
| GLS sau synthesis và sau layout | 36100/36100 PASS mỗi lượt | Báo riêng Group 5 và kiểm tra đủ số mẫu |
| DRC và Antenna | 0 vi phạm | Sau routing và bù filler |
| Connectivity và LVS | Connectivity phải đạt. LVS theo điều kiện G10 | Không sửa PDK gốc |
| Workspace cũ | Giữ nguyên cả workspace HD và 3 thư mục gốc | `Viterbi_Decoder`, `Viterbi_PPA_hMGT18`, `Viterbi_HD_xGTSXxlq` |

---

## 2. Chuẩn hóa chuỗi phiên bản V1–V6

| Version | Tên phương án | Thay đổi chính | Đối chứng trực tiếp |
|---|---|---|---|
| `V1` | Baseline | PM 5 bit (`INIT=16`), SMU 32 bit, comparator tree | — |
| `V2` | PM Width Reduction | PM 5 → 3 bit (`INIT=4`) | `V1` |
| `V3` | SMU Optimization | SMU 32 → 24 bit (bỏ 2 bit LSB suy từ trạng thái) | `V2` |
| `V4` | Parallel Comparator | Thay comparator tree bằng so sánh song song | `V3` |
| `V5` | Output Gating | Giữ `output_data` ở 0 trong reset, ST_LOAD và ST_DECODE | `V4` |
| `V6` | Automatic Clock Gating | Giữ nguyên RTL `V5`, bật Clock Gating trong Genus, chỉ cho phép thêm `ICGPRECX1` theo ngoại lệ tại mục 6.1 | `V5` |

```text
V1 ─► V2 ─► V3 ─► V4 ─► V5 ─► V6 (Clock Gating) ─► Layout 5 khối ─► P0 ─► [P1 / P2 nếu duyệt]
```

Mỗi bước chỉ thay đổi phương pháp trong bảng. V5 và V6 phải trùng cả 6 file RTL. Chỉ công nhận V6 khi có ICG thực sự trong netlist. Đối chiếu HD riêng ở mục 9.

---

## 3. Tổng quan tiến độ và phạm vi

| Nhóm | Nội dung | Phạm vi | Công cụ | Quyết định |
|---|---|---|---|---|
| **A** | Chuẩn hóa workspace, PVT, SDC, PDK và script | Toàn bộ | Bash, Python | Bắt buộc |
| **B** | RTL Verification | `V1–V6` (tinh gọn theo bảng Mục 5) | Verilator, Yosys, QuestaSim | Bắt buộc |
| **C** | Hierarchical Logic Synthesis | `V1–V6` | Cadence Genus | Bắt buộc |
| **D** | Post-Syn GLS theo model 9T và Pre-Place Power | `V1–V6` | Xcelium, Innovus | Bắt buộc |
| **E** | Hierarchical Physical Design (5 khối) | `V6` (chỉ `V6`) | Cadence Innovus | Bắt buộc |
| **F** | Post-Route Optimization | `V6` | Cadence Innovus | P0 bắt buộc, P1/P2 tùy kết quả P0 |
| **G** | Kiểm chứng sau layout (STA, GLS SDF, DRC và LVS khi đủ dữ liệu) | `V6-P0`, `V6-P1`, `V6-P2` (và `V6-Final`) | Innovus, Xcelium, Pegasus, KLayout | G1–G7 cho mỗi bản thực chạy, G8–G10 theo điều kiện |
| **H** | Checkpoint, hình ảnh nguồn và bảng tổng hợp | Toàn bộ | Cadence GUI, KLayout, Python | Bắt buộc |
| **I** | Full layout `V1–V5` | — | — | Không chạy. V1–V5 dừng sau GLS và đo power trước placement ở bước D. |
| **J** | Kiến trúc mới / PDK mới | — | — | Không thực hiện |
| **K** | Cập nhật báo cáo và đóng gói ZIP | — | — | Sau khi duyệt kết quả |

---

### 3.1. Tiến độ và mốc duyệt

| Đợt | Phạm vi sau khi được duyệt | Kết quả trình duyệt trước khi chuyển đợt |
|---|---|---|
| 1–2 | Đã chuẩn bị PDK, chạy synthesis, GLS và power V1–V5 | Kết quả 9T ở `results/`. Kế thừa RTL theo mục 5, ghi rõ phần chưa đủ log nếu có. |
| 3 | Đã chọn Pilot V6 dùng `ICGPRECX1` | GLS và power đạt ở mức pre-place. Giữ giới hạn timing theo mục 6.1. |
| 4A | Đã kiểm tra đầu vào, chuẩn bị workspace, tính hình học và đề xuất CTS | Chờ duyệt kích thước và cấu hình tại mục 7. Chưa chạy layout. |
| 4B | E1–E12 cho V6-P0 sau khi duyệt | Kiểm tra hình học sau snap trước placement. Lưu các checkpoint và kết quả sau extraction, dừng trước 4C. |
| 4C | G1–G7 cho V6-P0 | Trình PPA, vi phạm và đề xuất có cần P1/P2 hay không. |
| 5 | Nhánh tối ưu được duyệt, chọn V6-Final | Đánh giá G8–G10 theo dữ liệu thực có. Có thể chọn thẳng P0. |
| 6 | Tổng hợp H, sau đó K khi được duyệt | Báo cáo, file nộp và kiểm tra ZIP. |

Không chuyển sang layout V5, thay cell ICG, sửa PDK hoặc tự chạy đợt kế tiếp. Nếu đầu vào thay đổi, dừng đối chiếu với Pilot trước khi dùng lại số liệu.

## 4. Giai đoạn A — Chuẩn hóa môi trường, PVT, SDC và PDK

### 4.1. Cấu trúc workspace 9T

Workspace đang dùng trên `dang_k66@100.116.161.101:~/Documents/Viterbi_9T_Final/`. Chỉ sao chép đầu vào cần thiết. Kiểm tra đường dẫn trong Tcl và filelist để không ghi vào HD hoặc đọc nhầm PDK cũ.

| Thư mục | Nội dung |
|---|---|
| `pdk/sky130_scl_9T_2025_10/{lef,lib,qrc,verilog}/` | Giữ nguyên nội dung 7 file trong ZIP và 1 file Verilog. Lưu SHA-256 từng file. |
| `common/{constraints,scripts,tb,config}/` | SDC, Tcl dùng chung, testbench, golden model, file cấu hình phiên bản |
| `common/tb/instructor/` | Sao chép nguyên bản `tb/instructor/input.txt` và `tb/instructor/output.txt` từ dự án. Đối chiếu SHA-256 và kiểm tra đường dẫn tương đối từ thư mục chạy từng testbench. |
| `V1_baseline/` … `V6_clock_gating/` | RTL và kết quả từng phiên bản. Riêng V6 lấy kết quả từ `pilot/precontrol/V6_override/`, không lấy từ Pilot `ICGX1` thất bại |
| `physical_design/{V6_P0,V6_P1,V6_P2,V6_final}/` | Đã tạo V6_P0. Chỉ tạo các mốc khác khi cần |
| `verification/` | Database coverage, log exhaustive, báo cáo KLayout và Pegasus LVS |
| `diagrams/`, `results/`, `README.md` | Hình ảnh GUI gốc, CSV tổng hợp, checksum đầu vào và phiên bản công cụ |

### 4.2. Điều kiện PVT và SDC thống nhất

| Corner | Process | Voltage | Temperature | Mục đích |
|---|---|---:|---:|---|
| `SS` | Slow-Slow | 1,62 V | 125 °C | Setup, Power |
| `TT` | Typical-Typical | 1,80 V | 25 °C | Setup, Power và đối chiếu TT |
| `FF` | Fast-Fast | 1,98 V | 0 °C | Hold, Power |

| Constraint SDC | Giá trị | Ghi chú |
|---|---|---|
| `create_clock` | 5,00 ns (200 MHz) | Chân `clk` |
| `clock_uncertainty` (setup / hold) | 0,15 ns / 0,05 ns | Dùng chung mọi phiên bản |
| `clock_transition` | 0,10 ns | Ideal trước CTS |
| `input_delay` / `output_delay` | 0,50 ns / 0,50 ns | Trừ `clk`, `rstn` ở đầu vào |
| `set_load` / `max_transition` | 20 fF / 0,50 ns | Toàn bộ output / current_design |
| `set_driving_cell` | `BUFX2`, pin `Y`, chọn theo corner | Trừ `clk`, giữ cùng driver cho V1–V6 |
| Reset (`rstn`) | `set_false_path -from [get_ports rstn]` | Rà soát thêm phạm vi recovery/removal |

### 4.3. Kiểm tra thư viện và Pilot V6

| ID | Hạng mục | Kiểm tra trước khi chốt cấu hình |
|---|---|---|
| A1 | Nguồn dữ liệu | Lưu checksum RTL, vector, testbench, PDK, SDC, script và phiên bản công cụ. Tách log Pilot khỏi kết quả chính thức. |
| A2 | LEF và QRC | Nạp lần lượt `sky130_scl_9T.tlef`, `sky130_scl_9T.lef`, `sky130_scl_9T_phyCells.lef`. Kiểm tra `CoreSite`, layer, via và `qrc/qrcTechFile_RCgen`. |
| A3 | MMMC | Dùng `sky130_ss_1.62_125_nldm.lib`, `sky130_tt_1.8_25_nldm.lib`, `sky130_ff_1.98_0_nldm.lib` cho `view_ss/tt/ff`. Cùng RC corner đi kèm và SDC xuất từ đúng netlist. |
| A4 | SDC | Liberty dùng ns và pF. Kiểm tra đơn vị hiệu lực của từng công cụ, tải 20 fF tương ứng 0,020 pF. Đọc lại clock, I/O, driver, tải và timing exceptions. |
| A5 | Clock Gating | Cả 6 cell `ICGX1/X2/X4` và `ICGPRECX1/X2/X4` có `dont_use : true` trong ba Liberty. Kiểm tra thêm `dont_touch`, timing arc, pin CK/E/TE/ECK theo từng cell và log chọn cell của Genus. Giữ nguyên PDK. |
| A6 | Pilot V6 | Dùng RTL V5, bật CG theo mục 6.1. So sánh sau map và opt, xác nhận số ICG, gated FF, nguồn enable, test enable nếu có và kết nối clock. Khi có ICG, thử D1 và import netlist vào Innovus để kiểm tra cell, PG, MMMC. Chưa placement. |

Nếu không có ICG, phân biệt lỗi đọc thư viện, hạn chế chọn cell và điều kiện enable của RTL theo log. Không coi lệnh bật CG là bằng chứng đã chèn ICG. Báo riêng mọi đề xuất thay đổi cấu hình để duyệt.

---

## 5. Giai đoạn B — RTL Verification

Kế thừa kết quả RTL theo từng phiên bản khi SHA-256 của RTL, testbench, golden model, vector và cấu hình kiểm tra khớp, có đủ log. Nếu thiếu bằng chứng thì chạy lại đúng phần thiếu. V6 dùng kết quả RTL của V5 khi trùng nguồn. Mọi netlist 9T đều phải chạy GLS riêng.

| Kiểm tra | `V1` | `V2, V3, V4` | `V5` | `V6` | Điều kiện đạt |
|---|:---:|:---:|:---:|:---:|---|
| B1. Verilator lint | ✓ | ✓ | ✓ | Đối chiếu `sha256sum` với `V5` | 0 error, 0 warning |
| B2. Yosys structural check | ✓ | ✓ | ✓ | — | 0 latch, 0 lỗi kết nối |
| B3. Unit testbench | ✓ | — | ✓ | — | 0 FAIL |
| B4. System testbench (Group 1–5) | ✓ | ✓ | ✓ | Theo V5 nếu RTL trùng | 36116 PASS, 0 FAIL |
| B5/B8. Exhaustive + Golden model | ✓ | ✓ | ✓ | — | 65536/65536 |
| B6. Kiểm tra PM overflow | — | `V2–V4` | ✓ | — | 0 overflow |
| B7. Protocol 9 / 10 / 11 chu kỳ | ✓ | ✓ | ✓ | — | Đúng chu kỳ |
| B9. Code coverage (5 loại) | ✓ | — | ✓ | — | Statement/Branch/FSM/Condition/Expression. Không có bin ghi N/A, giải thích bin chưa đạt |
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

## 6. Giai đoạn C và D — Logic Synthesis, Post-Syn GLS và Pre-Place Power

### 6.1. Cấu hình Genus thống nhất (Giai đoạn C)

| Thông số Genus | Giá trị |
|---|---|
| Mapping library / Mode | `sky130_ss_1.62_125_nldm.lib` / Hierarchical (`auto_ungroup none`) |
| Effort (`generic / map / opt`) | `high / high / high` |
| Automatic Clock Gating | Đặt `ENABLE_CG=0` cho V1–V5. Chỉ bật cho `V6` (`ENABLE_CG=1`, `lp_clock_gating_min_flops = 4`) |
| Đầu ra từng phiên bản | QoR, area, gates, power top và 5 khối, timing, reg2reg, reg2out, in2reg, unconstrained, check_timing_intent, netlist và SDC |
| Riêng V6 | Lưu `report_clock_gating` và bản `-detail`. Dùng đúng tên nhóm CG trong QoR với `report_timing -group` để kiểm tra setup. Kiểm tra hold tại Innovus với view FF, xác nhận lại sau CTS và routing. |

Không dùng `-check_type` với Genus 21.19 đã khảo sát. Kiểm tra nội dung báo cáo và lỗi lệnh. Nếu có đường chưa ràng buộc hoặc vi phạm, ghi rõ nguyên nhân và đánh dấu phiên bản chưa đạt. Vẫn lưu các mốc trung gian để đối chứng.

**Ngoại lệ đã duyệt cho V6.** Trong phiên Genus riêng, chỉ đặt `.avoid false` cho `ICGPRECX1`. Không sửa `dont_touch`, file Liberty hoặc mở thêm ICG. Giữ nguyên 3 instance khi import. Pilot có 286 leaf cell, 57 FF, 3 ICG, TE = 0. Gating 12 FF trong `u_acsu`, 16 trong `u_fsm` và 24 trong `u_smu`. Năm FF còn lại của `u_fsm` dùng clock gốc.

**Giới hạn STA.** Cả 3 Liberty 9T và Verilog kiểm tra E ở cạnh xuống dù latch đóng ở cạnh lên. [Liberty Reference Manual R-2020.09, Table 8](https://zao111222333.github.io/liberty-db/2020.09/reference_manual.pdf#page=105) quy định cạnh lên cho `latch_posedge`. Giữ nguyên model, ghi cạnh thực tế và slack riêng từng E. GLS và STA theo model này chưa chứng minh timing tại cạnh đóng latch. Không công bố sign-off đầy đủ.

### 6.2. Số liệu cần thu để giải thích tác động của từng thay đổi

| Phương pháp | Đại lượng cần trích xuất từ báo cáo |
|---|---|
| PM Width Reduction (`V1 → V2`) | FF của `u_acsu`, diện tích adder/comparator, số cell |
| SMU Optimization (`V2 → V3`) | FF thực tế sau mapping, diện tích và power `u_smu` |
| Parallel Comparator (`V3 → V4`) | Logic depth, `Reg-to-Output`, `Reg-to-Reg` |
| Output Gating (`V4 → V5`) | Số lần chuyển trạng thái đầu ra, power `u_min_sel` |
| Clock Gating (`V5 → V6`) | Số ICG, số gated FF, clock activity, area và power |

### 6.3. Post-Synthesis GLS và Pre-Place Power (Giai đoạn D)

| Hạng mục | Cấu hình chốt | Lưu ý quan trọng |
|---|---|---|
| Chế độ GLS (D1) | Xcelium dùng `sky130_scl_9T.v` của thầy, có UDP và specify. Chọn một cấu hình functional trước layout cho V1–V6. | Model không dùng macro `FUNCTIONAL` hoặc `UNIT_DELAY` của HD. Pilot kiểm tra timescale, delayed signals, reset và xung ECK. Chỉ so sánh hai chế độ delay nếu xác minh được tác dụng trên model này. |
| Tiêu chí GLS (D1) | 36100 PASS, 0 FAIL trên từng netlist V1–V6, không X/Z khi chốt, đúng reset/enable và ICG nếu có | Group 5 phải đạt 1025/1025 |
| Workload `Continuous` (D2) | 256 khung liên tục, khoảng cách 11 chu kỳ | Chạy cho cả `V1–V6` |
| Workload `Idle` (D2) | `II = 22` chu kỳ (11 hoạt động + 11 nghỉ, duty cycle 50%, 256 khung) | Chỉ chạy cho `V5` và `V6` để đánh giá ICG |
| Đo power (D3) | VCD riêng từng netlist; tách Internal / Switching / Leakage và từng khối | Tách riêng cột `Genus_SS_vectorless` và `PrePlace_VCD_{SS,TT,FF}`; kiểm tra annotation coverage |

**Testbench GLS dùng chung cho D1 và G6.** Kiểm tra bản sao testbench đã có Group 5 và không thêm trùng. Sửa nhãn log trong bản sao nếu nhãn ghi sai chế độ delay. Sau các kiểm tra hiện có, gọi `run_frame` cho từng cặp vector ở mục 5.1. Kiểm tra qua các port của DUT, đếm PASS/FAIL riêng và cộng lỗi vào `total_fail`. Ghi đúng chế độ delay và corner trong log.

GLS kiểm tra 256 khung không lỗi, 34816 khung có lỗi, 3 trường hợp biên và 1025 vector của giảng viên, tổng cộng 36100 lượt. Chênh lệch 16 lượt so với RTL do GLS không đếm riêng 13 mốc EF52 và chỉ có 3 thay vì 6 kiểm tra biên.

**Cửa sổ power.** Chỉ thu activity của 256 khung thuộc workload đã chọn. Chạy Group 5 sau `$dumpoff` và giới hạn thời gian đọc VCD đúng cửa sổ đo. Không gộp Group 5 vào Continuous hoặc Idle. Lượt Idle phục vụ đo power, không cần lặp lại Group 5 riêng.

**Kiểm tra D2–D3.** Continuous dài 14,08 µs, Idle dài 28,16 µs tại 200 MHz. Kiểm tra thời gian Innovus thực sự đọc, scope `tb_viterbi_gls/dut`, clock, ECK và tỷ lệ annotation. Điều tra net chưa khớp trước khi so sánh. Dùng phiên phân tích sạch cho từng workload. Kiểm tra đủ 3 báo cáo tổng và 3 báo cáo phân cấp mỗi workload. Số lần chuyển trạng thái đầu ra chỉ dùng đối chứng.

Dùng cùng phương pháp phân tích power trước placement cho mọi netlist. Đối chiếu trước hết trên Continuous, sau đó so sánh riêng V5 và V6 trên Idle. Tính mức tiết kiệm theo cùng workload và corner bằng `100 × (P_V5 − P_V6) / P_V5`. Giữ cả giá trị âm khi công suất tăng. Tổng power phải khớp Internal + Switching + Leakage trong sai số làm tròn. Không dùng vectorless để kết luận mức tiết kiệm theo workload.

---

## 7. Giai đoạn E và F — Physical Design (`V6`) và Post-Route Opt

### 7.1. Điều kiện triển khai layout 5 khối

**Đầu vào 4A.** Chạy các bước tương lai từ `physical_design/V6_P0/`. Thư mục `syn/` chứa bản sao netlist `viterbi_top_syn_hier.v`, SDC gốc và `pre_mmmc.sdc`. Dùng `config/mmmc.view` với `pre_mmmc.sdc` để BUFX2 không bị khóa vào SS ở TT/FF. Kiểm tra lại đơn vị hiệu lực khi import vì Innovus đã bỏ qua `set_units` trong Pilot. Dùng một RC corner `rc_typ` cho ba PVT. Kiểm tra checksum nguồn `config/source.sha256` từ gốc workspace 9T, không ghi vào Pilot.

Pilot đạt 36100/36100 GLS cho cả Continuous và Idle, gồm 1025/1025 Group 5, VCD 377/377. Power Continuous SS/TT/FF lần lượt 0,6693 / 0,8689 / 1,0507 mW. Đây là số liệu trước placement.

#### 7.1.1. Kích thước đề xuất cho P0

`CoreSite` rộng 0,46 µm, cao 4,14 µm. Chọn 186 site mỗi hàng, 18 hàng, lề mỗi phía 1,84 µm theo lần snap trong log cũ `01_plan_and_partition.log2`. Core 85,56 × 74,52 = 6375,9312 µm². Die 89,24 × 78,20 = 6978,568 µm². Cell Area 4886,690 µm² tương ứng 70,02% die và 76,64% core. Sau CTS, reset buffering và ECO, active area phải dưới 5233,926 µm². Phần tăng thêm phải dưới 347,236 µm² nếu kích thước die giữ nguyên.

Tọa độ trong `config/partitions.csv` tính từ góc trái dưới die theo µm. Dưới đây là tỷ lệ Cell Area trên diện tích từng fence trước khi thêm buffer.

| Partition | Cells | Cell Area (µm²) | Site × hàng | Rộng × cao (µm) | Mật độ | Vị trí |
|---|---:|---:|---:|---:|---:|---|
| `u_fsm` | 41 | 1169,302 | 48 × 16 | 22,08 × 66,24 | 79,95% | Trái trên |
| `u_bmu` | 7 | 51,419 | 24 × 2 | 11,04 × 8,28 | 56,25% | Dưới FSM, sát phía ACSU |
| `u_acsu` | 91 | 1548,277 | 108 × 9 | 49,68 × 37,26 | 83,64% | Giữa dưới |
| `u_smu` | 74 | 1394,021 | 108 × 9 | 49,68 × 37,26 | 75,31% | Giữa trên |
| `u_min_sel` | 63 | 615,121 | 26 × 15 | 11,96 × 62,10 | 82,82% | Phải trên |

Top còn 10 cell, khoảng 108,55 µm² ngoài 5 partition. Chừa góc dưới phải 26 × 3 site cho logic đầu ra, góc dưới trái 24 × 2 site cho logic top và buffer. Hai kênh dọc rộng 0,92 µm mỗi kênh. Tổng 198 site ngoài fence, gồm 72 site trong kênh, không tính kênh như hàng đặt buffer khả dụng. ACSU và SMU chung biên. Đây là kiểm tra hình học, chưa kiểm tra pin access, congestion, PG hay khả năng route. Sau snap phải đọc lại die/core, hàng, fence, tọa độ và diện tích thực. Dừng nếu vượt giới hạn, chồng lấn hoặc không đủ chỗ cho pin BMU và vùng top.

#### 7.1.2. Điều chỉnh flow cũ cho 4B

| Hạng mục | Cách thực hiện sau duyệt |
|---|---|
| Script | Tham khảo `viterbi_project/physical_design/macro_flow/` từ partition đến `assembleDesign`. Viết bản dùng riêng cho 9T trong `scripts/`. Thay đường dẫn, file view, fence và CTS. Không dùng `catch` để bỏ qua lỗi CTS hoặc tối ưu. |
| E1–E5 | Nạp TLEF, LEF logic, LEF physical và QRC của thầy. met1/3/5 ngang, met2/4 dọc. Thử I/O met3, pin partition trái/phải met3, trên/dưới met2/4. Lưu floorplan trước partition, dùng placement sơ bộ và global route để gán pin và chia timing budget. |
| PG | VDD/VSS dùng rails met1 và stripes met4, kiểm tra đường cấp tới biên top. Script cũ nối stripe vào ring. Nếu bỏ ring phải thay đích kết nối và kiểm tra continuity, không chỉ xóa `addRing`. |
| Physical cells | LEF có FILL1/2/4/8/16/32/64, TIEHI/TIELO và ANTENNA. Các cell này không có model logic tương ứng trong ba Liberty và Verilog đã kiểm. Kiểm tra cách xuất netlist GLS, giữ TE = 0. Không thấy well-tap riêng, chưa xác nhận quy tắc tap. Nếu bắt buộc mà thiếu thì dừng. Cảnh báo IMPLF-200 trên ANTENNA giới hạn độ phủ kiểm tra. |
| E6–E10 | Place và route từng khối. CTS nội bộ cho FSM, ACSU, SMU. BMU và min_selector dùng logic tổ hợp. Dự kiến route nội bộ đến met4, dành met5 cho top. Cân bằng clock top có tính latency mỗi block, kiểm tra đường enable từ FSM sang ACSU/SMU. Ghép đúng checkpoint top và 5 block. |
| CTS | Đề xuất `usefulSkew=false`, target transition 0,12 ns, target skew 0,15 ns. Dùng CLKBUFX2/X4/X8 và CLKINVX1/X2/X4/X8 có đủ view, không bị đánh dấu tránh dùng. Kiểm tra CK từng ICG và FF ≤ 0,15 ns, độ rộng xung, tải, skew, latency, số buffer và diện tích trên cả ba nhánh ECK. |
| Reset | Pilot đo slew rstn SS/TT/FF là 1,434 / 0,951 / 0,696 ns, vượt 0,50 ns. Đề xuất buffer tree bằng BUFX2/X4/X8/X16 tùy tải. Giữ driver đầu vào, kiểm tra phạm vi false path và báo riêng recovery/removal nếu bị loại. |
| E11–E12 | Khắc phục vi phạm, cập nhật routing và RC. Dùng propagated clock sau CTS, đối chiếu ICG và FF sau assembly. Lưu P0, netlist và SDF từng corner trước khi đánh giá 4C. |

### 7.2. Chuỗi checkpoint bắt buộc (4B, giai đoạn E)

| ID | Bước | Checkpoint | ID | Bước | Checkpoint |
|---|---|---|---|---|---|
| E1 | Design Import | `00_init` | E7 | Block CTS nếu có clock | `06_cts` |
| E2 | Floorplanning và well-tap nếu cần | `01_floorplan` | E8 | Block Routing | `07_route` |
| E3 | Pin Assignment | `02_pins` | E9 | Top-Level Implementation | `08_top` |
| E4 | Power Planning | `03_power` | E10 | Chip Assembly | `09_assembly` |
| E5 | Partitioning (5 khối) | `04_partition` | E11 | Post-Route Optimization | `10_postroute` |
| E6 | Block Placement | `05_place` | E12 | RC Extraction và STA | `11_extracted` |

### 7.3. Post-Route Optimization trên `V6` (Giai đoạn F)

| Phiên bản | Thay đổi | Yêu cầu lưu / quyết định |
|---|---|---|
| `V6-P0` | Post-route reference | Lưu checkpoint sau E12, báo cáo CTS và G1–G7 trước khi chỉnh buffer. |
| `V6-P1` | Clock Buffer Downsizing | Chỉ chạy sau duyệt 4C nếu còn dư timing và slew. Bắt đầu từ bản sao P0. Chỉ giảm drive khi còn đủ slack, kiểm tra tải, slew, skew và timing. Ghi tên cell trước và sau. |
| `V6-P2` | Post-Route Power Optimization | Chỉ chạy khi được duyệt. Bắt đầu từ P1 nếu đạt, nếu bỏ P1 hoặc P1 vi phạm thì quay lại P0 và ghi rõ mốc đối chứng. Dùng VCD Continuous và timing slack để tối ưu dynamic power. |

Sau mỗi thay đổi, cập nhật routing, RC, STA, SDF và VCD. Nếu không có buffer phù hợp, ghi P1 không thay đổi, không tạo số liệu cải thiện giả. Giữ nguyên checkpoint gốc.

**Chọn V6-Final.** Trong các bản đạt các chỉ tiêu PPA ở mục 1 và G1–G7, chọn bản có Pmax thấp nhất, với Pmax = max(P_SS, P_TT, P_FF) trên cùng workload Continuous. Nếu không có bản đạt, dừng trình duyệt và báo các vi phạm. G8–G10 chỉ xét trên bản được chọn.

**Chỉ số P0/P1/P2.** Cell area, die area, mật độ active cell, setup/hold WNS và TNS, clock skew, insertion delay, power theo nhóm cell và tổng từng corner, wirelength, max transition, DRC, antenna và connectivity.

---

## 8. Giai đoạn G — Kiểm chứng sau layout và quy chuẩn đo

Áp dụng G1–G7 cho P0 tại 4C và từng nhánh thực chạy sau duyệt. G5 bao gồm slew clock/reset, pulse width và 3 đường E theo mục 7.1. G7 dùng Continuous làm tiêu chí, đo thêm Idle cho P0 để giải thích hiệu quả gating. Chỉ so mức giảm V5/V6 ở cùng giai đoạn trước layout.

| ID | Kiểm tra | `V6-P0` | `V6-P1` | `V6-P2` |
|---|---|:---:|:---:|:---:|
| G1 | Placement (`checkPlace`) | ✓ | ✓ | ✓ |
| G2 | DRC (`verify_drc`) | ✓ | ✓ | ✓ |
| G3 | Antenna (`verifyProcessAntenna`) | ✓ | ✓ | ✓ |
| G4 | Connectivity (mặc định và `-noSoftPGConnect`) | ✓ | ✓ | ✓ |
| G5 | STA (`SS / TT / FF`, OCV, propagated clock) | ✓ | ✓ | ✓ |
| G6 | GLS SDF tại SS, TT, FF. Mỗi corner cần 36100/36100 PASS, gồm 1025/1025 Group 5. Kiểm tra cả path và timing-check annotation. | ✓ | ✓ | ✓ |
| G7 | Power (`SS / TT / FF`, VCD riêng từng corner) | ✓ | ✓ | ✓ |

### 8.1. Kiểm tra riêng V6-Final

| ID | Công việc | Điều kiện và cách ghi kết quả |
|---|---|---|
| G8 | Xuất `viterbi.gds` | Kiểm tra layer map và danh sách cell được tham chiếu. Ghi rõ GDS top-level hay đã merge đầy đủ. Nếu thiếu GDS cell, xác nhận phạm vi giảng viên chấp nhận trước khi nộp. |
| G9 | Kiểm tra rail và well bằng KLayout | Kiểm tra phần hình học thực có trong GDS. Khi thiếu layout cell, ghi rõ phần chưa kiểm chứng. |
| G10 | Pegasus LVS | Chỉ thực hiện LVS cấp transistor khi đủ GDS, CDL hoặc netlist transistor tương ứng và deck phù hợp. Thiếu dữ liệu ghi “Chưa thực hiện” cùng lý do. |

**G11. Quy tắc đo.** Với từng mốc thực chạy, dùng propagated clock và RC post-route. Mỗi corner SS, TT, FF có SDF và VCD riêng. Ghi tỷ lệ annotation của path, timing check và activity, rà soát cảnh báo, lỗi timing và X/Z. Dùng đúng 256 khung Continuous trong 14,08 µs. Đo waveform EF52 riêng nếu cần, ngoài cửa sổ power.

**G12. Giới hạn kiểm chứng.** GDS và CDL cũ của `sky130_scl_9T_0.0.3` thiếu cell so với bộ giảng viên. Không trộn các bộ thư viện. Ghi riêng kết quả kiểm tra Innovus, KLayout và LVS. Không tuyên bố sign-off đầy đủ khi thiếu bằng chứng.

---

## 9. Giai đoạn H — Hình ảnh nguồn và bảng kết quả đầu ra

### 9.1. Danh mục hình ảnh nguồn (gọn 13 hình chính)

| STT | Nội dung hình | Phiên bản | Công cụ |
|---|---|---|---|
| 1 | Schematic Baseline | `V1` | Genus |
| 2 | Schematic viterbi_top và 5 khối | `V6` | Genus |
| 3 | ICG và các nhóm FF sau syn_opt | `V6` | Genus |
| 4 | Floorplan, I/O Pin và Partition 5 khối *(gộp)* | `V6` | Innovus |
| 5 | Power Grid và kết nối VDD/VSS | `V6` | Innovus |
| 6 | Placement (sau `place_opt_design`) | `V6` | Innovus |
| 7 | Clock Tree (CTS) | `V6` | Innovus |
| 8 | Layout chi tiết từng khối (5 khối) | `V6` | Innovus |
| 9 | Top-Level Inter-Macro Routing | `V6` | Innovus |
| 10 | Final Chip Assembly (5 khối) | `V6-Final` | Innovus |
| 11 | Highlight Critical Path (`SS`) | `V6-Final` | Innovus |
| 12 | Waveform GLS SDF `16'hEF52 → 8'h9A` | `V6-Final` | SimVision |
| 13 | GDSII và phạm vi cell đã merge | `V6-Final` | KLayout |

### 9.2. Danh mục bảng kết quả đầu ra (`T1–T12`)

| ID | Nội dung bảng | Chương dự kiến |
|---|---|---|
| `T1` | Cấu hình thư viện, PVT và SDC | Chương 5 |
| `T2` | Kết quả RTL theo 5 nhóm, exhaustive riêng. Ghi rõ nếu V6 kế thừa RTL V5. | Chương 4–5 |
| `T3` | Synthesis PPA V1–V6, tách vectorless và pre-place VCD. Ghi kết quả GLS và Group 5 từng netlist. | Chương 5 |
| `T4` | Critical Path theo từng phiên bản | Chương 5 |
| `T5` | Area và Power từng module | Chương 5 |
| `T6` | Hiệu quả Clock Gating (`V5` vs `V6`, Continuous và Idle) | Chương 5 |
| `T7` | Floorplan và phân bố diện tích 5 khối (`V6`) | Chương 6 |
| `T8` | Post-layout PPA `V6-P0 → V6-P1 → V6-P2` (kèm CTS trước/sau `P1` và chốt `V6-Final`) | Chương 6 |
| `T9` | Thành phần Power `V6-Final` theo `SS / TT / FF` | Chương 6 |
| `T10` | Physical Verification và GLS SDF theo mốc V6-P0/P1/P2 và corner, gồm kết quả riêng Group 5 | Chương 6 |
| `T11` | Kết quả Connectivity và LVS trên `V6-Final` (kèm giới hạn PDK) | Chương 6 |
| `T12` | Đối chiếu `V6-Final` với yêu cầu đề bài | Chương 7 |

### 9.3. Đối chứng HD và đóng gói

- Tổng hợp riêng số liệu HD đã có, ưu tiên đối chiếu V5 và V6 tại TT 1,80 V, 25 °C khi cùng workload và cách đo. SS và FF khác điện áp, nhiệt độ. Không quy toàn bộ chênh lệch cho thư viện. Đánh dấu dữ liệu HD còn thiếu, không chạy bổ sung trên HD.
- Lưu log, lệnh, phiên bản công cụ, checksum, cấu hình, báo cáo và CSV theo từng đợt. Với mỗi chỉ số, ghi phiên bản, giai đoạn, corner, workload, đơn vị và nguồn. Tách kết quả kế thừa khỏi kết quả đo mới.
- Sau khi duyệt kết quả, cập nhật báo cáo, kiểm tra DOCX/PDF và đồng bộ cây nộp bài. ZIP `btl_nhom_01.zip` chứa `bc_btl_nhom_01.pdf` và `viterbi_project/` ở cấp gốc. Giải nén vào thư mục sạch, kiểm tra lại các file và đường dẫn. Không chép workspace HD vào gói nộp.
