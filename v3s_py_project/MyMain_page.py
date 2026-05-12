from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QWidget

from app_ui import build_grid_buttons, build_page, highlight_buttons


class MyMainPage(QWidget):
    music_enter = pyqtSignal()
    video_enter = pyqtSignal()
    camera_enter = pyqtSignal()
    picture_enter = pyqtSignal()

    def __init__(self):
        super().__init__()
        panel, _ = build_page(self, "main_bg.png", "V3s Panel")

        items = [
            ("Music", "music.png"),
            ("Video", "video.png"),
            ("Camera", "camera.png"),
            ("Photos", "picture.png"),
        ]
        self.buttons = build_grid_buttons(panel, items)
        self.enter_signal = [
            self.music_enter,
            self.video_enter,
            self.camera_enter,
            self.picture_enter,
        ]
        self.current_index = 0
        self.highlight_button(self.current_index)

        for index, button in enumerate(self.buttons):
            button.clicked.connect(lambda _, idx=index: self.enter_signal[idx].emit())

    def highlight_button(self, index):
        self.current_index = index % len(self.buttons)
        highlight_buttons(self.buttons, self.current_index)

    def handle_key(self, key):
        if key == "prev":
            self.highlight_button(self.current_index - 1)
        elif key == "next":
            self.highlight_button(self.current_index + 1)
        elif key == "enter":
            self.buttons[self.current_index].click()
        elif key == "home":
            self.highlight_button(0)
