# Đặc tả bài tập thông báo đăng ký môn

## Chương trình và dữ liệu

Bài tập dùng Python 3, Pika, RabbitMQ và SQLite. Bốn chương trình chính chạy độc lập trên dòng lệnh. Đơn giá học phí cố định ở mức 300.000 đồng mỗi tín chỉ.

| Chương trình | Lệnh | Kết quả |
| --- | --- | --- |
| Đăng ký | `python dang_ky.py them SV001 KTPM 3` | Tạo mã thông báo UUID, lưu nội dung ở SQLite và gửi thông báo qua RabbitMQ. In mã để có thể gửi lại kể cả khi lần gửi đầu gặp lỗi. |
| Đăng ký lại thông báo | `python dang_ky.py gui-lai MA_THONG_BAO` | Đọc thông báo đã lưu và gửi lại với nguyên mã và nội dung. Mã chưa tồn tại trả lỗi. |
| Email | `python email_sv.py` | Mỗi lần nhận thông báo, in `Đã gửi email cho SV ...` kèm mã môn và mã thông báo. Email được mô phỏng bằng dòng in. |
| Học phí | `python hoc_phi.py` | Ghi nhận mã thông báo trong SQLite và in tổng số tín chỉ và tổng học phí của sinh viên. Nếu mã đã được ghi nhận, in trạng thái bỏ qua cùng tổng hiện tại. |
| Thời khóa biểu | `python thoi_khoa_bieu.py` | Ghi nhận thông báo và in danh sách mã môn của sinh viên theo thứ tự xuất hiện. Mỗi mã môn xuất hiện một lần trong danh sách. |

Thông báo là JSON UTF-8 có bốn trường `notification_id`, `student_id`, `course_id`, `credits`. Mã sinh viên và mã môn là chuỗi có nội dung. Số tín chỉ là số nguyên dương. Mỗi lệnh `them` tạo một thông báo mới. Kiểm tra trùng khi gửi lại dựa trên `notification_id`. Các lệnh nhập sai trả lỗi và mã thoát khác 0.

## Luồng RabbitMQ

- Đăng ký gửi vào một exchange `fanout`. Ba hàng đợi `email`, `hoc-phi` và `thoi-khoa-bieu` được tạo và liên kết trước lần gửi, kể cả khi các chương trình nhận chưa chạy.
- Exchange và các hàng đợi có `durable=True`. Đăng ký đánh dấu thông báo là persistent và chờ RabbitMQ xác nhận đã nhận thông báo. Chương trình nhận dùng `ack` thủ công sau khi xử lý thành công. Dữ liệu sai định dạng bị từ chối để tránh giao lại vô hạn.
- Học phí ghi nhận thông báo và chống trùng bằng cùng một thao tác SQLite với khóa chính là mã thông báo. Tổng tiền bằng tổng số tín chỉ đã ghi nhận của sinh viên nhân đơn giá. Việc tắt rồi bật lại chương trình giữ nguyên tổng đã ghi nhận.
- Chế độ `--shared` dùng một exchange và hàng đợi riêng cho bài thử ba chương trình cùng đọc một hàng đợi. Đăng ký và cả ba chương trình nhận cùng bật cờ này trong bài thử.
- `python thong_ke.py` là chương trình mở rộng để kiểm chứng câu 4. Nó tự tạo hàng đợi và liên kết với exchange của chế độ mặc định, sau đó in số sinh viên khác nhau đăng ký mỗi môn. Nó nhận các thông báo phát từ lúc liên kết hàng đợi.
- `AMQP_URL`, `REGISTRATION_PREFIX` và `REGISTRATION_DATA_DIR` cấu hình địa chỉ broker, tiền tố tên RabbitMQ và thư mục SQLite. Mặc định dùng RabbitMQ cục bộ, tiền tố `dkmon` và thư mục `data`.

## Tiêu chí kiểm thử tích hợp

| Câu | Tình huống | Kết quả cần xác nhận |
| --- | --- | --- |
| 1 | Chạy ba chương trình nhận với ba hàng đợi riêng và đăng ký một môn 3 tín chỉ. | Cả ba nhận cùng mã thông báo. Email in xác nhận, học phí là 900.000 đồng, thời khóa biểu có môn vừa đăng ký. |
| 2 | Cho ba chương trình cùng đọc một hàng đợi và gửi nhiều thông báo. | Mỗi mã được xử lý bởi đúng một chương trình trong lần chạy bình thường. Ba chương trình cùng chia các thông báo. |
| 3 | Xử lý một môn 3 tín chỉ, tắt Học phí, đăng ký thêm 5 môn 2 tín chỉ rồi bật lại. | Hàng đợi giữ đủ 5 thông báo và Học phí xử lý hết. Tổng cuối là 13 tín chỉ, tương ứng 3.900.000 đồng. |
| 4 | Bật chương trình Thống kê rồi dùng lệnh Đăng ký hiện có cho hai sinh viên cùng môn. | Thống kê in sĩ số 2. Lệnh Đăng ký giữ nguyên. |
| 5 | Đăng ký một môn 3 tín chỉ, tắt rồi bật Học phí và gửi lại thông báo bằng mã cũ. | Học phí nhận hai lượt có cùng mã, lượt sau báo trùng và tổng vẫn là 900.000 đồng. |

Bài nộp gồm mã nguồn, hướng dẫn chạy, kịch bản kiểm thử với RabbitMQ thật và một đoạn trả lời kèm ảnh chụp kết quả cho mỗi câu.
