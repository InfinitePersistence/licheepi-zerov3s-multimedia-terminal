import os
import signal
import subprocess

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QListWidget, QWidget

from app_ui import build_page, make_icon_button, make_status_label
from ui_assets import set_button_icon


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class PicturePage(QWidget):
    main_page = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        panel, _ = build_page(self, "picture_bg.png", "Photos")

        self.ui = type("PictureUi", (), {})()
        self.ui.listWidget = QListWidget()
        self.ui.pushButton_open = make_icon_button("Show / Close", "gallery.png", 32, 44)
        self.status_label = make_status_label("No photo selected")

        panel.addWidget(self.ui.listWidget, 1)
        panel.addWidget(self.status_label)
        panel.addWidget(self.ui.pushButton_open)

        self.process = None
        self.picture_index = 0
        self.picture_names = []
        self.file_path = os.path.join(BASE_DIR, "images")

        self.refresh_files()
        self.ui.pushButton_open.clicked.connect(self.toggle_picture)

    def on_enter(self):
        self.refresh_files()

    def on_leave(self):
        self.picture_close()

    def refresh_files(self):
        self.picture_names = self.find_files(self.file_path, (".jpg", ".jpeg", ".png", ".bmp"))
        self.ui.listWidget.clear()
        self.ui.listWidget.addItems(self.picture_names)
        if self.picture_names:
            self.picture_index %= len(self.picture_names)
            self.ui.listWidget.setCurrentRow(self.picture_index)
            self.status_label.setText(self.picture_names[self.picture_index])
        else:
            self.picture_index = 0
            self.status_label.setText("Put photos in /root/v3s_py_project/images")

    def find_files(self, folder_path, suffixes):
        if not os.path.isdir(folder_path):
            return []
        return [name for name in sorted(os.listdir(folder_path)) if name.lower().endswith(suffixes)]

    def toggle_picture(self):
        if self.process:
            self.picture_close()
        else:
            self.picture_show()

    def picture_show(self):
        if not self.picture_names:
            self.status_label.setText("No image file")
            return
        picture_path = os.path.join(self.file_path, self.picture_names[self.picture_index])
        command = [
            "ffmpeg",
            "-y",
            "-i",
            picture_path,
            "-vf",
            "scale=240:320",
            "-pix_fmt",
            "rgb565le",
            "-f",
            "fbdev",
            "/dev/fb0",
        ]
        self.process = subprocess.Popen(command)
        set_button_icon(self.ui.pushButton_open, "stop.png", 32)
        self.ui.pushButton_open.setText("Close")
        self.status_label.setText("Showing: %s" % self.picture_names[self.picture_index])

    def picture_close(self):
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.kill(self.process.pid, signal.SIGKILL)
            self.process = None
        set_button_icon(self.ui.pushButton_open, "gallery.png", 32)
        self.ui.pushButton_open.setText("Show / Close")
        if self.picture_names:
            self.status_label.setText(self.picture_names[self.picture_index])

    def move_selection(self, delta):
        if not self.picture_names:
            return
        self.picture_index = (self.picture_index + delta) % len(self.picture_names)
        self.ui.listWidget.setCurrentRow(self.picture_index)
        self.picture_close()

    def handle_key(self, key):
        if key == "prev":
            self.move_selection(-1)
        elif key == "next":
            self.move_selection(1)
        elif key == "enter":
            self.toggle_picture()
        elif key == "home":
            self.main_page.emit()
