# Báo cáo chiến dịch đánh giá kỹ thuật mẫu

Bản mã đã chạy: commit sạch `324330b0a1cd3e4ff19bd82f15a21b37c4180a8d`. Toàn bộ mẫu là dữ liệu tổng hợp. Gói `pdf_case` chứa STEP, PDF có thể trích chữ, vật liệu, tải và yêu cầu; hệ thống kiểm tra kích thước bao với CAD và đối chiếu các giá trị được ghi rõ trong tài liệu, rồi thực hiện kết cấu 3D và dầm 2D cùng mô hình Monte Carlo giải tích. Các giả thiết vật liệu và tải chưa được xác minh bằng phép đo.

| Mẫu | Kích thước mm | Tải N | Chuyển vị FEM 3D mm | Chuyển vị FEM 2D mm | Tỷ lệ vượt ngưỡng 5 MPa theo mô hình dầm giải tích |
|---|---|---:|---:|---:|---:|
| A | 100 × 4 × 20 | 10 | 0,5808 | 0,6152 | 0,003 |
| B | 80 × 4 × 20 | 20 | 0,6056 | 0,6441 | 0,942 |
| C | 100 × 4 × 16 | 10 | 1,0805 | 1,1560 | 0,9155 |

Monte Carlo dùng 10.000 mẫu, seed 2027, hệ số biến thiên tải 10% và chiều dày 5%. Các tỷ lệ là kết quả của mô hình dầm giải tích, **không phải xác suất hỏng của mô hình 3D**. A so với B thay đồng thời chiều dài và tải nên không thể quy toàn bộ khác biệt cho một biến; A và C thay chiều cao. Các mô hình 2D và 3D không hoàn toàn tương đương.

Ngưỡng chuyển vị 0,25 mm chỉ là giả thiết minh họa. Cả ba quyết định yêu cầu đều **KHÔNG XÁC ĐỊNH** do chưa chứng minh hội tụ cho từng ca; không coi so sánh một lưới là phê duyệt. Bài toán bracket trước đó cho 0,1811 / 0,3506 / 0,4499 mm ở lưới mục tiêu 5 / 3 / 2 mm, minh họa vì sao cổng này cần thiết.

Phép so sánh dầm 2D với công thức Euler–Bernoulli cho 0,615156 mm so với 0,625 mm, chênh 1,575%. Đây là phép so sánh đã quan sát trước khi lập lại protocol, dùng các đại lượng gần nhau và không chứng minh tính đúng của bracket 3D. Không có xác nhận vật lý, không đánh giá mỏi, động lực, công nghệ chế tạo hay an toàn sản xuất. Tiếp theo cần nghiên cứu hội tụ theo từng ca, xác minh phân bố tải, so sánh phương pháp độc lập và thử nghiệm thực tế.

Các gói `pdf_case`, `study`, `benchmark` chứa báo cáo, kết quả và manifest đầy đủ để kiểm tra lại. Manifest không ký, chỉ phát hiện thay đổi so với manifest, không chứng thực nguồn gốc. PDF hỗ trợ lớp chữ và một số trường có mẫu rõ ràng; hệ thống không hiểu tổng quát bản vẽ, GD&T, lỗ hoặc tính chất vật liệu không khai báo.
