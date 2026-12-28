# 7. CONCLUSION AND FUTURE WORK

## 7.1. Conclusion

Nhóm triển khai bộ giải mã Viterbi hard-decision (K = 3, R = 1/2) trên thư viện SkyWater 130 nm 9T với sáu cổng cố định của `viterbi_top` theo luồng tối ưu tuần tự từ V1 (Baseline) đến V5 (Output Gating) và bố trí phân cấp năm khối macro. Bảng 7.1 đối chiếu kết quả cuối cùng của V5 sau bước ECO `OAI21X1 -> OAI21X2` với các yêu cầu đề bài và tiêu chí kiểm chứng.

**Bảng 7.1.** Kết quả thiết kế V5 năm macro tại 200 MHz và phạm vi kiểm chứng

| Hạng mục | Yêu cầu hoặc phạm vi | Kết quả |
|---|---|---|
| Kiểm thử RTL | Unit và hệ thống (5 nhóm) | 371/371 và 36116/36116 PASS |
| Vét cạn RTL | Mọi đầu vào 16 bit | 65536/65536 PASS (0 tràn) |
| Code Coverage | QuestaSim `bcesf` (`+acc`) | V1: 163/163 (100,00%); V5: 169/172 (98,26% số bin, xem Bảng 5.9) |
| Layout | Ít nhất 5 khối | 5 macro (có đủ LEF và GDS riêng) |
| Tần số | Tối thiểu 200 MHz | Đạt setup và hold ở 200 MHz (0 vi phạm) |
| Setup / Hold | Slack ≥ 0 ns | Setup SS +0,118 ns; Setup TT +2,048 ns; Hold FF +0,177 ns |
| Max Transition | Tối đa 0,500 ns | Đạt ở cả SS, TT và FF (0 vi phạm sau ECO) |
| Clock Max Slew | Tối đa 0,150 ns | 0,138 ns (SS) / 0,093 ns (TT) / 0,068 ns (FF) |
| Clock Skew (SS) | Giữa các FF giao tiếp | 0,008 ns (8 ps) |
| Diện tích die | Tối đa 7000 µm² | 6978,57 µm² (89,24 × 78,20 µm) |
| Cell / Die | Thông số tham khảo | 82,47% (5755,10 µm² diện tích cell active) |
| Power SS | VCD có SDF góc SS, ≤ 1,50 mW | 1,23870 mW (đạt) |
| Power TT | VCD có SDF góc TT, ≤ 1,50 mW | 1,57811 mW (vượt 5,21%, chưa đạt) |
| Power FF | VCD có SDF góc FF, ≤ 1,50 mW | 1,94367 mW (vượt 29,58%, chưa đạt) |
| Place / DRC / Antenna | Kiểm tra trên Innovus | 0 lỗi đặt cell, 0 DRC, 0 antenna |
| Connectivity | Kiểm tra thường và nghiêm ngặt | 0 lỗi, 0 cảnh báo |
| GLS với SDF | 3 góc SS, TT, FF ở 200 MHz | 3/3 đạt 36100/36100 PASS (100,00% annotation) |
| Độ trễ | Báo xong / chốt dữ liệu | 9 / 10 chu kỳ (45 / 50 ns) |
| Khoảng cách khung | 11 chu kỳ | 55 ns, tương ứng 145,5 Mbps |

Khi cùng tổng hợp giữ phân cấp năm khối trên thư viện 9T, số FF giảm từ 67 (V1) xuống 57 (V5). Diện tích cell giảm 21,34% (từ 6711,11 xuống 5279,00 µm²), công suất SS vectorless giảm 26,30% (từ 1,64703 xuống 1,21392 mW), công suất TT trước placement theo VCD giảm 11,68% (từ 1,07366 xuống 0,94830 mW) và Setup Slack tăng 503,3 ps (từ +9,7 lên +513,0 ps).

Trong bốn phương pháp tối ưu, giảm độ rộng PM từ 5 xuống 3 bit (V1 sang V2) đem lại mức tiết kiệm diện tích và công suất lớn nhất vì đồng thời thu gọn thanh ghi, bộ cộng và bộ so sánh. Tối ưu `smu_re` (V2 sang V3) bỏ 8 bit khai báo RTL nhưng chỉ giảm thêm 2 FF do Genus đã tự rút gọn 6 bit ở V2. So sánh song song (V3 sang V4) tăng mạnh slack đường `reg-to-output` từ +6 lên +1472 ps và nâng Setup Slack toàn mạch lên +513,8 ps. Output Gating (V4 sang V5) khóa đầu ra về `8'h00` trong tám chu kỳ giải mã với đánh đổi diện tích và công suất nhỏ như đã phân tích ở mục 5.3.4.

V5 sử dụng các standard cell của thư viện 9T. Cả 57 FF đều là DFFRX1, dùng chung một miền clock và không sử dụng ICG. Sau khi tích hợp năm khối và thực hiện ECO, thiết kế đạt các kiểm tra vật lý, DRV, STA và GLS có SDF. Ở cả ba góc PVT, Xcelium nạp đủ 100% path delay và timing check từ SDF.

Tại 200 MHz, V5 đáp ứng yêu cầu về timing (`+0,118 ns` setup tại SS, `+0,177 ns` hold tại FF) và diện tích die (`6978,57 ≤ 7000 µm²`). Tại SS, công suất sau layout là `1,23870 mW`, thấp hơn giới hạn `1,50 mW`. Công suất vượt ngưỡng lần lượt `5,21%` và `29,58%` tại TT và FF. Để đạt chỉ tiêu công suất ở cả ba góc PVT, thiết kế cần giảm tối thiểu `78,11 µW` tại TT và `443,67 µW` tại FF, tương ứng `4,95%` và `22,83%` so với công suất hiện tại.

## 7.2. Limitations and Future Work

Hạn chế chính của V5 là công suất sau layout vượt giới hạn 1,50 mW ở TT và FF. Theo phân tích ở mục 6.5.1 tại góc FF, khi phân loại theo nhóm cell thì `Sequential` và `Clock` chiếm `59,18%` tổng công suất (do không dùng Clock Gating); còn khi phân loại theo khối chức năng thì `u_acsu` và `u_smu` chiếm `62,16%`. Hai tỷ lệ này cùng tính trên tổng công suất của chip nên không thể cộng lại. Kết quả cho thấy các tinh chỉnh cục bộ trên đường dữ liệu khó bù đắp được mức vượt ở góc FF `1,98 V`. Các hướng tối ưu trực tiếp cho hạn chế này gồm: áp dụng Clock Gating cho các nhóm thanh ghi có cùng điều kiện cập nhật nếu thư viện hỗ trợ cell ICG hợp lệ, giảm tải chuyển mạch ở Clock Tree và độ sâu logic tổ hợp trong `acsu`, sau đó đánh giá lại cả ba góc PVT có SDF trong cùng điều kiện kiểm thử.

Do khung 16 bit không có tail-bit, lỗi ở cặp bit cuối vẫn có thể tạo trường hợp hòa điểm khiến luật phá hòa chọn bản tin khác. Trong 4096 mẫu lỗi 1 bit, DUT khớp mô hình tham chiếu 100% và khôi phục đúng 3840 bản tin (93,75%); khi mở rộng độ dài khung, cần xác định lại cận trên của PM trước khi chọn độ rộng bộ cộng. Để chuẩn bị cho tape-out, cần bổ sung I/O Pad Ring, kiểm tra LVS mức transistor độc lập và phân tích sụt áp IR-Drop.
