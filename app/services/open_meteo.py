"""Tạo yêu cầu và đọc dữ liệu Open-Meteo, độc lập với GUI và tệp lưu."""

from datetime import date, datetime

import requests

from app import weather_data as weather
from app.config import FIRST_AVAILABLE_DAY, LATITUDE, LONGITUDE, REQUEST_TIMEOUT_SECONDS
from app.weather_data import DAY, DayData, floor_hour, validate_reading

API = "https://api.open-meteo.com/v1/forecast"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
FIELDS = ("temperature_2m", "relative_humidity_2m", "surface_pressure", "wind_speed_10m")


def request_for(day: date, today: date) -> tuple[str, dict]:
    """Dùng API gần hiện tại cho ngày mới, kho lưu trữ cho ngày cũ."""
    if not FIRST_AVAILABLE_DAY <= day <= today:
        raise ValueError("Ngày được chọn nằm ngoài khoảng cho phép")

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "timezone": "Asia/Ho_Chi_Minh",
        "hourly": ",".join(FIELDS),
    }
    if day == today:
        params.update(past_hours=168, forecast_hours=1, current=",".join(FIELDS))
        return API, params

    # Lấy thêm 7 ngày để người dùng có thể đổi khoảng đồ thị ngay tại chỗ.
    start = max(FIRST_AVAILABLE_DAY, day - 7 * DAY)
    params.update(start_date=start.isoformat(), end_date=day.isoformat())
    url = API if (today - day).days <= 14 else ARCHIVE
    return url, params


def parse(payload: dict, day: date, stamp: datetime) -> DayData:
    """Chỉ giữ số liệu đến mốc người dùng được phép xem."""
    if not isinstance(payload, dict) or payload.get("utc_offset_seconds") != 25200:
        raise ValueError("Múi giờ API không hợp lệ")
    raw = payload["hourly"]
    times = raw["time"]
    if not times or any(len(raw.get(key, [])) != len(times) for key in FIELDS[:2]):
        raise ValueError("Thiếu dữ liệu nhiệt độ hoặc độ ẩm")

    rows = {}
    for index, item in enumerate(times):
        hour = datetime.fromisoformat(item)
        if hour > stamp or hour.date() > day or hour != floor_hour(hour):
            continue
        values = [raw[k][index] if index < len(raw.get(k, [])) else None for k in FIELDS]
        rows[hour] = validate_reading(values)

    current = None
    sample = payload.get("current")
    if isinstance(sample, dict) and sample.get("time"):
        instant = datetime.fromisoformat(sample["time"])
        reading = validate_reading([sample.get(k) for k in FIELDS])
        if instant.date() == day and instant <= stamp and None not in reading[:2]:
            current = (instant, reading)
    return DayData(day, rows, current, stamp)


def download(day: date) -> DayData:
    url, params = request_for(day, weather.now().date())
    response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return parse(response.json(), day, weather.now())
