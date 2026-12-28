# Viterbi Decoder ($K = 3, R = 1/2$)

[Báo cáo PDF](bc_btl_nhom_01.pdf) · [Bản Word](report/Bao_cao_BTL_VLSI_Viterbi_Decoder.docx) · [VPlan](Vplan_Viterbi_Decoder.xlsx) · [Gói nộp V5](btl_nhom_01.zip)

## 1. Tổng quan

Bộ giải mã Viterbi quyết định cứng (hard-decision) nhận một khung 16 bit và trả về bản tin 8 bit. Nhóm thiết kế RTL bằng Verilog-2001 và kiểm chứng từng khối trước khi kiểm thử toàn hệ thống. Thiết kế được tổng hợp bằng Cadence Genus và thực hiện layout phân cấp năm khối bằng Cadence Innovus trên thư viện SKY130 SCL 9T (`sky130_scl_9T`).

**V5 (Output Gating)** là phiên bản dùng cho báo cáo và gói nộp. Sau layout, thiết kế đạt timing ở 200 MHz và có diện tích die 6978,57 µm². Công suất đạt giới hạn 1,50 mW ở SS, vượt giới hạn ở TT và FF.

## 2. Thông số và giao diện

Mã tích chập có độ dài ràng buộc $K = 3$, tỷ lệ mã $R = 1/2$ và hai đa thức sinh $G_1(x) = x^2 + x + 1$ (`111`), $G_2(x) = x^2 + 1$ (`101`). Bộ giải mã xử lý tám cặp bit theo thứ tự MSB-first, bắt đầu từ `input_data[15:14]`. Khung không có bit đuôi nên trạng thái cuối được chọn theo Path Metric (PM) nhỏ nhất.

| Tín hiệu của `viterbi_top` | Hướng | Độ rộng (bit) | Chức năng |
|---|---|---:|---|
| `clk` | `input` | 1 | Xung nhịp hệ thống, lấy mẫu ở cạnh lên |
| `rstn` | `input` | 1 | Reset bất đồng bộ tích cực mức thấp |
| `viterbi_enable` | `input` | 1 | Yêu cầu giải mã khi FSM ở `ST_IDLE` |
| `input_data` | `input` | 16 | Khung nhận, chốt ở cuối `ST_LOAD` |
| `output_data` | `output` | 8 | Bản tin đã giải mã, hợp lệ khi `output_done = 1` |
| `output_done` | `output` | 1 | Xung báo hoàn tất kéo dài một chu kỳ |

Ở cạnh lên cuối C1, FSM nhận yêu cầu khi `viterbi_enable = 1`. Bên gửi có thể hạ `viterbi_enable` trong C2 nhưng phải giữ `input_data` ổn định đến sau cạnh lên cuối C2, khi mạch chốt khung.

Tính từ cạnh nhận yêu cầu, `output_done` lên mức 1 sau **9 chu kỳ**, bên nhận chốt dữ liệu sau **10 chu kỳ** và mạch có thể nhận khung tiếp theo sau **11 chu kỳ**. Ở 200 MHz, các mốc này lần lượt là 45, 50 và 55 ns.

## 3. Kiến trúc RTL của V5

![Sơ đồ khối V5 với cụm Output Gating tại viterbi_top](report/diagrams/fig_5_2_opt_arch.png)

| Khối | Nhiệm vụ |
|---|---|
| [`fsm_controller`](rtl/fsm_controller.v) | FSM Moore điều khiển quá trình nạp khung, dịch từng cặp bit và báo hoàn tất. |
| [`bmu`](rtl/bmu.v) | Tính khoảng cách Hamming giữa cặp bit nhận và từng nhãn nhánh. |
| [`acsu`](rtl/acsu.v) | Bốn nút cộng, so sánh và chọn cập nhật PM 3 bit không bão hòa. PM ban đầu của S00 là 0, ba trạng thái còn lại có `INIT = 4`. |
| [`smu_re`](rtl/smu_re.v) | Dùng Register Exchange. Mỗi trạng thái chỉ cần lưu 6 bit vì hai bit cuối suy ra được từ nhãn trạng thái. Tổng cộng 24 FF. |
| [`min_selector`](rtl/min_selector.v) | So sánh song song bốn PM và chọn lịch sử đường đi tương ứng với PM nhỏ nhất. |

