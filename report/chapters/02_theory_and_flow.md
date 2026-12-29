# 2. THEORETICAL BACKGROUND AND ASIC DESIGN FLOW

## 2.1. Convolutional Coding and Viterbi Algorithm

### 2.1.1. Convolutional Encoder (K = 3, R = 1/2)

Với $K = 3$, mỗi cặp bit mã hóa phụ thuộc vào bit hiện tại và hai bit trước đó. Hai phần tử nhớ $(S_0, S_1)$ lưu hai bit này, tạo $2^{K-1} = 4$ trạng thái $S_{00}, S_{01}, S_{10}, S_{11}$ như trên Hình 2.1.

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

**Bảng 2.1.** Chuyển trạng thái của bộ mã hóa tích chập (K = 3, R = 1/2)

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

Xét bản tin `0x9A`, tức `10011010` theo thứ tự MSB-first. Bộ mã hóa bắt đầu ở trạng thái `00`. Ở mỗi bước, hai phép XOR dùng giá trị của các phần tử nhớ trước khi dịch. Bảng 2.2 ghi lại các giá trị này để đối chiếu với cặp bit đưa vào bộ giải mã.

**Bảng 2.2.** Mã hóa bản tin 0x9A từ trạng thái 00

| Bước | Bit vào | Trạng thái trước | Cặp bit ra | Trạng thái sau |
|---:|:---:|:---:|:---:|:---:|
| 1 | 1 | 00 | 11 | 10 |
| 2 | 0 | 10 | 10 | 01 |
| 3 | 0 | 01 | 11 | 00 |
| 4 | 1 | 00 | 11 | 10 |
| 5 | 1 | 10 | 01 | 11 |
| 6 | 0 | 11 | 01 | 01 |
| 7 | 1 | 01 | 00 | 10 |
| 8 | 0 | 10 | 10 | 01 |

Ở bước 5, bit vào là 1 và trạng thái trước là `10`. Theo (2.1) và (2.2), $O_1 = 1 \oplus 1 \oplus 0 = 0$ và $O_2 = 1 \oplus 0 = 1$. Cặp `01` này nằm ở hai vị trí bit 7 và 6 của khung. Ghép tám cặp theo thứ tự phát, ta được `1110 1111 0101 0010`, tức `0xEF52`. Hai bit cuối của bản tin lần lượt là 1 và 0. Do trạng thái lưu bit mới nhất trước, trạng thái cuối là `01`.

Hình 2.2 minh họa bốn bước đầu của trellis trong đề bài, với trạng thái ban đầu $S_{00}$. Các nút màu xám biểu thị những trạng thái chưa thể đạt tới.

![Sơ đồ lưới trellis 4 trạng thái của mã tích chập](../diagrams/fig_2_2_trellis_diagram.png)

**Hình 2.2.** Trellis bốn trạng thái của mã tích chập

Từ $S_{00}$, bộ mã hóa chỉ có thể đến $S_{00}$ hoặc $S_{10}$ ở $t_1$. Đến $t_2$, cả bốn trạng thái đều có thể đạt được. Từ $t_3$ đến $t_8$, mỗi trạng thái đích có hai nhánh hợp lệ theo Bảng 2.1. Phần cứng dùng cùng bốn nút ACS song song trong cả tám bước.

### 2.1.2. Viterbi Decoding Principle and Design Conventions

Với bản tin dài $N$ bit, phép vét cạn phải xét $2^N$ chuỗi. Thuật toán Viterbi dùng quy hoạch động để giữ một survivor path cho mỗi trạng thái tại từng bước. Mỗi bước có $2^{K-1}$ trạng thái đích. Với mã nhị phân đang xét, mỗi trạng thái cần một phép ACS để chọn giữa hai nhánh đi vào. Qua $N$ bước, tổng số phép ACS có độ phức tạp $O(N \cdot 2^{K-1})$. Hai đường cùng đến một trạng thái có thể đi tiếp theo cùng một chuỗi nhánh. Mỗi nhánh tiếp theo cộng cùng một chi phí vào cả hai đường. Vì vậy, loại đường có PM lớn hơn vẫn giữ được nghiệm tối ưu. Khi hai PM bằng nhau, bộ giải mã giữ một đường theo luật phá hòa ở Chương 3.

