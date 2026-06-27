"""
AutoiWrite - iWrite 自动写作工具

PyQt6 GUI 入口，负责创建窗口和启动事件循环。
不包含业务逻辑，所有功能由 ui/ 和 api/ 模块提供。

Developer: Zhovice
Contact: zhovices@outlook.com
Date: 2026-06-26
"""
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Fusion 样式在 Windows/Linux/macOS 上表现一致
    app.setStyle("Fusion")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
