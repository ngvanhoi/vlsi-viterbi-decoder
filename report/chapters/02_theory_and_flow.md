# 2. THEORETICAL BACKGROUND & ASIC DESIGN FLOW

## 2.1. Convolutional Coding & Viterbi Algorithm

### 2.1.1. Convolutional Encoder (K = 3, R = 1/2)

Với $K = 3$, mỗi cặp bit mã hóa phụ thuộc vào bit hiện tại và hai bit trước đó [3]. Hai phần tử nhớ $(S_0, S_1)$ lưu hai bit này, tạo $2^{K-1} = 4$ trạng thái $S_{00}, S_{01}, S_{10}, S_{11}$ như trên Hình 2.1.

![Sơ đồ bộ mã hóa tích chập (K = 3, R = 1/2)](../diagrams/fig_2_1_conv_encoder.png)

**Hình 2.1.** Sơ đồ bộ mã hóa tích chập (K = 3, R = 1/2)

Hai đa thức sinh ở Chương 1, $G_1(x) = x^2 + x + 1$ và $G_2(x) = x^2 + 1$, có các hệ số lần lượt là $(111)_2$ và $(101)_2$. Trước khi nhận $u(k)$, hai phần tử nhớ lưu $S_0 = u(k-1)$ và $S_1 = u(k-2)$. Hệ số 1 chọn bit tham gia phép XOR trong (2.1) và (2.2). Sau khi mã hóa bit $u(k)$, hai phần tử nhớ dịch theo (2.3) và (2.4).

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

| Trạng thái hiện tại<br>$S_0 S_1$ | Bit đầu vào<br>$u(k)$ | Trạng thái kế tiếp<br>$S_0^+ S_1^+$ | $O_1$ | $O_2$ | Đầu ra<br>$O_1 O_2$ |
|:---:|:---:|:---:|:---:|:---:|:---:|
| 00 ($S_{00}$) | 0 | 00 ($S_{00}$) | 0 | 0 | 00 |
| 00 ($S_{00}$) | 1 | 10 ($S_{10}$) | 1 | 1 | 11 |
| 01 ($S_{01}$) | 0 | 00 ($S_{00}$) | 1 | 1 | 11 |
| 01 ($S_{01}$) | 1 | 10 ($S_{10}$) | 0 | 0 | 00 |
| 10 ($S_{10}$) | 0 | 01 ($S_{01}$) | 1 | 0 | 10 |
| 10 ($S_{10}$) | 1 | 11 ($S_{11}$) | 0 | 1 | 01 |
| 11 ($S_{11}$) | 0 | 01 ($S_{01}$) | 0 | 1 | 01 |
| 11 ($S_{11}$) | 1 | 11 ($S_{11}$) | 1 | 0 | 10 |

Hai dòng đầu Bảng 2.1 cho thấy từ $S_{00}$, bit 0 giữ nguyên trạng thái và phát `00`, còn bit 1 đưa bộ mã hóa tới $S_{10}$ và phát `11`.

Hình 2.2 minh họa bốn bước đầu của trellis khi bộ mã hóa xuất phát từ $S_{00}$. Các nút màu xám biểu thị những trạng thái chưa thể đạt tới.

![Sơ đồ lưới trellis 4 trạng thái của mã tích chập](../diagrams/fig_2_2_trellis_diagram.png)

**Hình 2.2.** Trellis bốn trạng thái của mã tích chập (vẽ lại theo [12])

Từ $S_{00}$, bộ mã hóa chỉ có thể đến $S_{00}$ hoặc $S_{10}$ ở $t_1$. Đến $t_2$, cả bốn trạng thái đều có thể đạt được. Từ $t_3$ đến $t_8$, mỗi trạng thái đích có hai nhánh hợp lệ theo Bảng 2.1. Phần cứng dùng cùng bốn nút ACS song song trong cả tám bước.

### 2.1.2. Viterbi Decoding Principle & Design Conventions

Với bản tin dài $N$ bit, phép vét cạn phải xét $2^N$ chuỗi. Thuật toán Viterbi [1], [2], [11] dùng quy hoạch động để giữ một survivor path cho mỗi trạng thái tại từng bước. Mỗi bước có $2^{K-1}$ trạng thái đích. Với mã nhị phân đang xét, mỗi trạng thái cần một phép ACS để chọn giữa hai nhánh đi vào. Qua $N$ bước, tổng số phép ACS có độ phức tạp $O(N \cdot 2^{K-1})$. Hai đường cùng đến một trạng thái có thể đi tiếp theo cùng một chuỗi nhánh. Mỗi nhánh tiếp theo cộng cùng một chi phí vào cả hai đường. Vì vậy, loại đường có PM lớn hơn vẫn giữ được nghiệm tối ưu. Khi hai PM bằng nhau, bộ giải mã giữ một đường theo luật phá hòa ở Chương 3.

