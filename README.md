# LAN-Based-Computer-Lab-Exam-System-
无网机房考试系统
一个面向学校机房、局域网和断外网环境的轻量级考试系统。项目支持教师端组卷、开考、封卷、成绩导出，学生端登录、答题、提交代码题和交卷，适合部署在教师机或局域网服务器上运行。

项目定位
这个系统解决的是机房考试场景里最现实的问题：

不依赖公网服务
不依赖复杂部署环境
教师机启动后，学生通过浏览器访问
数据保存在本地 SQLite 数据库
支持客观题、填空题和程序题
支持成绩汇总和答题留存导出
技术栈保持得很克制，没有引入重型前端框架，也没有复杂微服务。当前架构适合小型机房、校内考试、课程测验和教学实验环境。

技术栈
后端：

FastAPI
SQLAlchemy
SQLite
Pydantic
Pandas / OpenPyXL
前端：

原生 HTML
原生 CSS
原生 JavaScript
部署方式：

单机启动
局域网访问
默认监听 0.0.0.0:8080
核心功能
教师端
创建考试
导入班级和学生名单
配置允许参加考试的班级
维护总题库
添加考试题目
从总题库加入考试候选池
按题型随机生成正式试卷
导入 / 导出试卷 JSON
开始考试 / 结束考试
查看学生单题得分
手工改分
导出成绩汇总 Excel
导出学生答题留存 Excel
学生端
学号和姓名登录
获取当前正在进行的考试
在线答题
提交单选、多选、填空等客观题
提交程序题代码并自动评测
查看剩余考试时间
手动交卷
数据流设计
项目里主要有三层考试数据：

总题库
用来长期维护题目母版。

考试候选池
某场考试可以参与随机抽题的题目集合。

正式卷面
某场考试最终下发给学生的固定试卷。

也就是说，这个系统不是“每个学生随机一套题”，而是：

总题库 -> 考试候选池 -> 生成正式卷面 -> 全体学生使用同一套卷子
这样做的好处是考试结果更容易核对，教师也更容易导出、复盘和留档。

项目结构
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
│  ├─ teacher.css
│  ├─ teacher.js
│  ├─ student_login.html
│  └─ student_exam.html
└─ app/
   ├─ db.py
   ├─ errors.py
   ├─ http_errors.py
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
启动方式
安装依赖：

pip install -r requirements.txt
启动服务：

python main.py
默认访问地址：

http://127.0.0.1:8080/
http://127.0.0.1:8080/static/teacher.html
http://127.0.0.1:8080/static/student_login.html
http://127.0.0.1:8080/static/student_exam.html
如果部署在机房局域网，把 127.0.0.1 换成教师机或服务器的局域网 IP 即可。

适用场景
学校机房考试
课程阶段测验
无公网环境下的局域网考试
Python / 程序设计课程练习
小规模教学考试系统原型
