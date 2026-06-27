# iWrite 后台 API 接口文档

> 平台：iwrite.unipus.cn（外研在线 · 英语写作平台）  
> 架构：SSO 统一认证（sso.unipus.cn）  
> 后端：Java / Apache Tomcat 8.0.47  
> 前端：UmiJS (React)  
> 更新日期：2026-06-26

> Developer: Zhovice | Contact: zhovices@outlook.com

---

## 认证方式

使用浏览器 Cookie 维持登录态，**无需单独处理登录接口**。  
所有请求必须携带完整的 Cookie 字符串。

### 如何获取 Cookie

1. 浏览器打开 `https://sso.unipus.cn/sso/login?service=https://iwrite.unipus.cn/system/login`
2. 手动登录你的账号
3. 登录后按 **F12** → **Application** → **Cookies** → 选 `iwrite.unipus.cn`
4. 依次复制以下 **5 个** Cookie 的值，拼成完整字符串：

| # | Cookie 名 | 示例值 | 说明 |
|---|---|---|---|
| 1 | `SSOExpireTime` | `1782475685` | SSO 过期时间戳 |
| 2 | `Y1vJ4IdorMglXdNk` | `3a7f9b...` | 服务端 Session ID |
| 3 | `AFsyuFERGolRTTwfegrggT` | `d6bba2b...` | 校验 Cookie |
| 4 | `iWSsiD` | `"ad28YCx...="` | 校验 Cookie（**带双引号**） |
| 5 | `sajssdk_2015_cross_new_user` | `1` | 神策埋点 Cookie |

> 注意：最初文档中包含了 `jwt`（HttpOnly JWT Token），经实测发现 iWrite 认证不依赖 jwt，已移除。
> 详情见 `docs/02_API接口文档.md`。

5. 拼接格式（`; ` 分隔）：
```
SSOExpireTime=值; Y1vJ4IdorMglXdNk=值; AFsyuFERGolRTTwfegrggT=值; iWSsiD="值"; sajssdk_2015_cross_new_user=1
```
6. 还需要你的 **userId**，在同页面 F12 → Network → 随便点一个 XHR 请求 → Headers → 看请求体里的 `studentId` 或 URL 里的 `userId=`
7. 把 Cookie 字符串和 userId 填入 `config/config.json`

> 可选方案（未实现）：用 Playwright 模拟浏览器登录，自动提取 Cookie 写入 config.json。

---

## SSO 登录流程分析（逆向参考）

当用户访问 `https://sso.unipus.cn/sso/login?service=https://iwrite.unipus.cn/system/login` 并输入账号密码后，发生的核心请求：

### 登录请求

```
POST https://sso.unipus.cn/sso/0.1/sso/cip/login
Content-Type: application/json
```

**请求体**：
```json
{
  "service": "https://iwrite.unipus.cn/system/login",
  "username": "<32位hex加密值>",
  "password": "<32位hex加密值>"
}
```

> username 和 password 均为 32 位 hex（16 字节），前端 JS 在提交前对明文做了加密处理。
> 加密逻辑存在于 sso.unipus.cn 的 JS 文件中，需要逆向才能实现纯 requests 登录。

### 登录后流程

1. SSO 返回 302 → 设置 Cookie（域 `.unipus.cn`）
2. 重定向到 `iwrite.unipus.cn/system/login` → iWrite 验证 → 设置 `iWSsiD`、`Y1vJ4IdorMglXdNk` 等 Session Cookie
3. 最终跳转至 iWrite 首页

### 要实现自动登录，有两种路径

| 方案 | 原理 | 优缺点 |
|---|---|---|
| **A. 逆向 JS 加密** | 从 umi.js / sso 页面 JS 中提取加密算法，用 Python 复现 | 纯 requests，轻量；但 JS 可能混淆/更新，维护成本高 |
| **B. Playwright 模拟浏览器** | 启动无头浏览器，填表单 → 点登录 → 等跳转 → 提取 Cookie → 写回 config.json | 稳定不怕前端改版；依赖较重量 (~100MB 浏览器) |

> 当前选择：要求用户手动提供 Cookie，暂不实现自动登录。

---

## 通用规范

- **Base URL**: `https://iwrite.unipus.cn`
- **Content-Type**: `application/json;charset=UTF-8`
- **统一响应格式**:
```json
{
  "code": 200,    // 200=成功, 2000=未授权, 其他=错误
  "msg": "ok",
  "data": { ... },
  "success": true
}
```

---

## 接口列表

### 1. 获取用户信息

```
GET /api/user/getWebUserInfo?userId={userId}
```

| 参数 | 类型 | 说明 |
|---|---|---|
| userId | int | 用户 ID |

