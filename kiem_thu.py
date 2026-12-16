import argparse
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from time import monotonic, sleep
from uuid import uuid4

from chung import FUNCTION_QUEUES, connect, exchange_name, queue_name


ROOT = Path(__file__).resolve().parent
PROGRAMS = {
    "email": "email_sv.py",
    "hoc-phi": "hoc_phi.py",
    "thoi-khoa-bieu": "thoi_khoa_bieu.py",
    "thong-ke": "thong_ke.py",
}
EVENT_ID = re.compile(r"\[([0-9a-f-]{36})\]")


class Scenario:
    def __init__(self, channel, shared):
        self.channel = channel
        self.shared = shared
        self.mode = ["--shared"] if shared else []
        self.children = {}
        self.lines = Queue()
        self.queues = set()

    def start(self, role):
        self.queues.add(queue_name(role, self.shared))
        args = [PROGRAMS[role], *self.mode]
        print(f"> python {' '.join(args)}", flush=True)
        process = subprocess.Popen(
            [sys.executable, "-u", *args], cwd=ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        )

        def read_output():
            with process.stdout:
                for line in process.stdout:
                    self.lines.put((role, line.rstrip()))

        reader = Thread(target=read_output, daemon=True)
        reader.start()
        self.children[role] = process, reader
        source, line = self.next_line()
        assert source == role and "đang chờ ở hàng đợi" in line, line

    def stop(self, role):
        process, reader = self.children.pop(role)
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=10)
        reader.join(timeout=10)

    def publish(self, *args):
        self.queues.update(queue_name(role, self.shared) for role in FUNCTION_QUEUES)
        command = ["dang_ky.py", *self.mode, *map(str, args)]
        print(f"> python {' '.join(command)}", flush=True)
        result = subprocess.run(
            [sys.executable, *command], cwd=ROOT, capture_output=True,
            text=True, encoding="utf-8", timeout=15,
        )
        if result.stdout:
            print(result.stdout.rstrip(), flush=True)
        assert result.returncode == 0, result.stderr
        return EVENT_ID.search(result.stdout).group(1)

    def next_line(self):
        try:
            role, line = self.lines.get(timeout=10)
        except Empty:
            statuses = {role: proc.poll() for role, (proc, _) in self.children.items()}
            raise AssertionError(f"Hết thời gian chờ output. Trạng thái tiến trình: {statuses}") from None
        print(line, flush=True)
        return role, line

    def events(self, count):
        events = []
        for _ in range(count):
            role, line = self.next_line()
            event_id = EVENT_ID.search(line)
            assert event_id, line
            events.append((role, event_id.group(1), line))
        return events

    def expect_queue(self, role, *, ready, consumers):
        queue = queue_name(role, self.shared)
        deadline = monotonic() + 10
        while True:
            state = self.channel.queue_declare(queue=queue, passive=True).method
            if (state.message_count, state.consumer_count) == (ready, consumers):
                print(f"RabbitMQ {queue} | {ready} tin đang chờ | {consumers} chương trình nhận")
                return
            assert monotonic() < deadline, state
            sleep(0.1)

    def close(self):
        for role in list(self.children):
            self.stop(role)
        for queue in self.queues:
            self.channel.queue_delete(queue=queue)
        self.channel.exchange_delete(exchange=exchange_name(self.shared))


def question_1(scenario):
    for role in FUNCTION_QUEUES:
        scenario.start(role)
    event_id = scenario.publish("them", "SV001", "KTPM", 3)
    events = scenario.events(3)
    results = {role: line for role, _, line in events}
    assert {received_id for _, received_id, _ in events} == {event_id}
    assert "Đã gửi email cho SV SV001 về môn KTPM" in results["email"]
    assert "tổng 3 tín chỉ = 900.000 đồng" in results["hoc-phi"]
    assert "SV SV001 có các môn KTPM" in results["thoi-khoa-bieu"]
    print("ĐẠT | Ba chương trình nhận cùng mã thông báo.")


