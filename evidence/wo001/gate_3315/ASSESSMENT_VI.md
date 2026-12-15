# Đánh giá mẫu: kết cấu 3D và dầm 2D

## Linh kiện 3D

Hồ sơ mẫu gồm STEP, thông số cấu trúc và ghi chú kích thước. Mô hình dùng vật liệu đàn hồi tuyến tính E = 2000 MPa, Poisson = 0,35; mặt x_min ngàm, lực tổng 10 N theo −Z phân đều cho nút mặt x_max. Với cỡ lưới mục tiêu 5 mm: chuyển vị lớn nhất 0,1811 mm, ứng suất von Mises 1,1860 MPa. Ngưỡng minh họa là 0,25 mm: so sánh số thô nằm dưới ngưỡng, nhưng **quyết định yêu cầu là KHÔNG XÁC ĐỊNH**, do chưa chứng minh hội tụ. Kết quả trước tại 3 mm và 2 mm là 0,3506 và 0,4499 mm, đều vượt ngưỡng; không dùng kết quả 5 mm để phê duyệt.

Lưới 5 mm có 28 nút ngàm và 28 nút chịu lực, tổng lực [0, 0, −10] N, mô men quanh gốc [−200, 800, 0] N·mm. Tải chia đều theo nút; khi lưới thay đổi, cách gần đúng phân bố tải có thể thay đổi. Chưa tách được ảnh hưởng này khỏi sai số rời rạc và các vùng tập trung ứng suất.

## Mô hình dầm 2D độc lập

Dầm hình chữ nhật mẫu 100 × 20 × 4 mm, E = 2000 MPa. Với 10 N, FEM 2D cho chuyển vị 0,6152 mm, ứng suất cực đại 3,5813 MPa. Với 20 N, hai giá trị là 1,2303 mm và 7,1625 MPa. Monte Carlo 10.000 mẫu, seed 2027, hệ số biến thiên tải 10%, chiều dày 5%, cho tỷ lệ ứng suất **dầm giải tích** vượt ngưỡng 5 MPa tương ứng 0,003 và 0,9997. Đây không phải xác suất hỏng của linh kiện 3D; mô hình, hình học và giả thiết khác nhau.

Không có xác nhận vật lý hoặc phê duyệt sản xuất. Cần nghiên cứu hội tụ và phân bố tải, thử vật liệu và so sánh thí nghiệm; không suy ra độ bền mỏi, va chạm hoặc tính sản xuất từ các phép tính này. Các manifest không được ký, nên chỉ kiểm tra tính toàn vẹn tương đối với manifest đang giữ.

Nguồn: `bracket/`, `beam_10/`, `beam_20/`; mã nguồn thực thi ở commit sạch 3315ccd06e5619c8c11309170da0b1d3bb029250. Hai phương pháp là hai ca mẫu riêng, chưa tự động phối hợp trên một hồ sơ linh kiện chung.
