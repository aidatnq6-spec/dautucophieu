# Hướng dẫn cho Codex

Codex (ứng dụng, CLI, tiện ích VS Code) đọc tệp `AGENTS.md` của thư mục đang mở. Tệp đó cho Codex được dựng bằng lệnh, không viết tay:

```powershell
.venv\Scripts\python.exe -m investment_agent.codex_agents D:\Codex-HOSE
```

Lệnh ghi `D:\Codex-HOSE\AGENTS.md` (thư mục tùy chọn, tạo nếu chưa có) gồm:

- **Phần đầu riêng cho Codex** ([codex_agents.py](../backend/src/investment_agent/codex_agents.py)): nguồn số là MCP `dautucophieu-cong-khai` hoặc connector "Dữ liệu công khai HOSE"; không đọc tệp trên máy (`data/`, `backups/`, `logs/`, `.env.local`, Firestore), không gọi web hay chạy lệnh để lấy số, không sửa tệp nếu không được yêu cầu. Codex đọc được tệp và chạy được lệnh, khác tab Chat của Claude, nên cần phần này.
- **Các quy tắc còn lại** (không đoán số, ghi nguồn, phân tích một mã, chọn công cụ, giới hạn) lấy nguyên từ khối trong [claude-project-instructions.md](claude-project-instructions.md), trừ đoạn mở đầu nhắc Claude Desktop. Thêm hay đổi công cụ thì sửa khối đó như cũ rồi chạy lại lệnh trên.

## Cách dùng

1. Codex trên máy cần server `dautucophieu-cong-khai` trong `%USERPROFILE%\.codex\config.toml` ([mcp-tu-xa.md](operations/mcp-tu-xa.md), mục Codex trên máy này).
2. Chạy lệnh dựng `AGENTS.md`, rồi mở Codex trong **thư mục đó**, không phải trong kho mã nguồn: thư mục riêng không có tệp dữ liệu nào để Codex lỡ đọc.
3. Nên để Codex ở chế độ chỉ đọc (sandbox `read-only`, hoặc hỏi trước mỗi lệnh) vì việc tra cứu không cần ghi tệp.
4. Codex trên máy chủ OpenAI (Codex cloud) không đọc thư mục trên máy: dán nội dung `AGENTS.md` vào phần hướng dẫn của môi trường đó và dùng connector "Dữ liệu công khai HOSE".