Khi các PM bằng nhau, `acsu` ưu tiên trạng thái tiền nhiệm có chỉ số nhỏ hơn, còn `min_selector` ưu tiên trạng thái đích có chỉ số nhỏ hơn. Cụm Output Gating trong [`viterbi_top`](rtl/viterbi_top.v) giữ `output_data` ở `8'h00` khi reset, nạp khung và giải mã. Cả 57 FF dùng chung một miền clock, không dùng Clock Gating.

## 4. Tối ưu PPA từ V1 đến V5

Mỗi phiên bản kế thừa phiên bản trước và thay đổi một phần của thiết kế. Bảng 5.10 trong báo cáo so sánh năm phiên bản ở 200 MHz. Genus cung cấp số cell, diện tích cell, setup slack và công suất SS ước lượng theo phương pháp vectorless. Ba cột cuối là công suất Innovus tính từ VCD **trước placement**.

| Phiên bản | FF | Cell | Diện tích (µm²) | Setup SS (ps) | SS vectorless (mW) | VCD SS (mW) | VCD TT (mW) | VCD FF (mW) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 · Baseline | 67 | 472 | 6711,11 | +9,7 | 1,64703 | 0,82887 | 1,07366 | 1,28012 |
| V2 · PM 5 → 3 bit | 59 | 334 | 5235,20 | +281,7 | 1,24532 | 0,73418 | 0,95765 | 1,15018 |
| V3 · SMU 32 → 24 bit | 57 | 330 | 5124,74 | +6,4 | 1,25302 | 0,72628 | 0,94579 | 1,13266 |
| V4 · Parallel Comparator | 57 | 335 | 5160,92 | +513,8 | 1,21143 | 0,73154 | 0,95201 | 1,14081 |
| V5 · Output Gating | 57 | 344 | 5279,00 | +513,0 | 1,21392 | 0,72858 | 0,94830 | 1,13649 |

- **V2 và V3** giảm số bit lưu trữ. V1 khai báo 73 bit thanh ghi, tương ứng 67 FF sau tổng hợp. V3 còn 57 FF và vẫn đạt timing, nhưng setup slack chỉ còn +6,4 ps.
- **V4** thay cây so sánh bằng sáu bộ so sánh song song để rút ngắn đường từ thanh ghi PM đến đầu ra. Slack trên đường này tăng từ +6 ps ở V3 lên +1472 ps.
- **V5** có 57 FF và 287 cell tổ hợp sau tổng hợp. So với V4, diện tích tăng 118,07 µm² nhưng công suất TT trước placement chỉ giảm 3,71 µW. Output Gating giữ 8 chân đầu ra ở mức 0 trong tám bước giải mã, còn các khối bên trong vẫn chuyển mạch.

## 5. Kết quả kiểm chứng

| Phép kiểm tra | Kết quả |
|---|---|
| Verilator lint và Yosys | 0 lỗi, 0 cảnh báo lint, 0 latch |
| Năm testbench đơn vị | 371/371 đạt |
| RTL toàn hệ thống (5 nhóm) | 36.116/36.116 đạt, gồm 1.025/1.025 mẫu do giảng viên cung cấp ở Nhóm 5 |
| Vét cạn đầu vào 16 bit | 65.536/65.536 khung khớp mô hình PM 5 bit, không tràn |
| Code coverage trên QuestaSim | V1 đạt 163/163 bin. V5 đạt 169/172 bin (98,26% theo tổng bin, 98,06% theo trung bình của QuestaSim) |
| GLS sau layout với SDF | 36.100/36.100 đạt tại mỗi góc SS, TT và FF. Nạp đủ 4192/4192 path delay và 399/399 timing check |

Số lượt kiểm tra RTL cao hơn GLS vì testbench RTL kiểm tra thêm 13 mốc của khung `16'hEF52 → 8'h9A` và ba ca biên. Với khung có lỗi, kết quả đạt khi khớp bộ giải mã tham chiếu. Tỷ lệ khôi phục đúng bản tin gốc được đánh giá riêng ở mục 4.7.

