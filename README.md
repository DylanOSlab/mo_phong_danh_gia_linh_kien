# V6 CAD STEP + Gmsh 3D (GitHub Actions miễn phí)

## Mục tiêu và phạm vi thực tế

V6 bổ sung **workflow CAD và chia lưới 3D độc lập** bên cạnh workflow FEM 2D V5. Trên runner Ubuntu, Gmsh OpenCASCADE tạo chi tiết mẫu 80 × 40 × 8 mm có lỗ xuyên đường kính 12 mm, xuất `bracket_demo.step`, nhập STEP lại và tạo `mesh3d.msh`. Script kiểm tra khối 3D, thể tích CAD, số nút, số phần tử tứ diện và các kiểm tra hình học cơ bản. Gmsh hỗ trợ nhập STEP qua OpenCASCADE; **FreeCAD chưa được thực thi**.

## Cập nhật repository

Giải nén ZIP và đưa đúng đường dẫn vào thư mục gốc repository `DylanOSlab/mo_phong_danh_gia_linh_kien`:

- `index.html` (thay bản V5)
- `cad/run_cad_mesh.py` (mới)
- `.github/workflows/cad-mesh-v6.yml` (mới)
- `.github/workflows/demo-simulation.yml` (giữ bản sửa lỗi APT V5.1)
- `demo/run_demo.py`, `integration/*`, `server.py` (giữ nền V5)
- `README.md`

## RUN V6

1. GitHub → **Actions → V6 CAD STEP va Gmsh 3D → Run workflow**.
2. Nhập `mesh_mm` từ 1 đến 20 (mặc định 5), chạy trên `main`.
3. Chờ job thành công. Tải artifact `v6-cad-mesh` để lấy STEP, MSH và JSON.
4. Workflow cũng công bố `cad_results/latest/summary.json`, `mesh3d.msh`, `bracket_demo.step` vào repository công khai.
5. Mở website GitHub Pages, đến mục **V6 · CAD STEP & Gmsh 3D** và nhấn **Đọc kết quả CAD**.

Nếu lỗi publish, vào Settings → Actions → General → Workflow permissions → Read and write permissions, nếu chính sách tổ chức cho phép.

## Giới hạn quan trọng

- Workflow V6 mặc định chỉ sử dụng **CAD mẫu công khai**, không tự tải tệp STEP từ trình duyệt lên GitHub Actions. Tham số `--step /path/to/model.step` có trong script cho runner riêng nhưng workflow công khai chưa nhận file người dùng.
- Không chạy FreeCAD, OpenFOAM, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView. Không tính ứng suất của mô hình 3D mới; mô phỏng FEM 2D V5 vẫn là workflow khác.
- Dữ liệu CAD được giả định có đơn vị **mm**; với STEP nhập ngoài cần kiểm tra đơn vị và hệ tọa độ.
- Kiểm tra tỉ lệ cạnh và thể tích chưa đủ để chứng nhận chất lượng lưới; cần kiểm tra Jacobian, phần tử suy biến, hội tụ lưới và điều kiện biên trước khi chạy bộ giải.
- Không tải CAD hoặc dữ liệu công ty lên repository công khai; không đưa NVIDIA_API_KEY hoặc GitHub token vào HTML.
