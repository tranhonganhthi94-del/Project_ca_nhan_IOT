"""Hàm dùng chung cho biểu tượng, chữ và nhãn trạng thái."""

import re
from functools import lru_cache

from PyQt5.QtCore import QFile, QIODevice, Qt
from PyQt5.QtGui import QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer

MUTED, GREEN, RED = "#475569", "#058058", "#C42538"


def resize_text(w, px=None):
    """Giữ kiểu chữ thiết kế gốc khi trở về màn hình lớn."""
    if not hasattr(w, "original_style"):
        w.original_style = w.styleSheet()
    s = w.original_style
    if px:
        s = re.sub(r"font-size:\s*\d+px", f"font-size:{px}px", s)
    if w.styleSheet() != s:
        w.setStyleSheet(s)


@lru_cache(maxsize=30)
def vector(key, color):
    """Đọc biểu tượng trong resources.qrc và đổi màu theo trạng thái."""
    f = QFile(":/icons/" + key + ".svg")
    if not f.open(QIODevice.ReadOnly):
        raise FileNotFoundError(f.fileName())
    data = bytes(f.readAll()).replace(b"#475569", color.encode("ascii"))
    f.close()
    return QSvgRenderer(data)


def pix(key, size=18, color=MUTED):
    image = QPixmap(size * 2, size * 2)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    vector(key, color).render(painter)
    painter.end()
    image.setDevicePixelRatio(2)
    return image


def status(w, text, fg, bg):
    w.setText(text)
    w.setStyleSheet(f"color:{fg}; background:{bg}; border-radius:10px; padding:3px 9px;")
