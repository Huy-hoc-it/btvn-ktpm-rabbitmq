from chung import record, run_consumer, storage


PRICE_PER_CREDIT = 300_000


def calculate_tuition(event, shared):
    with storage("hoc-phi", shared) as db:
        added = record(db, event)
        credits = sum(row[0] for row in db.execute(
            "SELECT credits FROM notifications WHERE student_id = ?", (event.student_id,)
        ))
    amount = f"{credits * PRICE_PER_CREDIT:,}".replace(",", ".")
    action = "Đã ghi nhận" if added else "Bỏ qua thông báo trùng"
    return (f"{action} môn {event.course_id} cho SV {event.student_id}, "
            f"tổng {credits} tín chỉ = {amount} đồng.")


if __name__ == "__main__":
    raise SystemExit(run_consumer("hoc-phi", "Học phí", calculate_tuition))
