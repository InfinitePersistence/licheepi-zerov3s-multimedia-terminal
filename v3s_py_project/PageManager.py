from PyQt5.QtWidgets import QStackedWidget, QVBoxLayout

from Cmera_page import CameraPage
from Music_page import MusicPage
from MyMain_page import MyMainPage
from Video_page import VideoPage
from key_scan import KeyMonitor
from picture_page import PicturePage


class PageManager:
    def __init__(self, parent):
        self.parent = parent
        self.key_monitor = KeyMonitor()
        self.stack = QStackedWidget(parent)

        layout = QVBoxLayout(parent)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        self.current_page = None
        self.mymain_page = None
        self.music_page = None
        self.video_page = None
        self.camera_page = None
        self.picture_page = None

    def dispatch_key(self, key):
        page = self.current_page
        if page is not None and hasattr(page, "handle_key"):
            page.handle_key(key)

    def _show_page(self, page):
        if self.current_page is page:
            self.key_monitor.start(page.handle_key)
            return

        if self.current_page is not None and hasattr(self.current_page, "on_leave"):
            self.current_page.on_leave()

        if self.stack.indexOf(page) < 0:
            self.stack.addWidget(page)

        self.current_page = page
        self.stack.setCurrentWidget(page)
        if hasattr(page, "on_enter"):
            page.on_enter()
        self.key_monitor.start(page.handle_key)

    def show_mymain_page(self):
        if self.mymain_page is None:
            self.mymain_page = MyMainPage()
            self.mymain_page.music_enter.connect(self.show_music_page)
            self.mymain_page.video_enter.connect(self.show_video_page)
            self.mymain_page.camera_enter.connect(self.show_camera_page)
            self.mymain_page.picture_enter.connect(self.show_picture_page)
        self._show_page(self.mymain_page)

    def show_music_page(self):
        if self.music_page is None:
            self.music_page = MusicPage()
            self.music_page.main_page.connect(self.show_mymain_page)
        self._show_page(self.music_page)

    def show_video_page(self):
        if self.video_page is None:
            self.video_page = VideoPage()
            self.video_page.main_page.connect(self.show_mymain_page)
        self._show_page(self.video_page)

    def show_camera_page(self):
        if self.camera_page is None:
            self.camera_page = CameraPage()
            self.camera_page.main_page.connect(self.show_mymain_page)
            self.camera_page.gallery_page.connect(self.show_picture_page)
        self._show_page(self.camera_page)

    def show_picture_page(self):
        if self.picture_page is None:
            self.picture_page = PicturePage()
            self.picture_page.main_page.connect(self.show_mymain_page)
        self._show_page(self.picture_page)
