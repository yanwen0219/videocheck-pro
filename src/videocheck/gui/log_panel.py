"""
VideoCheck Pro - ??????
"""

from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor


class LogPanel(QPlainTextEdit):
    """实时日志显示面板"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(1000)
        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #0a0a14;
                color: #88cc88;
            }
        """)

    def append_log(self, message: str):
        """追加日志消息"""
        self.appendPlainText(message)
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.setTextCursor(cursor)

    def clear_log(self):
        self.clear()
