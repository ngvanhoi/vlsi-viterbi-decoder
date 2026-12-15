# Viterbi Decoder ($K = 3, R = 1/2$)

Thiết kế bộ giải mã Viterbi quyết định cứng (`hard-decision`) bằng Verilog-2001 synthesizable, từ đặc tả kỹ thuật (`spec/`) đến mã RTL (`rtl/`) và testbench tự kiểm (`tb/`).

## Thông số & Kiến trúc chính

- **Chuẩn mã hóa:** $K = 3$, $R = 1/2$, đa thức sinh $G_1 = x^2 + x + 1$ (`111`), $G_2 = x^2 + 1$ (`101`).
- **Khung dữ liệu:** `input_data[15:0]` $\to$ `output_data[7:0]` (cấu trúc `MSB-first`, giải mã trạng thái kết thúc tối ưu qua `min_selector`).
- **Kiến trúc phần cứng (bản sign-off `v9c`, tag `v9c-3bit-ppa`):** `fsm_controller` (Moore FSM 3 khối), `bmu` (tổ hợp), `acsu` (4 nút **3-bit không bão hòa** với `INIT = 4`, chứng minh tương đương 100% khung 8 bước), `smu_re` (`Register Exchange` **24 FF** tận dụng 2 bit LSB cố định theo nhãn trạng thái), `min_selector` (so sánh 1 tầng song song + output gating) — tổng **57 Flip-Flop** sau tổng hợp (giảm từ bản baseline 5-bit `v8-5bit-pnr` với `73` bit RTL / `67` FF).
- **Timing cố định:** `9` chu kỳ (`viterbi_enable == 1` $\to$ `output_done == 1`), `10` chu kỳ ($\to$ phía nhận chốt `output_data[7:0]`), `11` chu kỳ (khoảng cách tối thiểu giữa 2 khung liên tiếp).
- **Kết quả PPA & Sign-off (`v9c` @ `200 MHz`, PDK `sky130_scl_9T`):**
  - Mục tiêu đề bài: $F_{\text{clk}} \ge 200\text{ MHz}$, $\text{Area} \le 7000\ \mu\text{m}^2$, $\text{Power} \le 1{,}5\text{ mW}$.
  - Đạt thực tế (Post-Route Sign-off): `Die Area = 6805,90 µm²` (`Core = 6067,42 µm²`, `StdCell = 5351,36 µm²`), `Setup Slack = +0,950 ns` (`view_ss`), `Hold Slack = +0,078 ns` (`view_ff`), công suất VCD **`TT = 1,329 mW` / `SS = 1,023 mW`**, `0` DRC, `0` Connectivity.

## Cấu trúc thư mục

```text
Viterbi_Decoder/
├── rtl/                 # 6 module Verilog-2001: bmu, acsu, smu_re, min_selector, fsm_controller, viterbi_top
├── tb/                  # 5 unit TB + tb_viterbi_top.v + tb_viterbi_gls.v + vector kiểm thử (35.091 ca)
├── sim/                 # filelist.f, HTML Code Coverage DUT-only (cov_html_v8/, cov_html_v9c/)
├── asic/                # constraints.sdc, mmmc.view, run_{genus,innovus}.tcl, reports/, results/, report_extras/
├── report/              # Bản thảo báo cáo (chapters/), 30 hình/biểu đồ (diagrams/), scripts/, data/, outline
└── spec/                # Tài liệu đặc tả gốc (requirements.md, Requirements.pdf, Vplan PDF)
```
*(Chi tiết đối chiếu các tệp báo cáo cho cả bản Baseline `v8` và bản Tối ưu `v9c` xem tại [asic/report_extras/README.md](asic/report_extras/README.md).)*

## Giao diện `viterbi_top`

| Tín hiệu | Hướng | Độ rộng | Mô tả |
|---|---|---:|---|
| `clk` | `input` | 1 | Xung nhịp hệ thống (cạnh lên) |
| `rstn` | `input` | 1 | Reset bất đồng bộ tích cực mức thấp |
| `viterbi_enable` | `input` | 1 | Cho phép bắt đầu phiên giải mã |
| `input_data` | `input` | 16 | Khung dữ liệu 16 bit đầu vào |
| `output_data` | `output` | 8 | Bản tin 8 bit đã giải mã |
| `output_done` | `output` | 1 | Xung báo hoàn tất giải mã (1 chu kỳ) |

## Chạy kiểm định nhanh (từ thư mục gốc `Viterbi_Decoder/`)

1. **Cổng 1 — Lint Verilog-2001 (`verilator`):**
   ```bash
   verilator --lint-only --language 1364-2001 -Wall -f sim/filelist.f --top-module viterbi_top
   ```
2. **Cổng 2 — Kiểm tra 0 latch & tổng hợp sớm (`yosys`):**
   ```bash
   yosys -p "read_verilog $(echo $(cat sim/filelist.f)); hierarchy -check -top viterbi_top; proc; opt; check -assert; select -assert-none t:\$dlatch* t:\$adlatch*; stat"
   yosys -p "read_verilog $(echo $(cat sim/filelist.f)); synth -top viterbi_top; stat"
   ```
3. **Cổng 3 — Mô phỏng tự kiểm (`verilator`):**
   ```bash
   verilator --binary --timing --trace -f sim/filelist.f tb/tb_viterbi_top.v --top-module tb_viterbi_top -Mdir sim/obj_dir -o simv && ./sim/obj_dir/simv
   ```

## Trạng thái kiểm chứng hiện tại (`v9c` Sign-off)

- **Cổng 1–2 (Static & Synthesis Check):** 0 error, 0 warning (`verilator --lint-only -Wall`), 0 latch (`yosys`); tổng hợp Genus cho **329 cells** (`57` `DFFRX1` + `272` comb).
- **Cổng 3 (RTL Simulation):** **35.091 / 35.091 kiểm tra PASS (`0 FAIL`)** (`tb_viterbi_top.v`: EF52 `C0..C12`, 256 mẫu sạch, 34.816 mẫu lỗi 1–2 bit, các ca biên), **371 / 371 PASS** trên 5 unit testbench và **65.536 / 65.536 PASS** khi vét cạn toàn bộ không gian đầu vào 16-bit.
- **Cổng 4 (Lab EDA & Sign-off):** QuestaSim DUT Code Coverage đạt **100,00%** (`138/138` bin trên `v9c`; `143/143` bin trên Baseline `v8`); Cadence Innovus đạt **0 DRC / 0 Connectivity**; Xcelium SDF Post-Layout GLS đạt **35.075 / 35.075 PASS (`0 FAIL`)** kèm **100% VCD net annotation**.
