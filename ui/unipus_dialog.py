"""
Unipus 账户配置对话框 — 四标签页 + 取消/确定/应用

演进历史：
  1. 最初设计：要求用户手动从浏览器 F12 → Cookies 面板逐个复制 6 个 Cookie 值
     （SSOExpireTime、jwt、Y1vJ4IdorMglXdNk、AFsyuFERGolRTTwfegrggT、iWSsiD、
     sajssdk_2015_cross_new_user），小白用户极易漏掉或格式错误。
  
  2. 发现 jwt 非必需：经实测，仅用 5 个 Cookie（不含 jwt）即可正常调用所有 API。
     jwt 是 HttpOnly JWT Token，SSO 跳转后 iWrite 用自有 Session 机制验证，
     不再依赖 jwt。于是去掉 jwt，减少为 5 个字段。
  
  3. 新增"一键获取"标签页：编写 JS 代码，在浏览器 Console 中从 document.cookie
     自动读取所有可见 Cookie + 页面隐藏的 userId，通过 textarea 方式复制到剪贴板。
     
     遇到的问题及解决：
       a. document.cookie 读不到 HttpOnly 的 jwt → 实测后确认 jwt 不需要
       b. navigator.clipboard.writeText 报 NotAllowedError（Console 窗口未聚焦）
          → 改用 textarea + execCommand('copy') 兼容方案
       c. iWSsiD 在 document.cookie 中已有双引号，代码又加了一遍导致双重引号
          → 先 strip 掉引号再重新包裹

最终流程：用户只需 3 步 — ①复制代码 → ②浏览器Console粘贴回车 → ③回来粘贴结果

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import json
import os
import requests

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QTextEdit, QLineEdit, QPushButton, QFormLayout,
    QGroupBox, QTabWidget, QWidget, QMessageBox,
    QTextBrowser, QApplication
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

COOKIE_KEYS = [
    ("SSOExpireTime", "SSOExpireTime"),
    ("Y1vJ4IdorMglXdNk", "Y1vJ4IdorMglXdNk"),
    ("AFsyuFERGolRTTwfegrggT", "AFsyuFERGolRTTwfegrggT"),
    ("iWSsiD", 'iWSsiD'),
    ("sajssdk_2015_cross_new_user", "sajssdk_2015_cross_new_user"),
]


class UnipusDialog(QDialog):
    def __init__(self, parent, cookie: str = "", user_id: int = 0,
                 on_apply=None):
        super().__init__(parent)
        self.setWindowTitle("Unipus 账户配置")
        self.resize(640, 520)
        self.setModal(True)

        self._original_cookie = cookie
        self._original_user_id = str(user_id) if user_id else ""
        self._on_apply = on_apply

        self._build_ui()
        self._sync_to_tab1(cookie)
        self._fill_tab2()
        self._fill_tab3()

    # ======================== UI ========================

    def _build_ui(self):
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._build_tab0()  # 一键获取
        self._build_tab1()  # 粘贴完整 Cookie
        self._build_tab2()  # 分字段输入
        self._build_tab3()  # 账号密码登录（预留）

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton("确定")
        self.btn_ok.clicked.connect(self._on_ok)
        btn_layout.addWidget(self.btn_ok)

        self.btn_apply = QPushButton("应用")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_apply.setStyleSheet("QPushButton { font-weight: bold; }")
        btn_layout.addWidget(self.btn_apply)

        layout.addLayout(btn_layout)

    # ======================== Tab 0: 一键获取 ========================

    def _build_tab0(self):
        w = QWidget()
        l = QVBoxLayout(w)

        hint = QLabel(
            "登录 iWrite 后，按 F12 打开控制台，粘贴下方代码并回车。<br>"
            "Cookie 和 userId 会自动复制到剪贴板。"
        )
        hint.setWordWrap(True)
        l.addWidget(hint)

        # JS snippet
        js_code = (
            "(() => {\n"
            "  let cookies = document.cookie.split(';').map(s => s.trim()).filter(Boolean);\n"
            "  let pairs = {};\n"
            "  cookies.forEach(s => { let eq = s.indexOf('='); pairs[s.slice(0, eq)] = s.slice(eq + 1); });\n\n"
            "  let wsid = (pairs.iWSsiD || '').replace(/^\"/, '').replace(/\"$/, '');\n\n"
            "  let parts = [];\n"
            "  if (pairs.SSOExpireTime) parts.push('SSOExpireTime=' + pairs.SSOExpireTime);\n"
            "  if (pairs.Y1vJ4IdorMglXdNk) parts.push('Y1vJ4IdorMglXdNk=' + pairs.Y1vJ4IdorMglXdNk);\n"
            "  if (pairs.AFsyuFERGolRTTwfegrggT) parts.push('AFsyuFERGolRTTwfegrggT=' + pairs.AFsyuFERGolRTTwfegrggT);\n"
            "  if (wsid) parts.push('iWSsiD=\"' + wsid + '\"');\n"
            "  if (pairs.sajssdk_2015_cross_new_user) parts.push('sajssdk_2015_cross_new_user=' + pairs.sajssdk_2015_cross_new_user);\n\n"
            "  let uid = document.getElementById('userId')?.value \n"
            "    || document.querySelector('[name=userId]')?.value\n"
            "    || (() => { let m = /userId=(\\d+)/.exec(location.href); return m ? m[1] : ''; })();\n\n"
            "  let out = JSON.stringify({cookie: parts.join('; '), userId: uid}, null, 2);\n"
            "  console.log('\\n=== Cookie + userId (已复制) ===');\n"
            "  console.log(out);\n\n"
            "  let ta = document.createElement('textarea');\n"
            "  ta.value = out; ta.style.position = 'fixed'; ta.style.left = '-9999px';\n"
            "  document.body.appendChild(ta); ta.select();\n"
            "  document.execCommand('copy'); document.body.removeChild(ta);\n"
            "  alert('已复制！');\n"
            "})();"
        )

        code_box = QTextEdit()
        code_box.setFont(QFont("Consolas", 9))
        code_box.setPlainText(js_code)
        code_box.setReadOnly(True)
        code_box.setMaximumHeight(220)
        code_box.setStyleSheet("""
            QTextEdit {
                background: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #444;
                border-radius: 4px;
                padding: 4px;
            }
        """)
        l.addWidget(code_box)

        btn_row = QHBoxLayout()
        self.btn_copy_js = QPushButton("复制代码到剪贴板")
        self.btn_copy_js.clicked.connect(lambda: self._copy_js(js_code))
        btn_row.addWidget(self.btn_copy_js)

        self.btn_paste_result = QPushButton("粘贴结果")
        self.btn_paste_result.clicked.connect(self._paste_json_result)
        btn_row.addWidget(self.btn_paste_result)
        l.addLayout(btn_row)

        hint2 = QLabel(
            "步骤：① 点「复制代码」→ ② 到浏览器 F12 Console 粘贴回车 →<br>"
            "③ 回来点「粘贴结果」→ ④ 点右下角「应用」验证"
        )
        hint2.setStyleSheet("color: #888; font-size: 11px;")
        hint2.setWordWrap(True)
        l.addWidget(hint2)

        l.addStretch()
        self.tabs.addTab(w, "一键获取")

    def _copy_js(self, code: str):
        QApplication.clipboard().setText(code)
        QMessageBox.information(
            self, "已复制",
            "代码已复制到剪贴板！\n\n"
            "步骤：\n"
            "1. 打开 iWrite 页面 (已登录)\n"
            "2. F12 → Console → 粘贴代码回车\n"
            "3. 浏览器弹窗「已复制」\n"
            "4. 回到程序点「粘贴结果」\n"
            "5. 点「应用」验证"
        )

    def _paste_json_result(self):
        """从剪贴板读取 JSON 并填入配置"""
        try:
            text = QApplication.clipboard().text().strip()
            data = json.loads(text)
            cookie = data.get("cookie", "")
            userid = data.get("userId", "")
            if cookie:
                self._sync_to_tab1(cookie)
                self.tab2_userid.setText(str(userid))
                self.tab1_userid.setText(str(userid))
                # switch to tab1 to show result
                self.tabs.setCurrentIndex(1)
                QMessageBox.information(self, "成功", "Cookie 已填入，请点击「应用」验证。")
            else:
                QMessageBox.warning(self, "失败", "剪贴板内容格式不正确，请重新执行浏览器端的脚本。")
        except Exception:
            QMessageBox.warning(
                self, "失败",
                "无法解析剪贴板内容。\n请确保已执行浏览器端脚本（会有弹窗提示「已复制」）。"
            )

    # ======================== Tab 1: Paste ========================

    def _build_tab1(self):
        w = QWidget()
        l = QVBoxLayout(w)

        hint = QLabel(
            "从浏览器 F12 → Application → Cookies 中，"
            "将 6 个 Cookie 按 k=v; k=v; ... 格式拼接后粘贴到下方"
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        l.addWidget(hint)

        grp = QGroupBox("完整 Cookie 字符串")
        gl = QVBoxLayout(grp)
        self.tab1_cookie = QTextEdit()
        self.tab1_cookie.setPlaceholderText(
            'SSOExpireTime=1782480407; jwt=eyJ...; Y1vJ4IdorMglXdNk=...; '
            'AFsyuFERGolRTTwfegrggT=...; iWSsiD="..."; sajssdk_2015_cross_new_user=1'
        )
        self.tab1_cookie.setMinimumHeight(120)
        self.tab1_cookie.textChanged.connect(self._on_tab1_changed)
        gl.addWidget(self.tab1_cookie)
        l.addWidget(grp)

        grp2 = QGroupBox("用户 ID")
        gl2 = QFormLayout(grp2)
        self.tab1_userid = QLineEdit()
        self.tab1_userid.setPlaceholderText("如: 12345678900")
        gl2.addRow("userId:", self.tab1_userid)
        l.addWidget(grp2)

        l.addStretch()
        self.tabs.addTab(w, "粘贴 Cookie")

    def _sync_to_tab1(self, cookie_str: str):
        self.tab1_cookie.blockSignals(True)
        self.tab1_cookie.setPlainText(cookie_str)
        self.tab1_cookie.blockSignals(False)

    def _on_tab1_changed(self):
        raw = self.tab1_cookie.toPlainText().strip()
        self._parse_and_fill_tab2(raw)

    # ======================== Tab 2: Fields ========================

    def _build_tab2(self):
        w = QWidget()
        l = QVBoxLayout(w)

        hint = QLabel("分别填入各个 Cookie 的值（程序会自动拼接），避免格式错误")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        l.addWidget(hint)

        grp = QGroupBox("Cookie 字段")
        gl = QFormLayout(grp)
        self.tab2_inputs = {}
        for key, name in COOKIE_KEYS:
            inp = QLineEdit()
            inp.setPlaceholderText(f"{name}=...")
            inp.textChanged.connect(self._on_tab2_changed)
            self.tab2_inputs[key] = inp
            gl.addRow(f"{name}:", inp)
        l.addWidget(grp)

        grp2 = QGroupBox("用户 ID")
        gl2 = QFormLayout(grp2)
        self.tab2_userid = QLineEdit()
        self.tab2_userid.setPlaceholderText("如: 12345678900")
        gl2.addRow("userId:", self.tab2_userid)
        l.addWidget(grp2)

        l.addStretch()
        self.tabs.addTab(w, "分字段输入")

    def _parse_and_fill_tab2(self, raw: str):
        pairs = {}
        for part in raw.split(";"):
            part = part.strip()
            if "=" not in part:
                continue
            k, v = part.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"')
            pairs[k] = v

        for key, name in COOKIE_KEYS:
            inp = self.tab2_inputs.get(key)
            if inp:
                inp.blockSignals(True)
                inp.setText(pairs.get(key, ""))
                inp.blockSignals(False)

    def _fill_tab2(self):
        self._parse_and_fill_tab2(self._original_cookie)
        self.tab2_userid.setText(self._original_user_id)

    def _on_tab2_changed(self):
        parts = []
        for key, name in COOKIE_KEYS:
            val = self.tab2_inputs[key].text().strip()
            if val:
                if key == "iWSsiD":
                    if not (val.startswith('"') and val.endswith('"')):
                        val = f'"{val}"'
                parts.append(f"{key}={val}")
        assembled = "; ".join(parts)
        self._sync_to_tab1(assembled)
        self.tab1_userid.setText(self.tab2_userid.text())

    # ======================== Tab 3: Login (Placeholder) ========================

    def _build_tab3(self):
        w = QWidget()
        l = QVBoxLayout(w)

        hint = QLabel("直接使用账号密码登录（功能开发中，暂不可用）")
        hint.setStyleSheet("color: #999; font-size: 11px;")
        l.addWidget(hint)

        grp = QGroupBox("账号密码登录（开发中）")
        gl = QFormLayout(grp)

        self.tab3_username = QLineEdit()
        self.tab3_username.setPlaceholderText("手机号")
        self.tab3_username.setEnabled(False)
        gl.addRow("账号:", self.tab3_username)

        self.tab3_password = QLineEdit()
        self.tab3_password.setPlaceholderText("密码")
        self.tab3_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.tab3_password.setEnabled(False)
        gl.addRow("密码:", self.tab3_password)

        l.addWidget(grp)
        l.addStretch()
        self.tabs.addTab(w, "账号登录")

    def _fill_tab3(self):
        self.tab3_username.setText("")
        self.tab3_password.setText("")

    # ======================== Collect ========================

    def _collect_cookie(self) -> str:
        return self.tab1_cookie.toPlainText().strip()

    def _collect_userid(self) -> str:
        return self.tab1_userid.text().strip()

    # ======================== Buttons ========================

    def _on_ok(self):
        cookie = self._collect_cookie()
        userid = self._collect_userid()
        if not cookie:
            QMessageBox.warning(self, "提示", "Cookie 不能为空")
            return
        if not userid:
            QMessageBox.warning(self, "提示", "userId 不能为空")
            return
        self._save_config(cookie, userid)
        self.accept()

    def _on_apply(self):
        cookie = self._collect_cookie()
        userid = self._collect_userid()
        if not cookie:
            QMessageBox.warning(self, "提示", "Cookie 不能为空")
            return
        if not userid:
            QMessageBox.warning(self, "提示", "userId 不能为空")
            return

        self._save_config(cookie, userid)
        # 回调给 main_window 做验证 + 弹窗
        if self._on_apply:
            self._on_apply()
        self.accept()

    def _save_config(self, cookie: str, userid: str):
        """保存 Cookie 和 userId 到 config.json，不关闭对话框"""
        base_dir = self.parent().base_dir
        config_path = os.path.join(base_dir, "config", "config.json")
        with open(config_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        cfg["cookie"] = cookie
        cfg["userId"] = int(userid)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
