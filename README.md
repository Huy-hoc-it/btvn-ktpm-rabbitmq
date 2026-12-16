# Thông báo đăng ký môn

Bài tập gồm bốn chương trình Python chạy độc lập và một chương trình Thống kê cho câu 4. Xem [đặc tả](SPEC.md) và [bài trả lời kèm năm ảnh kiểm thử](BAI_NOP.md).

## Cài đặt và chạy

Cần Python 3 và Docker có Compose. Mở PowerShell tại thư mục bài tập.

```powershell
docker compose up -d --wait
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Mở từng terminal tại thư mục bài tập và chạy một trong ba lệnh dưới đây.

```powershell
.\.venv\Scripts\python.exe email_sv.py
.\.venv\Scripts\python.exe hoc_phi.py
.\.venv\Scripts\python.exe thoi_khoa_bieu.py
```

Đăng ký ở terminal khác. Để gửi lại, thay `MA_THONG_BAO` bằng mã UUID mà Đăng ký đã in.

```powershell
.\.venv\Scripts\python.exe dang_ky.py them SV001 KTPM 3
.\.venv\Scripts\python.exe dang_ky.py gui-lai MA_THONG_BAO
```

Để thử hàng đợi chung, thêm `--shared` vào ba lệnh chạy chương trình nhận và đặt `--shared` trước `them` hoặc `gui-lai` trong lệnh Đăng ký. Để thử Thống kê, chạy `thong_ke.py` ở terminal riêng trước khi gửi thông báo ở chế độ mặc định.

Trên macOS hoặc Linux, dùng `.venv/bin/python` thay cho `.\.venv\Scripts\python.exe`. Mặc định ứng dụng kết nối đến RabbitMQ cục bộ ở cổng `5672`. Có thể cấu hình `AMQP_URL`, `REGISTRATION_PREFIX` và `REGISTRATION_DATA_DIR`. Dữ liệu mặc định nằm trong thư mục `data/`.

## Kiểm thử tích hợp

Kịch bản chạy các chương trình qua dòng lệnh và gửi thông báo qua RabbitMQ thật. Mỗi câu dùng tên hàng đợi và dữ liệu SQLite riêng. Có thể chạy cả năm câu hoặc một câu được chọn.

```powershell
.\.venv\Scripts\python.exe kiem_thu.py
.\.venv\Scripts\python.exe kiem_thu.py --case 3
```

Dừng chương trình nhận bằng `Ctrl+C`. Dừng broker bằng `docker compose stop`.
