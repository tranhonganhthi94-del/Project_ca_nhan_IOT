# SmartHome · Python và Qt Designer

Bảng điều khiển mô phỏng bốn thiết bị (quạt, đèn, máy lạnh, TV) và chỉ số khí gas. Nhiệt độ, độ ẩm ngoài trời tại TP.HCM lấy từ Open-Meteo. Mô hình Random Forest dự báo 6 giờ tiếp theo.

## Chạy trên Windows

1. Giải nén toàn bộ thư mục. Cài Python 3.11 hoặc 3.12 bản 64 bit và chọn **Add Python to PATH**.
2. Nhấp đúp **[run.bat](run.bat)** ở thư mục gốc. Lần đầu cần Internet để cài các thư viện vào môi trường riêng `.venv`.
3. Mỗi lần chạy, ứng dụng biên dịch lại ba biểu mẫu Qt và nạp giao diện. Muốn mở mã nguồn, mở cả thư mục trong VS Code, PyCharm hoặc mở [SmartHome.pyproject](SmartHome.pyproject) trong Qt Creator hỗ trợ Python.

## Đọc mã từ đâu?

Bắt đầu với [main.py](main.py) để xem cách tạo ứng dụng. Đọc tiếp [app/main_window.py](app/main_window.py) để xem hàm `setupUi()`, bốn công tắc và hàm `_connect_events()` nối các nút với chức năng tương ứng.

| Muốn thay đổi | Mở tệp |
|---|---|
| Bố cục, tiêu đề, chữ trên nút | [ui/MainWindow.ui](ui/MainWindow.ui) |
| Lịch và bảng chọn giờ | [ui/Calendar.ui](ui/Calendar.ui) · [ui/Hours.ui](ui/Hours.ui) |
| Tần suất cập nhật, ngưỡng gas mô phỏng, đường dẫn dữ liệu | [app/config.py](app/config.py) |
| Bật tắt thiết bị và cảnh báo gas mô phỏng | [app/widgets/devices.py](app/widgets/devices.py) |
| Chọn ngày, giờ bằng chuột và bàn phím | [app/widgets/pickers.py](app/widgets/pickers.py) |
| Thẻ thông số và sáu thẻ dự báo | [app/widgets/weather_panel.py](app/widgets/weather_panel.py) |
| Đường biểu diễn, trục thời gian và chú thích | [app/widgets/charts.py](app/widgets/charts.py) |
| Bố cục khi đổi kích thước, màu và biểu tượng | [app/widgets/layout.py](app/widgets/layout.py) · [app/widgets/style.py](app/widgets/style.py) |
| Cách đọc thời tiết từ API | [app/services/open_meteo.py](app/services/open_meteo.py) |
| Lưu và đọc lại dữ liệu theo ngày | [app/services/cache.py](app/services/cache.py) |
| Chọn mẫu cho hai đồ thị | [app/services/history.py](app/services/history.py) |
| Tạo đặc trưng và chạy Random Forest | [app/services/forecast.py](app/services/forecast.py) |

### Công tắc TV

Thẻ TV nằm dưới Máy lạnh. Khi mở ứng dụng, TV ở trạng thái **Tắt**. Nhấp công tắc hoặc dùng phím Tab để chọn rồi nhấn Space. Khi bật, biểu tượng TV chuyển sang màu tím và nhãn hiện **Bật**. Trạng thái TV độc lập với ba thiết bị còn lại và giữ nguyên khi đổi ngày, giờ hoặc làm mới thời tiết.

Trong Qt Designer, mở [ui/MainWindow.ui](ui/MainWindow.ui) và tìm `deviceCardTV`. Thẻ gồm `nameTV`, `iconTV`, `stateTV` và `switchTV`. Cửa sổ chính nối công tắc với `self.tv` trong [app/main_window.py](app/main_window.py). Cả bốn thiết bị dùng chung `DeviceCard.set_enabled()` trong [app/widgets/devices.py](app/widgets/devices.py).

