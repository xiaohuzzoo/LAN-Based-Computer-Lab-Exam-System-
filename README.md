# 无网机房考试系统

一个面向学校机房局域网、断外网环境的轻量考试系统。

当前定位：
- 前端页面 URL 不变
- 按钮和主流程尽量不变
- 优先保证开考、封卷、学生答题状态一致
- 允许在局域网和无外网环境下独立运行

当前技术栈：
- 后端：FastAPI + SQLAlchemy + SQLite
- 前端：原生 HTML / CSS / JS
- 部署形态：教师机或局域网服务器启动后，学生通过浏览器访问

---

## 1. 项目结构

```text
text/
├─ main.py
├─ models.py
├─ schemas.py
├─ requirements.txt
├─ README.md
├─ database/
│  └─ exam.db
├─ static/
│  ├─ teacher.html
│  ├─ student_login.html
│  └─ student_exam.html
└─ app/
   ├─ db.py
   ├─ errors.py
   ├─ routers/
   │  ├─ root.py
   │  ├─ student.py
   │  └─ teacher.py
   └─ services/
      ├─ common.py
      ├─ student_exam.py
      ├─ student_store.py
      ├─ student_grading.py
      ├─ student_code_runner.py
      ├─ teacher_exam.py
      ├─ teacher_queries.py
      └─ teacher_store.py
```

后端当前分层：
- 入口装配：`main.py`
- 路由入口：`app/routers/`
- 业务处理：`app/services/`
- 数据初始化：`app/db.py`
- 领域异常：`app/errors.py`
- 数据模型与契约：`models.py`、`schemas.py`

---

## 2. 页面入口

教师端：
- `/static/teacher.html`

学生端：
- `/static/student_login.html`
- `/static/student_exam.html`

健康检查：
- `/`

本机默认访问：
- `http://127.0.0.1:8080/static/teacher.html`
- `http://127.0.0.1:8080/static/student_login.html`
- `http://127.0.0.1:8080/static/student_exam.html`
- `http://127.0.0.1:8080/`

在机房里把 `127.0.0.1` 替换成教师机或服务器局域网 IP 即可。

---

## 3. 启动方式

安装依赖：

```bash
pip install -r requirements.txt
```

启动服务：

```bash
python main.py
```

启动时会做这些事：
- 初始化数据库表
- 自动补齐当前版本需要的 SQLite 新列
- 挂载静态页面目录 `/static`
- 注册根路由、教师路由、学生路由
- 监听 `0.0.0.0:8080`

说明：
- 当前数据库连接是 `sqlite:///./database/exam.db`
- 旧库不会自动做完整迁移框架，这次只补了本轮新增所需的最小列兼容
- 程序题评测是否能跑通，仍取决于本机宿主执行环境

---

## 4. 当前业务能力

### 教师端
- 创建考试
- 导入班级和学生名单
- 配置允许参加考试的班级
- 录入考试正式题目
- 维护总题库
- 从总题库加入考试候选池
- 按题型数量随机生成正式卷面
- 导出当前卷子 JSON
- 导入卷子 JSON 生成新考试副本
- 导出成绩汇总 Excel
- 导出答题留存 Excel
- 查看学生单题得分
- 手工改分
- 开考 / 结束考试

### 学生端
- 学号 + 姓名登录
- 获取当前活动考试题面
- 提交客观题答案
- 提交程序题代码并评测
- 查看剩余考试时间
- 手动交卷

---

## 5. 当前核心数据对象

主要对象：
- `ClassModel`
  - 班级白名单
- `StudentModel`
  - 学生白名单
- `ExamModel`
  - 考试主体
- `QuestionBankModel`
  - 总题库母版题
- `QuestionBankTestCaseModel`
  - 题库程序题测试点
- `ExamQuestionPoolModel`
  - 考试候选池
- `QuestionModel`
  - 某场考试的正式卷面题
- `TestCaseModel`
  - 正式卷面程序题测试点
- `SubmissionModel`
  - 学生每题提交与得分
- `StudentExamStatusModel`
  - 学生在某场考试中的锁卷状态

关系可以直接理解成：
- 总题库保存母版题
- 候选池保存“这场考试可参与随机”的题
- 正式卷面保存“本场考试最终下发”的题
- 学生提交永远只挂在正式卷面上，不挂在题库上

---

## 6. 教师端当前工作流

### 学生名单
1. 导入班级和学生 Excel
2. 教师端查看班级列表与学生名单

### 出题
1. 创建考试
2. 在题库页直接录题，或保存到总题库
3. 程序题可以二选一维护测试点：
   - 上传 `.zip`
   - 前端直接手工维护 `input/output`
4. 从总题库把题加入某场考试的候选池
5. 按题型填写随机数量
6. 生成这场考试的正式卷面

