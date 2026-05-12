from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
)

from ui_assets import apply_page_style, set_button_icon, set_selected


SCREEN_WIDTH = 240
SCREEN_HEIGHT = 320


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        child_layout = item.layout()
        if widget is not None:
            widget.deleteLater()
        elif child_layout is not None:
            clear_layout(child_layout)


def make_icon_button(text, icon_name, icon_size=32, min_height=52):
    button = QPushButton(text)
    button.setObjectName("ActionButton")
    button.setFocusPolicy(Qt.NoFocus)
    button.setMinimumHeight(min_height)
    button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    set_button_icon(button, icon_name, icon_size)
    return button


def make_tile_button(text, icon_name, icon_size=30, min_height=66):
    button = QToolButton()
    button.setObjectName("TileButton")
    button.setText(text)
    button.setFocusPolicy(Qt.NoFocus)
    button.setMinimumHeight(min_height)
    button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
    set_button_icon(button, icon_name, icon_size)
    return button


def build_page(widget, background_name, title, subtitle=""):
    apply_page_style(widget, background_name)

    root = QVBoxLayout(widget)
    root.setContentsMargins(12, 14, 12, 12)
    root.setSpacing(8)

    title_label = QLabel(title)
    title_label.setObjectName("TitleLabel")
    title_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    title_label.setMinimumHeight(24)
    root.addWidget(title_label)

    if subtitle:
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("SubtitleLabel")
        subtitle_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        subtitle_label.setMinimumHeight(14)
        root.addWidget(subtitle_label)

    panel = QFrame()
    panel.setObjectName("ContentPanel")
    panel_layout = QVBoxLayout(panel)
    panel_layout.setContentsMargins(9, 9, 9, 9)
    panel_layout.setSpacing(7)
    root.addWidget(panel, 1)

    return panel_layout, None


def build_grid_buttons(panel_layout, items):
    grid = QGridLayout()
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setSpacing(8)
    buttons = []
    for index, (text, icon_name) in enumerate(items):
        button = make_tile_button(text, icon_name, 28, 68)
        row = index // 2
        col = index % 2
        grid.addWidget(button, row, col)
        buttons.append(button)
    panel_layout.addLayout(grid)
    return buttons


def highlight_buttons(buttons, current_index):
    for index, button in enumerate(buttons):
        set_selected(button, index == current_index)


def make_status_label(text="Ready"):
    label = QLabel(text)
    label.setObjectName("StatusLabel")
    label.setAlignment(Qt.AlignCenter)
    label.setMinimumHeight(28)
    return label
