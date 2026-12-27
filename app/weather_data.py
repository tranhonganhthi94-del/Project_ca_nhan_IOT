"""Dữ liệu dùng chung giữa API, bản lưu, đồ thị và dự báo."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.config import VIETNAM

HOUR = timedelta(hours=1)
DAY = timedelta(days=1)

# Thứ tự cột phải khớp với đầu vào mô hình Random Forest.
Reading = tuple[float | None, float | None, float | None, float | None]
LIMITS = ((-70, 65), (0, 100), (500, 1100), (0, 400))


def now() -> datetime:
    """Các mốc trong ứng dụng đã quy về giờ Việt Nam trước khi so sánh."""
    return datetime.now(VIETNAM).replace(tzinfo=None, microsecond=0)


def floor_hour(stamp: datetime) -> datetime:
    return stamp.replace(minute=0, second=0, microsecond=0)


def validate_reading(values) -> Reading:
    """Giữ giá trị thiếu ở dạng None để đồ thị không tự điền số 0."""
    if len(values) != len(LIMITS):
        raise ValueError("Cần đủ bốn cột thời tiết")
    checked = []
    for value, (low, high) in zip(values, LIMITS):
        valid = type(value) in (int, float) and low <= value <= high
        checked.append(float(value) if valid else None)
    return tuple(checked)


@dataclass
class DayData:
    """Một ngày được chọn và các mẫu trước đó cần cho đồ thị 7 ngày."""

    day: date
    rows: dict[datetime, Reading]  # Nhiệt độ, độ ẩm, áp suất, tốc độ gió.
    current: tuple[datetime, Reading] | None
    synced: datetime

    def __post_init__(self):
        if not any(
            t.date() == self.day and None not in row[:2] for t, row in self.rows.items()
        ):
            raise ValueError("Chưa có số liệu theo giờ cho ngày đã chọn")

    def recent(self) -> tuple[datetime, Reading]:
        """Chọn mẫu hợp lệ mới nhất của chính ngày đang xem."""
        last = max(
            t for t, row in self.rows.items() if t.date() == self.day and None not in row[:2]
        )
        if self.current and self.current[0] >= last:
            return self.current
        return last, self.rows[last]