Trên kênh nhị phân đối xứng (BSC) không nhớ, mỗi bit có xác suất đảo $p$. Nếu chuỗi nhận $r$ khác từ mã $c$ ở $d = d_H(r,c)$ vị trí trong 16 bit thì có $d$ bit bị đảo và $16-d$ bit giữ nguyên. Các lần truyền độc lập nên xác suất nhận đúng chuỗi $r$ là tích của $d$ thừa số $p$ và $16-d$ thừa số $1-p$, tức $P(r \mid c) = p^d(1-p)^{16-d}$. Mỗi khi $d$ tăng một đơn vị, xác suất này giảm theo hệ số $p/(1-p) < 1$ với $0 < p < 0{,}5$. Do đó, giải mã ML chọn từ mã có khoảng cách Hamming nhỏ nhất [3], [11].

Tại bước $k$, BM của nhánh $\alpha \to s$ là khoảng cách giữa cặp bit nhận $r_k$ và nhãn kỳ vọng $c_{\alpha \to s}$.

```math
\mathrm{BM}[\alpha \to s] = d_H(r_k,\, c_{\alpha \to s}) \qquad \text{(2.5)}
```

Mỗi vị trí bit trong khung chỉ thuộc một cặp. Vì vậy, khoảng cách Hamming giữa chuỗi nhận và từ mã của một đường đi bằng tổng BM của tám nhánh trên đường đó. Với hai trạng thái trước đó (predecessor state) $\alpha$ và $\beta$ cùng hội tụ về trạng thái $s$, Path Metric (PM) tích lũy tại bước $k + 1$ được cập nhật theo phép toán Add-Compare-Select [11]:

```math
\mathrm{PM}[s, k+1] = \min\big(\mathrm{PM}[\alpha, k] + \mathrm{BM}[\alpha \to s],\; \mathrm{PM}[\beta, k] + \mathrm{BM}[\beta \to s]\big) \qquad \text{(2.6)}
```

**Ví dụ giải mã ba cặp bit đầu của khung `0xEF52`.** Theo thứ tự MSB-first, chuỗi nhận là `11 10 11 11 01 01 00 10`. Tại $t_0$, đường đi bắt đầu ở $S_{00}$ với PM bằng 0. Trong ví dụ này, ta chỉ xét các nhánh đi từ trạng thái đã đạt tới.

Ở $t_1$, cặp nhận là `11`. Hai nhánh từ $S_{00}$ tới $S_{00}$ và $S_{10}$ lần lượt có nhãn `00` và `11`. Theo (2.5), BM tương ứng là 2 và 0. Cộng với PM ban đầu, ta được PM bằng 2 tại $S_{00}$ và bằng 0 tại $S_{10}$.

Ở $t_2$, cặp nhận là `10`. Từ $S_{00}$, hai nhánh mang nhãn `00` và `11` đều có BM bằng 1, nên PM tại $S_{00}$ và $S_{10}$ cùng bằng 3. Từ $S_{10}$, nhánh tới $S_{01}$ có nhãn `10`, còn nhánh tới $S_{11}$ có nhãn `01`. Hai PM tương ứng là 0 và 2. Theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$, ta được `[3, 0, 3, 2]`.

Ở $t_3$, cặp nhận là `11`. Xét hai nhánh cùng đến $S_{00}$. Nhánh từ $S_{00}$ có tổng $3+2=5$, còn nhánh từ $S_{01}$ có tổng $0+0=0$. Theo (2.6), ACS chọn nhánh từ $S_{01}$ và cập nhật PM của $S_{00}$ bằng 0. Nhánh này ứng với bit vào 0 nên survivor history của $S_{01}$ là `10` được nối thêm bit 0 thành `100`. Trong RTL, `surv_dec[0] = 1` cho biết ACS chọn ứng viên thứ hai. Bit ghép vào history vẫn là 0.

Trong kiến trúc ban đầu (Baseline), `bmu` tính BM theo (2.5) và `acsu` chọn nhánh theo (2.6). Khối `smu_re` cập nhật 4 survivor path. Vì khung không có tail-bit để ép bộ mã hóa về $S_{00}$, cả bốn trạng thái cuối đều hợp lệ. Sau bước thứ tám, `min_selector` chọn chuỗi ứng với $\arg\min_s \mathrm{PM}[s,8]$.

Register Exchange (RE) sao chép chuỗi bit của nhánh thắng sau mỗi bước. Traceback (TB) lưu quyết định chọn nhánh, thường trong RAM, rồi truy vết ngược để dựng lại chuỗi [4]. Với khung ngắn 8 bit, RE chỉ cần 4 thanh ghi 8 bit và cho phép đọc trực tiếp kết quả sau bước thứ 8, không cần RAM hay chu kỳ truy vết.

Thiết kế dùng hard-decision với đầu vào nhị phân. Phương pháp soft-decision còn sử dụng thông tin về độ tin cậy của từng bit [11].

