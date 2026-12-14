# V5.1 - Sửa lỗi GitHub Actions APT HTTP 403

Lần chạy #5 thất bại tại bước cài đặt: `packages.microsoft.com/ubuntu/24.04/prod noble InRelease` trả về HTTP 403. Đây là nguồn APT bên thứ ba trên máy ảo GitHub, không phải lỗi FEM, Gmsh hay thông số đầu vào.

## Cập nhật nhanh

Chỉ cần thay file `.github/workflows/demo-simulation.yml` trong **thư mục gốc** repository bằng file cùng tên trong ZIP này. Các file V5 khác được giữ nguyên.

1. GitHub → Code → `.github/workflows/demo-simulation.yml` → Edit.
2. Dán nội dung file YAML mới, **Commit changes** lên `main`.
3. Actions → Demo mo phong mien phi → **Run workflow** (tạo lượt chạy mới; không Re-run lượt #5).
4. Kiểm tra bước `Install Gmsh and Python scientific libraries` chuyển sang dấu xanh. Sau đó kiểm tra bước chạy FEM và bước publish.

## Thay đổi kỹ thuật

Trên máy ảo Ubuntu tạm thời của GitHub Actions, workflow sẽ tắt riêng nguồn APT `packages.microsoft.com` nếu có trước khi chạy `apt-get update`. Nguồn Ubuntu chính thức vẫn giữ nguyên để cài Gmsh, NumPy, SciPy và Matplotlib. Không thay đổi máy tính công ty của bạn.

Nếu gặp lỗi khác ở bước tiếp theo, mở log của bước đó; lỗi #5 chưa đi đến chạy FEM nên không thể kết luận các bước sau thành công.
