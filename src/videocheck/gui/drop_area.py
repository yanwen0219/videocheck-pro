"""
VideoCheck Pro - 拖拽上传区域组件
"""

from pathlib import Path
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent


class DropArea(QWidget):
    """拖拽上传区域"""
    file_dropped = Signal(str)

    SUPPORTED_FORMATS = {".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".mpeg", ".m4v", ".mpg"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._setup_ui()

    def _setup_ui(self):
        self.setMinimumHeight(220)
        self.setMaximumHeight(280)
        self.setStyleSheet("""
            DropArea {
                border: 2px dashed #3a3a5c;
                border-radius: 12px;
                background-color: #12122a;
            }
            DropArea:hover {
                border-color: #2a8ac8;
                background-color: #161638;
            }
            QLabel {
                color: #8888aa;
                font-size: 16px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setText("(\\u25b2)")
        self.icon_label.setStyleSheet("font-size: 48px; color: #3a3a6c;")
        layout.addWidget(self.icon_label)

        self.text_label = QLabel("拖拽视频文件到此处\\n支持 MP4, MOV, AVI, MKV, FLV, WMV, MPEG, M4V")
        self.text_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.text_label)

        self.file_label = QLabel("")
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setStyleSheet("color: #2a8ac8; font-size: 14px;")
        layout.addWidget(self.file_label)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in self.SUPPORTED_FORMATS:
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            ext = Path(file_path).suffix.lower()
            if ext in self.SUPPORTED_FORMATS:
                self.set_file_info(file_path)
                self.file_dropped.emit(file_path)
                return

    def set_file_info(self, file_path: str):
        p = Path(file_path)
        size = p.stat().st_size
        size_str = f"{size / (1024*1024):.1f} MB" if size > 1024*1024 else f"{size / 1024:.1f} KB"
        self.file_label.setText(f"\\u2713 {p.name} ({size_str})")
        self.text_label.setText("点击 \"开始检测\" 进行分析")
        self.icon_label.setText("(\\u2713)")
        self.icon_label.setStyleSheet("font-size: 48px; color: #2a8c5a;")

    def reset(self):
        self.file_label.setText("")
        self.text_label.setText("拖拽视频文件到此处\\n支持 MP4, MOV, AVI, MKV, FLV, WMV, MPEG, M4V")
        self.icon_label.setText("(\\u25b2)")
        self.icon_label.setStyleSheet("font-size: 48px; color: #3a3a6c;")
