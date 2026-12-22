# 2. THEORETICAL BACKGROUND & ASIC DESIGN FLOW

## 2.1. Convolutional Coding & Viterbi Algorithm

### 2.1.1. Convolutional Encoder (K = 3, R = 1/2)

Bộ mã hóa tích chập có $K = 3$, $R = 1/2$ [3] sử dụng hai thanh ghi dịch 1 bit lưu trạng thái $(S_0, S_1) \in \lbrace 0,1 \rbrace^2$, tạo nên $2^{K-1} = 4$ trạng thái hợp lệ: $S_{00} = 2\text{'b00}$, $S_{01} = 2\text{'b01}$, $S_{10} = 2\text{'b10}$ và $S_{11} = 2\text{'b11}$. Sơ đồ cấu trúc bộ mã hóa trích từ đề bài được minh họa trong Hình 2.1.

![Sơ đồ bộ mã hóa tích chập (K = 3, R = 1/2)](../diagrams/fig_2_1_conv_encoder.png)

**Hình 2.1.** Sơ đồ bộ mã hóa tích chập (K = 3, R = 1/2)

Tại bước thứ $k$, với bit đầu vào $u(k) \in \lbrace 0,1 \rbrace$ và trạng thái hiện tại $(S_0, S_1)$, cặp bit mã hóa đầu ra $(O_1, O_2)$ và trạng thái kế tiếp $(S_0^+, S_1^+)$ được xác định theo hệ phương trình (2.1)–(2.4):

```math
O_1 = u(k) \oplus S_0 \oplus S_1 \qquad \text{(2.1)}
```

```math
O_2 = u(k) \oplus S_1 \qquad \text{(2.2)}
```

```math
S_0^+ = u(k) \qquad \text{(2.3)}
```

```math
S_1^+ = S_0 \qquad \text{(2.4)}
```

Bảng 2.1 liệt kê đầy đủ 8 phép chuyển trạng thái hợp lệ trên lưới trellis 4 trạng thái.

**Bảng 2.1.** Bảng chuyển trạng thái của bộ mã hóa tích chập (K = 3, R = 1/2)

| Trạng thái hiện tại ($S_0 S_1$) | Bit đầu vào $u(k)$ | Trạng thái kế tiếp ($S_0^+ S_1^+$) | $O_1$ | $O_2$ | Đầu ra ($O_1 O_2$) |
|:---:|:---:|:---:|:---:|:---:|:---:|
| 00 ($S_{00}$) | 0 | 00 ($S_{00}$) | 0 | 0 | 00 |
| 00 ($S_{00}$) | 1 | 10 ($S_{10}$) | 1 | 1 | 11 |
| 01 ($S_{01}$) | 0 | 00 ($S_{00}$) | 1 | 1 | 11 |
| 01 ($S_{01}$) | 1 | 10 ($S_{10}$) | 0 | 0 | 00 |
| 10 ($S_{10}$) | 0 | 01 ($S_{01}$) | 1 | 0 | 10 |
| 10 ($S_{10}$) | 1 | 11 ($S_{11}$) | 0 | 1 | 01 |
| 11 ($S_{11}$) | 0 | 01 ($S_{01}$) | 0 | 1 | 01 |
| 11 ($S_{11}$) | 1 | 11 ($S_{11}$) | 1 | 0 | 10 |

Quá trình chuyển trạng thái của bộ mã hóa qua các bước thời gian được biểu diễn bằng sơ đồ lưới trellis 4 trạng thái trong Hình 2.2 (trích từ đề bài, đường nét đứt ứng với bit vào 0 và nét liền ứng với bit vào 1).

![Sơ đồ lưới trellis 4 trạng thái của mã tích chập](../diagrams/fig_2_2_trellis_diagram.png)

**Hình 2.2.** Sơ đồ lưới trellis 4 trạng thái của mã tích chập

### 2.1.2. Viterbi Decoding Principle & Design Conventions

Thay vì vét cạn toàn bộ $2^N$ chuỗi đầu vào có thể xảy ra (độ phức tạp tăng theo hàm mũ của chiều dài bản tin $N$), thuật toán Viterbi [1], [2], [11] áp dụng quy hoạch động trên lưới trellis để chỉ duy trì đúng $2^{K-1} = 4$ nhánh tối ưu (survivor path) tại mỗi bước thời gian, hạ độ phức tạp xuống $O(N \cdot 2^{K-1})$. Ở chế độ giải mã hard-decision trên kênh nhị phân đối xứng (BSC) với xác suất lỗi bit $p < 0{,}5$, tiêu chí giải mã hợp lý cực đại (ML) tương đương với cực tiểu hóa tổng khoảng cách Hamming $d_H$ [3], [11]; Branch Metric (BM) của mỗi nhánh $\alpha \to s$ có nhãn nhánh kỳ vọng $c_{\alpha \to s}$ là:

```math
\text{BM}[\alpha \to s] = d_H(r_k,\, c_{\alpha \to s}) \qquad \text{(2.5)}
```

Với hai trạng thái trước đó (predecessor state) $\alpha$ và $\beta$ cùng hội tụ về trạng thái $s$, Path Metric (PM) tích lũy tại bước $k + 1$ được cập nhật theo phép toán Add-Compare-Select [11]:

