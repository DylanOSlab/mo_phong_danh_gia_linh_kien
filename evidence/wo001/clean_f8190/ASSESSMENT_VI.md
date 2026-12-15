# Đánh giá kỹ thuật mẫu — kết quả nghiên cứu

Hồ sơ mô tả một tấm có lỗ, kích thước bao 80 × 40 × 8 mm; STEP được nhập và đối chiếu kích thước bao với tài liệu. Vật liệu đàn hồi tuyến tính có E = 2000 MPa, Poisson = 0,35. Ngàm mặt x nhỏ nhất; đặt tổng lực 10 N theo −Z tại mặt x lớn nhất. Các giá trị này là giả thiết mẫu, không phải chứng chỉ vật liệu hay điều kiện làm việc đã xác nhận. Lỗ chưa được đối chiếu tự động.

| Cỡ lưới mục tiêu (mm) | Nút | Tứ diện | Chuyển vị lớn nhất (mm) | Ứng suất cực đại (MPa) |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 440 | 1169 | 0,1811 | 1,1860 |
| 3 | 1488 | 5082 | 0,3506 | 2,0027 |
| 2 | 3876 | 15397 | 0,4499 | 2,6803 |

Ngưỡng chuyển vị minh họa là 0,25 mm. Kết quả 5 mm nằm dưới ngưỡng, hai lưới mịn hơn nằm trên. **Không thể xác định đáp ứng yêu cầu một cách đáng tin cậy:** các kết quả chưa hội tụ; số đo cực đại còn phụ thuộc cách chia lưới và biểu diễn tải, ngàm. Không kết luận an toàn hoặc phê duyệt sản xuất.

Một tấm chữ nhật khác không lỗ, kích thước 60 × 40 × 8 mm, cho chuyển vị 0,06694 mm và ứng suất 0,58115 MPa ở cỡ lưới mục tiêu 5 mm. Đây là mô hình khác và cũng chưa được kiểm tra hội tụ.

Bước tiếp theo: tiếp tục làm mịn lưới và nghiên cứu ứng suất cục bộ, kiểm tra điều kiện biên/phân bố tải và tính chất vật liệu, sau đó so sánh với thí nghiệm. Chưa đánh giá mỏi, tải động, phi tuyến, công nghệ sản xuất, vật liệu thực hoặc tuổi thọ. Chưa có xác nhận vật lý.

Nguồn: các kết quả trong `bracket_5mm/` và `refinement/`. Chỉ gói `bracket_5mm/` chứa đầy đủ tệp để kiểm tra manifest; các thư mục refinement là bản trích báo cáo và kết quả, không phải gói bằng chứng đầy đủ. Mã nguồn chạy ở commit sạch f8190a474b34b658531cdeeab766113f9f5abe94.
