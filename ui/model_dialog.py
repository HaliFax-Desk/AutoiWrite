"""
模型账户配置对话框 — DeepSeek API Key 输入

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QGroupBox, QDialogButtonBox, QLabel
)


class ModelDialog(QDialog):
    """DeepSeek API Key 配置对话框"""
    def __init__(self, parent, api_key: str = ""):
        super().__init__(parent)
        self.setWindowTitle("模型账户配置")
        self.resize(450, 150)
        self.setModal(True)

        layout = QVBoxLayout(self)

        hint = QLabel(
            "输入 DeepSeek API Key，获取地址: "
            "<a href='https://platform.deepseek.com/api_keys'>platform.deepseek.com/api_keys</a>"
        )
        hint.setOpenExternalLinks(True)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        group = QGroupBox("DeepSeek API Key")
        form = QFormLayout(group)
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("sk-...")
        self.key_input.setText(api_key)
        form.addRow("API Key:", self.key_input)
        layout.addWidget(group)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)
