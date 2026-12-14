# Dashboard kết quả tự động + GitHub Actions

## Cập nhật repository

Giữ nguyên đường dẫn ở **gốc** repository `DylanOSlab/mo_phong_danh_gia_linh_kien`:

- `index.html` (thay file cũ, có dashboard kết quả)
- `.github/workflows/demo-simulation.yml` (thay workflow cũ)
- `demo/run_demo.py` (script mô phỏng đã chạy thành công, giữ nguyên)
- `server.py` (backend NVIDIA NIM / adapter, chưa chạy trên GitHub Pages)
- `README.md`

Đừng tải ZIP nguyên khối vào một thư mục con. Trên GitHub, upload từng file vào đúng đường dẫn. Với `.github/workflows/demo-simulation.yml`, dùng trình sửa file để thay nội dung.

## RUN và xem dashboard

1. Vào **Actions → Demo mo phong mien phi → Run workflow** trên branch `main`.
2. Workflow chạy Gmsh, SciPy FEM, NumPy Monte Carlo và Matplotlib.
3. Sau khi hoàn thành, workflow **commit** `demo_results/latest/results.json`, `report.png`, `metadata.json` vào nhánh `main` bằng `GITHUB_TOKEN` của GitHub Actions.
4. Website GitHub Pages dùng URL raw của nhánh `main` để đọc kết quả, nên không cần đợi Pages build lại sau mỗi lần RUN. Mở website và bấm **Cập nhật kết quả**. Không cần tải artifact ZIP.
5. Có thể bấm **NVIDIA phân tích kết quả** để gửi JSON vào trợ lý, **chỉ hoạt động khi đã triển khai backend `/api/chat` và NVIDIA_API_KEY**. Không đưa key vào JavaScript.

### Nếu workflow lỗi ở bước Publish

Kiểm tra **Settings → Actions → General → Workflow permissions → Read and write permissions**, sau đó chạy workflow mới. Chính sách tổ chức có thể khóa tùy chọn này; nếu bị khóa, phải nhờ quản trị viên hoặc chọn phương án deploy khác. `contents: write` trong YAML là cần thiết nhưng không vượt qua chính sách repository.

### Nếu dashboard báo HTTP 404

- Kiểm tra `demo_results/latest/results.json` tồn tại ở thư mục gốc trên nhánh main.
- Kiểm tra kết quả raw tại `https://raw.githubusercontent.com/DylanOSlab/mo_phong_danh_gia_linh_kien/main/demo_results/latest/results.json` và đảm bảo repository công khai.
- Bấm cập nhật kết quả hoặc tải lại trang sau khi Pages deploy.

## Phạm vi kỹ thuật

Bài toán mẫu công khai: dầm công-xôn 100 × 20 mm, dày 4 mm, tải 10 N, E = 2 GPa. Gmsh tạo lưới; SciPy FEM 2D đàn hồi tuyến tính; NumPy Monte Carlo trên công thức ứng suất uốn giải tích; Matplotlib tạo ảnh. **Chưa tích hợp 6 bộ giải** OpenFOAM/MBDyn/Code_Aster/OpenRadioss/OpenTURNS/ParaView. Không dùng số liệu mẫu để phê duyệt thiết kế.

**Bảo mật:** Workflow commit kết quả vào repository **công khai**. Không dùng CAD nội bộ, dữ liệu công ty hoặc thông tin khách hàng. Việc phân tích NVIDIA qua API cũng phải được phê duyệt trước khi gửi dữ liệu thực.