```math
\text{PM}[s, k+1] = \min\big(\text{PM}[\alpha, k] + \text{BM}[\alpha \to s],\; \text{PM}[\beta, k] + \text{BM}[\beta \to s]\big) \qquad \text{(2.6)}
```

Bốn bước xử lý này ánh xạ trực tiếp sang 4 khối phần cứng trên datapath: khối `bmu` tính BM theo (2.5); khối `acsu` triển khai phép toán Add-Compare-Select theo (2.6) và loại bỏ nhánh có PM lớn hơn; khối `smu_re` lưu và cập nhật 4 chuỗi survivor path theo kiến trúc Register Exchange (phù hợp với khung ngắn 8 bit, cho phép xuất ngay dữ liệu không cần bước Traceback [4]); và khối `min_selector` chọn chuỗi ứng với $\arg\min_s \text{PM}[s, 8]$ ở bước cuối. Khác với giải mã soft-decision sử dụng trực tiếp mức tín hiệu hoặc giá trị log-likelihood đã lượng tử hóa [11], đồ án thực hiện giải mã hard-decision theo đúng yêu cầu đề bài. Thiết kế áp dụng các quy ước sau:

* **Xung nhịp và Reset:** Mạch hoạt động đồng bộ theo cạnh lên của một xung nhịp duy nhất `clk` và dùng tín hiệu reset bất đồng bộ tích cực mức thấp (active-low) `rstn`.
* **Trạng thái khởi tạo trellis:** Bộ mã hóa luôn xuất phát từ trạng thái $S_{00} = 2\text{'b00}$ ở mốc $t_0$. Giá trị PM khởi tạo bằng 0 tại $S_{00}$ và bằng 16 tại ba trạng thái còn lại trong kiến trúc Baseline (chứng minh cận tại Mục 3.4) để chỉ các đường đi xuất phát từ $S_{00}$ được chọn sau hai bước giải mã đầu tiên.
* **Thứ tự bit (MSB-first):** Cặp bit mã hóa đầu tiên trong khung 16 bit (`input_data[15:14]`) tương ứng với bit bản tin có trọng số cao nhất (`output_data[7]`) ở đầu ra.
* **Quy tắc phá hòa (Tie-breaking):** Khi hai nhánh hội tụ tại một nút ACS có tổng PM bằng nhau, mạch ưu tiên nhánh từ predecessor state nhỏ hơn. Ở bước chọn kết quả cuối tại $t_8$, nếu nhiều trạng thái có cùng PM nhỏ nhất, mạch ưu tiên theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$.

## 2.2. ASIC Design Flow

Thiết kế được triển khai từ mức đặc tả RTL đến xuất tệp layout GDSII và mô phỏng sau layout có trễ SDF, kết hợp vòng lặp phản hồi tối ưu kiến trúc theo PPA như minh họa trong Hình 2.3.

![Lưu đồ quy trình thiết kế ASIC RTL-to-GDSII và vòng lặp tối ưu PPA](../diagrams/fig_2_3_asic_flow.png)

**Hình 2.3.** Lưu đồ quy trình thiết kế ASIC và vòng lặp tối ưu PPA

## 2.3. EDA Toolchain & SkyWater 130nm Technology

Danh mục công cụ EDA, bộ PDK và thư viện standard cell sử dụng trong toàn bộ quy trình được thống kê trong Bảng 2.2.

**Bảng 2.2.** Bộ công cụ EDA và công nghệ sử dụng

| Giai đoạn | Công cụ / Công nghệ | Phiên bản / Thông số chính | Vai trò trong quy trình |
|---|---|---|---|
| Kiểm tra tĩnh & tổng hợp sớm | Verilator / Yosys | Verilator 5.032 / Yosys 0.52 | Kiểm tra cú pháp Verilog-2001 [5] (0 warning), tổng hợp sớm xác nhận 0 latch và mô phỏng RTL tự kiểm |
| Mô phỏng & Code Coverage | Siemens QuestaSim | `2021.2_1` (`vsim`, `vcover`) [9] | Mô phỏng kiểm chứng chức năng và thu thập độ phủ mã nguồn đủ 5 tiêu chí |
| Tổng hợp Logic (Synthesis) | Cadence Genus | `21.19-s055_1` [8] | Chuyển đổi RTL Verilog-2001 sang netlist mức cổng thỏa mãn ràng buộc SDC |
| Thiết kế vật lý (P&R, STA, Power) | Cadence Innovus | `21.19-s058_1` [8] | Triển khai Floorplan, Power Grid, Placement, CTS, Routing, STA đa góc, phân tích công suất theo VCD, kiểm tra DRC và xuất GDSII |
| Mô phỏng sau layout (GLS) | Cadence Xcelium | 24.09-s013 (`xrun`) [8] | Chạy kiểm chứng netlist sau layout kèm tệp trễ SDF (MAXIMUM) và xuất tệp VCD ghi nhận hoạt động chuyển mạch sau layout |
| PDK & Standard Cell Library | SkyWater 130nm | `sky130_scl_9T_0.0.3` (9-track) [10] | Bộ PDK và thư viện standard cell 9-track, 5 lớp kim loại (`met1..met5`) ở 3 góc PVT (SS, TT, FF) |