Trên kênh nhị phân đối xứng (BSC) không nhớ, mỗi bit có xác suất đảo $p$. Nếu chuỗi nhận $r$ khác từ mã $c$ ở $d = d_H(r,c)$ vị trí trong 16 bit thì có $d$ bit bị đảo và $16-d$ bit giữ nguyên. Các lần truyền độc lập nên xác suất quan sát được chuỗi $r$ khi truyền từ mã $c$ là tích của $d$ thừa số $p$ và $16-d$ thừa số $1-p$, tức $P(r \mid c) = p^d(1-p)^{16-d}$. Mỗi khi $d$ tăng một đơn vị, xác suất này giảm theo hệ số $p/(1-p) < 1$ với $0 < p < 0{,}5$. Do đó, giải mã ML chọn từ mã có khoảng cách Hamming nhỏ nhất.

Tại bước $k$, BM của nhánh $\alpha \to s$ là khoảng cách giữa cặp bit nhận $r_k$ và nhãn kỳ vọng $c_{\alpha \to s}$. Cặp $r_k$ (với $k = 0..7$) đưa trellis từ mốc $t_k$ sang $t_{k+1}$; chẳng hạn trong C3, mạch dùng $r_0$ để tính PM tại $t_1$.

```math
\mathrm{BM}[\alpha \to s] = d_H(r_k,\, c_{\alpha \to s}) \qquad \text{(2.5)}
```

Mỗi vị trí bit trong khung chỉ thuộc một cặp. Vì vậy, khoảng cách Hamming giữa chuỗi nhận và từ mã của một đường đi bằng tổng BM của tám nhánh trên đường đó. Với hai trạng thái trước đó (predecessor state) $\alpha$ và $\beta$ cùng hội tụ về trạng thái $s$, Path Metric (PM) tích lũy tại bước $k + 1$ được cập nhật theo phép toán Add-Compare-Select:

```math
\mathrm{PM}[s, k+1] = \min\big(\mathrm{PM}[\alpha, k] + \mathrm{BM}[\alpha \to s],\; \mathrm{PM}[\beta, k] + \mathrm{BM}[\beta \to s]\big) \qquad \text{(2.6)}
```

Ví dụ giải mã ba cặp bit đầu của khung `0xEF52`. Theo thứ tự MSB-first, chuỗi nhận là `11 10 11 11 01 01 00 10`. Tại $t_0$, đường đi bắt đầu ở $S_{00}$ với PM bằng 0. Trong ví dụ này, ta chỉ xét các nhánh đi từ trạng thái đã đạt tới.

Ở $t_1$, cặp nhận là `11`. Hai nhánh từ $S_{00}$ tới $S_{00}$ và $S_{10}$ lần lượt có nhãn `00` và `11`. Theo (2.5), BM tương ứng là 2 và 0. Cộng với PM ban đầu, ta được PM bằng 2 tại $S_{00}$ và bằng 0 tại $S_{10}$.

Ở $t_2$, cặp nhận là `10`. Từ $S_{00}$, hai nhánh mang nhãn `00` và `11` đều có BM bằng 1, nên PM tại $S_{00}$ và $S_{10}$ cùng bằng 3. Từ $S_{10}$, nhánh tới $S_{01}$ có nhãn `10`, còn nhánh tới $S_{11}$ có nhãn `01`. Hai PM tương ứng là 0 và 2. Theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$, ta được `[3, 0, 3, 2]`.

