# API 接口文档

> 平台：iwrite.unipus.cn（外研在线 · 英语写作平台）  
> 架构：SSO 统一认证（sso.unipus.cn） → iWrite  
> 后端：Java / Apache Tomcat 8.0.47  
> 前端：UmiJS (React)  
> 更新日期：2026-06-26  
> Developer: Zhovice | Contact: zhovices@outlook.com

---

## 一、认证方式

### Cookie 认证（当前方案）

所有请求必须携带以下 5 个 Cookie：

| Cookie 名 | 域 | 说明 |
|---|---|---|
| `SSOExpireTime` | `.unipus.cn` | SSO 过期时间戳（HttpOnly，但非必需） |
| `Y1vJ4IdorMglXdNk` | `.unipus.cn` | 服务端 Session 标识（HttpOnly） |
| `AFsyuFERGolRTTwfegrggT` | `.unipus.cn` | 服务端校验 Cookie |
| `iWSsiD` | `iwrite.unipus.cn` | Session 校验 Cookie（值带双引号） |
| `sajssdk_2015_cross_new_user` | `.unipus.cn` | 神策埋点 Cookie |

拼接格式：
```
SSOExpireTime=值; Y1vJ4IdorMglXdNk=值; AFsyuFERGolRTTwfegrggT=值; iWSsiD="值"; sajssdk_2015_cross_new_user=1
```

> 注意：`iWSsiD` 的值必须保留双引号。  
> `jwt`（HttpOnly JWT Token）在某些场景下存在但经实测不是必需的。

### 统一响应格式

```json
{
  "code": 200,
  "msg": "ok",
  "data": { ... },
  "success": true
}
```

- `code=200`：成功
- `code=2000`：未授权（Cookie 缺失或无效）

### 通用规范

- **Base URL**：`https://iwrite.unipus.cn`
- **默认 Content-Type**：`application/json;charset=UTF-8`
- **部分接口** 使用 `application/x-www-form-urlencoded`

---

## 二、接口详情

### 1. 获取用户信息

```
GET /api/user/getWebUserInfo?userId={userId}
```

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| userId | int | 是 | 用户数字 ID |

**成功响应**：
```json
{
  "code": 200,
  "data": {
    "user": {
      "id": 12345678900,
      "username": "手机号",
      "realName": "真实姓名",
      "userCode": "学号",
      "schoolId": 4592,
      "schoolName": "学校名称"
    },
    "classList": [...]
  }
}
```

---

### 2. 获取班级列表

```
GET /api/studenttask/myClass
```

无参数。通过 Cookie 自动识别用户。

