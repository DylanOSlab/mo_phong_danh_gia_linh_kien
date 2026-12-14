# Ảnh chụp kiến trúc nghiên cứu IVES — kết cấu và nhiệt 1D

Ảnh chụp này mô tả phần được triển khai trong nhánh thử nghiệm; sơ đồ M3 lịch sử vẫn được giữ riêng. Đây là tài liệu kỹ thuật, không phải giao diện website.

```mermaid
flowchart TD
    A["Hồ sơ linh kiện: STEP, PDF/TXT, JSON, CSV"] --> B["Trích xuất và đối chiếu dữ liệu được hỗ trợ"]
    B --> C["Ca đánh giá và lựa chọn phương pháp"]
    C --> D["Hình học, lưới và kết cấu 3D"]
    C --> E["Dầm 2D và bất định giải tích"]
    C --> F["Dẫn nhiệt 1D ổn định"]
    D --> G["Kiểm tra số và giới hạn khoa học"]
    E --> G
    F --> G
    G --> H["Kết quả, đề xuất và báo cáo tiếng Việt"]
    H --> I["Manifest và bằng chứng có thể kiểm tra"]
```

Mô hình nhiệt là thanh chữ nhật, hệ số dẫn nhiệt không đổi, hai đầu có nhiệt độ khai báo và mặt bên cách nhiệt; nó không mô phỏng nhiệt động lực học hay liên kết nhiệt–cơ. Phép thử biến dạng đều 3D có nghiệm giải tích kiểm tra phạm vi rất hẹp, không xác minh tự động bài toán bracket. Dữ liệu tổng hợp, nghiên cứu hội tụ và đánh giá đo lường không phải phê duyệt sản phẩm. Website và triển khai công khai vẫn đóng băng.
