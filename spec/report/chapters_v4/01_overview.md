# 1. PROJECT OVERVIEW

## 1.1. Problem Statement & Design Objectives

Khối `viterbi_top` thực hiện bộ giải mã Viterbi `hard-decision` cho mã tích chập có độ dài ràng buộc $K = 3$ và tỷ lệ mã (`code rate`) $R = 1/2$, sử dụng cặp đa thức sinh $G_1(x) = x^2 + x + 1$ và $G_2(x) = x^2 + 1$. Bộ giải mã nhận khung mã hóa 16 bit theo thứ tự cặp 2 bit `MSB-first`, giải mã qua trellis 4 trạng thái dựa trên khoảng cách Hamming và xuất ra bản tin giải mã 8 bit. Báo cáo này trình bày trọn vẹn quá trình thiết kế từ đặc tả kiến trúc, kiểm chứng `RTL` đến hiện thực hóa vật lý ra tệp mặt nạ `GDSII`.

Sơ đồ khối của `viterbi_top` cùng 6 cổng giao diện cố định được trình bày trong Hình 1.1.

![Sơ đồ khối của viterbi_top](../diagrams_v3/fig_1_1_top_black_box.png)

**Hình 1.1.** Sơ đồ khối của viterbi_top

Các yêu cầu chức năng của bộ giải mã được liệt kê trong Bảng 1.1.

**Bảng 1.1.** Yêu cầu chức năng của thiết kế

| Hạng mục | Yêu cầu |
|---|---|
| Chuẩn mã hóa | Mã tích chập $K = 3$, $R = 1/2$, $G_1 = (111)_2$, $G_2 = (101)_2$ |
| Dữ liệu vào / ra | Khung mã hóa 16 bit (`MSB-first`, 8 cặp bit), bản tin giải mã 8 bit |
| Kiểu giải mã | `Hard-decision` (dùng trực tiếp mức logic nhị phân `0`/`1`) |
| Kết quả giải mã | Giải mã mọi khung mã hóa 16 bit, xuất bản tin 8 bit ứng với đường đi có tổng khoảng cách Hamming nhỏ nhất |
| Điều khiển giải mã | Nhận yêu cầu bắt đầu qua `viterbi_enable` và báo hoàn tất bằng xung `output_done` (độ rộng 1 chu kỳ) |

Các yêu cầu phi chức năng về hiệu năng, tài nguyên và tiêu chí kiểm chứng được tổng hợp trong Bảng 1.2.

**Bảng 1.2.** Yêu cầu phi chức năng (PPA) và tiêu chí kiểm chứng

| Hạng mục | Yêu cầu mục tiêu |
|---|---|
| Tần số hoạt động ($F_{\text{clk}}$) | $\ge 200\text{ MHz}$ (chu kỳ $T_{\text{clk}} \le 5{,}0\text{ ns}$) |
| Diện tích chip (Die Area) | $\le 7000\text{ }\mu\text{m}^2$ |
| Công suất tiêu thụ (Power) | $\le 1{,}5\text{ mW}$ |
| Kiểm chứng chức năng (`Directed Test`) | `PASS 100%` với cặp tệp vector chuẩn (`output.txt` / `input.txt`), tập mẫu lỗi 1–2 bit và các ca biên |
| Độ phủ mã nguồn (`Code Coverage`) | Đạt `100%` các tiêu chí trên DUT (`Statement`, `Branch`, `FSM`, `Conditions`, `Expressions`) |


## 1.2. Project Scope

Phạm vi của đồ án tập trung vào thiết kế hoàn chỉnh khối lõi số (`digital core-only IP block`) `viterbi_top` ở mức standard cell trên công nghệ `SkyWater 130nm`. Nhóm thực hiện đầy đủ các công đoạn: đặc tả vi kiến trúc, xây dựng testbench tự kiểm mức đơn vị và mức hệ thống kèm đo độ phủ mã nguồn trên cả 5 tiêu chí, tổng hợp logic, đặt và đi dây (`Place & Route`), kiểm tra `DRC`/`Connectivity` và mô phỏng hậu layout kèm `SDF`. Các thành phần ngoại vi cấp chip như vòng chân đệm giao tiếp (`I/O Pad Ring`) và kiểm tra `LVS` mức transistor độc lập không nằm trong phạm vi thực thi của lõi IP này và được nêu ở phần hướng phát triển.

## 1.3. Task Allocation

Phân công nhiệm vụ giữa các thành viên Nhóm 1 được tổng hợp trong Bảng 1.3.

**Bảng 1.3.** Phân công công việc Nhóm 1

| STT | Thành viên | MSSV | Vai trò và phần việc phụ trách | Mức độ hoàn thành |
|:---:|---|---:|---|:---:|
| 1 | Nguyễn Văn Hội | `20233419` | *(Sinh viên tự bổ sung)* | `100%` |
| 2 | Lương Minh Quân | `20233594` | *(Sinh viên tự bổ sung)* | `100%` |

## 1.4. Report Organization

Nội dung còn lại của báo cáo được tổ chức theo trình tự khép kín của luồng thiết kế ASIC:

* **Chương 2 (`THEORETICAL BACKGROUND & ASIC DESIGN FLOW`):** Trình bày cơ sở toán học mã tích chập ($K = 3, R = 1/2$), thuật toán giải mã Viterbi, quy ước thiết kế và bộ công cụ EDA trên `SkyWater 130nm`.
* **Chương 3 (`RTL ARCHITECTURE & DETAILED DESIGN`):** Đặc tả kiến trúc tổng thể, giao diện cổng, giản đồ thời gian và thiết kế chi tiết 5 khối con của kiến trúc Baseline (`73` bit thanh ghi `RTL`).
* **Chương 4 (`FUNCTIONAL VERIFICATION`):** Trình bày phương pháp kiểm chứng tự kiểm, kết quả kiểm tra tĩnh, kiểm chứng đơn vị, kiểm chứng hệ thống, đối chiếu waveform và độ phủ mã nguồn trên kiến trúc Baseline.
* **Chương 5 (`LOGIC SYNTHESIS & PPA OPTIMIZATION`):** Trình bày ràng buộc `SDC`/`MMMC`, tổng hợp logic Baseline phát hiện nút thắt `PPA`, tối ưu vi kiến trúc xuống `57` Flip-Flop, tái kiểm chứng và tổng hợp bản Tối ưu.
* **Chương 6 (`PHYSICAL DESIGN, SIGN-OFF & PPA EVALUATION`):** Triển khai quy trình đặt và đi dây 5 bước trên `Cadence Innovus`, kiểm tra `DRC`/`Connectivity`, mô phỏng hậu layout kèm `SDF`, đánh giá `PPA` toàn diện, quét tần số và tổng hợp lỗi thiết kế.
* **Chương 7 (`CONCLUSION & FUTURE WORK`):** Tổng kết mức độ hoàn thành các chỉ tiêu thiết kế, nêu hạn chế hiện tại và định hướng phát triển.
