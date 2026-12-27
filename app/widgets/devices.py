"""Mô phỏng bốn công tắc và cảnh báo gas. Chưa có kết nối phần cứng."""

import random

from PyQt5.QtCore import QEvent, QObject, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import QInputDialog

from app.config import DEFAULT_GAS_LIMIT, GAS_INTERVAL_MS
from ui.generated.ui_MainWindow import Ui_MainWindow

from .style import GREEN, MUTED, RED, pix, vector


class DeviceCard(QObject):
    """Nối công tắc với trạng thái và hiệu ứng trên biểu tượng của thẻ."""

    def __init__(self, key, toggle, icon, state):
        super().__init__(toggle)
        self.key = key
        self.toggle = toggle
        self.icon = icon
        self.state = state
        self.phase = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)
        self.icon.installEventFilter(self)

        self.toggle.toggled.connect(self.set_enabled)
        self.set_enabled(self.toggle.isChecked())

    def set_enabled(self, enabled: bool):
        self.state.setText("Bật" if enabled else "Tắt")
        self.state.setStyleSheet("font-size:14px;color:" + (GREEN if enabled else MUTED))
        self.on = enabled
        if enabled and self.key in ("fan", "ac"):
            self.timer.start(32)
        else:
            self.timer.stop()
        self.icon.update()

    def step(self):
        self.phase = (self.phase + 6) % 360
        self.icon.update()

    def eventFilter(self, obj, event):
        if event.type() != QEvent.Paint or not self.on:
            return False
        self.paint(obj)
        return True

    def paint(self, widget):
        p = QPainter(widget)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(widget.width() / 64, widget.height() / 64)
        bg, fg = {
            "fan": ("#DDF8EF", "#059669"),
            "light": ("#FFF4CE", "#E89A00"),
            "ac": ("#E3F2FF", "#187BD9"),
            "tv": ("#EDE9FE", "#7145D6"),
        }[self.key]
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(bg))
        p.drawRoundedRect(QRectF(0, 0, 64, 64), 20, 20)
        p.translate(32, 32)
        if self.key == "fan":
            p.rotate(self.phase)
        if self.key == "light" and self.on:
            p.setBrush(QColor("#FFE482"))
            p.drawEllipse(QRectF(-11, -16, 22, 22))
            p.setPen(QPen(QColor("#F3B521"), 2, Qt.SolidLine, Qt.RoundCap))
            for angle in (-72, -36, 0, 36, 72):
                p.save()
                p.rotate(angle)
                p.drawLine(0, -20, 0, -23)
                p.restore()
        if self.key == "ac" and self.on:
            d = (self.phase % 180) / 180
            p.setOpacity(1 - d)
            p.setPen(QPen(QColor(fg), 2, Qt.SolidLine, Qt.RoundCap))
            for i in (-1, 0, 1):
                p.drawLine(9 * i, 17 + int(6 * d), 10 * i, 20 + int(6 * d))
            p.setOpacity(1)
        vector(self.key, fg).render(p, QRectF(-18, -18, 36, 36))


class GasSimulator(QObject):
    """Thay đổi số ppm trên màn hình để minh họa việc vượt ngưỡng."""

    def __init__(self, ui: Ui_MainWindow):
        super().__init__(ui.sensorCardGas)
        self.ui = ui
        self.value = 320
        self.limit = DEFAULT_GAS_LIMIT
        self.default_name = ui.nameGas.text()
        self.default_icon = ui.iconGas.pixmap()

        ui.gasSettings.clicked.connect(self.edit_limit)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(GAS_INTERVAL_MS)
        self.update_card()

    def edit_limit(self):
        limit, ok = QInputDialog.getInt(
            self.ui.sensorCardGas,
            "Ngưỡng cảnh báo mô phỏng",
            "Ngưỡng gas (ppm)\nChỉ dùng để minh họa, không đánh giá an toàn.",
            self.limit,
            1,
            9999,
        )
        if ok:
            self.limit = limit
            self.update_card()

    def tick(self):
        self.value = max(150, min(650, self.value + random.randint(-30, 30)))
        self.update_card()

    def update_card(self):
        ui = self.ui
        warning = self.value > self.limit
        ui.valueGas.setText(str(self.value))
        ui.nameGas.setText("Cảnh báo gas" if warning else self.default_name)
        ui.iconGas.setPixmap(pix("warning", 38, RED) if warning else self.default_icon)
        ui.sensorCardGas.setStyleSheet(
            "QFrame#sensorCardGas{background:#FFF1F0;border:1px solid #F5ACAA;}"
            if warning
            else ""
        )
        ui.gasSettings.setToolTip(f"Ngưỡng mô phỏng {self.limit} ppm. Nhấn để thay đổi.")
        ui.sensorCardGas.setToolTip("Khí gas mô phỏng, không dùng để đánh giá an toàn.")
