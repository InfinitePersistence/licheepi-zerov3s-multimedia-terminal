import os

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QIcon


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PICTURE_DIR = os.path.join(BASE_DIR, "picture")


def asset_path(name):
    return os.path.join(PICTURE_DIR, name)


def stylesheet_url(name):
    return asset_path(name).replace("\\", "/")


def icon(name):
    return QIcon(asset_path(name))


def set_button_icon(button, name, size=34):
    button.setIcon(icon(name))
    button.setIconSize(QSize(size, size))


def repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def set_selected(widget, selected):
    widget.setProperty("selected", bool(selected))
    repolish(widget)


def apply_page_style(widget, background_name):
    widget.setObjectName("PageRoot")
    widget.setAttribute(Qt.WA_StyledBackground, True)
    widget.setStyleSheet(
        """
        QWidget#PageRoot {
            background-color: #080d14;
            background-image: url("%s");
            background-repeat: no-repeat;
            background-position: center;
            background-attachment: fixed;
            border: none;
        }
        QWidget#PlayerMode {
            background-color: #080d14;
            border: none;
        }
        QLabel#TitleLabel {
            color: #ffffff;
            background: transparent;
            font-size: 18px;
            font-weight: 700;
            padding-left: 8px;
        }
        QLabel#SubtitleLabel {
            color: rgba(255, 255, 255, 210);
            background: transparent;
            font-size: 11px;
            padding-left: 8px;
        }
        QLabel#StatusLabel {
            color: #dce8ee;
            background-color: rgba(10, 18, 25, 205);
            border: 1px solid rgba(104, 130, 145, 135);
            border-radius: 10px;
            padding: 5px 8px;
            font-size: 12px;
        }
        QLabel#PlayerStatusLabel {
            color: #dce8ee;
            background-color: #050b11;
            border: 1px solid #496274;
            border-radius: 8px;
            padding: 4px 6px;
            font-size: 12px;
        }
        QFrame#ContentPanel {
            background-color: rgba(13, 22, 31, 190);
            border: 1px solid rgba(86, 113, 130, 145);
            border-radius: 14px;
        }
        QListWidget {
            background-color: rgba(8, 15, 22, 210);
            color: #dce8ee;
            border: 1px solid rgba(83, 111, 128, 155);
            border-radius: 11px;
            padding: 5px;
            font-size: 13px;
            outline: 0;
        }
        QListWidget::item {
            min-height: 27px;
            padding: 3px 7px;
            border-radius: 7px;
        }
        QListWidget::item:selected {
            color: #ffffff;
            background-color: #17a398;
        }
        QPushButton,
        QToolButton {
            background-color: rgba(22, 34, 46, 225);
            color: #e8f1f4;
            border: 1px solid rgba(95, 123, 142, 170);
            border-radius: 13px;
            padding: 5px 7px;
            font-size: 13px;
            font-weight: 600;
            outline: 0;
        }
        QPushButton[selected="true"],
        QToolButton[selected="true"] {
            background-color: #17a398;
            color: #ffffff;
            border: 2px solid rgba(230, 255, 250, 230);
        }
        QPushButton:pressed,
        QToolButton:pressed {
            background-color: #2f77c4;
            color: #ffffff;
        }
        QToolButton#TileButton {
            padding: 6px 4px 5px 4px;
            font-size: 12px;
        }
        QPushButton#ActionButton {
            min-width: 42px;
        }
        QPushButton#PlayerButton {
            background-color: #16222e;
            min-width: 40px;
            max-width: 40px;
            min-height: 40px;
            max-height: 40px;
            padding: 0;
            border-radius: 10px;
        }
        QPushButton#PlayerButton[selected="true"] {
            background-color: #17a398;
            border: 2px solid #e6fffa;
        }
        QPushButton#PlayerButton:pressed {
            background-color: #2f77c4;
        }
        QLabel#PreviewLabel {
            color: #b7c9d2;
            background-color: rgba(5, 11, 17, 215);
            border: 1px solid rgba(113, 141, 158, 120);
            border-radius: 13px;
            font-size: 13px;
        }
        QLabel#CoverLabel {
            color: #dce8ee;
            background-color: #050b11;
            border: 1px solid #496274;
            border-radius: 13px;
            font-size: 13px;
        }
        QProgressBar#MusicProgress {
            background-color: #050b11;
            border: 1px solid #496274;
            border-radius: 6px;
            min-height: 10px;
            max-height: 10px;
        }
        QProgressBar#MusicProgress::chunk {
            background-color: #17a398;
            border-radius: 5px;
        }
        """
        % stylesheet_url(background_name)
    )
