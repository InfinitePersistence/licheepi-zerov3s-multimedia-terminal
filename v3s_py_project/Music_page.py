import os
import re
import signal
import subprocess
import time

from PyQt5.QtCore import QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QPainter, QPainterPath, QPixmap
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QProgressBar,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app_ui import highlight_buttons, make_icon_button, make_status_label
from ui_assets import apply_page_style, asset_path, set_button_icon


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MIXER_DAC = "DAC"
MIXER_VOLUME = "Headphone"
DEFAULT_VOLUME = 70
VOLUME_STEP = "5%"
COVER_SUFFIXES = (".jpg", ".jpeg", ".png", ".bmp")
DEFAULT_COVER_STEM = "init_cover"
MAX_COVER_CACHE = 8
COVER_RADIUS = 13


class MusicPage(QWidget):
    main_page = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        apply_page_style(self, "music_bg.png")

        self.ui = type("MusicUi", (), {})()
        self.process = None
        self.music_index = 0
        self.music_names = []
        self.file_path = os.path.join(BASE_DIR, "music")
        self.cover_path = os.path.join(BASE_DIR, "covers")
        self.ensure_media_dirs()
        self.audio_initialized = False
        self.volume_percent = None
        self.user_stopping = False
        self.player_mode = False
        self.paused = False
        self.player_button_index = 2
        self.duration_seconds = 0
        self.duration_cache = {}
        self.cover_cache = {}
        self.last_status_text = ""
        self.last_progress_range = None
        self.last_progress_value = None
        self.playback_started_at = 0.0
        self.paused_at = None
        self.paused_total = 0.0

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.stack = QStackedWidget()
        self.stack.setObjectName("ModeStack")
        root.addWidget(self.stack)

        self.build_list_page()
        self.build_player_page()
        self.stack.setCurrentWidget(self.list_page)

        self.playback_timer = QTimer(self)
        self.playback_timer.setInterval(500)
        self.playback_timer.timeout.connect(self.check_playback_finished)

        self.refresh_files()

    def build_list_page(self):
        self.list_page = QWidget()
        layout = QVBoxLayout(self.list_page)
        layout.setContentsMargins(12, 14, 12, 12)
        layout.setSpacing(8)

        title_label = QLabel("Music")
        title_label.setObjectName("TitleLabel")
        title_label.setMinimumHeight(24)
        title_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(title_label)

        panel = QFrame()
        panel.setObjectName("ContentPanel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(9, 9, 9, 9)
        panel_layout.setSpacing(7)
        layout.addWidget(panel, 1)

        self.ui.listWidget = QListWidget()
        self.ui.pushButton_volume_down = make_icon_button("", "audio_off.png", 32, 44)
        self.ui.pushButton_start = make_icon_button("", "start.png", 32, 44)
        self.ui.pushButton_volume_up = make_icon_button("", "audio_on.png", 32, 44)
        self.status_label = make_status_label("No track selected")

        button_row = QHBoxLayout()
        button_row.setSpacing(6)
        button_row.addWidget(self.ui.pushButton_volume_down)
        button_row.addWidget(self.ui.pushButton_start)
        button_row.addWidget(self.ui.pushButton_volume_up)

        panel_layout.addWidget(self.ui.listWidget, 1)
        panel_layout.addWidget(self.status_label)
        panel_layout.addLayout(button_row)

        self.ui.pushButton_start.clicked.connect(self.start_selected_track)
        self.ui.pushButton_volume_down.clicked.connect(self.volume_down)
        self.ui.pushButton_volume_up.clicked.connect(self.volume_up)

        self.stack.addWidget(self.list_page)

    def build_player_page(self):
        self.player_page = QWidget()
        self.player_page.setObjectName("PlayerMode")
        self.player_page.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(self.player_page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        self.cover_label = QLabel()
        self.cover_label.setObjectName("CoverLabel")
        self.cover_label.setAttribute(Qt.WA_StyledBackground, True)
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setMinimumHeight(168)
        layout.addWidget(self.cover_label, 1)

        self.player_status_label = make_status_label("Ready")
        self.player_status_label.setObjectName("PlayerStatusLabel")
        self.player_status_label.setAttribute(Qt.WA_StyledBackground, True)
        layout.addWidget(self.player_status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("MusicProgress")
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.player_buttons = [
            make_icon_button("", "audio_off.png", 28, 42),
            make_icon_button("", "prev.png", 28, 42),
            make_icon_button("", "pause.png", 28, 42),
            make_icon_button("", "next.png", 28, 42),
            make_icon_button("", "audio_on.png", 28, 42),
        ]

        button_row = QHBoxLayout()
        button_row.setSpacing(3)
        for button in self.player_buttons:
            button.setObjectName("PlayerButton")
            button.setFixedSize(40, 40)
            button.setIconSize(button.iconSize())
            button_row.addWidget(button)
        layout.addLayout(button_row)

        self.player_buttons[0].clicked.connect(self.volume_down)
        self.player_buttons[1].clicked.connect(self.previous_track)
        self.player_buttons[2].clicked.connect(self.toggle_pause)
        self.player_buttons[3].clicked.connect(self.next_track)
        self.player_buttons[4].clicked.connect(self.volume_up)
        highlight_buttons(self.player_buttons, self.player_button_index)

        self.stack.addWidget(self.player_page)

    def on_enter(self):
        self.ensure_audio_output()
        self.refresh_files()

    def on_leave(self):
        self.music_stop()
        self.exit_player_mode()

    def ensure_media_dirs(self):
        os.makedirs(self.file_path, exist_ok=True)
        os.makedirs(self.cover_path, exist_ok=True)

    def refresh_files(self):
        self.ensure_media_dirs()
        self.music_names = self.find_files(self.file_path, (".mp3", ".wav", ".ogg", ".flac"))
        self.ui.listWidget.clear()
        self.ui.listWidget.addItems(self.music_names)
        if self.music_names:
            self.music_index %= len(self.music_names)
            self.ui.listWidget.setCurrentRow(self.music_index)
            self.update_status()
        else:
            self.music_index = 0
            self.set_status_text("Put music files in /root/v3s_py_project/music")

    def find_files(self, folder_path, suffixes):
        if not os.path.isdir(folder_path):
            return []
        names = []
        for file_name in sorted(os.listdir(folder_path)):
            if file_name.lower().endswith(suffixes):
                names.append(file_name)
        return names

    def current_track_name(self):
        if not self.music_names:
            return ""
        return self.music_names[self.music_index]

    def current_track_path(self):
        return os.path.join(self.file_path, self.current_track_name())

    def set_status_text(self, text):
        if text == self.last_status_text:
            return
        self.last_status_text = text
        self.status_label.setText(text)
        self.player_status_label.setText(text)

    def update_status(self, message=None):
        if message:
            self.set_status_text(message)
            return
        if not self.music_names:
            text = "Put music files in /root/v3s_py_project/music"
            self.set_status_text(text)
            return

        if self.process is not None:
            prefix = "Paused" if self.paused else "Playing"
        else:
            prefix = "Track"
        text = "%s: %s" % (prefix, self.current_track_name())
        if self.volume_percent is not None:
            text = "%s | Vol %d%%" % (text, self.volume_percent)
        self.set_status_text(text)

    def run_amixer(self, args):
        try:
            completed = subprocess.run(
                ["amixer"] + args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=2,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.update_status("amixer failed: %s" % exc)
            return None

        output = (completed.stdout or "") + (completed.stderr or "")
        if completed.returncode != 0:
            self.update_status("Mixer control failed")
            if output.strip():
                print(output.strip())
            return None
        return output

    def extract_volume(self, output):
        matches = re.findall(r"\[(\d+)%\]", output or "")
        if not matches:
            return None
        return int(matches[-1])

    def read_volume(self):
        output = self.run_amixer(["get", MIXER_VOLUME])
        volume = self.extract_volume(output)
        if volume is not None:
            self.volume_percent = volume
        return volume

    def ensure_audio_output(self):
        if self.audio_initialized:
            return True

        self.run_amixer(["set", MIXER_DAC, "100%", "unmute"])
        output = self.run_amixer(["set", MIXER_VOLUME, "%d%%" % DEFAULT_VOLUME, "unmute"])
        if output is None:
            return False

        volume = self.extract_volume(output)
        if volume is None:
            volume = self.read_volume()
        if volume is not None:
            self.volume_percent = volume

        self.audio_initialized = True
        return True

    def change_volume(self, direction):
        if not self.ensure_audio_output():
            return

        step = VOLUME_STEP + ("+" if direction > 0 else "-")
        output = self.run_amixer(["set", MIXER_VOLUME, step, "unmute"])
        if output is None:
            return

        volume = self.extract_volume(output)
        if volume is None:
            volume = self.read_volume()
        if volume is not None:
            self.volume_percent = volume
        self.update_status()

    def volume_down(self):
        self.change_volume(-1)

    def volume_up(self):
        self.change_volume(1)

    def start_selected_track(self):
        self.music_start(enter_player=True)

    def music_start(self, enter_player=False):
        if not self.music_names:
            self.update_status("No audio file")
            return
        if not self.ensure_audio_output():
            return

        if self.process is not None:
            self.stop_process(update_ui=False)

        music_path = self.current_track_path()
        try:
            self.user_stopping = False
            self.paused = False
            self.duration_seconds = self.get_track_duration(music_path)
            self.playback_started_at = time.monotonic()
            self.paused_at = None
            self.paused_total = 0.0
            self.process = subprocess.Popen(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", music_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            self.process = None
            self.update_status("ffplay failed: %s" % exc)
            return

        set_button_icon(self.ui.pushButton_start, "stop.png", 32)
        set_button_icon(self.player_buttons[2], "pause.png", 28)
        self.playback_timer.start()
        self.update_progress()
        self.update_status()
        if enter_player:
            self.enter_player_mode()

    def music_stop(self):
        self.user_stopping = True
        self.stop_process(update_ui=True)
        self.user_stopping = False

    def stop_process(self, update_ui=True):
        self.playback_timer.stop()
        if self.process:
            try:
                if self.process.poll() is None:
                    self.process.terminate()
                    self.process.wait(timeout=2)
                else:
                    self.process.wait(timeout=0.1)
            except subprocess.TimeoutExpired:
                os.kill(self.process.pid, signal.SIGKILL)
            self.process = None

        self.paused = False
        self.paused_at = None
        set_button_icon(self.ui.pushButton_start, "start.png", 32)
        set_button_icon(self.player_buttons[2], "start.png", 28)
        if update_ui:
            self.update_progress()
            self.update_status()

    def toggle_playback(self):
        if self.player_mode:
            self.toggle_pause()
            return
        if self.process:
            self.music_stop()
        else:
            self.start_selected_track()

    def toggle_pause(self):
        if self.process is None:
            self.music_start(enter_player=self.player_mode)
            return
        if self.process.poll() is not None:
            return

        try:
            if self.paused:
                os.kill(self.process.pid, signal.SIGCONT)
                if self.paused_at is not None:
                    self.paused_total += time.monotonic() - self.paused_at
                self.paused_at = None
                self.paused = False
                set_button_icon(self.player_buttons[2], "pause.png", 28)
                self.playback_timer.start()
            else:
                os.kill(self.process.pid, signal.SIGSTOP)
                self.paused_at = time.monotonic()
                self.paused = True
                set_button_icon(self.player_buttons[2], "start.png", 28)
                self.playback_timer.stop()
        except OSError as exc:
            self.update_status("Pause failed: %s" % exc)
            return
        self.update_status()

    def check_playback_finished(self):
        if self.process is None:
            self.playback_timer.stop()
            return

        if not self.paused:
            self.update_progress()

        if self.process.poll() is None:
            return

        try:
            self.process.wait(timeout=0.1)
        except subprocess.TimeoutExpired:
            return
        self.process = None
        self.playback_timer.stop()
        set_button_icon(self.ui.pushButton_start, "start.png", 32)
        set_button_icon(self.player_buttons[2], "start.png", 28)

        if not self.user_stopping:
            self.play_next_track(auto_play=True)

    def play_next_track(self, auto_play=False):
        if not self.music_names:
            return
        if self.process is not None:
            self.stop_process(update_ui=False)
        self.music_index = (self.music_index + 1) % len(self.music_names)
        self.ui.listWidget.setCurrentRow(self.music_index)
        if auto_play:
            self.music_start(enter_player=self.player_mode)
        else:
            self.update_cover()
            self.update_progress()
            self.update_status()

    def play_previous_track(self, auto_play=False):
        if not self.music_names:
            return
        if self.process is not None:
            self.stop_process(update_ui=False)
        self.music_index = (self.music_index - 1) % len(self.music_names)
        self.ui.listWidget.setCurrentRow(self.music_index)
        if auto_play:
            self.music_start(enter_player=self.player_mode)
        else:
            self.update_cover()
            self.update_progress()
            self.update_status()

    def next_track(self):
        self.play_next_track(auto_play=True)

    def previous_track(self):
        self.play_previous_track(auto_play=True)

    def move_selection(self, delta):
        if not self.music_names:
            return
        self.music_index = (self.music_index + delta) % len(self.music_names)
        self.ui.listWidget.setCurrentRow(self.music_index)
        if self.process is not None:
            self.music_stop()
        self.update_status()

    def enter_player_mode(self):
        self.player_mode = True
        self.player_button_index = 2
        self.stack.setCurrentWidget(self.player_page)
        highlight_buttons(self.player_buttons, self.player_button_index)
        self.update_cover()
        self.update_progress()
        self.update_status()

    def exit_player_mode(self):
        self.player_mode = False
        self.stack.setCurrentWidget(self.list_page)
        self.update_status()

    def move_player_focus(self, delta):
        self.player_button_index = (self.player_button_index + delta) % len(self.player_buttons)
        highlight_buttons(self.player_buttons, self.player_button_index)

    def activate_player_button(self):
        self.player_buttons[self.player_button_index].click()

    def cover_file_for_track(self):
        stem = os.path.splitext(self.current_track_name())[0]
        for suffix in COVER_SUFFIXES:
            candidate = os.path.join(self.cover_path, stem + suffix)
            if os.path.exists(candidate):
                return candidate
        return self.default_cover_file()

    def default_cover_file(self):
        for suffix in COVER_SUFFIXES:
            candidate = os.path.join(self.cover_path, DEFAULT_COVER_STEM + suffix)
            if os.path.exists(candidate):
                return candidate
        return asset_path("music.png")

    def update_cover(self):
        pixmap = self.scaled_cover_pixmap(self.cover_file_for_track())
        if pixmap.isNull():
            self.cover_label.setText("No cover")
            return
        self.cover_label.clear()
        self.cover_label.setPixmap(pixmap)

    def scaled_cover_pixmap(self, path):
        width = max(1, self.cover_label.width())
        height = max(1, self.cover_label.height())
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = 0
        cache_key = (path, width, height, mtime)
        cached = self.cover_cache.get(cache_key)
        if cached is not None:
            return cached

        pixmap = QPixmap(path)
        if pixmap.isNull():
            pixmap = QPixmap(self.default_cover_file())
        if pixmap.isNull():
            return pixmap

        scaled = pixmap.scaled(
            width,
            height,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        scaled = self.rounded_pixmap(scaled)
        if len(self.cover_cache) >= MAX_COVER_CACHE:
            self.cover_cache.pop(next(iter(self.cover_cache)))
        self.cover_cache[cache_key] = scaled
        return scaled

    def rounded_pixmap(self, pixmap):
        if pixmap.isNull():
            return pixmap

        rounded = QPixmap(pixmap.size())
        rounded.fill(Qt.transparent)

        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(
            0,
            0,
            pixmap.width(),
            pixmap.height(),
            COVER_RADIUS,
            COVER_RADIUS,
        )
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return rounded

    def get_track_duration(self, music_path):
        cached = self.duration_cache.get(music_path)
        if cached is not None:
            return cached

        duration = 0
        try:
            completed = subprocess.run(
                ["ffmpeg", "-hide_banner", "-i", music_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=3,
            )
            output = (completed.stdout or "") + (completed.stderr or "")
            match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", output)
            if match:
                hours = int(match.group(1))
                minutes = int(match.group(2))
                seconds = float(match.group(3))
                duration = int(hours * 3600 + minutes * 60 + seconds)
        except (OSError, subprocess.TimeoutExpired):
            duration = 0

        self.duration_cache[music_path] = max(0, duration)
        return self.duration_cache[music_path]

    def current_elapsed_seconds(self):
        if self.process is None or self.playback_started_at <= 0:
            return 0
        end_time = self.paused_at if self.paused and self.paused_at is not None else time.monotonic()
        return max(0, int(end_time - self.playback_started_at - self.paused_total))

    def update_progress(self):
        elapsed = self.current_elapsed_seconds()
        if self.duration_seconds > 0:
            self.set_progress(0, self.duration_seconds, min(elapsed, self.duration_seconds))
        elif self.process is not None:
            self.set_progress(0, 100, elapsed % 100)
        else:
            self.set_progress(0, 100, 0)

    def set_progress(self, minimum, maximum, value):
        progress_range = (minimum, maximum)
        if progress_range != self.last_progress_range:
            self.progress_bar.setRange(minimum, maximum)
            self.last_progress_range = progress_range
            self.last_progress_value = None
        if value != self.last_progress_value:
            self.progress_bar.setValue(value)
            self.last_progress_value = value

    def handle_key(self, key):
        if self.player_mode:
            if key == "prev":
                self.move_player_focus(-1)
            elif key == "next":
                self.move_player_focus(1)
            elif key == "enter":
                self.activate_player_button()
            elif key == "home":
                self.exit_player_mode()
            return

        if key == "prev":
            self.move_selection(-1)
        elif key == "next":
            self.move_selection(1)
        elif key == "enter":
            self.start_selected_track()
        elif key == "home":
            self.main_page.emit()
