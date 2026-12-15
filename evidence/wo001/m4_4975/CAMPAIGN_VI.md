# Chiến dịch IVES — nghiên cứu kỹ thuật có kiểm soát

Mã nguồn đã chạy: commit sạch `4975b80b776a005311cf1a85eb200df42f84fe70`. Các mẫu và số đo là dữ liệu tổng hợp. Môi trường Python 3.12 được tạo mới, cài các gói chính theo `requirements.txt`; danh sách đầy đủ nằm trong `pip-freeze.txt`. Không có xác nhận vật lý hoặc phê duyệt sản xuất.

## Hồ sơ linh kiện và kết quả

[Đọc báo cáo linh kiện](REPORT_VI.md). CAD của dầm mẫu có kích thước bao 100 × 4 × 20 mm, một khối, sáu mặt, thể tích 8000 mm³ và diện tích bề mặt 4960 mm². Với E=2000 MPa và lực 10 N theo −Z, FEM 3D cho chuyển vị cực đại 0,580832 mm và ứng suất von Mises 3,24965 MPa. Mô hình dầm 2D cho 0,615156 mm và 3,58126 MPa; đây là các mô hình gần đúng khác nhau, không chứng minh lẫn nhau. So sánh chuyển vị với ngưỡng minh họa 0,25 mm vẫn **KHÔNG XÁC ĐỊNH** vì chưa chứng minh hội tụ theo trường hợp.

Ba số đo trục x/y/z lần lượt cho kết quả so sánh khoảng bất định: trong dung sai / không xác định / ngoài dung sai. Thiết bị và nguồn đo mẫu chưa có chứng nhận hiệu chuẩn. Quy tắc kích thước nhỏ nhất 3 mm được thỏa bởi kích thước bao nhỏ nhất 4 mm nhưng chỉ là sàng lọc hình học tổng hợp, không phải mô phỏng hoặc phê duyệt quy trình sản xuất.

## Nghiên cứu lưới

Protocol đặt trước ba cỡ lưới mục tiêu 5 / 3 / 2 mm và ngưỡng thay đổi tương đối 5%. Chuyển vị bracket lần lượt là 0,181118 / 0,350589 / 0,449852 mm; thay đổi tương đối so với lưới mịn hơn là 48,34% và 22,07%. Kết quả là **UNSTABLE**, không xác lập kiểm chứng số. Số nút đặt tải 28 / 75 / 130; tổng lực xấp xỉ −10 N; mô men quanh gốc xấp xỉ [−200, 800, 0], [−200, 800, 0], [−199,43, 800, 0] N·mm. Tải chia đều theo nút, nên phân bố thực tế có thể thay đổi theo lưới; chưa tách được ảnh hưởng này khỏi sai số phần tử và tập trung ứng suất. Không nâng ngưỡng sau khi xem kết quả.

## Thí nghiệm 2×2

| Lực N | E MPa | Chuyển vị 3D mm |
|---:|---:|---:|
| 5 | 2000 | 0,290416 |
| 5 | 4000 | 0,145208 |
| 10 | 2000 | 0,580832 |
| 10 | 4000 | 0,290416 |

Đây là đáp ứng của mô hình đàn hồi tuyến tính với điều kiện mẫu; không chứng minh tối ưu, an toàn hay khả năng sản xuất. Một bracket không phù hợp mô hình dầm vẫn hoàn thành nhánh 3D, còn nhánh dầm được đánh dấu BLOCKED. Hai hình học bổ sung và báo cáo tương ứng nằm trong gói chiến dịch.

## Bằng chứng và giới hạn

VTK chứa trường chuyển vị nút (mm) và ứng suất von Mises phần tử (MPa). Bộ đọc VTK độc lập trên môi trường hệ thống đã đọc 307 nút, 781 phần tử và ứng suất cực đại 3,249651 MPa, khớp kết quả solver. Chạy regression V7 riêng cho 3D và 2D/Monte Carlo thành công. Môi trường cô lập chạy 16 kiểm thử, 15 đạt và một kiểm thử dùng VTK bị bỏ qua do VTK không cài trong môi trường đó; kiểm thử VTK đã đạt trên môi trường hệ thống.

Chưa có benchmark 3D độc lập, cổng quyết định tích cực dựa trên bằng chứng hội tụ, kiểm chứng đầy đủ liên kết ngữ nghĩa mọi artifact, cơ chế khôi phục khi ngắt, hay xác nhận bằng thí nghiệm vật lý. Gói manifest không được ký: hash phát hiện thay đổi so với manifest đã giữ, không chứng thực tác giả. Tiếp tục nghiên cứu hội tụ và phân bố tải, benchmark độc lập, kiểm tra đo lường/hiệu chuẩn và thử nghiệm trước mọi quyết định kỹ thuật.
