import os
import shutil
import time

from PyQt5.QtCore import QProcess, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QWidget

from app_ui import build_page, highlight_buttons, make_icon_button, make_status_label


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CAMERA_DEVICE = "/dev/video0"
PREVIEW_FILE = "/tmp/v3s_camera_preview.jpg"
PREVIEW_TMP_FILE = "/tmp/v3s_camera_preview.tmp.jpg"

CAMERA_FORMAT = "UYVY"
CAMERA_SIZE = "800x600"
CAMERA_SKIP_FRAMES = "20"


class CameraPage(QWidget):
    main_page = pyqtSignal()
    gallery_page = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        panel, _ = build_page(self, "camera_bg.png", "Camera")

        self.ui = type("CameraUi", (), {})()
        self.ui.label = QLabel("Camera preview")
        self.ui.label.setObjectName("PreviewLabel")
        self.ui.label.setAlignment(Qt.AlignCenter)
        self.ui.label.setMinimumHeight(160)

        self.status_label = make_status_label("Camera idle")
        self.ui.pushButton_camera = make_icon_button("", "capture.png", 34, 48)
        self.ui.pushButton_picture = make_icon_button("", "gallery.png", 34, 48)

        button_row = QHBoxLayout()
        button_row.setSpacing(6)
        button_row.addWidget(self.ui.pushButton_camera)
        button_row.addWidget(self.ui.pushButton_picture)

        panel.addWidget(self.ui.label, 1)
        panel.addWidget(self.status_label)
        panel.addLayout(button_row)

        self.buttons = [
            self.ui.pushButton_camera,
            self.ui.pushButton_picture,
        ]
        self.current_index = 0
        highlight_buttons(self.buttons, self.current_index)

        self.photo_path = os.path.join(BASE_DIR, "images")
        self.ensure_dirs()

        self.preview_timer = QTimer(self)
        self.preview_timer.setInterval(2500)
        self.preview_timer.timeout.connect(self.request_preview_frame)

        self.preview_process = None
        self.preview_enabled = False
        self.last_error = ""
        self.have_frame = False

        self.ui.pushButton_camera.clicked.connect(self.take_photo)
        self.ui.pushButton_picture.clicked.connect(self.gallery_page.emit)

    def on_enter(self):
        self.start_camera()

    def on_leave(self):
        self.cleanup()

    def ensure_dirs(self):
        os.makedirs(self.photo_path, exist_ok=True)

    def start_camera(self):
        if not os.path.exists(CAMERA_DEVICE):
            self.status_label.setText("/dev/video0 missing")
            return False

        self.preview_enabled = True
        self.have_frame = False
        self.last_error = ""
        self.status_label.setText("Opening camera")
        self.request_preview_frame()
        self.preview_timer.start()
        return True

    def fswebcam_args(self, output_file):
        return [
            "-S",
            CAMERA_SKIP_FRAMES,
            "-d",
            CAMERA_DEVICE,
            "-p",
            CAMERA_FORMAT,
            "-r",
            CAMERA_SIZE,
            "--no-banner",
            output_file,
        ]

    def request_preview_frame(self):
        if not self.preview_enabled:
            return
        if self.preview_process is not None:
            return

        try:
            if os.path.exists(PREVIEW_TMP_FILE):
                os.remove(PREVIEW_TMP_FILE)
        except OSError:
            pass

        self.preview_process = QProcess(self)
        self.preview_process.readyReadStandardError.connect(self._read_preview_error)
        self.preview_process.readyReadStandardOutput.connect(self._read_preview_output)
        self.preview_process.finished.connect(self._preview_finished)
        self.preview_process.start("fswebcam", self.fswebcam_args(PREVIEW_TMP_FILE))

    def _read_preview_error(self):
        if self.preview_process is None:
            return
        data = bytes(self.preview_process.readAllStandardError()).decode("utf-8", "ignore")
        self._remember_process_output(data)

    def _read_preview_output(self):
        if self.preview_process is None:
            return
        data = bytes(self.preview_process.readAllStandardOutput()).decode("utf-8", "ignore")
        self._remember_process_output(data)

    def _remember_process_output(self, data):
        if data.strip():
            self.last_error = data.strip().splitlines()[-1]

    def _preview_finished(self, exit_code=0, exit_status=None):
        self.preview_process = None
        if not self.preview_enabled:
            return

        if exit_code == 0 and self._commit_preview_file() and self._load_preview_file():
            self.have_frame = True
            self.status_label.setText("Live: %s %s" % (CAMERA_FORMAT, CAMERA_SIZE))
            return

        self.status_label.setText("Camera open failed")
        if self.last_error:
            print("camera fswebcam error: %s" % self.last_error)

    def _commit_preview_file(self):
        if not os.path.exists(PREVIEW_TMP_FILE) or os.path.getsize(PREVIEW_TMP_FILE) == 0:
            return False
        try:
            os.replace(PREVIEW_TMP_FILE, PREVIEW_FILE)
        except OSError:
            return False
        return True

    def _load_preview_file(self):
        if not os.path.exists(PREVIEW_FILE) or os.path.getsize(PREVIEW_FILE) == 0:
            return False
        pixmap = QPixmap(PREVIEW_FILE)
        if pixmap.isNull():
            return False
        self.ui.label.setPixmap(
            pixmap.scaled(
                self.ui.label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )
        return True

    def stop_preview(self):
        self.preview_enabled = False
        self.preview_timer.stop()
        if self.preview_process is None:
            return
        process = self.preview_process
        self.preview_process = None
        process.terminate()
        if not process.waitForFinished(1500):
            process.kill()
            process.waitForFinished(1500)

    def refresh_preview(self):
        if not self.preview_enabled:
            self.start_camera()
            return
        self.status_label.setText("Refreshing camera")
        self.request_preview_frame()

    def take_photo(self):
        if not self.have_frame or not os.path.exists(PREVIEW_FILE):
            self.status_label.setText("No camera frame")
            return

        filename = "photo_%s.jpg" % time.strftime("%Y%m%d_%H%M%S")
        full_path = os.path.join(self.photo_path, filename)
        try:
            shutil.copyfile(PREVIEW_FILE, full_path)
            self.status_label.setText("Saved: %s" % filename)
        except OSError:
            self.status_label.setText("Photo save failed")

    def move_focus(self, delta):
        self.current_index = (self.current_index + delta) % len(self.buttons)
        highlight_buttons(self.buttons, self.current_index)

    def handle_key(self, key):
        if key == "prev":
            self.move_focus(-1)
        elif key == "next":
            self.move_focus(1)
        elif key == "enter":
            self.buttons[self.current_index].click()
        elif key == "home":
            self.main_page.emit()

    def cleanup(self):
        self.stop_preview()
        self.have_frame = False
        self.ui.label.clear()
        self.ui.label.setText("Camera preview")