def question_2(scenario):
    for role in FUNCTION_QUEUES:
        scenario.start(role)
    scenario.expect_queue("email", ready=0, consumers=3)
    sent = []
    deliveries = []
    for number in range(1, 7):
        sent.append(scenario.publish("them", "SV002", f"MON{number}", 2))
        deliveries.extend(scenario.events(1))
    scenario.expect_queue("email", ready=0, consumers=3)
    counts = Counter(role for role, _, _ in deliveries)
    assert set(counts) == set(FUNCTION_QUEUES)
    assert Counter(event_id for _, event_id, _ in deliveries) == Counter(sent)
    assert scenario.lines.empty()
    print(f"ĐẠT | Email {counts['email']}, Học phí {counts['hoc-phi']}, "
          f"Thời khóa biểu {counts['thoi-khoa-bieu']}. Mỗi mã được xử lý một lần.")


def question_3(scenario):
    scenario.start("hoc-phi")
    first = scenario.publish("them", "SV003", "MON0", 3)
    _, event_id, line = scenario.events(1)[0]
    assert event_id == first and "tổng 3 tín chỉ" in line
    scenario.stop("hoc-phi")
    print("> Đã tắt Học phí")
    scenario.expect_queue("hoc-phi", ready=0, consumers=0)
    sent = [scenario.publish("them", "SV003", f"MON{number}", 2) for number in range(1, 6)]
    scenario.expect_queue("hoc-phi", ready=5, consumers=0)
    scenario.start("hoc-phi")
    received = scenario.events(5)
    assert [event_id for _, event_id, _ in received] == sent
    assert "tổng 13 tín chỉ = 3.900.000 đồng" in received[-1][2]
    scenario.expect_queue("hoc-phi", ready=0, consumers=1)
    print("ĐẠT | Học phí xử lý đủ 5 tin đã chờ và giữ tổng cũ.")


def question_4(scenario):
    scenario.start("thong-ke")
    first = scenario.publish("them", "SV001", "KTPM", 3)
    _, received, line = scenario.events(1)[0]
    assert received == first and "có 1 sinh viên đã đăng ký" in line
    second = scenario.publish("them", "SV002", "KTPM", 3)
    _, received, line = scenario.events(1)[0]
    assert received == second and "có 2 sinh viên đã đăng ký" in line
    print("ĐẠT | Thống kê dùng hàng đợi riêng và lệnh Đăng ký hiện có.")


def question_5(scenario):
    scenario.start("hoc-phi")
    original = scenario.publish("them", "SV005", "KTPM", 3)
    _, received, line = scenario.events(1)[0]
    assert received == original and "Đã ghi nhận" in line and "900.000 đồng" in line
    scenario.stop("hoc-phi")
    print("> Khởi động lại Học phí trước khi gửi lại")
    scenario.start("hoc-phi")
    assert scenario.publish("gui-lai", original) == original
    _, received, line = scenario.events(1)[0]
    assert received == original and "Bỏ qua thông báo trùng" in line
    assert "tổng 3 tín chỉ = 900.000 đồng" in line
    print("ĐẠT | Hai lượt nhận cùng mã, học phí chỉ cộng một lần.")


def main():
    tests = {
        1: ("Ba hàng đợi riêng", question_1),
        2: ("Ba chương trình dùng chung hàng đợi", question_2),
        3: ("Tắt Học phí, đăng ký 5 môn, rồi bật lại", question_3),
        4: ("Bổ sung chương trình Thống kê", question_4),
        5: ("Gửi lại cùng mã thông báo", question_5),
    }
    parser = argparse.ArgumentParser(description="Chạy kiểm thử với RabbitMQ thật")
    parser.add_argument("--case", type=int, choices=tests, help="Chạy một câu được chọn")
    case = parser.parse_args().case
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["PYTHONIOENCODING"] = "utf-8"

    selected = [case] if case else tests
    for number in selected:
        title, test = tests[number]
        print(f"\nCÂU {number} | {title}", flush=True)
        with tempfile.TemporaryDirectory() as data, connect() as connection:
            os.environ["REGISTRATION_DATA_DIR"] = data
            os.environ["REGISTRATION_PREFIX"] = f"test{number}-{uuid4().hex[:6]}"
            scenario = Scenario(connection.channel(), shared=number == 2)
            try:
                test(scenario)
            finally:
                scenario.close()
    print(f"\nĐẠT {len(selected)}/{len(selected)} CÂU", flush=True)


if __name__ == "__main__":
    main()
