# Gói tích hợp lớn V5: Dashboard so sánh + Manifest + Sơ đồ phụ thuộc

## Nâng cấp so với V4

1. **So sánh hai lần RUN**: chọn hai run từ lịch sử, xem chênh lệch ứng suất Von Mises và chuyển vị (giá trị và %).
2. **Trạng thái bộ giải minh bạch**: Dashboard hiển thị bước đã chạy thực tế và bộ giải chưa tích hợp.
3. **Manifest máy đọc được**: mỗi lần RUN xuất `manifest.json`, ghi đơn vị SI, artifact, trạng thái và kiểm tra cơ bản.
4. **Cửa kiểm tra số học**: xác nhận có lưới, giá trị FEM hữu hạn, tỷ lệ chuyển vị/chiều dài, sai lệch cân bằng phản lực. Đây chưa phải chứng nhận mô phỏng đạt chuẩn.
5. **Sơ đồ phụ thuộc**: `integration/chain_plan.json` thể hiện CAD → lưới; OpenFOAM và MBDyn là hai nhánh cung cấp trường nhiệt/áp suất và tải cho kết cấu; kết cấu → OpenTURNS → ParaView.
6. **Hợp đồng adapter**: `integration/adapter_contract.json` xác định định dạng đầu vào/đầu ra để phát triển adapter thực tế.

## Cập nhật GitHub

Thay các file ở đúng đường dẫn gốc repository:

- `index.html`
- `demo/run_demo.py`
- `.github/workflows/demo-simulation.yml`
- `README.md`
- `integration/adapter_contract.json`
- `integration/chain_plan.json`

Không tải ZIP nguyên khối vào thư mục con. Giữ `server.py` nếu bạn đang dùng bản backend riêng; file này cũng có trong ZIP.

## Chạy thử

1. **Actions → Demo mo phong mien phi → Run workflow**.
2. Nhập 7 thông số hoặc dùng mặc định.
3. Khi workflow thành công, mở website và chọn **Cập nhật kết quả**.
4. Sau ít nhất hai lần RUN, chọn **Lần A** và **Lần B** để so sánh.
5. Artifact sẽ chứa `manifest.json` và các kết quả Gmsh/FEM/Monte Carlo. Workflow commit manifest cùng JSON/PNG mới nhất và theo từng run vào repository công khai.

## Trạng thái thực tế

- Đã có: Gmsh 2D, SciPy FEM 2D, NumPy Monte Carlo giải tích, Matplotlib, dashboard, lịch sử, so sánh, manifest.
- **Chưa có**: thực thi FreeCAD, OpenFOAM mô phỏng ép nhựa, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView. File chain_plan là thiết kế kết nối, không phải bộ giải chạy thật.
- NVIDIA NIM vẫn yêu cầu backend `/api/chat` và NVIDIA_API_KEY được cấu hình an toàn. GitHub Pages không chạy Python server.

## An toàn dữ liệu

GitHub Actions đang commit kết quả vào repository **công khai**. Chỉ dùng dữ liệu mẫu không nhạy cảm. Không commit CAD nội bộ, thông số mật, token GitHub hay API key NVIDIA.

## Vấn đề cần biết

Cấu hình GitHub Actions cần quyền ghi nội dung repository (`Settings → Actions → General → Workflow permissions → Read and write permissions`). Bản này chưa được chạy trên repository của bạn; cần RUN mới để kiểm tra.
