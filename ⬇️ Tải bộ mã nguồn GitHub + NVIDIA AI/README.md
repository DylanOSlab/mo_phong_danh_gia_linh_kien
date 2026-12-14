# Dashboard phân tích hỗ trợ 2027

Giao diện tiếng Việt dựa trên bố cục mẫu: 9 công nghệ, tìm kiếm, lọc, chi tiết, quy trình và hỏi đáp NVIDIA AI.

## 1. Đưa giao diện lên GitHub Pages

1. Tạo repository GitHub, ví dụ `phan-tich-ho-tro`.
2. Upload **`index.html`** và **`config.js`** vào thư mục gốc của nhánh `main`.
3. Vào **Settings > Pages > Build and deployment**, chọn **Deploy from a branch**, nhánh **main**, thư mục **/(root)**, Save.
4. Mở URL GitHub Pages được GitHub hiển thị. Chức năng xem công nghệ, lọc và tìm kiếm dùng ngay.

## 2. Kết nối NVIDIA API an toàn

GitHub Pages là hosting tĩnh. **Không đặt NVIDIA API key trong JavaScript, HTML hoặc GitHub repository.**

1. Tạo Cloudflare Worker bằng dashboard Cloudflare, dán nội dung `worker.js`.
2. Trong **Worker > Settings > Variables and Secrets**:
   - Secret `NVIDIA_API_KEY`: API key lấy từ https://build.nvidia.com/settings
   - Variable `ALLOWED_ORIGIN`: chính xác origin GitHub Pages, ví dụ `https://username.github.io` (không có dấu `/` cuối).
   - Variable `NVIDIA_MODEL` (tùy chọn): model có quyền truy cập trên NVIDIA Build, ví dụ `meta/llama-3.3-70b-instruct`.
3. Deploy Worker và lấy URL, ví dụ `https://simtech-ai.username.workers.dev`.
4. Sửa `config.js` thành `window.APP_CONFIG = { apiEndpoint: 'https://simtech-ai.username.workers.dev' };`, commit lên GitHub.
5. Mở trang GitHub Pages, nhập câu hỏi và nhấn **Hỏi NVIDIA AI**.

**Lưu ý bảo mật:** Kiểm tra Origin/CORS không phải xác thực người dùng và không ngăn được các lệnh gọi ngoài trình duyệt. Trước khi công khai cho nhiều người dùng, bổ sung xác thực (ví dụ Cloudflare Access), giới hạn tốc độ, quota và theo dõi chi phí. Không gửi tài liệu kỹ thuật mật khi chưa được phép.

## 3. Chỉnh sửa

- Thay tên, màu sắc, mô tả công nghệ trong mảng `items` ở cuối `index.html`.
- Giao diện hoạt động không cần build tool hay npm.
- AI dùng NVIDIA NIM Chat Completions tại `https://integrate.api.nvidia.com/v1/chat/completions`.
- Đây là dashboard giới thiệu và tư vấn bằng AI, **không phải môi trường chạy solver CAE**. Muốn chạy OpenFOAM/Code_Aster thực tế cần máy chủ/compute và pipeline riêng.

## Nguồn

- NVIDIA API: https://build.nvidia.com/llms.txt
- GitHub Pages: https://docs.github.com/en/pages
- Cloudflare Workers: https://developers.cloudflare.com/workers/
