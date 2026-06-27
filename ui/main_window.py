"""
主窗口 - 菜单栏（账户/任务/关于）+ 左右面板（控制/终端）

功能架构：
  菜单栏：
    账户 → Unipus账户（四标签配置对话框）| 模型账户（DeepSeek Key）
    任务 → 班级信息 | 当前状态 | 所有作业
    关于 → AutoiWrite 版本信息
  
  左侧面板（50%）：
    按钮行：开始任务 | 中止任务 | 查询状态
    输入作业：URL 输入框 + 提交作业按钮（支持手动链接或"所有作业"点选）
  
  右侧面板（50%）：暗色终端实时显示日志

认证管理：
  启动时 _auto_verify() 验证一次 Cookie，成功后 _verified = True。
  后续所有操作通过 _ensure_ready() 检查，仅在 session 丢失时重新验证，
  避免每次操作都弹验证窗口。

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import os
import json
import re
import threading
import requests

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QMenuBar, QMenu, QMessageBox,
    QLabel, QLineEdit, QGroupBox, QDialog, QFormLayout,
    QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, QMetaObject, Q_ARG
from PyQt6.QtGui import QFont

from log.log import Log
from publicInfo.publicInfo import PublicInfo
from api.login import init_session
from api.basic_api import get_user_info, get_my_class, get_stat, pull_task_list
from api.main_api import load_task, save_task, submit_task, check_result
from util.basic_utll import extract_stem_text
from util.ai import build_prompt, call_deepseek
from ui.terminal_handler import TerminalHandler
from ui.unipus_dialog import UnipusDialog
from ui.model_dialog import ModelDialog

main_log = Log('main')


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AutoiWrite")
        self.resize(1100, 680)

        # config path
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.config_path = os.path.join(self.base_dir, "config", "config.json")

        # state
        self.public_info = None
        self.session = None
        self._stop_flag = False
        self._running = False

        self._verified = False  # 启动后验证过一次就为 True

        self._load_config()
        self._setup_menu()
        self._setup_ui()
        self._setup_terminal()

        main_log.logger.info("AutoiWrite GUI 启动")

        # 启动时自动验证一次
        self._auto_verify()

    # ========== Config ==========
    def _load_config(self):
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)

    def _save_config(self):
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    # ========== Auth helpers ==========
    def _auto_verify(self):
        """启动时自动验证一次，失败则弹窗引导配置"""
        print("[启动验证] 正在验证 Unipus 账户...")
        if self._reload_public_info():
            self._verified = True
            name = self.public_info.class_list[0]["className"] if self.public_info.class_list else "未知班级"
            print(f"[启动验证] 认证成功 — {name}")
        else:
            self._verified = False
            print("[启动验证] 认证失败，请配置账户")
            result = QMessageBox.warning(
                self, "认证失败",
                "账户认证失败，是否现在配置 Unipus 账户？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if result == QMessageBox.StandardButton.Yes:
                self._open_unipus_dialog()

    def _ensure_ready(self) -> bool:
        """确保 session 可用。只在首次/出错后才提示。"""
        if self._verified and self.public_info is not None and self.session is not None:
            return True
        # 尝试重新验证
        if self._reload_public_info():
            self._verified = True
            return True
        QMessageBox.warning(self, "认证失败",
            "账户认证失败，请到 账户 → Unipus账户 重新配置。")
        return False

    def _reload_public_info(self) -> bool:
        """Reload public_info after config changes. Returns True on success."""
        try:
            self.public_info = PublicInfo(self.base_dir)
            self.session = requests.Session()
            init_session(self.session, self.public_info)

            user = get_user_info(self.session, self.public_info)
            if not user:
                return False
            get_my_class(self.session, self.public_info)
            get_stat(self.session, self.public_info)
            self._stop_flag = False
            self._running = False
            return True
        except Exception:
            return False

    # ========== Menu ==========
    def _setup_menu(self):
        bar = self.menuBar()

        # 账户
        acc_menu = bar.addMenu("账户")
        acc_menu.addAction("Unipus账户", self._open_unipus_dialog)
        acc_menu.addAction("模型账户", self._open_model_dialog)

        # 任务
        task_menu = bar.addMenu("任务")
        task_menu.addAction("班级信息", self._show_class_info)
        task_menu.addAction("当前状态", self._show_status_info)
        task_menu.addAction("所有作业", self._show_all_tasks)

        # 关于
        about_menu = bar.addMenu("关于")
        about_menu.addAction("AutoiWrite", lambda: QMessageBox.about(
            self, "关于",
            "AutoiWrite v1.0\n"
            "iWrite 自动写作工具\n"
            "基于 PyQt6 + DeepSeek API\n\n"
            "Developer: Zhovice\n"
            "Contact: zhovices@outlook.com\n"
            "Date: 2026-06-26"
        ))

    # ========== UI ==========
    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)

        # === Left panel: 50% ===
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(10, 10, 5, 10)

        # -- Buttons (horizontal) --
        btn_row = QHBoxLayout()
        self.btn_start = QPushButton("开始任务")
        self.btn_start.setMinimumHeight(40)
        self.btn_start.clicked.connect(self._start_task)
        btn_row.addWidget(self.btn_start)

        self.btn_stop = QPushButton("中止任务")
        self.btn_stop.setMinimumHeight(40)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_task)
        btn_row.addWidget(self.btn_stop)

        self.btn_status = QPushButton("查询状态")
        self.btn_status.setMinimumHeight(40)
        self.btn_status.clicked.connect(self._check_status)
        btn_row.addWidget(self.btn_status)
        left_layout.addLayout(btn_row)

        # -- 输入作业 --
        task_group = QGroupBox("输入作业")
        task_layout = QVBoxLayout(task_group)
        hint = QLabel("粘贴作业页面链接（如 showTask?id=xxx&clsId=xxx）")
        hint.setStyleSheet("color: #888; font-size: 11px;")
        hint.setWordWrap(True)
        task_layout.addWidget(hint)

        url_row = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText(
            "https://iwrite.unipus.cn/student/showTask?id=XXXXXX&clsId=YYYYYY&isCtheory=0"
        )
        self.url_input.returnPressed.connect(self._submit_url)
        url_row.addWidget(self.url_input)

        self.btn_submit = QPushButton("提交作业")
        self.btn_submit.setMinimumWidth(80)
        self.btn_submit.clicked.connect(self._submit_url)
        url_row.addWidget(self.btn_submit)
        task_layout.addLayout(url_row)

        left_layout.addWidget(task_group)
        left_layout.addStretch()

        # === Right panel: 50% ===
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(5, 10, 10, 10)

        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        self.terminal.setFont(QFont("Consolas", 10))
        self.terminal.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #333;
                border-radius: 4px;
            }
        """)
        right_layout.addWidget(self.terminal)

        # -- 50/50 split --
        root.addWidget(left, 1)
        root.addWidget(right, 1)

    def _setup_terminal(self):
        self.terminal_handler = TerminalHandler()
        self.terminal_handler.text_written.connect(self._append_terminal)
        self.terminal_handler.install()

    def _append_terminal(self, text: str):
        self.terminal.moveCursor(self.terminal.textCursor().MoveOperation.End)
        self.terminal.insertPlainText(text)
        # scroll to bottom
        sb = self.terminal.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ========== Dialogs ==========
    def _open_unipus_dialog(self):
        dlg = UnipusDialog(
            self,
            cookie=self.config.get("cookie", ""),
            user_id=self.config.get("userId", 0),
            on_apply=self._on_dialog_apply,
        )
        dlg.exec()
        # 无论确定还是应用，对话框内部已处理好
        # 重新加载 config（如果是应用，_on_dialog_apply 已做验证）
        self._load_config()

    def _on_dialog_apply(self):
        """点应用后：重新加载配置并验证"""
        self._load_config()
        if self._reload_public_info():
            self._verified = True
            QMessageBox.information(self, "验证成功", "OK，Unipus 账户验证通过！")
        else:
            self._verified = False
            QMessageBox.warning(self, "验证失败", "认证失败，请检查 Cookie 和 userId 是否正确。")

    def _open_model_dialog(self):
        dlg = ModelDialog(self, self.config.get("deepseek_api_key", ""))
        if dlg.exec():
            self.config["deepseek_api_key"] = dlg.key_input.text().strip()
            self._save_config()

    # ========== Task Menu Actions ==========

    def _show_class_info(self):
        """显示班级信息卡片"""
        if not self._ensure_ready():
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("班级信息")
        dlg.resize(500, 400)
        dlg.setModal(True)

        layout = QVBoxLayout(dlg)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)

        from datetime import datetime
        for c in self.public_info.class_list:
            card = QFrame()
            card.setFrameShape(QFrame.Shape.StyledPanel)
            card.setStyleSheet("""
                QFrame {
                    background: #f5f5f5;
                    border: 1px solid #ddd;
                    border-radius: 6px;
                    padding: 10px;
                }
            """)
            card_layout = QFormLayout(card)

            class_id = c.get("classId", "N/A")
            class_name = c.get("className", "N/A")
            teacher = c.get("teacherName", "N/A")
            st = c.get("startTime", 0)
            et = c.get("endTime", 0)

            start_dt = datetime.fromtimestamp(st / 1000).strftime("%Y-%m-%d") if st else "N/A"
            end_dt = datetime.fromtimestamp(et / 1000).strftime("%Y-%m-%d") if et else "N/A"

            card_layout.addRow("班级:", QLabel(str(class_name)))
            card_layout.addRow("ID:", QLabel(str(class_id)))
            card_layout.addRow("教师:", QLabel(str(teacher)))
            card_layout.addRow("学期:", QLabel(f"{start_dt} ~ {end_dt}"))

            scroll_layout.addWidget(card)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dlg.accept)
        layout.addWidget(close_btn)

        dlg.exec()

    def _show_status_info(self):
        """显示当前写作状态统计"""
        if not self._ensure_ready():
            return
        try:
            data = get_stat(self.session, self.public_info)
            if not data:
                QMessageBox.warning(self, "错误", "获取状态失败")
                return

            label_map = {
                "taskNum": "作业任务总数",
                "taskSumbitNum": "已提交次数",
                "thesisStatus": "论文写作开启",
                "contStatus": "续写状态",
                "taskOwnerCommentNum": "我的作文被评论数",
                "taskOtherCommentNum": "评论他人次数",
                "contTaskNum": "续写任务数",
                "contTaskSumbitNum": "续写已提交数",
                "thesisTaskNum": "论文任务数",
                "freeTaskNum": "自由写作数",
                "freeTaskSumbitNum": "自由已提交",
                "bankTaskNum": "班级任务数",
                "bankTaskSumbitNum": "班级已提交",
                "outlineGenNum": "AI提纲生成",
                "proAssistantNum": "开题助手使用",
                "citationGenNum": "引文生成",
                "senPolishNum": "句子润色",
                "summGenNum": "概括生成",
            }

            lines = []
            for key, label in label_map.items():
                val = data.get(key, 0)
                if key == "thesisStatus":
                    val = "开启" if val == 1 else "关闭"
                lines.append(f"{label:　<12s}    {val}")

            QMessageBox.information(self, "当前状态", "\n".join(lines))
        except Exception as e:
            QMessageBox.warning(self, "错误", str(e))

    def _show_all_tasks(self):
        """所有作业 — 从 /student 页面抓取"""
        if not self._ensure_ready():
            return

        print("[作业列表] 正在从 /student 页面抓取...")
        tasks = pull_task_list(self.session)

        if not tasks:
            QMessageBox.warning(self, "提示", "未获取到作业列表")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(f"所有作业 ({len(tasks)} 个)")
        dlg.resize(600, 500)
        dlg.setModal(True)

        layout = QVBoxLayout(dlg)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)

        for t in tasks:
            card = QFrame()
            card.setFrameShape(QFrame.Shape.StyledPanel)
            card.setStyleSheet("""
                QFrame {
                    background: #f8f8f8;
                    border: 1px solid #e0e0e0;
                    border-radius: 6px;
                    padding: 8px;
                }
            """)
            card_layout = QVBoxLayout(card)

            # Title row
            title_row = QHBoxLayout()
            title_label = QLabel(f"<b>{t['title']}</b>")
            title_row.addWidget(title_label)
            title_row.addStretch()

            btn = QPushButton("提交")
            btn.setFixedWidth(50)
            tid = t["taskId"]
            cid = t["classId"]
            btn.clicked.connect(lambda checked, _tid=tid, _cid=cid: self._submit_from_list(_tid, _cid, dlg))
            title_row.addWidget(btn)
            card_layout.addLayout(title_row)

            # Info row
            info_label = QLabel(f"ID: {t['taskId']}   班级ID: {t['classId']}   截止: {t['deadline']}")
            info_label.setStyleSheet("color: #888; font-size: 11px;")
            card_layout.addWidget(info_label)

            scroll_layout.addWidget(card)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dlg.accept)
        layout.addWidget(close_btn)

        dlg.exec()

    def _submit_from_list(self, task_id: int, class_id: int, parent_dlg):
        """从作业列表点击提交按钮"""
        parent_dlg.close()
        self.url_input.setText(
            f"https://iwrite.unipus.cn/student/showTask?id={task_id}&clsId={class_id}&isCtheory=0"
        )
        self._submit_url()

    # ========== Actions ==========
    def _parse_task_url(self, url: str) -> tuple:
        """从作业链接中提取 (taskId, classId)"""
        # pattern: showTask?id=XXX&clsId=YYY
        match = re.search(r'[?&]id=(\d+)', url)
        cls_match = re.search(r'[?&]clsId=(\d+)', url)
        if not match or not cls_match:
            return None, None
        return int(match.group(1)), int(cls_match.group(1))

    def _submit_url(self):
        """从 URL 输入框提交单个作业"""
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "提示", "请先粘贴作业链接")
            return

        task_id, class_id = self._parse_task_url(url)
        if not task_id:
            QMessageBox.warning(self, "提示", "无法解析链接中的 id 和 clsId，请检查格式")
            return

        if not self._ensure_ready():
            return

        self.btn_submit.setEnabled(False)
        self.url_input.setEnabled(False)

        print(f"\n{'='*50}")
        print(f"手动提交作业: taskId={task_id} classId={class_id}")
        print(f"{'='*50}")

        thread = threading.Thread(
            target=lambda: self._do_one_task_wrapper(task_id, class_id),
            daemon=True
        )
        thread.start()

    def _do_one_task_wrapper(self, task_id: int, class_id: int):
        self._do_one_task(task_id, class_id)
        QMetaObject.invokeMethod(
            self.btn_submit, "setEnabled", Qt.ConnectionType.QueuedConnection,
            Q_ARG(bool, True)
        )
        QMetaObject.invokeMethod(
            self.url_input, "setEnabled", Qt.ConnectionType.QueuedConnection,
            Q_ARG(bool, True)
        )

    def _start_task(self):
        if not self._ensure_ready():
            return

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self._stop_flag = False
        self._running = True

        thread = threading.Thread(target=self._run_task, daemon=True)
        thread.start()

    def _run_task(self):
        # TODO: integrate scan_tasks_for_class or manual tasks_to_do
        print("[AutoiWrite] 任务功能开发中...\n")

        # Example: run one task
        tasks_to_do = [
            # (337113, 10213475),
        ]
        if not tasks_to_do:
            print("当前没有指定任务，请在代码中配置 tasks_to_do\n")
        else:
            for task_id, class_id in tasks_to_do:
                if self._stop_flag:
                    print("[任务中止]")
                    break
                self._do_one_task(task_id, class_id)

        self._running = False
        QMetaObject.invokeMethod(
            self.btn_start, "setEnabled", Qt.ConnectionType.QueuedConnection,
            Q_ARG(bool, True)
        )
        QMetaObject.invokeMethod(
            self.btn_stop, "setEnabled", Qt.ConnectionType.QueuedConnection,
            Q_ARG(bool, False)
        )

    def _do_one_task(self, task_id: int, class_id: int):
        pi = self.public_info
        pi.current_task_id = task_id
        pi.current_class_id = class_id

        print(f"\n>>> 任务 taskId={task_id} classId={class_id}")

        # 1. Load
        data = load_task(self.session, pi)
        if not data:
            return
        task = data["task"]
        pi.stem_text = extract_stem_text(task["stem"])

        # 2. AI
        prompt = build_prompt(pi.stem_text, task["taskType"],
                              task["title"], task["words"], task["words2"])
        essay = call_deepseek(pi.deepseek_api_key, prompt)
        if not essay:
            return
        pi.essay_text = essay

        # 3. Save & Submit
        tid = save_task(self.session, pi)
        if not tid:
            return
        result = submit_task(self.session, pi)
        if not result:
            return

        # 4. Check
        check_result(self.session, pi)

    def _stop_task(self):
        self._stop_flag = True
        print("[中止] 正在中止任务...\n")

    def _check_status(self):
        if not self._ensure_ready():
            return
        try:
            data = get_stat(self.session, self.public_info)
            if data:
                lines = []
                lines.append(f"作业任务总数: {data['taskNum']}")
                lines.append(f"已提交次数:   {data['taskSumbitNum']}")
                lines.append(f"班级任务数:   {data.get('bankTaskNum', 0)}")
                lines.append(f"班级已提交:   {data.get('bankTaskSumbitNum', 0)}")
                lines.append(f"自由写作数:   {data.get('freeTaskNum', 0)}")
                lines.append(f"自由已提交:   {data.get('freeTaskSumbitNum', 0)}")
                lines.append(f"AI提纲生成:   {data.get('outlineGenNum', 0)}")
                lines.append(f"句子润色:     {data.get('senPolishNum', 0)}")
                lines.append(f"引文生成:     {data.get('citationGenNum', 0)}")
                QMessageBox.information(self, "写作统计", "\n".join(lines))
        except Exception as e:
            QMessageBox.warning(self, "错误", str(e))
