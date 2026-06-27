"""
终端输出重定向 → 将 stdout/stderr 转发到 QTextEdit

实现原理：
  1. install() 替换 sys.stdout / sys.stderr 为 TerminalHandler 实例
  2. 重写的 write() 方法通过 pyqtSignal 安全地跨线程更新 GUI
  3. 同时保留原始 stdout/stderr，确保不影响其他组件

为什么不用 QProcess：
  GUI 内的 print() 和日志输出自动同步到终端，无需 QProcess 管道。
  适用于单进程 PyQt 程序的日志展示场景。

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import sys
from PyQt6.QtCore import QObject, pyqtSignal


class TerminalHandler(QObject):
    """将 stdout/stderr 重定向到 QTextEdit"""
    text_written = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._stdout = sys.stdout
        self._stderr = sys.stderr

    def write(self, text: str):
        # 空行不发送（避免终端空白抖动）
        if text.strip():
            self.text_written.emit(text)
        self._stdout.write(text)

    def flush(self):
        self._stdout.flush()

    def install(self):
        """接管 stdout/stderr"""
        sys.stdout = self
        sys.stderr = self

    def restore(self):
        """恢复原始 stdout/stderr"""
        sys.stdout = self._stdout
        sys.stderr = self._stderr