Ở $t_3$, cặp nhận là `11`. Xét hai nhánh cùng đến $S_{00}$. Nhánh từ $S_{00}$ có tổng $3+2=5$, còn nhánh từ $S_{01}$ có tổng $0+0=0$. Theo (2.6), ACS chọn nhánh từ $S_{01}$ và cập nhật PM của $S_{00}$ bằng 0. Nhánh này ứng với bit vào 0 nên survivor history của $S_{01}$ là `10` được nối thêm bit 0 thành `100`. Trong RTL, `surv_dec[0] = 1` cho biết ACS chọn ứng viên thứ hai. Bit ghép vào history vẫn là 0.

Bảng 2.3 tiếp tục phép tính đến hết khung. Các cột PM và cột chọn nhánh cùng theo thứ tự `00, 01, 10, 11`. Ký hiệu A và B lần lượt chỉ tiền nhiệm có chỉ số nhỏ hơn và lớn hơn trong cặp đi vào một trạng thái. Dấu gạch ngang chỉ trạng thái chưa tới được hoặc chưa có quyết định. Cột cuối ghi chuỗi bit trên đường có PM nhỏ nhất tại bước đang xét.

**Bảng 2.3.** PM và quyết định ACS qua tám bước giải mã khung 0xEF52

| Mốc | Cặp nhận | PM 00 | PM 01 | PM 10 | PM 11 | Nhánh chọn | Chuỗi có PM nhỏ nhất |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| t0 | - | 0 | - | - | - | - | - |
| t1 | 11 | 2 | - | 0 | - | A - A - | 1 |
| t2 | 10 | 3 | 0 | 3 | 2 | A A A A | 10 |
| t3 | 11 | 0 | 3 | 2 | 3 | B B B B | 100 |
| t4 | 11 | 2 | 3 | 0 | 3 | A A A A | 1001 |
| t5 | 01 | 3 | 2 | 3 | 0 | A A A A | 10011 |
| t6 | 01 | 3 | 0 | 3 | 2 | B B B B | 100110 |
| t7 | 00 | 2 | 3 | 0 | 3 | B B B B | 1001101 |
| t8 | 10 | 3 | 0 | 3 | 2 | A A A A | 10011010 |

Ở bước cuối, hai nhánh tới `01` xuất phát từ `10` và `11`. Cặp nhận `10` khớp nhãn nhánh thứ nhất và khác cả hai bit của nhãn `01` trên nhánh thứ hai. Hai tổng lần lượt bằng 0 + 0 = 0 và 3 + 2 = 5. ACS giữ đường từ `10` và ghép bit 0, thu được `10011010`. PM bằng 0 trên toàn bộ đường này vì khung không bị đảo bit. Khi có lỗi, đường tốt nhất ở một bước có thể bị thay thế ở bước sau, nên mạch vẫn phải giữ history của cả bốn trạng thái.

Trong kiến trúc ban đầu (Baseline), `bmu` tính BM theo (2.5) và `acsu` chọn nhánh theo (2.6). Khối `smu_re` cập nhật 4 survivor path. Vì khung không có tail-bit để ép bộ mã hóa về $S_{00}$, cả bốn trạng thái cuối đều hợp lệ. Sau bước thứ tám, `min_selector` chọn chuỗi ứng với $\arg\min_s \mathrm{PM}[s,8]$.

Có hai cách lưu thông tin để khôi phục bản tin. Với Register Exchange, mỗi trạng thái giữ cả chuỗi bit của đường thắng. Bốn hàng 8 bit của Baseline cần 32 bit thanh ghi ở mức RTL. Sau bước thứ tám, `min_selector` chỉ cần chọn một hàng. Sau mỗi bước ACS, `smu_re` cập nhật lịch sử đường đi của cả bốn trạng thái. Thao tác này có thể làm nhiều bit thanh ghi chuyển mức cùng lúc.

