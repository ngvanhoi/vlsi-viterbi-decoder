# CONVENTIONS AND TERMINOLOGY

Bảng 0.1 giải thích các thuật ngữ và ký hiệu viết tắt dùng trong báo cáo.

**Bảng 0.1.** Thuật ngữ và ký hiệu viết tắt sử dụng trong báo cáo

| Thuật ngữ | Ý nghĩa |
| :--- | :--- |
| ASIC (Application-Specific Integrated Circuit) | Vi mạch tích hợp chuyên dụng. |
| EDA (Electronic Design Automation) | Tự động hóa thiết kế điện tử. |
| IP (Intellectual Property) | Lõi chức năng có thể tích hợp lại trong thiết kế khác. |
| FSM (Finite State Machine) | Máy trạng thái hữu hạn điều khiển trình tự giải mã. |
| BSC (Binary Symmetric Channel) | Kênh nhị phân có cùng xác suất đảo bit theo hai chiều. |
| Predecessor State | Trạng thái ở bước trước nối tới trạng thái đích qua một nhánh trellis. |
| Expected Symbol | Cặp bit mà bộ mã hóa tạo ra trên nhánh đang xét. |
| K (Constraint Length) | Độ dài ràng buộc của mã tích chập (K = 3, tương ứng 2 phần tử nhớ và 4 trạng thái trellis). |
| R (Code Rate) | Tỷ lệ mã (R = 1/2, mỗi bit đầu vào tạo ra 2 bit mã hóa). |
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
| Tie-breaking | Khi hai tổng PM + BM bằng nhau, ACSU chọn nhánh A (trạng thái tiền nhiệm có chỉ số nhỏ hơn). Nếu nhiều trạng thái cuối có cùng PM nhỏ nhất, `min_selector` chọn trạng thái có chỉ số nhỏ nhất. |
| RTL (Register Transfer Level) | Mức trừu tượng mô tả mạch số theo thanh ghi và logic tổ hợp giữa các thanh ghi (viết bằng Verilog-2001). |
| PPA (Power, Performance, Area) | Bộ ba chỉ tiêu đánh giá thiết kế vi mạch gồm Công suất tiêu thụ, Tần số hoạt động và Diện tích silicon. |
| SDC (Synopsys Design Constraints) | Tệp ràng buộc thời gian, tải đầu ra, driving cell và thời gian chuyển mức dùng cho tổng hợp logic và triển khai vật lý. |
| LEF (Library Exchange Format) | Mô tả vật lý rút gọn của cell, chân kết nối và lớp đi dây. |
| QoR (Quality of Results) | Các chỉ số đánh giá chất lượng kết quả tổng hợp. |
| MMMC (Multi-Mode Multi-Corner) | Phân tích thiết kế ở nhiều chế độ và góc hoạt động. |
| PVT (Process, Voltage, Temperature) | Điều kiện công nghệ, điện áp và nhiệt độ. |
| SS / TT / FF (PVT Corners) | Slow-Slow, Typical-Typical và Fast-Fast tương ứng với góc chậm, danh định và nhanh của cặp transistor NMOS và PMOS. |
| STA (Static Timing Analysis) | Phân tích thời gian tĩnh kiểm tra điều kiện Setup và Hold trên các đường có ràng buộc theo từng chế độ hoạt động. |
| CTS (Clock Tree Synthesis) | Tổng hợp Clock Tree nhằm phân phối tín hiệu `clk` tới mọi Flip-Flop với Clock Skew và độ trễ được kiểm soát chặt. |
| DRC (Design Rule Check) | Kiểm tra quy tắc thiết kế hình học của xưởng đúc đối với layout vật lý trước khi xuất GDSII. |
| GLS / SDF | GLS mô phỏng netlist mức cổng; SDF chứa thông tin trễ có thể nạp kèm khi mô phỏng. |
| VCD (Value Change Dump) | Tệp ghi nhận lịch sử chuyển mức logic theo thời gian dùng để ước lượng công suất động (trước placement và sau layout). |
| FF (Flip-Flop) | Phần tử nhớ tuần tự 1 bit kích hoạt theo cạnh lên xung nhịp (phân biệt với góc PVT nhanh bằng cách viết 57 FF và góc FF). |
| DUT (Device Under Test) | Khối thiết kế đang được kiểm chứng (`viterbi_top`) trong testbench. |
| PDK (Process Design Kit) | Bộ dữ liệu công nghệ chế tạo gồm thư viện cell, quy tắc hình học và tệp trích xuất ký sinh (SkyWater 130 nm). |
| GDSII | Định dạng tệp layout nhị phân cuối cùng xuất cho bước chế tạo chip. |
| LVS (Layout Versus Schematic) | Kiểm tra đối chiếu tương đương giữa netlist trích xuất từ layout GDSII và netlist gốc. |
| ML (Maximum Likelihood) | Tiêu chí giải mã hợp lý cực đại; trên kênh BSC có xác suất đảo bit p < 0,5, tiêu chí này tương đương chọn đường đi có tổng khoảng cách Hamming nhỏ nhất. |
| II (Initiation Interval) | Khoảng cách tối thiểu (tính bằng chu kỳ `clk`) giữa hai lần bắt đầu giải mã hai khung liên tiếp. |
| Processing Latency / Frame Latency | Từ lúc nhận yêu cầu đến khi `output_done` có hiệu lực (9 chu kỳ) hoặc đến cạnh chốt dữ liệu ở phía nhận (10 chu kỳ). |
