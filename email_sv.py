from chung import run_consumer


def send_email(event, _shared):
    return f"Đã gửi email cho SV {event.student_id} về môn {event.course_id}."


if __name__ == "__main__":
    raise SystemExit(run_consumer("email", "Email", send_email))