Với Traceback, mỗi nút lưu một bit chỉ nhánh A hoặc B. Nếu lưu đủ cả bốn quyết định ở tám bước, bộ nhớ cũng cần 32 bit, chưa kể thanh ghi điều khiển và dữ liệu ra. Sau khi biết trạng thái cuối, mạch lần ngược các quyết định để tìm chuỗi bit. Một thiết kế đọc lùi từng bước cần tám lượt truy vết cho khung này. Số chu kỳ thực tế còn phụ thuộc vào cách tổ chức bộ nhớ.

Nhóm chọn Register Exchange vì mỗi trạng thái chỉ cần lưu 8 bit của bản tin và giao thức yêu cầu dữ liệu sẵn sàng trong C11. Chương 5 trình bày cách giảm số bit phải lưu xuống 24. Nhóm chỉ tổng hợp phương án Register Exchange nên chưa có số liệu so sánh công suất với Traceback.

Thiết kế dùng hard-decision với đầu vào nhị phân. Phương pháp soft-decision còn sử dụng thông tin về độ tin cậy của từng bit.

* Xung nhịp và Reset: Mạch hoạt động đồng bộ theo cạnh lên của một xung nhịp duy nhất `clk` và dùng tín hiệu reset bất đồng bộ tích cực mức thấp (active-low) `rstn`.
* Khởi tạo trellis. Baseline đặt PM tại $S_{00}$ bằng 0 và phạt ba trạng thái còn lại bằng 16. Sau hai bước, đường đi từ $S_{00}$ tới bất kỳ trạng thái nào cũng có PM tối đa bằng 4, đủ để loại các đường xuất phát sai (Mục 3.4).
* Thứ tự bit (MSB-first): Cặp bit mã hóa đầu tiên trong khung 16 bit (`input_data[15:14]`) tương ứng với bit bản tin có trọng số cao nhất (`output_data[7]`) ở đầu ra. Với `16'hEF52`, `fsm_controller` lần lượt đưa tám cặp `11 10 11 11 01 01 00 10` vào `bmu`, từ `input_data[15:14]` đến `input_data[1:0]`.
* Quy tắc phá hòa (Tie-breaking): Khi hai nhánh hội tụ tại một nút ACS có tổng PM bằng nhau, mạch ưu tiên nhánh từ predecessor state nhỏ hơn. Ở bước chọn kết quả cuối tại $t_8$, nếu nhiều trạng thái có cùng PM nhỏ nhất, mạch ưu tiên theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$.

### 2.1.3. Free Distance and Finite Frames

Với mã tích chập tuyến tính, khoảng cách tự do là trọng số Hamming nhỏ nhất của một đường khác đường toàn 0, tách khỏi trạng thái `00` rồi nhập lại `00`. Có thể tính trực tiếp đại lượng này từ Bảng 2.1 bằng cách gán cho mỗi nhánh trọng số bằng số bit 1 trên nhãn.

Để rời `00`, đường đi phải qua `00 -> 10` với nhãn `11`, trọng số 2. Để quay lại lần đầu, nó phải đi qua `01 -> 00`, cũng có trọng số 2. Cả hai nhánh rời `10` đều có trọng số 1, nên tổng trọng số ít nhất là 5. Chuỗi vào `100` đi qua `00 -> 10 -> 01 -> 00`, phát `11 10 11` và đạt đúng cận này. Do đó $d_{\mathrm{free}} = 5$.

Khung của đề bài kết thúc ngay sau bit thứ tám. Hai bản tin `0x00` và `0x01` cho hai từ mã `0x0000` và `0x0003`. Hai đường chỉ tách nhau ở bước cuối và chưa nhập lại khi dừng giải mã. Khoảng cách giữa hai từ mã là 2. Mặt khác, tại bit đầu tiên mà hai bản tin khác nhau, trạng thái trước đó vẫn giống nhau. Vì cả hai đa thức sinh đều chứa bit vào, cả hai bit đầu ra ở bước này đều khác nhau. Khoảng cách giữa hai từ mã phân biệt vì thế luôn ít nhất bằng 2.

