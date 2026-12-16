# Bài nộp thông báo đăng ký môn

Kiểm thử chạy bằng `python kiem_thu.py` với RabbitMQ 3.13.7. Đơn giá học phí trong bài là 300.000 đồng mỗi tín chỉ.

## Câu 1. Đăng ký một môn, ba chương trình có cùng nhận được không?

Có. Khi `SV001` đăng ký `KTPM` 3 tín chỉ, cả Email, Học phí và Thời khóa biểu đều in cùng mã thông báo. Exchange `fanout` đưa một bản vào từng hàng đợi đã liên kết. Email in xác nhận, Học phí in **900.000 đồng** và Thời khóa biểu có môn `KTPM`. [RabbitMQ Publish/Subscribe](https://www.rabbitmq.com/tutorials/tutorial-three-python)

![Câu 1. Cùng mã thông báo xuất hiện ở cả ba chương trình](minh-chung/cau-1.png)

## Câu 2. Nếu cả ba chương trình cùng đọc một hàng đợi thì sao?

RabbitMQ chia thông báo giữa các chương trình đang đọc hàng đợi. Trong lần thử với sáu thông báo, Email xử lý hai, Học phí xử lý hai và Thời khóa biểu xử lý hai. Mỗi mã xuất hiện ở đầu ra của đúng một chương trình vì các chương trình cùng lấy tin từ một hàng đợi, và RabbitMQ giao mỗi lượt cho một consumer đang sẵn sàng. [RabbitMQ Work Queues](https://www.rabbitmq.com/tutorials/tutorial-two-python)

![Câu 2. Ba chương trình chia sáu thông báo trong một hàng đợi](minh-chung/cau-2.png)

## Câu 3. Tắt Học phí, đăng ký năm môn rồi bật lại thì có nhận đủ không?

Có. Khi Học phí đang tắt, RabbitMQ báo năm tin đang chờ và không có consumer. Bật lại thì Học phí nhận đủ năm tin. Sinh viên đã có 3 tín chỉ, cộng thêm 10 tín chỉ thành **13 tín chỉ, tương ứng 3.900.000 đồng**. Nếu mất tin vì hàng đợi chưa tồn tại lúc gửi, cần tạo và liên kết hàng đợi trước khi phát thông báo. Để giữ tin cả khi broker khởi động lại, cấu hình hàng đợi `durable`, gửi tin `persistent` và dùng publisher confirms. Học phí gửi `ack` thủ công sau khi xử lý thành công để tin chưa xử lý xong có thể được giao lại. [RabbitMQ Queues](https://www.rabbitmq.com/docs/queues), [RabbitMQ Acknowledgements and Confirms](https://www.rabbitmq.com/docs/confirms)

![Câu 3. Năm tin đang chờ khi Học phí tắt và được xử lý khi bật lại](minh-chung/cau-3.png)

## Câu 4. Thêm Thống kê sĩ số có phải sửa Đăng ký không?

Không cần. Chương trình Thống kê tự tạo hàng đợi và liên kết với exchange `fanout` hiện có. Sau khi bật Thống kê, dùng lệnh Đăng ký cũ cho `SV001` và `SV002` cùng đăng ký `KTPM`. Thống kê báo sĩ số tăng từ **1 lên 2**. [RabbitMQ Publish/Subscribe](https://www.rabbitmq.com/tutorials/tutorial-three-python)

![Câu 4. Thống kê sĩ số tăng lên hai khi dùng lệnh Đăng ký hiện có](minh-chung/cau-4.png)

## Câu 5. Một thông báo gửi hai lần thì học phí có bị cộng hai lần không?

Nếu xử lý mỗi lượt nhận bằng cách cộng thẳng, tổng sẽ tăng hai lần. Trong bài này, Học phí dùng mã thông báo làm khóa chính trong SQLite và chỉ tính tín chỉ từ các bản ghi duy nhất. Lần thử gửi lại cùng mã sau khi khởi động lại Học phí cho thấy lượt thứ hai được báo trùng, tổng vẫn là **3 tín chỉ, tương ứng 900.000 đồng**.

![Câu 5. Học phí bỏ qua thông báo trùng sau khi khởi động lại](minh-chung/cau-5.png)
