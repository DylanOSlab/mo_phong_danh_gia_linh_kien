# V6.1: CAD STEP → Gmsh 3D → FEM 3D → Dashboard

## Bổ sung mới

- Workflow `.github/workflows/structural-v61.yml` chạy liên tiếp `cad/run_cad_mesh.py` rồi `structural/run_fem3d.py` trên cùng một runner Ubuntu GitHub Actions.
- Gmsh xuất `cad_results/mesh3d.msh`; FEM SciPy đọc **chính lưới đó**, xây dựng ma trận độ cứng tứ diện tuyến tính 4 nút và giải chuyển vị.
- Điều kiện biên demo: khóa mặt `x_min`; tổng lực `-Z` trên các nút mặt `x_max`.
- Xuất `structural_results/summary.json`, `displacement.csv`, `stress.csv`, cùng CAD STEP và lưới MSH trong artifact `v61-cad-fem3d`.
- Dashboard có mục V6.1 để xem ứng suất Von Mises, chuyển vị, số phần tử và sai lệch cân bằng lực.

## Cập nhật repository

Đặt các file vào đúng đường dẫn gốc:

- `index.html`
- `structural/run_fem3d.py` **mới**
- `.github/workflows/structural-v61.yml` **mới**
- `cad/run_cad_mesh.py` (giữ V6)
- `README.md`

Các file còn lại trong ZIP giữ nguyên chức năng V5/V6.

## RUN

1. GitHub → Actions → **V6.1 CAD Gmsh FEM 3D** → Run workflow.
2. Dùng mặc định: mesh 5 mm, Young 2000 MPa, Poisson 0.35, lực 10 N.
3. Nếu thành công, workflow tạo artifact và công bố `structural_results/latest/summary.json` vào nhánh main.
4. Mở website, đến mục **V6.1 CAD → Gmsh 3D → FEM 3D** và nhấn **Đọc kết quả FEM 3D**.

## Giới hạn

- Bộ giải hiện là SciPy FEM 3D tuyến tính viết riêng, **không phải Code_Aster/OpenRadioss**. Chưa có mô hình ép phun, MBDyn, OpenTURNS, ParaView hoặc kết nối NVIDIA.
- Điều kiện biên và lực đang được đặt tự động theo mặt x nhỏ nhất/lớn nhất của chi tiết mẫu. Không dùng để đánh giá thiết kế sản phẩm thật.
- Chưa có kiểm tra hội tụ lưới, hiệu chuẩn vật liệu, kiểm chứng thực nghiệm hoặc tiếp xúc phi tuyến.
- Chỉ dùng dữ liệu CAD mẫu công khai, không đưa dữ liệu công ty lên GitHub công khai.

## Trạng thái xác nhận

Đã kiểm tra cú pháp Python, YAML và JavaScript. Chưa chạy solver trên GitHub Actions; cần một lần RUN thực tế để xác nhận thuật toán và các điều kiện biên hoạt động với lưới V6.
