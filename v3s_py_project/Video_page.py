import os
import signal
import subprocess

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QListWidget, QWidget

from app_ui import build_page, make_icon_button, make_status_label
from ui_assets import set_button_icon


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = "/tmp/v3s_video.log"
VIDEO_FILTER = (
    "scale=240:320:force_original_aspect_ratio=increase:flags=fast_bilinear,"
    "crop=240:320,"
    "format=rgb565le"
)


class VideoPage(QWidget):
    main_page = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        panel, _ = build_page(self, "video_bg.png", "Video")

        self.ui = type("VideoUi", (), {})()
        self.ui.listWidget = QListWidget()
        self.ui.pushButton_start = make_icon_button("Play / Stop", "start.png", 32, 44)
        self.status_label = make_status_label("No video selected")

        panel.addWidget(self.ui.listWidget, 1)
        panel.addWidget(self.status_label)
        panel.addWidget(self.ui.pushButton_start)

        self.process = None
        self.video_index = 0
        self.video_names = []
        self.file_path = os.path.join(BASE_DIR, "video")

        self.refresh_files()
        self.ui.pushButton_start.clicked.connect(self.toggle_playback)

    def on_enter(self):
        self.refresh_files()

    def on_leave(self):
        self.video_stop()

    def refresh_files(self):
        self.video_names = self.find_files(self.file_path, (".mp4", ".avi", ".mkv", ".mov"))
        self.ui.listWidget.clear()
        self.ui.listWidget.addItems(self.video_names)
        if self.video_names:
            self.video_index %= len(self.video_names)
            self.ui.listWidget.setCurrentRow(self.video_index)
            self.status_label.setText(self.video_names[self.video_index])
        else:
            self.video_index = 0
            self.status_label.setText("Put videos in /root/v3s_py_project/video")

    def find_files(self, folder_path, suffixes):
        if not os.path.isdir(folder_path):
            return []
        return [name for name in sorted(os.listdir(folder_path)) if name.lower().endswith(suffixes)]

    def toggle_playback(self):
        if self.process:
            self.video_stop()
        else:
            self.video_start()

    def video_start(self):
        if not self.video_names:
            self.status_label.setText("No video file")
            return
        video_path = os.path.join(self.file_path, self.video_names[self.video_index])
        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "warning",
            "-nostdin",
            "-re",
            "-i",
            video_path,
            "-an",
            "-vf",
            VIDEO_FILTER,
            "-pix_fmt",
            "rgb565le",
            "-f",
            "fbdev",
            "/dev/fb0",
        ]

        try:
            log_file = open(LOG_FILE, "a")
            self.process = subprocess.Popen(
                command,
                stdout=log_file,
                stderr=log_file,
            )
        except OSError as exc:
            self.process = None
            self.status_label.setText("Video start failed")
            print("video start failed: %s" % exc)
            return

        set_button_icon(self.ui.pushButton_start, "stop.png", 32)
        self.ui.pushButton_start.setText("Stop")
        self.status_label.setText("Playing: %s" % self.video_names[self.video_index])

    def video_stop(self):
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.kill(self.process.pid, signal.SIGKILL)
            self.process = None
        set_button_icon(self.ui.pushButton_start, "start.png", 32)
        self.ui.pushButton_start.setText("Play / Stop")
        if self.video_names:
            self.status_label.setText(self.video_names[self.video_index])

    def move_selection(self, delta):
        if not self.video_names:
            return
        self.video_index = (self.video_index + delta) % len(self.video_names)
        self.ui.listWidget.setCurrentRow(self.video_index)
        self.video_stop()

    def handle_key(self, key):
        if key == "prev":
            self.move_selection(-1)
        elif key == "next":
            self.move_selection(1)
        elif key == "enter":
            self.toggle_playback()
        elif key == "home":
            self.main_page.emit()