* **Xung nhịp và Reset:** Mạch hoạt động đồng bộ theo cạnh lên của một xung nhịp duy nhất `clk` và dùng tín hiệu reset bất đồng bộ tích cực mức thấp (active-low) `rstn`.
* **Khởi tạo trellis.** Baseline đặt PM tại $S_{00}$ bằng 0 và phạt ba trạng thái còn lại bằng 16. Sau hai bước, đường đi từ $S_{00}$ tới bất kỳ trạng thái nào cũng có PM tối đa bằng 4, đủ để loại các đường xuất phát sai (Mục 3.4).
* **Thứ tự bit (MSB-first):** Cặp bit mã hóa đầu tiên trong khung 16 bit (`input_data[15:14]`) tương ứng với bit bản tin có trọng số cao nhất (`output_data[7]`) ở đầu ra. Với `16'hEF52`, `fsm_controller` lần lượt đưa tám cặp `11 10 11 11 01 01 00 10` vào `bmu`, từ `input_data[15:14]` đến `input_data[1:0]`.
* **Quy tắc phá hòa (Tie-breaking):** Khi hai nhánh hội tụ tại một nút ACS có tổng PM bằng nhau, mạch ưu tiên nhánh từ predecessor state nhỏ hơn. Ở bước chọn kết quả cuối tại $t_8$, nếu nhiều trạng thái có cùng PM nhỏ nhất, mạch ưu tiên theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$.

## 2.2. ASIC Design Flow

Thiết kế được triển khai từ mức đặc tả RTL đến xuất tệp layout GDSII và mô phỏng sau layout có trễ SDF, kết hợp vòng lặp phản hồi tối ưu kiến trúc theo PPA như minh họa trong Hình 2.3.

![Quy trình thiết kế ASIC RTL-to-GDSII và vòng lặp tối ưu PPA](../diagrams/fig_2_3_asic_flow.png)

**Hình 2.3.** Quy trình thiết kế ASIC và vòng lặp tối ưu PPA

Từ đặc tả, nhóm mô tả kiến trúc bằng RTL, kiểm tra tĩnh, mô phỏng chức năng và đo Code Coverage. Sau tổng hợp logic, công suất ước lượng của Baseline vượt giới hạn nên nhóm quay lại sửa RTL, kiểm chứng và tổng hợp lại trước khi thiết kế vật lý.

Khi đặt và đi dây xong, nhóm kiểm tra DRC và kết nối, phân tích STA, chạy GLS với trễ SDF và dùng hoạt động chuyển mạch để đánh giá công suất. Kết quả kiểm tra quyết định việc sửa layout hoặc xuất GDSII. Bước LVS trong quy trình tổng quát ở Hình 2.3 nằm ngoài phạm vi đồ án.

## 2.3. EDA Toolchain & SkyWater 130 nm Technology

Bảng 2.2 liệt kê công cụ và thư viện theo từng bước thiết kế.

**Bảng 2.2.** Bộ công cụ EDA và công nghệ sử dụng

| Giai đoạn | Công cụ / Công nghệ | Phiên bản / Thông số chính | Vai trò trong quy trình |
|---|---|---|---|
| Kiểm tra tĩnh & tổng hợp sớm | Verilator / Yosys | Verilator 5.032 / Yosys 0.52 | Kiểm tra cú pháp Verilog-2001 [5] và cảnh báo tĩnh, mô phỏng RTL tự kiểm và tổng hợp sớm để phát hiện latch |
| Mô phỏng & Code Coverage | Siemens QuestaSim | `2021.2_1` (`vsim`, `vcover`) [9] | Mô phỏng kiểm chứng chức năng và thu thập độ phủ mã nguồn đủ 5 tiêu chí |
| Tổng hợp Logic (Synthesis) | Cadence Genus | `21.19-s055_1` [8] | Chuyển đổi RTL Verilog-2001 sang netlist mức cổng thỏa mãn ràng buộc SDC |
| Thiết kế vật lý (P&R, STA, Power) | Cadence Innovus | `21.19-s058_1` [8] | Triển khai Floorplan, Power Grid, Placement, CTS, Routing, STA đa góc, phân tích công suất theo VCD, kiểm tra DRC và xuất GDSII |
| Mô phỏng sau layout (GLS) | Cadence Xcelium | 24.09-s013 (`xrun`) [8] | Chạy kiểm chứng netlist sau layout kèm tệp trễ SDF (MAXIMUM) và xuất tệp VCD ghi nhận hoạt động chuyển mạch sau layout |
| PDK & Standard Cell Library | SkyWater 130 nm | `sky130_scl_9T_0.0.3` (9-track) [10] | Bộ PDK và thư viện standard cell 9-track, 5 lớp kim loại (`met1..met5`) ở 3 góc PVT (SS, TT, FF) |

Ở điện áp danh định 1,80 V, nhóm dùng thư viện `sky130_scl_9T`. Tệp `.v` chứa RTL hoặc netlist, `.sdc` đặt ràng buộc thời gian, `.lib` mô tả timing và công suất, còn `.lef` mô tả hình học cell. Innovus xuất trễ `.sdf` cho Xcelium và layout `.gds`.
