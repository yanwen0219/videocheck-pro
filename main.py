"""
VideoCheck Pro - 主入口
专业数字视频真实性鉴定系统
"""

import sys
import os
from pathlib import Path

# 确保项目根目录在 sys.path 中
project_root = Path(__file__).parent
src_dir = project_root / "src"
sys.path.insert(0, str(src_dir))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from videocheck.utils.logger import setup_logger
from videocheck.gui.main_window import MainWindow


def main():
    # 初始化日志
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = setup_logger(
        name="VideoCheck",
        log_file=str(log_dir / "videocheck.log"),
        level="INFO"
    )
    logger.info("=" * 60)
    logger.info("VideoCheck Pro 启动")
    logger.info(f"工作目录: {project_root}")

    # 启动 GUI
    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei", 10))
    app.setOrganizationName("VideoCheck")
    app.setApplicationName("VideoCheck Pro")

    window = MainWindow()
    window.show()

    logger.info("GUI 已加载，等待用户操作")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
