# Bản nâng cấp V4: RUN theo thông số + lịch sử kết quả

## Thay file tại thư mục gốc GitHub

- `index.html`
- `demo/run_demo.py`
- `.github/workflows/demo-simulation.yml`
- `README.md`

Không đặt ZIP hoặc các file này trong thư mục con tên "Tải ...". `server.py` đi kèm để giữ chức năng backend cũ, nhưng GitHub Pages **không chạy Python backend**.

## RUN thông số mới

1. GitHub → **Actions → Demo mo phong mien phi → Run workflow**.
2. Nhập **7 tham số**: `length_mm` (20–300), `height_mm` (5–80), `thickness_mm` (1–30), `young_mpa` (100–200000), `poisson` (0–<0.49), `force_n` (0.1–1000), `limit_mpa` (0.1–1000).
3. Chọn **Run workflow**. Bài toán dầm công-xôn mẫu sẽ được tạo lưới lại, giải FEM, lấy mẫu Monte Carlo và xuất biểu đồ.
4. Workflow commit kết quả mới nhất vào `demo_results/latest/`, thêm một mục vào `demo_results/history/index.json` và lưu ảnh/JSON cho từng run trong `demo_results/history/<run_id>/`.
5. Mở website GitHub Pages, bấm **Cập nhật kết quả**. Dashboard hiển thị kết quả mới nhất và lịch sử để xem biểu đồ từng lần chạy.

## Nếu lỗi publish

Vào **Settings → Actions → General → Workflow permissions**, chọn **Read and write permissions** nếu tổ chức cho phép. Workflow dùng `contents: write` để commit kết quả công khai vào `main`.

## Phạm vi

- Đây là FEM 2D tuyến tính của dầm công-xôn bằng SciPy và lưới Gmsh, không phải FEM Code_Aster.
- Monte Carlo dùng công thức uốn giải tích, không chạy FEM 10.000 lần. Xác suất vượt ngưỡng chỉ mang tính minh họa.
- OpenFOAM, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView và NVIDIA NIM chưa được kết nối vào workflow mô phỏng.
- **Không tải dữ liệu CAD hoặc thông số nội bộ lên repository công khai.** Không đưa token GitHub hoặc NVIDIA API key vào HTML.
