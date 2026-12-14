# Quy trình 6 công đoạn + NVIDIA NIM, bản RUN toàn chuỗi

## Điểm mới
- Chỉ tải dữ liệu CAD hoặc ZIP **một lần** tại đầu quy trình; có thể thêm một tệp JSON thông số chung.
- Nút **RUN TOÀN CHUỖI** tạo job trên backend, chạy lần lượt sáu adapter và chuyển `output_manifest.json` thành `input_manifest.json` của bước tiếp theo.
- Theo dõi trạng thái từng bước, dừng job tại ranh giới giữa các bước, xuất cấu hình JSON.
- Cấu hình từng bước nằm trong mục nâng cao, không bắt nhập lại các thông tin chung.
- NVIDIA NIM dùng để hỏi đáp/rà soát, **không phải** API chạy FreeCAD/OpenFOAM/MBDyn/Code_Aster/OpenRadioss/OpenTURNS/ParaView.

## Chạy local
Python 3.9+ (khuyến nghị 3.11). `cgi` đã bị loại bỏ từ Python 3.13 nên backend mẫu này dùng Python 3.9-3.12.

```bash
export NVIDIA_API_KEY='YOUR_KEY'
python3 server.py
```

Mở http://127.0.0.1:8000.

## Kết nối adapter bộ giải thực tế
Đặt biến môi trường trên server cho từng adapter:

- `ADAPTER_FREECAD`
- `ADAPTER_OPENFOAM`
- `ADAPTER_MBDYN`
- `ADAPTER_STRUCTURAL`
- `ADAPTER_OPENTURNS`
- `ADAPTER_PARAVIEW`

Giá trị là lệnh executable tin cậy do quản trị viên cài đặt. Backend gọi mỗi adapter với 2 tham số cuối: `input_manifest.json` và `output_manifest.json`.

Adapter phải ghi JSON `{"artifacts": ["/absolute/path/inside/job/output.dat"]}`. File artifact phải tồn tại trong thư mục job. Bước tiếp theo nhận danh sách artifact của bước trước. Các adapter cần tự chuyển đổi đơn vị, mesh, vật liệu, dữ liệu tải, format tương thích và kiểm tra kết quả; chưa có adapter mẫu cho từng phần mềm.

**Không cấu hình adapter:** RUN tạo job, nhận file, sau đó dừng ở CAD với trạng thái `blocked`. Đây là hành vi đúng, không giả lập kết quả.

## Triển khai
GitHub Pages chỉ host HTML, không chạy Python. Để RUN và hỏi NVIDIA hoạt động trên trang GitHub Pages, deploy backend riêng và cấu hình reverse proxy cho `/api/jobs`, `/api/chat`, `/api/status`, hoặc thay URL API frontend sang địa chỉ backend có CORS/auth phù hợp.

Backend hiện là nguyên mẫu phát triển: chưa có xác thực, rate limit, cleanup job, quản lý tiến trình dừng giữa bước, lưu trữ bền vững hay cơ chế sandbox cho bộ giải. **Không công khai trực tiếp ra Internet khi chưa bổ sung các biện pháp này.** Không đưa NVIDIA_API_KEY lên GitHub.
