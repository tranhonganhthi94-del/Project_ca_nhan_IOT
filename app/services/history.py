"""Chuẩn bị cùng một trục thời gian cho hai đồ thị và hai thẻ số liệu."""

from dataclasses import dataclass
from datetime import datetime, time

import numpy as np

from app.weather_data import HOUR, DayData, floor_hour


@dataclass
class History:
    stamp: datetime  # Có thể có phần phút, ví dụ 09:45.
    origin: datetime  # Mốc tròn giờ để dự báo, ví dụ 09:00.
    hours: np.ndarray  # Vị trí từng mẫu so với origin, tính bằng giờ.
    temperature: np.ndarray
    humidity: np.ndarray


def build_history(data: DayData, selected_hour: int | None, hours_back: int) -> History:
    """selected_hour=None theo dõi trực tiếp. hours_back=0 bắt đầu lúc nửa đêm."""
    if selected_hour is None:
        stamp, reading = data.recent()
    else:
        stamp = datetime.combine(data.day, time(selected_hour))
        reading = data.rows.get(stamp, (None,) * 4)

    origin = floor_hour(stamp)
    count = hours_back or origin.hour
    times = [origin - step * HOUR for step in range(count, -1, -1)]
    if stamp > origin:
        times.append(stamp)

    rows = [data.rows.get(t, (None,) * 4) for t in times]
    rows[-1] = reading
    matrix = np.asarray(rows, dtype=float)
    return History(
        stamp=stamp,
        origin=origin,
        hours=np.asarray([(t - origin) / HOUR for t in times]),
        temperature=matrix[:, 0],
        humidity=matrix[:, 1],
    )
