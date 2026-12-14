# Mô phỏng linh kiện nhựa + NVIDIA NIM

## Chạy thử

Yêu cầu Python 3.9+ và NVIDIA API key tại https://build.nvidia.com/settings.

Linux/macOS:

```bash
export NVIDIA_API_KEY='your-key-here'
python3 server.py
```

Windows PowerShell:

```powershell
$env:NVIDIA_API_KEY='your-key-here'
python server.py
```

Mở http://127.0.0.1:8000.

**Không commit API key lên GitHub.** Với GitHub Pages (hosting tĩnh), phần chat cần deploy `server.py` hoặc backend tương đương ở một dịch vụ máy chủ, sau đó định tuyến `/api/chat` và `/api/status` đến backend. Backend hiện dành cho chạy thử nội bộ; khi đưa lên internet cần thêm đăng nhập, giới hạn tốc độ, CORS/proxy và giám sát chi phí.

## Kiến trúc

- Giao diện HTML: sáu bước cố định theo quy trình, lưu localStorage, nhập/xuất JSON.
- `POST /api/chat`: proxy NVIDIA NIM Chat Completions, nhận lịch sử hội thoại và cấu hình quy trình làm ngữ cảnh.
- `GET /api/status`: cho biết backend có API key hay chưa, không kiểm tra tính hợp lệ key.
- Chưa thực thi mô phỏng. Để chạy thực tế cần adapter/job runner riêng cho FreeCAD, OpenFOAM, MBDyn, Code_Aster, OpenRadioss, OpenTURNS và ParaView, cùng hệ thống lưu artifact và kiểm chứng dữ liệu.

NVIDIA NIM API: https://docs.api.nvidia.com/nim/reference/llm-apis
