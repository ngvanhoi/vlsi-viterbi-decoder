# 7. CONCLUSION & FUTURE WORK

## 7.1. Conclusion

Nhóm triển khai bộ giải mã Viterbi hard-decision (K = 3, R = 1/2) trên SkyWater 130 nm với sáu cổng của `viterbi_top`. Bảng 7.1 đối chiếu kết quả của bản Tối ưu với yêu cầu đề bài và các phép kiểm tra bổ sung của nhóm.

**Bảng 7.1.** Kết quả thiết kế 5 macro tại 200 MHz và phạm vi kiểm chứng

| Hạng mục | Yêu cầu hoặc phạm vi | Kết quả |
|---|---|---|
| Kiểm thử RTL | Unit và hệ thống | 371/371 và 35091/35091 PASS |
| Vét cạn RTL | Mọi đầu vào 16 bit | 65536/65536 PASS |
| Code Coverage | Các bin phát sinh | 138/138 bin |
| Layout | Ít nhất 5 khối | 5 macro |
| Tần số | Tối thiểu 200 MHz | Đạt setup và hold ở 200 MHz |
| Setup / Hold | Slack ≥ 0 | +0,148 ns (SS) / +0,176 ns (FF) |
| Max Transition | Tối đa 0,500 ns | 0,505 ns tại SS, vượt 5 ps |
| Diện tích die | Tối đa 7000 µm² | 6983,44 µm² |
| Power TT / SS | VCD, tối đa 1,5 mW | 1,2908 / 1,0132 mW |
| Power FF | Cùng VCD và giới hạn | 1,5587 mW, vượt 3,91% |
| DRC và kết nối | Kiểm tra trên Innovus | 0 vi phạm hình học, 0 lỗi kết nối |
| GLS với SDF | MAXIMUM, mục 6.4.3 | 35075/35075 PASS |
| Độ trễ | Báo xong / chốt dữ liệu | 9 / 10 chu kỳ (45 / 50 ns) |
| Khoảng cách khung | 11 chu kỳ | 55 ns, tương ứng 145,5 Mbps |

Bản Tối ưu dùng PM 3 bit, lưu 24 bit trong `smu_re` và kết hợp so sánh song song với Output Gating. Số FF sau tổng hợp giảm từ 67 xuống 57. Ở góc SS trên Genus, diện tích cell giảm 16,45%, công suất vectorless giảm 21,54% và Setup Slack tăng từ +5,9 lên +387,6 ps.

Register Exchange cập nhật cả bốn survivor history sau mỗi bước. Cách này cần chuyển dữ liệu giữa các thanh ghi nhưng cho phép đọc ngay bản tin sau bước thứ tám. Ở 200 MHz, tính từ cạnh clock nhận yêu cầu, C11 bắt đầu sau 45 ns. Trong C11, `output_done` lên 1 và dữ liệu đầu ra ổn định trước cạnh lấy mẫu ở mốc 50 ns. Mạch nhận khung tiếp theo sớm nhất sau 55 ns. Độ trễ chuyển mức ở Hình 6.16 chỉ áp dụng cho khung `0xEF52` trong điều kiện mô phỏng SDF tại mục 6.4.3. Vì mỗi khung mang 8 bit hữu ích, thông lượng phụ thuộc vào khoảng cách 11 chu kỳ giữa hai lần nhận. Khi tăng tần số, thời gian mỗi chu kỳ giảm nhưng biên setup và công suất cần được đánh giá lại.

Ở 200 MHz, thiết kế đạt các tiêu chí chức năng, diện tích die, Setup/Hold và công suất danh định tại TT. Hai giới hạn còn lại là công suất ở FF cao hơn mục tiêu 3,91% và Max Transition tại SS vượt giới hạn 5 ps.

## 7.2. Limitations & Future Work

Nhóm ưu tiên xử lý net vi phạm Max Transition tại SS và giảm công suất ở FF. Sau mỗi thay đổi, cần kiểm tra lại timing và công suất ở các góc PVT. Trước khi tăng tần số hoạt động, nhóm cần chạy lại GLS và đo công suất với nhiều tập dữ liệu đầu vào.

Thiết kế mới dừng ở mức lõi standard cell, chưa tích hợp I/O Pad Ring và chưa kiểm tra LVS mức transistor độc lập. Do khung không có tail-bit, lỗi ở cặp bit cuối có thể tạo hòa điểm. Tỷ lệ khôi phục bản tin ở mẫu lỗi 1 bit đạt 93,75% dù đầu ra luôn khớp bộ giải mã tham chiếu. Nhóm đã kiểm tra PM 3 bit với `INIT = 4` cho toàn bộ 65.536 khung nhận 16 bit, tương ứng với độ dài bản tin 8 bit. Khi tăng độ dài khung, cần xác định lại cận của PM và tổng ứng viên trước khi chọn độ rộng bộ cộng.

Output Gating ở Chương 5 chỉ khóa đường dữ liệu `output_data`. Khi bộ giải mã ở trạng thái chờ, nhóm có thể dùng Clock Gating để giảm công suất chuyển mạch của các Flip-Flop. Với kênh nhiễu Gaussian, giải mã soft-decision với đầu vào lượng tử hóa 3–4 bit có thể tăng độ lợi mã hóa [3], [11]. Để tích hợp vào SoC, nhóm có thể bổ sung giao tiếp APB [7] hoặc AXI4-Stream.

Trước khi tape-out, thiết kế cần bổ sung I/O Pad Ring, kiểm tra LVS mức transistor bằng Netgen hoặc Calibre và phân tích IR-Drop tĩnh và động.
