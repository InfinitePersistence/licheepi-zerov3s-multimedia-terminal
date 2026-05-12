import os
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QFontDatabase
from PyQt5.QtWidgets import QApplication, QWidget

from PageManager import PageManager
from app_ui import SCREEN_HEIGHT, SCREEN_WIDTH


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE_DIR, "fonts")
APP_FONT = os.path.join(FONT_DIR, "DejaVuSans.ttf")


def load_app_font(app):
    if not os.path.exists(APP_FONT):
        return
    font_id = QFontDatabase.addApplicationFont(APP_FONT)
    if font_id < 0:
        return
    families = QFontDatabase.applicationFontFamilies(font_id)
    if families:
        app.setFont(QFont(families[0], 10))


class MyWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("V3s UI")
        self.setFixedSize(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.page_manager = PageManager(self)
        self.page_manager.show_mymain_page()

    def keyPressEvent(self, event):
        key_map = {
            Qt.Key_Left: "prev",
            Qt.Key_Up: "prev",
            Qt.Key_Right: "next",
            Qt.Key_Down: "next",
            Qt.Key_Return: "enter",
            Qt.Key_Enter: "enter",
            Qt.Key_Escape: "home",
            Qt.Key_Backspace: "home",
            Qt.Key_Home: "home",
        }
        key_name = key_map.get(event.key())
        if key_name:
            self.page_manager.dispatch_key(key_name)
        else:
            super().keyPressEvent(event)


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "linuxfb")
    os.environ.setdefault("QT_QPA_FONTDIR", FONT_DIR)
    app = QApplication(sys.argv)
    load_app_font(app)
    main_window = MyWindow()
    main_window.showFullScreen()
    sys.exit(app.exec_())
