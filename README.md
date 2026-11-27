# Viterbi Decoder ($K = 3, R = 1/2$)

Thiết kế bộ giải mã Viterbi quyết định cứng (`hard-decision`) bằng Verilog-2001 synthesizable, từ đặc tả kỹ thuật (`spec/`) đến mã RTL (`rtl/`) và testbench tự kiểm (`tb/`).

## Thông số & Kiến trúc chính

- **Chuẩn mã hóa:** $K = 3$, $R = 1/2$, đa thức sinh $G_1 = x^2 + x + 1$ (`111`), $G_2 = x^2 + 1$ (`101`).
- **Khung dữ liệu:** `input_data[15:0]` $\to$ `output_data[7:0]` (cấu trúc `MSB-first`, giải mã trạng thái kết thúc tối ưu qua `min_selector`).
- **Kiến trúc phần cứng:** `fsm_controller` (Moore FSM 3 khối), `bmu` (tổ hợp), `acsu` (4 nút 5 bit không bão hòa), `smu_re` (`Register Exchange` 4×8 bit), `min_selector` (cây so sánh 2 tầng) — tổng **73 bit** thanh ghi ở mức RTL.
- **Timing cố định:** `9` chu kỳ (`viterbi_enable == 1` $\to$ `output_done == 1`), `10` chu kỳ ($\to$ phía nhận chốt `output_data[7:0]`), `11` chu kỳ (khoảng cách tối thiểu giữa 2 khung liên tiếp).
- **Mục tiêu PPA (lab):** $F_{\text{clk}} \ge 200\text{ MHz}$, $\text{Area} \le 7000\ \mu\text{m}^2$, $\text{Power} \le 1{,}5\text{ mW}$.

## Cấu trúc thư mục

```text
Viterbi_Decoder/
├── rtl/               # 6 module Verilog-2001: bmu, acsu, smu_re, min_selector, fsm_controller, viterbi_top
├── tb/                # tb_viterbi_top.v, output.txt (256 mẫu vào), input.txt (256 mẫu ra), error_vectors.txt (34.816 mẫu lỗi)
├── sim/               # filelist.f (6 tệp RTL theo thứ tự biên dịch)
└── spec/              # Tài liệu đặc tả yêu cầu và báo cáo đặc tả thiết kế (PDF)
```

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

## Trạng thái kiểm chứng hiện tại

- **Cổng 1–2:** 0 error, 0 warning, 0 latch (`$dlatch*`/`$adlatch*`); tổng hợp Yosys cho **67 FF 1-bit** (tối ưu 6 FF hằng/trùng lặp trong `smu_re` từ 73 bit khai báo RTL).
- **Cổng 3:** **35.090 / 35.090 kiểm tra PASS (0 FAIL)**, gồm khung mẫu `16'hEF52 -> 8'h9A` (khớp `C0..C12`), 256 mẫu sạch, 34.816 mẫu lỗi 1–2 bit và các ca biên điều khiển.
- **Cổng 4 (Lab EDA):** Sẵn sàng chạy Coverage (Xcelium/IMC) và Synthesis/STA/Layout (Genus/Tempus/Innovus).