### 开考
1. 勾选允许参加考试的班级
2. 激活考试
3. 学生进入同一套正式卷面答题

### 考后
1. 查询单个学生每题得分
2. 手工改分
3. 导出成绩汇总 Excel
4. 导出答题留存 Excel
5. 导出卷子 JSON 复用到另一台机器

---

## 7. 总题库与随机下发规则

这轮改造不是“每个学生各抽各的”。规则已经收死：

- 总题库按题型维护
- 一场考试先从总题库选出候选池
- 再按题型数量生成正式卷面
- 正式卷面一旦生成，全场学生共用同一套题
- 学生端不再按学号打乱顺序

当前随机范围：
- `single`
- `multiple`
- `blank`
- `code`

随机生成时的约束：
- 不能在考试进行中重新生成正式卷面
- 某题型请求数量不能小于 0
- 某题型请求数量不能大于该题型候选池数量
- 重新生成正式卷面时，会清空这场考试旧正式题目、旧提交、旧锁卷状态

这部分是硬重置，不是增量更新。乱点之前先想清楚。

---

## 8. 卷子导入导出

### 导出
接口：
- `GET /api/teacher/export_paper?exam_id=...`

导出内容：
- 考试名称
- 时长
- 正式卷面题目列表
- 程序题测试点

明确不包含：
- 学生名单
- 学生提交
- 改分记录
- 锁卷状态
- 激活状态

### 导入
接口：
- `POST /api/teacher/import_paper`

导入规则：
- 只接受 JSON
- 导入后新建一场考试
- 默认不激活
- 若考试名重复，自动加“导入副本”后缀

---

## 9. 成绩导出

### 成绩汇总 Excel
接口：
- `GET /api/teacher/export_scores?exam_id=...`

导出粒度：
- 一行一个学生
- 学号、姓名、班级、总分、已答题数

### 答题留存 Excel
接口：
- `GET /api/teacher/export_answers?exam_id=...`

导出粒度：
- 一行一个学生
- 带考试基础信息
- 每题题型、满分、得分、状态、作答内容

当前限制：
- 程序题会导出代码正文和当前状态
- 没有单独落库逐测试点历史明细，所以导不出完整历史逐点轨迹

---

## 10. 程序题测试点维护

当前支持两种来源：
- zip 压缩包解析 `.in/.out`
- 教师页手工录入 `input_data / output_data`

保存规则：
- 如果同时给了 zip 和手工测试点，优先用 zip
- 新建程序题时，至少要提供一种测试点来源
- 编辑程序题时，如果两种都不提供，则保留原测试点

---

## 11. 学生端当前状态

学生侧主流程没被乱动，但关键行为收了两刀：
- 只读取当前活动考试的正式卷面
- 不再按学号给不同学生打乱题目顺序

所以现在的真实语义是：
- 教师端先定正式卷面
- 学生端只消费这份正式卷面

---

## 12. 当前已知风险

别装没看见，坑还在：

### 1. SQLite 迁移仍然是最小补丁，不是正式迁移体系
当前只是为了兼容本轮新增列做了最小补齐，不是 Alembic 这类完整迁移链。

### 2. 教师页还是单文件大前端
功能虽然接上了，但 `static/teacher.html` 还是重文件，后面继续堆功能只会更难维护。

### 3. 程序题评测仍依赖宿主机
结构拆了，风险没消失。编译器、权限、路径、超时控制仍然决定程序题是否稳定。

### 4. 随机正式卷面会清空旧作答
重新生成正式卷面时，会连旧提交和锁卷状态一起清掉。这是设计结果，不是 bug。

---

## 13. 当前对外接口增量

本轮新增或强化的教师接口：
- `GET /api/teacher/question_bank`
- `GET /api/teacher/exam_question_pool`
- `POST /api/teacher/save_bank_question`
- `POST /api/teacher/add_pool_question`
- `POST /api/teacher/remove_pool_question`
- `POST /api/teacher/generate_random_exam`
- `GET /api/teacher/export_answers`
- `GET /api/teacher/export_paper`
- `POST /api/teacher/import_paper`

原有接口仍保留：
- `POST /api/teacher/create_exam`
- `POST /api/teacher/add_question`
- `POST /api/teacher/activate_exam`
- `POST /api/teacher/end_exam`
- `POST /api/teacher/modify_score`
- `GET /api/teacher/export_scores`

---

## 14. 一句话定位

这个项目现在不是“简单录题就开考”的版本了。

它当前更准确的定位是：

**学校机房局域网下，支持总题库、候选池、同卷统一随机下发、程序题双模式测试点维护、卷子 JSON 迁移、成绩与答题留存导出的轻量考试系统。**