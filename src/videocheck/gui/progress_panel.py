"""
VideoCheck Pro - ??????
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class ProgressPanel(QWidget):
    """显示检测进度的面板"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        self.status_label = QLabel("等待开始检测...")
        self.status_label.setStyleSheet("font-size: 14px; color: #a0a0c0;")
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        self.module_label = QLabel("")
        self.module_label.setStyleSheet("font-size: 11px; color: #8888aa;")
        layout.addWidget(self.module_label)

    def update_progress(self, value: int, status: str = "", module: str = ""):
        self.progress_bar.setValue(value)
        if status:
            self.status_label.setText(status)
        if module:
            self.module_label.setText(f"当前模块: {module}")

    def reset(self):
        self.progress_bar.setValue(0)
        self.status_label.setText("等待开始检测...")
        self.module_label.setText("")

    def complete(self, score: float):
        self.progress_bar.setValue(100)
        self.status_label.setText(f"\\u2713 检测完成！真实性评分: {score:.2f}%")
        self.module_label.setText("")
