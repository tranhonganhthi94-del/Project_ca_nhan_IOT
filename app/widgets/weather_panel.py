"""Hiển thị dữ liệu trong các thẻ và đồ thị của MainWindow.ui."""

from datetime import timedelta

import numpy as np
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QButtonGroup

from app import weather_data as weather
from app.config import REFRESH_MINUTES, STALE_MINUTES
from app.services import forecast
from app.services.history import build_history
from ui.generated.ui_MainWindow import Ui_MainWindow

from .charts import WeatherChart
from .style import GREEN, pix, status


class WeatherPanel:
    def __init__(self, ui: Ui_MainWindow):
        self.ui = ui
        self.refresh_text = ui.live.text()
        self.default_heading = ui.forecastHeading.text()

        # Mã nút là số giờ cần xem. Giá trị 0 dành cho chế độ "Trong ngày".
        self.ranges = QButtonGroup(ui.ranges)
        self.ranges.addButton(ui.rangeDay, 0)
        self.ranges.addButton(ui.range6h, 6)
        self.ranges.addButton(ui.range12h, 12)
        self.ranges.addButton(ui.range24h, 24)
        self.ranges.addButton(ui.range7d, 168)

        self.temperature_chart = WeatherChart(ui, "temperature", "°C")
        self.humidity_chart = WeatherChart(ui, "humidity", "%")
        self.humidity_chart.plot.setXLink(self.temperature_chart.plot)
        self.charts = (self.temperature_chart, self.humidity_chart)
        self.tiles = [ForecastTile(ui, i) for i in range(1, forecast.HORIZON + 1)]

    def render(self, *, day, selected_hour, data, loading, error):
        """Dùng chung mẫu thời tiết cho số đo, đồ thị và dự báo."""
        live = selected_hour is None
        self._show_controls(live, loading)
        self._show_connection(live, loading, error, data is not None)
        if data is None or data.day != day:
            self._clear_readings(day, loading)
            return

        history = build_history(data, selected_hour, self.ranges.checkedId())
        stale = live and weather.now() - history.stamp > timedelta(minutes=STALE_MINUTES)
        if stale and not loading:
            status(self.ui.apiState, "Dữ liệu cũ", "#A34F0B", "#FFF1DB")

        self._show_readings(history)
        prediction = self._get_prediction(data, history)
        show_ai = self.ui.switchForecast.isChecked()
        self.temperature_chart.display(
            history.origin, history.hours, history.temperature, prediction, show_ai
        )
        self.humidity_chart.display(
            history.origin, history.hours, history.humidity, prediction, show_ai
        )
        self._show_forecast(
            day, history.origin, prediction, live, loading, stale or bool(error)
        )
        if error:
            message = f"Ngoại tuyến • Bản lưu {data.synced:%H:%M %d/%m/%Y}"
        elif loading:
            message = "Đang cập nhật…"
        elif live:
            message = f"Đồng bộ {data.synced:%d/%m/%Y  %H:%M:%S}  •  Tự cập nhật {REFRESH_MINUTES} phút/lần"
        else:
            message = f"Lịch sử đến {history.origin:%H:%M  %d/%m/%Y}"
        self.ui.sync.setText("  •  " + message)

    def _show_controls(self, live, loading):
        button = self.ui.live
        button.setText(self.refresh_text if live else " Về hiện tại")
        button.setIcon(QIcon(pix("refresh" if live else "clock", 16, "#067654")))
        button.setToolTip("Cập nhật ngay (F5)" if live else "Về hôm nay và tự cập nhật")
        button.setEnabled(not (loading and live))
        self.ui.refresh.setVisible(not live)
        self.ui.refresh.setEnabled(not loading)

    def _show_connection(self, live, loading, error, has_data):
        label = self.ui.apiState
        label.setToolTip(error or "TP.HCM • Giờ Việt Nam (UTC+7)")
        if loading:
            status(label, "Đang cập nhật", "#1565C0", "#EDF5FF")
        elif error:
            status(label, "Bản đã lưu" if has_data else "Lỗi kết nối", "#A34F0B", "#FFF1DB")
        elif live:
            status(label, "Đang trực tiếp", GREEN, "#DDF7EC")
        else:
            status(label, "Xem lịch sử", "#1559AF", "#EAF3FF")

    def _clear_readings(self, day, loading):
        message = (
            "Đang tải dữ liệu…" if loading else "Chưa có dữ liệu • Kiểm tra mạng và nhấn F5"
        )
        note = f"{day:%d/%m} • " + ("Đang tải…" if loading else "Chưa có dữ liệu")
        self.ui.valueTemperature.setText("—")
        self.ui.valueHumidity.setText("—")
        self.ui.noteTemperature.setText(note)
        self.ui.noteHumidity.setText(note)
        for chart in self.charts:
            chart.clear_chart(message)
        self.ui.sync.setText("  •  " + message)
        self._show_forecast(day, None, None, False, loading, False)

    def _show_readings(self, history):
        ui = self.ui
        for values, number, note in (
            (history.temperature, ui.valueTemperature, ui.noteTemperature),
            (history.humidity, ui.valueHumidity, ui.noteHumidity),
        ):
            if np.isfinite(values[-1]):
                number.setText(f"{values[-1]:.1f}")
                note.setText(history.stamp.strftime("%d/%m/%Y  •  %H:%M"))
            else:
                number.setText("—")
                note.setText("Thiếu dữ liệu")

    def _get_prediction(self, data, history):
        self.ui.forecast.setToolTip("")
        try:
            return forecast.infer(data, history.origin)
        except (KeyError, ValueError, IndexError, OSError) as exc:
            self.ui.forecast.setToolTip(f"Lỗi đọc mô hình dự báo. {exc}")
            return None

    def _show_forecast(self, day, origin, output, live, loading, saved):
        ui = self.ui
        title = (
            self.default_heading
            if live or not output
            else "DỰ BÁO AI TRONG 6 GIỜ SAU MỐC ĐÃ CHỌN"
        )
        ui.forecastHeading.setText(title)
        ui.modelState.setToolTip("")
        if not output:
            ui.modelTime.setText(f"Ngày xem  {day:%d/%m/%Y}")
            status(
                ui.modelState,
                "Đang tải…" if loading else "Chưa đủ dữ liệu",
                "#915110",
                "#FFF1DB",
            )
            ui.modelErrors.clear()
        else:
            ui.modelTime.setText(f"Mốc dự báo  {origin:%d/%m/%Y  •  %H:%M}")
            if saved or loading:
                status(ui.modelState, "Từ bản lưu", "#653BB5", "#F0EAFF")
            elif live:
                status(ui.modelState, "Sẵn sàng", GREEN, "#DDF7EC")
            else:
                status(ui.modelState, "Mô phỏng quá khứ", "#653BB5", "#F0EAFF")
                ui.modelState.setToolTip("Mô hình tính lại với đầu vào đến mốc được chọn.")
            temp_error, hum_error = output["mae"]
            ui.modelErrors.setText(
                f"MAE nhiệt độ  {temp_error:.2f} °C     •     MAE độ ẩm  {hum_error:.2f} điểm %"
            )
            ui.modelErrors.setToolTip("Sai số tuyệt đối trung bình trên tập kiểm thử.")
        for i, tile in enumerate(self.tiles):
            tile.update_values(output, i)


class ForecastTile:
    def __init__(self, ui, i):
        self.time = getattr(ui, "timeForecast" + str(i))
        self.date = getattr(ui, "dateForecast" + str(i))
        self.temp = getattr(ui, "fcTemperature" + str(i))
        self.hum = getattr(ui, "fcHumidity" + str(i))

    def update_values(self, output, i):
        if output is None:
            self.time.setText("—")
            self.date.clear()
            self.temp.setText("— °C")
            self.hum.setText("— %")
            return
        ts = output["time"][i]
        self.time.setText(ts.strftime("%H:%M"))
        self.date.setText(ts.strftime("%d/%m"))
        self.temp.setText(f"{output['temperature'][i]:.1f} °C")
        self.hum.setText(f"{output['humidity'][i]:.1f} %")
