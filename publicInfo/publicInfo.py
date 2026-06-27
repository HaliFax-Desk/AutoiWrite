"""
全局状态对象 - 配置加载 + 运行时数据存储

设计思路：
  所有模块共享同一个 PublicInfo 实例，通过属性读写在模块间流转数据。
  - 配置：从 config.json 加载（cookie/userId/API Key）
  - 运行时：班级列表、当前任务、AI 生成内容、提交结果

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import json
import os


class PublicInfo:
    """全局状态对象，存储运行时的用户信息、任务信息等"""

    def __init__(self, path):
        self.path = path
        with open(os.path.join(self.path, "config", "config.json"), 'r', encoding='utf-8') as f:
            user_config = json.load(f)
            self.cookie = user_config['cookie']
        self.user_id = user_config.get('userId', 0)
        self.deepseek_api_key = user_config.get('deepseek_api_key', '')

        # 任务控制（预留：班级任务 / 自由任务切换）
        self.is_class_task = user_config.get('class_task', False)
        self.is_myself_task = user_config.get('myself_task', True)

        # 班级信息（由 get_my_class() 填充）
        self.class_list = []
        self.current_class_id = 0

        # 当前任务（由 loadTaskStudent 填充）
        self.current_task_id = 0
        self.task_info = {}          # loadTaskStudent 返回的完整 data
        self.task_student_id = 0     # saveTask 返回的 id，提交必须携带

        # 作文（AI 生成 + 提交）
        self.stem_text = ""          # 纯文本题目（extract_stem_text 后）
        self.essay_text = ""         # AI 生成的作文内容
        self.submit_results = []     # 提交后查结果（check_result 填充）

        # AI 相关（调试用）
        self.ai_prompt = ""          # 给 AI 的完整 prompt
        self.ai_response = ""        # AI 返回的原始作文
