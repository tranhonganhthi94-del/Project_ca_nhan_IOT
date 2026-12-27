"""PyQtGraph thay vùng xem trước trong các khung đồ thị của MainWindow.ui."""

import math
from datetime import timedelta

import numpy as np
import pyqtgraph as pg
from PyQt5.QtCore import QEvent, QObject, Qt
from PyQt5.QtGui import QBrush, QColor, QCursor, QFont, QLinearGradient
from PyQt5.QtWidgets import QSizePolicy, QToolTip

from app.services.forecast import HORIZON

from .style import resize_text

ORANGE, BLUE, PURPLE = "#F97316", "#0EA5E9", "#8B5CF6"


class TimeAxis(pg.AxisItem):
    """Nhãn trục X tính theo số giờ lệch so với mốc dự báo."""

    def __init__(self):
        super().__init__("bottom")
        self.origin = None

        self.start_x = self.end_x = 0.0
        self.setHeight(26)

    def tickValues(self, minVal, maxVal, size):
        step = next(
            (
                k
                for k in (1, 2, 3, 4, 6, 8, 12, 24, 48, 72, 168)
                if (maxVal - minVal) / k <= max(3, size / 64)
            ),
            168,
        )
        offset = self.origin.hour if self.origin is not None else 0
        lo = math.ceil((minVal + offset) / step) * step - offset
        regular = list(range(lo, math.ceil(maxVal), step))
        # Ưu tiên mốc hiện tại (có phút) và đầu ngày khi trục còn đủ chỗ.
        gap = (maxVal - minVal) * (78 if step >= 12 else 54) / max(size, 1)
        marks = []
        for x in [self.end_x, self.start_x, *regular]:
            if (
                minVal <= x <= maxVal
                and x >= self.start_x
                and all(abs(x - k) > gap for k in marks)
            ):
                marks.append(x)
        return [(step, sorted(marks))]

    def tickStrings(self, values, scale, spacing):
        if self.origin is None:
            return []
        return [
            (self.origin + timedelta(hours=float(h))).strftime(
                "%d/%m" if spacing >= 24 else "%d/%m %Hh" if spacing >= 12 else "%H:%M"
            )
            for h in values
        ]


