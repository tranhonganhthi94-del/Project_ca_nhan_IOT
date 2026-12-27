"""Thích ứng với màn hình nhỏ, giữ bố cục Designer ở kích thước chuẩn."""

from app.services.forecast import HORIZON

from .style import resize_text


class ResponsiveLayout:
    def __init__(self, ui, charts):
        self.ui = ui
        self.charts = charts
        self._size_key = None
        u = ui
        self.normal_layout = {}
        for layout, widgets in (
            (u.bodyGrid, [u.historyPanel]),
            (u.headerGrid, [u.timePanel]),
            (u.forecastGrid, [getattr(u, f"forecastCard{i}") for i in range(1, HORIZON + 1)]),
            (u.modelLayout, [u.modelErrors]),
        ):
            for widget in widgets:
                self.normal_layout[widget] = layout.getItemPosition(layout.indexOf(widget))
        self.stretches = [u.bodyGrid.columnStretch(j) for j in range(2)]
        self.normal_margins = u.dashboardLayout.getContentsMargins()
        self.normal_spacing = u.dashboardLayout.spacing()
        self.brand_size = u.logoSchool.size()

    def _move(self, grid, widget, position=None):
        """Lưu vị trí từ Designer để có thể trở lại bố cục gốc."""
        target = position or self.normal_layout[widget]
        if grid.getItemPosition(grid.indexOf(widget)) != target:
            grid.removeWidget(widget)
            grid.addWidget(widget, *target)

    def apply(self, width, height):
        small = height < 805
        narrow = width < 1340
        stacked = width < 1180
        key = (small, narrow, stacked, width < 900, width < 1090, width < 1410)
        if key == self._size_key:
            return
        self._size_key = key
        self._header(width, small, narrow, stacked)
        self._body(small, narrow, stacked)
        self._forecast(width, small, narrow, stacked)

    def _header(self, w, small, narrow, stack):
        u = self.ui
        u.zone.setVisible(w >= 1090)
        u.dashboardLayout.setContentsMargins(
            *((16, 10, 16, 8) if small or narrow else self.normal_margins)
        )
        u.dashboardLayout.setSpacing(8 if small else self.normal_spacing)
        u.headerGrid.setContentsMargins(16, 8 if small else 14, 16, 9 if small else 16)
        self._move(u.headerGrid, u.timePanel, (1, 0, 1, 1) if stack else None)
        u.headerGrid.setVerticalSpacing(5 if stack else 14)
        resize_text(u.title, 17 if w < 900 else 19 if narrow else 21 if w < 1410 else None)
        if narrow:
            u.logoSchool.setFixedSize(196, 39)
        elif w < 1410:
            u.logoSchool.setFixedSize(230, 45)
        else:
            u.logoSchool.setFixedSize(self.brand_size)

    def _body(self, small, narrow, stack):
        u = self.ui
        self._move(u.bodyGrid, u.historyPanel, (1, 0, 1, 1) if stack else None)
        for i in range(2):
            u.bodyGrid.setColumnStretch(i, (1 - i) if stack else self.stretches[i])
        # Cùng chiều cao, nhưng chia đều riêng cho 4 thiết bị và 3 thông số.
        gap = 10 if small or narrow else 14
        u.homeGrid.setSpacing(gap)
        u.deviceColumn.setSpacing(gap)
        u.sensorColumn.setSpacing(gap)
        u.historyLayout.setSpacing(10 if small else 14)
        count = u.deviceColumn.count()
        u.homeGrid.setRowMinimumHeight(1, count * 96 + (count - 1) * gap if stack else 0)
        for chart in self.charts:
            chart.frame.setMinimumHeight(235 if stack else 145)
            chart.adapt(small, narrow)
        devices = ("Fan", "Light", "Ac", "TV")
        compact = small or narrow
        for name in (*devices, "Temperature", "Humidity", "Gas"):
            device = name in devices
            icon = getattr(u, "icon" + name)
            size = 48 if compact else (60 if device else 56)
            icon.setFixedSize(size, size)
            row = getattr(u, "row" + name)
            row.setSpacing(10 if compact else 14)
            row.setContentsMargins(13 if compact else 17, 6, 12, 8)
            if not device:
                resize_text(getattr(u, "value" + name), 29 if compact else None)
                resize_text(getattr(u, "note" + name), 12 if narrow else None)
        u.bodyGrid.invalidate()

    def _forecast(self, w, small, narrow, stack):
        u = self.ui
        self._move(u.modelLayout, u.modelErrors, (1, 0, 1, 5) if w < 1090 else None)
        u.modelLayout.setVerticalSpacing(3)
        u.forecastLayout.setSpacing(5 if small else 8)
        u.forecastGrid.setSpacing(9 if small else 12)
        for i in range(HORIZON):
            card = getattr(u, "forecastCard" + str(i + 1))
            self._move(u.forecastGrid, card, (i // 3, i % 3, 1, 1) if stack else None)
            u.forecastGrid.setColumnStretch(i, int(i < 3 or not stack))
            pad = 10 if narrow else 14
            card.layout().setContentsMargins(pad, 8 if small else 11, pad, 9 if small else 13)
            card.layout().setSpacing(5 if small else 10)
            for value in (
                getattr(u, f"fcTemperature{i + 1}"),
                getattr(u, f"fcHumidity{i + 1}"),
            ):
                resize_text(value, 14 if narrow else None)