Như vậy, tập 256 từ mã dài 16 bit có $d_{\min}=2$. Khi nhận `0x0001`, cả `0x0000` và `0x0003` đều cách chuỗi nhận một bit. Không có cách chọn nào bảo đảm khôi phục đúng cả hai bản tin trong tình huống này. Tỷ lệ khôi phục ở Chương 4 phụ thuộc vào vị trí lỗi và luật phá hòa, ngay cả khi bộ giải mã luôn chọn một đường có PM nhỏ nhất.

## 2.2. ASIC Design Flow

Thiết kế được triển khai từ mức đặc tả RTL đến xuất tệp layout GDSII và mô phỏng sau layout có trễ SDF, kết hợp vòng lặp phản hồi tối ưu kiến trúc theo PPA như minh họa trong Hình 2.3.

![Quy trình thiết kế ASIC RTL-to-GDSII và vòng lặp tối ưu PPA](../diagrams/fig_2_3_asic_flow.png)

**Hình 2.3.** Quy trình thiết kế ASIC và vòng lặp tối ưu PPA

Từ đặc tả, nhóm mô tả kiến trúc bằng RTL, kiểm tra tĩnh, mô phỏng chức năng và đo Code Coverage. Sau tổng hợp, Genus ước lượng công suất của V1 tại SS theo phương pháp vectorless là 1,64703 mW, vượt mục tiêu 1,50 mW. Nhóm điều chỉnh RTL, kiểm chứng và tổng hợp lại trước khi thiết kế vật lý.

Hình 2.3 minh họa quy trình thiết kế ASIC tổng quát. Khi đặt và đi dây xong, nhóm kiểm tra DRC và kết nối, phân tích STA, chạy GLS với trễ SDF và dùng hoạt động chuyển mạch để đánh giá công suất; phạm vi bài tập lớn dừng ở xuất GDSII và chưa gồm bước LVS mức transistor.

## 2.3. EDA Toolchain and SkyWater 130 nm Technology

Bảng 2.4 liệt kê công cụ và thư viện theo từng bước thiết kế.

**Bảng 2.4.** Bộ công cụ EDA và công nghệ sử dụng

| Giai đoạn | Công cụ / Công nghệ | Phiên bản / Thông số chính | Vai trò trong quy trình |
|---|---|---|---|
| Kiểm tra tĩnh & tổng hợp sớm | Verilator / Yosys | Verilator 5.032 / Yosys 0.52 | Kiểm tra cú pháp Verilog-2001 và cảnh báo tĩnh, mô phỏng RTL tự kiểm và tổng hợp sớm để phát hiện latch |
| Mô phỏng & Code Coverage | Siemens QuestaSim | `2021.2_1` (`vsim`, `vcover`) | Mô phỏng kiểm chứng chức năng và thu thập độ phủ mã nguồn đủ 5 tiêu chí |
| Tổng hợp Logic (Synthesis) | Cadence Genus | `21.19-s055_1` | Chuyển đổi RTL Verilog-2001 sang netlist mức cổng thỏa mãn ràng buộc SDC |
| Thiết kế vật lý (P&R, STA, Power) | Cadence Innovus | `21.19-s058_1` | Triển khai Floorplan, Power Grid, Placement, CTS, Routing, STA đa góc, phân tích công suất theo VCD, kiểm tra DRC và xuất GDSII |
| Mô phỏng sau layout (GLS) | Cadence Xcelium | 24.09-s013 (`xrun`) | Chạy kiểm chứng netlist sau layout kèm tệp trễ SDF (MAXIMUM) và xuất tệp VCD ghi nhận hoạt động chuyển mạch sau layout |
| PDK & Standard Cell Library | SkyWater 130 nm | `sky130_scl_9T` (bộ thư viện lab, `CoreSite` 0,46 × 4,14 µm) | Thư viện standard cell 9-track (`sky130_scl_9T.tlef`, `.lef`, `_phyCells.lef` và tệp Liberty SS/TT/FF) với 5 lớp kim loại (`met1..met5`); công nghệ nền SkyWater 130 nm |

