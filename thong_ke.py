from chung import record, run_consumer, storage


def count_students(event, shared):
    with storage("thong-ke", shared) as db:
        record(db, event)
        count = db.execute("""
            SELECT COUNT(DISTINCT student_id) FROM notifications WHERE course_id = ?
        """, (event.course_id,)).fetchone()[0]
    return f"Môn {event.course_id} có {count} sinh viên đã đăng ký."


if __name__ == "__main__":
    raise SystemExit(run_consumer("thong-ke", "Thống kê", count_students, allow_shared=False))
