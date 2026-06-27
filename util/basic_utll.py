"""
工具函数 - HTML 解析与文本处理

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import re
from html import unescape


def extract_stem_text(html_stem: str) -> str:
    """
    题目 HTML → 纯文本。
    
    用于将 loadTaskStudent 返回的 stem（HTML 富文本，含 <p><br> 等标签）
    转为纯文本，传递给 AI 作为 prompt。
    
    处理步骤：
      1. 正则去标签 → 2. HTML 实体解码（&amp; &lt; 等）→ 3. 合并空白字符
    """
    text = re.sub(r'<[^>]+>', '', html_stem)
    text = unescape(text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text