Ở điện áp danh định 1,80 V, nhóm sử dụng bộ thư viện `sky130_scl_9T` do lab cung cấp (`CoreSite` 0,46 × 4,14 µm, 5 lớp kim loại `met1..met5`), khác với các họ thư viện mô tả trong tài liệu SkyWater PDK công khai. Tệp `.v` chứa code RTL hoặc netlist, `.sdc` đặt ràng buộc thời gian, `.lib` mô tả timing và công suất, còn `.lef` mô tả hình học cell. Innovus xuất trễ `.sdf` cho Xcelium và layout `.gds`.

## 2.4. Timing, PVT and Power

Với hai Flip-Flop dùng chung clock, dữ liệu mới phải tới đầu D đủ sớm trước cạnh chốt kế tiếp và không được thay đổi quá sớm sau cạnh chốt hiện tại. Gọi $t_{cq}$ là độ trễ từ clock đến Q, $t_d$ là độ trễ đường dữ liệu và $T$ là chu kỳ clock. Nếu bỏ qua skew và uncertainty, hai điều kiện có dạng sau.

* Setup yêu cầu $t_{cq,\max}+t_{d,\max}+t_{\mathrm{setup}}\le T$. Đường dữ liệu chậm nhất giới hạn tần số.
* Hold yêu cầu $t_{cq,\min}+t_{d,\min}\ge t_{\mathrm{hold}}$. Khi kiểm tra hold trên cùng một cạnh clock, tăng chu kỳ chỉ làm cạnh kế tiếp đến muộn hơn. Dữ liệu mới vẫn có thể đến quá sớm sau cạnh hiện tại.

Khi clock đã qua Clock Tree, độ trễ tới chân clock của hai Flip-Flop có thể khác nhau. Công cụ STA tính các thời điểm đến và thời điểm yêu cầu theo từng đường. Với đường đi tới cổng ra, ràng buộc Output Delay dành một phần chu kỳ cho mạch nhận bên ngoài. Đây là lý do hai đường cùng chu kỳ clock có thể có Required Time khác nhau.

Một góc PVT xác định tổ hợp đặc tính công nghệ, điện áp nguồn và nhiệt độ. Trong cấu hình ở Chương 5, nhóm kiểm tra setup tại SS và TT, hold tại FF. Thay đổi góc đồng thời làm thay đổi nhiều tham số của cell, nên chênh lệch giữa hai góc chưa cho biết riêng ảnh hưởng của nhiệt độ hay điện áp.

Với một tải điện dung $C$, công suất nạp tải trung bình có thể ước lượng bằng $P_{\mathrm{sw}} \approx \alpha C V_{\mathrm{DD}}^2 f$. Ở đây $\alpha$ là số lần chuyển từ 0 lên 1 trung bình trong một chu kỳ và $f$ là tần số clock. Công thức mô tả phần Switching của tải. Khi đối chiếu giới hạn 1,5 mW, nhóm dùng tổng công suất do công cụ báo cáo, gồm cả Internal bên trong cell và Leakage.

Khi phân tích vectorless, công cụ ước lượng tần suất chuyển mạch theo các giả định đầu vào. Với VCD, công cụ đọc các lần đổi giá trị tín hiệu do mô phỏng ghi lại. Nếu mô phỏng không nạp SDF, tín hiệu có thể đi qua nhiều tầng logic trong cùng một thời điểm. Khi nạp SDF, độ trễ khác nhau giữa các nhánh có thể tạo thêm xung ngắn hoặc làm thay đổi thời điểm chuyển mức. Vì vậy, để so sánh hai kết quả, cần biết cả tập dữ liệu, khoảng thời gian ghi VCD, cách mô phỏng trễ và góc PVT dùng để tính công suất.
