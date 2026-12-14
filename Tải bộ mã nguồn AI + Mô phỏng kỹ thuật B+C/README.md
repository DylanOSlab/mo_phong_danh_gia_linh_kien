# Nền tảng phân tích và mô phỏng linh kiện B+C (MVP)

## Những gì đã có
- Dashboard 9 công nghệ, tìm kiếm và tư vấn NVIDIA AI (worker.js cũ).
- Upload CSV, TXT, PDF có text, XLSX, STL để trích xuất dữ liệu và hỏi NVIDIA AI.
- STEP/STP: mới tiếp nhận định dạng, **chưa phân tích hình học**.
- Chạy **benchmark cavity** với `blockMesh` + `icoFoam` trên server có OpenFOAM, trả log thực. **Chưa tự chạy solver trên CAD upload.**

## Đưa lên GitHub Pages
1. Đưa `index.html`, `config.js`, `upgrade.js` vào **gốc repository**, không đặt trong thư mục con tên `Tải bộ mã nguồn GitHub + NVIDIA AI`.
2. `Settings > Pages > Deploy from a branch > main > /(root) > Save`.
3. Trong `config.js` thêm `backendUrl` (URL backend HTTPS) nếu đã có server; có thể để trống và nhập ở giao diện.
4. `worker.js` là bản Cloudflare Worker cho trợ lý chat ban đầu. Backend Python bên dưới xử lý upload và mô phỏng; có thể dùng cả hai.

## Chạy backend B+C (máy chủ Linux / VM riêng)
```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export NVIDIA_API_KEY='your-real-key'
export NVIDIA_MODEL='meta/llama-3.3-70b-instruct'
export APP_TOKEN='a-long-random-secret'
export ALLOWED_ORIGIN='https://YOUR_USERNAME.github.io'
# Chỉ cần nếu muốn chạy solver:
export FOAM_TUTORIALS='/path/to/OpenFOAM/tutorials'
uvicorn app:app --host 127.0.0.1 --port 8001
```

Backend cần HTTPS reverse proxy (Caddy/nginx) và xác thực trước khi đưa ra Internet. Không commit `.env` hoặc key. `APP_TOKEN` nhập trong trình duyệt là giải pháp MVP, không phù hợp cho môi trường nhiều người dùng hoặc dữ liệu nhạy cảm. Nên thay bằng SSO và quota.

## Chạy solver thật
- Cài OpenFOAM bản cung cấp `blockMesh`, `icoFoam`, và biến `FOAM_TUTORIALS` đúng với bản cài.
- Đảm bảo OpenFOAM đã được source vào môi trường shell chạy uvicorn.
- Bấm `Chạy benchmark CFD` sẽ tạo một thư mục job riêng và chạy `blockMesh`, sau đó `icoFoam` trên tutorial cavity.
- Mẫu này **không chạy CAD do người dùng tải lên**, không tính độ bền, dung sai hoặc ép phun thực tế. Để đạt C đầy đủ cần pipeline STEP->CAD->mesh->vật liệu->điều kiện biên->solver->kiểm chứng->ParaView, mỗi bài toán có bộ thiết lập riêng.
- Với hệ thống production: chuyển chạy solver sang queue/worker cách ly, giới hạn CPU/RAM/thời gian, lưu job bền vững và không dùng API đồng bộ.

## Bảo mật và chất lượng
- Giới hạn upload 8 MB. PDF scan chưa OCR. STL không chứa đơn vị và có thể không kín.
- Không upload bản vẽ/tài liệu nội bộ lên dịch vụ AI nếu chưa được phép.
- Không coi AI review là chứng nhận kết quả FEA/CFD.
- CORS không thay thế xác thực.

## Tham khảo
- https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
- https://build.nvidia.com/llms.txt
- https://doc.cfd.direct/openfoam/user-guide-v9/cavity
