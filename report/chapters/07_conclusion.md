# 7. CONCLUSION AND FUTURE WORK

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
| Setup / Hold | Slack ≥ 0 ns | +0,148 ns (SS) / +0,176 ns (FF) |
| Max Transition | Tối đa 0,500 ns | 0,505 ns tại SS, vượt 5 ps |
| Diện tích die | Tối đa 7000 µm² | 6983,44 µm² |
| Power SS / TT | VCD có SDF, ≤ 1,5 mW | 1,18533 / 1,49755 mW |
| Power FF | Cùng VCD, ≤ 1,5 mW | 1,79531 mW, vượt 19,69% |
| DRC và kết nối | Kiểm tra trên Innovus | 0 vi phạm hình học, 0 lỗi kết nối |
| Process Antenna | Kiểm tra tại met4 | 2 vi phạm |
| Region/Fence | Kiểm tra vùng đặt cell | 9 vi phạm |
| GLS với SDF | MAXIMUM, mục 6.4.3 | 35075/35075 PASS với các trễ đã nạp |
| Độ trễ | Báo xong / chốt dữ liệu | 9 / 10 chu kỳ (45 / 50 ns) |
| Khoảng cách khung | 11 chu kỳ | 55 ns, tương ứng 145,5 Mbps |

Khi cùng giữ phân cấp năm khối, số FF sau tổng hợp giảm từ 67 xuống 57. Diện tích cell giảm 20,79%, công suất SS vectorless giảm 24,51% và Setup Slack tăng 379,6 ps, từ 8,0 lên 387,6 ps.

Giảm độ rộng PM từ 5 xuống 3 bit mang lại mức giảm diện tích và công suất SS lớn nhất vì cả thanh ghi, bộ cộng và bộ so sánh đều dùng ít bit hơn. Với `smu_re`, bỏ tám bit ở RTL chỉ giảm thêm hai FF do Genus đã rút gọn sáu bit khi tổng hợp. Vì vậy, số bit khai báo ở RTL chỉ cho biết một phần mức tiết kiệm phần cứng.

So sánh song song giúp đường từ thanh ghi PM đến đầu ra dư thêm 1437 ps khi cùng bật Output Gating. Ngược lại, thay thanh ghi dịch đầu vào bằng thanh ghi cố định và MUX làm Setup Slack toàn mạch giảm còn 2,9 ps. Output Gating giảm 61,37% số lần đổi bit ở đầu ra nhưng công suất TT trước layout gần như giữ nguyên. Nhóm chọn kiến trúc dựa trên cả đường chậm nhất và công suất toàn mạch.

Register Exchange cho phép đọc bản tin sau bước thứ tám. Với khung `0xEF52` trong mô phỏng SDF ở mục 6.4.3 (Hình 6.16), tính từ đầu C11, `output_done` lên 1 sau 0,923 ns và `output_data` ổn định sau 2,931 ns.

Ở 200 MHz, layout 5 macro đạt yêu cầu diện tích die, setup và hold. Trong cùng 256 khung không lỗi, công suất TT tăng từ 1,29077 lên 1,49755 mW khi mô phỏng có SDF. Mức dư chỉ còn khoảng 2,45 µW. Ở FF, công suất vượt giới hạn 19,69%. Kết quả ở TT vì thế chưa đủ để kết luận thiết kế đạt mục tiêu công suất ở cả ba góc.

## 7.2. Limitations and Future Work

Nhóm ưu tiên khảo sát chuyển mạch trong các bộ cộng và so sánh của `acsu`, khối tiêu thụ nhiều công suất nhất ở TT và FF khi có SDF. Chèn BUFX2 đã khắc phục vi phạm Max Transition 5 ps nhưng làm công suất TT tăng lên 1,50312 mW. Trước khi thay layout, nhóm cần xử lý các vi phạm antenna và Region/Fence, kiểm tra lại slew, setup, hold và đo công suất với nhiều tập dữ liệu hơn.

Do khung không có tail-bit, lỗi ở cặp bit cuối có thể khiến hai đường cùng đạt PM nhỏ nhất. Trong 4096 mẫu lỗi 1 bit, DUT cho kết quả trùng với mô hình tham chiếu ở cả 4096 mẫu. Trong đó, 3840 mẫu khôi phục đúng bản tin gốc, tương ứng 93,75%.

Nhóm đã kiểm tra PM 3 bit với `INIT = 4` cho toàn bộ 65.536 khung nhận 16 bit, tương ứng với độ dài bản tin 8 bit. Khi tăng độ dài khung, cần xác định lại cận của PM và tổng ứng viên trước khi chọn độ rộng bộ cộng.

Output Gating chỉ khóa đường dữ liệu. Clock Gating có thể giảm chuyển mạch khi một nhóm FF cùng ngừng cập nhật đủ lâu. Cần kiểm tra điều kiện enable, cell Clock Gating mà thư viện hỗ trợ và chi phí điều khiển trước khi áp dụng. Với kênh nhiễu Gaussian, giải mã soft-decision với đầu vào lượng tử hóa 3–4 bit có thể tăng độ lợi mã hóa [3], [11]. Để tích hợp vào SoC, nhóm có thể bổ sung giao tiếp APB [7] hoặc AXI4-Stream.

Thiết kế hiện chỉ gồm lõi số ở mức standard cell. Trước khi tape-out, nhóm cần tích hợp I/O Pad Ring, kiểm tra LVS độc lập ở mức transistor bằng Netgen hoặc Calibre và phân tích IR-Drop tĩnh và động.