### Ví dụ 1 · Đổi tên quạt

Mở **[tools/open_designer.bat](tools/open_designer.bat)**. Trong Object Inspector, chọn `nameFan`, đặt thuộc tính **text** thành “Quạt phòng khách” và giữ nguyên **objectName**. Nhấn **Ctrl+S** rồi chạy lại **run.bat**. Nếu cần thay đổi hành vi khi bật quạt, tìm `switchFan` trong `app/main_window.py` và xem `DeviceCard.set_enabled()` trong `app/widgets/devices.py`.

### Ví dụ 2 · Theo dõi dữ liệu khi chọn ngày

1. `DateSelector` phát tín hiệu `chosen`. Trong cửa sổ chính, `select_day()` đặt ngày và đọc bản lưu cùng ngày.
2. [app/weather_worker.py](app/weather_worker.py) gọi `open_meteo.download()` trên luồng riêng và trả về đối tượng `DayData` được định nghĩa trong [app/weather_data.py](app/weather_data.py).
3. `receive_data()` bỏ qua kết quả nếu đã đổi ngày. `redraw()` yêu cầu `WeatherPanel.render()` cập nhật cả thẻ số đo, biểu đồ và dự báo.

## Sửa giao diện bằng Qt Designer 5

- Tệp thiết kế và tài nguyên nằm trong `ui/`. Để thay ảnh, xem [ui/resources.qrc](ui/resources.qrc) và thư mục `ui/assets/`. Các ảnh đồ thị trong Designer dùng để căn bố cục. Khi chạy, PyQtGraph vẽ bằng số liệu thực tế hoặc bản lưu được ghi nhãn.
- Nếu chưa có Designer, khi chạy `tools/open_designer.bat` có thể chọn **Y** để tải bộ Qt 5 từ PyPI. Cũng có thể mở từng tệp `.ui` trực tiếp bằng Qt Designer.
- Để chỉ xuất Python, chạy [tools/compile_ui.bat](tools/compile_ui.bat). Trình [build_ui.py](tools/build_ui.py) dùng `pyuic5` cho biểu mẫu và `pyrcc5` cho tài nguyên.
- **Không sửa trực tiếp `ui/generated/`.** Các tệp `ui_MainWindow.py`, `ui_Calendar.py`, `ui_Hours.py` và `resources_rc.py` trong đó được tạo lại mỗi lần biên dịch. Giữ mã xử lý trong `app/`.

## Dữ liệu và thao tác

- Chế độ trực tiếp dùng giờ Việt Nam, tự cập nhật mỗi 10 phút và khi sang giờ mới. Nhấn **F5** để tải lại, **F11** để chuyển toàn màn hình. Chọn **Về hiện tại** để thoát lịch sử.
- Khi mất mạng, chỉ hiện bản lưu đúng ngày. `data/offline/` có một bản mẫu ngày 25/12/2026. Ngày không có dữ liệu sẽ hiện dấu gạch ngang.
- Đường liền là dữ liệu [Open-Meteo](https://open-meteo.com/) quy về giờ Việt Nam theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Đường tím nét đứt là dự báo của mô hình đã huấn luyện trong `data/forest.npz`. Khi chọn giờ cũ, mô hình tính lại dự báo từ thời điểm đó.
- Bốn công tắc và số đo khí gas dùng để mô phỏng. Chưa có kết nối phần cứng.

## Chạy và kiểm thử bằng dòng lệnh

Trong môi trường Python của dự án, chạy từ thư mục chứa `main.py`.

```shell
python -m pip install -r requirements.txt
python tools/build_ui.py
python -m unittest discover -s tests -v
python main.py
```

Các kiểm thử trong [tests](tests/) sử dụng dữ liệu mẫu và đồng hồ giả lập, có thể chạy khi mất mạng.
