"""Lưu bản sao theo từng ngày để có thể mở lại khi mất mạng."""

import json
import os
from datetime import date, datetime
from pathlib import Path

from app import weather_data as weather
from app.config import CACHE_DIR, OFFLINE_DIR
from app.weather_data import DayData, validate_reading


def save(data: DayData) -> None:
    """Ghi xong tệp tạm mới thay bản lưu hiện có."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{data.day}.json"
    payload = {
        "day": str(data.day),
        "synced": data.synced.isoformat(),
        "rows": {t.isoformat(): row for t, row in data.rows.items()},
        "current": None,
    }
    if data.current:
        stamp, reading = data.current
        payload["current"] = [stamp.isoformat(), reading]
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    try:
        temp.write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _read_snapshot(path: Path, day: date) -> DayData | None:
    """Từ chối bản lưu sai ngày, ghi trong tương lai hoặc bị hỏng."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        synced = datetime.fromisoformat(payload["synced"])
        if payload["day"] != str(day) or synced > weather.now():
            return None

        rows = {}
        for key, values in payload["rows"].items():
            stamp = datetime.fromisoformat(key)
            if stamp <= synced and stamp.date() <= day and len(values) == 4:
                rows[stamp] = validate_reading(values)

        current = None
        if payload.get("current"):
            key, values = payload["current"]
            stamp = datetime.fromisoformat(key)
            reading = validate_reading(values)
            if stamp.date() == day and stamp <= synced and None not in reading[:2]:
                current = (stamp, reading)
        return DayData(day, rows, current, synced)
    except (TypeError, OSError, ValueError, KeyError, IndexError, AttributeError):
        return None


def load(day: date) -> DayData | None:
    """So sánh bản trên máy và bản đi kèm, chọn dữ liệu đúng ngày mới nhất."""
    options = [_read_snapshot(root / f"{day}.json", day) for root in (CACHE_DIR, OFFLINE_DIR)]
    return max(
        (data for data in options if data is not None),
        key=lambda data: (data.recent()[0], data.synced),
        default=None,
    )
