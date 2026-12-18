# Phân tích và thiết kế: đối soát chuyến và thanh toán

## 1. Input / Output

| Hàm / phương thức | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `reconcile(trips, payments)` | `trips: list[str]` (danh sách mã chuyến có thể trùng, lệch hoa/thường hoặc dư khoảng trắng); `payments: list[tuple[str, int \| float]]` (danh sách cặp `(mã chuyến, số tiền)`) | `dict[str, list[str]]` gồm đúng 3 khóa: `"chua_thanh_toan"`, `"khong_co_chuyen"`, `"thanh_toan_trung"`; mỗi giá trị là list mã chuẩn hóa, không lặp, giữ đúng thứ tự xuất hiện lần đầu | - **Bẫy 1 (chuyến lặp):** gộp còn 1 mã duy nhất, không liệt kê trùng.<br>- **Bẫy 2 (thanh toán trùng >= 2 hoặc >= 3 lần):** xuất hiện đúng 1 lần trong `"thanh_toan_trung"`; nếu không có chuyến thì có mặt ở cả `"khong_co_chuyen"` và `"thanh_toan_trung"`.<br>- **Bẫy 3 (khác hoa/thường, khoảng trắng):** `normalize()` chuẩn hóa trước nên khớp bình thường.<br>- **Bẫy 4 (list rỗng):** trả list rỗng ở các mục tương ứng (ví dụ cả hai rỗng → 3 list rỗng).<br>- **Bẫy 5 (200.000 × 200.000):** hoàn thành < 2 giây nhờ tra cứu O(1). |
| `report(result)` | `result: dict[str, list[str]]` trả về từ `reconcile` | `list[str]` gồm đúng 3 chuỗi định dạng `<Nhãn> (<số lượng>): <mã1, mã2, ...>` theo đúng thứ tự: Chưa thanh toán, Thanh toán không có chuyến, Thanh toán trùng | Khi một danh sách rỗng (Bẫy 4 hoặc không có sai lệch), phần sau dấu `:` ghi `"không có"` (ví dụ `"Chưa thanh toán (0): không có"`). |

## 2. Chạy tay reconcile của kịch bản

Dữ liệu kịch bản:
- `trips = ["CX0001", "CX0002", "cx0003 ", "CX0004", "CX0002", "CX0005"]`
- `payments = [("CX0001", 125000), ("CX0003", 48000), ("CX0009", 61000), ("cx0001", 125000), ("CX0005", 230000), ("CX0001", 125000), ("CX0009", 61000)]`

| Bước | Cấu trúc phụ 1 (`trip_index`: dict) | Cấu trúc phụ 2 (`payment_tally`: dict) | Cấu trúc phụ 3 (3 list kết quả) |
|---|---|---|---|
| Sau khi duyệt xong `trips` | `{"CX0001": True, "CX0002": True, "CX0003": True, "CX0004": True, "CX0005": True}` *(lần lặp thứ 2 của `CX0002` bị bỏ qua; `"cx0003 "` chuẩn thành `"CX0003"`)* | `{}` *(chưa duyệt)* | Chưa tổng hợp |
| Sau khi duyệt xong `payments` | Giữ nguyên `{"CX0001": True, "CX0002": True, "CX0003": True, "CX0004": True, "CX0005": True}` | `{"CX0001": 3, "CX0003": 1, "CX0009": 2, "CX0005": 1}` *(giữ thứ tự xuất hiện lần đầu trong `payments`)* | Chưa lọc |
| Sau bước lọc đối soát | Giữ nguyên | Giữ nguyên | - `unpaid_trips`: `["CX0002", "CX0004"]`<br>- `orphan_payments`: `["CX0009"]`<br>- `duplicate_payments`: `["CX0001", "CX0009"]` |

## 3. Thiết kế cấu trúc phụ

Để vừa tra cứu trung bình **O(1)** (đáp ứng 200.000 bản ghi trong < 2 giây), vừa loại bỏ mã trùng và **giữ đúng thứ tự xuất hiện đầu tiên** (không dùng `collections`):

1. **`trip_index` (`dict`):** ánh xạ `mã_chuyến_chuẩn -> True` được tạo bởi `_build_trip_index(trips)`. Từ Python 3.7+, `dict` bảo toàn thứ tự chèn lần đầu của khóa, đồng thời kiểm tra `trip_id in trip_index` đạt O(1) trung bình. Nhờ đó vừa khử trùng các chuyến gửi lại, vừa giữ thứ tự xuất hiện trong `trips`.
2. **`payment_tally` (`dict`):** ánh xạ `mã_chuyến_chuẩn -> số_lần_thanh_toán` được tạo bởi `_tally_payments(payments)`. Vừa đếm tần suất thanh toán (để lọc `pay_count >= 2`), vừa hỗ trợ kiểm tra `trip_id not in payment_tally` trong O(1), vừa giữ chính xác thứ tự xuất hiện lần đầu trong `payments` (kể cả khi mã xuất hiện sớm bị lặp ở cuối danh sách).
3. **Ba `list` kết quả (`unpaid_trips`, `orphan_payments`, `duplicate_payments`):**
   - Duyệt `trip_index`: thêm vào `unpaid_trips` nếu `trip_id not in payment_tally`.
   - Duyệt `payment_tally.items()`: thêm vào `orphan_payments` nếu `trip_id not in trip_index`, và thêm vào `duplicate_payments` nếu `pay_count >= 2`.
   - Vì mỗi khóa trong `trip_index` và `payment_tally` đều duy nhất và đúng thứ tự lần đầu, cả 3 danh sách đầu ra tự động không bị lặp mã và đúng thứ tự thời gian.

