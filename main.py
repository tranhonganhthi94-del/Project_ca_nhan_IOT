"""Khởi động SmartHome. Mã xử lý giao diện nằm trong app/main_window.py."""

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

from app.main_window import MainWindow


def create_app() -> QApplication:
    """Đặt chế độ hiển thị trước khi Qt khởi tạo cửa sổ."""
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("SmartHome")
    app.setStyle("Fusion")
    return app


def main() -> int:
    app = create_app()
    window = MainWindow()
    screen = app.primaryScreen().availableGeometry()
    if screen.width() < window.width() or screen.height() < window.height():
        window.showMaximized()
    else:
        window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
