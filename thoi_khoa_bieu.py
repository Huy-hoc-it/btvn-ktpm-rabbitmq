from chung import record, run_consumer, storage


def update_schedule(event, shared):
    with storage("thoi-khoa-bieu", shared) as db:
        record(db, event)
        courses = ", ".join(row[0] for row in db.execute("""
            SELECT course_id FROM notifications WHERE student_id = ?
            GROUP BY course_id ORDER BY MIN(rowid)
        """, (event.student_id,)))
    return f"SV {event.student_id} có các môn {courses}."


if __name__ == "__main__":
    raise SystemExit(run_consumer("thoi-khoa-bieu", "Thời khóa biểu", update_schedule))
