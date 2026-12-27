"""Dự báo 6 giờ bằng Random Forest đã huấn luyện, không cần scikit-learn lúc chạy."""

import math
from datetime import datetime
from functools import lru_cache

import numpy as np

from app import weather_data as weather
from app.config import MODEL_FILE
from app.weather_data import HOUR, DayData

HORIZON = 6
LAGS = (1, 3, 6, 12, 24)
WINDOWS = (3, 6, 24)


@lru_cache(maxsize=1)
def load_forest():
    """Mỗi lần chạy ứng dụng chỉ đọc tệp mô hình một lần."""
    with np.load(MODEL_FILE, allow_pickle=False) as model:
        return {name: model[name] for name in model.files}


def features_at(data: DayData, hour: datetime) -> np.ndarray:
    """Giữ thứ tự 26 đặc trưng như khi huấn luyện.

    Hàng đầu là mốc dự báo, hàng cuối là cùng giờ hôm trước.
    Mỗi hàng gồm nhiệt độ, độ ẩm, áp suất và tốc độ gió.
    """
    rows = [data.rows.get(hour - k * HOUR, (None,) * 4) for k in range(25)]
    history = np.asarray(rows, dtype=float)
    angle = math.tau * hour.hour / 24

    features = [
        hour.hour,
        hour.weekday(),
        hour.month,
        hour.timetuple().tm_yday,
        math.sin(angle),
        math.cos(angle),
        *history[0],
    ]
    for column in (0, 1):
        series = history[:, column]
        features.extend(series[k] for k in LAGS)
        features.extend(series[:size].mean() for size in WINDOWS)
    return np.asarray(features, dtype=np.float32)


def predict_trees(model: dict, features: np.ndarray) -> np.ndarray:
    """Duyệt đồng thời các cây rồi lấy trung bình 12 đầu ra ở lá."""
    nodes = model["roots"].copy()
    # Mỗi lượt đi xuống một mức. Cấu hình huấn luyện dùng độ sâu tối đa 20.
    for _ in range(21):
        active = nodes >= 0
        if not active.any():
            break
        indices = nodes[active]
        values = features[model["feature"][indices]]
        go_left = values <= model["threshold"][indices]
        nodes[active] = np.where(go_left, model["left"][indices], model["right"][indices])

    if (nodes >= 0).any():
        raise ValueError("Cấu trúc cây không phù hợp với mô hình")
    # Mã nút âm -1, -2, ... tương ứng với lá 0, 1, ...
    leaves = model["leaves"][-nodes - 1]
    return model["values"][leaves].mean(axis=0)


def infer(data: DayData, hour: datetime) -> dict | None:
    """Không dự báo khi thiếu đầu vào hoặc người dùng chọn giờ chưa tới."""
    if hour > weather.floor_hour(weather.now()):
        return None
    features = features_at(data, hour)
    if not np.isfinite(features).all():
        return None

    model = load_forest()
    values = predict_trees(model, features)
    return {
        "time": [hour + k * HOUR for k in range(1, HORIZON + 1)],
        "temperature": values[:HORIZON],
        "humidity": values[HORIZON:],
        "mae": model["mae"],
    }
