# CONVENTIONS & TERMINOLOGY

Các thuật ngữ và từ viết tắt chuyên ngành được sử dụng thống nhất trong toàn bộ báo cáo từ giai đoạn đặc tả, kiểm chứng RTL đến tổng hợp logic và thiết kế vật lý được định nghĩa trong Bảng 0.1.

**Bảng 0.1.** Thuật ngữ và ký hiệu viết tắt sử dụng trong báo cáo

| Thuật ngữ | Ý nghĩa |
| :--- | :--- |
| K (Constraint Length) | Độ dài ràng buộc của mã tích chập (K = 3, tương ứng 2 phần tử nhớ và 4 trạng thái trellis). |
| R (Code Rate) | Tỷ lệ mã (R = 1/2, mỗi 1 bit đầu vào tạo ra 2 bit mã hóa). |
| Hard-decision | Phương pháp giải mã sử dụng trực tiếp mức logic nhị phân 0 và 1 ở đầu vào. |
| MSB-first | Thứ tự truyền và xử lý cặp 2 bit theo chiều từ cặp bit cao nhất (`[15:14]`) xuống thấp nhất (`[1:0]`). |
| BM (Branch Metric) | Khoảng cách Hamming giữa cặp 2 bit thu được và nhãn nhánh kỳ vọng (expected symbol) trên một nhánh trellis. |
| PM (Path Metric) | Tổng BM (khoảng cách Hamming) tích lũy dọc theo một đường đi tới mỗi trạng thái. |
| ACS (Add-Compare-Select) | Phép toán cơ bản tại mỗi trạng thái trellis gồm cộng BM vào PM của predecessor state, so sánh hai nhánh hội tụ và chọn survivor path. |
| BMU (Branch Metric Unit) | Khối tổ hợp tính khoảng cách Hamming BM cho cặp bit thu `rx_pair[1:0]` so với 4 expected symbol (00, 01, 10, 11). |
| ACSU (Add-Compare-Select Unit) | Khối thực hiện song song 4 nút ACS, cập nhật 4 thanh ghi PM và xuất vector quyết định `surv_dec[3:0]`. |
| SMU (Survivor Memory Unit) | Khối lưu và cập nhật chuỗi survivor path cho 4 trạng thái (trong thiết kế này triển khai bằng kiến trúc Register Exchange, `smu_re`). |
| Survivor Path | Đường đi có giá trị PM nhỏ nhất được giữ lại cho mỗi trạng thái ở từng bước giải mã. |
| RE (Register Exchange) | Phương pháp lưu và cập nhật trực tiếp survivor path bằng mảng thanh ghi dịch sau mỗi chu kỳ ACS. |
| Tie-breaking | Quy tắc phá hòa khi các PM bằng nhau: tại ACSU ưu tiên nhánh A (predecessor state nhỏ hơn), còn tại `min_selector` ưu tiên trạng thái theo thứ tự $S_{00}, S_{01}, S_{10}, S_{11}$. |
| RTL (Register Transfer Level) | Mức trừu tượng mô tả mạch số theo thanh ghi và logic tổ hợp giữa các thanh ghi (viết bằng Verilog-2001). |
| PPA (Power, Performance, Area) | Bộ ba chỉ tiêu đánh giá thiết kế vi mạch gồm Công suất tiêu thụ, Tần số hoạt động và Diện tích silicon. |
| SDC (Synopsys Design Constraints) | Tệp ràng buộc thời gian, tải đầu ra, driving cell và thời gian chuyển mức dùng cho tổng hợp logic và triển khai vật lý. |
| MMMC / PVT | Phân tích đa chế độ đa góc (*Multi-Mode Multi-Corner*) trên các góc công nghệ – điện áp – nhiệt độ (SS, TT, FF). |
| STA (Static Timing Analysis) | Phân tích thời gian tĩnh kiểm tra điều kiện Setup và Hold trên toàn bộ đường dẫn dữ liệu. |
| CTS (Clock Tree Synthesis) | Tổng hợp Clock Tree nhằm phân phối tín hiệu `clk` tới mọi Flip-Flop với Clock Skew và độ trễ được kiểm soát chặt. |
| OCV (On-Chip Variation) | Chế độ mô hình hóa sai khác tham số trên cùng một chip trong quá trình phân tích thời gian sau đi dây. |
| DRC (Design Rule Check) | Kiểm tra quy tắc thiết kế hình học của xưởng đúc đối với layout vật lý trước khi xuất GDSII. |
| GLS / SDF | Mô phỏng mức cổng sau layout (*Gate-Level Simulation*) có gán tệp trễ chuẩn (Standard Delay Format). |
| VCD (Value Change Dump) | Tệp ghi nhận lịch sử chuyển mức logic thực tế dùng để tính chính xác công suất tiêu thụ động sau layout. |
| FF (Flip-Flop) | Phần tử nhớ tuần tự 1 bit kích hoạt theo cạnh lên xung nhịp. |
| DUT (Device Under Test) | Khối thiết kế đang được kiểm chứng (`viterbi_top`) trong testbench. |
| PDK (Process Design Kit) | Bộ dữ liệu công nghệ chế tạo gồm thư viện cell, quy tắc hình học và tệp trích xuất ký sinh (SkyWater 130nm). |
| GDSII | Định dạng tệp layout nhị phân cuối cùng bàn giao cho bước chế tạo chip. |
| LVS (Layout Versus Schematic) | Kiểm tra đối chiếu tương đương giữa netlist trích xuất từ layout GDSII và netlist gốc. |
| ML (Maximum Likelihood) | Tiêu chí giải mã hợp lý cực đại, chọn đường đi có tổng khoảng cách Hamming nhỏ nhất. |
| II (Initiation Interval) | Khoảng cách tối thiểu (tính bằng chu kỳ `clk`) giữa hai lần bắt đầu giải mã hai khung liên tiếp. |
