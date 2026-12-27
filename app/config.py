"""Cấu hình dùng chung. Các khoảng thời gian ghi rõ đơn vị trong tên."""

import os
from datetime import date, timedelta, timezone
from pathlib import Path

# Dữ liệu đi kèm dự án chỉ dùng để đọc. Bản tải về được lưu theo người dùng.
PROJECT_DIR = Path(__file__).resolve().parents[1]
MODEL_FILE = PROJECT_DIR / "data" / "forest.npz"
OFFLINE_DIR = PROJECT_DIR / "data" / "offline"
CACHE_DIR = (
    Path(os.getenv("LOCALAPPDATA") or Path.home() / ".cache")
    / "SmartHomeUI"
    / "hcm_108231_1066297"
)

# Thời tiết TP.HCM và lịch sử theo giờ Việt Nam.
LATITUDE = 10.8231
LONGITUDE = 106.6297
VIETNAM = timezone(timedelta(hours=7))
FIRST_AVAILABLE_DAY = date(1940, 1, 1)
REFRESH_MINUTES = 10
STALE_MINUTES = 35
REQUEST_TIMEOUT_SECONDS = 10

# Mô phỏng khí gas để trình diễn giao diện.
GAS_INTERVAL_MS = 3500
DEFAULT_GAS_LIMIT = 450  # ppm mô phỏng, không dùng để đánh giá an toàn.
