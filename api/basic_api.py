"""
基础 API — 用户信息、班级、统计、作业列表

进度说明：
  1. get_user_info / get_my_class / get_stat: 一次性跑通，稳定。
  2. preHomeWorkList: 始终返回 data:[]，怀疑后被端关闭。
  3. scan_tasks_for_class: 暴力扫描 taskId 范围（32xxxx~34xxxx），可行但太慢。
  4. ★ pull_task_list: 关键突破 — 发现 POST /student?status=2 返回完整的
     服务端渲染 HTML，每个作业包裹在 <div class="taskOneBox"> 中。
     通过正则提取 taskId/classId/标题/截止时间/班级信息。
     
     对比 JSON API vs HTML 渲染：
       - preHomeWorkList 是前端 UmiJS 调用的 JSON 接口，被后端关闭
       - /student 是后端 Java 模板引擎直接渲染的页面，只要网站在线就能用
     这是典型的"页面渲染有、API 返回空"不一致。

Developer: Zhovice | Contact: zhovices@outlook.com | Date: 2026-06-26
"""
import time
import random
from log.log import Log
from publicInfo.publicInfo import PublicInfo

basic_log = Log('basic_api')
BASE_URL = "https://iwrite.unipus.cn"


def get_user_info(session, public_info) -> dict:
    """获取用户基本信息：姓名、学号、学校、班级列表"""
    basic_log.logger.info(f"获取用户信息 userId={public_info.user_id}")
    url = f"{BASE_URL}/api/user/getWebUserInfo?userId={public_info.user_id}"
    r = session.get(url)
    resp = r.json()
    if resp.get("code") != 200:
        basic_log.logger.error(f"获取用户信息失败: {resp}")
        return {}

    user = resp["data"]["user"]
    basic_log.logger.info(f"  姓名: {user.get('realName')}")
    basic_log.logger.info(f"  学校: {user.get('schoolName')}")

    public_info.user_name = user.get("realName", "")
    public_info.school_name = user.get("schoolName", "")
    return resp["data"]


def get_my_class(session, public_info):
    """获取班级列表，写入 public_info.class_list"""
    basic_log.logger.info("获取班级列表...")
    url = f"{BASE_URL}/api/studenttask/myClass"
    r = session.get(url)
    resp = r.json()
    if resp.get("code") != 200:
        basic_log.logger.error(f"获取班级失败: {resp}")
        return

    classes = resp["data"]["studentClassList"]
    public_info.class_list = classes
    for c in classes:
        basic_log.logger.info(f"  班级: {c['className']} (id={c['classId']}, "
                              f"教师={c['teacherName']})")


def get_stat(session, public_info):
    """
    获取写作统计数据，写入 public_info 并返回 dict。
    
    统计字段包括：任务总数、已提交次数、自由写作、班级任务、
    AI 功能用量（提纲/润色/引文/概括）等。
    """
    basic_log.logger.info("获取写作统计...")
    url = f"{BASE_URL}/api/studenttask/stat"
    r = session.get(url)
    resp = r.json()
    if resp.get("code") != 200:
        basic_log.logger.error(f"获取统计失败: {resp}")
        return {}

    data = resp["data"]
    public_info.stat_data = data
    basic_log.logger.info(f"  任务总数: {data.get('taskNum')}  已提交: {data.get('taskSumbitNum')}")
    return data


def pull_task_list(session, class_id: int = None) -> list:
    """
    从 /student?status=2 页面抓取作业列表（服务端渲染 HTML 解析）。
    
    背景：
      preHomeWorkList API 始终返回空数组，但浏览器端 /student 页面能正常
      显示全部作业。原因：iWrite 部分页面使用 Java 后端模板渲染（JSP/Thymeleaf），
      不走前端 UmiJS 的 JSON API。
    
    方法：
      1. POST /student 携带 status=2（全部作业）、分页参数 page=1,2,3...
      2. 按 <div class="taskOneBox"> 切分 HTML
      3. 正则提取每个卡片的关键信息
    
    健壮性：
      依赖后端模板引擎的固定 class 名和 HTML 结构，除非后端重构页面模板，
      否则不会失效。相比 JSON API（可随时关闭），HTML 渲染更稳定。
    
    Args:
        session: requests.Session（带 Cookie）
        class_id: 班级 ID，不传则拉取全部班级作业
    
    Returns:
        [{taskId, classId, title, deadline, classInfo}, ...]
        按 taskId 降序排列（最新作业在前）
    """
    import re
    basic_log.logger.info("从 /student 页面抓取作业列表...")

    all_tasks = {}
    # 分页抓取，最多 4 页（单页 12 条，4 页足够覆盖 48 个作业）
    for page in [1, 2, 3, 4]:
        data = {"page": str(page), "status": "2"}
        if class_id:
            data["classId"] = str(class_id)

        r = session.post(f"{BASE_URL}/student", data=data)
        # 返回内容小于 5000 字符说明该页无作业
        if len(r.text) < 5000:
            break

        # 按 taskOneBox CSS class 切分 —— 后端模板写死的类名
        for block in re.split(r'<div class="taskOneBox">', r.text)[1:]:
            # 提取链接中的 taskId 和 classId
            ids = re.findall(r'/student/showTask\?id=(\d+)&clsId=(\d+)', block)
            if not ids:
                continue
            tid = int(ids[0][0])
            cid = int(ids[0][1])

            # 提取标题（h2 标签内容）
            title_match = re.search(r'<h2[^>]*>(.*?)</h2>', block, re.DOTALL)
            title = title_match.group(1).strip().replace("&amp;", "&") if title_match else "?"

            # 提取截止时间（"提交截止：" 固定中文前缀）
            dl_match = re.search(r'提交截止：([0-9.]+(?:\s[0-9:]+)?)', block)
            deadline = dl_match.group(1) if dl_match else "?"

            # 提取班级名称（class-name div 的 title 属性）
            class_match = re.search(r'class-name"[^>]*title="([^"]+)"', block)
            class_info = class_match.group(1) if class_match else "?"

            all_tasks[tid] = {
                "taskId": tid,
                "classId": cid,
                "title": title,
                "deadline": deadline,
                "classInfo": class_info,
            }

    # 按 taskId 降序，最新作业在前
    result = sorted(all_tasks.values(), key=lambda x: x["taskId"], reverse=True)
    basic_log.logger.info(f"  发现 {len(result)} 个作业")
    return result