## 4. Vì sao không dùng list(set(...))

- `set` trong Python là tập hợp dựa trên bảng băm nên **không bảo toàn thứ tự chèn** (thứ tự phần tử phụ thuộc vị trí ô băm và thay đổi ngẫu nhiên theo `PYTHONHASHSEED` giữa các lần chạy).
- **Ví dụ thứ tự bị sai:** giả sử nhật ký ghi nhận hai chuyến chưa thanh toán lần lượt là `"CX0002"` rồi `"CX0004"`. Khi chuyển `list(set(["CX0002", "CX0004"]))`, kết quả có thể đảo thành `["CX0004", "CX0002"]`, làm lệch thứ tự thời gian mà bộ phận tài xế và chăm sóc khách hàng cần xử lý.

## 5. Chi phí nếu tra trên list

- Nếu kiểm tra "mã chuyến có thanh toán không" bằng `code in payment_codes` với `payment_codes` là một `list` dài `200.000` phần tử:
  - Mỗi lần tra cứu có kết quả khớp phải quét trung bình khoảng `100.000` phần tử; nếu không khớp phải quét hết `200.000` phần tử.
  - Với `200.000` chuyến, tổng số phép so sánh vào khoảng **`2 × 10^10` đến `4 × 10^10` phép so sánh** (độ phức tạp O(n × m)).
  - Trong Python, mức phép toán này tốn hàng chục phút thay vì hoàn tất dưới 2 giây như khi tra trên `dict`/`set` (chỉ khoảng ~200.000 phép tra O(1)).

## 6. Bộ dữ liệu thử

| Đầu vào | Kết quả mong đợi | Kết quả chạy thật |
|---|---|---|
| 1. Kịch bản chính (`TRIPS`, `PAYMENTS` trong `doi_soat.py` — phủ Bẫy 1, 2, 3) | `chua_thanh_toan: ["CX0002", "CX0004"]`, `khong_co_chuyen: ["CX0009"]`, `thanh_toan_trung: ["CX0001", "CX0009"]` | Khớp hoàn toàn (`test_ba_danh_sach` + `test_bao_cao` PASS) |
| 2. Bẫy 1 — chuyến lặp nhiều lần: `trips = ["CX1", "CX1", "CX1"]`, `payments = []` | `chua_thanh_toan: ["CX1"]`, hai danh sách còn lại `[]` | Khớp (`test_chuyen_lap_lai_tinh_mot` PASS) |
| 3. Bẫy 2 — thứ tự lần đầu thanh toán trùng: `trips = ["CX1", "CX2"]`, `payments = [("CX1", 10), ("CX2", 20), ("CX2", 20), ("CX1", 10)]` | `thanh_toan_trung: ["CX1", "CX2"]` (giữ đúng thứ tự lần xuất hiện đầu trong `payments`) | Khớp: `["CX1", "CX2"]` |
| 4. Bẫy 3 — khác chữ hoa/thường & khoảng trắng: `trips = ["  cx01 "]`, `payments = [("CX01", 50000)]` | 3 danh sách đều `[]`; dòng đầu `report`: `"Chưa thanh toán (0): không có"` | Khớp (`test_bao_cao` PASS) |
| 5. Bẫy 4 — dữ liệu rỗng: `([], [])` và `([], [("CX7", 1)])` | `([], [])` → 3 list rỗng; `([], [("CX7", 1)])` → `khong_co_chuyen: ["CX7"]` | Khớp (`test_rong` PASS) |
| 6. Bẫy 5 — ngày lớn: 200.000 chuyến (`0..199999`), 200.000 thanh toán (`1000..200999`) | `len(chua_thanh_toan) == 1000` (đầu tiên `"CX000000"`), `len(khong_co_chuyen) == 1000`, `thanh_toan_trung == []`, chạy < 2 giây | Khớp (`Ngày lớn: 1000 1000 0`, `test_ngay_lon` PASS trong ~0.15s) |

## 7. Độ phức tạp

Gọi `n = len(trips)`, `m = len(payments)`, độ dài mã chuyến là hằng số nhỏ (ví dụ 6–8 ký tự):

| Hàm | Thời gian | Bộ nhớ phụ |
|---|---|---|
| `normalize(code)` | **O(1)** (theo độ dài cố định của mã chuyến; tổng quát O(L) với L là độ dài chuỗi) | **O(1)** (tổng quát O(L) cho chuỗi mới) |
| `_build_trip_index(trips)` | **O(n)** trung bình: duyệt 1 vòng qua `trips`, mỗi lần kiểm tra và chèn `dict` mất O(1) trung bình | **O(n)** lưu tối đa `n` mã duy nhất trong `trip_index` |
| `_tally_payments(payments)` | **O(m)** trung bình: duyệt 1 vòng qua `payments`, mỗi lần cập nhật bộ đếm trong `dict` mất O(1) trung bình | **O(m)** lưu tối đa `m` mã duy nhất trong `payment_tally` |
| `reconcile(trips, payments)` | **O(n + m)** trung bình: xây dựng 2 bảng băm mất O(n) + O(m), sau đó duyệt `trip_index` (≤ n) và `payment_tally` (≤ m) với mỗi phép tra `in` tốn O(1) trung bình | **O(n + m)** cho `trip_index`, `payment_tally` và 3 danh sách kết quả |
| `report(result)` | **O(k)** với `k` là tổng số mã trong 3 danh sách kết quả (`k ≤ n + m`), do phép `", ".join(...)` nối từng mã đúng 1 lần | **O(k)** để chứa 3 chuỗi báo cáo đầu ra |