class WeatherChart(QObject):
    """Gắn đồ thị động vào vùng xem trước trong MainWindow.ui."""

    def __init__(self, ui, key, unit):
        super().__init__(ui.historyPanel)
        self.key, self.unit = key, unit
        self.color = ORANGE if key == "temperature" else BLUE
        self.origin = None
        self.points = {}
        name = key.capitalize()
        self.frame = getattr(ui, "chart" + name)
        self.box = getattr(ui, "chartLayout" + name)
        self.title = getattr(ui, "chartTitle" + name)
        self.stat = getattr(ui, "chartStats" + name)
        self.keys = [
            (getattr(ui, k + "Line" + name), getattr(ui, k + "Label" + name))
            for k in ("API", "AI")
        ]
        self.empty = getattr(ui, "preview" + name)
        # Xóa ảnh mẫu của Designer trước khi hiển thị dữ liệu hoặc thông báo lỗi.
        self.empty.clear()
        self.empty.setToolTip("")
        self.empty.setScaledContents(False)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setStyleSheet("font-size:14px; color:#516680;")
        self._create_plot()
        self._create_layers()
        self.plot.setObjectName("plot" + name)
        self.box.insertWidget(self.box.indexOf(self.empty), self.plot, 1)
        self.plot.hide()
        self.plot.viewport().installEventFilter(self)

    def _create_plot(self):
        self.axis = TimeAxis()
        self.plot = pg.PlotWidget(background="#FFFFFF", axisItems={"bottom": self.axis})
        self.plot.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.plot.setMinimumSize(0, 85)
        self.plot.hideButtons()
        self.plot.setMenuEnabled(False)
        self.plot.setMouseEnabled(x=True, y=False)
        self.plot.setAccessibleName(self.title.text() + " theo thời gian, giờ Việt Nam")
        self.plot.getViewBox().setDefaultPadding(0)
        self.plot.getViewBox().setMouseMode(pg.ViewBox.PanMode)
        self.plot.getAxis("left").setWidth(36)
        for a in ("left", "bottom"):
            ax = self.plot.getAxis(a)
            tf = QFont(self.title.font())
            tf.setWeight(QFont.Normal)
            tf.setPixelSize(12)
            ax.setStyle(
                tickLength=0, tickFont=tf, tickTextOffset=6, autoExpandTextSpace=False
            )
            ax.setPen(pg.mkPen("#D9E3EF", width=1))
            ax.setTextPen(pg.mkPen("#52647E"))
        self.plot.getAxis("left").setGrid(118)

    def _create_layers(self):
        """Lịch sử, đường dự báo, vùng nền tím và con trỏ khi rê chuột."""
        self.shade = pg.LinearRegionItem(
            [0, HORIZON],
            pen=pg.mkPen(None),
            movable=False,
            brush=pg.mkBrush(139, 92, 246, 18),
        )
        self.shade.setZValue(-10)
        self.plot.addItem(self.shade, ignoreBounds=True)
        self.divider = pg.InfiniteLine(
            pos=0,
            angle=90,
            movable=False,
            pen=pg.mkPen("#A78BFA", width=1.5, style=Qt.DashLine),
        )
        self.plot.addItem(self.divider, ignoreBounds=True)
        self.history = self.plot.plot(
            antialias=True, pen=pg.mkPen(self.color, width=2.6), connect="finite"
        )
        self.projection = self.plot.plot(
            antialias=True,
            pen=pg.mkPen(PURPLE, width=2.4, style=Qt.DashLine),
            symbol="o",
            symbolSize=6,
            symbolBrush="#FFFFFF",
            symbolPen=pg.mkPen(PURPLE, width=1.8),
        )
        self.dot = self.plot.plot(
            pen=None,
            symbol="o",
            symbolSize=8,
            symbolBrush=self.color,
            symbolPen=pg.mkPen("#FFFFFF", width=1.5),
        )
        self.cross = pg.InfiniteLine(
            angle=90, movable=False, pen=pg.mkPen("#94A3B8", style=Qt.DotLine)
        )
        self.plot.addItem(self.cross, ignoreBounds=True)
        self.cross.hide()
        self.plot.scene().sigMouseMoved.connect(self.hover)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Leave:
            self.cross.hide()
            QToolTip.hideText()
        return False

    def adapt(self, compact, narrow):
        self.box.setContentsMargins(
            14 if narrow else 17, 10 if compact else 13, 16, 5 if compact else 8
        )
        resize_text(self.stat, 12 if narrow else None)
        resize_text(self.title, 15 if narrow else None)

    def clear_chart(self, message):
        self.cross.hide()
        self.origin = None
        self.points = {}
        self.stat.clear()
        self.empty.setText(message)
        self.empty.show()
        self.plot.hide()
        for pair in self.keys:
            for item in pair:
                item.hide()

    def display(self, origin, x, y, output, show_ai):
        self.cross.hide()
        self.plot.show()
        self.empty.hide()
        self.origin = origin
        self.axis.origin = origin
        self.axis.start_x = float(x[0])
        self.axis.end_x = float(x[-1])
        self.axis.picture = None
        self.axis.update()
        if not np.isfinite(y).any():
            self.clear_chart("Thiếu dữ liệu trong khoảng đã chọn")
            return
        for item in self.keys[0]:
            item.show()
        self.history.setData(x, y)
        valid = np.flatnonzero(np.isfinite(y))
        end = valid[-1]
        self.dot.setData([x[end]], [y[end]])
        self.stat.setText(
            f"Min {np.nanmin(y):.1f}   TB {np.nanmean(y):.1f}   Max {np.nanmax(y):.1f}"
        )
        self.points = {float(h): v for h, v in zip(x, y) if np.isfinite(v)}
        ai = bool(show_ai and output is not None)
        if ai:
            # Nối dự báo với mẫu cuối cùng, kể cả khi mẫu này có phần phút.
            forecast = output[self.key]
            self.projection.setData(
                np.r_[x[end], np.arange(1, HORIZON + 1)], np.r_[y[end], forecast]
            )
            self.shade.setRegion((x[end], HORIZON))
            self.divider.setPos(x[end])
            self.points.update(enumerate(forecast, 1))
            y = np.r_[y, forecast]
        for item in (self.projection, self.shade, self.divider, *self.keys[1]):
            item.setVisible(ai)
        self._scale_axes(x, y, ai)

    def _scale_axes(self, x, y, ai):
        if self.key == "humidity":
            lo, hi, step = 0, 100, 25
        else:
            lo, hi = math.floor(np.nanmin(y) - 0.7), math.ceil(np.nanmax(y) + 0.7)
            step = max(1, math.ceil((hi - lo) / 5))
            lo, hi = step * math.floor(lo / step), step * math.ceil(hi / step)
        self.plot.getAxis("left").setTicks([[(i, str(i)) for i in range(lo, hi + 1, step)]])
        self.plot.setYRange(lo, hi, padding=0.085)
        # Nền trong suốt giảm dần để đường lịch sử vẫn dễ đọc.
        gradient = QLinearGradient(0, hi, 0, lo)
        tint = QColor(self.color)
        tint.setAlpha(48)
        gradient.setColorAt(0, tint)
        tint.setAlpha(3)
        gradient.setColorAt(1, tint)
        self.history.setFillLevel(lo)
        self.history.setFillBrush(QBrush(gradient))
        upper = HORIZON if ai else float(x[-1])
        hours = max(1 if ai else 2, -float(x[0]))
        extra = (hours + upper) * 0.043
        self.plot.setLimits(
            xMin=-hours - extra,
            xMax=upper + extra,
            minXRange=2,
            maxXRange=hours + upper + 2 * extra,
        )
        self.plot.setXRange(-hours - extra, upper + extra, padding=0)

    def hover(self, point):
        view = self.plot.getViewBox()
        if self.origin is None or not view.sceneBoundingRect().contains(point):
            self.cross.hide()
            return
        position = view.mapSceneToView(point).x()
        h = min(self.points, key=lambda k: abs(k - position)) if self.points else None
        if h is None or abs(h - position) > 0.56:
            self.cross.hide()
            QToolTip.hideText()
            return
        self.cross.setPos(h)
        self.cross.show()
        stamp = self.origin + timedelta(hours=h)
        origin = "AI" if h >= 1 else "API"
        QToolTip.showText(
            QCursor.pos(),
            f"{stamp:%d/%m %H:%M}  •  {origin}   {self.points[h]:.1f} {self.unit}",
            self.plot,
        )
