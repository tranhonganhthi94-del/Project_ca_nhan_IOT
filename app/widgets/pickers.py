"""Điều khiển hai bảng chọn ngày và giờ đã vẽ trong Qt Designer."""

from datetime import date, timedelta

from PyQt5.QtCore import QEvent, QObject, QPoint, Qt, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QGraphicsDropShadowEffect,
    QWidget,
)

from app import weather_data as weather
from app.config import FIRST_AVAILABLE_DAY
from app.weather_data import DAY
from ui.generated.ui_Calendar import Ui_Calendar
from ui.generated.ui_Hours import Ui_Hours


class Popup(QObject):
    def __init__(self, button, form):
        super().__init__(button)
        self.button = button
        self.panel = QFrame(button.window())
        self.panel.hide()
        self.ui = form()
        self.ui.setupUi(self.panel)
        shadow = QGraphicsDropShadowEffect(self.panel)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(21, 54, 103, 52))
        self.panel.setGraphicsEffect(shadow)
        self.panel.ensurePolished()
        self.panel.adjustSize()
        QApplication.instance().installEventFilter(self)

    def show_panel(self):
        win = self.button.window()
        corner = self.button.mapTo(win, QPoint(self.button.width(), self.button.height()))
        area = win.rect().adjusted(8, 8, -8, -8)
        x = min(corner.x(), area.right()) - self.panel.width()
        y = min(corner.y() + 10, area.bottom() - self.panel.height())
        self.panel.move(max(8, x), max(8, y))
        self.panel.raise_()
        self.panel.show()

    def dismiss(self):
        if self.panel.isVisible():
            self.panel.hide()
            self.button.setFocus(Qt.OtherFocusReason)

    def eventFilter(self, obj, event):
        if not self.panel.isVisible():
            return False
        kind = event.type()
        if kind in (QEvent.WindowDeactivate, QEvent.Resize) and obj is self.button.window():
            self.panel.hide()
        elif kind in (QEvent.MouseButtonPress, QEvent.Wheel) and isinstance(obj, QWidget):
            if (
                obj is not self.button
                and obj is not self.panel
                and not self.panel.isAncestorOf(obj)
            ):
                self.panel.hide()
        elif (
            kind in (QEvent.ShortcutOverride, QEvent.KeyPress)
            and event.key() == Qt.Key_Escape
        ):
            event.accept()
            if kind == QEvent.KeyPress:
                self.dismiss()
            return True
        return False


class DateSelector(Popup):
    """Lịch 6 hàng, 7 cột. Chỉ cho phép chọn đến ngày hiện tại."""

    chosen = pyqtSignal(object)

    def __init__(self, button):
        super().__init__(button, Ui_Calendar)
        self.prev, self.next, self.today, self.yesterday = (
            self.ui.prev,
            self.ui.next,
            self.ui.today,
            self.ui.yesterday,
        )
        self.month, self.year = self.ui.month, self.ui.year
        self.set_day(weather.now().date())
        self.days = [getattr(self.ui, f"day{i:02d}") for i in range(42)]
        for i, b in enumerate(self.days):
            b.clicked.connect(lambda _, index=i: self.choose(self.dates[index]))
        self.year.valueChanged.connect(self.change_year)
        self.prev.clicked.connect(lambda: self.page(-1))
        self.next.clicked.connect(lambda: self.page(1))
        self.yesterday.clicked.connect(lambda: self.choose(weather.now().date() - DAY))
        self.today.clicked.connect(lambda: self.choose(weather.now().date()))
        button.clicked.connect(self.open_calendar)

    def open_calendar(self):
        if self.panel.isVisible():
            self.dismiss()
            return
        self.first = self.day.replace(day=1)
        self.draw_month()
        self.show_panel()

    def set_day(self, day: date):
        self.day = day
        self.button.setText(day.strftime("  %d/%m/%Y"))

    def choose(self, day):
        if FIRST_AVAILABLE_DAY <= day <= weather.now().date():
            self.panel.hide()
            self.button.setFocus()
            self.chosen.emit(day)

    def draw_month(self):
        today = weather.now().date()
        self.month.setText(f"Tháng {self.first.month}")
        self.year.blockSignals(True)
        self.year.setMaximum(today.year)
        self.year.setValue(self.first.year)
        self.year.blockSignals(False)
        self.prev.setEnabled(self.first > FIRST_AVAILABLE_DAY)
        self.next.setEnabled(self.first < today.replace(day=1))
        start = self.first - self.first.weekday() * DAY
        self.dates = [start + i * DAY for i in range(42)]
        for b, d in zip(self.days, self.dates):
            b.setText(str(d.day))
            b.setAccessibleName(d.strftime("%d/%m/%Y"))
            b.setEnabled(d.month == self.first.month and d <= today)
            b.setChecked(d == self.day and b.isEnabled())
            b.setToolTip(d.strftime("%d/%m/%Y"))

    def change_year(self, y):
        self.first = min(self.first.replace(year=y), weather.now().date().replace(day=1))
        self.draw_month()

    def page(self, step):
        d = (self.first + timedelta(days=32 if step > 0 else -1)).replace(day=1)
        if FIRST_AVAILABLE_DAY <= d <= weather.now().date():
            self.first = d
            self.draw_month()


class HourSelector(Popup):
    """Mỗi giờ trên Hours.ui tương ứng với một mã nút từ 0 đến 23."""

    currentIndexChanged = pyqtSignal(int)

    def __init__(self, button):
        super().__init__(button, Ui_Hours)
        self.buttons = [getattr(self.ui, f"hour{i:02d}") for i in range(24)]
        group = QButtonGroup(self.panel)
        for i, b in enumerate(self.buttons):
            group.addButton(b, i)
        group.idClicked.connect(self.setCurrentIndex)
        self.set_selection(weather.now().hour, True)
        self.limit_hours(weather.now().hour)
        button.clicked.connect(self.toggle_panel)

    def toggle_panel(self):
        if self.panel.isVisible():
            self.dismiss()
            return
        self.show_panel()
        self.buttons[self._hour].setFocus(Qt.OtherFocusReason)

    def currentIndex(self):
        return self._hour

    def set_selection(self, hour, live=False):
        self._hour = hour
        self.button.setText(("Bây giờ" if live else f"{hour:02d}:00") + "  ▾")
        if self.buttons:
            self.buttons[hour].setChecked(True)

    def limit_hours(self, last):
        self._max_hour = last
        for i, b in enumerate(self.buttons):
            b.setEnabled(i <= last)

    def setCurrentIndex(self, hour):
        if 0 <= hour <= self._max_hour:
            self.set_selection(hour)
            self.dismiss()
            self.currentIndexChanged.emit(hour)

    def eventFilter(self, obj, event):
        if super().eventFilter(obj, event):
            return True
        if self.panel.isVisible() and event.type() == QEvent.KeyPress and obj in self.buttons:
            h = self.buttons.index(obj)
            move = {
                Qt.Key_Left: -1,
                Qt.Key_Right: 1,
                Qt.Key_Down: 4,
                Qt.Key_Up: -4,
                Qt.Key_Tab: 1,
                Qt.Key_Backtab: -1,
            }
            if event.key() in move:
                self.buttons[(h + move[event.key()]) % (self._max_hour + 1)].setFocus(
                    Qt.TabFocusReason
                )
                return True
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.setCurrentIndex(h)
                return True
        return False