**成功响应**：
```json
{
  "code": 200,
  "data": {
    "studentClassList": [
      {
        "classId": 10213475,
        "className": "班级名称",
        "teacherName": "教师名",
        "startTime": 1773244800000,
        "endTime": 1782748800000
      }
    ],
    "classNum": 2
  }
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| classId | int | 班级唯一 ID，后续接口均需使用 |
| className | str | 班级名称 |
| teacherName | str | 教师姓名 |
| startTime | long | 学期开始时间（毫秒时间戳） |
| endTime | long | 学期结束时间（毫秒时间戳） |

---

### 3. 获取待完成作业列表

```
GET /api/studenttask/preHomeWorkList
GET /api/studenttask/preHomeWorkList?classId={classId}
```

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| classId | int | 否 | 班级 ID |

**当前状态**：始终返回 `{"data":[]}`，该接口已被后端关闭或预留未来使用。  
> 替代方案：使用 `POST /student?status=2` 从服务端渲染页面抓取作业列表（见接口 10）。

---

### 4. 写作统计

```
GET /api/studenttask/stat
```

**响应示例**：
```json
{
  "code": 200,
  "data": {
    "thesisStatus": 1,
    "contStatus": 0,
    "taskNum": 25,
    "taskSumbitNum": 34,
    "taskOwnerCommentNum": 0,
    "taskOtherCommentNum": 0,
    "contTaskNum": 0,
    "contTaskSumbitNum": 0,
    "thesisTaskNum": 0,
    "freeTaskNum": 0,
    "freeTaskSumbitNum": 0,
    "bankTaskNum": 0,
    "bankTaskSumbitNum": 0,
    "outlineGenNum": 0,
    "proAssistantNum": 0,
    "citationGenNum": 0,
    "senPolishNum": 0,
    "summGenNum": 0
  }
}
```

**字段说明**：

| 字段 | 含义 |
|---|---|
| taskNum | 作业任务总数 |
| taskSumbitNum | 已提交次数 |
| thesisStatus | 论文写作是否开启（1=开启, 0=关闭） |
| contStatus | 续写任务状态 |
| taskOwnerCommentNum | 我的作文被评论数 |
| taskOtherCommentNum | 我评论他人作文次数 |
| contTaskNum / contTaskSumbitNum | 续写任务数 / 已提交数 |
| thesisTaskNum | 论文任务数 |
| freeTaskNum / freeTaskSumbitNum | 自由写作任务数 / 已提交数 |
| bankTaskNum / bankTaskSumbitNum | 班级/题库任务数 / 已提交数 |
| outlineGenNum | AI 提纲生成次数 |
| proAssistantNum | 开题助手使用次数 |
| citationGenNum | 引文生成次数 |
| senPolishNum | 句子润色次数 |
| summGenNum | 概括生成次数 |

---

### 5. 登录态校验

```
POST /api/user/verifyCard
Content-Type: application/x-www-form-urlencoded
```

**请求体**：`iWSsiD` 的值（去除双引号，如 `z2wZGbeC8m6tZCy9+BjPYJkdp/PkVTTOr4OlUCvWewY=`）

**响应示例**：
```json
{"type":4,"status":0,"degree":"1"}
```

| 字段 | 说明 |
|---|---|
| status | 0=有效，其他=失效 |
| type | 固定为 4 |
| degree | 固定为 "1" |

---

### 6. 加载作文任务详情

```
POST /api/studenttask/loadTaskStudent
Content-Type: application/json;charset=UTF-8
```

**请求体**：
```json
{
  "classId": 10213475,
  "taskId": 337113,
  "addNew": 1,
  "studentId": 12345678900
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| classId | int | 班级 ID |
| taskId | int | 任务 ID（全局唯一，非班级内自增） |
| addNew | int | 1=新建/重新提交 |
| studentId | int | 用户 ID |

**成功响应**：
```json
{
  "code": 200,
  "data": {
    "task": {
      "title": "Translation Week 12",
      "taskType": 0,
      "stem": "<p>题目HTML内容...</p>",
      "words": 80,
      "words2": 120,
      "submitCount": -1,
      "timeLimit": -1,
      "score": 100.0,
      "startTime": 1780065120000,
      "endTime": 1780495200000,
      "assistant": 1,
      "isOverdueSet": 1,
      "correctingWay": 1
    },
    "article": null,
    "addNew": 1
  }
}
```

| 字段 | 说明 |
|---|---|
| task.title | 作文标题 |
| task.stem | 题目内容（HTML格式，含 `<p>` 标签） |
| task.taskType | 0=翻译，非0=写作 |
| task.words / task.words2 | 字数范围 (min - max) |
| task.submitCount | 剩余可提交次数（-1=无限次） |
| task.timeLimit | 时间限制（-1=无限制，单位：分钟） |
| task.score | 满分分值 |
| task.assistant | AI 助手是否开启（1=是） |
| task.isOverdueSet | 是否已设置截止日期 |
| task.correctingWay | 批改方式（1=机评） |
| data.article | 用户已有作文内容（首次为 null） |

---

### 7. 保存作文

```
POST /api/studenttask/saveTask
Content-Type: application/json;charset=UTF-8
```

**请求体**：
```json
{
  "studentId": 12345678900,
  "source": 0,
  "savePattern": 0,
  "taskId": 337113,
  "title": "标题（取前3个词）",
  "article": "<p>段落1&nbsp;</p><p>段落2&nbsp;</p>",
  "simpleArticle": "段落1 \n段落2",
  "words": 122,
  "classId": 10213475,
  "startTime": 1782472236729,
  "autoSaveReturnStartTime": 1782472236730
}
```

| 字段 | 说明 |
|---|---|
| article | 作文 HTML 格式，每段包在 `<p>...</p>` 内，末尾加 `&nbsp;` |
| simpleArticle | 纯文本格式，每段用 ` \n` 分隔 |
| words | 字数（空格分词计数） |
| source | 固定 0 |
| savePattern | 固定 0 |
| startTime / autoSaveReturnStartTime | 当前毫秒时间戳 |

**响应**：
```json
{"code":200, "data":{"taskStudentId": 56186618}}
```

> `taskStudentId` 是后续提交（submitTask）的关键参数。

---

### 8. 提交作文

```
POST /api/studenttask/submitTask
Content-Type: application/json;charset=UTF-8
```

**请求体**：在 saveTask 基础上移除 `savePattern`，增加 `taskStudentId`：

```json
{
  "source": 0,
  "studentId": 12345678900,
  "taskId": 337113,
  "title": "标题",
  "article": "<p>...</p>",
  "simpleArticle": "...",
  "words": 122,
  "classId": 10213475,
  "taskStudentId": 56186618,
  "startTime": 1782472236729,
  "autoSaveReturnStartTime": 1782472236730
}
```

**响应**：`{"code":200}` 表示提交成功。之后服务器异步批改。

---

### 9. 查看提交记录

```
POST /student/getTaskStudentCheckStatus
Content-Type: application/x-www-form-urlencoded
```

**请求体**：`id=337113&clsId=10213475`

**响应**（数组，即历次提交记录，最新在前）：
```json
[
  {
    "id": 56186618,
    "task_id": 337113,
    "title": "Translate",
    "article": "<p>作文HTML...</p>",
    "create_time": 1782472293000,
    "machine_score": 89.0,
    "sbmit_status": 1,
    "plagiarise_status": 2,
    "plagiarism": 0,
    "identifier": 0
  }
]
```

| 字段 | 说明 |
|---|---|
| machine_score | 机器评分（0=等待评分, >0=已有分） |
| sbmit_status | 提交状态（1=已提交） |
| plagiarise_status | 查重状态（2=已完成查重） |
| plagiarism | 查重率（0=无抄袭） |
| create_time | 提交时间（毫秒时间戳） |
| identifier | 标识符 |

---

### 10. 作业列表（服务端渲染页面）

```
POST /student
Content-Type: application/x-www-form-urlencoded
```

**请求体**：`page=1&status=2&classId=10213475`

| 参数 | 说明 |
|---|---|
| page | 页码（每页 12 条） |
| status | 0=已截止, 1=未截止, 2=全部 |
| classId | 班级 ID（不传则显示所有班级） |

**返回**：完整 HTML 页面，每个作业包裹在 `<div class="taskOneBox">...</div>` 中，包含：

```html
<div class="taskOneBox">
  <a href="/student/showTask?id=339146&clsId=10213475&isCtheory=0">
    <h2 title="Pioneers in Science">Pioneers in Science</h2>
  </a>
  <div class="class-name" title="大英（二）0046B1班  李琳">...</div>
  <span>提交截止：06.26 22:00</span>
</div>
```

> 此接口通过服务端模板渲染返回数据，避免了 `preHomeWorkList` 接口返回空的问题。

---

## 三、SSO 登录逆向分析

### 登录请求

```
POST https://sso.unipus.cn/sso/0.1/sso/cip/login
Content-Type: application/json
```

**请求体**：
```json
{
  "service": "https://iwrite.unipus.cn/system/login",
  "username": "加密值（32位hex）",
  "password": "加密值（32位hex）"
}
```

> username 和 password 均为 32 位 hex 字符串（16 字节），前端 JS 在提交前对明文做了加密处理。  
> 加密逻辑位于 sso.unipus.cn 的 JS 文件中。

### 登录后流程

1. SSO 返回 302 重定向 → 设置 Cookie（域 `.unipus.cn`）
2. 重定向到 `iwrite.unipus.cn/system/login` → iWrite 验证 → 设置 iWSsiD 等 Session Cookie
3. 最终跳转至 iWrite 首页

### 自动登录方案（待实现）

| 方案 | 原理 | 优缺点 |
|---|---|---|
| 逆向 JS 加密 | 从 JS 中提取加密算法，Python 复现 | 轻量，但维护成本高 |
| Playwright 浏览器模拟 | 无头浏览器填表单 → 点登录 → 提取 Cookie | 稳定，但依赖重 |
