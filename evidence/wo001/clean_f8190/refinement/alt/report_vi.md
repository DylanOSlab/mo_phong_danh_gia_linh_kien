# Báo cáo đánh giá kỹ thuật — synthetic-rectangular-plate

Mã trường hợp: 91588e18b92a7429b0a4ebdb95b4d567418c91f75b63da12aa88515f50051321
Mã lần chạy: da7af4bcc7ae4e3fac15dfa7b4d3f95e

Hồ sơ gồm STEP và tài liệu văn bản mẫu. Vật liệu synthetic linear elastic, mô đun 2000 MPa, hệ số Poisson 0.35; lực 10 N theo -Z tại mặt x_max; mặt x_min ngàm. Các thông số là giả thiết được khai báo trong hồ sơ.

Phương pháp: Gmsh/OpenCASCADE nhập STEP và chia lưới; FEM đàn hồi tuyến tính tứ diện bốn nút bằng SciPy. Lưới có 323 nút và 852 phần tử.

Chuyển vị lớn nhất: 0.0669380753 mm; ứng suất von Mises lớn nhất: 0.58115425 MPa. Sai số cân bằng lực: 1.13e-12 N. So với ngưỡng chuyển vị minh họa 0.25 mm: below threshold. Đây là so sánh số trong phạm vi mô hình, không phải chấp nhận thiết kế.

Đã đối chiếu kích thước bao với CAD trong sai số 0,1 mm; lỗ và dung sai hình học chưa được đối chiếu; chưa có kiểm tra hội tụ lưới, benchmark độc lập hay thử nghiệm vật lý. Chưa đánh giá mỏi, tải động, phi tuyến, công nghệ sản xuất hoặc độ bền thực tế. Không đủ bằng chứng kết luận an toàn hay phê duyệt sản xuất. Đề xuất kiểm tra điều kiện biên, tính chất vật liệu, hội tụ lưới và đối chiếu thí nghiệm trước khi sử dụng kết quả.
