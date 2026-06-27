"""
作文核心 API — 加载题目、保存、提交、查结果

完整生命周期（已验证跑通）：
  1. loadTaskStudent   → 获取题目详情（标题/要求/字数/类型）
  2. saveTask          → 保存作文草稿，返回 taskStudentId
  3. submitTask        → 提交作文（需 taskStudentId）
  4. getTaskStudentCheckStatus → 查询评分和查重结果

作文格式要求（重要）：
  前端使用 UEditor 富文本编辑器，提交时需要双格式：
  - article (HTML):     <p>段落内容&nbsp;</p>  每段包在 <p> 中，末尾 &nbsp;
  - simpleArticle (文本): 段落1 \n段落2          每段用 " \n" 分隔
  
  字数按空格分词计数（英文），需控制在 task.words ~ task.words2 范围内。

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import json
import time
from log.log import Log

main_log = Log('main_api')
BASE_URL = "https://iwrite.unipus.cn"
API_HEADERS = {"Content-Type": "application/json;charset=UTF-8"}


def load_task(session, public_info):
    """
    加载作文任务详情。
    
    POST /api/studenttask/loadTaskStudent
    请求体: classId, taskId, addNew=1, studentId
    返回: task 对象（title/stem/words/时间限制/评分设置等）+ 已有作文内容
    """
    main_log.logger.info(f"加载作文任务 taskId={public_info.current_task_id}")
    url = f"{BASE_URL}/api/studenttask/loadTaskStudent"
    payload = {
        "classId": public_info.current_class_id,
        "taskId": public_info.current_task_id,
        "addNew": 1,
        "studentId": public_info.user_id,
    }
    r = session.post(url, json=payload, headers=API_HEADERS)
    resp = r.json()
    if resp.get("code") != 200:
        main_log.logger.error(f"加载任务失败: {resp}")
        return None

    data = resp["data"]
    public_info.task_info = data
    task = data["task"]
    main_log.logger.info(f"  标题: {task['title']}")
    main_log.logger.info(f"  类型: {'翻译' if task['taskType'] == 0 else '写作'}")
    main_log.logger.info(f"  字数: {task['words']}-{task['words2']}  满分: {task['score']}")
    main_log.logger.info(f"  提交次数: {'无限' if task['submitCount'] == -1 else task['submitCount']}")
    return data


def save_task(session, public_info):
    """
    保存作文草稿 → 返回 taskStudentId（后续提交的关键参数）。
    
    自动处理：
      - 标题取作文前 3 个词（iWrite 前端习惯）
      - 生成 article（HTML 格式）和 simpleArticle（纯文本格式）
      - 毫秒级时间戳对齐前端行为
    """
    main_log.logger.info("保存作文...")
    url = f"{BASE_URL}/api/studenttask/saveTask"
    now = int(time.time() * 1000)
    
    # 标题取前 3 个词（与 iWrite 前端行为一致）
    title = " ".join(public_info.essay_text.split()[:3])
    
    # 生成双格式作文
    paragraphs = [p.strip() for p in public_info.essay_text.split('\n') if p.strip()]
    article_html = "".join(f"<p>{p}&nbsp;</p>" for p in paragraphs)
    simple_article = " \n".join(paragraphs)
    
    payload = {
        "studentId": public_info.user_id,
        "source": 0,
        "savePattern": 0,
        "taskId": public_info.current_task_id,
        "title": title,
        "article": article_html,
        "simpleArticle": simple_article,
        "words": len(simple_article.split()),
        "classId": public_info.current_class_id,
        "startTime": now,
        "autoSaveReturnStartTime": now,
    }
    
    r = session.post(url, json=payload, headers=API_HEADERS)
    resp = r.json()
    if resp.get("code") != 200:
        main_log.logger.error(f"保存失败: {resp}")
        return None
    
    # taskStudentId 是提交的关键 —— 必须在 submitTask 中携带
    public_info.task_student_id = resp["data"]["taskStudentId"]
    main_log.logger.info(f"  已保存, taskStudentId={public_info.task_student_id}")
    return public_info.task_student_id


def submit_task(session, public_info):
    """
    提交作文批改。
    
    在 saveTask 的 payload 基础上增加 taskStudentId，
    移除 savePattern 字段。
    提交成功后服务器异步批改，需通过 check_result 轮询结果。
    """
    main_log.logger.info("提交作文...")
    url = f"{BASE_URL}/api/studenttask/submitTask"
    now = int(time.time() * 1000)
    
    title = " ".join(public_info.essay_text.split()[:3])
    paragraphs = [p.strip() for p in public_info.essay_text.split('\n') if p.strip()]
    article_html = "".join(f"<p>{p}&nbsp;</p>" for p in paragraphs)
    simple_article = " \n".join(paragraphs)
    
    payload = {
        "source": 0,
        "studentId": public_info.user_id,
        "taskId": public_info.current_task_id,
        "title": title,
        "article": article_html,
        "simpleArticle": simple_article,
        "words": len(simple_article.split()),
        "classId": public_info.current_class_id,
        "taskStudentId": public_info.task_student_id,  # saveTask 返回的 ID
        "startTime": now,
        "autoSaveReturnStartTime": now,
    }
    
    r = session.post(url, json=payload, headers=API_HEADERS)
    resp = r.json()
    if resp.get("code") != 200:
        main_log.logger.error(f"提交失败: {resp}")
        return None
    
    main_log.logger.info("  作文已提交!")
    return resp


def check_result(session, public_info):
    """
    查看提交记录与评分。
    
    POST /student/getTaskStudentCheckStatus
    返回历次提交的数组，最新在前。
    
    关键字段:
      - machine_score: 机器评分（0=等待中，>0=已评）
      - plagiarism: 查重率
      - sbmit_status: 提交状态
    """
    main_log.logger.info("查询提交结果...")
    url = f"{BASE_URL}/student/getTaskStudentCheckStatus"
    data = {"id": public_info.current_task_id, "clsId": public_info.current_class_id}
    r = session.post(url, data=data)
    results = r.json()
    
    if results:
        latest = results[0]
        main_log.logger.info(f"  最新提交 id={latest['id']} 评分={latest['machine_score']}")
        public_info.submit_results = results
    
    return results
