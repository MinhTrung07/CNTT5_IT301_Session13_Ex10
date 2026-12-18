"""Đối soát cuối ngày giữa nhật ký chuyến đi và nhật ký thanh toán của Xanh SM."""


def normalize(code):
    """Có sẵn. Mã chuyến chuẩn: bỏ khoảng trắng hai đầu, chữ in hoa."""
    return code.strip().upper()


def _build_trip_index(trips):
    """Chuẩn hóa danh sách chuyến và giữ thứ tự xuất hiện đầu tiên kèm tra cứu O(1)."""
    trip_index = {}
    for raw_trip in trips:
        trip_id = normalize(raw_trip)
        if trip_id not in trip_index:
            trip_index[trip_id] = True
    return trip_index


def _tally_payments(payments):
    """Đếm số lần thanh toán theo từng mã chuẩn, bảo toàn thứ tự lần gặp đầu trong payments."""
    tally = {}
    for raw_trip, _ in payments:
        trip_id = normalize(raw_trip)
        if trip_id in tally:
            tally[trip_id] += 1
        else:
            tally[trip_id] = 1
    return tally


def reconcile(trips, payments):
    """Trả dict ba danh sách: "chua_thanh_toan", "khong_co_chuyen", "thanh_toan_trung"."""
    # dict vừa bảo toàn thứ tự xuất hiện đầu tiên vừa hỗ trợ kiểm tra thuộc tính O(1) trung bình
    trip_index = _build_trip_index(trips)
    payment_tally = _tally_payments(payments)

    unpaid_trips = []
    for trip_id in trip_index:
        # Tra cứu trên dict payment_tally mất O(1) trung bình
        if trip_id not in payment_tally:
            unpaid_trips.append(trip_id)

    orphan_payments = []
    duplicate_payments = []
    for trip_id, pay_count in payment_tally.items():
        # Tra cứu trên dict trip_index mất O(1) trung bình
        if trip_id not in trip_index:
            orphan_payments.append(trip_id)
        if pay_count >= 2:
            duplicate_payments.append(trip_id)

    return {
        "chua_thanh_toan": unpaid_trips,
        "khong_co_chuyen": orphan_payments,
        "thanh_toan_trung": duplicate_payments,
    }


def report(result):
    """Các dòng báo cáo đối soát (list chuỗi)."""
    sections = (
        ("Chưa thanh toán", "chua_thanh_toan"),
        ("Thanh toán không có chuyến", "khong_co_chuyen"),
        ("Thanh toán trùng", "thanh_toan_trung"),
    )
    output_lines = []
    for title, field in sections:
        entries = result[field]
        body = ", ".join(entries) if entries else "không có"
        output_lines.append("%s (%d): %s" % (title, len(entries), body))
    return output_lines


if __name__ == "__main__":
    trips = ["CX0001", "CX0002", "cx0003 ", "CX0004", "CX0002", "CX0005"]
    payments = [("CX0001", 125000), ("CX0003", 48000), ("CX0009", 61000), ("cx0001", 125000),
                ("CX0005", 230000), ("CX0001", 125000), ("CX0009", 61000)]
    for line in report(reconcile(trips, payments)):
        print(line)
    big_trips = ["CX%06d" % i for i in range(200000)]
    big_payments = [("CX%06d" % i, 50000) for i in range(1000, 201000)]
    big = reconcile(big_trips, big_payments)
    print("Ngày lớn:", len(big["chua_thanh_toan"]), len(big["khong_co_chuyen"]), len(big["thanh_toan_trung"]))
