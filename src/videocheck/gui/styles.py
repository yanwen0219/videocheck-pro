"""
VideoCheck Pro - GUI 样式表
现代深色主题
"""

DARK_STYLE = """
QMainWindow {
    background-color: #1a1a2e;
    color: #e0e0e0;
}
QLabel {
    color: #e0e0e0;
    font-size: 13px;
}
QPushButton {
    background-color: #2a5a8c;
    color: white;
    border: none;
    padding: 10px 24px;
    border-radius: 6px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #3a7abc;
}
QPushButton:pressed {
    background-color: #1a4a7c;
}
QPushButton:disabled {
    background-color: #444466;
    color: #888888;
}
QProgressBar {
    border: 1px solid #3a3a5c;
    border-radius: 6px;
    text-align: center;
    color: white;
    font-size: 12px;
    background-color: #2a2a4a;
    height: 24px;
}
QProgressBar::chunk {
    background-color: #2a8c5a;
    border-radius: 5px;
}
QTextEdit, QPlainTextEdit {
    background-color: #12121e;
    color: #a0e0a0;
    border: 1px solid #3a3a5c;
    border-radius: 4px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
}
QGroupBox {
    color: #e0e0e0;
    font-size: 14px;
    font-weight: bold;
    border: 1px solid #3a3a5c;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 16px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}
QScrollBar:vertical {
    background: #1a1a2e;
    width: 10px;
}
QScrollBar::handle:vertical {
    background: #3a3a5c;
    border-radius: 5px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QSplitter::handle {
    background: #3a3a5c;
    height: 2px;
}
"""
