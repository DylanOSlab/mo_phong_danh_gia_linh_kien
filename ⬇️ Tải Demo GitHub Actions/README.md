# Demo mô phỏng linh kiện miễn phí bằng GitHub Actions

## Chạy demo ngay, không cần VPS

1. Sao chép toàn bộ file và thư mục của gói ZIP này vào **thư mục gốc** repository `DylanOSlab/mo_phong_danh_gia_linh_kien`, bao gồm thư mục ẩn `.github/workflows/` và `demo/`. Khi upload bằng giao diện GitHub, bảo đảm giữ nguyên đường dẫn `.github/workflows/demo-simulation.yml`.
2. Vào **Actions** → **Demo mo phong mien phi** → **Run workflow** → **Run workflow**.
3. Chờ job `demo` hoàn thành. Trong trang run, tải artifact `demo-results` để xem `report.png`, `results.json`, `cantilever.msh` và `README.txt`.
4. Nút **RUN DEMO MIỄN PHÍ** trên website dẫn đến đúng workflow. Do GitHub Pages không có quyền kích hoạt workflow bằng API an toàn mà không có backend xác thực, bạn cần bấm **Run workflow** trong giao diện GitHub.

## Bản demo thực sự làm gì?

- Gmsh tạo lưới tam giác cho dầm công-xôn 100 × 20 mm, bề dày 4 mm.
- Python + SciPy giải **FEM đàn hồi phẳng 2D** với lực 10 N và mô đun Young 2 GPa, hệ số Poisson 0,35.
- NumPy chạy 10.000 mẫu Monte Carlo trên công thức ứng suất uốn dầm để khảo sát biến thiên tải và bề dày.
- Matplotlib xuất biểu đồ ứng suất FEM và phân phối ứng suất giải tích.

Đây là **tính toán số thật** trên dữ liệu mẫu, nhưng **không phải mô phỏng ép phun hay chuỗi 6 bộ giải đã liên kết**. Chưa chạy FreeCAD, OpenFOAM, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView hoặc NVIDIA NIM trong workflow này. Kết quả không dùng để phê duyệt thiết kế. Để chạy dữ liệu CAD thực của người dùng cần bổ sung luồng tải lên có xác thực, adapter và kiểm tra tương thích.

## Nút RUN TOÀN CHUỖI cũ

Nút này vẫn dành cho backend `server.py` chạy riêng và các adapter do quản trị viên cấu hình. **GitHub Pages không chạy Python server**; trên GitHub Pages nút này không chạy được. Nút demo miễn phí là cách chạy đã triển khai qua GitHub Actions.

## Bảo mật

Repository đang công khai: chỉ dùng dữ liệu mẫu được phép công bố. Không commit CAD nội bộ, API key NVIDIA, tài liệu khách hàng hay dữ liệu công ty. Không đưa token GitHub vào JavaScript phía trình duyệt.

## Chi phí và giới hạn

Workflow sử dụng runner tiêu chuẩn `ubuntu-24.04`. GitHub Actions miễn phí cho runner tiêu chuẩn trong repository công khai theo chính sách GitHub, nhưng dung lượng artifact và giới hạn dịch vụ vẫn áp dụng. Workflow đặt `timeout-minutes: 20`, artifact lưu 7 ngày.
