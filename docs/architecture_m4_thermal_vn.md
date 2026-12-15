# IVES — Kiến trúc và trạng thái hiện tại

**Mô phỏng & Đánh giá linh kiện** · Intelligent Virtual Engineering System  
**Trạng thái:** nguyên mẫu nghiên cứu M3 mở rộng; M4 Operational MVP chưa nghiệm thu.  
**Phạm vi bằng chứng:** mã thực thi sạch `b7711d55`, commit bằng chứng `50024d06`. PR #2 vẫn draft, website đóng băng.

[![Sơ đồ kiến trúc IVES kết cấu và nhiệt](ives-architecture-thermal-50024d06.svg)](ives-architecture-thermal-50024d06.svg)

## IVES là gì?

IVES là hệ thống điều phối đánh giá kỹ thuật có bằng chứng, không phải một bộ giải duy nhất. Một hồ sơ linh kiện chứa STEP, PDF/TXT có văn bản, JSON và CSV số đo được kiểm tra trong phạm vi hỗ trợ; các tuyến tính toán phù hợp được thực thi và tổng hợp vào cùng hồ sơ kết quả.

Ba trụ cột Engineering, Science và Intelligence là cách phân loại chức năng để giải thích hệ thống, chưa phải ba dịch vụ độc lập đã hoàn thiện.

| Khối | Đã triển khai và có bằng chứng | Giới hạn |
| --- | --- | --- |
| Đầu vào | STEP, PDF/TXT, JSON, CSV số đo, kiểm tra tham chiếu vật liệu tổng hợp | Chưa hiểu bản vẽ tổng quát, OCR, GD&T |
| IVES Core | CLI, assessment, các tuyến tính toán và nghiên cứu, trạng thái lần chạy | Schema và registry chưa thống nhất hoàn toàn; không tự lập kế hoạch tổng quát |
| Engineering | CAD/Gmsh, FEM 3D và 2D, dẫn nhiệt 1D ổn định, đo lường, sàng lọc phôi, VTK trường kết quả | Không ghép nhiệt–cơ, không CFD/dynamics, không mô phỏng công nghệ chế tạo tổng quát |
| Science | Affine patch 3D, đối chiếu giải tích nhiệt 1D, nghiên cứu tải và lưới, DOE 2×2, Monte Carlo dầm | Patch không phải solver độc lập; bracket UNSTABLE; quyết định yêu cầu kết cấu INDETERMINATE |
| Intelligence | Trích xuất giới hạn, đối chiếu dữ liệu, catalog tổng hợp, đề xuất theo quy tắc gắn bằng chứng | Chưa kết nối nhà cung cấp AI; không xác nhận vật liệu |
| Bằng chứng & báo cáo | JSON/CSV/VTK, báo cáo tiếng Việt, giao thức, manifest SHA-256, môi trường phụ thuộc chính được ghim | Hash không ký không xác thực nguồn gốc; ngữ nghĩa và phục hồi chưa hoàn chỉnh |

## Luồng chức năng

```mermaid
flowchart TD
    A["STEP · PDF/TXT · JSON · CSV"] --> B["Đối chiếu hồ sơ và catalog tổng hợp"]
    B --> C["IVES Core: ca, phương pháp được yêu cầu, điều phối"]
    C --> D["CAD, FEM 3D / 2D"]
    C --> E["Nhiệt 1D độc lập"]
    C --> F["Đo lường và sàng lọc hình học"]
    C --> G["Benchmark, refinement, DOE, Monte Carlo"]
    D --> H["Đánh giá có giới hạn khoa học"]
    E --> H
    F --> H
    G --> H
    H --> I["Đề xuất theo quy tắc, báo cáo tiếng Việt"]
    I --> J["Kết quả và manifest"]
```

Mô hình nhiệt và kết cấu chia sẻ hồ sơ; không truyền trường nhiệt sang solver cơ học. Benchmark affine là phép thử riêng và không tự động cấp quyết định đạt cho linh kiện. Nghiên cứu và solver chỉ chạy trong phạm vi được yêu cầu và kiểm tra phù hợp; sơ đồ không có nghĩa mọi tuyến chạy cho mọi hồ sơ.

## Kết quả thực tế của chiến dịch

| Phép thử | Kết quả ghi nhận | Diễn giải đúng |
| --- | --- | --- |
| Affine patch 3D | Sai số chuyển vị 1,73×10⁻¹⁸ / 8,67×10⁻¹⁸ mm trên lưới 5/3 mm | VERIFIED_FOR_AFFINE_PATCH_ONLY; cùng bộ lắp ráp phần tử |
| Bracket tải nút | 0,181118 / 0,350589 / 0,449852 mm trên lưới 5/3/2 mm | UNSTABLE |
| Bracket tải mặt | 0,180872 / 0,350756 / 0,449993 mm trên cùng lưới | UNSTABLE; thay đổi biểu diễn tải chưa giải quyết được hội tụ |
| Dầm mẫu kết cấu | FEM 3D 0,580832 mm; FEM 2D 0,615156 mm | Yêu cầu kết cấu INDETERMINATE |
| Dầm mẫu nhiệt | 0,64 W, khớp nghiệm giải tích | Dẫn nhiệt 1D ổn định, k không đổi, mặt bên cách nhiệt; không xác nhận vật lý |
| Kiểm thử | 22 đạt, 1 bỏ qua do thiếu VTK reader trong môi trường riêng | Báo cáo thực thi của G0; chưa phải review độc lập |

Tất cả mẫu và số đo là dữ liệu tổng hợp. Không suy ra xác suất hỏng 3D từ Monte Carlo dầm, không suy ra an toàn, chứng nhận chất lượng hoặc phê duyệt sản xuất từ những kết quả này.

## Điều kiện còn thiếu để xem xét M4 và merge

Cần kiểm chứng 3D bổ sung phù hợp với tải và điều kiện biên của linh kiện, nghiên cứu hội tụ, cổng quyết định gắn đúng ca và bằng chứng, hoàn thiện hợp đồng dữ liệu/registry, provenance, phục hồi khi ngắt và review độc lập. Xác nhận vật lý vẫn chưa thực hiện. Không cần coi mọi bộ giải tùy chọn là điều kiện bắt buộc của MVP phạm vi hẹp. Các thay đổi website từ trước phải được loại khỏi phạm vi merge chưa được duyệt.

## Liên kết

- [Báo cáo chiến dịch](../evidence/wo001/campaign_b771/CAMPAIGN_VI.md)
- [Báo cáo linh kiện kết cấu–nhiệt](../evidence/wo001/campaign_b771/REPORT_VI.md)
- [Gói bằng chứng đầy đủ](../evidence/wo001/campaign_b771/)
- [Danh mục năng lực](capabilities.md) · [Hướng dẫn vận hành](runbook.md) · [Đánh giá trước merge](premerge_readiness.md)
- [Sơ đồ lịch sử M3](ives-architecture-m3-9a26d243.svg)

Đây là ảnh chụp kiến trúc theo mốc bằng chứng đã công bố, không phải xác nhận độc lập mọi phép tính hay phiên bản tương lai.
