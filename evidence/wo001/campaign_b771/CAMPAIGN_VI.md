# Báo cáo chiến dịch IVES — kết cấu và nhiệt

Mã nguồn chạy sạch: `b7711d55a4b55d56a16ab699e9ba95534fd78e77`. Tất cả dữ liệu là mẫu tổng hợp. [Báo cáo linh kiện](REPORT_VI.md) kết hợp STEP, PDF, thông số, số đo, kết cấu 3D, dầm 2D, Monte Carlo giải tích và dẫn nhiệt 1D. Dữ liệu vật liệu từ catalog chỉ là tham chiếu tổng hợp, không phải chứng chỉ vật liệu.

## Phép thử giải tích 3D

Một hộp 20 × 10 × 10 mm được áp chuyển vị biến dạng đều trên mọi mặt ngoài; E = 2000 MPa, Poisson = 0,3 và biến dạng 0,001. Nghiệm giải tích có ứng suất von Mises 2 MPa. Hai lưới mục tiêu 5 và 3 mm cho sai số chuyển vị lớn nhất tương ứng 1,73×10⁻¹⁸ và 8,67×10⁻¹⁸ mm; sai số ứng suất lớn nhất 4,44×10⁻¹⁵ và 7,55×10⁻¹⁵ MPa. Hai sai số nằm trong ngưỡng khai báo trước, do đó trạng thái là `VERIFIED_FOR_AFFINE_PATCH_ONLY`.

Phép thử sử dụng cùng bộ lắp ráp phần tử của solver IVES, không phải so sánh solver độc lập. Nó chỉ kiểm tra bài toán biến dạng đều với điều kiện biên đó; không chứng minh tính đúng của bracket chịu lực, không xác nhận vật lý hay chấp nhận thiết kế.

## So sánh phân bố tải và độ nhạy lưới

| Lưới mục tiêu | Lực chia đều theo nút: chuyển vị mm | Lực phân bố đều theo diện tích: chuyển vị mm |
|---:|---:|---:|
| 5 mm | 0,181118 | 0,180872 |
| 3 mm | 0,350589 | 0,350756 |
| 2 mm | 0,449852 | 0,449993 |

Cả hai nghiên cứu đều `UNSTABLE` theo ngưỡng thay đổi 5% được khai báo trước. Mô men do lực phân bố mặt ổn định gần [−200, 800, 0] N·mm; mô men của cách chia đều theo nút thay đổi nhẹ ở lưới 2 mm. Hai cách cho chuyển vị rất gần nhau trong thí nghiệm này, trong khi thay đổi theo lưới lớn; chỉ riêng cách phân bố lực chưa giải thích toàn bộ hiện tượng. Chưa loại trừ các nguyên nhân khác. Quyết định yêu cầu bracket vẫn **KHÔNG XÁC ĐỊNH**.

## Dẫn nhiệt và đánh giá đa phương pháp

Hồ sơ dầm PDF có CAD 100 × 4 × 20 mm. Với hệ số dẫn nhiệt tổng hợp 10 W/(m·K), nhiệt độ hai đầu 100 và 20 °C, mặt bên cách nhiệt và không sinh nhiệt, mô hình 1D ổn định tính dòng nhiệt **0,64 W**; sai số nhiệt độ lớn nhất so với nghiệm giải tích tuyến tính khoảng 1,42×10⁻¹⁴ °C. Đây là kiểm tra số cho đúng mô hình giả định; chưa kiểm chứng vật lý, tiếp xúc nhiệt hay tải nhiệt thay đổi theo thời gian.

Cùng hồ sơ, FEM 3D cho chuyển vị 0,580832 mm và ứng suất 3,24965 MPa; dầm 2D cho 0,615156 mm và 3,58126 MPa. Monte Carlo của dầm giải tích không phải xác suất hỏng 3D. Ba số đo tổng hợp được so sánh với dung sai và độ bất định nhưng chưa có chứng nhận hiệu chuẩn. Sàng lọc hình học không phải mô phỏng quy trình sản xuất.

## Thử nghiệm và giới hạn

Chiến dịch còn chạy ba biến thể hình học và DOE 2×2 lực/mô đun; kết quả máy đọc nằm trong `study.json` và `doe.json`. Regression đường V7 3D và 2D/Monte Carlo thành công. Môi trường Python riêng chạy 23 kiểm thử: 22 đạt, một kiểm thử cần bộ đọc VTK bị bỏ qua do VTK không cài trong môi trường đó. Đầu ra VTK và chứng cứ đã được bảo toàn trong gói đầy đủ.

Chưa có solver độc lập hoặc thử nghiệm vật lý cho bracket, chưa chứng minh hội tụ của nó, chưa có cổng dương theo bằng chứng cho yêu cầu linh kiện nói chung, chưa hoàn thành lineage ngữ nghĩa và khôi phục khi ngắt, và chưa có CFD/dynamics hoặc phê duyệt sản xuất. M4 chưa đủ điều kiện nghiệm thu. Hash không ký chỉ phát hiện thay đổi so với manifest đã giữ, không chứng thực nguồn gốc.
