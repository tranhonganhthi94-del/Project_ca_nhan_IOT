"""Chạy tác vụ mạng trên luồng riêng, trả kết quả cho cửa sổ bằng tín hiệu Qt."""

from datetime import date

from PyQt5.QtCore import QThread, pyqtSignal

from app.services import cache, open_meteo


class WeatherWorker(QThread):
    # Trả kèm ngày yêu cầu để MainWindow có thể bỏ qua phản hồi đã cũ.
    received = pyqtSignal(object, object, str)

    def __init__(self, day: date, parent=None):
        super().__init__(parent)
        self.day = day

    def run(self):
        try:
            data = open_meteo.download(self.day)
        except (
            OSError,
            ValueError,
            TypeError,
            LookupError,
            AttributeError,
            OverflowError,
        ) as exc:
            self.received.emit(self.day, cache.load(self.day), str(exc))
            return

        try:
            cache.save(data)
        except OSError:
            # Vẫn hiển thị số liệu trực tuyến khi ổ đĩa không ghi được.
            pass
        self.received.emit(self.day, data, "")
