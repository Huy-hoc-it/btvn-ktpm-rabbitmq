import argparse
import sqlite3
import sys
from uuid import uuid4

import pika

from chung import FUNCTION_QUEUES, Notification, connect, declare_queues, exchange_name, record, storage


def main():
    parser = argparse.ArgumentParser(description="Gửi thông báo đăng ký môn")
    parser.add_argument("--shared", action="store_true", help="Dùng hàng đợi chung")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("them", help="Đăng ký môn và gửi thông báo mới")
    add.add_argument("student_id")
    add.add_argument("course_id")
    add.add_argument("credits", type=int)

    resend = commands.add_parser("gui-lai", help="Gửi lại thông báo đã lưu theo mã")
    resend.add_argument("notification_id")
    args = parser.parse_args()

    try:
        with storage("dang-ky", args.shared) as db:
            if args.command == "them":
                event = Notification(str(uuid4()), args.student_id.strip(),
                                     args.course_id.strip(), args.credits)
                record(db, event)
            else:
                row = db.execute("""
                    SELECT notification_id, student_id, course_id, credits
                    FROM notifications WHERE notification_id = ?
                """, (args.notification_id,)).fetchone()
                if row is None:
                    raise ValueError(f"Không tìm thấy thông báo {args.notification_id}.")
                event = Notification(*row)
    except (ValueError, sqlite3.Error, OSError) as error:
        print(error, file=sys.stderr)
        return 1

    if args.command == "them":
        print(f"Đăng ký [{event.notification_id}] Đã lưu SV {event.student_id}, "
              f"môn {event.course_id}, {event.credits} tín chỉ.", flush=True)

    try:
        with connect() as connection:
            channel = connection.channel()
            roles = ("chung",) if args.shared else FUNCTION_QUEUES
            declare_queues(channel, roles, args.shared)
            channel.confirm_delivery()
            channel.basic_publish(
                exchange=exchange_name(args.shared),
                routing_key="",
                body=event.encode(),
                properties=pika.BasicProperties(
                    content_type="application/json", content_encoding="utf-8",
                    delivery_mode=2, message_id=event.notification_id,
                ),
                mandatory=True,
            )
    except (pika.exceptions.AMQPError, ValueError, OSError) as error:
        mode = " --shared" if args.shared else ""
        print(f"Gửi thông báo gặp lỗi ({error!r}). Có thể gửi lại bằng "
              f"dang_ky.py{mode} gui-lai {event.notification_id}", file=sys.stderr)
        return 1

    action = "Đã gửi" if args.command == "them" else "Đã gửi lại"
    print(f"Đăng ký [{event.notification_id}] {action} môn {event.course_id} cho SV {event.student_id}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