Ba bin biểu thức chưa phủ trong `min_selector` đều đòi hỏi đồng thời `PM11 < PM01` và `PM00 ≠ PM10`. Theo quy tắc cập nhật trên trellis, sau mỗi bước luôn có `PM11 = PM01` hoặc `PM00 = PM10`. Khi cấp bốn PM độc lập cho `min_selector`, testbench đơn vị phủ đủ 18/18 bin biểu thức. Xem chứng minh ở [mục 5.4](report/chapters/05_synthesis_and_opt.md#54-verification-of-optimized-rtl).

## 6. Layout năm khối và PPA sau định tuyến

![Layout toàn chip V5 sau khi lắp ghép năm khối và thực hiện ECO](report/diagrams/fig_6_10_macro_top_assembled.png)

Nhóm đặt cell và đi dây riêng cho từng khối, sau đó lắp ghép tại `viterbi_top`. Sau ECO, diện tích core là 6375,93 µm². Các cell active chiếm 5755,10 µm², tương ứng 82,47% diện tích die. Ngưỡng 75% trong `verified.csv` chỉ dùng để tham khảo. Đề bài giới hạn diện tích die ở 7000 µm².

Bảng dưới dùng kết quả sau định tuyến ở 200 MHz (Bảng 6.4 và 7.1). Công suất được tính từ VCD của 256 khung không lỗi liên tiếp, dài 14,08 µs, với SDF tương ứng từng góc PVT. Innovus gán hoạt động chuyển mạch cho 477/477 net.

| Chỉ tiêu | Yêu cầu | Kết quả | Đánh giá |
|---|---:|---:|---|
| Diện tích die | ≤ 7000 µm² | 6978,57 µm² | Đạt |
| Setup slack SS | ≥ 0 ns | +0,118 ns | Đạt |
| Setup slack TT | ≥ 0 ns | +2,048 ns | Đạt |
| Hold slack FF | ≥ 0 ns | +0,177 ns | Đạt |
| Power SS (1,62 V, 125 °C) | ≤ 1,50 mW | 1,23870 mW | Đạt |
| Power TT (1,80 V, 25 °C) | ≤ 1,50 mW | 1,57811 mW | **Vượt 5,21%** |
| Power FF (1,98 V, 0 °C) | ≤ 1,50 mW | 1,94367 mW | **Vượt 29,58%** |

Tại TT, công suất tính từ VCD không SDF tăng từ 0,94830 mW trước placement lên 1,41937 mW sau layout. Khi dùng VCD từ mô phỏng có SDF, công suất tăng lên 1,57811 mW. Từ TT sang FF, điện áp tăng từ 1,80 lên 1,98 V và công suất chuyển mạch (Switching) tăng 20,68%, gần mức 21% dự báo theo $V_{DD}^2$. Tại FF, thanh ghi và cây clock chiếm 59,18% tổng công suất. Cả 57 FF vẫn nhận xung mỗi chu kỳ nên chỉ giảm chuyển mạch trên đường dữ liệu sẽ có hiệu quả hạn chế.

Trong bước ECO cuối, nhóm thay `OAI21X1` bằng `OAI21X2` tại `u_acsu/g1577__4319` vì thời gian chuyển mức tại SS vượt giới hạn 12 ps. Sau ECO, mạch đạt yêu cầu về thời gian chuyển mức và setup slack tại SS giảm 8 ps, từ +126 xuống +118 ps.

Innovus ghi nhận 0 vi phạm placement, DRC, antenna và connectivity. Tệp GDSII tham chiếu các standard cell theo tên. Để xem đầy đủ hình học bên trong từng cell, cần ghép thêm GDS của thư viện 9T tương ứng. Nhóm chưa thực hiện LVS độc lập ở mức transistor.

## 7. Cấu trúc repository

| Đường dẫn | Nội dung |
|---|---|
| [`rtl/`](rtl/) | Sáu module Verilog-2001 của V5 |
| [`tb/`](tb/) | Testbench RTL, bộ vector và [mẫu giảng viên](tb/instructor/) |
| [`sim/`](sim/) | Danh sách tệp RTL và dữ liệu mô phỏng |
| [`asic/`](asic/) | Script và kết quả các đợt thiết kế trước |
| [`report/`](report/) | [Nội dung từng chương](report/chapters/), hình minh họa và script biên dịch báo cáo |
| [`spec/`](spec/) | Đề bài và đặc tả ban đầu |

**Nguồn kết quả V5** là thư mục `viterbi_project/` bên trong [gói nộp](btl_nhom_01.zip). Các thư mục `sim/cov_html_v8/`, `sim/cov_html_v9c/` và [hướng dẫn ASIC cũ](asic/report_extras/README.md) thuộc các phiên bản trước. Testbench `tb/tb_viterbi_gls.v` ở thư mục gốc chưa có Nhóm 5.

## 8. Chạy kiểm tra

Các phiên bản dùng trong báo cáo gồm Verilator 5.032, Yosys 0.52, QuestaSim 2021.2_1, Genus 21.19, Innovus 21.19 và Xcelium 24.09.

### Kiểm tra nhanh từ thư mục gốc repository

Lint RTL bằng Verilator, kiểm tra latch và tổng hợp sơ bộ bằng Yosys, sau đó chạy testbench hệ thống.

```bash
verilator --lint-only --language 1364-2001 -Wall -f sim/filelist.f --top-module viterbi_top
yosys -p "read_verilog $(echo $(cat sim/filelist.f)); hierarchy -check -top viterbi_top; proc; opt; check -assert; select -assert-none t:\$dlatch* t:\$adlatch*; stat"
yosys -p "read_verilog $(echo $(cat sim/filelist.f)); synth -top viterbi_top; stat"
verilator --binary --timing --trace -f sim/filelist.f tb/tb_viterbi_top.v --top-module tb_viterbi_top -Mdir sim/obj_dir -o simv && ./sim/obj_dir/simv
```

### Kiểm chứng V5 từ gói nộp

Giải nén vào thư mục mới để giữ nguyên kết quả đã lưu. Chạy từng bước trong `viterbi_project/` với công cụ tương ứng.

```bash
unzip btl_nhom_01.zip -d v5_check
cd v5_check/btl_nhom_01/viterbi_project

# Verilator và Yosys — lint, kiểm tra latch, unit test, RTL hệ thống và vét cạn
bash sim/run_rtl.sh

# QuestaSim — đo độ phủ trên DUT
vsim -c -do sim/run_coverage.do

# Xcelium — mô phỏng sau layout với SDF ở SS, TT và FF
# Nếu GLS đạt, chuẩn bị VCD 256 khung không lỗi và đo công suất bằng Innovus
bash sim/run_gls.sh &&
python3 sim/prepare_power.py &&
(cd physical_design/macro_flow && innovus -files power.tcl)
```

Xem log tại `sim/logs/`, báo cáo độ phủ tại `coverage_html/index.html` và waveform GLS trong `sim/waves/`. QuestaSim lưu lần chạy mới tại `sim/build/dut.ucdb`. Bản đo gốc nằm trong `cov_store/v5_dut.ucdb`. Innovus ghi báo cáo công suất mới trong `physical_design/macro_flow/`.

## 9. Tài liệu và kết quả thực nghiệm

Chương 4 của [báo cáo](bc_btl_nhom_01.pdf) trình bày kết quả kiểm chứng Baseline V1. Chương 5 mô tả quá trình tối ưu V1–V5, trong đó mục 5.4 kiểm chứng lại V5. Chương 6 trình bày layout và PPA của V5. [VPlan](Vplan_Viterbi_Decoder.xlsx) liên kết từng yêu cầu với phép thử và kết quả.

Trong `synthesis/reports/steps/ppa9.csv` của gói nộp, chỉ dùng các dòng V1–V5 để đối chiếu Bảng 5.10. Dòng `V6_Pilot_ICGPRECX1` là dữ liệu thử nghiệm bổ sung. Kết quả STA, GLS và công suất sau layout nằm trong `physical_design/reports/`, còn GDSII toàn chip nằm tại `physical_design/viterbi.gds`.
