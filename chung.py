import argparse
import json
import os
import sqlite3
import sys
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import pika


FUNCTION_QUEUES = ("email", "hoc-phi", "thoi-khoa-bieu")
DEFAULT_URL = "amqp://guest:guest@127.0.0.1:5672/%2F"


@dataclass(frozen=True)
class Notification:
    notification_id: str
    student_id: str
    course_id: str
    credits: int

    def __post_init__(self):
        if not isinstance(self.notification_id, str):
            raise ValueError("Mã thông báo phải là UUID.")
        UUID(self.notification_id)
        for code in (self.student_id, self.course_id):
            if not isinstance(code, str) or not code.strip():
                raise ValueError("Mã sinh viên và mã môn phải có nội dung.")
        if type(self.credits) is not int or not 1 <= self.credits <= 2**63 - 1:
            raise ValueError("Số tín chỉ phải là số nguyên dương trong phạm vi SQLite.")

    def encode(self):
        return json.dumps(self.__dict__, ensure_ascii=False).encode("utf-8")


def connect():
    return pika.BlockingConnection(
        pika.URLParameters(os.getenv("AMQP_URL", DEFAULT_URL))
    )


def exchange_name(shared):
    prefix = os.getenv("REGISTRATION_PREFIX", "dkmon")
    return f"{prefix}.shared" if shared else f"{prefix}.dang-ky"


def queue_name(role, shared):
    exchange = exchange_name(shared)
    return f"{exchange}.chung" if shared else f"{exchange}.{role}"


def declare_queues(channel, roles, shared):
    exchange = exchange_name(shared)
    channel.exchange_declare(exchange=exchange, exchange_type="fanout", durable=True)
    for role in roles:
        queue = queue_name(role, shared)
        channel.queue_declare(queue=queue, durable=True)
        channel.queue_bind(exchange=exchange, queue=queue)


@contextmanager
def storage(name, shared):
    folder = Path(os.getenv("REGISTRATION_DATA_DIR", "data"))
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{name}.shared" if shared else name
    with closing(sqlite3.connect(folder / f"{stem}.sqlite3")) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                notification_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                course_id TEXT NOT NULL,
                credits INTEGER NOT NULL
            )
        """)
        yield db


def record(db, event):
    result = db.execute("""
        INSERT INTO notifications (notification_id, student_id, course_id, credits)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (notification_id) DO NOTHING
    """, (event.notification_id, event.student_id, event.course_id, event.credits))
    return result.rowcount == 1


def run_consumer(role, label, process, *, allow_shared=True):
    parser = argparse.ArgumentParser(description=label)
    if allow_shared:
        parser.add_argument("--shared", action="store_true", help="Dùng hàng đợi chung")
    args = parser.parse_args()
    shared = getattr(args, "shared", False)

    def on_message(channel, method, properties, body):
        try:
            event = Notification(**json.loads(body.decode("utf-8")))
        except (TypeError, ValueError) as error:
            print(f"{label} bỏ thông báo lỗi ({error}).", file=sys.stderr, flush=True)
            channel.basic_reject(method.delivery_tag, requeue=False)
            return

        result = process(event, shared)
        print(f"{label} [{event.notification_id}] {result}", flush=True)
        channel.basic_ack(method.delivery_tag)

    try:
        with connect() as connection:
            channel = connection.channel()
            declare_queues(channel, (role,), shared)
            queue = queue_name(role, shared)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=queue, on_message_callback=on_message, auto_ack=False)
            print(f"{label} đang chờ ở hàng đợi {queue}", flush=True)
            channel.start_consuming()
    except KeyboardInterrupt:
        return 0
    except (pika.exceptions.AMQPError, sqlite3.Error, OSError) as error:
        print(f"{label} gặp lỗi ({error!r}).", file=sys.stderr)
        return 1
    return 0
