"""
日志模块 — 控制台 + GUI 终端同步输出

通过 logging.StreamHandler 输出到 stdout，再由 TerminalHandler 转发到 QTextEdit。
格式：[HH:MM:SS][模块名] 日志内容

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import logging
import os


class Log:
    """简单日志封装，创建带时间戳和名称前缀的 logger"""
    def __init__(self, name):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter(
                '[%(asctime)s][%(name)s] %(message)s',
                datefmt='%H:%M:%S'
            ))
            self.logger.addHandler(handler)
