# ONE PACKAGE V7: Tích hợp một nút RUN cho demo kỹ thuật

## Gói tổng hợp

Gói này **giữ nguyên** các workflow, dashboard, mã nguồn và hợp đồng adapter của V5, V6, V6.1, đồng thời thêm:

- `pipeline/run_all.py`: điều phối CAD STEP mẫu → Gmsh 3D → FEM SciPy 3D → kiểm tra chất lượng → JSON tổng hợp.
- `.github/workflows/full-demo.yml`: một workflow GitHub Actions chạy toàn bộ pipeline, lưu artifact và công bố báo cáo.
- `index.html`: khu vực **RUN TÍCH HỢP**, hiển thị ứng suất, chuyển vị, số tứ diện, số cửa kiểm tra đạt và trạng thái từng bước.
- Chế độ `convergence` tùy chọn: chạy thêm các kích thước lưới để xem độ nhạy sơ bộ. Không được coi là chứng nhận hội tụ.

## Cập nhật repository

Giải nén ZIP, chép các file **vào thư mục gốc** repository, giữ nguyên đường dẫn. Đặc biệt:

- `index.html`
- `pipeline/run_all.py`
- `.github/workflows/full-demo.yml`
- `cad/run_cad_mesh.py`
- `structural/run_fem3d.py`

Không upload ZIP vào thư mục con. Không xóa workflow cũ nếu bạn còn cần xem lịch sử.

## RUN

1. GitHub → Actions → **RUN TOAN CHUOI - CAD Gmsh FEM3D** → Run workflow.
2. Giữ thông số mặc định cho lượt đầu tiên (mesh 5 mm, Young 2000 MPa, Poisson 0.35, lực 10 N); để `convergence=false` nhằm chạy nhanh.
3. Khi hoàn tất, tải artifact `full-chain-demo` để lấy STEP, MSH, CSV và JSON.
4. Workflow công bố `pipeline_results/latest/summary.json` vào nhánh main. Mở website → **RUN TÍCH HỢP** → **Cập nhật toàn chuỗi**.
5. Nếu lỗi publish: kiểm tra Settings → Actions → General → Workflow permissions → Read and write permissions.

## Đã chạy thực tế và chưa chạy

**Chuỗi demo có tính toán:** Gmsh OpenCASCADE tạo/nhập STEP mẫu, Gmsh chia lưới tứ diện, SciPy giải FEM đàn hồi tuyến tính, kiểm tra cân bằng phản lực, xuất JSON/CSV. GitHub Actions vẫn cần được chạy để xác nhận bản tích hợp này.

**Chưa tích hợp thực thi:** FreeCAD binary, OpenFOAM ép nhựa, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView và NVIDIA NIM. Những công nghệ này không thể chỉ nối tên phần mềm để tạo mô phỏng vật lý đúng. Cần adapter, mô hình vật liệu, điều kiện biên và kiểm chứng.

## Bảo mật

Repository công khai: chỉ dùng dữ liệu mẫu không nhạy cảm. Không đưa CAD nội bộ, thông số công ty, token GitHub hay NVIDIA_API_KEY vào repo hoặc API công khai.
