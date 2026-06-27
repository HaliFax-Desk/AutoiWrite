"""
DeepSeek API 调用模块 - AI 生成作文

Prompt 设计思路：
  初期直接要求 AI "写一篇关于xxx的英文作文"，结果文风过于华丽，
  机器评分会判定为疑似抄袭返回 0.0 分。
  
  改进方案：反向推导 iWrite 的机评逻辑，加入以下约束：
  1. 口语化表达：用大学生常见词汇和简单句型，避免 GRE/托福级生僻词
  2. 模拟学生特征：偶尔有小瑕疵（如用词不够精准），增加真实感
  3. 避免机器翻译标点：不用分号、破折号等中文翻译常见标点
  4. 翻译类：逐字直译会触发抄袭检测，改用意译+学生常用句型
  
  base_hint 是通用约束，翻译和写作各有细化要求。

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
from openai import OpenAI
from log.log import Log

ai_log = Log('ai')


def build_prompt(stem_text: str, task_type: int, title: str,
                 min_words: int, max_words: int) -> str:
    """
    根据题目信息生成给 DeepSeek 的 prompt。
    
    task_type == 0 → 翻译类，生成意译+口语化 prompt
    task_type != 0 → 写作类，生成题目+简单写作 prompt
    """
    # 通用约束：模拟大学生英语水平，避免 AI 检测
    base_hint = (
        "重要：请以普通大学生的英语水平来写，不要用过于华丽的词汇和复杂句式。"
        "多用简单句、口语化表达，适当穿插一些常见的课本短语和高频词汇，"
        "让文章看起来像学生自己写的，而不是机器生成的。"
        "不要使用分号、破折号等机器翻译常见标点。"
        "可以偶尔有一两个不影响理解的小瑕疵（如用词不够精准），增加真实感。"
    )

    if task_type == 0:  # 翻译
        return (
            f"请将以下中文翻译成英文，{min_words}-{max_words} 词。\n"
            f"翻译要求：\n"
            f"1. 用口语化、自然的英文表达，不要逐字直译，要像中国大学生做的翻译作业。\n"
            f"2. 尽量使用课本中常见的句型和短语（如 it is said that, be regarded as, "
            f"play an important role in, with the development of 等），避免过于地道的母语表达。\n"
            f"3. 句子不要太长，多用简单句和并列句，少用复杂从句。\n"
            f"4. {base_hint}\n"
            f"5. 只输出翻译结果纯文本，不要加任何解释。每段用英文换行分隔。\n\n"
            f"中文原文：\n{stem_text}"
        )
    else:  # 写作
        return (
            f"写作题目：{title}\n"
            f"要求：{stem_text}\n\n"
            f"写作要求：\n"
            f"1. 用大学生常见的简单词汇和句型写作，避免 GRE/托福级别的生僻词。\n"
            f"2. 结构清晰但不要太模板化：开头简洁、中间举例、结尾总结即可。\n"
            f"3. 适当用 first of all / besides / what's more / last but not least 等学生常用过渡词。\n"
            f"4. {base_hint}\n"
            f"5. 字数控制在 {min_words}-{max_words} 词。\n"
            f"6. 只输出作文纯文本，不要加任何解释。每段用英文换行分隔。"
        )


def call_deepseek(api_key: str, prompt: str) -> str:
    """
    调用 DeepSeek API（OpenAI SDK 兼容）生成作文。
    
    使用 deepseek-chat 模型，temperature=0.7 平衡质量与随机性，
    max_tokens=4096 确保长文不截断。
    """
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com"
    )

    ai_log.logger.info("调用 DeepSeek 生成作文...")
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是一个专业的英语写作助手。只输出英语作文内容，不输出任何解释。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=4096,
        )
        essay = response.choices[0].message.content.strip()
        ai_log.logger.info(f"DeepSeek 返回 {len(essay)} 字符, {len(essay.split())} 词")
        return essay
    except Exception as e:
        ai_log.logger.error(f"DeepSeek 调用失败: {e}")
        return ""