**成功响应**:
```json
{
  "code": 200,
  "data": {
    "user": {
      "id": 123456789,
      "username": "13800138000",
      "realName": "张同学",
      "userCode": "20230101001",
      "schoolId": 1000,
      "schoolName": "示例大学"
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

无参数。

**成功响应**:
```json
{
  "code": 200,
  "data": {
    "studentClassList": [
      {
        "classId": 10123456,
        "className": "大学英语（一）A班",
        "teacherName": "张老师",
        "startTime": 1759593600000,
        "endTime": 1771516800000
      },
      {
        "classId": 10876543,
        "className": "大学英语（二）B班",
        "teacherName": "李老师",
        "startTime": 1773244800000,
        "endTime": 1782748800000
      }
    ],
    "classNum": 2
  }
}
```

---

### 3. 获取待完成作业列表

```
GET /api/studenttask/preHomeWorkList
GET /api/studenttask/preHomeWorkList?classId={classId}
```

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| classId | int | 否 | 班级 ID，不传可能获取所有班级 |

**当前状态**：始终返回 `data:[]`，该接口已被后端关闭或预留未来使用。  
> 替代方案：使用 `POST /student?status=2` 从服务端渲染页面抓取作业列表（见接口 10）。

---

### 4. 写作统计

```
GET /api/studenttask/stat
```

返回用户写作数据概览。

**响应示例**:
```json
{
  "code": 200,
  "msg": "ok",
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

**字段说明**:
| 字段 | 含义 |
|---|---|
| taskNum | 作业任务总数 |
| taskSumbitNum | 已提交次数 |
| thesisStatus | 论文写作是否开启（1=开启） |
| contStatus | 续写任务状态 |
| freeTaskNum / freeTaskSumbitNum | 自由写作文数量 |
| bankTaskNum / bankTaskSumbitNum | 题库选题任务数量 |
| outlineGenNum | AI 提纲生成次数 |
| proAssistantNum | 开题助手使用次数 |
| citationGenNum | 引文生成次数 |
| senPolishNum | 句子润色次数 |
| summGenNum | 概括生成次数 |

---

### 5. 登录态校验（心跳/轮询）

```
POST /api/user/verifyCard
```

Content-Type: `application/x-www-form-urlencoded; charset=UTF-8`

**请求体**: iWSsiD 的 Cookie 值（如 `ad28YCxfb5m4PdlBKAziZZehXXPJ0uLMnaZLSlbJHoI=`）

**响应示例**:
```json
{"type":4,"status":0,"degree":"1"}
```

说明：前端轮询接口，用于确认登录态是否有效，非业务接口。

---

### 6. 加载作文任务详情

```
POST /api/studenttask/loadTaskStudent
```

Content-Type: `application/json;charset=UTF-8`

**请求体**:
```json
{
  "classId": 10123456,
  "taskId": 300001,
  "addNew": 1,
  "studentId": 123456789
}
```

**字段说明**:
| 字段 | 含义 |
|---|---|
| classId | 班级 ID |
| taskId | 任务 ID |
| addNew | 1=新建/重新提交 |
| studentId | 学生用户 ID |

**响应核心字段**:
```json
{
  "code": 200,
  "data": {
    "task": {
      "title": "Translation Week 12",
      "taskType": 0,
      "stem": "<p>题目HTML...</p>",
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

| 字段 | 含义 |
|---|---|
| task.title | 作文标题 |
| task.stem | 题目内容（HTML格式） |
| task.words / words2 | 字数范围 80-120 |
| task.submitCount | 剩余可提交次数（-1=无限次） |
| task.timeLimit | 时间限制（-1=无限制） |
| task.score | 满分 |
| task.assistant | AI助手是否开启（1=是） |
| task.isOverdueSet | 是否已设置截止（1=是） |
| data.article | 已有作文内容（首次为null） |

### 7. 保存作文

```
POST /api/studenttask/saveTask
```

Content-Type: `application/json;charset=UTF-8`

**请求体**:
```json
{
  "studentId": 123456789,
  "source": 0,
  "savePattern": 0,
  "taskId": 300001,
  "title": "Sample title begin",
  "article": "<p>段落1&nbsp;</p><p>段落2&nbsp;</p>",
  "simpleArticle": "段落1 \n段落2 \n",
  "words": 122,
  "classId": 10123456,
  "startTime": 1782472236729,
  "autoSaveReturnStartTime": 1782472236730
}
```

**响应**:
```json
{
  "code": 200,
  "data": { "taskStudentId": 56186461 }
}
```
`taskStudentId` 是后续提交的关键参数。

---

### 8. 提交作文

```
POST /api/studenttask/submitTask
```

Content-Type: `application/json;charset=UTF-8`

**请求体** (在 saveTask 基础上加上 `taskStudentId`):
```json
{
  "source": 0,
  "studentId": 123456789,
  "taskId": 300001,
  "title": "Sample title begin",
  "article": "<p>段落1&nbsp;</p>",
  "simpleArticle": "段落1 \n",
  "words": 122,
  "classId": 10123456,
  "taskStudentId": 56186461,
  "startTime": 1782472236729,
  "autoSaveReturnStartTime": 1782472236730
}
```

---

### 9. 查看提交记录

```
POST /student/getTaskStudentCheckStatus
```

Content-Type: `application/x-www-form-urlencoded`

**请求体**: `id=300001&clsId=10123456`

**响应**（数组，每条为一次提交记录）:
```json
[
  {
    "id": 56186461,
    "task_id": 300001,
    "title": "Sample title begin",
    "article": "<p>作文HTML...</p>",
    "create_time": 1782472293000,
    "machine_score": 0.0,
    "sbmit_status": 1,
    "plagiarise_status": 2,
    "plagiarism": 0
  }
]
```

| 字段 | 含义 |
|---|---|
| machine_score | 机器评分（0=未评/排队中, >0=已评分） |
| sbmit_status | 提交状态（1=已提交） |
| plagiarise_status | 查重状态（2=已查） |
| plagiarism | 查重率 |

---

### 10. 作业列表（服务端渲染页面）

```
POST /student
Content-Type: application/x-www-form-urlencoded
```

**请求体**: `page=1&status=2&classId=10123456`

> 此接口是作业列表获取的关键突破。详情见 `docs/04_业务流程.md`。

---

## 完整提交流程（已跑通 ✅）

```
1. loadTaskStudent  → 获取题目
2. saveTask        → 保存作文 → 返回 taskStudentId
3. submitTask      → 提交作文（需 taskStudentId）
4. getTaskStudentCheckStatus → 查看结果
```
