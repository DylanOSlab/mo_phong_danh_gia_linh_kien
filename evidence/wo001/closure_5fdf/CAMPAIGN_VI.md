# IVES — Chiến dịch đối chiếu kết cấu độc lập

Nguồn thực thi sạch: `5fdf866c3bc4d2f523e7c2c86b721560f8d57d36`. Các mô hình và yêu cầu đều là dữ liệu tổng hợp. Chiến dịch dùng thêm scikit-fem 12.0.2 để lắp ráp một mô hình phần tử hữu hạn độc lập với mã IVES, nhưng vẫn dùng cùng hình học Gmsh, SciPy, vật liệu, tải và giả thiết vật lý. Không có phép thử vật lý.

## Bracket: đối chiếu cùng đại lượng

Bảng dùng **chuyển vị z trung bình theo diện tích trên mặt đặt tải**, không phải chuyển vị cực đại:

| Cỡ lưới mục tiêu | IVES P1, mm | scikit-fem P1, mm | scikit-fem P2, mm |
|---:|---:|---:|---:|
| 5 mm | −0,179781 | −0,179781 | −0,540256 |
| 3 mm | −0,349247 | −0,349247 | −0,547608 |

Hai triển khai P1 khớp trong khoảng 4,24×10⁻¹³ mm. P2 thay đổi khoảng 1,34% giữa hai lưới; tuy nhiên P1 và P2 tại lưới 3 mm chênh **36,22%** so với P2, vượt tiêu chí 5% của protocol. Kết quả kiểm chứng cho đại lượng này là **INDETERMINATE**. Hai lưới P2 không chứng minh hội tụ tổng quát. Khác biệt cho thấy cần nghiên cứu sai số rời rạc và phần tử bậc một trong bài toán uốn; chưa đủ cơ sở khẳng định nguyên nhân duy nhất. [Báo cáo và đồ thị](BRACKET_VI.md) trình bày cùng dữ liệu.

## Thanh kéo tham chiếu có nghiệm giải tích

Thanh 100 × 10 × 10 mm, E=2000 MPa, Poisson=0,3, lực kéo mặt 10 N; mặt x_min khống chế chuyển vị x, các chốt y/z chỉ loại chuyển động cứng. Với điều kiện này nghiệm giải tích cho chuyển vị x trung bình mặt tải FL/(EA) = **0,005 mm**. scikit-fem P1 và P2 tại lưới 8 và 5 mm cho sai số lớn nhất so với nghiệm giải tích khoảng **1,34×10⁻¹⁶ mm**. Kết quả là `VERIFIED_AXIAL_REFERENCE_ONLY`: chỉ áp dụng cho thanh và điều kiện này, không xác minh bracket hoặc vật liệu thực. Protocol được ghi sau khi đã có lần thử nghiệm thăm dò nên đây không phải nghiên cứu mù.

Với cùng ca, cùng bằng chứng, giới hạn minh họa 0,006 mm cho `MET_WITHIN_NUMERICAL_MODEL`; 0,004 mm cho `NOT_MET_WITHIN_NUMERICAL_MODEL`; 0,005 mm nằm trong biên sai số số học bảo thủ nên `INDETERMINATE`. Mã ca không khớp bị từ chối. Các kết quả chỉ là so sánh số cho mô hình tham chiếu, **không phải phê duyệt an toàn hoặc sản xuất**. Kết quả cổng bracket vẫn `INDETERMINATE`.

## Hồ sơ tổng hợp và kiểm tra

[Hồ sơ kết cấu–nhiệt](COMPONENT_VI.md) vẫn chạy STEP/PDF, dữ liệu cấu trúc và số đo tổng hợp; kết cấu, dầm 2D, Monte Carlo giải tích và dẫn nhiệt 1D được ghi riêng. Nhiệt và cơ chưa được ghép vật lý. Nghiên cứu ba hình học, DOE, và một bracket không phù hợp dầm cũng được chạy; nhánh 3D của bracket được giữ khi nhánh dầm bị chặn.

Môi trường Python riêng cài các phụ thuộc chính và scikit-fem được ghim. Bộ kiểm thử chạy **28**, trong đó 27 đạt và một kiểm thử dùng bộ đọc VTK bị bỏ qua do VTK chưa cài trong môi trường riêng. Kiểm thử gồm bằng chứng sai mã, sát ngưỡng, protocol bị sửa và giá trị bị sửa rồi tính lại hash. V7 3D cùng dầm 2D/Monte Carlo chạy hồi quy trong bản sao baseline tách biệt.

## Giới hạn và bước tiếp theo

M4 chưa đủ điều kiện nghiệm thu. Cần thêm mức lưới bậc hai và nghiên cứu chất lượng/độ nhạy tải cho bracket, benchmark độc lập phù hợp với phạm vi linh kiện, liên kết ngữ nghĩa đầy đủ giữa báo cáo và mọi artifact, khôi phục khi ngắt, kiểm chứng môi trường độc lập và thử nghiệm vật lý. Manifest không ký; hash từ nguồn tin cậy bên ngoài giúp đối chiếu nhưng không tự chứng thực tác giả. PR còn chứa thay đổi `index.html` từ đợt trước; cần một phạm vi docs/backend riêng đã kiểm tra trước khi xem xét merge. Website vẫn đóng băng.
