"""Điều phối màn hình chính. Bố cục và tên widget nằm trong ui/MainWindow.ui."""

from datetime import date

from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import QMainWindow, QShortcut

from app import weather_data as weather
from app.config import REFRESH_MINUTES
from app.services import cache
from app.weather_worker import WeatherWorker
from app.widgets.devices import DeviceCard, GasSimulator
from app.widgets.layout import ResponsiveLayout
from app.widgets.pickers import DateSelector, HourSelector
from app.widgets.weather_panel import WeatherPanel
from ui.generated.ui_MainWindow import Ui_MainWindow


class MainWindow(QMainWindow):
    """Nối sự kiện Qt với thiết bị, lịch, dữ liệu và hai đồ thị."""

    def __init__(self):
        super().__init__()

        # 1. Dựng cửa sổ từ tệp Python xuất bởi pyuic5.
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # 2. Mỗi công tắc liên kết với một biểu tượng và một nhãn trạng thái.
        ui = self.ui
        self.fan = DeviceCard("fan", ui.switchFan, ui.iconFan, ui.stateFan)
        self.light = DeviceCard("light", ui.switchLight, ui.iconLight, ui.stateLight)
        self.ac = DeviceCard("ac", ui.switchAc, ui.iconAc, ui.stateAc)
        self.tv = DeviceCard("tv", ui.switchTV, ui.iconTV, ui.stateTV)
        self.gas = GasSimulator(ui)

        # 3. Gắn lịch, bộ chọn giờ và các đồ thị tương tác.
        self.calendar = DateSelector(ui.chooseDate)
        self.hour = HourSelector(ui.hour)
        self.panel = WeatherPanel(ui)
        self.layout_manager = ResponsiveLayout(ui, self.panel.charts)

        self.worker: WeatherWorker | None = None
        self.closing = False
        self._connect_events()
        self._start_timers()
        self.layout_manager.apply(self.width(), self.height())
        self.select_day(weather.now().date())
        self.on_clock()

    def _connect_events(self):
        """Điểm tra cứu các nút và hàm xử lý trên dashboard."""
        self.calendar.chosen.connect(self.select_day)
        self.hour.currentIndexChanged.connect(self.select_hour)
        self.panel.ranges.idClicked.connect(self.redraw)
        self.ui.resetZoom.clicked.connect(self.redraw)
        self.ui.switchForecast.toggled.connect(self.redraw)
        self.ui.live.clicked.connect(self.go_live)
        self.ui.refresh.clicked.connect(self.refresh)

        QShortcut(QKeySequence("F5"), self, activated=self.refresh)
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_full_screen)
        QShortcut(QKeySequence("Escape"), self, activated=self.exit_full_screen)

    def _start_timers(self):
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.on_clock)
        self.clock.start(1000)

        self.poll = QTimer(self)
        self.poll.timeout.connect(self.auto_refresh)
        self.poll.start(REFRESH_MINUTES * 60_000)

    def select_day(self, day: date):
        """Đổi ngày cho cả số đo, lịch sử và mốc dự báo."""
        now = weather.now()
        if self.closing or day > now.date():
            return
        self.day = day
        self.live = day == now.date()
        self.calendar.set_day(day)
        self.hour.dismiss()
        self.hour.set_selection(now.hour if self.live else 23, self.live)
        self.ui.rangeDay.setChecked(True)
        self.data = cache.load(day)
        self.refresh()

    def select_hour(self, hour: int):
        self.live = False
        self.hour.set_selection(hour)
        self.redraw()

    def go_live(self):
        if self.live:
            self.refresh()
        else:
            self.select_day(weather.now().date())

    def on_clock(self):
        now = weather.now()
        self.ui.clock.setText(now.strftime("%H:%M:%S"))
        self.ui.todayDate.setText(now.strftime("%d/%m/%Y"))
        if self.live and self.day != now.date():
            self.calendar.dismiss()
            self.select_day(now.date())
        elif self.live and now.hour != self.last_fetch_hour:
            self.refresh()

    def auto_refresh(self):
        if self.live and self.worker is None:
            self.refresh()

    def refresh(self):
        """Chỉ chạy một yêu cầu mạng tại một thời điểm."""
        if self.closing:
            return
        self.error = ""
        self.loading = True
        self.redraw()
        if self.worker is not None:
            return

        self.last_fetch_hour = weather.now().hour
        self.worker = WeatherWorker(self.day, self)
        self.worker.received.connect(self.receive_data)
        self.worker.finished.connect(self.request_finished)
        self.worker.start()

    def receive_data(self, day: date, data: weather.DayData | None, error: str):
        """Bỏ qua phản hồi cũ nếu người dùng đã chuyển ngày."""
        if self.closing or day != self.day:
            return
        self.loading = False
        self.error = error
        if data is not None and data.day == self.day:
            self.data = data
        self.redraw()

    def request_finished(self):
        self.worker.deleteLater()
        self.worker = None
        if self.closing:
            self.close()
        elif self.loading:
            # Người dùng đã chọn mốc khác trong lúc chờ phản hồi cũ.
            self.refresh()

    def redraw(self):
        """Giữ giờ trên lịch, số đo và mốc dự báo đồng nhất."""
        now = weather.now()
        self.hour.limit_hours(now.hour if self.day == now.date() else 23)
        if self.live:
            self.hour.set_selection(now.hour, True)
        self.panel.render(
            day=self.day,
            selected_hour=None if self.live else self.hour.currentIndex(),
            data=self.data,
            loading=self.loading,
            error=self.error,
        )

    def toggle_full_screen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def exit_full_screen(self):
        if self.isFullScreen():
            self.showNormal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "layout_manager"):
            self.layout_manager.apply(self.width(), self.height())

    def closeEvent(self, event):
        """Đợi luồng mạng kết thúc trước khi Qt giải phóng cửa sổ."""
        self.closing = True
        self.clock.stop()
        self.poll.stop()
        if self.worker is None:
            event.accept()
        else:
            self.hide()
            event.ignore()
